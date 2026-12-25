#include "line_renderer_style.metal"

struct LineFragment { float4 position [[position]]; uint index [[flat]]; };

vertex LineFragment stroke_vs(uint i [[vertex_id]], uint n [[instance_id]], constant View& v [[buffer(0)]], LINE_LIST) {
    constant Line& line = lines[n];
    float2 along = line.end - line.start;
    float len = length(along);
    float2 direction = len > 1e-4 ? along / len : float2(1, 0), side = float2(-direction.y, direction.x);
    float room = line.half_width + 1;
    bool at_end = (i & 1) != 0;
    float past = (line.flags & (at_end ? FLAT_CAP_END : FLAT_CAP_START)) != 0 ? 0.0 : (at_end ? room : -room);
    float2 pixel = (at_end ? line.end : line.start) + direction * past + side * ((i & 2) != 0 ? room : -room);
    float depth = at_end ? line.end_depth : line.start_depth;
    LineFragment o;
    o.position = float4((pixel.x * v.size.z * 2 - 1) * depth, (1 - pixel.y * v.size.w * 2) * depth, stroke_depth(v, v.back.w, depth), depth);
    o.index = n;
    return o;
}

static inline float4 line_color(constant View& v, constant LineStyle& style, constant float4* colors, constant Line& line, float2 pixel) {
    float2 along = line.end - line.start;
    float t = saturate(dot(pixel - line.start, along) / max(dot(along, along), 1e-6));
    float cover = 1 - smoothstep(line.half_width - 0.5, line.half_width + 0.5, distance(pixel, line.start + along * t));
    if ((line.flags & DASHED) != 0) {
        float s = mix(line.start_distance, line.end_distance, t), half_on = 0.5 * style.dash_length;
        cover *= 1 - smoothstep(-0.5, 0.5, (abs(s - style.dash_period * floor(s / style.dash_period) - half_on) - half_on) * v.unit.x);
    }
    return float4(colors[line.color].rgb, cover * line.opacity);
}

fragment float4 stroke_fs(LineFragment o [[stage_in]], constant View& v [[buffer(0)]], LINE_LIST, LINE_STYLE) {
    float4 c = line_color(v, style, colors, lines[o.index], o.position.xy);
    if (c.a <= 0) discard_fragment();
    return c;
}

fragment float4 stroke_ghost_fs(LineFragment o [[stage_in]], constant View& v [[buffer(0)]], LINE_LIST, LINE_STYLE) {
    if ((lines[o.index].flags & XRAY) == 0) discard_fragment();
    if (style.xray_hatch_spacing > 0 && fract((o.position.x + o.position.y) / style.xray_hatch_spacing) >= 0.5) discard_fragment();
    float4 c = line_color(v, style, colors, lines[o.index], o.position.xy);
    if (c.a <= 0) discard_fragment();
    return float4(c.rgb, c.a * style.xray_opacity);
}
