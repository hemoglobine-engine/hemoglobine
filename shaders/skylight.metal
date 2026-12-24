constant int SKIES = 24;
struct Skies {
    float4 info;
    float4 rows[4 * SKIES];
};

static inline float sky_read(depth2d<float> t, float2 at, float z) {
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 size = float2(t.get_width(), t.get_height()), p = at * size - 0.5, i = floor(p), f = p - i, u = 1 - f;
    float2 w0 = u * u * u / 6, w1 = (3 * f * f * f - 6 * f * f + 4) / 6, w3 = f * f * f / 6, g0 = w0 + w1, g1 = 1 - g0;
    float2 a = (i - 0.5 + w1 / g0) / size, b = (i + 1.5 + w3 / g1) / size;
    return g0.y * (g0.x * t.sample_compare(s, a, z) + g1.x * t.sample_compare(s, float2(b.x, a.y), z))
         + g1.y * (g0.x * t.sample_compare(s, float2(a.x, b.y), z) + g1.x * t.sample_compare(s, b, z));
}

static inline Open sky_at(constant View& v, constant Sky& k, constant Skies& skies, depth2d<float> map, float3 p, float3 n) {
    float2 cells = skies.info.zw;
    Open o = { 0, 0 };
    float count = 0;
    for (int i = 0; i < SKIES; i++) {
        constant float4* r = skies.rows + 4 * i;
        float3 way = r[3].xyz;
        float facing = dot(n, way), sure = smoothstep(0.02, 0.2, abs(facing));
        float4 q = float4(p + n * (skies.info.x * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-n.y))), 1);
        float3 at = float3(dot(r[0], q), dot(r[1], q), dot(r[2], q));
        float2 rim = min(at.xy, 1 - at.xy);
        float open = 1, room = smoothstep(0.0, 0.08, min(rim.x, rim.y));
        if (room > 0) open = mix(1.0, sky_read(map, (float2(i % int(cells.x), i / int(cells.x)) + at.xy) / cells, at.z), room);
        o.all += open * sure;
        count += sure;
        o.light += open * sure * max(facing, 0.0) * mix(k.low.rgb, k.high.rgb, 1 - pow(1 - way.y, 2.6));
    }
    o.light *= 2.0 / SKIES;
    o.all /= count;
    return o;
}

fragment float4 sky_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant Sky& k [[buffer(1)]], constant Skies& skies [[buffer(2)]],
                       depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], depth2d<float> sky_map [[texture(2)]]) {
    uint2 at = min(2 * uint2(in.at.xy), uint2(v.size.xy) - 1);
    float z = depth.read(at);
    if (z <= 0) return 0;
    Open o = sky_at(v, k, skies, sky_map, point_at(v, float2(at) + 0.5, z), normals.read(at).xyz);
    return float4(o.light, o.all);
}
