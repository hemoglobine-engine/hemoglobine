// Follows a ray through the depth of the picture. The mirrors of the surfaces and of the water use it.
#include "camera.slang"

// `pixel` is where the ray meets a surface, and `share` is 0 when it meets none that the picture shows. It fades at the edge of the picture and at the end of the ray.
struct ScreenHit { float2 pixel; float pixels_away; float share; };

// Projected stepping with perspective-correct depth (McGuire and Mara,
// Efficient GPU Screen-Space Ray Tracing, 2014). No source for the stride,
// bias, refinement count or fade distances.
// `thickness` is how deep a surface goes behind what the picture shows of it, in meters.
[ForceInline] ScreenHit trace_screen(DepthTexture2D depths, float3 origin, float3 way, float distance, uint steps, float thickness) {
    const ScreenHit NOTHING = { float2(0), 0, 0 };
    if (view.ortho_span > 0) return NOTHING;
    float towards_camera = dot(way, view.back.xyz);
    if (towards_camera > 0) distance = min(distance, (view_depth(origin) - view.near_distance) / towards_camera);
    if (distance <= 0) return NOTHING;
    float4 a = to_clip(origin), b = to_clip(origin + way * distance);
    if (a.w <= 0 || b.w <= 0) return NOTHING;
    float2 start = (a.xy / a.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    float2 travel = (b.xy / b.w - a.xy / a.w) * float2(0.5, -0.5) * view.size.xy;
    if (any(start < 0) || any(start >= view.size.xy)) return NOTHING;
    float2 edge = select(travel > 0, view.size.xy - start, start);
    float2 exits = edge / max(abs(travel), 1e-5);
    float end = min(1.0, min(exits.x, exits.y));
    float span = max(abs(travel.x), abs(travel.y)) * end;
    if (span < 2) return NOTHING;
    uint count = min(steps, uint(ceil(span / 2)));
    float previous = 0;
    for (uint i = 1; i <= count; i++) {
        float t = end * i / count;
        float2 pixel = start + travel * t;
        if (any(pixel < 0) || any(pixel >= view.size.xy)) break;
        float depth = depths[uint2(pixel)];
        float inverse = lerp(1 / a.w, 1 / b.w, t);
        if (depth <= view.near_distance * inverse) { previous = t; continue; }
        // At the first crossing, bracket the visible front of the hit.
        for (uint refine = 0; refine < 5; refine++) {
            float mid = (previous + t) * 0.5;
            float d = depths[uint2(start + travel * mid)];
            if (d <= view.near_distance * lerp(1 / a.w, 1 / b.w, mid)) previous = mid;
            else t = mid;
        }
        pixel = start + travel * t;
        depth = depths[uint2(pixel)];
        float gap = 1 / lerp(1 / a.w, 1 / b.w, t) - view.near_distance / max(depth, 1e-8);
        if (gap < 0 || gap > thickness || length(pixel - start) < 1.5) break;
        float2 uv = pixel * view.size.zw, border = min(uv, 1 - uv);
        return { pixel, length(pixel - start), smoothstep(0, 0.05, min(border.x, border.y)) * (1 - smoothstep(0.8, 1.0, t)) };
    }
    return NOTHING;
}
