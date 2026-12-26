// Blurs what moves while the shutter of the camera is open.
// It follows McGuire, Hennessy, Bukowski and Osman, "A Reconstruction Filter for Plausible Motion Blur", I3D 2012, which the comments call the paper. Each pixel looks along the longest way around it. A thing that moves over its surroundings covers a part of them, and a thing at rest stays sharp.
// Guertin, McGuire and Nowrouzezahrai, "A Fast and Stable Feature-Aware Motion Blur Filter", 2013, give the comparison of two distances and the numbers.
#include "flat_renderer_data.slang"
#include "flat_renderer_motion.slang"
#include "fullscreen.slang"

// The numbers follow `MotionBlurPasses.draw` in modules/rendering/flat_renderer/motion_blur.blood.
// A way goes from the middle of the blur to its end, in pixels of the picture. The third number is the distance of the surface.
[[vk::binding(0, 1)]] Texture2D<float4> ways : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> widest_ways : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> unblurred_picture : register(t2);

// 25 reads for a way of 40 pixels to each side (Guertin et al., section 5).
static const int MOTION_READS = 25;

// A person has no motion that anybody knows. A camera that follows one keeps it in its place, so a person stays sharp.
[shader("fragment")]
float4 way_fs(Full in) : SV_Target {
    uint2 pixel = uint2(clamp(in.at.xy * output_size.zw * view.size.xy + view.jitter, 0.0, view.size.xy - 1));
    float depth = surface_depth[pixel], distance = distance_of(depth);
    bool is_sky = depth <= 0;
    uint flags = uint(round(surface_material[pixel].a * 255));
    float2 motion = 0;
    if (!is_sky && (flags & SURFACE_HAS_MOTION) != 0) motion = surface_motion[pixel];
    else if (is_sky || (flags & SURFACE_STANDS_STILL) != 0) {
        float2 seen = (float2(pixel) + 0.5 - view.jitter) * view.size.zw, corner = float2(seen.x * 2 - 1, 1 - seen.y * 2);
        motion = screen_motion(float3(corner, 1), place_in_last_view(corner, distance, is_sky, shutter.eye_change.xyz));
    }
    // Nothing crosses the whole picture in one frame. It has jumped, or it was behind the camera.
    if (any(abs(motion) > 1)) motion = 0;
    float2 way = motion * output_size.xy * shutter.half_share;
    return float4(way * min(1.0, MOTION_TILE / max(length(way), 1e-5)), distance, 1);
}

[ForceInline] float4 longer(float4 way, float4 other) { return dot(other.xy, other.xy) > dot(way.xy, way.xy) ? other : way; }

// The longest way in a tile. No way is longer than a tile, so the tiles around a pixel hold all that can reach it.
[shader("fragment")]
float4 widest_way_fs(Full in) : SV_Target {
    uint width, height;
    ways.GetDimensions(width, height);
    uint2 first = uint2(in.at.xy) * MOTION_TILE, end = min(first + MOTION_TILE, uint2(width, height));
    float4 widest = 0;
    for (uint y = first.y; y < end.y; y++) for (uint x = first.x; x < end.x; x++) widest = longer(widest, ways[uint2(x, y)]);
    return widest;
}

[shader("fragment")]
float4 widest_near_way_fs(Full in) : SV_Target {
    int2 tile = int2(in.at.xy), last = int2(output_size.xy) - 1;
    float4 widest = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) widest = longer(widest, ways[uint2(clamp(tile + int2(x, y), int2(0), last))]);
    return widest;
}

// 1 when `distance` is not larger than `other`. It falls to 0 at twice the distance (Guertin et al., section 5).
[ForceInline] float in_front(float distance, float other) { return saturate(1 - (distance - other) / min(distance, other)); }
// How much of a thing that moves by `way` lies at `gap` from its middle.
[ForceInline] float cone(float gap, float way) { return saturate(1 - gap / way); }
[ForceInline] float cylinder(float gap, float way) { return 1 - smoothstep(0.95 * way, 1.05 * way, gap); }

// A number from 0 to 1 that differs between neighbours as much as possible (Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014, "Interleaved Gradient Noise").
[ForceInline] float interleaved_noise(float2 pixel) { return frac(52.9829189 * frac(dot(pixel, float2(0.06711056, 0.00583715)))); }

[shader("fragment")]
float4 motion_blur_fs(Full in) : SV_Target {
    uint2 pixel = uint2(in.at.xy);
    float3 color = unblurred_picture[pixel].rgb;
    float2 widest = widest_ways[pixel / MOTION_TILE].xy;
    // A way below half of a pixel is no way (the paper).
    if (length(widest) <= 0.5) return float4(color, 1);
    float3 own = ways[pixel].xyz;
    float own_way = max(length(own.xy), 0.5), weights = 1 / own_way, shift = interleaved_noise(in.at.xy) - 0.5;
    float3 sum = color * weights;
    for (int i = 0; i < MOTION_READS; i++) {
        if (i == MOTION_READS / 2) continue;
        uint2 place = uint2(clamp(in.at.xy + widest * lerp(-1.0, 1.0, (i + shift + 1) / (MOTION_READS + 1)), 0.0, output_size.xy - 1));
        float3 other = ways[place].xyz;
        float gap = length(float2(place) + 0.5 - in.at.xy), other_way = max(length(other.xy), 0.5);
        // The other one moves over this pixel, this pixel moves and shows what lies behind it, or both move.
        float weight = in_front(other.z, own.z) * cone(gap, other_way) + in_front(own.z, other.z) * cone(gap, own_way) + 2 * cylinder(gap, other_way) * cylinder(gap, own_way);
        sum += unblurred_picture[place].rgb * weight;
        weights += weight;
    }
    return float4(sum / weights, 1);
}
