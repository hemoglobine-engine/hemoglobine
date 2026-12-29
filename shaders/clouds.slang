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
static const float CLOUD_EXTINCTION = 0.017;

// Low frequencies define a bank. Successively smaller Worley fields
// can only subtract from it, so search and self-shadow rays can omit
// the fine erosion. No source for the art weights or noise frequencies.
[ForceInline] float cloud_density(float3 position, float detail, float lod, out float bulk) {
    bulk = 0;
    float4 shape = cloud_frame.profile;
    float height = (position.y - CLOUD_BASE) / CLOUD_THICKNESS;
    float top = shape.z > 0 ? shape.y : 1;
    if (height <= 0 || height >= top) return 0;
    float amount = air.night_light.w;
    float mask = 1;
    if (shape.w > 0) {
        // Keep the painted columns fixed over the ground. Apply the
        // brush opacity after shaping so soft strokes remain visible.
        mask = saturate(sample_tile_base(coverage_map, position.xz / air.ground_color.w + 0.5).x * amount / shape.z);
        if (mask <= 0) return 0;
        amount = shape.z;
    }

    position.xz -= air.cloud_detail.xy;
    float2 weather = shape.w > 0 ? float2(0.5) : sample_tile_base(weather_map, position.xz / WEATHER_PERIOD).xy;
    if (shape.z <= 0) top = lerp(0.36, 1.0, weather.y);
    float h = height / top;
    if (h >= 1) return 0;
    bool deck = shape.z >= 1;
    bool storm = shape.z > 0 && top >= 1;
    float shoulder = shape.z > 0 ? shape.x / top : 0.34;
    float cover = saturate(0.346 + 0.41 * amount + (weather.x - 0.5) * 0.51 + (weather.y - 0.5) * 0.18);
    if (shape.w > 0) cover = max(cover, 0.60);
    if (storm) {
        // Nubis (2017), anvil expansion and shear near the top.
        cover = lerp(cover, sqrt(cover), smoothstep(0.7, 0.8, h));
        position.x += 940 * h * h;
    }
    float3 p = position;
    if (deck) p.xz *= float2(0.46, 1.35);
    else if (shape.z > 0 && top == 0.5) p.xz *= 1.13;
    p.y = CLOUD_BASE + (p.y - CLOUD_BASE) * (deck ? 1.2 : 0.92);

    float4 n = repeat_volume(cloud_noise, p / CLOUD_SHAPE_PERIOD);
    // Drop the finer octaves as the light cone widens. Keep a larger
    // search envelope when probing a group of intervals.
    float rounded = dot(n.yzw, float3(0.63, 0.26, 0.11));
    float body = 0.38 * n.x + 0.62 * lerp(rounded, n.y, saturate(lod));
    if (deck) body = lerp(body, 1, 0.42);
    // Big domes establish the mass. The next octave shares the same
    // envelope but displaces the base, cap and sides in three dimensions.
    float taper = smoothstep(shoulder * 0.8, 1, h);
    float envelope = body + cover - 1;
    if (envelope < -0.24) return 0;
    float3 q = p.zxy / 3460 + n.yzw * 0.17;
    float4 lobe = repeat_volume(cloud_noise, q);
    float mass = dot(lobe.xyz - 0.5, float3(0.11, 0.32, 0.12));
    float relief = deck ? 0.28 : 1.0;
    float floorHeight = 0.12 + relief * (lobe.x - 0.5) * 0.095;
    float crown = 1 - 0.42 * smoothstep(0.4, 0.91, n.x * 0.55 + lobe.y * 0.45);
    body += mass * relief;
    body -= (storm ? 0.32 : 0.39) * taper * crown;
    body -= 0.50 * (1 - smoothstep(0, floorHeight, h));
    if (lod < 0) body -= 0.035;
    float boundary = body - (1 - cover);
    if (boundary <= 0) return 0;
    float profile = smoothstep(0, 0.085, h) * (1 - smoothstep(0.82, 1, h));
    float weight = mask * profile * saturate(amount * 4);
    // Match the mean erosion on light and shadow rays. The search
    // envelope is deliberately wider than any of the detailed lobes.
    float meanErosion = deck ? 0.055 : 0.184;
    bulk = weight * saturate((boundary - (lod < 0 ? 0 : meanErosion)) * 9);
    if (detail <= 0 || boundary >= 0.52) return bulk;

    // Folds in the surface follow the moving volume. A second octave
    // is confined to the transition between empty and opaque.
    float3 uv = p.zxy / (CLOUD_ROUGH_SCALE * 0.40) + lobe.yzw * 0.21;
    float3 fine = repeat_volume(cloud_noise, uv).yzw;
    float erosion = dot(1 - fine, float3(0.68, 0.23, 0.09));
    float edge = boundary - lerp(meanErosion, (deck ? 0.11 : 0.285) * erosion, detail);
    if (edge <= 0) return 0;
    if (!deck && edge < 0.20 && detail > 0.45) {
        float3 rough = repeat_volume(cloud_noise, p / 363 + fine * 0.12).yzw;
        edge -= 0.068 * detail * smoothstep(0.45, 0.72, detail) * dot(1 - rough, float3(0.6, 0.3, 0.1));
    }
    return weight * saturate(edge * lerp(9, 21, detail));
}

