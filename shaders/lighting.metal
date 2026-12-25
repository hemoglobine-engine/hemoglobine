[[gnu::noinline]] static float lamp_open(constant LightList& lamps, constant LightData& light, depth2d<float> map, float3 r) {
    float3 ahead = light.direction_cone.xyz, right = light.side.xyz, m = abs(r);
    float cell = light.first_shadow_cell;
    if (light.direction_cone.w == LIGHT_NO_CONE) {
        if (m.y >= m.x && m.y >= m.z) {
            if (r.y > 0 && light.is_omnidirectional < 0.5) return 1;
            ahead = float3(0, sign(r.y), 0);
            right = float3(1, 0, 0);
            cell += r.y > 0 ? 5 : 0;
        } else if (m.x >= m.z) {
            ahead = float3(sign(r.x), 0, 0);
            right = float3(0, 0, ahead.x);
            cell += r.x > 0 ? 1 : 2;
        } else {
            ahead = float3(0, 0, sign(r.z));
            right = float3(-ahead.z, 0, 0);
            cell += r.z > 0 ? 3 : 4;
        }
    }
    float z = dot(r, ahead);
    if (z < 2 * LIGHT_SHADOW_NEAR) return 1;
    float2 uv = float2(dot(r, right), -dot(r, cross(right, ahead))) / (z * light.shadow_tan_half) * 0.5 + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return 1;
    float texel = 2 * z * light.shadow_tan_half * lamps.uv_texel, q = LIGHT_SHADOW_NEAR / max(z - 0.03 - 1.5 * texel, LIGHT_SHADOW_NEAR);
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 at = float2(fmod(cell, LIGHT_SHADOW_CELLS.x), floor(cell / LIGHT_SHADOW_CELLS.x));
    float step = max(lamps.uv_texel, 0.018 / (z * light.shadow_tan_half)), open = 0;
    for (int k = 0; k < 16; k++) {
        float2 o = (float2(k & 3, k >> 2) - 1.5) * step;
        open += map.sample_compare(s, (at + clamp(uv + o, lamps.uv_texel, 1 - lamps.uv_texel)) / LIGHT_SHADOW_CELLS, q);
    }
    return open / 16;
}

static inline float lamp_attenuation(constant LightData& light, float3 r, float dist) {
    float nd = dist * dist / (light.position_range.w * light.position_range.w), att = saturate(1 - nd * nd);
    att *= att;
    if (light.direction_cone.w == LIGHT_NO_CONE) return att;
    float rim = (1 - max(dot(r / max(dist, 1e-4), light.direction_cone.xyz), light.direction_cone.w)) / (1 - light.direction_cone.w);
    return rim >= 1 ? 0 : att * (1 - pow(max(rim, 1e-4), 0.6));
}
