// Blurs what is not in the focus of the lens.
// It follows Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014, which the comments call the talk. A pixel of a picture in half size takes the light of 48 places in three rings around it, and of each place only as much as its own circle brings here.
// What lies in front of the focus and what lies behind it go into two pictures. The far one never covers what is sharp, because a sharp thing stands in front of it. The near one covers everything, with an alpha that fades at its rim.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// The numbers follow `DepthOfFieldPasses.draw` in modules/rendering/flat_renderer/depth_of_field.blood. The depth is texture 0 of flat_renderer_surface.slang.
// A spread is the radius of the circle that a point makes in the picture, in pixels of the half picture. It is below 0 in front of the focus.
[[vk::binding(1, 1)]] Texture2D<float4> sharp_picture : register(t1);
// Its alpha holds the spread.
[[vk::binding(0, 1)]] Texture2D<float4> half_picture : register(t0);
// The largest spread in each tile, first in front of the focus and then behind it. Both are above 0.
[[vk::binding(0, 1)]] Texture2D<float2> tile_spreads : register(t0);
[[vk::binding(1, 1)]] Texture2D<float2> near_spreads : register(t1);
[[vk::binding(0, 1)]] Texture2D<float4> gathered_far : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> gathered_near : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> far_picture : register(t2);
[[vk::binding(3, 1)]] Texture2D<float4> near_picture : register(t3);

struct Layers { float4 far : SV_Target0; float4 near : SV_Target1; };

// For a thin lens. One divided by the distance is `depth / view.near_distance`, so the sky needs no case of its own.
[ForceInline] float spread_at(float2 place) {
    uint2 pixel = uint2(clamp(place * view.size.xy + view.jitter, 0.0, view.size.xy - 1));
    return clamp(lens.farthest_spread * (1 - lens.focus_distance * surface_depth[pixel] / view.near_distance), -lens.largest_spread, lens.largest_spread);
}

// How much of the blurred picture a spread needs. Below 1 the half picture is less sharp than the lens (Unity, "Post Processing Stack" 2, DepthOfField.hlsl, `FragCombine`).
[ForceInline] float blurred_share(float spread) { return smoothstep(1.0, 2.0, spread); }

// The mean of four pixels. A bright one counts less, so that it does not flicker, and a blurred one more, so that nothing sharp leaks into the blur (the same file, `FragPrefilter`).
[shader("fragment")]
float4 half_size_fs(Full in) : SV_Target {
    uint width, height;
    sharp_picture.GetDimensions(width, height);
    float2 size = float2(width, height);
    float3 sum = 0;
    float weights = 0, nearest = 0, farthest = 0;
    for (int i = 0; i < 4; i++) {
        float2 pixel = min(floor(in.at.xy) * 2 + float2(i & 1, i >> 1), size - 1);
        float3 color = sharp_picture[uint2(pixel)].rgb;
        float spread = spread_at((pixel + 0.5) / size), weight = max(abs(spread), 1e-3) / (1 + max(color.r, max(color.g, color.b)));
        sum += color * weight;
        weights += weight;
        nearest = min(nearest, spread);
        farthest = max(farthest, spread);
    }
    return float4(sum / weights, -nearest > farthest ? nearest : farthest);
}

// No spread is wider than a tile, so the tiles around a pixel hold all that can reach it.
[shader("fragment")]
float2 tile_spread_fs(Full in) : SV_Target {
    uint width, height, tile = uint(lens.tile_size);
    half_picture.GetDimensions(width, height);
    uint2 first = uint2(in.at.xy) * tile, end = min(first + tile, uint2(width, height));
    float2 widest = 0;
    for (uint y = first.y; y < end.y; y++) for (uint x = first.x; x < end.x; x++) {
        float spread = half_picture[uint2(x, y)].a;
        widest = max(widest, float2(-spread, spread));
    }
    return widest;
}

[shader("fragment")]
float2 near_spread_fs(Full in) : SV_Target {
    int2 tile = int2(in.at.xy), last = int2(output_size.xy) - 1;
    float2 widest = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) widest = max(widest, tile_spreads[uint2(clamp(tile + int2(x, y), int2(0), last))]);
    return widest;
}

// Ring number r lies at r times the gap and has 8 r places, so with the middle each of the 49 places stands for a spot of the same size, as wide as the gap.
static const int RINGS = 3;
static const float GAPS_IN_RADIUS = RINGS + 0.5, LENS_PI = 3.14159265;

// Each place of the rings stands for the whole spot around it, so the picture gets as soft as such a spot first (the talk, "Pre-filter").
[shader("fragment")]
float4 softened_fs(Full in) : SV_Target {
    uint2 pixel = uint2(in.at.xy);
    float4 own = half_picture[pixel];
    float spot = 0.5 * (own.a > 0 ? own.a : min(near_spreads[pixel / uint(lens.tile_size)].x, -2 * own.a)) / GAPS_IN_RADIUS;
    if (spot < 0.5) return own;
    float4 sum = float4(own.rgb, 1);
    for (int i = 0; i < 8; i++) {
        float2 direction;
        sincos(i * LENS_PI / 4, direction.y, direction.x);
        float4 other = sample_linear(half_picture, (in.at.xy + direction * spot) * output_size.zw);
        // What spreads another way belongs to another thing. No source for the limit of one pixel.
        sum += float4(other.rgb, 1) * saturate(1 - abs(other.a - own.a));
    }
    return float4(sum.rgb / sum.a, own.a);
}

