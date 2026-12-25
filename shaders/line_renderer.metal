#include "line_renderer_style.metal"

struct LineFragment { float4 position [[position]]; uint index [[flat]]; };

vertex LineFragment line_vs(uint vertex_id [[vertex_id]], uint instance_id [[instance_id]], constant View& view [[buffer(VIEW_SLOT)]], LINE_LIST) {
    constant Line& line = lines[instance_id];
    float2 delta = line.end - line.start;
    float line_length = length(delta);
    float2 direction = line_length > 1e-4 ? delta / line_length : float2(1, 0), normal = float2(-direction.y, direction.x);
    float margin = line.half_width + 1;
    bool at_end = (vertex_id & 1) != 0;
    float overhang = (line.flags & (at_end ? FLAT_CAP_END : FLAT_CAP_START)) != 0 ? 0.0 : (at_end ? margin : -margin);
    // The processor computes the ends of a line without the jitter, and everything else in the pass has it.
    float2 pixel = (at_end ? line.end : line.start) + direction * overhang + normal * ((vertex_id & 2) != 0 ? margin : -margin) + view.jitter;
    float depth = at_end ? line.end_depth : line.start_depth;
    LineFragment out;
    out.position = float4((pixel.x * view.size.z * 2 - 1) * depth, (1 - pixel.y * view.size.w * 2) * depth, line_depth(view, view.near_distance, depth), depth);
    out.index = instance_id;
    return out;
}

static inline float4 line_color(constant View& view, constant LineStyle& style, constant float4* colors, constant Line& line, float2 pixel) {
    float2 delta = line.end - line.start;
    float fraction = saturate(dot(pixel - line.start, delta) / max(dot(delta, delta), 1e-6));
    float coverage = 1 - smoothstep(line.half_width - 0.5, line.half_width + 0.5, distance(pixel, line.start + delta * fraction));
    if ((line.flags & DASHED) != 0) {
        float line_distance = mix(line.start_distance, line.end_distance, fraction), half_dash = 0.5 * style.dash_length;
        coverage *= 1 - smoothstep(-0.5, 0.5, (abs(line_distance - style.dash_period * floor(line_distance / style.dash_period) - half_dash) - half_dash) * view.pixels_per_point);
    }
    return float4(colors[line.color].rgb, coverage * line.opacity);
}

fragment float4 line_fs(LineFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], LINE_LIST, LINE_STYLE) {
    float4 color = line_color(view, style, colors, lines[in.index], in.position.xy - view.jitter);
    if (color.a <= 0) discard_fragment();
    return color;
}

fragment float4 line_xray_fs(LineFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], LINE_LIST, LINE_STYLE) {
    if ((lines[in.index].flags & XRAY) == 0) discard_fragment();
    float2 pixel = in.position.xy - view.jitter;
    if (style.xray_hatch_spacing > 0 && fract((pixel.x + pixel.y) / style.xray_hatch_spacing) >= 0.5) discard_fragment();
    float4 color = line_color(view, style, colors, lines[in.index], pixel);
    if (color.a <= 0) discard_fragment();
    return float4(color.rgb, color.a * style.xray_opacity);
}
