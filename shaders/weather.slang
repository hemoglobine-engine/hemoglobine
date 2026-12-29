[ForceInline] float gust_strength(float turns) {
    float angle = turns * 6.2831853;
    float strength = GUST_CENTER;
    for (int i = 0; i < GUST_WAVE_COUNT; i++) strength += GUST_WAVES[i].amplitude * sin(angle * GUST_WAVES[i].frequency + GUST_WAVES[i].phase);
    return smoothstep(0.0, 1.0, saturate((strength - GUST_THRESHOLD) / GUST_RANGE));
}

[ForceInline] float4 screen_point_to_clip(DryAreaData dry, float2 point) { return float4(point.x * dry.clip_per_point.x - 1, 1 - point.y * dry.clip_per_point.y, 0, 1); }

[ForceInline] bool is_in_dry_area(DryAreaData dry, float2 point) {
    int corner_count = int(dry.corner_count);
    if (corner_count < 3) return false;
    for (int i = 0; i < corner_count; i++) {
        int next_corner = (i + 1) % corner_count;
        float2 start = dry.corners[i], end = dry.corners[next_corner], edge = end - start, offset = point - start;
        if (edge.x * offset.y - edge.y * offset.x < 0) return false;
    }
    return true;
}

// weather.wind_rows packs prevailing wind, reduced phases and moving pulse.
// All callers sample horizontal world metres, including distant tree cards.
[ForceInline] float2 wind_at(float4 field[3], float2 point) {
    float offset = dot(point, field[0].xy) * field[1].w;
    float strength = GUST_CENTER;
    for (int i = 0; i < GUST_WAVE_COUNT; i++)
        strength += GUST_WAVES[i].amplitude * sin(field[1][i] - offset * GUST_WAVES[i].frequency);
    float wave = smoothstep(0.0, 1.0, (strength - GUST_THRESHOLD) / GUST_RANGE);
    float pulse = smoothstep(0.0, 1.0, 1 - distance(point, field[2].xy) * field[2].w);
    return field[0].xy * (field[0].z * lerp(WIND_FLOOR, 1.0, wave) + field[2].z * pulse);
}
