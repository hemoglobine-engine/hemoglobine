struct Lamp {
    float4 at;
    float4 way;
    float4 side;
    float4 more;
    float4 color;
};
struct Lamps { float4 info; Lamp all[12]; };

#define LAMP_ARGS constant Lamps& lamps [[buffer(13)]], depth2d<float> lamp_map [[texture(19)]]

constant float LAMP_NEAR = 0.05;
constant float2 LAMP_CELLS = float2(4, 3);

[[gnu::noinline]] static float lamp_open(constant Lamps& l, constant Lamp& a, depth2d<float> map, float3 r) {
    float3 ahead = a.way.xyz, right = a.side.xyz, m = abs(r);
    float cell = a.more.y;
    if (a.way.w < -1.5) {
        if (m.y >= m.x && m.y >= m.z) {
            if (r.y > 0 && a.more.z < 0.5) return 1;
            ahead = float3(0, sign(r.y), 0);
            right = float3(1, 0, 0);
            cell += r.y > 0 ? 5 : 0;
        } else if (m.x >= m.z) {
            ahead = float3(sign(r.x), 0, 0);
            right = float3(0, 0, ahead.x);
            cell += r.x > 0 ? 1 : 2;
        } else {
            ahead = float3(0, 0, sign(r.z));
            right = float3(-ahead.z, 0, 0);
            cell += r.z > 0 ? 3 : 4;
        }
    }
    float z = dot(r, ahead);
    if (z < 2 * LAMP_NEAR) return 1;
    float2 uv = float2(dot(r, right), -dot(r, cross(right, ahead))) / (z * a.side.w) * 0.5 + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return 1;
    float texel = 2 * z * a.side.w * l.info.z, q = LAMP_NEAR / max(z - 0.03 - 1.5 * texel, LAMP_NEAR);
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 at = float2(fmod(cell, LAMP_CELLS.x), floor(cell / LAMP_CELLS.x));
    float step = max(l.info.z, 0.018 / (z * a.side.w)), open = 0;
    for (int k = 0; k < 16; k++) {
        float2 o = (float2(k & 3, k >> 2) - 1.5) * step;
        open += map.sample_compare(s, (at + clamp(uv + o, l.info.z, 1 - l.info.z)) / LAMP_CELLS, q);
    }
    return open / 16;
}

static inline float lamp_falls(constant Lamp& a, float3 r, float dist) {
    float nd = dist * dist / (a.at.w * a.at.w), att = saturate(1 - nd * nd);
    att *= att;
    if (a.way.w <= -1.5) return att;
    float rim = (1 - max(dot(r / max(dist, 1e-4), a.way.xyz), a.way.w)) / (1 - a.way.w);
    return rim >= 1 ? 0 : att * (1 - pow(max(rim, 1e-4), 0.6));
}
