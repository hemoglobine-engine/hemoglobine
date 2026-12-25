// sky.slang holds the same for the shaders in Slang: change both.
struct Open { float3 light; float all; };

// The last numbers of `zenith` and `horizon` say how much of the sky the clouds cover and how bright they are. atmosphere_tables.metal writes them.
static inline float3 sky_with_air(constant SkyData& sky_colors, Air air, float3 direction) {
    float3 clouds = CLOUD_COLOR * (sky_colors.horizon.w * mix(1.0, 0.8, 1 - pow(1 - saturate(direction.y), 2.6)));
    return mix(mix(clear_sky(air.sky_view, direction), clouds, sky_colors.zenith.w), sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
}

static inline float3 sky_to(constant View& view, constant SkyData& sky_colors, Air air, float3 direction) {
    if (has_air(air)) return sky_with_air(sky_colors, air, direction);
    float elevation = saturate(direction.y), sun_cosine = saturate(dot(direction, view.sun.xyz));
    float3 color = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 1 - pow(1 - elevation, 2.6));
    color += sky_colors.sun.rgb * (0.05 * pow(sun_cosine, 10.0) + 0.12 * pow(sun_cosine, 160.0));
    return mix(color, sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
}

static inline Open sky_filled(constant View& view, texture2d<float> skylight, depth2d<float> depth, texture2d<float> normals, float2 pixel, float3 position, float3 normal, float distance) {
    float2 half_position = (pixel - 0.5) / 2, half_cell = floor(half_position), fraction = half_position - half_cell;
    uint2 last_texel = uint2(skylight.get_width(), skylight.get_height()) - 1;
    float4 light_sum = 0;
    float weight_sum = 0;
    for (int i = 0; i < 4; i++) {
        float2 corner = float2(i & 1, i >> 1);
        uint2 half_texel = min(uint2(half_cell + corner), last_texel), full_texel = min(2 * half_texel, uint2(view.size.xy) - 1);
        float texel_depth = depth.read(full_texel);
        if (texel_depth <= 0) continue;
        float plane_offset = abs(dot(point_at(view, float2(full_texel) + 0.5, texel_depth) - position, normal)) / (0.01 * distance);
        float normal_match = saturate(dot(normals.read(full_texel).xyz, normal));
        float2 corner_weight = mix(1 - fraction, fraction, corner);
        float weight = (corner_weight.x * corner_weight.y + 0.001) * (exp(-plane_offset * plane_offset) * normal_match * normal_match * normal_match * normal_match + 1e-4);
        light_sum += weight * skylight.read(half_texel);
        weight_sum += weight;
    }
    light_sum /= max(weight_sum, 1e-9);
    return { light_sum.rgb, light_sum.a };
}

static inline bool is_sheltered(constant SkylightData& skylight, depth2d<float> sky_depth, float3 position) {
    int highest = SKY_DIRECTIONS - 1, columns = int(skylight.atlas_cells.x);
    constant SkyDirection& sky_direction = skylight.directions[highest];
    float4 point = float4(position, 1);
    float2 place = float2(dot(sky_direction.x_row, point), dot(sky_direction.y_row, point));
    if (any(place <= 0) || any(place >= 1)) return false;
    float2 uv = (float2(highest % columns, highest / columns) + place) / skylight.atlas_cells;
    return sky_depth.read(uint2(uv * float2(sky_depth.get_width(), sky_depth.get_height()))) > dot(sky_direction.depth_row, point);
}
