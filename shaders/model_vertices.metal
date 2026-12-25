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
