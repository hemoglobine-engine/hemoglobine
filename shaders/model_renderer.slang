#include "camera.slang"
#include "materials.slang"
#include "model_cutout.slang"
#include "model_placement.slang"
#include "model_rebuild.slang"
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

// Carry the model flags into the material target without disturbing its other bits.
[ForceInline] SurfaceOutput mark_instance_surface(SurfaceOutput surface, uint flags) {
    uint extra = (flags & INSTANCE_NO_WATER_MIRROR) != 0 ? SURFACE_NO_WATER_MIRROR : 0u;
    if ((flags & INSTANCE_WEAR) != 0) extra |= SURFACE_TAKES_WEAR;
    if (extra != 0) surface.material.a = (uint(round(surface.material.a * 255)) | extra) / 255.0;
    return surface;
}

[shader("fragment")]
SurfaceOutput solid_surface_fs(SolidV in) { return mark_instance_surface(moving_surface_output(normalize(in.n), float4(rebuilt_tint_at(in.color, in.at, in.flags), in.material), screen_motion(in.now, in.before), (in.flags & INSTANCE_EDGE_BANDS) != 0, (in.flags & INSTANCE_CHARACTER) != 0), in.flags); }

[shader("fragment")]
SurfaceOutput textured_surface_fs(TexturedVertex in) {
    float4 tint = textured_tint(in.uv, float4(in.color, in.material));
    return mark_instance_surface(moving_surface_output(normalize(in.normal), float4(rebuilt_tint_at(tint.rgb, in.at, in.flags), tint.a), screen_motion(in.now, in.before), (in.flags & INSTANCE_EDGE_BANDS) != 0, (in.flags & INSTANCE_CHARACTER) != 0), in.flags);
}

// For a pass that has only the first two surface targets.
struct Surface { float4 normal : SV_Target0; float4 tint : SV_Target1; };

[shader("fragment")]
Surface solid_fs(SolidV in) {
    Surface o;
    o.normal = float4(normalize(in.n), normal_alpha((in.flags & INSTANCE_CHARACTER) != 0));
    o.tint = float4(in.color, in.material);
    return o;
}

[shader("fragment")]
Surface textured_solid_fs(TexturedVertex in) {
    Surface out;
    out.normal = float4(normalize(in.normal), normal_alpha((in.flags & INSTANCE_CHARACTER) != 0));
    out.tint = textured_tint(in.uv, float4(in.color, in.material));
    return out;
}

struct MaterialVertex { float4 at : SV_Position; float3 normal : NORMAL; float4 tangent : TANGENT; float4 uv : TEXCOORD; nointerpolation float3 tint : TINT; float3 own_color : COLOR; float3 now : NOW; float3 before : BEFORE; nointerpolation uint flags : FLAGS; };

[shader("vertex")]
MaterialVertex material_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    PlacedCorner corner = placed_corner(instance, i);
    MaterialVertex out;
    out.at = to_clip(corner.position);
    out.normal = corner.normal;
    out.tangent = corner.tangent;
    out.uv = corner.uv;
    out.tint = linear_tint(instance);
    out.own_color = vertex_color(i);
    out.now = place_now(out.at);
    out.before = place_before(last_placed(instance, verts[i]));
    out.flags = asuint(instance.more.z);
    return out;
}

// The front of a model turns clockwise, and the engine counts what turns the other way as the front. So `is_behind` is `SV_IsFrontFace`.
[ForceInline] SurfaceOutput material_surface(MaterialVertex in, float3 color, bool is_behind) {
    color = rebuilt_color_at(color, in.at, in.flags);
    float3 numbers = occlusion_roughness_metal(in.uv);
    // A material with a thickness gets the light through its body in `material_light_fs`, so it writes no light of a thin leaf.
    return mark_instance_surface(material_surface_output(bumped_normal(in.normal, in.tangent, in.uv, is_behind), color, numbers.x, steadied_roughness(numbers.y, normalize(in.normal)), numbers.z, screen_motion(in.now, in.before), optics_of(in.uv), material_data.thickness_ior.x > 0 ? 0.0 : material_data.thickness_ior.z, (in.flags & INSTANCE_EDGE_BANDS) != 0, (in.flags & INSTANCE_CHARACTER) != 0), in.flags);
}

[shader("fragment")]
SurfaceOutput material_surface_fs(MaterialVertex in, bool is_behind : SV_IsFrontFace) { return material_surface(in, base_color(in.uv, painted(in.tint, in.own_color)).rgb, is_behind); }

// It stands alone, because a shader that can leave a point out makes the graphics card test the depth later. The point goes last, so that its neighbours still know how fast the maps change.
[shader("fragment")]
SurfaceOutput masked_surface_fs(MaterialVertex in, bool is_behind : SV_IsFrontFace) {
    float4 color = base_color(in.uv, painted(in.tint, in.own_color));
    SurfaceOutput out = material_surface(in, color.rgb, is_behind);
    if (is_cut_out(color.a)) discard;
    return out;
}

[ForceInline] SurfaceOutput cut_surface(SurfaceOutput surface, float share) {
    if (is_open(share)) discard;
    if (share > CUTOUT_EDGE_START)
        surface.material.a = (uint(round(surface.material.a * 255)) | SURFACE_CUT_RIM) / 255.0;
    return surface;
}

// The same three surfaces for a model that opens around the player. `Renderer.draw_openings` draws only marked models with them, so every other surface keeps the early depth test.
[shader("fragment")]
SurfaceOutput cut_solid_fs(SolidV in) {
    float share = cutout_share(in.at, in.flags);
    SurfaceOutput out = moving_surface_output(normalize(in.n), float4(cutout_shade(rebuilt_tint_at(in.color, in.at, in.flags), share), in.material), screen_motion(in.now, in.before), (in.flags & INSTANCE_EDGE_BANDS) != 0);
    return cut_surface(mark_instance_surface(out, in.flags), share);
}

[shader("fragment")]
SurfaceOutput cut_textured_fs(TexturedVertex in) {
    float share = cutout_share(in.at, in.flags);
    float4 tint = textured_tint(in.uv, float4(in.color, in.material));
    SurfaceOutput out = moving_surface_output(normalize(in.normal), float4(cutout_shade(rebuilt_tint_at(tint.rgb, in.at, in.flags), share), tint.a), screen_motion(in.now, in.before), (in.flags & INSTANCE_EDGE_BANDS) != 0);
    return cut_surface(mark_instance_surface(out, in.flags), share);
}

// Also for a material with a mask, because one without a mask has a limit of 0.
[shader("fragment")]
SurfaceOutput cut_material_fs(MaterialVertex in, bool is_behind : SV_IsFrontFace) {
    float share = cutout_share(in.at, in.flags);
    float4 color = base_color(in.uv, painted(in.tint, in.own_color));
    SurfaceOutput out = material_surface(in, color.rgb * cutout_edge(share), is_behind);
    if (is_cut_out(color.a)) discard;
    return cut_surface(out, share);
}

struct MaskedCastVertex { float4 at : SV_Position; float2 uv : TEXCOORD; };

[shader("vertex")]
MaskedCastVertex masked_cast_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    float3 normal;
    MaskedCastVertex out;
    out.at = to_clip(placed(stands[shown[k]], verts[i], normal));
    out.uv = texture_coordinates[i];
    return out;
}

[shader("fragment")]
void masked_cast_fs(MaskedCastVertex in) { if (is_cut_out(base_color(float4(in.uv, in.uv), float3(1)).a)) discard; }
