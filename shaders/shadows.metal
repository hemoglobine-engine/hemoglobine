#define SUN_SHADOW_MAPS (SunShadowMaps{ sun_static_map, sun_dynamic_map })

struct SunShadowMaps { depth2d<float> static_map, dynamic_map; };

static inline float3 shadow_map_point(constant float4 (&matrix)[4], float3 p) { return (matrix[0] * p.x + matrix[1] * p.y + matrix[2] * p.z + matrix[3]).xyz; }

static inline float sample_shadow(depth2d<float> t, float3 q, float px) {
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 p = q.xy / px - 0.5, i = floor(p), f = p - i, u = 1 - f;
    float2 w0 = u * u * u / 6, w1 = (3 * f * f * f - 6 * f * f + 4) / 6, w3 = f * f * f / 6, g0 = w0 + w1, g1 = 1 - g0;
    float2 a = (i - 0.5 + w1 / g0) * px, b = (i + 1.5 + w3 / g1) * px;
    return g0.y * (g0.x * t.sample_compare(s, a, q.z) + g1.x * t.sample_compare(s, float2(b.x, a.y), q.z))
         + g1.y * (g0.x * t.sample_compare(s, float2(a.x, b.y), q.z) + g1.x * t.sample_compare(s, b, q.z));
}

constant float SUN_ANGULAR_SIZE = 0.0093;
[[gnu::noinline]] static float sample_dynamic_shadow(constant SunShadowData& sun, depth2d<float> t, float3 p, float px) {
    float3 q = shadow_map_point(sun.dynamic_matrix, p);
    if (any(q.xy <= 0.004) || any(q.xy >= 0.996) || q.z >= 1) return 1;
    constexpr sampler near(filter::nearest, address::clamp_to_edge);
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float texel = sun.dynamic_texel, step = sun.uv_texel, here = q.z + sun.dynamic_bias / sun.dynamic_depth;
    float wide = clamp(SUN_ANGULAR_SIZE * (1 - q.z) * sun.dynamic_depth, px, 0.3), reach = max(0.5 * wide / texel, 1.5), sum = 0, count = 0;
    for (int k = 0; k < 5; k++) {
        float2 o = k == 4 ? float2(0) : float2(k & 1 ? 0.7 : -0.7, k & 2 ? 0.7 : -0.7);
        float4 d = t.gather(near, q.xy + o * reach * step), hit = select(float4(0), float4(1), d > max(here, 0.0));
        sum += dot(d, hit);
        count += hit.x + hit.y + hit.z + hit.w;
    }
    if (count == 0) return 1;
    wide = clamp(SUN_ANGULAR_SIZE * (sum / count - q.z) * sun.dynamic_depth, px, 0.3);
    reach = 0.5 * wide / texel;
    float z = max(here, 0.0);
    if (reach < 2) return sample_shadow(t, float3(q.xy, z), step);
    float lit = 0, all = 0;
    for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
        float2 o = (float2(x, y) - 2.5) / 3;
        float w = (1.1 - abs(o.x)) * (1.1 - abs(o.y));
        lit += w * t.sample_compare(s, q.xy + o * reach * step, z);
        all += w;
    }
    return lit / all;
}

static inline float static_sunlight(constant View& v, constant SunShadowData& sun, depth2d<float> static_map, float3 p, float3 n, float depth) {
    if (v.sun.w <= 0 || depth >= sun.static_range) return 1;
    float3 map_point = shadow_map_point(sun.static_matrix, p + n * (sun.static_texel * (1 - saturate(dot(n, v.sun.xyz)))));
    if (any(map_point.xy <= 0) || any(map_point.xy >= 1)) return 1;
    map_point.z += sun.static_bias;
    return mix(sample_shadow(static_map, map_point, sun.uv_texel), 1.0, smoothstep(0.9, 1.0, depth / sun.static_range));
}

static inline float sunlight(constant View& v, constant SunShadowData& sun, SunShadowMaps maps, float3 p, float3 n, float depth) {
    if (v.sun.w <= 0) return 1;
    float dynamic_light = sun.has_dynamic > 0 ? sample_dynamic_shadow(sun, maps.dynamic_map, p, 1 / px_per_m(v, depth)) : 1;
    return min(dynamic_light, static_sunlight(v, sun, maps.static_map, p, n, depth));
}
