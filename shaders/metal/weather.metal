static inline float gust_strength(float turns) {
    float angle = turns * 6.2831853;
    float strength = GUST_CENTER;
    for (int i = 0; i < GUST_WAVE_COUNT; i++) strength += GUST_WAVES[i].amplitude * sin(angle * GUST_WAVES[i].frequency + GUST_WAVES[i].phase);
    return smoothstep(0.0, 1.0, saturate((strength - GUST_THRESHOLD) / GUST_RANGE));
}

static inline float4 screen_point_to_clip(constant DryAreaData& dry, float2 point) { return float4(point.x * dry.clip_per_point.x - 1, 1 - point.y * dry.clip_per_point.y, 0, 1); }

static inline bool is_in_dry_area(constant DryAreaData& dry, float2 point) {
    int corner_count = int(dry.corner_count);
    if (corner_count < 3) return false;
    for (int i = 0; i < corner_count; i++) {
        int next_corner = (i + 1) % corner_count;
        float2 start = dry.corners[i], end = dry.corners[next_corner], edge = end - start, offset = point - start;
        if (edge.x * offset.y - edge.y * offset.x < 0) return false;
    }
    return true;
}
