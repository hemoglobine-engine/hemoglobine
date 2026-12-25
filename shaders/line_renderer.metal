#include "line_renderer_style.metal"

struct Stroke { float4 a, b, pen; };
struct StrokeStyle { float4 dash; float4 colors[1]; };
constant uint FLAT_A = 1, FLAT_B = 2, DASHED = 4, GHOST = 8;

struct StrokeV { float4 at [[position]]; uint n [[flat]]; };

vertex StrokeV stroke_vs(uint i [[vertex_id]], uint n [[instance_id]], constant View& v [[buffer(0)]], constant Stroke* s [[buffer(1)]]) {
    Stroke k = s[n];
    float2 d = k.b.xy - k.a.xy;
    float len = length(d);
    float2 u = len > 1e-4 ? d / len : float2(1, 0), side = float2(-u.y, u.x);
    float room = k.pen.x + 1;
    bool end = (i & 1) != 0;
    float past = (uint(k.pen.z) & (end ? FLAT_B : FLAT_A)) != 0 ? 0.0 : (end ? room : -room);
    float2 p = (end ? k.b.xy : k.a.xy) + u * past + side * ((i & 2) != 0 ? room : -room);
    float z = end ? k.b.z : k.a.z;
    StrokeV o;
    o.at = float4((p.x * v.size.z * 2 - 1) * z, (1 - p.y * v.size.w * 2) * z, stroke_depth(v, v.back.w, z), z);
    o.n = n;
    return o;
}

static inline float4 stroke_ink(constant View& v, constant StrokeStyle& style, Stroke k, float2 frag) {
    float2 d = k.b.xy - k.a.xy;
    float t = saturate(dot(frag - k.a.xy, d) / max(dot(d, d), 1e-6));
    float cover = 1 - smoothstep(k.pen.x - 0.5, k.pen.x + 0.5, distance(frag, k.a.xy + d * t));
    if ((uint(k.pen.z) & DASHED) != 0) {
        float s = mix(k.a.w, k.b.w, t), half_on = 0.5 * style.dash.x;
        cover *= 1 - smoothstep(-0.5, 0.5, (abs(s - style.dash.y * floor(s / style.dash.y) - half_on) - half_on) * v.unit.x);
    }
    return float4(style.colors[uint(k.pen.y)].rgb, cover * k.pen.w);
}

fragment float4 stroke_fs(StrokeV o [[stage_in]], constant View& v [[buffer(0)]], constant Stroke* s [[buffer(1)]], constant StrokeStyle& style [[buffer(2)]]) {
    float4 c = stroke_ink(v, style, s[o.n], o.at.xy);
    if (c.a <= 0) discard_fragment();
    return c;
}

fragment float4 stroke_ghost_fs(StrokeV o [[stage_in]], constant View& v [[buffer(0)]], constant Stroke* s [[buffer(1)]], constant StrokeStyle& style [[buffer(2)]]) {
    if ((uint(s[o.n].pen.z) & GHOST) == 0) discard_fragment();
    if (style.dash.z > 0 && fract((o.at.x + o.at.y) / style.dash.z) >= 0.5) discard_fragment();
    float4 c = stroke_ink(v, style, s[o.n], o.at.xy);
    if (c.a <= 0) discard_fragment();
    return float4(c.rgb, c.a * style.dash.w);
}
