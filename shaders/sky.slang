// sky.metal holds the same for the shaders in Metal, and `is_sheltered` for falling_weather.metal: change both.
#include "camera.slang"
#include "atmosphere.slang"

struct Open { float3 light; float all; };

// The last numbers of `zenith` and `horizon` say how much of the sky the clouds cover and how bright they are. atmosphere_tables.slang writes them.
[ForceInline] float3 sky_with_air(float3 direction) {
    float3 clouds = CLOUD_COLOR * (sky_colors.horizon.w * lerp(1.0, 0.8, 1 - pow(1 - saturate(direction.y), 2.6)));
    return lerp(lerp(clear_sky(direction), clouds, sky_colors.zenith.w), sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
}

[ForceInline] float3 sky_to(float3 direction) {
    if (has_air()) return sky_with_air(direction);
    float elevation = saturate(direction.y), sun_cosine = saturate(dot(direction, view.sun.xyz));
    float3 color = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 1 - pow(1 - elevation, 2.6));
    color += sky_colors.sun.rgb * (0.05 * pow(sun_cosine, 10.0) + 0.12 * pow(sun_cosine, 160.0));
    return lerp(color, sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
}

// `sky_light` has half the width and height of the other two.
[ForceInline] Open sky_filled(Texture2D<float4> sky_light, DepthTexture2D depth, Texture2D<float4> normals, float2 pixel, float3 position, float3 normal, float distance) {
    float2 half_position = (pixel - 0.5) / 2, half_cell = floor(half_position), fraction = half_position - half_cell;
    uint width, height;
    sky_light.GetDimensions(width, height);
    uint2 last_texel = uint2(width, height) - 1;
    float4 light_sum = 0;
    float weight_sum = 0;
    for (int i = 0; i < 4; i++) {
        float2 corner = float2(i & 1, i >> 1);
        uint2 half_texel = min(uint2(half_cell + corner), last_texel), full_texel = min(2 * half_texel, uint2(view.size.xy) - 1);
        float texel_depth = depth[full_texel];
        if (texel_depth <= 0) continue;
        float plane_offset = abs(dot(point_at(float2(full_texel) + 0.5, texel_depth) - position, normal)) / (0.01 * distance);
        float normal_match = saturate(dot(normals[full_texel].xyz, normal));
        float2 corner_weight = lerp(1 - fraction, fraction, corner);
        float weight = (corner_weight.x * corner_weight.y + 0.001) * (exp(-plane_offset * plane_offset) * normal_match * normal_match * normal_match * normal_match + 1e-4);
        light_sum += weight * sky_light[half_texel];
        weight_sum += weight;
    }
    light_sum /= max(weight_sum, 1e-9);
    return { light_sum.rgb, light_sum.a };
}
