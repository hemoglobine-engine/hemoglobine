#include "color_space.slang"
#include "samplers.slang"

// Only the Metal entry reads the ordered color attachment.
[[vk::input_attachment_index(0)]] [[vk::binding(0, 3)]] SubpassInput<float4> ui_below;

struct UiFragment { float4 position : SV_Position; float2 uv : TEXCOORD; float2 size : SIZE; float4 color : COLOR; nointerpolation uint kind : KIND; nointerpolation float paper : PAPER; };

[shader("vertex")]
UiFragment ui_vs(uint vertex_id : SV_VulkanVertexID) {
    Vertex corner = vertices[vertex_id];
    float4 matrix = placement.matrix;
    float2 pixel = float2(matrix.x * corner.x + matrix.y * corner.y, matrix.z * corner.x + matrix.w * corner.y) + placement.offset;
    UiFragment out;
    out.position = float4(pixel.x / placement.target_size.x * 2 - 1, 1 - pixel.y / placement.target_size.y * 2, 0, 1);
    out.uv = float2(corner.u, corner.v);
    out.size = float2(corner.a, corner.b);
    out.color = unpackUnorm4x8ToFloat(corner.color) * placement.tint;
    out.kind = corner.kind;
    out.paper = placement.display.x;
    return out;
}

#include "ui_icons.slang"

[ForceInline] float4 ui_color(UiFragment in, float4 background) {
    // Cached icons, custom art and colours are authored in sRGB. Metal's
    // ordered fetch sees the linear scene on an extended drawable.
    if (in.paper > 0) background.rgb = to_srgb(saturate(background.rgb / in.paper));
    float4 color = in.color;
    float coverage = 1;
    switch (in.kind) {
        case UI_GLYPH: coverage = glyph_nearest(glyphs, in.uv); break;
        case UI_TRANSFORMED_GLYPH: coverage = glyph_linear(glyphs, in.uv); break;
        case UI_LINE: coverage = min(saturate(in.size.y + 0.5 - abs(in.size.x)), 2 * in.size.y); break;
        case UI_RECT: {
            float2 edge = saturate(min(in.uv, in.size - in.uv) + 0.5);
            coverage = edge.x * edge.y * min(in.size.x, 1.0) * min(in.size.y, 1.0);
            break;
        }
        case UI_CIRCLE: {
            float distance = length(in.uv);
            coverage = in.size.y > 0 ? min(saturate(in.size.y + 0.5 - abs(distance - in.size.x)), 2 * in.size.y) : saturate(in.size.x + 0.5 - distance);
            break;
        }
        case UI_GRAIN: color.rgb *= lerp(to_srgb(sample_grain(grain, in.uv).rgb), 1, in.size.x); break;
        case UI_LUMINANCE_DIM: color.rgb *= 1 - in.size.x * (1 - dot(background.rgb, float3(0.299, 0.587, 0.114))); break;
        case UI_TILED_IMAGE: color *= sample_tile(picture, in.uv); break;
        case UI_IMAGE: color *= sample_image(picture, in.uv); break;
        case UI_CACHED_IMAGE: { float4 texel = sample_image(picture, in.uv); color *= float4(texel.rgb / max(texel.a, 0.001), texel.a); break; }
        case UI_SDF_GLYPH: coverage = saturate((sample_image(distance_field, in.uv).r - 0.5) * in.size.x + in.size.y + 0.5); break;
        case UI_DOTTED_LINE: {
            float dot_length = in.uv.x, dot_step = in.uv.y, dot_position = in.size.x - dot_step * floor(in.size.x / dot_step);
            coverage = max(saturate(min(dot_position, dot_length - dot_position) + 0.5), saturate(dot_position - dot_step + 0.5));
            break;
        }
        default: if (in.kind >= UI_FIRST_CUSTOM) color = draw_custom_kind(in.kind, color, in.uv, in.size, picture, background); break;
    }
    if (in.paper > 0) color.rgb = to_linear(saturate(color.rgb)) * in.paper;
    return float4(color.rgb, color.a * coverage);
}

[shader("fragment")]
float4 ui_fs(UiFragment in) : SV_Target {
    return ui_color(in, ui_below.SubpassLoad());
}

// Dynamic rendering on Vulkan has no ordered color fetch. Use mid grey
// for the luminance dim and custom icons that ask about their background.
// All kinds retain the regular alpha blend against the real destination.
[shader("fragment")]
float4 ui_blend_fs(UiFragment in) : SV_Target {
    float3 grey = in.paper > 0 ? to_linear(float3(0.5)) * in.paper : float3(0.5);
    return ui_color(in, float4(grey, 1.0));
}
