#include "flat_renderer_data.metal"
#include "flat_renderer_fog.metal"

static inline float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * (0.04 + 0.96 * pow(1 - lh, 5.0)) / max(4 * lh * lh, 0.2);
}

static inline float3 misted(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, float3 p, float4 light) {
    float3 ray = p - v.eye.xyz;
    float dist = length(ray), lost = 1 - exp(-dist * settings.mist_density);
    return mix(light.rgb, sky_to(v, sky_colors, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}

// The exposure of the last frame is divided out, so a flash has the same colour on the screen at each time of the day.
static inline float4 instance_light(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, texture2d<float> last_exposure, float3 p, float3 emissive, float4 flash) {
    float exposure = max(settings.exposure * last_exposure.read(uint2(0)).r, 0.05);
    float4 light = float4(mix(emissive, flash.rgb / exposure, flash.a), flash.a);
    return float4(misted(v, sky_colors, settings, p, light), light.a);
}

struct SurfacePoint { float3 p, n, color; float rough, glows; };

static inline float3 lit_color(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, constant SunShadowData& sun, SunShadowMaps sun_maps,
                               constant LightList& lamps, depth2d<float> lamp_map, SurfacePoint s, Open sky) {
    float3 p = s.p, n = s.n, ray = p - v.eye.xyz;
    float dist = length(ray), rough = s.rough;
    float3 to_eye = -ray / dist;
    float within = saturate(1 - 2.2 * sky.all), down = 0.5 - 0.5 * n.y;
    float3 day = sky_colors.sun.rgb * max(v.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float3 light = sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * n.y);
    float3 shine = 0;

    float facing = dot(n, v.sun.xyz);
    if (facing > 0) {
        float open = sunlight(v, sun, sun_maps, p + n * (1.5 * sun.static_texel * (1 - facing)), n, view_depth(v, p)) * smoothstep(0.0, 0.08, facing);
        light += sky_colors.sun.rgb * facing * open;
        shine += sky_colors.sun.rgb * facing * open * gloss(n, to_eye, v.sun.xyz, rough);
    }
    for (int i = 0; i < int(lamps.count); i++) {
        constant LightData& lamp = lamps.all[i];
        float3 r = p - lamp.position_range.xyz;
        float far = length(r);
        if (far >= lamp.position_range.w) continue;
        float3 to_lamp = -r / max(far, 1e-4), c = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, r, far);
        float on = saturate(dot(n, to_lamp));
        light += c * within * 0.10 * (0.6 + 0.4 * dot(n, to_lamp)) / (far * far + 2);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamps, lamp, lamp_map, r + n * (0.012 + 0.008 * far + 0.06 * sqrt(1 - on * on)));
        c *= on / (far * far + 0.15);
        light += c;
        shine += c * gloss(n, to_eye, to_lamp, rough);
    }
    float edge = pow(1 - saturate(dot(n, to_eye)), 5.0) * (1 - rough) * (1 - rough);
    shine += sky_to(v, sky_colors, reflect(-to_eye, n)) * sky.all * (0.04 * (1 - rough) + 0.6 * edge);

    return misted(v, sky_colors, settings, p, float4(s.color * light + shine + s.color * s.glows * settings.glow_strength, 1));
}

static inline SurfacePoint surface_point(float3 p, float3 n, float4 tint) {
    float kind = round(tint.a * 255);
    return { p, n, to_linear(tint.rgb), kind < 128 ? 1 - kind / 127 : 1, kind < 128 ? 0 : (kind - 128) / 127 };
}