[ForceInline] float bulk_density(float3 point) {
    float bulk;
    return cloud_density(point, 0, 0, bulk);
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

// Schneider (2017), Ray-march optimizations. Five cone samples.
// The widening footprint drops successively finer noise octaves.
// No source for the spread or spacing. Keep the cone stable in world
// space so the terminator stays put on a camera turn.
[ForceInline] float cloud_light(float3 point, float3 direction, float3 phase, float detail) {
    // Offset about the incoming light axis.
    static const float3 offset[5] = {
        float3(0, 0, 0), float3(0.15, 0, -0.05), float3(-0.06, 0.12, 0.1),
        float3(-0.12, -0.08, -0.05), float3(0.08, 0.05, 0.14)
    };
    float depth = 0;
    float ceiling = CLOUD_BASE + CLOUD_THICKNESS * (cloud_frame.profile.z > 0 ? cloud_frame.profile.y : 1);
    for (int i = 0; i < 5; i++) {
        float step = 48 << i;
        float along = 1.5 * step - 48;
        float3 center = point + direction * along;
        if (center.y - 0.18 * step > ceiling || center.y + 0.18 * step < CLOUD_BASE) break;
        float3 lateral = offset[i] - direction * dot(direction, offset[i]);
        float bulk;
        float surface = i < 2 ? detail : 0;
        depth += cloud_density(center + lateral * step, surface, saturate((i - 1) / 3.0), bulk) * step;
    }
    // The three orders use the same optical depth. Two squares
    // reconstruct the other exponentials from the weakest extinction.
    float e = exp(-0.25 * depth * CLOUD_EXTINCTION);
    float e2 = e * e;
    return dot(phase, float3(e2 * e2, e2, e));
}

// Each light sees its own horizon and extinction at this particle. A
// negative elevation can still light the base through a gap underneath.
[ForceInline] float3 direct_cloud_light(FarLight source, float3 phase, float3 direction, float3 point, float height, float place, float at, float detail) {
    float cosine = local_cosine(source, height, place, at);
    float visible = disc_above_horizon(place, cosine, source.radius);
    if (visible <= 0) return 0;
    // far_light includes pi for the air phase functions. phase_lobe already includes it.
    float3 beam = source.strength * (visible / PI) * transmittance_to_top(place, cosine);
    return beam * cloud_light(point, direction, phase, detail);
}

[ForceInline] float4 march_clouds(float3 eye, float3 direction, float first, float last) {
    // Nubis (2017), Ray-March Optimizations. At Extreme the horizon
    // has 96 intervals, the zenith 54. Smaller tiers keep at least
    // their first 16. Coarse probes span at most one shape texel.
    float intervals = lerp(cloud_frame.steps, min(54.0, cloud_frame.steps), abs(direction.y));
    int samples = int(ceil(intervals));
    float spacing = (last - first) / intervals;
    float fineStep = min(spacing, 1820.0 / cloud_frame.steps);
    float cursor = first;
    int empty = 10;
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
    sky = lerp(sky, sky.ggg, 0.62);
    float3 light = 0;
    float through = 1, weighted_distance = 0;
    for (int i = 0; i < samples && cursor < last; i++) {
        // March cheaply up to the bank. On a possible hit keep the
        // cursor at the near end and integrate short steps. A ray can
        // leave and re-enter the expensive path any number of times.
        float far = smoothstep(5400, 23000, cursor);
        // Reserve enough of the remaining budget to reach the back
        // of the bank. Spend the smallest intervals on the near face.
        float remaining = last - cursor;
        float average = remaining / max(1, intervals - i);
        float step = min(remaining, max(fineStep * (1 + 3 * far), average * lerp(0.42, 1.0, smoothstep(0.25, 0.8, i / intervals))));
        if (empty >= 10) {
            float search = min(remaining, max(average, min(175, 4 * step)));
            float envelope;
            if (cloud_density(eye + direction * (cursor + 0.5 * search), 0, -1, envelope) <= 0) {
                cursor += search;
                continue;
            }
            empty = 0;
        }
        float distance = cursor + 0.5 * step;
        cursor += step;
        float3 point = eye + direction * distance;
        float bulk;
        float resolve_detail = air.cloud_detail.z * (1 - 0.62 * far) * (1 - smoothstep(90.0, 300.0, step));
        float density = cloud_density(point, resolve_detail, 0, bulk);
        if (density <= 0) {
            empty++;
            continue;
        }
        empty = 0;
        float at = distance / 1000;
        float place = height_after(height, direction.y, at);
        // Approximate diffuse fill between ground-reflected sky at the
        // base and the unobstructed hemisphere at the top.
        float level = (point.y - CLOUD_BASE) / CLOUD_THICKNESS;
        // Skylight fills the shadowed side, with a cooler base and a
        // brighter exposed crown. No source for these artistic weights.
        float rise = saturate(level / (cloud_frame.profile.z > 0 ? cloud_frame.profile.y : 1));
        float openness = saturate(1.0 - bulk + 0.32 * density);
        float3 incoming = sky * lerp(0.72 + 0.62 * air.ground_color.rgb, 1.52, rise) * lerp(0.80, 1.45, openness);
        // Nubis 2017 slides 90–92. Use local bulk density for the
        // in-scattering probability and reduce it near the cloud base.
        float depthPower = lerp(0.5, 2.0, saturate((rise - 0.3) / 0.55));
        float vertical = pow(lerp(0.1, 1.0, saturate((rise - 0.07) / 0.07)), 0.8);
        float scatter = (0.48 + 0.52 * pow(lerp(bulk, density, 0.4), depthPower)) * (0.48 + 0.52 * vertical);
        float3 beam = direct_cloud_light(sun, sun_phase, air.sun.xyz, point, height, place, at, resolve_detail);
        beam += direct_cloud_light(moon, moon_phase, air.moon.xyz, point, height, place, at, resolve_detail);
        incoming += beam * (1.78 * scatter);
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
    // At ranges where a stratum spans most of a lobe, fade
    // unresolved contrast into the in-scattered sky.
    float resolved = 1 - smoothstep(4.0, 30.0, weighted_distance / opacity);
    return float4((path.through * light + opacity * haze) * resolved, 1 - opacity * resolved);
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
    return float2(max(0.0, min(bottom, top)), min(30000.0, max(bottom, top)));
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
