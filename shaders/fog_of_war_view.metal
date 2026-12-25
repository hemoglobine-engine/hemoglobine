static inline float sample_fog_smooth(texture2d<float> fog_texture, float2 uv) {
    constexpr sampler linear_sampler(filter::linear, address::clamp_to_edge);
    float2 size = float2(fog_texture.get_width(), fog_texture.get_height()), texel = uv * size - 0.5, cell = floor(texel), fraction = texel - cell;
    float2 w0 = (1 - fraction) * (1 - fraction) * (1 - fraction) / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, w2 = 1 - w0 - w1 - w3;
    float2 low_weight = w0 + w1, high_weight = w2 + w3, low_uv = (cell - 0.5 + w1 / low_weight) / size, high_uv = (cell + 1.5 + w3 / high_weight) / size;
    return mix(mix(fog_texture.sample(linear_sampler, low_uv).r, fog_texture.sample(linear_sampler, float2(high_uv.x, low_uv.y)).r, high_weight.x), mix(fog_texture.sample(linear_sampler, float2(low_uv.x, high_uv.y)).r, fog_texture.sample(linear_sampler, high_uv).r, high_weight.x), high_weight.y);
}

struct VisionConeSample {
    float distance, angle, angle_offset, half_span;
    bool is_in_span, is_inside;
    float3 zones;
};

static inline float3 vision_node(device const uint* nodes, int cone_index, int column, int row) {
    uint packed = nodes[(cone_index * FAN_ROWS + clamp(row, 0, FAN_ROWS - 1)) * FAN_COLS + clamp(column, 0, FAN_COLS - 1)];
    return float3(packed & 255, (packed >> 8) & 255, (packed >> 16) & 255) / 255.0;
}

static inline VisionConeSample sample_vision_cone(constant VisionConeData& cone, device const uint* nodes, int cone_index, float2 position) {
    float2 offset = position - cone.position;
    VisionConeSample out;
    out.distance = length(offset);
    out.angle = atan2(offset.y, offset.x);
    out.half_span = 0.5 * cone.angle_step * float(FAN_COLS - 3);
    out.angle_offset = out.angle - cone.start_angle - out.half_span;
    out.angle_offset -= 2 * M_PI_F * floor((out.angle_offset + M_PI_F) / (2 * M_PI_F));
    out.is_in_span = abs(out.angle_offset) <= out.half_span;
    out.is_inside = out.is_in_span && out.distance <= cone.range;
    float column_position = 1 + (clamp(out.angle_offset, -out.half_span, out.half_span) + out.half_span) / max(cone.angle_step, 1e-6), row_position = min(out.distance / cone.range, 1.0) * float(FAN_ROWS - 2);
    int column = int(floor(column_position)), row = int(floor(row_position));
    float column_fraction = column_position - column, row_fraction = row_position - row;
    out.zones = mix(mix(vision_node(nodes, cone_index, column, row), vision_node(nodes, cone_index, column + 1, row), column_fraction), mix(vision_node(nodes, cone_index, column, row + 1), vision_node(nodes, cone_index, column + 1, row + 1), column_fraction), row_fraction);
    return out;
}
