#include "flat_renderer_data.metal"
#include "flat_renderer_fog.metal"

// Stable integer lattice for layered water, clouds and emissive grain.
static inline float grain_hash(uint2 p) {
    uint x = p.x * 374761393u + p.y * 668265263u + 7u * 2147483647u;
    x = (x ^ (x >> 13)) * 1274126177u;
    x = (x ^ (x >> 15)) * 1103515245u;
    return float((x ^ (x >> 16)) & 65535u) / 65535.0;
}

static inline float grain_noise(float2 p) {
    p += 1024.0;
    uint2 q = uint2(int2(floor(p)));
    float2 f = smoothstep(0.0, 1.0, fract(p));
    return mix(mix(grain_hash(q), grain_hash(q + uint2(1, 0)), f.x),
               mix(grain_hash(q + uint2(0, 1)), grain_hash(q + uint2(1, 1)), f.x), f.y);
}

static inline float3 layered_sky(constant SkyData& sky, constant RenderSettings& settings, float3 ray) {
    float k = max(0.05, ray.y + 0.19);
    float cloud = 0.63 * grain_noise(ray.xz * float2(2.4, 4.8) / k + float2(18, 0))
                + 0.37 * grain_noise(ray.xz * float2(4.7, 12.7) / k);
    float3 base = mix(sky.horizon.rgb, sky.zenith.rgb, smoothstep(-0.09, 0.69, ray.y));
    float3 tint(settings.cloud_tint[0], settings.cloud_tint[1], settings.cloud_tint[2]);
    return mix(base, tint * (0.46 + 1.1 * cloud), smoothstep(0.33, 0.66, cloud));
}

static inline float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * (0.04 + 0.96 * pow(1 - lh, 5.0)) / max(4 * lh * lh, 0.2);
}

