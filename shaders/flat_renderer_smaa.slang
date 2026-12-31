// Smooths the edges of one finished picture by their shape: SMAA (Jimenez, Echevarria, Sousa and Gutierrez, "SMAA: Enhanced Subpixel Morphological Antialiasing", Computer Graphics Forum 31, 2012), with the numbers of its preset High in SMAA.hlsl.
// The first pass marks the edges, the second finds the shape of each one and how much of a pixel it cuts off, and the third mixes each pixel with its neighbours.
// The areas come from the formula of AreaTex.py and not from its table, so an edge has no longest shape. Diagonal shapes have no search of their own: they count as steps.
#include "color_space.slang"
#include "flat_renderer_data.slang"
#include "fullscreen.slang"

// The numbers follow `FxaaPass.draw_shapes` in modules/rendering/flat_renderer/fxaa.blood.
[[vk::binding(0, 1)]] Texture2D<float4> shown_colors : register(t0);
// Red is an edge to the left of the pixel, and green one above it.
[[vk::binding(1, 1)]] Texture2D<float4> shape_edges : register(t1);
// What the pixel takes from above, what the one above takes from it, and the same for the left side.
[[vk::binding(2, 1)]] Texture2D<float4> shape_weights : register(t2);

static const float SHAPE_THRESHOLD = 0.1, NEARBY_CONTRAST = 2, CORNER_ROUNDING = 0.25;
// 16 steps of two pixels each.
static const int SHAPE_SEARCH = 32;
// Short arches look better with less area up to this length (AreaTex.py, `SMOOTH_MAX_DISTANCE`).
static const float SMOOTH_ARCH_LENGTH = 32;

// The weights for the brightness are those of SMAA.hlsl.
[ForceInline] float shape_brightness(int2 pixel) { return dot(saturate(shown_colors[uint2(clamp(pixel, int2(0), int2(output_size.xy) - 1))].rgb), float3(0.2126, 0.7152, 0.0722)); }

[shader("fragment")]
float4 smaa_edges_fs(Full in) : SV_Target {
    int2 pixel = int2(in.at.xy);
    float own = shape_brightness(pixel), left = shape_brightness(pixel - int2(1, 0)), above = shape_brightness(pixel - int2(0, 1));
    float2 step_size = abs(own - float2(left, above)), edges = step(SHAPE_THRESHOLD, step_size);
    if (all(edges == 0)) discard;
    // A much stronger edge right beside this one hides it.
    float2 beyond = abs(own - float2(shape_brightness(pixel + int2(1, 0)), shape_brightness(pixel + int2(0, 1))));
    float2 before = abs(float2(left, above) - float2(shape_brightness(pixel - int2(2, 0)), shape_brightness(pixel - int2(0, 2))));
    float2 strongest = max(step_size, max(beyond, before));
    edges *= step(max(strongest.x, strongest.y), NEARBY_CONTRAST * step_size);
    return float4(edges, 0, 0);
}

// `is_row` looks along a row at the edges above its pixels, and otherwise down a column at the edges to the left. So one search serves both.
[ForceInline] int2 turned(int2 along_across, bool is_row) { return is_row ? along_across : along_across.yx; }
[ForceInline] bool has_edge(int2 pixel, bool is_row) { float4 edges = shape_edges[uint2(max(pixel, int2(0)))]; return all(pixel >= 0) && all(pixel < int2(output_size.xy)) && (is_row ? edges.g : edges.r) > 0.5; }

// The area between the edge and the line from `first` to `second`, in the pixel from `from` to `from + 1`: on the near side of the edge, and beyond it.
[ForceInline] float2 cut_area(float2 first, float2 second, float from) {
    float low = max(from, first.x), high = min(from + 1, second.x), width = high - low, slope = (second.y - first.y) / (second.x - first.x);
    if (width <= 0) return 0;
    float start = first.y + slope * (low - first.x), end = first.y + slope * (high - first.x);
    if (start * end >= 0) {
        float area = 0.5 * (start + end) * width;
        return area < 0 ? float2(-area, 0) : float2(0, area);
    }
    float zero = width * start / (start - end), head = 0.5 * abs(start) * zero, tail = 0.5 * abs(end) * (width - zero);
    return start < 0 ? float2(head, tail) : float2(tail, head);
}

// How far the edge goes on to one side, and where it turns at the end: 1 away from the pixel, -1 towards it, 0 for neither, and 2 for both.
struct ShapeEnd { float distance; int turn; };

