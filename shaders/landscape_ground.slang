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

// Use the slope before normal mapping. Fine grooves can hold water even
// when their own normals tilt sideways. # no source for grade cutoffs and
// curvature scale. Encode signed values around exact byte 128.
[ForceInline] SurfaceOutput draining_ground(SurfaceOutput surface, GroundSample land, float height, float bias) {
    float flat = land.is_cliff ? 0 : 1 - smoothstep(0.04, 0.18, length(land.shading_slope));
    float hollow = clamp(land.hollow / (0.01 * land_data.spacing), -1, 1);
    surface.optics = float4(height, flat, (128 + 127 * float2(hollow, bias)) / 255);
    surface.material.a = (uint(round(surface.material.a * 255)) | SURFACE_GROUND) / 255.0;
    return surface;
}

[shader("fragment")]
SurfaceOutput landscape_ground_fs(LandscapeGroundFragment in) {
    GroundSample land = sample_landscape(view.eye.xz, in.ground_position, true);
    float2 slope = land.shading_slope;
    float3 color = sample_linear(colors, (in.ground_position - land_data.origin) / land_data.extent).rgb * (0.94 + 0.12 * noise2(in.ground_position * 0.9));
    return draining_ground(surface_output(normalize(float3(-slope.x, 1, -slope.y)), color, 1), land, 1, 0);
}

#include "ground_materials.slang"

[shader("fragment")]
SurfaceOutput landscape_material_fs(LandscapeGroundFragment in) {
    GroundSample land = sample_landscape(view.eye.xz, in.ground_position, true);
    float3 normal = normalize(float3(-land.shading_slope.x, 1, -land.shading_slope.y));
    float3 world = float3(in.ground_position.x, land.height, in.ground_position.y);
    float2 uv = (in.ground_position - land_data.origin) / land_data.extent;
    float3 color = sample_linear(colors, uv).rgb * (0.94 + 0.12 * noise2(in.ground_position * 0.9));
    float height, bias;
    SurfaceOutput surface = painted_ground(world, normal, color, uv, height, bias);
    surface = draining_ground(surface, land, height, bias);
    // Only visible terrain fragments carry the cursor. Measure the radius in
    // metres and feather the rim in pixels, even at a grazing angle.
    float edge = 0, ink = 0;
    if (ground_layers.brush.z > 0) {
        float radial = distance(in.ground_position, ground_layers.brush.xy);
        float pixel = fwidth(radial);
        float rim = abs(radial - ground_layers.brush.z);
        // No source for the dark keyline, gold tint or rim widths.
        edge = 1 - smoothstep(2 * pixel, 3 * pixel, rim);
        ink = 1 - smoothstep(pixel, 2 * pixel, rim);
    }
    // River absorption and roughness from flat_renderer_weather at 967b733f.
    // Align alpha with grid vertices, including the outermost row.
    uint w, h;
    colors.GetDimensions(w, h);
    float2 size = float2(w, h);
    float wet = 1 - sample_linear(colors, (uv * (size - 1) + 0.5) / size).a;
    if (wet > 0) {
        surface.tint.rgb = to_srgb(to_linear(surface.tint.rgb) * (1 - 0.45 * wet));
        surface.material.g = lerp(surface.material.g, min(surface.material.g, 0.25), wet);
    }
    // Keep the gold cursor visible over wet banks.
    surface.tint.rgb = lerp(surface.tint.rgb * (1 - edge), float3(1, 0.88, 0.38), ink);
    return surface;
}
