struct UiFragment { float4 position [[position]]; float2 uv; float2 size; float4 color; uint kind [[flat]]; };

vertex UiFragment ui_vs(uint i [[vertex_id]], UI_ARGS) {
    Vertex corner = vertices[i];
    float4 m = placement.matrix;
    float2 pixel = float2(m.x * corner.x + m.y * corner.y, m.z * corner.x + m.w * corner.y) + placement.offset;
    UiFragment o;
    o.position = float4(pixel.x / placement.target_size.x * 2 - 1, 1 - pixel.y / placement.target_size.y * 2, 0, 1);
    o.uv = float2(corner.u, corner.v);
    o.size = float2(corner.a, corner.b);
    o.color = unpack_unorm4x8_to_float(corner.color) * placement.tint;
    o.kind = corner.kind;
    return o;
}

#include "ui_icons.metal"

fragment float4 ui_fs(UiFragment v [[stage_in]], texture2d<float> glyphs [[texture(0)]], texture2d<float> grain [[texture(1)]],
                      texture2d<float> picture [[texture(2)]], texture2d<float> field [[texture(3)]],
                      float4 under [[color(0)]]) {
    constexpr sampler near(coord::pixel, filter::nearest), between(coord::pixel, filter::linear), rep(filter::linear, address::repeat), smooth(filter::linear, mip_filter::linear, address::clamp_to_edge), tile(filter::linear, mip_filter::linear, address::repeat);
    float4 c = v.color;
    float a = 1;
    switch (v.kind) {
        case UI_GLYPH: a = glyphs.sample(near, v.uv).r; break;
        case UI_TRANSFORMED_GLYPH: a = glyphs.sample(between, v.uv).r; break;
        case UI_LINE: a = min(saturate(v.size.y + 0.5 - abs(v.size.x)), 2 * v.size.y); break;
        case UI_RECT: {
            float2 e = saturate(min(v.uv, v.size - v.uv) + 0.5);
            a = e.x * e.y * min(v.size.x, 1.0) * min(v.size.y, 1.0);
            break;
        }
        case UI_CIRCLE: {
            float d = length(v.uv);
            a = v.size.y > 0 ? min(saturate(v.size.y + 0.5 - abs(d - v.size.x)), 2 * v.size.y) : saturate(v.size.x + 0.5 - d);
            break;
        }
        case UI_GRAIN: c.rgb *= mix(to_srgb(grain.sample(rep, v.uv).rgb), 1, v.size.x); break;
        case UI_LUMINANCE_DIM: c.rgb *= 1 - v.size.x * (1 - dot(under.rgb, float3(0.299, 0.587, 0.114))); break;
        case UI_TILED_IMAGE: c *= picture.sample(tile, v.uv); break;
        case UI_IMAGE: c *= picture.sample(smooth, v.uv); break;
        case UI_CACHED_IMAGE: { float4 q = picture.sample(smooth, v.uv); c *= float4(q.rgb / max(q.a, 0.001), q.a); break; }
        case UI_SDF_GLYPH: a = saturate((field.sample(smooth, v.uv).r - 0.5) * v.size.x + v.size.y + 0.5); break;
        case UI_DOTTED_LINE: {
            float on = v.uv.x, step = v.uv.y, m = v.size.x - step * floor(v.size.x / step);
            a = max(saturate(min(m, on - m) + 0.5), saturate(m - step + 0.5));
            break;
        }
        default: if (v.kind >= UI_FIRST_CUSTOM) c = draw_custom_kind(v.kind, c, v.uv, v.size, picture, under); break;
    }
    return float4(c.rgb, c.a * a);
}
