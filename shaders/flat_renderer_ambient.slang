// Light that comes from all sides: from the open sky, and back from the ground and the walls. flat_renderer_ambient.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_data.slang"
#include "flat_renderer_reflection.slang"
#include "flat_renderer_surface.slang"
#include "sky.slang"

// The number follows the pass `Lighting` in modules/rendering/flat_renderer/frame_passes.blood.
[[vk::binding(3, 1)]] Texture2D<float4> sky_light : register(t3);

[ForceInline] Open open_sky_at(float2 pixel, SurfacePoint surface) { return sky_filled(sky_light, surface_depth, surface_normal, pixel, surface.position, surface.normal, length(surface.position - view.eye.xyz)); }

// For what is in no target, such as a transparent model. It counts as standing in the open.
[ForceInline] Open open_sky_over(float3 normal) { return { lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 }; }

[ForceInline] float3 ambient_light(SurfacePoint surface, Open sky) {
    float down = 0.5 - 0.5 * surface.normal.y;
    float3 day = sky_colors.sun.rgb * max(view.sun.y, 0.0) + lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    return sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * surface.normal.y);
}

// In a room the walls throw the light of a lamp back. `within` says how much of a room it is.
[ForceInline] float share_of_room(Open sky) { return saturate(1 - 2.2 * sky.all); }
[ForceInline] float3 lamp_light_from_walls(float3 color, float within, float facing, float distance) { return color * within * 0.10 * (0.6 + 0.4 * facing) / (distance * distance + 2); }

// The rougher the surface, the wider it looks around, and a wide look sees the same light as the ambient one. There is no source for the way from one to the other.
[ForceInline] float3 mirrored_sky_in_material(SurfacePoint surface, float3 to_eye, Open sky) {
    float3 clear = sky_to(reflect(-to_eye, surface.normal)) * sky.all;
    return lerp(clear, ambient_light(surface, sky), surface.roughness) * mirrored_share(surface, to_eye) * mirrored_opening(surface, to_eye);
}

[ForceInline] float3 mirrored_sky(SurfacePoint surface, float3 to_eye, Open sky) {
    if (surface.has_material) return mirrored_sky_in_material(surface, to_eye, sky);
    float smoothness = 1 - surface.roughness, edge = pow(1 - saturate(dot(surface.normal, to_eye)), 5.0) * smoothness * smoothness;
    return sky_to(reflect(-to_eye, surface.normal)) * sky.all * (0.04 * smoothness + 0.6 * edge);
}
