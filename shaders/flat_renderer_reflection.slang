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

// A surface with a real material follows "Physically Based Rendering in Filament" (Guy and Agopian), whose names for the parts are in brackets.
// For analytical lights in 32 bits this is the lower bound of the roughness that the document names. Below it a highlight is smaller than a pixel and flickers.
static const float MIN_ROUGHNESS = 0.045;

// What it reflects when the light comes straight from above (f0). The reflection of a metal has the colour of the metal.
[ForceInline] float3 upright_reflectance(SurfacePoint surface) { return lerp(float3(surface.reflectance), surface.color, surface.metallic); }

// What it reflects when the light only grazes it (f90). No material reflects less than 2 % from above, so less than that stands for a shadow, and it takes the grazing light away too.
[ForceInline] float grazing_reflectance(float3 upright) { return saturate(dot(upright, float3(50.0 * 0.33))); }

// The part of the light that enters the surface and comes back in its colour. A metal has none.
[ForceInline] float3 diffuse_color(SurfacePoint surface) { return surface.has_material ? surface.color * (1 - surface.metallic) : surface.color; }

[ForceInline] float cosine_to_eye(SurfacePoint surface, float3 to_eye) { return abs(dot(surface.normal, to_eye)) + 1e-5; }

// GGX, the term of Smith for light and eye together, and Fresnel by Schlick (D_GGX, V_SmithGGXCorrelated, F_Schlick). A light has the brightness of a white surface under it, so the pi of D is not here.
[ForceInline] float3 material_gloss(SurfacePoint surface, float3 to_eye, float3 to_light) {
    float3 h = normalize(to_eye + to_light), upright = upright_reflectance(surface);
    float rough = max(surface.roughness, MIN_ROUGHNESS), a = rough * rough, a2 = a * a;
    float nv = cosine_to_eye(surface, to_eye), nl = saturate(dot(surface.normal, to_light)), nh = saturate(dot(surface.normal, h)), lh = saturate(dot(to_light, h));
    float k = a / (1 - nh * nh + nh * nh * a2);
    float seen = 0.5 / (nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2));
    return k * k * seen * (upright + (grazing_reflectance(upright) - upright) * pow(1 - lh, 5.0));
}

// The share of the light from all sides that it reflects. The formula takes the place of a table (Karis, "Physically Based Shading on Mobile", 2014, `EnvBRDFApprox`).
[ForceInline] float3 mirrored_share(SurfacePoint surface, float3 to_eye) {
    float3 upright = upright_reflectance(surface);
    float4 r = surface.roughness * float4(-1, -0.0275, -0.572, 0.022) + float4(1, 0.0425, 1.04, -0.04);
    float2 parts = float2(-1.04, 1.04) * (min(r.x * r.x, exp2(-9.28 * cosine_to_eye(surface, to_eye))) * r.x + r.y) + r.zw;
    return upright * parts.x + grazing_reflectance(upright) * parts.y;
}

// How much of the mirrored light a crevice lets through. A smooth surface looks out of it into one direction only (Lagarde and de Rousiers, "Moving Frostbite to Physically Based Rendering", 2014, `computeSpecularAO` in the document).
[ForceInline] float mirrored_opening(SurfacePoint surface, float3 to_eye) {
    return saturate(pow(cosine_to_eye(surface, to_eye) + surface.occlusion, exp2(-16 * surface.roughness * surface.roughness - 1)) - 1 + surface.occlusion);
}

[ForceInline] void add_light(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, ArrivingLight light) {
    sum.diffuse += light.color;
    if (surface.has_material) {
        sum.shine += light.color * material_gloss(surface, to_eye, light.direction);
        return;
    }
    sum.shine += light.color * gloss(surface.normal, to_eye, light.direction, surface.roughness);
}
