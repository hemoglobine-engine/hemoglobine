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
struct CloudFrame { float phase; float steps; float stride; float reuse; float4 relative_move; float4 profile; };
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

// No source for the frequencies, weights or dimensions of this particular sky.
[shader("compute")]
[numthreads(4, 4, 4)]
void cloud_noise_cs(uint3 cell : SV_DispatchThreadID) {
    uint w, h, d;
    noise_out.GetDimensions(w, h, d);
    float3 uv = (float3(cell) + 0.5) / float3(w, h, d);
    float rounded = cells(uv, 4), medium = cells(uv, 8), small = cells(uv, 16);
    float shape = saturate(0.5 + gradient_noise(uv, 4) + 0.5 * gradient_noise(uv, 8));
    noise_out.Store(cell, float4(lerp(rounded, 1.0, shape), rounded, medium, small));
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

[ForceInline] float density_at(float3 position, bool detail) {
    float height = (position.y - CLOUD_BASE) / CLOUD_THICKNESS;
    if (height <= 0 || height >= 1) return 0;
    float2 ground = position.xz;
    position.xz -= air.cloud_detail.xy;
    float cover, profile;
    // Schneider, Nubis (2017), slide 29. The selected type sets the
    // two upper remap points. A zero reference cover keeps the old sky.
    float4 shape = cloud_frame.profile;
    float painted = 1;
    if (shape.z <= 0) {
        float2 weather = sample_tile_base(weather_map, position.xz / WEATHER_PERIOD).xy;
        cover = smoothstep(0.80, 1.12, air.night_light.w + weather.x);
        float top = lerp(0.25, 1.0, weather.y);
        profile = smoothstep(0.0, 0.12, height) * (1 - smoothstep(top * 0.5, top, height));
    } else {
        if (height >= shape.y) return 0;
        float amount = air.night_light.w;
        profile = saturate(height / 0.1) * saturate((shape.y - height) / (shape.y - shape.x));
        if (shape.w > 0) {
            // The large bank stays over the painted ground. Wind still
            // advects the 3D noise inside it. Pixel centres match the editor.
            float mask = sample_tile_base(coverage_map, ground / air.ground_color.w + 0.5).x;
            // Scale after erosion. Thresholding the noise against a soft
            // brush would erase narrow strokes between grid centres.
            painted = saturate(mask * amount / shape.z);
            if (painted <= 0) return 0;
            cover = 1;
        } else {
            // Reuse the width of the procedural transition, centred on
            // the chosen threshold. At full cover even the troughs fill.
            float weather = sample_tile_base(weather_map, position.xz / WEATHER_PERIOD).x;
            float halfWidth = (1.12 - 0.80) * 0.5;
            float band = min(halfWidth, 1 - amount);
            cover = amount >= 1 ? 1 : smoothstep(1 - band, 1 + band, amount + weather);
        }
    }
    if (cover * profile == 0) return 0;
    float4 base = repeat_volume(cloud_noise, position / CLOUD_SHAPE_PERIOD);
    float erosion = dot(base.yzw, float3(0.625, 0.25, 0.125));
    float density = saturate((base.x - (1 - erosion) * 0.45) * profile - (1 - cover)) * cover;
    if (detail && density > 0) {
        float3 rough = repeat_volume(cloud_noise, position / CLOUD_ROUGH_SCALE).yzw;
        density = max(density - 0.2 * (1 - dot(rough, float3(0.625, 0.25, 0.125))), 0.0);
    }
    return density * painted;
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
    float3 step = slope * (CLOUD_THICKNESS / 12);
    float depth = 0;
    for (int i = 0; i < 12; i++) depth += density_at(start + (i + 0.5) * step, false);
    float through = exp(-depth * length(step) * CLOUD_EXTINCTION);
    map_out.Store(cell, float4(through, 0, 0, 1));
}

// Henyey and Greenstein (1941), scaled by pi because a surface facing a light has its color here.
[ForceInline] float phase_lobe(float cosine, float g) {
    return 0.25 * (1 - g * g) / pow(max(1 + g * g - 2 * g * cosine, 1e-4), 1.5);
}

// Each octave scatters more evenly, loses energy and sees less extinction.
// Hillaire, "Physically Based Sky, Atmosphere and Cloud Rendering in Frostbite" (2016).
// No source for the two lobes, weights or step lengths used here.
[ForceInline] float cloud_light(float3 point, float3 direction, float cosine) {
    float depth = 0, distance = 0;
    for (int i = 0; i < 5; i++) {
        float step = 64 << i;
        depth += density_at(point + direction * (distance + 0.5 * step), false) * step;
        distance += step;
    }
    float light = 0, share = 1;
    for (int octave = 0; octave < 3; octave++) {
        float phase = lerp(phase_lobe(cosine, -0.2 * share), phase_lobe(cosine, 0.75 * share), 0.8);
        light += share * phase * exp(-depth * CLOUD_EXTINCTION * share);
        share *= 0.5;
    }
    return light;
}

// Each light sees its own horizon and extinction at this particle. A
// negative elevation can still light the base through a gap underneath.
[ForceInline] float3 direct_cloud_light(FarLight source, float3 direction, float3 point, float height, float place, float at) {
    float cosine = local_cosine(source, height, place, at);
    float visible = disc_above_horizon(place, cosine, source.radius);
    if (visible <= 0) return 0;
    // far_light includes pi for the air phase functions. phase_lobe already includes it.
    float3 beam = source.strength * (visible / PI) * transmittance_to_top(place, cosine);
    return beam * cloud_light(point, direction, source.along);
}

[ForceInline] float4 march_clouds(float3 eye, float3 direction, float first, float last) {
    int samples = int(cloud_frame.steps);
    float step = (last - first) / samples;
    float height = camera_height();
    FarLight sun = far_light(air.sun_light.rgb, air.sun.xyz, SUN_RADIUS, direction);
    FarLight moon = far_light(air.moon_light.rgb, air.moon.xyz, air.moon.w, direction);
    float3 sky = measured_colors[4].rgb;
    float3 light = 0;
    float through = 1, weighted_distance = 0;
    for (int i = 0; i < samples; i++) {
        float distance = first + (i + 0.5) * step;
        float3 point = eye + direction * distance;
        float density = density_at(point, true);
        if (density <= 0) continue;
        float at = distance / 1000;
        float place = height_after(height, direction.y, at);
        // Approximate diffuse fill between ground-reflected sky at the
        // base and the unobstructed hemisphere at the top.
        float level = (point.y - CLOUD_BASE) / CLOUD_THICKNESS;
        float3 incoming = sky * lerp(air.ground_color.rgb, 1.0, level);
        incoming += direct_cloud_light(sun, air.sun.xyz, point, height, place, at);
        incoming += direct_cloud_light(moon, air.moon.xyz, point, height, place, at);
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

[ForceInline] float3 cloud_direction(uint2 cell) {
    float2 share = float2((cell.x + 0.5) / (2 * cloud_frame.relative_move.w), cell.y / (cloud_frame.relative_move.w - 1));
    float2 angles = (share - 0.5) * float2(6.2831853, 3.14159265);
    return float3(cos(angles.x) * cos(angles.y), sin(angles.y), sin(angles.x) * cos(angles.y));
}

// Clip to the layer before marching or moving the old ray. An even
// number of rows puts the horizon between texels.
[ForceInline] float2 cloud_segment(float height, float y) {
    float bottom = (CLOUD_BASE - height) / y, top = (CLOUD_BASE + CLOUD_THICKNESS - height) / y;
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
        float2 uv = (float2(cell) + 1) / (float2(2, 1) * cloud_frame.relative_move.w);
        uv.y = min(uv.y, 1 - 1 / cloud_frame.relative_move.w);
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
        ? sample_tile_base(previous_clouds, cloud_place(normalize(previous), cloud_frame.relative_move.w)) : fresh_rays[tile];
    map_out.Store(cell, result);
}
