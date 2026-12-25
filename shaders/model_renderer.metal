#include "model_placement.metal"
#include "model_textures.metal"
#include "model_vertices.metal"

struct CastV { float4 at [[position]]; };
vertex CastV solid_cast_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS) {
    float3 n;
    CastV o;
    o.at = to_clip(v, placed(stands[shown[k]], bones, verts + i * 9, n));
    return o;
}

struct Surface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };
fragment Surface solid_fs(SolidV in [[stage_in]]) {
    Surface o;
    o.normal = float4(normalize(in.n), 0);
    o.tint = float4(in.color, in.material);
    return o;
}

fragment Surface textured_solid_fs(TexturedVertex in [[stage_in]], MODEL_TEXTURE_ARGS) {
    Surface out;
    out.normal = float4(normalize(in.normal), 0);
    out.tint = textured_tint(model_texture, in.uv, float4(in.color, in.material));
    return out;
}
