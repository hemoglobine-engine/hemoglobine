#include "camera.slang"
#include "model_placement.slang"
#include "model_textures.slang"
#include "model_vertices.slang"
#include "flat_renderer_surface.slang"

struct CastV { float4 at : SV_Position; };

[shader("vertex")]
CastV solid_cast_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    float3 n;
    CastV o;
    o.at = to_clip(placed(stands[shown[k]], verts[i], n));
    return o;
}

[shader("fragment")]
SurfaceOutput solid_surface_fs(SolidV in) { return moving_surface_output(normalize(in.n), float4(in.color, in.material), screen_motion(in.now, in.before)); }

[shader("fragment")]
SurfaceOutput textured_surface_fs(TexturedVertex in) { return moving_surface_output(normalize(in.normal), textured_tint(in.uv, float4(in.color, in.material)), screen_motion(in.now, in.before)); }

// For a pass that has only the first two surface targets.
struct Surface { float4 normal : SV_Target0; float4 tint : SV_Target1; };

[shader("fragment")]
Surface solid_fs(SolidV in) {
    Surface o;
    o.normal = float4(normalize(in.n), 0);
    o.tint = float4(in.color, in.material);
    return o;
}

[shader("fragment")]
Surface textured_solid_fs(TexturedVertex in) {
    Surface out;
    out.normal = float4(normalize(in.normal), 0);
    out.tint = textured_tint(in.uv, float4(in.color, in.material));
    return out;
}
