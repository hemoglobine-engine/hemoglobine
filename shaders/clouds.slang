// The two scales of noise, the weather map and the layer follow Schneider and Vos, "The Real-time Volumetric Cloudscapes of Horizon Zero Dawn" (2015) and Schneider, "Nubis" (2017).
#include "atmosphere_walk.slang"

[[vk::binding(1, 0)]] StructuredBuffer<float4> measured_colors : register(t1);

// Metal numbers the writable textures in declaration order.
[[vk::binding(0, 1)]] [format("rgba16f")] WTexture3D<float4> noise_out : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture2D<float4> map_out : register(u1);
[[vk::binding(2, 1)]] Texture3D<float4> cloud_noise : register(t2);
[[vk::binding(3, 1)]] Texture2D<float4> weather_map : register(t3);
[[vk::binding(4, 1)]] Texture2D<float4> previous_clouds : register(t4);
[[vk::binding(5, 1)]] Texture2D<float4> fresh_rays : register(t5);
[[vk::binding(7, 1)]] Texture2D<float4> coverage_map : register(t7);
// Stride one requests a complete image. Movement is relative to the wind.
struct CloudFrame { float phase; float steps; float stride; float reuse; float4 relative_move; float4 profile; float4 lighting; };
[[vk::binding(2, 0)]] ConstantBuffer<CloudFrame> cloud_frame : register(b2);

