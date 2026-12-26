#include "camera.slang"
#include "fullscreen.slang"
#include "samplers.slang"
#include "sky.slang"

[[vk::binding(0, 1)]] DepthTexture2D scene_depth : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> scene_normals : register(t1);
[[vk::binding(2, 1)]] DepthTexture2D sky_map : register(t2);

[ForceInline] float sample_sky_depth(float2 uv, float reference_depth) {
    if (skylight.reserved > 0) return compare_depth(sky_map, uv, reference_depth);
    uint width, height;
    sky_map.GetDimensions(width, height);
    float2 size = float2(width, height), texel = uv * size - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low_uv = (cell - 0.5 + w1 / low_weight) / size, high_uv = (cell + 1.5 + w3 / high_weight) / size;
    return low_weight.y * (low_weight.x * compare_depth(sky_map, low_uv, reference_depth) + high_weight.x * compare_depth(sky_map, float2(high_uv.x, low_uv.y), reference_depth))
         + high_weight.y * (low_weight.x * compare_depth(sky_map, float2(low_uv.x, high_uv.y), reference_depth) + high_weight.x * compare_depth(sky_map, high_uv, reference_depth));
}

[ForceInline] Open sky_at(float3 position, float3 normal) {
    float2 cells = skylight.atlas_cells;
    Open out = { float3(0), 0 };
    float weight_sum = 0;
    for (int i = 0; i < SKY_DIRECTIONS; i++) {
        SkyDirection sky_direction = skylight.directions[i];
        float3 direction = sky_direction.direction.xyz;
        float facing = dot(normal, direction), weight = smoothstep(0.02, 0.2, abs(facing));
        if (weight == 0) continue;
        float4 point = float4(position + normal * (skylight.texel * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-normal.y))), 1);
        float3 map_position = float3(dot(sky_direction.x_row, point), dot(sky_direction.y_row, point), dot(sky_direction.depth_row, point));
        float2 border_distance = min(map_position.xy, 1 - map_position.xy);
        float visibility = 1, border_fade = smoothstep(0.0, 0.08, min(border_distance.x, border_distance.y));
        if (border_fade > 0) visibility = lerp(1.0, sample_sky_depth((float2(i % int(cells.x), i / int(cells.x)) + map_position.xy) / cells, map_position.z), border_fade);
        out.all += visibility * weight;
        weight_sum += weight;
        out.light += visibility * weight * max(facing, 0.0) * lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, sky_direction.direction.w);
    }
    out.light *= 2.0 / SKY_DIRECTIONS;
    out.all /= max(weight_sum, 1e-6);
    return out;
}

[shader("fragment")]
float4 sky_fs(Full in) : SV_Target {
    uint2 pixel = min(2 * uint2(in.at.xy), uint2(view.size.xy) - 1);
    float pixel_depth = scene_depth[pixel];
    if (pixel_depth <= 0) return 0;
    Open visibility = sky_at(point_at(float2(pixel) + 0.5, pixel_depth), scene_normals[pixel].xyz);
    return float4(visibility.light, visibility.all);
}
