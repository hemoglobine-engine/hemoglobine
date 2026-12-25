struct Mark { packed_float2 at, uv; uint ink, kind; float a, b; };

struct Place { float4 m; float2 t; float2 size; float4 fade; };

struct Drawn { float4 at [[position]]; float2 uv; float2 ab; float4 ink; uint kind [[flat]]; };

constant uint MARK_FLAT = 0, MARK_GLYPH = 1, MARK_EDGE = 2, MARK_LINE = 3, MARK_BOX = 4, MARK_DISC = 5, MARK_GRAIN = 6, MARK_PICTURE = 7, MARK_FIELD = 8, MARK_DOTS = 9, MARK_VEIL = 10, MARK_WARP = 11, MARK_TILE = 12, MARK_PLATE = 14, MARK_OWN = 64;

vertex Drawn ui_vs(uint i [[vertex_id]], device const Mark* marks [[buffer(0)]], constant Place& p [[buffer(1)]]) {
    Mark k = marks[i];
    float2 q = k.at;
    q = float2(p.m.x * q.x + p.m.y * q.y, p.m.z * q.x + p.m.w * q.y) + p.t;
    Drawn o;
    o.at = float4(q.x / p.size.x * 2 - 1, 1 - q.y / p.size.y * 2, 0, 1);
    o.uv = k.uv;
    o.ab = float2(k.a, k.b);
    o.ink = unpack_unorm4x8_to_float(k.ink) * float4(p.fade.rgb, p.fade.a);
    o.kind = k.kind;
    return o;
}

#include "ui_icons.metal"

fragment float4 ui_fs(Drawn v [[stage_in]], texture2d<float> glyphs [[texture(0)]], texture2d<float> grain [[texture(1)]],
                      texture2d<float> picture [[texture(2)]], texture2d<float> field [[texture(3)]],
                      float4 under [[color(0)]]) {
    constexpr sampler near(coord::pixel, filter::nearest), between(coord::pixel, filter::linear), rep(filter::linear, address::repeat), smooth(filter::linear, mip_filter::linear, address::clamp_to_edge), tile(filter::linear, mip_filter::linear, address::repeat);
    float4 c = v.ink;
    float a = 1;
    switch (v.kind) {
        case MARK_GLYPH: a = glyphs.sample(near, v.uv).r; break;
        case MARK_WARP: a = glyphs.sample(between, v.uv).r; break;
        case MARK_EDGE: a = saturate(v.ab.x + 0.5); break;
        case MARK_LINE: a = min(saturate(v.ab.y + 0.5 - abs(v.ab.x)), 2 * v.ab.y); break;
        case MARK_BOX: {
            float2 e = saturate(min(v.uv, v.ab - v.uv) + 0.5);
            a = e.x * e.y * min(v.ab.x, 1.0) * min(v.ab.y, 1.0);
            break;
        }
        case MARK_DISC: {
            float d = length(v.uv);
            a = v.ab.y > 0 ? min(saturate(v.ab.y + 0.5 - abs(d - v.ab.x)), 2 * v.ab.y) : saturate(v.ab.x + 0.5 - d);
            break;
        }
        case MARK_GRAIN: c.rgb *= mix(to_srgb(grain.sample(rep, v.uv).rgb), 1, v.ab.x); break;
        case MARK_VEIL: c.rgb *= 1 - v.ab.x * (1 - dot(under.rgb, float3(0.299, 0.587, 0.114))); break;
        case MARK_TILE: c *= picture.sample(tile, v.uv); break;
        case MARK_PICTURE: c *= picture.sample(smooth, v.uv); break;
        case MARK_PLATE: { float4 q = picture.sample(smooth, v.uv); c *= float4(q.rgb / max(q.a, 0.001), q.a); break; }
        case MARK_FIELD: a = saturate((field.sample(smooth, v.uv).r - 0.5) * v.ab.x + v.ab.y + 0.5); break;
        case MARK_DOTS: {
            float on = v.uv.x, step = v.uv.y, m = v.ab.x - step * floor(v.ab.x / step);
            a = max(saturate(min(m, on - m) + 0.5), saturate(m - step + 0.5));
            break;
        }
        default: if (v.kind >= MARK_OWN) c = own_mark(v.kind, c, v.uv, v.ab, picture, under); break;
    }
    return float4(c.rgb, c.a * a);
}
