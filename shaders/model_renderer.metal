// Serves where there is no slangc and no text in the cache, for example in an app for another Mac. model_renderer.slang draws the same: change both.
#include "model_placement.metal"
#include "model_textures.metal"
#include "model_vertices.metal"
#include "flat_renderer_surface.metal"

struct CastV { float4 at [[position]]; };
vertex CastV solid_cast_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS) {
    float3 n;
    CastV o;
    o.at = to_clip(v, placed(stands[shown[k]], bones, verts + i * 9, n));
    return o;
}

fragment SurfaceOutput solid_surface_fs(SolidV in [[stage_in]]) { return moving_surface_output(normalize(in.n), float4(in.color, in.material), screen_motion(in.now, in.before)); }

fragment SurfaceOutput textured_surface_fs(TexturedVertex in [[stage_in]], MODEL_TEXTURE_ARGS) {
    return moving_surface_output(normalize(in.normal), textured_tint(model_texture, in.uv, float4(in.color, in.material)), screen_motion(in.now, in.before));
}

// For a pass that has only the first two surface targets.
struct Surface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };
fragment Surface solid_fs(SolidV in [[stage_in]]) {
    Surface o;
    o.normal = float4(normalize(in.n), 0);
    o.tint = float4(in.color, in.material);
    return o;
}

fragment Surface textured_solid_fs(TexturedVertex in [[stage_in]], MODEL_TEXTURE_ARGS) {
    Surface out;
    out.normal = float4(normalize(in.normal), 0);
    out.tint = textured_tint(model_texture, in.uv, float4(in.color, in.material));
    return out;
}
