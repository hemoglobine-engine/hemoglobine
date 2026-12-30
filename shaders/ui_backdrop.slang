// The blurred copy of the world behind the frosted panels of the interface.
// It follows the dual filter of SANG (vendor/ui/linux/backdrop.wgsl.inc): the picture shrinks to a sixteenth of its width and height and grows back to a quarter. All steps work on linear light.
#include "color_space.slang"
#include "samplers.slang"

// The number follows `draw_blur_step` in modules/interface/game_ui/backdrop.blood.
[[vk::binding(0, 1)]] Texture2D<float4> blur_source : register(t0);

struct BackdropFragment { float4 position : SV_Position; float2 uv : TEXCOORD; };

// One triangle over the whole target.
[shader("vertex")]
BackdropFragment backdrop_vs(uint vertex_id : SV_VulkanVertexID) {
    BackdropFragment out;
    out.position = float4(vertex_id == 1 ? 3 : -1, vertex_id == 2 ? 3 : -1, 0, 1);
    out.uv = float2(out.position.x * 0.5 + 0.5, 0.5 - out.position.y * 0.5);
    return out;
}

[ForceInline] float2 texel_size() {
    uint width, height;
    blur_source.GetDimensions(width, height);
    return 1 / float2(width, height);
}

[ForceInline] float3 light_at(float2 uv) { return sample_linear(blur_source, uv).rgb; }

// From the full size to a quarter: four linear reads cover the 4 by 4 pixels under each new one.
[ForceInline] float4 shrunk(float2 uv, bool is_srgb) {
    float2 texel = texel_size();
    float3 sum = 0;
    for (int i = 0; i < 4; i++) {
        float3 color = light_at(uv + (float2(i & 1, i >> 1) * 2 - 1) * texel);
        sum += is_srgb ? to_linear(color) : max(color, 0.0);
    }
    return float4(sum / 4, 1);
}

// The picture of a standard display holds sRGB.
[shader("fragment")]
float4 shrink_fs(BackdropFragment in) : SV_Target { return shrunk(in.uv, true); }

// The picture of an HDR display holds linear light. `ui.slang` divides by the paper white later.
[shader("fragment")]
float4 shrink_linear_fs(BackdropFragment in) : SV_Target { return shrunk(in.uv, false); }

[shader("fragment")]
float4 halve_backdrop_fs(BackdropFragment in) : SV_Target {
    float2 reach = 1.5 * texel_size();
    float3 sum = light_at(in.uv) * 4;
    for (int i = 0; i < 4; i++) sum += light_at(in.uv + (float2(i & 1, i >> 1) * 2 - 1) * reach);
    return float4(sum / 8, 1);
}

[shader("fragment")]
float4 enlarge_backdrop_fs(BackdropFragment in) : SV_Target {
    float2 reach = 0.8 * texel_size();
    float3 sum = light_at(in.uv + float2(-2 * reach.x, 0)) + light_at(in.uv + float2(2 * reach.x, 0)) + light_at(in.uv + float2(0, -2 * reach.y)) + light_at(in.uv + float2(0, 2 * reach.y));
    for (int i = 0; i < 4; i++) sum += light_at(in.uv + (float2(i & 1, i >> 1) * 2 - 1) * reach) * 2;
    return float4(sum / 12, 1);
}
