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

struct LakeLight { float3 direction, illumination, sun; float mirror, shore; };

static inline LakeLight lake_light(LakeFragment in, constant View& view, constant SkyData& sky_colors,
                                   constant SunShadowData& sun, SunShadowMaps maps, constant LakeData& lake) {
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
    float open = sunlight(view, sun, maps, in.world, float3(0, 1, 0), view_depth(view, in.world));
    float3 sun_light = sky_colors.sun.rgb * open, sky_light = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float3 illumination = sky_light + sun_light * saturate(view.sun.y);
    float3 sun_shine = sun_light * gloss(normal, to_eye, view.sun.xyz, 0.12 + 0.2 * length(lake.wind.xy)) * saturate(dot(normal, view.sun.xyz));
    return { reflected, illumination, sun_shine, mirror, saturate(in.depth / 0.08) };
}

fragment float4 lake_fs(LakeFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, FOG_ARGS, LAKE_FRAGMENT_ARGS) {
    LakeLight light = lake_light(in, view, sky_colors, sun, SUN_SHADOW_MAPS, lake);
    float cover = 1 - exp(-in.depth / lake.clear_depth);
    float3 body = to_linear(mix(lake.shallow_color.rgb, lake.deep_color.rgb, cover)) * light.illumination;
    float3 shine = sky_to(view, sky_colors, light.direction) * light.mirror + light.sun;
    float opacity = saturate(cover + light.mirror) * light.shore;
    float4 color = float4(body * cover * (1 - light.mirror) * light.shore + shine * light.shore, opacity);
    return fogged(float4(misted(view, sky_colors, settings, in.world, color), color.a), fog, fog_levels, in.world);
}

// Adapt the engine's projected reflection trace to an above-water hit.
// Interpolate reverse depth in screen space. Alpha is confidence, with
// the sky filling misses, clipped rays and the edge of the viewport.
static inline float4 lake_reflection(constant View& view, LakeFragment surface, float3 way, float reach,
                                     texture2d<float> color, depth2d<float> depth) {
    float toward_eye = dot(way, view.back.xyz);
    float start_depth = view_depth(view, surface.world);
    if (toward_eye > 0) reach = min(reach, (start_depth - view.near_distance) / toward_eye);
    if (reach <= 0) return 0;
    float4 end = to_clip(view, surface.world + way * reach);
    if (end.w <= 0) return 0;
    float2 start = surface.position.xy;
    float2 travel = (end.xy / end.w * float2(0.5, -0.5) + 0.5) * view.size.xy - start;
    float2 exits = select(start, view.size.xy - start, travel > 0) / max(abs(travel), 1e-5);
    float limit = min(1.0, min(exits.x, exits.y));
    float span = max(abs(travel.x), abs(travel.y)) * limit;
    if (span < 2) return 0;
    uint count = min(48u, uint(ceil(span / 2)));
    float first = surface.position.z, last = end.z / end.w;
    float previous = 0;
    for (uint i = 1; i <= count; ++i) {
        float t = limit * i / count;
        float2 p = start + travel * t;
        if (any(p < 0) || any(p >= view.size.xy)) break;
        if (depth.read(uint2(p)) <= mix(first, last, t)) { previous = t; continue; }
        for (uint j = 0; j < 5; ++j) {
            float mid = (previous + t) * 0.5;
            float d = depth.read(uint2(start + travel * mid));
            if (d <= mix(first, last, mid)) previous = mid;
            else t = mid;
        }
        p = start + travel * t;
        uint2 pixel = uint2(p);
        float stored = depth.read(pixel);
        float gap = view.near_distance * (1 / mix(first, last, t) - 1 / max(stored, 1e-8));
        if (gap < 0 || gap > 0.15 || length(p - start) < 1.5) break;
        if (point_at(view, float2(pixel) + 0.5, stored).y < surface.world.y) break;
        float2 uv = p * view.size.zw, border = min(uv, 1 - uv);
        float confidence = smoothstep(0.0, 0.05, min(border.x, border.y)) * (1 - smoothstep(0.8, 1.0, t));
        return float4(color.read(pixel).rgb, confidence);
    }
    return 0;
}

