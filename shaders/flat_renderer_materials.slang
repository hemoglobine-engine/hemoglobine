// What a model with materials draws over the lit picture: the light of its own, what is blended, and glass. The mask of its outline is here too.
#include "flat_renderer_fog.slang"
#include "flat_renderer_instance_light.slang"
#include "flat_renderer_lighting.slang"
#include "flat_renderer_outlines.slang"
#include "instance_effects.slang"
#include "materials.slang"
#include "model_rebuild.slang"
#include "samplers.slang"

struct MaterialLightVertex { float4 at : SV_Position; float3 position : POSITION; float3 normal : NORMAL; float4 uv : TEXCOORD; nointerpolation float3 tint : TINT; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; nointerpolation uint flags : FLAGS; nointerpolation float scale : SCALE; };

[shader("vertex")]
MaterialLightVertex material_light_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    PlacedCorner corner = placed_corner(instance, i);
    MaterialLightVertex out;
    out.position = corner.position;
    out.at = to_clip(corner.position);
    // As in `emission_vs`.
    out.at.z *= 1.00002;
    out.uv = corner.uv;
    out.normal = corner.normal;
    out.tint = linear_tint(instance);
    // The mean of the three scales, as the Khronos glTF Sample Renderer takes it for `diffuseTransmissionThickness`.
    out.scale = (length(float3(instance.x.x, instance.y.x, instance.z.x)) + length(float3(instance.x.y, instance.y.y, instance.z.y)) + length(float3(instance.x.z, instance.y.z, instance.z.z))) / 3;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    out.flags = instance_flags(instance);
    return out;
}

// For a surface that is lit where it is drawn. The surface pass does the same for the others.
[ForceInline] SurfacePoint rebuilt_point(SurfacePoint surface, uint flags) {
    surface.color = rebuilt_color(surface.color, surface.position, flags);
    return surface;
}

[ForceInline] float3 material_light(float4 uv, float3 position) { return moving_emission(uv, position) * settings.glow_strength; }

// KHR_materials_diffuse_transmission with KHR_materials_volume: the light of the sun and the lamps that comes through a body with a thickness. The thickness is the path where no shadow map gives one.
// It takes the metal of the material without its map and the normal of the surface without its map, because this draw binds neither.
[ForceInline] float3 volume_light(MaterialLightVertex in, float3 color, float3 normal) {
    float share = material_data.thickness_ior.z, thickness = thickness_of(in.uv) * in.scale;
    if (share <= 0 || thickness <= 0) return float3(0);
    float4 volume = material_data.attenuation_distance;
    // The same lower bound as for the tube of a lamp in lighting.slang.
    float3 extinction = volume.w > 0 ? -log(max(saturate(volume.rgb), 1e-6)) / volume.w : float3(0);
    return color * (1 - material_data.metallic) * share * scattered_light(in.position, normal, extinction, thickness, is_character(in.flags));
}

[shader("fragment")]
float4 material_light_fs(MaterialLightVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    float4 color = base_color(in.uv, in.tint);
    float3 normal = normalize(in.normal);
    float4 light = fogged(instance_light(in.position, rebuilt_light(in.emissive + material_light(in.uv, in.position), in.position, in.flags) + volume_light(in, rebuilt_color(color.rgb, in.position, in.flags), is_behind ? -normal : normal), in.flash), in.position);
    if (is_cut_out(color.a)) discard;
    return light;
}

// The light that the material and the instance give themselves, for flat_renderer_debug_views.slang.
[shader("fragment")]
float4 material_glow_alone_fs(MaterialLightVertex in) : SV_Target {
    float4 color = base_color(in.uv, in.tint);
    float3 light = rebuilt_light(in.emissive + material_light(in.uv, in.position), in.position, in.flags);
    if (is_cut_out(color.a)) discard;
    return float4(light, 0);
}

