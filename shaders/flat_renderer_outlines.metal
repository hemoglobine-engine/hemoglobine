// flat_renderer_outlines.slang holds the same for the shaders in Slang: change both.
constant float OUTLINE_DEPTH_MARGIN = 0.02, MASK_DEPTH_MARGIN = 0.002, MAX_MASK_SLOPE_MARGIN = 0.01;

struct OutlineMaskVertex { float4 at [[position]]; float distance; uint outline [[flat]]; };

vertex OutlineMaskVertex outline_mask_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS, OUTLINE_INDEX_ARGS) {
    uint instance = shown[k];
    float3 normal, position = placed(stands[instance], bones, verts + i * 9, normal);
    OutlineMaskVertex out;
    out.at = to_clip(view, position);
    out.distance = view_depth(view, position);
    out.outline = outline_indices[instance];
    return out;
}

static inline float scene_depth_at(constant View& view, constant float4& out, depth2d<float> scene_depth, float2 pixel) {
    return scene_depth.read(min(uint2(pixel * out.zw * view.size.xy), uint2(view.size.xy) - 1));
}

fragment uint outline_mask_fs(OutlineMaskVertex in [[stage_in]], constant View& view [[buffer(0)]], OUTLINE_ARGS, OUTPUT_ARGS, depth2d<float> scene_depth [[texture(0)]]) {
    float slope = (abs(dfdx(in.distance)) + abs(dfdy(in.distance))) * max(out.y * view.size.w, 1.0);
    if (outlines[in.outline].is_visible_through_walls < 0.5) {
        float margin = min(1.5 * slope, MAX_MASK_SLOPE_MARGIN * in.distance) + MASK_DEPTH_MARGIN * in.distance;
        if (scene_depth_at(view, out, scene_depth, in.at.xy) > view.near_distance / (in.distance - margin)) discard_fragment();
    }
    return in.outline + 1;
}

struct OutlineVertex { float4 at [[position]]; uint outline [[flat]]; };

vertex OutlineVertex outline_vs(uint i [[vertex_id]], uint k [[instance_id]], OUTLINE_ARGS, OUTPUT_ARGS) {
    constant OutlineData& outline = outlines[k];
    float2 border = (ceil(outline.width) + 1) * out.zw, low = outline.bounds.xy - border, high = outline.bounds.zw + border;
    float2 place = mix(low, high, float2(i & 1, i >> 1));
    OutlineVertex result;
    result.at = float4(place.x * 2 - 1, 1 - place.y * 2, 0, 1);
    result.outline = k;
    return result;
}

fragment float4 outline_fs(OutlineVertex in [[stage_in]], constant View& view [[buffer(0)]], OUTLINE_ARGS, OUTPUT_ARGS,
                           texture2d<uint> mask [[texture(0)]], depth2d<float> mask_depth [[texture(1)]], depth2d<float> scene_depth [[texture(2)]]) {
    constant OutlineData& outline = outlines[in.outline];
    int2 pixel = int2(in.at.xy), size = int2(out.xy), nearest = pixel;
    uint own = in.outline + 1, covering = mask.read(uint2(pixel)).r;
    if (covering == own) return 0;
    int reach = int(ceil(outline.width)), nearest_squared = INT_MAX;
    for (int y = -reach; y <= reach; y++) for (int x = -reach; x <= reach; x++) {
        int2 place = pixel + int2(x, y);
        int distance_squared = x * x + y * y;
        if (distance_squared >= nearest_squared || any(place < 0) || any(place >= size) || mask.read(uint2(place)).r != own) continue;
        nearest_squared = distance_squared;
        nearest = place;
    }
    if (nearest_squared == INT_MAX) return 0;
    float own_depth = mask_depth.read(uint2(nearest));
    if (covering != 0 && mask_depth.read(uint2(pixel)) > own_depth) return 0;
    if (outline.is_visible_through_walls < 0.5 && scene_depth_at(view, out, scene_depth, in.at.xy) > own_depth / (1 - OUTLINE_DEPTH_MARGIN)) return 0;
    return float4(outline.color.rgb, saturate(outline.width + 1 - sqrt(float(nearest_squared))));
}
