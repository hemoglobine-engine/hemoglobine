// models.slang holds the same for the shaders in Slang: change both.
constant float FINEST_GROW = 0.8;

// The last three are x, y and z of the last frame.
struct Stand { float4 x, y, z; float f, size; uint part, tint; float4 more; float4 last_x, last_y, last_z; };

static inline float share_of(float s, float f) { return 1 - smoothstep(FINEST_GROW * s, s, f); }

static inline float3 body_point(const device uint* d, float f) {
    float3 p = float3(as_type<float>(d[0]), as_type<float>(d[1]), as_type<float>(d[2]));
    float4 rise = float4(float2(as_type<half2>(d[5])), float2(as_type<half2>(d[6])));
    float4 sink = float4(float2(as_type<half2>(d[7])), float2(as_type<half2>(d[8])));
    if (rise.w > 0) p = mix(p, rise.xyz, share_of(rise.w, f));
    if (sink.w > 0) p = mix(sink.xyz, p, share_of(sink.w, f));
    return p;
}

static inline float3 stood(constant Stand& s, float3 p) { float4 q = float4(p, 1); return float3(dot(s.x, q), dot(s.y, q), dot(s.z, q)); }

static inline float3 turned(constant Stand& s, float3 n) {
    float3 x = float3(s.x.x, s.y.x, s.z.x), y = float3(s.x.y, s.y.y, s.z.y), z = float3(s.x.z, s.y.z, s.z.z);
    return normalize(cross(y, z) * n.x + cross(z, x) * n.y + cross(x, y) * n.z);
}

struct Skinned { float3 p; float3x3 turn; };
static inline Skinned skinned(float3 p, float4 bind, constant float4* bones) {
    uint b = uint(bind.x);
    float last = floor(bind.w), third = bind.w - last;
    uint4 bone = uint4(b & 255, (b >> 8) & 255, b >> 16, uint(last));
    float4 w = float4(bind.yz, third, max(1 - bind.y - bind.z - third, 0.0)), r0 = 0, r1 = 0, r2 = 0;
    for (int k = 0; k < 4; k++) {
        uint i = bone[k] * 3;
        r0 += w[k] * bones[i];
        r1 += w[k] * bones[i + 1];
        r2 += w[k] * bones[i + 2];
    }
    float4 q = float4(p, 1);
    Skinned s;
    s.p = float3(dot(r0, q), dot(r1, q), dot(r2, q));
    s.turn = transpose(float3x3(r0.xyz, r1.xyz, r2.xyz));
    return s;
}
