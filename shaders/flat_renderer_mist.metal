// The haze of the air. It hides what is far away in the colour of the sky. In a sky with air the haze of atmosphere.metal lies behind it, and `mist_density` is only fog. flat_renderer_mist.slang holds the same for the shaders in Slang: change both.

// The share of the light that comes through.
static inline float mist_kept(constant RenderSettings& settings, float distance) { return exp(-distance * settings.mist_density); }

// The same with the haze of a sky with air.
static inline float air_kept(constant View& v, Air air, constant RenderSettings& settings, float3 p) {
    float kept = mist_kept(settings, length(p - v.eye.xyz));
    return has_air(air) ? kept * haze_before(v, air.haze_volume, p).a : kept;
}

static inline float3 misted(constant View& v, constant SkyData& sky_colors, Air air, constant RenderSettings& settings, float3 p, float4 light) {
    float3 ray = p - v.eye.xyz;
    float dist = length(ray), lost = 1 - mist_kept(settings, dist);
    if (has_air(air)) {
        float4 haze = haze_before(v, air.haze_volume, p);
        light.rgb = light.rgb * haze.a + haze.rgb * light.a;
    }
    return mix(light.rgb, sky_to(v, sky_colors, air, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}
