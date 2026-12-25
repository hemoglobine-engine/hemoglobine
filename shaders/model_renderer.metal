#include "model_placement.metal"
#include "model_textures.metal"

struct SolidV { float4 at [[position]]; float3 n, color; float material [[flat]]; };

vertex SolidV solid_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS) {
    constant Stand& s = stands[shown[k]];
    SolidV o;
    o.at = to_clip(v, placed(s, bones, verts + i * 9, o.n));
    float4 own = unpack_unorm4x8_to_float(tints[i]);
    o.color = own.rgb * unpack_unorm4x8_to_float(s.tint).rgb;
    o.material = own.a;
    return o;
}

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

struct TexturedVertex { float4 at [[position]]; float3 normal; float2 uv; float3 color; float material [[flat]]; };

vertex TexturedVertex textured_solid_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS, MODEL_TEXTURE_COORDINATE_ARGS) {
    constant Stand& instance = stands[shown[k]];
    TexturedVertex out;
    out.at = to_clip(view, placed(instance, bones, verts + i * 9, out.normal));
    float4 tint = unpack_unorm4x8_to_float(tints[i]);
    out.color = tint.rgb * unpack_unorm4x8_to_float(instance.tint).rgb;
    out.material = tint.a;
    out.uv = texture_coordinates[i];
    return out;
}

fragment Surface textured_solid_fs(TexturedVertex in [[stage_in]], MODEL_TEXTURE_ARGS) {
    Surface out;
    out.normal = float4(normalize(in.normal), 0);
    out.tint = textured_tint(model_texture, in.uv, float4(in.color, in.material));
    return out;
}