struct BlendedVertex { float4 at : SV_Position; float3 position : POSITION; float3 normal : NORMAL; float4 tangent : TANGENT; float4 uv : TEXCOORD; nointerpolation float3 tint : TINT; float3 own_color : COLOR; nointerpolation float opacity : OPACITY; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; nointerpolation uint flags : FLAGS; nointerpolation float3 scale : SCALE; };

[shader("vertex")]
BlendedVertex blended_material_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    PlacedCorner corner = placed_corner(instance, i);
    BlendedVertex out;
    out.at = to_clip(corner.position);
    out.position = corner.position;
    out.normal = corner.normal;
    out.tangent = corner.tangent;
    out.uv = corner.uv;
    out.tint = linear_tint(instance);
    out.own_color = vertex_color(i);
    out.opacity = instance.more.x;
    out.scale = float3(length(float3(instance.x.x, instance.y.x, instance.z.x)), length(float3(instance.x.y, instance.y.y, instance.z.y)), length(float3(instance.x.z, instance.y.z, instance.z.z)));
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    out.flags = instance_flags(instance);
    return out;
}

// One point of such a surface with everything that its maps say. `roughness` is what the material has, before `steadied_roughness`.
struct BlendedPoint { SurfacePoint surface; float opacity, roughness; bool is_cut; };

[ForceInline] BlendedPoint blended_point(BlendedVertex in, bool is_behind) {
    float4 color = base_color(in.uv, painted(in.tint, in.own_color));
    float3 numbers = occlusion_roughness_metal(in.uv);
    BlendedPoint point;
    point.surface = { in.position, bumped_normal(in.normal, in.tangent, in.uv, is_behind), rebuilt_color(color.rgb, in.position, in.flags), numbers.x, steadied_roughness(numbers.y, normalize(in.normal)), numbers.z, 0, optics_of(in.uv), true, is_character(in.flags), float3(0) };
    point.opacity = in.opacity * ((material_data.flags & MATERIAL_IS_BLENDED) != 0 ? color.a : 1);
    point.roughness = numbers.y;
    point.is_cut = is_cut_out(color.a);
    return point;
}

// The light of the instance and of the material.
[ForceInline] float3 given_light(BlendedVertex in) { return rebuilt_light(in.emissive + material_light(in.uv, in.position), in.position, in.flags); }

// The same with the flash.
[ForceInline] float4 own_light(BlendedVertex in) { return instance_light(in.position, given_light(in), in.flash); }

[shader("fragment")]
float4 blended_material_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    BlendedPoint point = blended_point(in, is_behind);
    float4 lit = float4(lit_color(point.surface, open_sky_over(point.surface.normal)), 1);
    float4 color = fogged(with_instance_light(lit, own_light(in)), in.position) * point.opacity;
    if (point.is_cut) discard;
    return color;
}

// The part of the light that no side reflects gets the colour of the glass (Filament, "Lit model", `Ft`).
[ForceInline] float3 passed_share(BlendedVertex in, BlendedPoint point, float3 to_eye) {
    float3 mirrored = mirrored_share(point.surface, to_eye);
    return diffuse_color(point.surface) * transmission_of(in.uv) * (1 - max(mirrored.r, max(mirrored.g, mirrored.b)));
}

// The mip level of the picture behind the glass whose texels are as large as the spot that a rough glass mixes (Khronos glTF Sample Renderer, `getTransmissionSample`). At level 0 the glass is clear.
[ForceInline] float level_behind(BlendedPoint point) { return log2(view.size.x) * point.roughness * material_data.blur; }

// The share of what is behind that stays in the picture as it is. The rest comes from the mip levels, from the first of them on.
[ForceInline] float3 kept_share(float3 passed, float level) { return passed * (1 - saturate(level)); }

// KHR_materials_volume and the glTF Sample Renderer transmission model.
// Follow the refracted ray through the authored thickness, then project
// the exit into the opaque image. A zero thickness keeps the thin pane.
struct ThroughGlass { float2 uv; float3 attenuation; float sample_share; };

