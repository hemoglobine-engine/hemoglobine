#include "camera.slang"
#include "fullscreen.slang"
#include "sky_openness.slang"

[[vk::binding(0, 1)]] DepthTexture2D scene_depth : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> scene_normals : register(t1);
[[vk::binding(2, 1)]] DepthTexture2D sky_map : register(t2);

[ForceInline] Open sky_at(float3 position, float3 normal) {
    Open out = { float3(0), 0 };
    float weight_sum = 0;
    for (int i = 0; i < SKY_DIRECTIONS; i++) {
        SkyDirection sky_direction = skylight.directions[i];
        float3 direction = sky_direction.direction.xyz;
        float facing = dot(normal, direction), weight = smoothstep(0.02, 0.2, abs(facing));
        if (weight == 0) continue;
        float visibility = open_towards(sky_map, i, position + normal * (skylight.texel * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-normal.y))));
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
