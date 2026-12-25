// The haze of the air. It hides what is far away in the colour of the sky. flat_renderer_mist.slang holds the same for the shaders in Slang: change both.

// The share of the light that comes through.
static inline float mist_kept(constant RenderSettings& settings, float distance) { return exp(-distance * settings.mist_density); }

static inline float3 misted(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, float3 p, float4 light) {
    float3 ray = p - v.eye.xyz;
    float dist = length(ray), lost = 1 - mist_kept(settings, dist);
    return mix(light.rgb, sky_to(v, sky_colors, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}
