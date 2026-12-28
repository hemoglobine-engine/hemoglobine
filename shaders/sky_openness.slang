// The depth maps that look at the scene from 24 parts of the sky. modules/rendering/skylight draws them.
#include "samplers.slang"
#include "sky.slang"

[ForceInline] float sample_sky_depth(DepthTexture2D sky_map, float2 uv, float reference_depth) {
    if (skylight.reserved > 0) return compare_depth(sky_map, uv, reference_depth);
    uint width, height;
    sky_map.GetDimensions(width, height);
    float2 size = float2(width, height), texel = uv * size - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low_uv = (cell - 0.5 + w1 / low_weight) / size, high_uv = (cell + 1.5 + w3 / high_weight) / size;
    return low_weight.y * (low_weight.x * compare_depth(sky_map, low_uv, reference_depth) + high_weight.x * compare_depth(sky_map, float2(high_uv.x, low_uv.y), reference_depth))
         + high_weight.y * (low_weight.x * compare_depth(sky_map, float2(low_uv.x, high_uv.y), reference_depth) + high_weight.x * compare_depth(sky_map, high_uv, reference_depth));
}

// The share of the light that comes to a point from one part of the sky. Outside of the maps everything is open.
[ForceInline] float open_towards(DepthTexture2D sky_map, int i, float3 position) {
    SkyDirection sky_direction = skylight.directions[i];
    float4 point = float4(position, 1);
    float3 map_position = float3(dot(sky_direction.x_row, point), dot(sky_direction.y_row, point), dot(sky_direction.depth_row, point));
    float2 border_distance = min(map_position.xy, 1 - map_position.xy);
    float border_fade = smoothstep(0.0, 0.08, min(border_distance.x, border_distance.y));
    if (border_fade <= 0) return 1;
    return lerp(1.0, sample_sky_depth(sky_map, (float2(i % SKY_COLUMNS, i / SKY_COLUMNS) + map_position.xy) / float2(SKY_COLUMNS, SKY_DIRECTIONS / SKY_COLUMNS), map_position.z), border_fade);
}

// How much of the sky a point sees around one direction. No source for the width: 24 parts lie about 30 degrees from each other.
[ForceInline] float sky_seen(DepthTexture2D sky_map, float3 position, float3 way) {
    float sum = 0, weights = 0;
    for (int i = 0; i < SKY_DIRECTIONS; i++) {
        float weight = pow(saturate(dot(way, skylight.directions[i].direction.xyz)), 12.0);
        if (weight < 0.05) continue;
        sum += weight * open_towards(sky_map, i, position);
        weights += weight;
    }
    return weights > 0 ? sum / weights : 1;
}

// All light of the sky that comes to a surface. With a `step` above 1, which is a constant for each call, it asks only each second, third and so on of the directions.
[ForceInline] Open sky_around(DepthTexture2D sky_map, float3 position, float3 normal, int step = 1) {
    Open out = { float3(0), 0 };
    float weight_sum = 0;
    for (int i = 0; i < SKY_DIRECTIONS; i += step) {
        SkyDirection sky_direction = skylight.directions[i];
        float3 direction = sky_direction.direction.xyz;
        float facing = dot(normal, direction), weight = smoothstep(0.02, 0.2, abs(facing));
        if (weight == 0) continue;
        float visibility = open_towards(sky_map, i, position + normal * (skylight.texel * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-normal.y))));
        out.all += visibility * weight;
        weight_sum += weight;
        out.light += visibility * weight * max(facing, 0.0) * lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, sky_direction.direction.w);
    }
    out.light *= 2.0 * step / SKY_DIRECTIONS;
    out.all /= max(weight_sum, 1e-6);
    return out;
}
