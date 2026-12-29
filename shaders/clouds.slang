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

// The stratus gradient ends at 0.3 and its base rises by at most
// 0.08. Cumulus cells can extend to the top of the volume.
[ForceInline] float cloud_ceiling() {
    return CLOUD_BASE + (cloud_frame.profile.z >= 1 ? 0.38 : 1.0) * CLOUD_THICKNESS;
}

// Low frequencies define a bank. Successively smaller Worley fields
// can only subtract from it, so search and self-shadow rays can omit
// the fine erosion. No source for the art weights or noise frequencies.
float cloud_density(float3 position, float detail, float lod, out float bulk, out float h) {
    bulk = 0;
    h = 0;
    float4 shape = cloud_frame.profile;
    // Height above the ground rises by d²/(2R) along a tangent.
    // At 30 km the fourth-order term is below a millimetre.
    float2 offset = position.xz - view.eye.xz;
    position.y += dot(offset, offset) / (2000 * GROUND_RADIUS);
    float height = (position.y - CLOUD_BASE) / CLOUD_THICKNESS;
    float top = shape.z > 0 ? shape.y : 1;
    if (height <= 0 || height >= 1) return 0;
    float amount = air.night_light.w;
    float mask = 1;
    if (shape.w > 0) {
        // Keep the painted columns fixed over the ground. Apply the
        // brush opacity after shaping so soft strokes remain visible.
        mask = saturate(sample_tile_base(coverage_map, position.xz / air.ground_color.w + 0.5).x * amount / shape.z);
        if (mask <= 0) return 0;
        amount = shape.z;
    }

    // Nubis 2017, slides 53-59. Sample the two coverage signals
    // and a continuous cloud type. Keep the weather texture layout
    // used by cirrus, reading the island field from the noise volume.
    float2 region = position.xz / WEATHER_PERIOD;
    float4 weather = sample_tile_base(weather_map, region);
    float4 islands = repeat_volume(cloud_noise, float3(region * 1.87, 0.37));
    bool deck = shape.z >= 1;
    bool storm = shape.z > 0 && top >= 1;
    float kind = saturate(0.5 + (weather.y - 0.5) * 1.65 + weather.z * 0.73);
    float type = deck ? 0 : storm ? 1 : (shape.z > 0 ? lerp(0.25, 1, kind) : kind);
    float footprints = lerp(weather.x, islands.x, type);
    float cover = saturate(0.345 + 0.43 * amount + 0.24 * (footprints - 0.5) + 0.41 * (weather.x - 0.5));
    if (shape.w > 0) cover = max(cover, 0.60);
    if (cover <= 0) return 0;

    // Two linear ramps per type. Stratus uses the slide 29 limits.
    // The other ranges and spatial variation have no source.
    float base = saturate(0.5 + weather.z) * (deck ? 0.08 : 0.16);
    float span = min(1 - base, lerp(0.3, 1, type));
    if (deck) span = top;
    h = (height - base) / span;
    if (h <= 0 || h >= 1) return 0;
    float shoulder = shape.z > 0 ? lerp(0.67, shape.x / top, type) : lerp(0.67, 0.40, type);
    float profile = saturate(h * span / 0.10) * saturate((1 - h) / (1 - shoulder));

    // Offset internal noise with wind. The weather map and a painted
    // mask stay in place. Schneider 2017, slides 45 and 47-50.
    float3 p = position;
    p.xz -= air.cloud_detail.xy + 500 * h * cloud_frame.lighting.yz;
    if (storm) cover = pow(cover, lerp(1, 0.5, saturate((h - 0.7) / 0.1)));

    // Slides 34-40. Remap rather than multiplying away the core.
    float4 n = repeat_volume(cloud_noise, p / (CLOUD_SHAPE_PERIOD * 0.72));
    // The last cone sample uses only the broadest field.
    float4 secondary = lod >= 1 ? float4(0) : repeat_volume(cloud_noise, p.zxy / 2870 + n.yzw * 0.20);
    float low = dot(n.yzw, float3(0.625, 0.25, 0.125));
    float primary = dot(n.xy, float2(0.44, 0.56));
    float billows = dot(secondary.xyz, float3(0.34, 0.47, 0.19));
    float baseNoise = lerp(0.52 * primary + 0.16 * low + 0.32 * billows, primary, saturate(lod));
    if (deck) baseNoise = lerp(baseNoise, 1, 0.44);
    float body = remap_cloud(baseNoise * profile, 1 - cover);
    if (body <= 0) return 0;
    // Use less erosion than the average used for shadows. The
    // three-step search needs a wider margin around thin wisps.
    float weight = mask * saturate(amount * 4);
    float meanCut = lerp(0.10, 0.30, type);
    if (lod < 0) return remap_cloud(body, meanCut * (cloud_frame.steps > 32 ? 0.25 : 0.52));
    bulk = weight * saturate(remap_cloud(body, meanCut) * 3.5);
    if (detail <= 0 || body >= 0.85) return bulk;

    // The higher Worley octaves erode the base shape. Use the
    // inverted field to expose billows towards the top of a bank.
    float3 fine = repeat_volume(cloud_noise, p / (CLOUD_ROUGH_SCALE * 0.39) + secondary.yzw * 0.16).yzw;
    float high = dot(fine, float3(0.625, 0.25, 0.125));
    float cut = lerp(high, 1 - high, saturate(h * 10)) * lerp(0.20, 0.48, type);
    float edge = remap_cloud(body, lerp(meanCut, cut, detail));
    if (edge > 0 && edge < 0.36 && detail > 0.5) {
        float3 small = repeat_volume(cloud_noise, p.yzx / 410 + fine * 0.12).yzw;
        edge = remap_cloud(edge, dot(1 - small, float3(0.14, 0.05, 0.03)) * (2 * detail - 1));
    }
    return weight * saturate(edge * lerp(3.5, 7, detail));
}

