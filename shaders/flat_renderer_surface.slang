// What a surface is: what solid things write into the targets, and what the light reads from them.
#include "camera.slang"

// The alpha of the normal carries sunlight through a leaf. All other surfaces write zero.
// `material` holds the occlusion, the roughness, the metallic part and the flags, and `motion` is what `screen_motion` gives. A flag says that something of it is set.
// Without a flag everything is as in the first two targets: the light takes the shine from the alpha of `tint`, and the point has moved only because the camera has. The cleared targets say the same, for people, who write only the first two. `SURFACE_STANDS_STILL` says that surely nothing but the camera has moved. People never have it, so the antialiasing knows them.
struct SurfaceOutput { float4 normal : SV_Target0; float4 tint : SV_Target1; float4 material : SV_Target2; float2 motion : SV_Target3; };

static const uint SURFACE_HAS_MOTION = 1, SURFACE_HAS_MATERIAL = 2, SURFACE_STANDS_STILL = 4;

// For something that stands still in the world.
[ForceInline] SurfaceOutput surface_output(float3 normal, float3 color, float roughness) { return { float4(normal, 0), float4(color, (1 - saturate(roughness)) * 127 / 255), float4(0, 0, 0, SURFACE_STANDS_STILL / 255.0), float2(0) }; }

// `tint` has the same alpha as the vertices of a model.
[ForceInline] SurfaceOutput moving_surface_output(float3 normal, float4 tint, float2 motion) { return { float4(normal, 0), tint, float4(0, 0, 0, SURFACE_HAS_MOTION / 255.0), motion }; }

// For a surface with a real material. `color` is linear. The alpha of the tint gets the shine that comes nearest, for a shader that knows only the first two targets.
[ForceInline] SurfaceOutput material_surface_output(float3 normal, float3 color, float occlusion, float roughness, float metallic, float2 motion) {
    return { float4(normal, 0), float4(to_srgb(color), (1 - saturate(roughness)) * 127 / 255), float4(occlusion, roughness, metallic, (SURFACE_HAS_MOTION | SURFACE_HAS_MATERIAL) / 255.0), motion };
}

static const float REFLECTANCE_OF_GLASS = 0.04;

// `color` is linear. `glow` is the light of its own, as a share of `glow_strength`. `reflectance` is what a surface that is no metal reflects when the light comes straight from above: 0.04 with an index of refraction of 1.5, and no target holds another one.
// Without `has_material` the surface has the old look, and nothing reads `reflectance`. Then `occlusion` is 1 and `metallic` is 0.
struct SurfacePoint { float3 position, normal, color; float occlusion, roughness, metallic, glow, reflectance; bool has_material; };

// The alpha of `tint` is a shine below 128 and a glow from there on.
[ForceInline] SurfacePoint surface_point(float3 position, float3 normal, float4 tint) {
    float kind = round(tint.a * 255);
    return { position, normal, to_linear(tint.rgb), 1, kind < 128 ? 1 - kind / 127 : 1, 0, kind < 128 ? 0 : (kind - 128) / 127, REFLECTANCE_OF_GLASS, false };
}

// The numbers follow the pass `Lighting` in modules/rendering/flat_renderer/frame_passes.blood. Texture 3 is the light of the sky, in flat_renderer_ambient.slang.
[[vk::binding(0, 1)]] DepthTexture2D surface_depth : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> surface_normal : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> surface_tint : register(t2);
[[vk::binding(4, 1)]] Texture2D<float4> surface_material : register(t4);

[ForceInline] SurfacePoint read_surface(float2 pixel, float depth) {
    uint2 place = uint2(pixel);
    SurfacePoint surface = surface_point(point_at(pixel, depth), surface_normal[place].xyz, surface_tint[place]);
    float4 material = surface_material[place];
    if ((uint(round(material.a * 255)) & SURFACE_HAS_MATERIAL) == 0) return surface;
    surface.occlusion = material.r;
    surface.roughness = material.g;
    surface.metallic = material.b;
    surface.has_material = true;
    return surface;
}
