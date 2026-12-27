#include "camera.slang"

static const float Z_FIGHTING_DEPTH_SCALE = 1.002;

struct AreaFragment { float4 position : SV_Position; nointerpolation float4 color : COLOR; };

[shader("vertex")]
AreaFragment area_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    AreaCellData cell = cells[instance_id];
    float2 corner = cell.origin + float2(vertex_id & 1, vertex_id >> 1) * cell.size;
    AreaFragment out;
    out.position = to_clip(float3(corner.x, cell.heights[vertex_id], corner.y));
    out.position.z *= Z_FIGHTING_DEPTH_SCALE;
    out.color = cell.color;
    return out;
}

[shader("fragment")]
float4 area_fs(AreaFragment in) : SV_Target { return in.color; }
