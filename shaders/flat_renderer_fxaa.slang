// Smooths the edges of one finished picture, without the frames before it: FXAA (Lottes, "FXAA", NVIDIA, 2009) in the short form of SANG, gpu_wgsl_post.blood, `fs_fxaa`.
// It reads the colours as the screen shows them, because the eye finds edges in those and not in the light.
#include "flat_renderer_data.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// The number follows `FxaaPass.draw` in modules/rendering/flat_renderer/fxaa.blood.
[[vk::binding(0, 1)]] Texture2D<float4> film_colors : register(t0);

// The usual weights for colours of a screen (ITU-R BT.601).
[ForceInline] float shown_brightness(float4 color) { return dot(saturate(color.rgb), float3(0.299, 0.587, 0.114)); }

// The alpha holds the extra light of an HDR screen. It moves with the colour, so a bright edge gets smooth too.
[shader("fragment")]
float4 fxaa_fs(Full in) : SV_Target {
    float2 step = output_size.zw, uv = in.at.xy * step;
    float4 middle = film_colors[uint2(in.at.xy)];
    float4 up_left = sample_linear(film_colors, uv + float2(-1, -1) * step), up_right = sample_linear(film_colors, uv + float2(1, -1) * step);
    float4 down_left = sample_linear(film_colors, uv + float2(-1, 1) * step), down_right = sample_linear(film_colors, uv + float2(1, 1) * step);
    float m = shown_brightness(middle), nw = shown_brightness(up_left), ne = shown_brightness(up_right), sw = shown_brightness(down_left), se = shown_brightness(down_right);
    float darkest = min(m, min(min(nw, ne), min(sw, se))), brightest = max(m, max(max(nw, ne), max(sw, se)));
    if (brightest - darkest < max(fxaa.x, 0.0001)) return middle;
    // Along the edge, up to 8 pixels to each side.
    float2 way = float2(sw + se - nw - ne, nw + sw - ne - se);
    float least = max((nw + ne + sw + se) * (0.25 * 0.125), 1.0 / 128);
    way = clamp(way / (min(abs(way.x), abs(way.y)) + least), -8.0, 8.0) * step;
    float4 near = 0.5 * (sample_linear(film_colors, uv + way * (1.0 / 3 - 0.5)) + sample_linear(film_colors, uv + way * (2.0 / 3 - 0.5)));
    float4 far = near * 0.5 + 0.25 * (sample_linear(film_colors, uv - way * 0.5) + sample_linear(film_colors, uv + way * 0.5));
    // The far reads left the edge when they are darker or brighter than all that lies around the pixel.
    float f = shown_brightness(far);
    float4 color = f < darkest || f > brightest ? near : far;
    // At full softening the mean of the five pixels gets this share, as in SANG.
    return lerp(color, (up_left + up_right + down_left + down_right + middle) * 0.2, fxaa.y * 0.35);
}