// How much of a spot at `distance` a circle with this radius covers.
[ForceInline] float reached(float radius, float distance, float gap) { return saturate((radius - distance) / gap + 0.5); }

[ForceInline] float4 far_part(float4 other, float own_spread, float distance, float gap) {
    // The picture between the far pixels is only for the edge of a sharp thing, where the reads of the last pass mix it in.
    float spread = own_spread > 0 ? min(own_spread, other.a) : other.a;
    return float4(other.rgb, 1) * (other.a > 0 ? reached(spread, distance, gap) : 0);
}

// The light of a point lies evenly in its circle, so a wide circle gives little of it to each pixel (the talk, `SampleAlpha`).
[ForceInline] float4 near_part(float4 other, float distance, float gap) {
    float spread = max(-other.a, 0.5 * gap);
    return float4(other.rgb, 1) * (blurred_share(-other.a) * reached(-other.a, distance, gap) * gap * gap / (4 * spread * spread));
}

[shader("fragment")]
Layers gathered_fs(Full in) {
    int2 last = int2(output_size.xy) - 1;
    uint2 pixel = uint2(in.at.xy);
    float4 own = half_picture[pixel];
    float2 widest = near_spreads[pixel / uint(lens.tile_size)];
    float far_gap = (own.a > 0 ? own.a : widest.y) / GAPS_IN_RADIUS, near_gap = widest.x / GAPS_IN_RADIUS;
    bool has_far = far_gap * GAPS_IN_RADIUS > 1, has_near = near_gap * GAPS_IN_RADIUS > 1;
    float4 far = has_far ? far_part(own, own.a, 0, far_gap) : float4(0), near = has_near ? near_part(own, 0, near_gap) : float4(0);
    for (int ring = 1; ring <= RINGS; ring++) {
        float2 direction = float2(1, 0), turn;
        sincos(LENS_PI / (4 * ring), turn.y, turn.x);
        for (int i = 0; i < 8 * ring; i++) {
            float2 offset = direction * ring;
            if (has_far) far += far_part(half_picture[uint2(clamp(int2(floor(in.at.xy + offset * far_gap)), int2(0), last))], own.a, ring * far_gap, far_gap);
            if (has_near) near += near_part(half_picture[uint2(clamp(int2(floor(in.at.xy + offset * near_gap)), int2(0), last))], ring * near_gap, near_gap);
            direction = float2(direction.x * turn.x - direction.y * turn.y, direction.x * turn.y + direction.y * turn.x);
        }
    }
    // Nobody knows what lies behind the rim of a near thing, so the near picture covers twice as much and hides it (the talk).
    float cover = saturate(2 * near.a);
    return { float4(far.a > 0 ? far.rgb / far.a : own.rgb, 1), float4(near.rgb * (cover / max(near.a, 1e-6)), cover) };
}

[ForceInline] void sort(inout float4 low, inout float4 high) {
    float4 smaller = min(low, high);
    high = max(low, high);
    low = smaller;
}

// Each step throws the smallest and the largest value away and takes one more (McGuire, "A Fast, Small-Radius GPU Median Filter", ShaderX6, 2008).
[ForceInline] float4 median(Texture2D<float4> image, int2 middle) {
    int2 last = int2(output_size.xy) - 1;
    float4 v[9];
    for (int i = 0; i < 9; i++) v[i] = image[uint2(clamp(middle + int2(i % 3, i / 3) - 1, int2(0), last))];
    sort(v[0], v[3]); sort(v[1], v[4]); sort(v[2], v[5]); sort(v[0], v[1]); sort(v[0], v[2]); sort(v[4], v[5]); sort(v[3], v[5]);
    sort(v[1], v[2]); sort(v[3], v[4]); sort(v[1], v[3]); sort(v[1], v[6]); sort(v[4], v[6]); sort(v[2], v[6]);
    sort(v[2], v[3]); sort(v[4], v[7]); sort(v[2], v[4]); sort(v[3], v[7]);
    sort(v[4], v[8]); sort(v[3], v[8]); sort(v[3], v[4]);
    return v[4];
}

// The rings leave single bright pixels between their places, and the median takes them away (the talk, "Post-filter").
[shader("fragment")]
Layers without_dots_fs(Full in) {
    int2 middle = int2(in.at.xy);
    return { median(gathered_far, middle), median(gathered_near, middle) };
}

[shader("fragment")]
float4 depth_of_field_fs(Full in) : SV_Target {
    float2 place = in.at.xy * output_size.zw;
    float4 near = sample_linear(near_picture, place);
    float3 color = lerp(sharp_picture[uint2(in.at.xy)].rgb, sample_linear(far_picture, place).rgb, blurred_share(spread_at(place)));
    return float4(color * (1 - near.a) + near.rgb, 1);
}
