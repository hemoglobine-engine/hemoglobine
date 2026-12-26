#include "landscape.slang"
#include "flat_renderer_surface.slang"

[[vk::binding(0, 1)]] Texture2D<float4> colors : register(t0);
struct LandscapeGroundFragment { float4 position : SV_Position; float2 ground_position : GROUND_POSITION; };

[shader("vertex")]
LandscapeGroundFragment landscape_ground_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    PatchVertex corner = patch_vertex(land_patches[instance_id], vertex_id);
    return { to_clip(corner.position), corner.ground_position };
}

[[vk::binding(14, 0)]] StructuredBuffer<uint> kept_patches : register(t14);

[shader("vertex")]
LandscapeGroundFragment landscape_ground_indirect_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    PatchVertex corner = patch_vertex(land_patches[kept_patches[instance_id]], vertex_id);
    return { to_clip(corner.position), corner.ground_position };
}

[shader("fragment")]
SurfaceOutput landscape_ground_fs(LandscapeGroundFragment in) {
    float2 slope = sample_landscape(view.eye.xz, in.ground_position, true).shading_slope;
    float3 color = sample_linear(colors, (in.ground_position - land_data.origin) / land_data.extent).rgb * (0.94 + 0.12 * noise2(in.ground_position * 0.9));
    return surface_output(normalize(float3(-slope.x, 1, -slope.y)), color, 1);
}

#include "ground_materials.slang"

[shader("fragment")]
SurfaceOutput landscape_material_fs(LandscapeGroundFragment in) {
    GroundSample land = sample_landscape(view.eye.xz, in.ground_position, true);
    float3 normal = normalize(float3(-land.shading_slope.x, 1, -land.shading_slope.y));
    float3 world = float3(in.ground_position.x, land.height, in.ground_position.y);
    float2 uv = (in.ground_position - land_data.origin) / land_data.extent;
    float3 color = sample_linear(colors, uv).rgb * (0.94 + 0.12 * noise2(in.ground_position * 0.9));
    return painted_ground(world, normal, color, sample_linear(ground_weights, uv));
}