[ForceInline] float bulk_density(float3 point) {
    float bulk, rise;
    return cloud_density(point, 0, 0, bulk, rise);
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
    float3 step = slope * ((cloud_ceiling() - CLOUD_BASE) / 12);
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

// Schneider 2017, slides 80-85. The wider lobe supplies daylight
// away from the silver lining. No source for its strength or spread.
[ForceInline] float cloud_phase(float cosine) {
    return max(phase_lobe(cosine, 0.6), 0.45 * phase_lobe(cosine, 0.99 - 0.12));
}

// Schneider (2017), Ray-march optimizations. Five cone samples.
// The widening footprint drops successively finer noise octaves.
// No source for the spread or spacing. Keep the cone stable in world
// space so the terminator stays put on a camera turn.
[ForceInline] float cloud_light(float3 point, float3 direction, float phase, float detail) {
    // Offset about the incoming light axis.
    static const float3 offset[5] = {
        float3(0, 0, 0), float3(0.15, 0, -0.05), float3(-0.06, 0.12, 0.1),
        float3(-0.12, -0.08, -0.05), float3(0.08, 0.05, 0.14)
    };
    float depth = 0;
    float ceiling = cloud_ceiling();
    for (int i = 0; i < 5; i++) {
        float step = 48 << i;
        float along = 1.5 * step - 48;
        float3 center = point + direction * along;
        float2 delta = center.xz - view.eye.xz;
        float altitude = center.y + dot(delta, delta) / (2000 * GROUND_RADIUS);
        if (altitude - 0.19 * step > ceiling || altitude + 0.19 * step < CLOUD_BASE) break;
        float3 lateral = offset[i] - direction * dot(direction, offset[i]);
        float bulk, rise;
        float surface = i == 0 ? detail : (i == 1 ? 0.5 * detail : 0);
        depth += cloud_density(center + lateral * step, surface, saturate((i - 1) / 3.0), bulk, rise) * step;
    }
    float e = exp(-0.25 * depth * CLOUD_EXTINCTION);
    float e2 = e * e;
    return phase * max(e2 * e2, 0.7 * e);
}

// Each light sees its own horizon and extinction at this particle. A
// negative elevation can still light the base through a gap underneath.
[ForceInline] float3 direct_cloud_light(FarLight source, float phase, float3 direction, float3 point, float height, float place, float at, float detail) {
    float cosine = local_cosine(source, height, place, at);
    float visible = disc_above_horizon(place, cosine, source.radius);
    if (visible <= 0) return 0;
    // far_light includes pi for the air phase functions. phase_lobe already includes it.
    float3 beam = source.strength * (visible / PI) * transmittance_to_top(place, cosine);
    return beam * cloud_light(point, direction, phase, detail);
}

[ForceInline] float4 march_clouds(float3 eye, float3 direction, float first, float last, float jitter) {
    // Nubis (2017), Ray-March Optimizations. At Extreme the horizon
    // has 96 intervals, the zenith 54. Smaller tiers keep at least
    // their first 16. Coarse probes cost at most one iteration.
    float intervals = lerp(cloud_frame.steps, min(54.0, cloud_frame.steps), abs(direction.y));
    int samples = int(ceil(intervals));
    // Share one sequence of distances across each latitude and keep
    // the coarse probes aligned with it. The recurrence integrates a
    // regular grid in sqrt(distance + offset). No source for spacing.
    float pitch = (cloud_frame.steps <= 32 ? 17.5 : 23.0) / intervals;
    float skip = cloud_frame.steps >= 64 ? 3 : 2;
    float origin = floor(sqrt(2048 + first) / (pitch * skip)) * (pitch * skip);
    float cursor = max(0, origin * origin - 2048);
    float step = (2 * origin + pitch) * pitch;
    float slope = 2 * pitch * pitch;
    // Shallow rays starting in the layer must reach the next bank
    // even when wisps trigger short steps. Add up to 3 km over
    // a full sequence of short steps. No source for these distances.
    if (cloud_frame.steps > 32) {
        float grazing = smoothstep(4800, 12500, last - first) * (1 - smoothstep(0, 2500, first));
        slope += 6000 * grazing / (intervals * intervals);
    }
    int empty = 10;
    float height = camera_height();
    FarLight sun = far_light(air.sun_light.rgb, air.sun.xyz, SUN_RADIUS, direction);
    FarLight moon = far_light(air.moon_light.rgb, air.moon.xyz, air.moon.w, direction);
    float sun_phase = cloud_phase(sun.along), moon_phase = cloud_phase(moon.along);
    // Keep 04.5's sunlight rolloff independent of the moon, ambient,
    // aerial perspective and camera exposure. No source for the knee.
    sun_phase /= 1 + cloud_frame.lighting.x * max(sun_phase - 0.12, 0.0);
    // Discard only a light below half-float relative precision, when
    // the brighter disc is itself above the horizon. Keep twilight.
    float strongestSun = max(sun.strength.x, max(sun.strength.y, sun.strength.z));
    float strongestMoon = max(moon.strength.x, max(moon.strength.y, moon.strength.z));
    bool useMoon = sun.cosine < 0.1 || strongestMoon * 65536 > strongestSun;
    float3 sky = measured_colors[4].rgb;
    sky = lerp(sky, sky.ggg, 0.55);
    float3 light = 0;
    float through = 1, weighted_distance = 0, halfDepth = 0;
    const float fullDetailRange = 5400; // metres, no source
    for (int i = 0; i < samples && cursor < last; i++) {
        // March cheaply up to the bank. On a possible hit keep the
        // cursor at the near end and integrate short steps. A ray can
        // leave and re-enter the expensive path any number of times.
        float far = smoothstep(fullDetailRange, 23000, cursor);
        if (empty >= 10) {
            // Keep probes on the same grid and retrace a potential
            // hit from the start of the interval.
            float search = skip * (step + (skip - 1) * 0.5 * slope);
            float envelope, localHeight;
            if (cloud_density(eye + direction * (cursor + 0.5 * search), 0, -1, envelope, localHeight) <= 0) {
                cursor += search;
                step += slope * skip;
                continue;
            }
            empty = 0;
        }
        float ds = step;
        float split = (cloud_frame.steps <= 32 || cursor < fullDetailRange) ? 0.25 : 0;
        float distance = max(0, cursor + (lerp(0.5, jitter, 0.36) - split) * ds);
        cursor += ds;
        step += slope;
        float bulk, rise;
        // Integrate two halves for coarse steps and nearby erosion.
        // Evaluate lighting only once, at their centre of extinction.
        float resolve_detail = air.cloud_detail.z * (1 - 0.62 * far) * (1 - smoothstep(70.0, 200.0, ds * (1 - 2 * split)));
        float density = cloud_density(eye + direction * distance, resolve_detail, 0, bulk, rise);
        if (split > 0) {
            float b, h;
            float d = cloud_density(eye + direction * (distance + 0.5 * ds), resolve_detail, 0, b, h);
            float sum = density + d;
            if (sum > 0) {
                distance += 0.5 * ds * (d / sum);
                rise = saturate((density * rise + d * h) / sum);
                bulk = saturate((density * bulk + d * b) / sum);
            }
            density = 0.5 * sum;
        }
        float3 point = eye + direction * distance;
        density *= 1 - smoothstep(0.80, 1, i / intervals);
        if (density <= 0) {
            empty++;
            continue;
        }
        empty = 0;
        float at = distance / 1000;
        float place = height_after(height, direction.y, at);
        // Keep fill tied to this bank's local altitude and occlusion.
        float openness = saturate(1.0 - bulk + 0.32 * density);
        float3 incoming = sky * lerp(0.68 + 0.62 * air.ground_color.rgb, 1.68, rise) * lerp(0.80, 1.45, openness);
        // Nubis 2017 slides 90–92. Use local bulk density for the
        // in-scattering probability and reduce it near the cloud base.
        float depthPower = lerp(0.5, 2.0, saturate((rise - 0.3) / 0.55));
        float vertical = pow(lerp(0.1, 1.0, saturate((rise - 0.07) / 0.07)), 0.8);
        float probability = 0.05 + pow(max(0, bulk), depthPower);
        float scatter = probability * vertical;
        float3 beam = direct_cloud_light(sun, sun_phase, air.sun.xyz, point, height, place, at, resolve_detail);
        if (useMoon) beam += direct_cloud_light(moon, moon_phase, air.moon.xyz, point, height, place, at, resolve_detail);
        incoming += beam * (4.2 * scatter);
        float kept = exp(-density * CLOUD_EXTINCTION * ds);
        float weight = through * (1 - kept);
        light += weight * incoming;
        weighted_distance += weight * at;
        if (through > 0.5 && through * kept <= 0.5) halfDepth = at;
        through *= kept;
        if (through < 0.005) break; // Existing early exit, no source.
    }
    if (through >= 1) return float4(0, 0, 0, 1);

    // Nubis, slide 103. Integrate foreground air up to half opacity.
    // Thin edges that never reach it use the opacity-weighted depth
    // from Hillaire 2016, fig. 42. Blend across the crossing.
    // Budget one midpoint per Mie scale height up to the layer top.
    const int steps = int(ceil((CLOUD_BASE + CLOUD_THICKNESS) / (1000 * MIE_SCALE_HEIGHT)));
    float opacity = 1 - through;
    float visibleDepth = lerp(weighted_distance / opacity, halfDepth, smoothstep(0.50, 0.65, opacity));
    float interval = visibleDepth / steps;
    Walk path = { float3(0), float3(1) };
    for (int j = 0; j < steps; j++) {
        walk(path, sun, moon, height, direction.y, (j + 0.5) * interval, interval);
    }
    // sky_with_air already includes the entire air path in the gaps.
    float3 haze = path.light + air.night_light.rgb * (1 - path.through);
    // At ranges where a stratum spans most of a lobe, fade
    // unresolved contrast into the in-scattered sky.
    float resolved = 1 - smoothstep(4.0, 30.0, visibleDepth);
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

// Clip to the nearest visible part of the spherical shell. Use
// differences of heights to retain metre precision at Earth radius.
[ForceInline] float2 cloud_segment(float height, float y) {
    float top = cloud_ceiling();
    float radius = GROUND_RADIUS * 1000;
    float along = (radius + height) * y;
    float2 layers = float2(CLOUD_BASE, top);
    float2 rise = (layers - height) * (2 * radius + layers + height);
    float2 discriminant = along * along + rise;
    float2 chord = sqrt(max(0, discriminant));
    float2 near = abs(rise) / max(abs(along) + chord, 1e-4);
    if (discriminant.y <= 0 || (height >= top && y >= 0) || (height < CLOUD_BASE && y <= 0)) return float2(0);
    float first = height > top ? near.y : (height < CLOUD_BASE ? near.x : 0);
    float last = y < 0 && discriminant.x > 0 ? near.x : (y < 0 ? chord.y - along : near.y);
    return float2(first, min(30000.0, last));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_view_cs(uint2 cell : SV_DispatchThreadID) {
    uint2 at = cell * uint(cloud_frame.stride) + phase_offset();
    float3 direction = cloud_direction(at);
    float3 eye = view.eye.xyz + float3(0, air.moon_light.w * 1000, 0);
    float2 segment = cloud_segment(eye.y, direction.y);
    float4 result = float4(0, 0, 0, 1);
    // Keep the sub-interval offset fixed in the sky atlas.
    float jitter = feature(float3(at, 1), 4096).x;
    if (segment.x < segment.y) result = march_clouds(eye, direction, segment.x, segment.y, jitter);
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
