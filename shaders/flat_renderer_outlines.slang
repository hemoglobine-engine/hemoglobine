#include "camera.slang"
#include "flat_renderer_data.slang"
#include "model_placement.slang"

static const float OUTLINE_DEPTH_MARGIN = 0.02, MASK_DEPTH_MARGIN = 0.002, MAX_MASK_SLOPE_MARGIN = 0.01;
static const int FARTHEST_SQUARED = 0x7fffffff;

// The mask reads the depth of the scene from slot 0, and the lines read it from slot 2.
[[vk::binding(0, 1)]] DepthTexture2D scene_depth_for_mask : register(t0);
[[vk::binding(0, 1)]] Texture2D<uint> outline_mask : register(t0);
[[vk::binding(1, 1)]] DepthTexture2D outline_mask_depth : register(t1);
[[vk::binding(2, 1)]] DepthTexture2D scene_depth_for_lines : register(t2);

struct OutlineMaskVertex { float4 at : SV_Position; float distance : DISTANCE; nointerpolation uint outline : OUTLINE; };

[shader("vertex")]
OutlineMaskVertex outline_mask_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    uint instance = shown[k];
    float3 normal, position = placed(stands[instance], verts[i], normal);
    OutlineMaskVertex out;
    out.at = to_clip(position);
    out.distance = view_depth(position);
    out.outline = outline_indices[instance];
    return out;
}

// The scene was drawn with the jitter, and the outlines are not.
[ForceInline] float scene_depth_at(DepthTexture2D scene_depth, float2 pixel) { return scene_depth[min(uint2(max(pixel * output_size.zw * view.size.xy + view.jitter, 0.0)), uint2(view.size.xy) - 1)]; }

// What hides a surface at this distance has a greater depth than this. The margin keeps the surface itself out. character_renderer.metal holds the same for the scan: change both.
[ForceInline] float covering_depth(float distance) {
    float slope = (abs(ddx(distance)) + abs(ddy(distance))) * max(output_size.y * view.size.w, 1.0);
    float margin = min(1.5 * slope, MAX_MASK_SLOPE_MARGIN * distance) + MASK_DEPTH_MARGIN * distance;
    return view.ortho_span > 0 ? 1 - (distance - margin - view.near_distance) / view.ortho_span : view.near_distance / (distance - margin);
}

[ForceInline] uint outline_number(float2 pixel, float distance, uint outline) {
    float covering = covering_depth(distance);
    if (outlines[outline].is_visible_through_walls < 0.5 && scene_depth_at(scene_depth_for_mask, pixel) > covering) discard;
    return outline + 1;
}

[shader("fragment")]
uint outline_mask_fs(OutlineMaskVertex in) : SV_Target { return outline_number(in.at.xy, in.distance, in.outline); }

struct OutlineVertex { float4 at : SV_Position; nointerpolation uint outline : OUTLINE; };

[shader("vertex")]
OutlineVertex outline_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    OutlineData outline = outlines[k];
    float2 border = (ceil(outline.width) + 1) * output_size.zw, low = outline.bounds.xy - border, high = outline.bounds.zw + border;
    float2 place = lerp(low, high, float2(i & 1, i >> 1));
    OutlineVertex result;
    result.at = float4(place.x * 2 - 1, 1 - place.y * 2, 0, 1);
    result.outline = k;
    return result;
}

[ForceInline] float4 outline_color(OutlineVertex in) {
    OutlineData outline = outlines[in.outline];
    int2 pixel = int2(in.at.xy), size = int2(output_size.xy), nearest = pixel;
    uint own = in.outline + 1, covering = outline_mask[uint2(pixel)];
    if (covering == own) return 0;
    int reach = int(ceil(outline.width)), nearest_squared = FARTHEST_SQUARED;
    for (int y = -reach; y <= reach; y++) for (int x = -reach; x <= reach; x++) {
        int2 place = pixel + int2(x, y);
        int distance_squared = x * x + y * y;
        if (distance_squared >= nearest_squared || any(place < 0) || any(place >= size) || outline_mask[uint2(place)] != own) continue;
        nearest_squared = distance_squared;
        nearest = place;
    }
    if (nearest_squared == FARTHEST_SQUARED) return 0;
    float own_depth = outline_mask_depth[uint2(nearest)];
    if (covering != 0 && outline_mask_depth[uint2(pixel)] > own_depth) return 0;
    if (outline.is_visible_through_walls < 0.5 && scene_depth_at(scene_depth_for_lines, in.at.xy) > own_depth / (1 - OUTLINE_DEPTH_MARGIN)) return 0;
    return float4(outline.color.rgb, saturate(outline.width + 1 - sqrt(float(nearest_squared))));
}

[shader("fragment")]
float4 outline_fs(OutlineVertex in) : SV_Target { return outline_color(in); }

[shader("fragment")]
float4 outline_linear_fs(OutlineVertex in) : SV_Target {
    float4 color = outline_color(in);
    return float4(to_linear(saturate(color.rgb)) * film.display.x, color.a);
}
