struct UiFragment { float4 position [[position]]; float2 uv; float2 size; float4 color; uint kind [[flat]]; };

vertex UiFragment ui_vs(uint vertex_id [[vertex_id]], UI_ARGS) {
    Vertex corner = vertices[vertex_id];
    float4 matrix = placement.matrix;
    float2 pixel = float2(matrix.x * corner.x + matrix.y * corner.y, matrix.z * corner.x + matrix.w * corner.y) + placement.offset;
    UiFragment out;
    out.position = float4(pixel.x / placement.target_size.x * 2 - 1, 1 - pixel.y / placement.target_size.y * 2, 0, 1);
    out.uv = float2(corner.u, corner.v);
    out.size = float2(corner.a, corner.b);
    out.color = unpack_unorm4x8_to_float(corner.color) * placement.tint;
    out.kind = corner.kind;
    return out;
}

#include "ui_icons.metal"

fragment float4 ui_fs(UiFragment in [[stage_in]], texture2d<float> glyphs [[texture(0)]], texture2d<float> grain [[texture(1)]],
                      texture2d<float> picture [[texture(2)]], texture2d<float> distance_field [[texture(3)]],
                      float4 background [[color(0)]]) {
    constexpr sampler nearest_sampler(coord::pixel, filter::nearest), linear_sampler(coord::pixel, filter::linear), repeat_sampler(filter::linear, address::repeat), image_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge), tile_sampler(filter::linear, mip_filter::linear, address::repeat);
    float4 color = in.color;
    float coverage = 1;
    switch (in.kind) {
        case UI_GLYPH: coverage = glyphs.sample(nearest_sampler, in.uv).r; break;
        case UI_TRANSFORMED_GLYPH: coverage = glyphs.sample(linear_sampler, in.uv).r; break;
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
        case UI_GRAIN: color.rgb *= mix(to_srgb(grain.sample(repeat_sampler, in.uv).rgb), 1, in.size.x); break;
        case UI_LUMINANCE_DIM: color.rgb *= 1 - in.size.x * (1 - dot(background.rgb, float3(0.299, 0.587, 0.114))); break;
        case UI_TILED_IMAGE: color *= picture.sample(tile_sampler, in.uv); break;
        case UI_IMAGE: color *= picture.sample(image_sampler, in.uv); break;
        case UI_CACHED_IMAGE: { float4 texel = picture.sample(image_sampler, in.uv); color *= float4(texel.rgb / max(texel.a, 0.001), texel.a); break; }
        case UI_SDF_GLYPH: coverage = saturate((distance_field.sample(image_sampler, in.uv).r - 0.5) * in.size.x + in.size.y + 0.5); break;
        case UI_DOTTED_LINE: {
            float dot_length = in.uv.x, dot_step = in.uv.y, dot_position = in.size.x - dot_step * floor(in.size.x / dot_step);
            coverage = max(saturate(min(dot_position, dot_length - dot_position) + 0.5), saturate(dot_position - dot_step + 0.5));
            break;
        }
        default: if (in.kind >= UI_FIRST_CUSTOM) color = draw_custom_kind(in.kind, color, in.uv, in.size, picture, background); break;
    }
    return float4(color.rgb, color.a * coverage);
}
