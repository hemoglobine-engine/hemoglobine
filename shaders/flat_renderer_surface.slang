// What a surface is: what solid things write into the targets, and what the light reads from them.
#include "camera.slang"

// Normal alpha carries leaf transmission, normally zero. Both the plain and material
// passes have this floating-point target. Reserve negative values for characters,
// mapping [0,1] to [-1,-2] so zero transmission is unambiguous (also character_renderer.metal).
// The eight bits of surface flags are occupied. A glowing character
// uses -3, outside the transmission range, and transmits no leaf light.
static const float GLOWING_CHARACTER_ALPHA = -3;
[ForceInline] float normal_alpha(bool is_character, float transmission = 0) { return is_character ? -1 - transmission : transmission; }
[ForceInline] float leaf_transmission(float alpha) { return alpha == GLOWING_CHARACTER_ALPHA ? 0 : (alpha < 0 ? -1 - alpha : alpha); }

// `material` holds the occlusion, the roughness, the metallic part and the flags, and `motion` is what `screen_motion` gives. A flag says that something of it is set.
// Without a flag everything is as in the first two targets: the light takes the shine from the alpha of `tint`, and the point has moved only because the camera has. The cleared targets say the same, for people, who write only the first two. `SURFACE_STANDS_STILL` says that surely nothing but the camera has moved. People never have it, so the antialiasing knows them.
// Square-root encoding preserves precision for dark dielectric F0 values.
// Alpha stores the independent grazing strength of KHR_materials_specular.
struct SurfaceOutput { float4 normal : SV_Target0; float4 tint : SV_Target1; float4 material : SV_Target2; float2 motion : SV_Target3; float4 optics : SV_Target4; };

// `SURFACE_TAKES_EDGE_BANDS` says that the instance of a model takes the worn band along hard edges and the grime band in joints, see flat_renderer_edges.slang.
static const uint SURFACE_HAS_MOTION = 1, SURFACE_HAS_MATERIAL = 2, SURFACE_STANDS_STILL = 4, SURFACE_TAKES_EDGE_BANDS = 8;
// Landscape has fixed dielectric optics, so its optics target can carry
// height, slope eligibility, local curvature and signed brush correction.
static const uint SURFACE_GROUND = 16;
// The cut is a visibility change, not a worn ridge on the model.
static const uint SURFACE_CUT_RIM = 32;
// Only water tracing a reflection in the opaque picture reads this bit.
static const uint SURFACE_NO_WATER_MIRROR = 64;
// The instance of a model takes the wear of open faces, see flat_renderer_wear.slang.
static const uint SURFACE_TAKES_WEAR = 128;

// A glowing skin has fixed optics. Its optics target stores light as
// three shares and one power of two (character_renderer.metal).
[ForceInline] float3 shared_exponent_light(float4 stored) { return stored.rgb * exp2(round(stored.a * 255) - 128); }
// The other way, as `shared_exponent` in modules/rendering/character_renderer/renderer.blood. No light gives an alpha of 0.
[ForceInline] float4 shared_exponent(float3 light) {
    float most = max(light.r, max(light.g, light.b));
    if (most <= 0) return float4(0);
    float power = clamp(ceil(log2(most)), -127.0, 127.0);
    return float4(saturate(light / exp2(power)), (power + 128) / 255);
}

// For something that stands still in the world.
[ForceInline] SurfaceOutput surface_output(float3 normal, float3 color, float roughness) { return { float4(normal, 0), float4(color, (1 - saturate(roughness)) * 127 / 255), float4(0, 0, 0, SURFACE_STANDS_STILL / 255.0), float2(0), float4(0) }; }

// `tint` has the same alpha as the vertices of a model.
[ForceInline] SurfaceOutput moving_surface_output(float3 normal, float4 tint, float2 motion, bool has_edge_bands = false, bool is_character = false) { return { float4(normal, normal_alpha(is_character)), tint, float4(0, 0, 0, (SURFACE_HAS_MOTION | (has_edge_bands ? SURFACE_TAKES_EDGE_BANDS : 0u)) / 255.0), motion, float4(0) }; }

// For a surface with a real material. `color` is linear. The alpha of the tint gets the shine that comes nearest, for a shader that knows only the first two targets.
static const float REFLECTANCE_OF_GLASS = 0.04;
static const float4 DEFAULT_OPTICS = float4(REFLECTANCE_OF_GLASS, REFLECTANCE_OF_GLASS, REFLECTANCE_OF_GLASS, 1);

[ForceInline] SurfaceOutput material_surface_output(float3 normal, float3 color, float occlusion, float roughness, float metallic, float2 motion, float4 optics = DEFAULT_OPTICS, float through_leaf = 0, bool has_edge_bands = false, bool is_character = false) {
    return { float4(normal, normal_alpha(is_character, through_leaf)), float4(to_srgb(color), (1 - saturate(roughness)) * 127 / 255), float4(occlusion, roughness, metallic, (SURFACE_HAS_MOTION | SURFACE_HAS_MATERIAL | (has_edge_bands ? SURFACE_TAKES_EDGE_BANDS : 0u)) / 255.0), motion, float4(sqrt(saturate(optics.rgb)), optics.a) };
}

// A legacy pixel uses the old shine and glow encoding and ignores optics.
// `glow` is a share of `color`, and `emission` is a light of its own.
struct SurfacePoint { float3 position, normal, color; float occlusion, roughness, metallic, glow; float4 optics; bool has_material, is_character; float3 emission; };

// The alpha of `tint` is a shine below 128 and a glow from there on.
[ForceInline] SurfacePoint surface_point(float3 position, float3 normal, float4 tint, bool is_character = false) {
    float kind = round(tint.a * 255);
    return { position, normal, to_linear(tint.rgb), 1, kind < 128 ? 1 - kind / 127 : 1, 0, kind < 128 ? 0 : (kind - 128) / 127, DEFAULT_OPTICS, false, is_character, float3(0) };
}

// The numbers follow the pass `Lighting` in modules/rendering/flat_renderer/frame_passes.blood. Texture 3 is the light of the sky, in flat_renderer_ambient.slang.
[[vk::binding(0, 1)]] DepthTexture2D surface_depth : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> surface_normal : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> surface_tint : register(t2);
[[vk::binding(4, 1)]] Texture2D<float4> surface_material : register(t4);
[[vk::binding(5, 1)]] Texture2D<float4> surface_optics : register(t5);

// What the first two targets say. That is all if nothing in the picture has a real material.
[ForceInline] SurfacePoint read_plain_surface(float2 pixel, float depth) {
    uint2 place = uint2(pixel);
    float4 normal = surface_normal[place];
    return surface_point(point_at(pixel, depth), normal.xyz, surface_tint[place], normal.w < 0);
}

[ForceInline] SurfacePoint read_surface(float2 pixel, float depth) {
    uint2 place = uint2(pixel);
    SurfacePoint surface = read_plain_surface(pixel, depth);
    float4 material = surface_material[place];
    uint flags = uint(round(material.a * 255));
    if ((flags & SURFACE_HAS_MATERIAL) == 0) return surface;
    surface.occlusion = material.r;
    surface.roughness = material.g;
    surface.metallic = material.b;
    float4 optics = surface_optics[place];
    bool glows = surface.is_character && surface_normal[place].w == GLOWING_CHARACTER_ALPHA;
    surface.optics = glows || (flags & SURFACE_GROUND) != 0 ? DEFAULT_OPTICS : float4(optics.rgb * optics.rgb, optics.a);
    if (glows) surface.emission = shared_exponent_light(optics);
    surface.has_material = true;
    return surface;
}
