static inline float wind_gust(float4 wind, float time, float2 p) { return gust_share((time - dot(p, wind.xy) / (16 * GUST_SPEED)) * wind.w); }
static inline float wind_push(float4 wind, float time, float2 p, float gust) {
    return wind.z * (0.45 + 0.3 * noise2(p / 240 - wind.xy * time * 0.35) + 0.75 * gust + 0.18 * sin(time * 4.7 + hash21(floor(p / 9)) * 6.2831853));
}

static inline float3 grass_sway(float4 wind, float time, float2 root) {
    if (wind.z <= 0) return 0;
    float2 p = root * 16;
    float push = wind_push(wind, time, p, wind_gust(wind, time, p));
    float own = sin(time * 6.1 + hash21(floor(p / 6)) * 6.2831853) * 0.12 * wind.z;
    float lean = clamp(push + own, -0.4, 1.4) * 0.5;
    return float3(wind.x * lean, -abs(lean) * 0.18, wind.y * lean);
}

static inline float tree_give(float tall) { return min(tall * 0.4, 1.5); }
static inline float3 tree_sway(float4 wind, float time, float2 foot, float tall) {
    if (wind.z <= 0) return 0;
    float2 p = foot * 16;
    float k = tree_give(tall), gust = wind_gust(wind, time, p);
    float swing = sin(time * 2.3 + hash21(floor(p)) * 6.2831853) * wind.z * (0.2 + 0.45 * gust);
    return float3(wind.x, 0, wind.y) * ((wind_push(wind, time, p, gust) + swing) * 3.5 / 16.0 * k * (0.35 + 0.65 * k));
}
static inline float tree_bend(float h) { h = saturate(h); return h * (0.35 + 0.65 * h); }

static inline float unpack_16(uint v) { return float(v & 65535) / 65535; }
static inline float2 tuft_foot(uint v, float4 span) { return span.xy + float2(v & ((1u << POSITION_BITS) - 1), v >> POSITION_BITS) / float((1u << POSITION_BITS) - 1) * span.zw; }

static inline float far_share(float d) { return mix(1.0, THIN_SHARE, smoothstep(THIN_START, THIN_END, d)) * (1 - smoothstep(THIN_END, PLANT_VIEW_DISTANCE, d)); }
static inline float tuft_share(float2 g, float3 to, float d, float px) {
    float3 n = normalize(float3(-g.x, 1, -g.y));
    float slope = 1 - (to.y - dot(n, to)) / max(to.y, 0.35);
    return min3(slope, far_share(d), saturate(px * px * abs(to.y) / FULL_TUFT_PIXELS));
}
