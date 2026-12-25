static inline float4 to_clip(constant View& v, float3 p) { return v.clip[0] * p.x + v.clip[1] * p.y + v.clip[2] * p.z + v.clip[3]; }

static inline float3 point_at(constant View& v, float2 frag, float d) {
    float z = v.back.w / d;
    float2 n = float2(frag.x * v.size.z * 2 - 1, 1 - frag.y * v.size.w * 2);
    return v.eye.xyz + v.right.xyz * (n.x * z / v.right.w) + v.up.xyz * (n.y * z / v.up.w) - v.back.xyz * z;
}

static inline float view_depth(constant View& v, float3 p) { return dot(v.eye.xyz - p, v.back.xyz); }
static inline float px_per_m(constant View& v, float depth) { return v.unit.y / max(depth, 1e-4); }

static inline float3 to_srgb(float3 c) { return select(1.055 * pow(max(c, 0.0), 1.0 / 2.4) - 0.055, c * 12.92, c < 0.0031308); }
static inline float3 to_linear(float3 c) { return select(pow((c + 0.055) / 1.055, 2.4), c / 12.92, c < 0.04045); }

static inline float hash21(float2 p) {
    float3 q = fract(p.xyx * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
static inline float noise2(float2 p) {
    float2 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + float2(1, 0)), f.x), mix(hash21(i + float2(0, 1)), hash21(i + float2(1, 1)), f.x), f.y);
}

struct Full { float4 at [[position]]; };
vertex Full full_vs(uint i [[vertex_id]]) {
    Full o;
    o.at = float4(i == 1 ? 3 : -1, i == 2 ? 3 : -1, 0, 1);
    return o;
}
