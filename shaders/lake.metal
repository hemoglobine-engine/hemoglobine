#include "flat_renderer_lighting.metal"

struct LakeFragment { float4 position [[position]]; float3 world; float depth; };

vertex LakeFragment lake_vs(uint vertex_id [[vertex_id]], constant View& view [[buffer(VIEW_SLOT)]], LAKE_VERTEX_ARGS) {
    LakeFragment out;
    out.world = vertices[vertex_id].position.xyz;
    out.depth = vertices[vertex_id].position.w;
    out.position = to_clip(view, out.world);
    return out;
}

static inline float2 ripple_slope(float2 place, float time, float2 wind, float pixel_size) {
    const float2 directions[5] = { float2(0.8, 0.6), float2(-0.45, 0.893), float2(0.96, -0.28), float2(0.2, -0.98), float2(-0.87, -0.493) };
    float2 slope = 0;
    float frequency = 1.1, amplitude = 0.02 + 0.07 * length(wind);
    for (int i = 0; i < 5; i++) {
        float2 direction = normalize(directions[i] + 1.5 * wind);
        float phase = dot(place, direction) * frequency - time * sqrt(9.81 * frequency) + 3 * noise2(place * 0.35 * frequency + float(i) * 17);
        slope += direction * (cos(phase) * amplitude * (1 - smoothstep(0.8, 2.5, frequency * pixel_size)));
        frequency *= 1.9;
        amplitude *= 0.85;
    }
    return slope;
}

static inline float2 rain_ring_slope(float2 place, float time, float rain, float pixel_size) {
    float strength = rain * (1 - smoothstep(0.02, 0.08, pixel_size));
    if (strength <= 0) return 0;
    float2 slope = 0;
    for (int layer = 0; layer < 3; layer++) {
        float2 shifted = place * 2.5 + float(layer) * float2(5.2, 1.3), cell = floor(shifted);
        float start = hash21(cell + float(layer) * 31), cycle = time * 1.3 + start, age = fract(cycle);
        float2 center = 0.3 + 0.4 * float2(hash21(cell + floor(cycle)), hash21(cell.yx + floor(cycle) + 9)), offset = shifted - cell - center;
        float radius = length(offset), wave = (radius - age * 0.3) * 40;
        slope += offset / max(radius, 1e-3) * sin(wave) * exp(-wave * wave * 0.15) * (1 - age);
    }
    return slope * strength * 0.35;
}

fragment float4 lake_fs(LakeFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, AIR_ARGS, SETTINGS_ARGS, SUN_ARGS, FOG_ARGS, LAKE_FRAGMENT_ARGS) {
    if (in.depth <= 0) discard_fragment();
    float3 ray = in.world - view.eye.xyz;
    float distance = length(ray);
    float3 to_eye = -ray / distance;
    float pixel_size = distance / (view.pixels_per_meter_at_1m * max(abs(to_eye.y), 0.05));
    float2 slope = ripple_slope(in.world.xz, view.time, lake.wind.xy, pixel_size) + rain_ring_slope(in.world.xz, view.time, lake.rain, pixel_size);
    float3 normal = normalize(float3(-slope.x, 1, -slope.y));
    float facing = saturate(dot(normal, to_eye)), mirror = 0.02 + 0.98 * pow(1 - facing, 5.0);
    float3 reflected = reflect(-to_eye, normal);
    reflected.y = abs(reflected.y);
    float open = sunlight(view, sun, SUN_SHADOW_MAPS, in.world, float3(0, 1, 0), view_depth(view, in.world)) * light_under_clouds(view, AIR, in.world);
    float3 sun_light = sky_colors.sun.rgb * open, sky_light = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float cover = 1 - exp(-in.depth / lake.clear_depth);
    float3 body = to_linear(mix(lake.shallow_color.rgb, lake.deep_color.rgb, cover)) * (sky_light + sun_light * saturate(view.sun.y));
    float3 shine = sky_to(view, sky_colors, AIR, reflected) * mirror + sun_light * gloss(normal, to_eye, view.sun.xyz, 0.12 + 0.2 * length(lake.wind.xy)) * saturate(dot(normal, view.sun.xyz));
    float shore = saturate(in.depth / 0.08), opacity = saturate(cover + mirror) * shore;
    float4 color = float4(body * cover * (1 - mirror) * shore + shine * shore, opacity);
    return fogged(float4(misted(view, sky_colors, AIR, settings, in.world, color), color.a), fog, fog_levels, in.world);
}