// A reflected camera has already integrated the atmosphere along the
// whole reflected path. Only the submerged contribution needs surface mist.
static inline float4 planar_water(LakeFragment in, constant View& view, constant SkyData& sky_colors,
                                  constant RenderSettings& settings, constant SunShadowData& sun, SunShadowMaps maps,
                                  constant LightList& lamps, constant LakeData& lake, constant LakeOptics& optics,
                                  texture2d<float> reflection, float3 bed, float3 through, float path) {
    float3 p = in.world, delta = p - view.eye.xyz;
    float dist = length(delta);
    float3 ray = delta / dist;
    float footprint = dist / (view.pixels_per_meter_at_1m * max(0.055, -ray.y));
    float fade = (1 - smoothstep(0.03, 0.32, footprint)) * max(optics.plane.z, 0.0);
    float t = view.time;
    float2 place = p.xz - lake.wind * t;
    float s = 0.70 * grain_noise(float2(place.x * 2 + 0.41 * t, -place.y * 8.3 + t * 1.77))
            + 0.30 * grain_noise(float2(place.x * 4.4 + place.y * 1.1, place.y * 21.2 - t * 3.1));
    float k = grain_noise(float2(17 + place.x * 3.3 + place.y * 0.77 + t * 0.23, place.y * 6 + t * 0.99));
    float2 ripple = (float2(s, k) - 0.5) * fade + rain_ring_slope(p.xz, t, lake.rain, footprint);
    float3 n = normalize(float3(ripple.x * 0.27, 1, ripple.y * 0.35));
    float fresnel = 0.02 + 0.98 * pow(1 - saturate(-dot(n, ray)), 5.0);
    float2 uv = in.position.xy * view.size.zw;
    float2 mirror_uv = float2(uv.x, 1 - uv.y) + ripple * float2(0.075, 0.225);
    constexpr sampler tap(coord::normalized, address::clamp_to_edge, filter::linear);
    float4 hit = reflection.sample(tap, mirror_uv);
    float3 reflected = hit.rgb;
    if (hit.a < 1) {
        float3 direction = reflect(ray, n);
        float3 sky = settings.cloud_tint[0] >= 0 ? layered_sky(sky_colors, settings, direction) : sky_to(view, sky_colors, direction);
        reflected += (1 - hit.a) * sky;
    }
    float open = sunlight(view, sun, maps, p, float3(0, 1, 0), view_depth(view, p));
    float3 deep = to_linear(lake.deep_color.rgb) * (0.59 + 0.89 * s) * (0.37 + 0.63 * open);
    float3 foam = optics.foam.rgb * fade * smoothstep(0.72, 0.86, s);
    // The opaque copy already includes mist and lamp glow. Remove the
    // latter before transmission, then limit it to the nearer water depth.
    if (any(through > 0)) {
        bed -= lamp_halo(view, lamps, ray, dist + path, settings.lamp_halo);
        if (settings.mist_color[0] >= 0) {
            float3 mist(settings.mist_color[0], settings.mist_color[1], settings.mist_color[2]);
            bed = mist + (bed - mist) * exp(min(path * settings.mist_density, 8.0));
        }
    }
    float3 body = mix(misted(view, sky_colors, settings, p, float4(deep, 1)), bed, through);
    body += misted(view, sky_colors, settings, p, float4(foam, 0));
    float3 light = mix(body, reflected, fresnel) + lamp_halo(view, lamps, ray, dist, settings.lamp_halo);
    float shore = saturate(in.depth / 0.08);
    return float4(light * shore, shore);
}

static inline float3 lake_transmission(LakeFragment in, constant View& view, constant LakeData& lake,
                                       constant LakeOptics& optics, float stored, thread float& path) {
    path = 0;
    if (stored <= 0) return 0;
    path = max(0.0, length(point_at(view, in.position.xy, stored) - view.eye.xyz) - length(in.world - view.eye.xyz));
    return exp(-max(optics.extinction.rgb, 0.0) * (path / max(lake.clear_depth, 1e-3)));
}

// This variant has no depth attachment. It compares against the original
// depth texture and fetches the current HDR colour from the same pixel.
fragment float4 direct_planar_lake_fs(LakeFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, SETTINGS_ARGS,
                                      SUN_ARGS, FOG_ARGS, LAMP_ARGS, LAKE_FRAGMENT_ARGS, LAKE_OPTICS_ARGS, float4 current [[color(0)]]) {
    if (in.depth <= 0) discard_fragment();
    float stored = bed_depth.read(uint2(in.position.xy));
    if (stored > in.position.z || (optics.plane.w > 0 && view_depth(view, in.world) >= optics.plane.w)) discard_fragment();
    float path;
    float3 through = lake_transmission(in, view, lake, optics, stored, path);
    float4 color = planar_water(in, view, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lake, optics,
                                planar_color, current.rgb, through, path);
    return fogged(color, fog, fog_levels, in.world);
}

fragment float4 reflected_lake_fs(LakeFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, SETTINGS_ARGS,
                                  SUN_ARGS, FOG_ARGS, LAMP_ARGS, LAKE_FRAGMENT_ARGS, LAKE_OPTICS_ARGS) {
    if (in.depth <= 0) discard_fragment();
    uint2 pixel = uint2(in.position.xy);
    float stored = bed_depth.read(pixel);
    if (stored > in.position.z) discard_fragment();
    // Straight-through transmission along the camera ray. The two samples
    // use the same pixel centre and the same reverse-depth projection.
    float path;
    float3 through = lake_transmission(in, view, lake, optics, stored, path);
    if (optics.plane.y > 0 && abs(in.world.y - optics.plane.x) < 1e-4) {
        if (optics.plane.w > 0 && view_depth(view, in.world) >= optics.plane.w) discard_fragment();
        float4 color = planar_water(in, view, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lake, optics,
                                   planar_color, bed_color.read(pixel).rgb, through, path);
        return fogged(color, fog, fog_levels, in.world);
    }
    LakeLight light = lake_light(in, view, sky_colors, sun, SUN_SHADOW_MAPS, lake);
    float4 hit = lake_reflection(view, in, light.direction, optics.extinction.w, bed_color, bed_depth);
    // Copied light has already received atmospheric haze. Apply the camera
    // path only to the new contribution, separately in each channel.
    float3 transmitted = (1 - light.mirror) * through;
    float reflection = light.mirror * hit.a;
    float3 weight = (1 - light.mirror) * (1 - through);
    float3 deep = to_linear(lake.deep_color.rgb) * light.illumination;
    float3 added = deep * weight + light.sun + sky_to(view, sky_colors, light.direction) * (light.mirror - reflection);
    float3 haze = misted(view, sky_colors, settings, in.world, float4(0, 0, 0, 1));
    float3 fresh = misted(view, sky_colors, settings, in.world, float4(added, 0)) + haze * (1 - transmitted - reflection);
    float3 fog_color = fog.color_scale.rgb * (1 - transmitted - reflection);
    float3 result = mix(fresh, fog_color, fog_level(fog, fog_levels, in.world)) + transmitted * bed_color.read(pixel).rgb + reflection * hit.rgb;
    return float4(result * light.shore, light.shore);
}
