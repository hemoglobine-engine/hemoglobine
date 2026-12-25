struct SolidV { float4 at [[position]]; float3 n; float4 tint [[flat]]; };

static inline float3 placed(constant Stand& s, constant float4* bones, const device uint* d, thread float3& n) {
    float3 p = body_point(d, s.f);
    n = unpack_snorm4x8_to_float(d[3]).xyz;
    if (s.part > 0) {
        constant float4* b = bones + 3 * (s.part - 1 + (d[4] >> 24));
        float4 q = float4(p, 1);
        p = float3(dot(b[0], q), dot(b[1], q), dot(b[2], q));
        n = float3(dot(b[0].xyz, n), dot(b[1].xyz, n), dot(b[2].xyz, n));
    }
    n = turned(s, n);
    return stood(s, p);
}

vertex SolidV solid_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS) {
    constant Stand& s = stands[shown[k]];
    SolidV o;
    o.at = to_clip(v, placed(s, bones, verts + i * 9, o.n));
    float4 own = unpack_unorm4x8_to_float(tints[i]);
    o.tint = float4(own.rgb * unpack_unorm4x8_to_float(s.tint).rgb, own.a);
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
    o.tint = in.tint;
    return o;
}
