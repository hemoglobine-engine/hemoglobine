static inline float swing_wave(constant SwingWave& wave, float time, float phase, float along, float down) { return sin(wave.speed * time + phase + wave.along * along + wave.down * down); }

// `wind` is that of plants.metal. The sheet lies in the plane of x and y of its model. `edge` is the height of the line that holds a hanging sheet, or the x of the pole of a flying one.
static inline float3 swinging_point(constant Stand& stand, float3 position, uint swing, float edge, float4 wind, float time) {
    float3 out = stood(stand, position);
    float2 origin = float2(stand.x.w, stand.z.w), facing = normalize(float2(stand.x.z, stand.z.z) + 1e-5);
    float phase = 6.28 * hash21(floor(origin * 4));
    if (swing == SWING_FLIES) {
        float reach = abs(position.x - edge);
        out.xz += facing * (reach * (FLYING_SWING.calm + wind.z) * (FLYING_SWING.wave.size * swing_wave(FLYING_SWING.wave, time, phase, reach, position.y) + FLYING_SWING.ripple.size * swing_wave(FLYING_SWING.ripple, time, 0, reach, position.y)));
        return out;
    }
    float down = max(edge - position.y, 0.0), push = wind.z * (HANGING_SWING.calm + HANGING_SWING.gust * wind_gust(wind, time, origin * 16));
    float angle = atan(HANGING_SWING.lean * push * dot(wind.xy, facing)) + (HANGING_SWING.still_size + HANGING_SWING.wave.size * push) * swing_wave(HANGING_SWING.wave, time, phase, position.x, down) + HANGING_SWING.ripple.size * push * swing_wave(HANGING_SWING.ripple, time, phase, position.x, down);
    out.xz += facing * (down * sin(angle));
    out.y += down * (1 - cos(angle));
    return out;
}

static inline float3 swinging_normal(constant Stand& stand, float3 position, float3 normal, uint swing, float edge, float4 wind, float time) {
    const float step_size = 0.02;
    float3 at = swinging_point(stand, position, swing, edge, wind, time);
    float3 x = swinging_point(stand, position + float3(step_size, 0, 0), swing, edge, wind, time) - at, y = swinging_point(stand, position + float3(0, step_size, 0), swing, edge, wind, time) - at, z = swinging_point(stand, position + float3(0, 0, step_size), swing, edge, wind, time) - at;
    return normalize(cross(y, z) * normal.x + cross(z, x) * normal.y + cross(x, y) * normal.z);
}