[ForceInline] ThroughGlass transmission_path(BlendedVertex in, BlendedPoint point, float3 to_eye) {
    ThroughGlass path = { in.at.xy * view.size.zw, float3(1), 0 };
    float thickness = thickness_of(in.uv);
    if (thickness <= 0) return path;
    float ior = material_data.thickness_ior.y;
    if (ior <= 0) { path.attenuation = 0; return path; }
    float3 refracted = refract(-to_eye, faceforward(point.surface.normal, -to_eye, point.surface.normal), 1.0 / ior);
    float3 ray = refracted * thickness * in.scale;
    float4 volume = material_data.attenuation_distance;
    if (volume.w > 0) path.attenuation = pow(saturate(volume.rgb), float3(length(ray) / volume.w));
    float4 clip = to_clip(in.position + ray);
    if (clip.w <= 0) return path;
    float2 uv = clip.xy / clip.w * float2(0.5, -0.5) + 0.5;
    // Fade at the viewport boundary to avoid smearing a clamped edge texel.
    float2 edge = min(uv, 1 - uv) * view.size.xy;
    path.sample_share = saturate(min(edge.x, edge.y));
    path.uv = lerp(path.uv, uv, path.sample_share);
    return path;
}

// Two draws take the place of a blend with one factor for each colour. The first gives what is behind the colour of the glass, and the second darkens it and adds the light of the glass. A glass without a colour needs only the second.
[shader("fragment")]
float4 glass_color_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    BlendedPoint point = blended_point(in, is_behind);
    float3 to_eye = direction_to_eye(in.position);
    ThroughGlass path = transmission_path(in, point, to_eye);
    float3 kept = kept_share(passed_share(in, point, to_eye) * path.attenuation, level_behind(point)) * (1 - path.sample_share);
    kept = lerp(float3(1), kept * (1 - in.flash.a), point.opacity);
    float most = max(kept.r, max(kept.g, kept.b));
    if (point.is_cut) discard;
    return float4(most > 0 ? kept / most : float3(1), 1);
}

[shader("fragment")]
float4 glass_material_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    BlendedPoint point = blended_point(in, is_behind);
    float3 to_eye = direction_to_eye(in.position);
    ReflectedLight light = reflected_light(point.surface, to_eye, open_sky_over(point.surface.normal));
    ThroughGlass path = transmission_path(in, point, to_eye);
    float3 passed = passed_share(in, point, to_eye) * path.attenuation;
    float level = level_behind(point);
    float3 sharp = kept_share(passed, level);
    float3 kept = sharp * (1 - path.sample_share);
    float3 color = diffuse_color(point.surface) * (1 - transmission_of(in.uv)) * light.diffuse + light.shine;
    if (path.sample_share > 0) color += (sharp - kept) * sample_mip(opaque_light_copy, path.uv, 0).rgb;
    if (level > 0) color += (passed - sharp) * sample_mip(blurred_light, path.uv, max(level - 1, 0.0)).rgb;
    float cover = 1 - max(kept.r, max(kept.g, kept.b));
    float4 glass = float4(misted(in.position, float4(color, cover)), cover);
    glass = fogged(with_instance_light(glass, own_light(in)), in.position) * point.opacity;
    if (point.is_cut) discard;
    return glass;
}

struct MaskedOutlineVertex { float4 at : SV_Position; float distance : DISTANCE; float2 uv : TEXCOORD; nointerpolation uint outline : OUTLINE; };

[shader("vertex")]
MaskedOutlineVertex masked_outline_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    uint instance = shown[k];
    float3 normal, position = placed(stands[instance], verts[i], normal);
    MaskedOutlineVertex out;
    out.at = to_clip(position);
    out.distance = view_depth(position);
    out.uv = texture_coordinates[i];
    out.outline = outline_indices[instance];
    return out;
}

[shader("fragment")]
uint masked_outline_fs(MaskedOutlineVertex in) : SV_Target {
    float opacity = base_color(float4(in.uv, in.uv), float3(1)).a;
    uint number = outline_number(in.at.xy, in.distance, in.outline);
    if (is_cut_out(opacity)) discard;
    return number;
}
