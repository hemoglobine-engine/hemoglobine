// How a surface answers to a light that arrives. flat_renderer_reflection.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_surface.slang"

// `direction` leads to the light. `color` is what reaches the surface, so the distance, the shadow and the angle are in it already.
struct ArrivingLight { float3 direction, color; };

// The colour of the surface is in `shine` already, but not in `diffuse`.
struct ReflectedLight { float3 diffuse, shine; };

[ForceInline] float3 direction_to_eye(float3 position) {
    float3 ray = position - view.eye.xyz;
    return -ray / length(ray);
}

[ForceInline] float fresnel(float cosine) { return 0.04 + 0.96 * pow(1 - cosine, 5.0); }

[ForceInline] float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * fresnel(lh) / max(4 * lh * lh, 0.2);
}

[ForceInline] void add_light(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, ArrivingLight light) {
    sum.diffuse += light.color;
    sum.shine += light.color * gloss(surface.normal, to_eye, light.direction, surface.roughness);
}
