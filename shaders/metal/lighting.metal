[[gnu::noinline]] static float lamp_open(constant LightList& lamps, constant LightData& light, depth2d<float> shadow_map, float3 from_light) {
    float3 forward = light.direction_cone.xyz, right = light.side.xyz, magnitude = abs(from_light);
    float cell = light.first_shadow_cell;
    if (light.direction_cone.w == LIGHT_NO_CONE) {
        if (magnitude.y >= magnitude.x && magnitude.y >= magnitude.z) {
            if (from_light.y > 0 && light.is_omnidirectional < 0.5) return 1;
            forward = float3(0, sign(from_light.y), 0);
            right = float3(1, 0, 0);
            cell += from_light.y > 0 ? 5 : 0;
        } else if (magnitude.x >= magnitude.z) {
            forward = float3(sign(from_light.x), 0, 0);
            right = float3(0, 0, forward.x);
            cell += from_light.x > 0 ? 1 : 2;
        } else {
            forward = float3(0, 0, sign(from_light.z));
            right = float3(-forward.z, 0, 0);
            cell += from_light.z > 0 ? 3 : 4;
        }
    }
    float distance = dot(from_light, forward);
    if (distance < 2 * LIGHT_SHADOW_NEAR) return 1;
    float2 uv = float2(dot(from_light, right), -dot(from_light, cross(right, forward))) / (distance * light.shadow_tan_half) * 0.5 + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return 1;
    float texel = 2 * distance * light.shadow_tan_half * lamps.uv_texel, reference_depth = LIGHT_SHADOW_NEAR / max(distance - 0.03 - 1.5 * texel, LIGHT_SHADOW_NEAR);
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 cell_position = float2(fmod(cell, LIGHT_SHADOW_CELLS.x), floor(cell / LIGHT_SHADOW_CELLS.x));
    float step = max(lamps.uv_texel, 0.018 / (distance * light.shadow_tan_half)), visibility = 0;
    int along = int(lamps.samples_along);
    for (int i = 0; i < along * along; i++) {
        float2 sample_offset = (float2(i % along, i / along) - 0.5 * (along - 1)) * (step * 4 / along);
        visibility += shadow_map.sample_compare(shadow_sampler, (cell_position + clamp(uv + sample_offset, lamps.uv_texel, 1 - lamps.uv_texel)) / LIGHT_SHADOW_CELLS, reference_depth);
    }
    return visibility / (along * along);
}

static inline float lamp_attenuation(constant LightData& light, float3 from_light, float distance) {
    float squared_share = distance * distance / (light.position_range.w * light.position_range.w), attenuation = saturate(1 - squared_share * squared_share);
    attenuation *= attenuation;
    if (light.direction_cone.w == LIGHT_NO_CONE) return attenuation;
    float cone_share = (1 - max(dot(from_light / max(distance, 1e-4), light.direction_cone.xyz), light.direction_cone.w)) / (1 - light.direction_cone.w);
    return cone_share >= 1 ? 0 : attenuation * (1 - pow(max(cone_share, 1e-4), 0.6));
}
