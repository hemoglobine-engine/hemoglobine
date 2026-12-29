// The haze of the air. It hides what is far away in the colour of the sky. In a sky with air the haze of atmosphere.slang lies behind it, and `mist_density` is only fog.
#include "flat_renderer_data.slang"
#include "sky.slang"
#include "fog_medium.slang"

// The share of the light that comes through.
[ForceInline] float mist_kept(float distance) { return exp(-distance * settings.mist_density); }

// The same with the haze of a sky with air.
[ForceInline] float air_kept(float3 p) {
    if (view.ortho_span > 0) return 1;
    float kept = mist_kept(length(p - view.eye.xyz)) * fog_before(p).a;
    return has_air() ? kept * haze_before(p).a : kept;
}

[ForceInline] float3 misted(float3 p, float4 light) {
    if (view.ortho_span > 0) return light.rgb;
    float3 ray = p - view.eye.xyz;
    float dist = length(ray), lost = 1 - mist_kept(dist);
    if (has_air()) {
        float4 haze = haze_before(p);
        light.rgb = light.rgb * haze.a + haze.rgb * light.a;
    }
    float3 behind = settings.mist_color.a > 0 ? settings.mist_color.rgb : sky_to(normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z)));
    float3 distant = lerp(light.rgb, behind * light.a, lost);
    float4 volume = fog_before(p);
    return distant * volume.a + volume.rgb * light.a;
}
