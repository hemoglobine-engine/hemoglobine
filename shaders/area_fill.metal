// Serves where there is no slangc and no text in the cache, for example in an app for another Mac. area_fill.slang draws the same: change both.
constant float Z_FIGHTING_DEPTH_SCALE = 1.002;

struct AreaFragment { float4 position [[position]]; float4 color [[flat]]; };

vertex AreaFragment area_vs(uint vertex_id [[vertex_id]], uint instance_id [[instance_id]], constant View& view [[buffer(VIEW_SLOT)]], AREA_ARGS) {
    const device AreaCellData& cell = cells[instance_id];
    float2 corner = cell.origin + float2(vertex_id & 1, vertex_id >> 1) * cell.size;
    AreaFragment out;
    out.position = to_clip(view, float3(corner.x, cell.heights[vertex_id], corner.y));
    out.position.z *= Z_FIGHTING_DEPTH_SCALE;
    out.color = cell.color;
    return out;
}

fragment float4 area_fs(AreaFragment in [[stage_in]]) { return in.color; }
