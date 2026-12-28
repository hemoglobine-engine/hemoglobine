#include "camera.slang"
#include "line_renderer_style.slang"

struct LineFragment { float4 position : SV_Position; nointerpolation uint index : INDEX; };

[shader("vertex")]
LineFragment line_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    Line line = lines[instance_id];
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
    out.position = float4((pixel.x * view.size.z * 2 - 1) * depth, (1 - pixel.y * view.size.w * 2) * depth, line_depth(view.near_distance, depth), depth);
    if (view.ortho_span > 0) out.position = float4(out.position.xy / depth, 1 - (depth - view.near_distance) / view.ortho_span, 1);
    out.index = instance_id;
    return out;
}

[ForceInline] float4 line_color(Line line, float2 pixel) {
    float2 delta = line.end - line.start;
    float fraction = saturate(dot(pixel - line.start, delta) / max(dot(delta, delta), 1e-6));
    float coverage = 1 - smoothstep(line.half_width - 0.5, line.half_width + 0.5, distance(pixel, line.start + delta * fraction));
    if ((line.flags & DASHED) != 0) {
        float line_distance = lerp(line.start_distance, line.end_distance, fraction), half_dash = 0.5 * style.dash_length;
        coverage *= 1 - smoothstep(-0.5, 0.5, (abs(line_distance - style.dash_period * floor(line_distance / style.dash_period) - half_dash) - half_dash) * view.pixels_per_point);
    }
    return float4(colors[line.color].rgb, coverage * line.opacity);
}

[shader("fragment")]
float4 line_fs(LineFragment in) : SV_Target {
    float4 color = line_color(lines[in.index], in.position.xy - view.jitter);
    if (color.a <= 0) discard;
    return color;
}

[shader("fragment")]
float4 line_xray_fs(LineFragment in) : SV_Target {
    if ((lines[in.index].flags & XRAY) == 0) discard;
    float2 pixel = in.position.xy - view.jitter;
    if (style.xray_hatch_spacing > 0 && frac((pixel.x + pixel.y) / style.xray_hatch_spacing) >= 0.5) discard;
    float4 color = line_color(lines[in.index], pixel);
    if (color.a <= 0) discard;
    return float4(color.rgb, color.a * style.xray_opacity);
}
