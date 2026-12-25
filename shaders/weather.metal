static inline float gust_share(float turns) {
    float s = turns * 6.2831853;
    float g = GUST_CENTER;
    for (int i = 0; i < GUST_WAVE_COUNT; i++) g += GUST_WAVES[i][0] * sin(s * GUST_WAVES[i][1] + GUST_WAVES[i][2]);
    return smoothstep(0.0, 1.0, saturate((g - GUST_THRESHOLD) / GUST_RANGE));
}

static inline float4 drop_point(constant DryAreaData& dry, float2 p) { return float4(p.x * dry.clip_per_point.x - 1, 1 - p.y * dry.clip_per_point.y, 0, 1); }

static inline bool stays_dry(constant DryAreaData& dry, float2 p) {
    int n = int(dry.corner_count);
    if (n < 3) return false;
    for (int i = 0; i < n; i++) {
        int j = (i + 1) % n;
        float2 a = dry.corners[i], b = dry.corners[j], e = b - a, q = p - a;
        if (e.x * q.y - e.y * q.x < 0) return false;
    }
    return true;
}