// The hash follows hash21 in camera.slang. Wrap the index before hashing so all three axes repeat.
[ForceInline] float3 feature(float3 cell, float period) {
    float3 p = frac((cell - floor(cell / period) * period) * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return frac((p.xxy + p.yxx) * p.zyx);
}

// Perlin, "Improving Noise" (2002). Use the same lattice for the large shapes and the weather.
[ForceInline] float gradient_noise(float3 uv, float period) {
    float3 p = uv * period, corner = floor(p), part = frac(p);
    float3 fade = part * part * part * (part * (part * 6 - 15) + 10);
    float sum = 0;
    for (int i = 0; i < 8; i++) {
        float3 at = float3(i & 1, (i >> 1) & 1, i >> 2);
        float3 gradient = feature(corner + at, period) * 2 - 1;
        float3 w = lerp(1 - fade, fade, at);
        sum += w.x * w.y * w.z * dot(gradient, part - at) * rsqrt(max(dot(gradient, gradient), 1e-6));
    }
    return sum;
}

// Worley, "A Cellular Texture Basis Function" (1996). White at a feature point.
[ForceInline] float cells(float3 uv, float period) {
    float3 p = uv * period, corner = floor(p), part = frac(p);
    float nearest = 1;
    for (int i = 0; i < 27; i++) {
        float3 at = float3(i % 3, i / 3 % 3, i / 9) - 1;
        float3 delta = at + feature(corner + at, period) - part;
        nearest = min(nearest, dot(delta, delta));
    }
    return 1 - sqrt(nearest);
}

// Schneider, Nubis (2017), slides 34, 36 and 40. Moving the lower
// endpoint erodes the boundary while keeping the upper endpoint dense.
[ForceInline] float remap_cloud(float value, float lower) {
    return saturate((value - lower) / max(1 - lower, 1e-5));
}

// No source for the frequencies, weights or dimensions of this particular sky.
[shader("compute")]
[numthreads(4, 4, 4)]
void cloud_noise_cs(uint3 cell : SV_DispatchThreadID) {
    uint w, h, d;
    noise_out.GetDimensions(w, h, d);
    float3 uv = (float3(cell) + 0.5) / float3(w, h, d);
    float rounded = cells(uv, 4), medium = cells(uv, 8), small = cells(uv, 16);
    float perlin = saturate(0.82 + 0.55 * gradient_noise(uv, 4) + 0.22 * gradient_noise(uv, 8));
    float perlinWorley = remap_cloud(perlin, 1 - rounded);
    noise_out.Store(cell, float4(perlinWorley, rounded, medium, small));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_weather_cs(uint2 cell : SV_DispatchThreadID) {
    uint w, h;
    map_out.GetDimensions(w, h);
    float3 uv = float3((float2(cell) + 0.5) / float2(w, h), 0.5);
    float cover = 0.5 + gradient_noise(uv, 4) + 0.5 * gradient_noise(uv, 8) + 0.25 * gradient_noise(uv, 16);
    float type = 0.5 + gradient_noise(uv + 0.5, 3);
    // Bake a seamless turbulence tile into the spare channels. Warp
    // by one 16-cell lattice interval using the weather octaves. The
    // upper octave gets four texels per cell on this 256 square map.
    float3 warped = uv + float3(cover - 0.5, type - 0.5, 0) / 16;
    float broad = gradient_noise(warped, 16);
    float narrow = gradient_noise(warped + broad / 32, 32);
    float tip = gradient_noise(warped + narrow / 64, 64);
    map_out.Store(cell, float4(saturate(cover), saturate(type), broad + 0.5 * narrow, 0.25 * tip));
}

[ForceInline] float4 repeat_volume(Texture3D<float4> volume, float3 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler cloud_sampler(filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(cloud_sampler, $1, level(0.0))";
    default: return volume.SampleLevel(repeating_sampler_slot, uv, 0);
    }
}

// All positions are in metres. No source for the legacy extinction and noise scales.
static const float CLOUD_EXTINCTION = 0.008;

[ForceInline] float cloud_density(float3 position, bool detail, out float bulk) {
    bulk = 0;
    float height = (position.y - CLOUD_BASE) / CLOUD_THICKNESS;
    if (height <= 0 || height >= 1) return 0;
    float2 ground = position.xz;
    position.xz -= air.cloud_detail.xy;
    // The same height profile and coverage shape camera, light and
    // ground rays. Only camera rays need fine surface erosion.
    float4 shape = cloud_frame.profile;
    float top = shape.y, shoulder = shape.x;
    float amount = air.night_light.w;
    float cover;
    if (shape.z <= 0) {
        float2 weather = sample_tile_base(weather_map, position.xz / WEATHER_PERIOD).xy;
        cover = smoothstep(0.80, 1.12, amount + weather.x);
        top = lerp(0.25, 1.0, weather.y);
        shoulder = 0.5 * top;
    } else {
        if (height >= top) return 0;
        if (shape.w > 0) {
            // Paint stays fixed over the ground as the interior moves.
            float mask = sample_tile_base(coverage_map, ground / air.ground_color.w + 0.5).x;
            cover = saturate(mask * amount / shape.z);
        } else if (amount >= 1) {
            cover = 1;
        } else {
            float weather = sample_tile_base(weather_map, position.xz / WEATHER_PERIOD).x;
            float band = min(0.16, 1 - amount);
            cover = smoothstep(1 - band, 1 + band, amount + weather);
        }
    }
    if (cover <= 0 || height >= top) return 0;

    // Schneider and Vos (2015), Modeling. Use the three Worley
    // octaves to remap the low-frequency Perlin-Worley field. Frequency
    // weights follow the original cloud shader. No source for strengths.
    float3 weights = float3(0.625, 0.25, 0.125);
    float4 noise = repeat_volume(cloud_noise, position / CLOUD_SHAPE_PERIOD);
    float worley = dot(noise.yzw, weights);
    float base = remap_cloud(noise.x, 0.45 * (1 - worley));
    // A stratus deck has a continuous base. Broken and fair follow
    // the local weather threshold. The top of each turret thins first.
    if (shape.z >= 1) base = lerp(base, 1, 0.48);
    float profile = saturate(height / 0.1) * saturate((top - height) / (top - shoulder));
    bulk = remap_cloud(base * profile, 1 - cover) * cover;
    if (!detail || bulk <= 0 || air.cloud_detail.z <= 0) return bulk;

    // Finer 3D Worley erodes the existing volume. It cannot add a
    // disconnected wisp outside it. No projected noise at the pixel.
    float3 fine = repeat_volume(cloud_noise, position / CLOUD_ROUGH_SCALE).yzw;
    float erosion = 1 - dot(fine, weights);
    return remap_cloud(bulk, 0.21 * air.cloud_detail.z * erosion);
}

[ForceInline] float bulk_density(float3 point) {
    float bulk;
    return cloud_density(point, false, bulk);
}

// Integrate from the bottom of the layer along the direction that casts shadows.
// No source for the number of samples and the shallowest angle.
[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_shadow_cs(uint2 cell : SV_DispatchThreadID) {
    uint w, h;
    map_out.GetDimensions(w, h);
    float2 uv = (float2(cell) + 0.5) / float2(w, h);
    float2 ground = view.eye.xz + (uv - 0.5) * air.ground_color.w;
    float3 slope = float3(view.sun.x / max(view.sun.y, 0.05), 1, view.sun.z / max(view.sun.y, 0.05));
    float3 start = float3(ground.x, 0, ground.y) + slope * (CLOUD_BASE - 1000 * air.moon_light.w);
    start.y = CLOUD_BASE;
    float end = cloud_frame.profile.z > 0 ? cloud_frame.profile.y : 1;
    float3 step = slope * (end * CLOUD_THICKNESS / 12);
    float depth = 0;
    float extinction = length(step) * CLOUD_EXTINCTION;
    for (int i = 0; i < 12; i++) {
        depth += bulk_density(start + (i + 0.5) * step) * extinction;
        if (depth > 8) break; // Transmission below one part in 2,980.
    }
    float through = exp(-depth);
    map_out.Store(cell, float4(through, 0, 0, 1));
}

// Henyey and Greenstein (1941), scaled by pi because a surface facing a light has its color here.
[ForceInline] float phase_lobe(float cosine, float g) {
    return 0.25 * (1 - g * g) / pow(max(1 + g * g - 2 * g * cosine, 1e-4), 1.5);
}

// Each octave scatters more evenly, loses energy and sees less extinction.
// Hillaire, "Physically Based Sky, Atmosphere and Cloud Rendering in Frostbite" (2016).
// No source for the two lobes, weights or step lengths used here.
[ForceInline] float3 cloud_phase(float cosine) {
    // The phase depends only on the ray and the disc. Evaluate it once
    // outside both the density march and the self-shadow march.
    float3 phase;
    for (int i = 0; i < 3; i++) {
        float share = 1.0 / (1 << i);
        phase[i] = share * lerp(phase_lobe(cosine, -0.2 * share), phase_lobe(cosine, 0.75 * share), 0.8);
    }
    return phase;
}

[ForceInline] float cloud_light(float3 point, float3 direction, float3 phase) {
    float depth = 0, distance = 0;
    for (int i = 0; i < 5; i++) {
        float step = 64 << i;
        depth += bulk_density(point + direction * (distance + 0.5 * step)) * step;
        distance += step;
    }
    float quarter = exp(-depth * CLOUD_EXTINCTION * 0.25);
    float half_light = quarter * quarter;
    return dot(phase, float3(half_light * half_light, half_light, quarter));
}

// Each light sees its own horizon and extinction at this particle. A
// negative elevation can still light the base through a gap underneath.
[ForceInline] float3 direct_cloud_light(FarLight source, float3 phase, float3 direction, float3 point, float height, float place, float at) {
    float cosine = local_cosine(source, height, place, at);
    float visible = disc_above_horizon(place, cosine, source.radius);
    if (visible <= 0) return 0;
    // far_light includes pi for the air phase functions. phase_lobe already includes it.
    float3 beam = source.strength * (visible / PI) * transmittance_to_top(place, cosine);
    return beam * cloud_light(point, direction, phase);
}

[ForceInline] float4 march_clouds(float3 eye, float3 direction, float first, float last) {
    int samples = int(cloud_frame.steps);
    float step = (last - first) / samples;
    // Skip the fine octave below its sampling interval on distant rays.
    float resolve_detail = 1 - smoothstep(CLOUD_ROUGH_SCALE / 8, CLOUD_ROUGH_SCALE / 4, step);
    float height = camera_height();
    FarLight sun = far_light(air.sun_light.rgb, air.sun.xyz, SUN_RADIUS, direction);
    FarLight moon = far_light(air.moon_light.rgb, air.moon.xyz, air.moon.w, direction);
    float3 sun_phase = cloud_phase(sun.along), moon_phase = cloud_phase(moon.along);
    // Soften the forward peak before self-shadowing. One gain for all
    // orders keeps hue and local shadow contrast. Leave moon, ambient,
    // aerial perspective and camera exposure alone. No source for knee.
    float peak = sun_phase.x + sun_phase.y + sun_phase.z;
    sun_phase /= 1 + cloud_frame.lighting.x * max(peak - 0.12, 0.0);
    float3 sky = measured_colors[4].rgb;
    float3 light = 0;
    float through = 1, weighted_distance = 0;
    for (int i = 0; i < samples; i++) {
        float distance = first + (i + 0.5) * step;
        float3 point = eye + direction * distance;
        float bulk;
        float density = cloud_density(point, resolve_detail > 0, bulk);
        if (density <= 0) continue;
        float at = distance / 1000;
        float place = height_after(height, direction.y, at);
        // Approximate diffuse fill between ground-reflected sky at the
        // base and the unobstructed hemisphere at the top.
        float level = (point.y - CLOUD_BASE) / CLOUD_THICKNESS;
        // Skylight fills the shadowed side, with a cooler base and a
        // brighter exposed crown. No source for these artistic weights.
        float rise = saturate(level / (cloud_frame.profile.z > 0 ? cloud_frame.profile.y : 1));
        float3 incoming = sky * lerp(0.34 + 0.5 * air.ground_color.rgb, 1.1, rise);
        // Nubis 2017 slides 90–92. Use local bulk density for the
        // in-scattering probability and reduce it near the cloud base.
        float depthPower = lerp(0.5, 2.0, saturate((rise - 0.3) / 0.55));
        float vertical = pow(lerp(0.1, 1.0, saturate((rise - 0.07) / 0.07)), 0.8);
        float scatter = (0.05 + pow(bulk, depthPower)) * vertical;
        float3 beam = direct_cloud_light(sun, sun_phase, air.sun.xyz, point, height, place, at);
        beam += direct_cloud_light(moon, moon_phase, air.moon.xyz, point, height, place, at);
        incoming += beam * scatter;
        float kept = exp(-density * CLOUD_EXTINCTION * step);
        float weight = through * (1 - kept);
        light += weight * incoming;
        weighted_distance += weight * at;
        through *= kept;
        if (through < 0.005) break; // Existing early exit, no source.
    }
    if (through >= 1) return float4(0, 0, 0, 1);

    // Hillaire 2016, fig. 42. Integrate air to the mean visible depth.
    // Budget one midpoint per Mie scale height up to the layer top.
    const int steps = int(ceil((CLOUD_BASE + CLOUD_THICKNESS) / (1000 * MIE_SCALE_HEIGHT)));
    float opacity = 1 - through;
    float interval = weighted_distance / (opacity * steps);
    Walk path = { float3(0), float3(1) };
    for (int j = 0; j < steps; j++) {
        walk(path, sun, moon, height, direction.y, (j + 0.5) * interval, interval);
    }
    // sky_with_air already includes the entire air path in the gaps.
    float3 haze = path.light + air.night_light.rgb * (1 - path.through);
    return float4(path.through * light + opacity * haze, through);
}

// Schneider and Vos (2015), one ray per 4x4 tile. Visit the four
// quadrants before advancing the low bits. Every lane marches a ray.
[ForceInline] uint2 phase_offset() {
    uint n = uint(cloud_frame.phase);
    if (cloud_frame.stride == 2) return uint2(n & 1, n >> 1);
    return uint2(2 * (n & 1) + ((n >> 2) & 1), (n & 2) + (n >> 3));
}

[ForceInline] float2 cloud_size() { return cloud_frame.relative_move.w * float2(1, 0.25); }

[ForceInline] float3 cloud_direction(uint2 cell) {
    float2 share = (float2(cell) + 0.5) / cloud_size();
    float2 latitude = cloud_latitudes();
    float2 angles = float2((share.x - 0.5) * 6.2831853, latitude.x + share.y * latitude.y);
    return float3(cos(angles.x) * cos(angles.y), sin(angles.y), sin(angles.x) * cos(angles.y));
}

// Clip to the layer before marching or moving the old ray. An even
// number of rows puts the horizon between texels.
[ForceInline] float2 cloud_segment(float height, float y) {
    float end = cloud_frame.profile.z > 0 ? cloud_frame.profile.y : 1;
    float bottom = (CLOUD_BASE - height) / y, top = (CLOUD_BASE + end * CLOUD_THICKNESS - height) / y;
    return float2(max(0.0, min(bottom, top)), min(1000 * HAZE_DEPTH, max(bottom, top)));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_view_cs(uint2 cell : SV_DispatchThreadID) {
    uint2 at = cell * uint(cloud_frame.stride) + phase_offset();
    float3 direction = cloud_direction(at);
    float3 eye = view.eye.xyz + float3(0, air.moon_light.w * 1000, 0);
    float2 segment = cloud_segment(eye.y, direction.y);
    float4 result = float4(0, 0, 0, 1);
    if (segment.x < segment.y) result = march_clouds(eye, direction, segment.x, segment.y);
    map_out.Store(cell, result);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_resolve_cs(uint2 cell : SV_DispatchThreadID) {
    uint stride = uint(cloud_frame.stride);
    uint2 tile = cell / stride;
    if (cloud_frame.reuse == 0) {
        // Reset: all directions come from this frame. Longitude wraps,
        // but the poles must never interpolate with each other.
        float2 uv = (float2(cell) + 1) / cloud_size();
        uv.y = min(uv.y, 1 - 1 / cloud_size().y);
        map_out.Store(cell, sample_tile_base(fresh_rays, uv));
        return;
    }
    if (all(cell % stride == phase_offset())) {
        map_out.Store(cell, fresh_rays[tile]);
        return;
    }
    // A stationary layer, including on a turn, needs an exact copy.
    float3 delta = cloud_frame.relative_move.xyz;
    if (all(delta == 0)) {
        map_out.Store(cell, previous_clouds[cell]);
        return;
    }
    float3 direction = cloud_direction(cell);
    float2 segment = cloud_segment(view.eye.y + air.moon_light.w * 1000, direction.y);
    if (segment.x >= segment.y) {
        map_out.Store(cell, float4(0, 0, 0, 1));
        return;
    }
    float3 previous = direction * (0.5 * (segment.x + segment.y)) + delta;
    // A ray with no previous direction takes a current neighbour.
    float4 result = dot(previous, previous) > 1e-6
        ? sample_tile_base(previous_clouds, cloud_place(normalize(previous), cloud_size().y)) : fresh_rays[tile];
    map_out.Store(cell, result);
}
