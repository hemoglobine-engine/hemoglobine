static inline float3 placed_point(constant Stand& s, constant float4* bones, uint bone, float3 p, thread float3& n) {
    if (s.part > 0) {
        constant float4* b = bones + 3 * (s.part - 1 + bone);
        float4 q = float4(p, 1);
        p = float3(dot(b[0], q), dot(b[1], q), dot(b[2], q));
        n = float3(dot(b[0].xyz, n), dot(b[1].xyz, n), dot(b[2].xyz, n));
    }
    n = turned(s, n);
    return stood(s, p);
}

static inline float3 placed(constant Stand& s, constant float4* bones, const device uint* d, thread float3& n) {
    n = unpack_snorm4x8_to_float(d[3]).xyz;
    return placed_point(s, bones, d[4] >> 24, body_point(d, s.f), n);
}
