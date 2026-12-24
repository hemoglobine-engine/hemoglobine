struct Sun {
    float4x4 to;
    float4 info;
    float4x4 own;
    float4 own_info;
};

#define SUN_ARGS constant Sun& sun [[buffer(12)]], depth2d<float> sun_common [[texture(15)]], depth2d<float> sun_trees [[texture(16)]], depth2d<float> sun_movers [[texture(17)]]
#define SUN_TEX (SunTex{ sun_common, sun_trees, sun_movers })

struct Lit { float common; float trees; };

struct SunTex { depth2d<float> common, trees, movers; };

static inline float sun_read(depth2d<float> t, float3 q, float px) {
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 p = q.xy / px - 0.5, i = floor(p), f = p - i, u = 1 - f;
    float2 w0 = u * u * u / 6, w1 = (3 * f * f * f - 6 * f * f + 4) / 6, w3 = f * f * f / 6, g0 = w0 + w1, g1 = 1 - g0;
    float2 a = (i - 0.5 + w1 / g0) * px, b = (i + 1.5 + w3 / g1) * px;
    return g0.y * (g0.x * t.sample_compare(s, a, q.z) + g1.x * t.sample_compare(s, float2(b.x, a.y), q.z))
         + g1.y * (g0.x * t.sample_compare(s, float2(a.x, b.y), q.z) + g1.x * t.sample_compare(s, b, q.z));
}

constant float SUN_WIDE = 0.0093;
[[gnu::noinline]] static float mover_read(constant Sun& sun, depth2d<float> t, float3 p, float px) {
    float3 q = (sun.own * float4(p, 1)).xyz;
    if (any(q.xy <= 0.004) || any(q.xy >= 0.996) || q.z >= 1) return 1;
    constexpr sampler near(filter::nearest, address::clamp_to_edge);
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float texel = sun.own_info.x, step = sun.info.w, here = q.z + sun.own_info.z / sun.own_info.y;
    float wide = clamp(SUN_WIDE * (1 - q.z) * sun.own_info.y, px, 0.3), reach = max(0.5 * wide / texel, 1.5), sum = 0, count = 0;
    for (int k = 0; k < 5; k++) {
        float2 o = k == 4 ? float2(0) : float2(k & 1 ? 0.7 : -0.7, k & 2 ? 0.7 : -0.7);
        float4 d = t.gather(near, q.xy + o * reach * step), hit = select(float4(0), float4(1), d > max(here, 0.0));
        sum += dot(d, hit);
        count += hit.x + hit.y + hit.z + hit.w;
    }
    if (count == 0) return 1;
    wide = clamp(SUN_WIDE * (sum / count - q.z) * sun.own_info.y, px, 0.3);
    reach = 0.5 * wide / texel;
    float z = max(here, 0.0);
    if (reach < 2) return sun_read(t, float3(q.xy, z), step);
    float lit = 0, all = 0;
    for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
        float2 o = (float2(x, y) - 2.5) / 3;
        float w = (1.1 - abs(o.x)) * (1.1 - abs(o.y));
        lit += w * t.sample_compare(s, q.xy + o * reach * step, z);
        all += w;
    }
    return lit / all;
}

static inline Lit sun_at(constant View& v, constant Sun& sun, SunTex t, float3 p, float3 n, float depth) {
    Lit o = { 1, 1 };
    if (v.sun.w <= 0) return o;
    float own = sun.own_info.w > 0 ? mover_read(sun, t.movers, p, 1 / px_per_m(v, depth)) : 1;
    o.common = own;
    if (depth >= sun.info.z) return o;
    float3 q = (sun.to * float4(p + n * (sun.info.x * (1 - saturate(dot(n, v.sun.xyz)))), 1)).xyz;
    if (any(q.xy <= 0) || any(q.xy >= 1)) return o;
    q.z += sun.info.y;
    float fade = smoothstep(0.9, 1.0, depth / sun.info.z);
    o.common = min(own, mix(sun_read(t.common, q, sun.info.w), 1.0, fade));
    o.trees = mix(sun_read(t.trees, q, sun.info.w), 1.0, fade);
    return o;
}
