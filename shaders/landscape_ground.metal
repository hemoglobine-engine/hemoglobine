#include "landscape.metal"
#include "flat_renderer_surface.metal"

struct LandscapeGroundFragment { float4 position [[position]]; float2 ground_position; };

vertex LandscapeGroundFragment landscape_ground_vs(uint vertex_id [[vertex_id]], uint instance_id [[instance_id]], constant View& view [[buffer(VIEW_SLOT)]], LAND_ARGS, LAND_PATCH_ARGS) {
    PatchVertex corner = patch_vertex(view, land_data, LANDSCAPE_TEXTURES, land_patches[instance_id], vertex_id);
    return { to_clip(view, corner.position), corner.ground_position };
}

fragment SurfaceOutput landscape_ground_fs(LandscapeGroundFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], LAND_ARGS, texture2d<float> colors [[texture(0)]]) {
    constexpr sampler color_sampler(filter::linear, address::clamp_to_edge);
    float2 slope = sample_landscape(land_data, LANDSCAPE_TEXTURES, view.eye.xz, in.ground_position, true).shading_slope;
    float3 color = colors.sample(color_sampler, in.ground_position / land_data.extent).rgb * (0.94 + 0.12 * noise2(in.ground_position * 0.9));
    return surface_output(normalize(float3(-slope.x, 1, -slope.y)), color, 1);
}
