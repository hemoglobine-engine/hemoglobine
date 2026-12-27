#include "model_placement.metal"
#include "model_textures.metal"
#include "model_vertices.metal"

struct CastV { float4 at [[position]]; float clip [[clip_distance]][1]; };
vertex CastV solid_cast_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS, constant float& skip_glow [[buffer(1)]]) {
    float3 n;
    CastV o;
    o.at = to_clip(v, placed(stands[shown[k]], bones, verts + i * 9, n));
    o.clip[0] = skip_glow > 0 && (tints[i] >> 24) > 128 ? -1.0 : 1.0;
    return o;
}

struct Surface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };

// Authored normals can differ from the winding. Project the pixel's
// eye ray into world space to face a two-sided surface toward the eye.
static inline float3 surface_normal(float3 normal, float2 pixel, constant View& view, float two_sided) {
    if (two_sided != 0) {
        float2 ndc = pixel * view.size.zw * float2(2, -2) + float2(-1, 1);
        float2 plane = ndc / view.projection_scale;
        float3 ray = view.right.xyz * plane.x + view.up.xyz * plane.y - view.back.xyz;
        if (dot(normal, ray) > 0) normal = -normal;
    }
    return normalize(normal);
}

fragment Surface solid_fs(SolidV in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], constant float& two_sided [[buffer(1)]]) {
    Surface o;
    o.normal = float4(surface_normal(in.n, in.at.xy, view, two_sided), 0);
    o.tint = float4(in.color, in.material);
    return o;
}

fragment Surface textured_solid_fs(TexturedVertex in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], constant float& two_sided [[buffer(1)]], MODEL_TEXTURE_ARGS) {
    Surface out;
    out.normal = float4(surface_normal(in.normal, in.at.xy, view, two_sided), 0);
    out.tint = textured_tint(model_texture, in.uv, float4(in.color, in.material));
    return out;
}