static inline float3 misted(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, float3 p, float4 light, bool tinted = false) {
    float3 ray = p - v.eye.xyz;
    float dist = length(ray), lost = 1 - exp(-dist * settings.mist_density);
    if (tinted || settings.mist_color[0] >= 0) {
        float3 tint = float3(settings.mist_color[0], settings.mist_color[1], settings.mist_color[2]);
        float elevation = saturate(ray.y / max(dist, 1e-6));
        return mix(light.rgb, tint * max(0.0, 1 + settings.mist_lift * elevation) * light.a, lost);
    }
    return mix(light.rgb, sky_to(v, sky_colors, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}

// The exposure of the last frame is divided out, so a flash has the same colour on the screen at each time of the day.
static inline float4 instance_light(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, texture2d<float> last_exposure, float3 p, float3 emissive, float4 flash) {
    if (flash.a == 0 && all(emissive == 0)) return 0;
    float exposure = max(settings.exposure * last_exposure.read(uint2(0)).r, 0.05);
    float4 light = float4(mix(emissive, flash.rgb / exposure, flash.a), flash.a);
    return float4(misted(v, sky_colors, settings, p, light), light.a);
}

struct SurfacePoint { float3 p, n, color; float rough, glows; };

// A hemisphere centred on the horizon. A positive rise darkens the lowest
// band of the scene, measured in metres above the chosen base height.
static inline float3 diffuse_fill(constant SkyData& sky, constant RenderSettings& settings, SurfacePoint s, bool explicit_fill = false) {
    float3 light = mix(sky.ground.rgb, sky.zenith.rgb, 0.5 + 0.5 * s.n.y) + settings.fill_light;
    if (explicit_fill || settings.diffuse_ambient[0] >= 0) {
        float3 ambient(settings.diffuse_ambient[0], settings.diffuse_ambient[1], settings.diffuse_ambient[2]);
        float3 lift(settings.diffuse_lift[0], settings.diffuse_lift[1], settings.diffuse_lift[2]);
        light = max(ambient + lift * s.n.y, 0.0);
    }
    if (settings.diffuse_rise > 0) light *= 0.71 + 0.29 * smoothstep(0.0, settings.diffuse_rise, s.p.y - settings.diffuse_base);
    return light;
}

// An omnidirectional emitter has a bright core and a soft surround.
// Both limits are on the same ray. Compute the radial falloff once,
// then test each light against the surface and the bed independently.
struct LampHalos { float3 surface, bed; };

static inline LampHalos lamp_halos(constant View& v, constant LightList& lamps, float3 ray, float distance, float bed_distance, float strength) {
    if (strength <= 0) return {0, 0};
    float3 glow = 0, bed = 0;
    #pragma clang loop unroll(full)
    for (int i = 0; i < int(sizeof(lamps.all) / sizeof(LightData)); ++i) {
        if (i >= int(lamps.count)) continue;
        constant LightData& lamp = lamps.all[i];
        if (lamp.is_omnidirectional < 0.5 || lamp.direction_cone.w != LIGHT_NO_CONE) continue;
        float3 offset = lamp.position_range.xyz - v.eye.xyz;
        float along = dot(offset, ray);

        float3 radial = offset - ray * along;
        float r2 = dot(radial, radial);
        // The narrow Gaussian is the fifth power of the wide one.
        float w = exp(-1.8 * r2), w2 = w * w;
        float3 energy = lamp.color.rgb * (w * (0.029 + 0.128 * w2 * w2));
        glow += (along >= 0 && along <= distance + 0.21) ? energy : float3(0);
        bed += (along >= 0 && along <= bed_distance + 0.21) ? energy : float3(0);
    }
    return { glow * (strength * lamps.night), bed * (strength * lamps.night) };
}

static inline float3 lamp_halo(constant View& v, constant LightList& lamps, float3 ray, float distance, float strength) {
    return lamp_halos(v, lamps, ray, distance, distance, strength).surface;
}

static inline float3 diffuse_emission(SurfacePoint s, float3 to_eye, float time, constant RenderSettings& settings) {
    if (settings.emission_pulse > 0 && s.glows >= 1) {
        float gain = 0.79 + 0.56 * abs(dot(s.n, to_eye)) + 0.15 * sin(2.7 * time);
        return s.color * settings.emission_pulse * gain;
    }
    float3 light = s.color * s.glows * settings.glow_strength;
    if (settings.emission_noise > 0) {
        float wave = grain_noise(float2(s.p.x * 11 + s.p.z * 7.3, s.p.y * 4.1 - time * 4.8));
        light *= mix(1.0, 0.50 + 1.31 * wave, saturate(settings.emission_noise));
    }
    return light;
}

static inline float point_open(constant LightList& lamps, constant LightData& lamp, depth2d<float> map, float3 r, bool full_faces) {
    float3 a = abs(r);
    float distance = max(max(a.x, a.y), a.z);
    if (distance < 2 * LIGHT_SHADOW_NEAR) return 1;
    // Preserve the Y, X, Z tie order on cube edges.
    bool y = a.y == distance, x = a.x == distance;
    if (!full_faces && y && r.y > 0 && lamp.is_omnidirectional < 0.5) return 1;
    uint index = uint(lamp.first_shadow_cell) + (y ? (r.y > 0 ? 5 : 0) : x ? (r.x > 0 ? 1 : 2) : (r.z > 0 ? 3 : 4));
    float2 face = y ? float2(r.x, r.y > 0 ? -r.z : r.z)
                    : float2(x ? (r.x > 0 ? r.z : -r.z) : (r.z > 0 ? -r.x : r.x), -r.y);
    // The padded 1.02 face leaves over seven texels at each edge,
    // wider than the four bilinear comparisons, even at a face seam.
    float scale = distance * lamp.shadow_tan_half;
    float2 grid = float2(LIGHT_SHADOW_CELLS.x, lamps.reserved > 0 ? lamps.reserved : LIGHT_SHADOW_CELLS.y);
    uint cols = uint(LIGHT_SHADOW_CELLS.x);
    float2 uv = (float2(index % cols, index / cols) + 0.5 + face * (0.5 / scale)) / grid;
    float2 radius = clamp(0.006 / distance, 0.75 * lamps.uv_texel, 2 * lamps.uv_texel) / grid;
    float z = LIGHT_SHADOW_NEAR / max(distance - 0.004 - 3 * scale * lamps.uv_texel, LIGHT_SHADOW_NEAR);
    constexpr sampler tap(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 opposite = float2(radius.x, -radius.y);
    return 0.25 * (map.sample_compare(tap, uv - radius, z) + map.sample_compare(tap, uv + radius, z)
                 + map.sample_compare(tap, uv - opposite, z) + map.sample_compare(tap, uv + opposite, z));
}

static inline void add_point_light(thread float3& light, constant LightList& lamps, constant LightData& lamp,
                                   depth2d<float> lamp_map, float3 p, float3 n, bool full_faces) {
    float3 r = p - lamp.position_range.xyz;
    float squared = dot(r, r), range = lamp.position_range.w;
    if (range <= 0 || squared >= range * range || dot(n, r) >= 0) return;
    float on = saturate(dot(n, -r) * rsqrt(squared + 0.0001));
    float fade = 1 - squared / (range * range);
    if (lamp.first_shadow_cell >= 0) {
        float offset = 0.006 + 0.004 * sqrt(squared) + 0.016 * sqrt(1 - on * on);
        on *= point_open(lamps, lamp, lamp_map, r + n * offset, full_faces);
    }
    float3 c = lamp.color.rgb * lamps.night * (fade * fade);
    light += c * (on / (squared + 0.22));
}

static inline float3 lit_color(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, constant SunShadowData& sun, SunShadowMaps sun_maps,
                               constant LightList& lamps, depth2d<float> lamp_map, SurfacePoint s, Open sky, float contact = 1.0, bool points_only = false, bool static_points = false,
                               bool bounded = false, texture2d<float> bounds = {}) {
    float3 p = s.p, n = s.n, ray = p - v.eye.xyz;
    float dist = length(ray), rough = s.rough;
    float3 to_eye = -ray / dist;
    float within = saturate(1 - 2.2 * sky.all), down = 0.5 - 0.5 * n.y;
    float3 day = sky_colors.sun.rgb * max(v.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    bool diffuse = points_only || settings.diffuse_lighting > 0;
    if (diffuse && s.glows > 0)
        return misted(v, sky_colors, settings, p, float4(diffuse_emission(s, to_eye, v.time, settings) * contact, 1), static_points);
    float3 light = diffuse ? diffuse_fill(sky_colors, settings, s, static_points) :
        sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * n.y);
    float3 shine = 0;

    float facing = dot(n, v.sun.xyz);
    if (facing > 0) {
        // The fine static map already offsets each comparison on the receiver plane.
        float3 receiver = sun.static_uv_texel < sun.uv_texel ? p : p + n * (1.5 * sun.static_texel * (1 - facing));
        float depth = view_depth(v, p);
        float open;
        if (static_points) {
            StaticShadowPoint point = static_shadow_point(v, sun, receiver, n, depth);
            open = bounded ? bounded_sunlight(sun, sun_maps.static_map, point, bounds) : static_sunlight(sun, sun_maps.static_map, point);
        } else open = sunlight(v, sun, sun_maps, receiver, n, depth);
        if (!diffuse) open *= smoothstep(0.0, 0.08, facing);
        light += sky_colors.sun.rgb * facing * open;
        if (!diffuse) shine += sky_colors.sun.rgb * facing * open * gloss(n, to_eye, v.sun.xyz, rough);
        else if (rough < 0.5 && open > 0) {
            float3 halfway = v.sun.xyz + to_eye;
            float alignment = dot(n, halfway) * rsqrt(max(dot(halfway, halfway), 1e-8));
            shine = sky_colors.sun.rgb * (2 * open * pow(saturate(alignment), 25.0));
        }
    }
    if (points_only) {
        // Subtract before scaling, matching the CPU even far from the origin.
        uint cell = uint(clamp(dot(lamps.axis.xyz, p - lamps.axis.w), 0.0, 63.0));
        uint mask = lamps.masks[cell];
        // Constant indices let Metal schedule independent point-shadow reads
        // together. Bound the unrolled code and keep the sparse loop for
        // the rest of the list, in the original accumulation order.
        if (static_points) {
            constexpr uint batch = 8;
            #pragma clang loop unroll(full)
            for (uint i = 0; i < batch; ++i) {
                if (mask & (1u << i)) add_point_light(light, lamps, lamps.all[i], lamp_map, p, n, true);
            }
            mask &= ~((1u << batch) - 1u);
        }
        while (mask) {
            uint i = ctz(mask);
            mask &= mask - 1;
            add_point_light(light, lamps, lamps.all[i], lamp_map, p, n, static_points);
        }
    } else for (int i = 0; i < int(lamps.count); i++) {
        constant LightData& lamp = lamps.all[i];
        float3 r = p - lamp.position_range.xyz;
        float far = length(r);
        if (far >= lamp.position_range.w) continue;
        float squared = dot(r, r);
        float3 to_lamp = -r / (diffuse ? sqrt(squared + 0.0001) : max(far, 1e-4));
        float on = saturate(dot(n, to_lamp));
        float attenuation;
        if (diffuse && lamp.direction_cone.w == LIGHT_NO_CONE) {
            float fade = saturate(1 - squared / (lamp.position_range.w * lamp.position_range.w));
            attenuation = fade * fade;
        } else attenuation = lamp_attenuation(lamp, r, far);
        float3 c = lamp.color.rgb * lamps.night * attenuation;
        if (!diffuse) light += c * within * 0.10 * (0.6 + 0.4 * dot(n, to_lamp)) / (far * far + 2);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamps, lamp, lamp_map, r + n * (0.012 + 0.008 * far + 0.06 * sqrt(1 - on * on)));
        c *= on / (diffuse ? squared + 0.22 : far * far + 0.15);
        light += c;
        if (!diffuse) shine += c * gloss(n, to_eye, to_lamp, rough);
    }
    if (!diffuse) {
        float edge = pow(1 - saturate(dot(n, to_eye)), 5.0) * (1 - rough) * (1 - rough);
        shine += sky_to(v, sky_colors, reflect(-to_eye, n)) * sky.all * (0.04 * (1 - rough) + 0.6 * edge);
    }

    return misted(v, sky_colors, settings, p, float4((s.color * light + shine + s.color * s.glows * settings.glow_strength) * contact, 1), static_points);
}

static inline SurfacePoint surface_point(float3 p, float3 n, float4 tint) {
    float kind = round(tint.a * 255);
    return { p, n, to_linear(tint.rgb), kind < 128 ? 1 - kind / 127 : 1, kind < 128 ? 0 : (kind - 128) / 127 };
}
