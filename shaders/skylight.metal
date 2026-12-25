// Serves where there is no slangc and no text in the cache, for example in an app for another Mac. skylight.slang draws the same: change both.
static inline float sample_sky_depth(depth2d<float> depth_map, float2 uv, float compare_depth) {
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 size = float2(depth_map.get_width(), depth_map.get_height()), texel = uv * size - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low_uv = (cell - 0.5 + w1 / low_weight) / size, high_uv = (cell + 1.5 + w3 / high_weight) / size;
    return low_weight.y * (low_weight.x * depth_map.sample_compare(shadow_sampler, low_uv, compare_depth) + high_weight.x * depth_map.sample_compare(shadow_sampler, float2(high_uv.x, low_uv.y), compare_depth))
         + high_weight.y * (low_weight.x * depth_map.sample_compare(shadow_sampler, float2(low_uv.x, high_uv.y), compare_depth) + high_weight.x * depth_map.sample_compare(shadow_sampler, high_uv, compare_depth));
}

static inline Open sky_at(constant View& view, constant SkyData& sky_colors, constant SkylightData& skylight, depth2d<float> depth_map, float3 position, float3 normal) {
    float2 cells = skylight.atlas_cells;
    Open out = { 0, 0 };
    float weight_sum = 0;
    for (int i = 0; i < SKY_DIRECTIONS; i++) {
        constant SkyDirection& sky_direction = skylight.directions[i];
        float3 direction = sky_direction.direction.xyz;
        float facing = dot(normal, direction), weight = smoothstep(0.02, 0.2, abs(facing));
        float4 point = float4(position + normal * (skylight.texel * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-normal.y))), 1);
        float3 map_position = float3(dot(sky_direction.x_row, point), dot(sky_direction.y_row, point), dot(sky_direction.depth_row, point));
        float2 border_distance = min(map_position.xy, 1 - map_position.xy);
        float visibility = 1, border_fade = smoothstep(0.0, 0.08, min(border_distance.x, border_distance.y));
        if (border_fade > 0) visibility = mix(1.0, sample_sky_depth(depth_map, (float2(i % int(cells.x), i / int(cells.x)) + map_position.xy) / cells, map_position.z), border_fade);
        out.all += visibility * weight;
        weight_sum += weight;
        out.light += visibility * weight * max(facing, 0.0) * mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 1 - pow(1 - direction.y, 2.6));
    }
    out.light *= 2.0 / SKY_DIRECTIONS;
    out.all /= weight_sum;
    return out;
}

fragment float4 sky_fs(Full in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, SKYLIGHT_ARGS,
                       depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], depth2d<float> sky_map [[texture(2)]]) {
    uint2 pixel = min(2 * uint2(in.at.xy), uint2(view.size.xy) - 1);
    float pixel_depth = depth.read(pixel);
    if (pixel_depth <= 0) return 0;
    Open visibility = sky_at(view, sky_colors, skylight, sky_map, point_at(view, float2(pixel) + 0.5, pixel_depth), normals.read(pixel).xyz);
    return float4(visibility.light, visibility.all);
}
