#include "camera.slang"
#include "fullscreen.slang"
#include "sky_openness.slang"

[[vk::binding(0, 1)]] DepthTexture2D scene_depth : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> scene_normals : register(t1);
[[vk::binding(2, 1)]] DepthTexture2D sky_map : register(t2);

[shader("fragment")]
float4 sky_fs(Full in) : SV_Target {
    uint2 pixel = min(2 * uint2(in.at.xy), uint2(view.size.xy) - 1);
    float pixel_depth = scene_depth[pixel];
    if (pixel_depth <= 0) return 0;
    Open visibility = sky_around(sky_map, point_at(float2(pixel) + 0.5, pixel_depth), scene_normals[pixel].xyz);
    return float4(visibility.light, visibility.all);
}
