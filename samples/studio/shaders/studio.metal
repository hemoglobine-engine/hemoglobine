struct GroundHit { bool hit; float far; float3 at; };

static inline GroundHit ground_hit(constant View& v, float2 frag) {
    float3 to = normalize(point_at(v, frag, 1) - v.eye.xyz);
    GroundHit o;
    o.far = -v.eye.y / to.y;
    o.hit = to.y != 0 && o.far > 0 && o.far < 200;
    o.at = v.eye.xyz + to * o.far;
    return o;
}

static inline float grid_line(float2 at, float2 metres, float spacing, float half_wide) {
    float2 far = abs(fract(at / spacing - 0.5) - 0.5) * spacing / max(metres, 1e-6);
    float2 line = saturate(half_wide + 0.5 - far) * saturate(spacing / max(metres, 1e-6) / 6 - 0.5);
    return max(line.x, line.y);
}

static inline float grid_at(float3 at, float2 metres, float scale) {
    float whole = grid_line(at.xz, metres, 1, 0.75 * scale), parts = grid_line(at.xz, metres, 0.25, 0.5 * scale);
    return max(whole * 0.42, parts * 0.17) * smoothstep(9.0, 3.0, length(at.xz));
}

fragment float4 grid_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant float4& more [[buffer(1)]], depth2d<float> depth [[texture(0)]]) {
    GroundHit g = ground_hit(v, in.at.xy);
    float2 metres = fwidth(g.at.xz);
    if (!g.hit) discard_fragment();
    float z = depth.read(uint2(in.at.xy));
    if (z > 0 && length(point_at(v, in.at.xy, z) - v.eye.xyz) < g.far * 0.9985 - 0.003) discard_fragment();
    return float4(0.05, 0.07, 0.10, grid_at(g.at, metres, more.x));
}

fragment float4 preview_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant float4& more [[buffer(1)]], depth2d<float> depth [[texture(0)]],
                           texture2d<float> normals [[texture(1)]], texture2d<float> tints [[texture(2)]]) {
    uint2 pixel = uint2(in.at.xy);
    GroundHit g = ground_hit(v, in.at.xy);
    float grid = grid_at(g.at, fwidth(g.at.xz), more.x);
    float z = depth.read(pixel);
    float3 back = mix(float3(0.60, 0.63, 0.67), float3(0.72, 0.75, 0.79), in.at.y * v.size.w);
    if (z <= 0) return float4(mix(back, float3(0.05, 0.07, 0.10), g.hit ? grid : 0.0), 1);
    float3 n = normals.read(pixel).xyz;
    float light = 0.32 + 0.30 * (0.5 + 0.5 * n.y) + 0.62 * saturate(dot(n, normalize(v.back.xyz * 0.7 + v.up.xyz * 0.8 + v.right.xyz * 0.5)));
    return float4(to_srgb(to_linear(tints.read(pixel).rgb) * light), 1);
}
