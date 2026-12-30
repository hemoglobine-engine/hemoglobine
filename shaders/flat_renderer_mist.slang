// The haze of the air. It hides what is far away in the colour of the sky. In a sky with air the haze of atmosphere.slang lies behind it, and `mist_density` is only fog.
#include "flat_renderer_data.slang"
#include "sky.slang"
#include "fog_medium.slang"

// Keep the same initial falloff as the grid. Low adds a squared distance
// term so that distant contrast tends to zero without a hard cutoff.
// No source for the factor of two. Weather and legacy mist stay exponential.
[ForceInline] float mist_kept(float distance) {
    float far = 2 * distance * settings.level_mist.x;
    return exp(-distance * settings.mist_density - far * far);
}

// A level specifies scattering albedo, not self-lit radiance. Approximate
// the upper hemisphere with the same sky fit as flat_renderer_ambient.
// Use isotropic sun scattering (1 / 4 pi) with the projected sun elevation.
[ForceInline] float3 level_mist_light() {
    float3 sky = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float3 sun = sky_colors.sun.rgb * (saturate(view.sun.y) / 12.56637061);
    return settings.mist_color.rgb * (0.5 * sky + sun);
}

// The fog of an isometric view grows along the ground from the focus, and low ground takes half as much again.
// `env_fog_factor` of SANG, sang/gpu_wgsl_env.blood:97 at commit 5d13ed9b, with a density per metre.
[ForceInline] float ground_fog_kept(float3 p) {
    float way = clamp(length(p.xz - settings.ground_fog.xy) - settings.ground_fog.z, 0, settings.ground_fog.w);
    float low = exp(-max(p.y - settings.ground_fog_medium.y, 0) * settings.ground_fog_medium.z);
    return exp(-settings.ground_fog_medium.x * way * (1 + 0.5 * low));
}

[ForceInline] float3 ground_fogged(float3 p, float4 light) {
    if (settings.ground_fog_medium.x <= 0) return light.rgb;
    return lerp(level_mist_light() * light.a, light.rgb, ground_fog_kept(p));
}

[ForceInline] float3 mist_light(float3 ray) {
    if (settings.level_mist.x > 0) return level_mist_light();
    return settings.mist_color.a > 0 ? settings.mist_color.rgb : sky_to(normalize(ray));
}

// The same with the haze of a sky with air.
[ForceInline] float air_kept(float3 p) {
    if (view.ortho_span > 0) return settings.ground_fog_medium.x > 0 ? ground_fog_kept(p) : 1;
    float kept = mist_kept(length(p - view.eye.xyz)) * fog_before(p).a;
    return has_air() ? kept * haze_before(p).a : kept;
}

[ForceInline] float3 misted(float3 p, float4 light) {
    if (view.ortho_span > 0) return ground_fogged(p, light);
    float3 ray = p - view.eye.xyz;
    float dist = length(ray), lost = 1 - mist_kept(dist);
    if (has_air()) {
        float4 haze = haze_before(p);
        light.rgb = light.rgb * haze.a + haze.rgb * light.a;
    }
    float3 behind = mist_light(float3(ray.x, max(ray.y, 0.02 * dist), ray.z));
    float3 distant = lerp(light.rgb, behind * light.a, lost);
    float4 volume = fog_before(p);
    return distant * volume.a + volume.rgb * light.a;
}
