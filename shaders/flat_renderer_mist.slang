// The haze of the air. It hides what is far away in the colour of the sky. flat_renderer_mist.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_data.slang"
#include "sky.slang"

// The share of the light that comes through.
[ForceInline] float mist_kept(float distance) { return exp(-distance * settings.mist_density); }

[ForceInline] float3 misted(float3 p, float4 light) {
    float3 ray = p - view.eye.xyz;
    float dist = length(ray), lost = 1 - mist_kept(dist);
    return lerp(light.rgb, sky_to(normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}