[ForceInline] ShapeEnd shape_end(int2 pixel, int direction, bool is_row) {
    int2 along = turned(int2(direction, 0), is_row), across = turned(int2(0, 1), is_row), corner = direction > 0 ? along : int2(0);
    for (int i = 0; i < SHAPE_SEARCH; i++) {
        int2 here = pixel + along * i;
        bool towards = has_edge(here + corner, !is_row), away = has_edge(here + corner - across, !is_row);
        if (towards || away) return { float(i), towards && away ? 2 : away ? 1 : -1 };
        if (!has_edge(here + along, is_row)) return { float(i), 0 };
    }
    return { float(SHAPE_SEARCH), 0 };
}

[ForceInline] float2 shape_areas(int2 pixel, bool is_row) {
    ShapeEnd first = shape_end(pixel, -1, is_row), second = shape_end(pixel, 1, is_row);
    int start = first.turn, end = second.turn;
    // An end that turns to both sides follows the other end.
    if (start == 2) start = end == 2 ? 0 : -end;
    if (end == 2) end = -start;
    if (start == 0 && end == 0) return 0;
    float from = first.distance, whole = first.distance + second.distance + 1;
    float2 left = float2(0, 0.5 * start), right = float2(whole, 0.5 * end), middle = float2(0.5 * whole, 0);
    float2 areas;
    if (start == -end) areas = cut_area(left, right, from);
    else {
        areas = (start == 0 ? float2(0) : cut_area(left, middle, from)) + (end == 0 ? float2(0) : cut_area(middle, right, from));
        if (start == end) areas = lerp(sqrt(areas * 2) * 0.5, areas, saturate(whole / SMOOTH_ARCH_LENGTH));
    }
    // A real corner keeps most of its shape.
    int2 along = turned(int2(1, 0), is_row), across = turned(int2(0, 1), is_row);
    float2 nearer = step(float2(first.distance, second.distance), float2(second.distance, first.distance));
    float2 rounding = (1 - CORNER_ROUNDING) * nearer / (nearer.x + nearer.y);
    int2 head = pixel - along * int(first.distance), tail = pixel + along * int(second.distance + 1);
    float2 kept = 1;
    kept.x -= rounding.x * (has_edge(head + across, !is_row) ? 1 : 0) + rounding.y * (has_edge(tail + across, !is_row) ? 1 : 0);
    kept.y -= rounding.x * (has_edge(head - across * 2, !is_row) ? 1 : 0) + rounding.y * (has_edge(tail - across * 2, !is_row) ? 1 : 0);
    return areas * saturate(kept);
}

[shader("fragment")]
float4 smaa_weights_fs(Full in) : SV_Target {
    int2 pixel = int2(in.at.xy);
    float4 weights = 0;
    if (has_edge(pixel, true)) weights.xy = shape_areas(pixel, true);
    if (has_edge(pixel, false)) weights.zw = shape_areas(pixel, false);
    return weights;
}

[ForceInline] float4 shown_light(int2 pixel) { float4 color = shown_colors[uint2(clamp(pixel, int2(0), int2(output_size.xy) - 1))]; return float4(to_linear(color.rgb), color.a); }
[ForceInline] float4 weights_at(int2 pixel) { return any(pixel >= int2(output_size.xy)) ? float4(0) : shape_weights[uint2(pixel)]; }

[shader("fragment")]
float4 smaa_blend_fs(Full in) : SV_Target {
    int2 pixel = int2(in.at.xy);
    float4 own = weights_at(pixel);
    float above = own.x, left = own.z, below = weights_at(pixel + int2(0, 1)).y, right = weights_at(pixel + int2(1, 0)).w;
    if (above + left + below + right < 1e-5) return shown_colors[uint2(pixel)];
    // The stronger direction wins (SMAA.hlsl, `SMAANeighborhoodBlendingPS`).
    bool is_row = max(left, right) > max(above, below);
    float2 shares = is_row ? float2(left, right) : float2(above, below);
    int2 way = is_row ? int2(1, 0) : int2(0, 1);
    float4 color = shown_light(pixel), first = lerp(color, shown_light(pixel - way), shares.x), second = lerp(color, shown_light(pixel + way), shares.y);
    float4 mixed = (first * shares.x + second * shares.y) / (shares.x + shares.y);
    return float4(to_srgb(mixed.rgb), mixed.a);
}
