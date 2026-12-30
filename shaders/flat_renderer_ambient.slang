// Light that comes from all sides: from the open sky, and back from the ground and the walls.
#include "flat_renderer_data.slang"
#include "flat_renderer_reflection.slang"
#include "flat_renderer_surface.slang"
#include "sky.slang"
#include "surroundings.slang"

// The number follows the pass `Lighting` in modules/rendering/flat_renderer/frame_passes.blood.
[[vk::binding(3, 1)]] Texture2D<float4> sky_light : register(t3);

[ForceInline] Open open_sky_at(float2 pixel, SurfacePoint surface) { return sky_filled(sky_light, surface_depth, surface_normal, pixel, surface.position, surface.normal, length(surface.position - view.eye.xyz)); }

// For what is in no target, such as a transparent model. It counts as standing in the open.
[ForceInline] Open open_sky_over(float3 normal) { return { lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 }; }

// The light on the open ground.
[ForceInline] float3 light_of_day() { return sky_colors.sun.rgb * max(view.sun.y, 0.0) + lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6); }

// What a place gets where nothing else shines, so that no room is black.
[ForceInline] float3 light_in_the_dark(float3 day, float3 direction) { return settings.fill_light * day * (0.75 + 0.25 * direction.y); }

[ForceInline] float3 ambient_light(SurfacePoint surface, Open sky) {
    float down = 0.5 - 0.5 * surface.normal.y;
    float3 day = light_of_day();
    return sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + light_in_the_dark(day, surface.normal);
}

// In a room the walls throw the light of a lamp back. `within` says how much of a room it is.
[ForceInline] float share_of_room(Open sky) { return saturate(1 - 2.2 * sky.all); }
[ForceInline] float3 lamp_light_from_walls(float3 color, float within, float facing, float distance) { return color * within * 0.10 * (0.6 + 0.4 * facing) / (distance * distance + 2); }

[ForceInline] float3 mirrored_sky(SurfacePoint surface, float3 to_eye, Open sky) {
    float smoothness = 1 - surface.roughness, edge = pow(1 - saturate(dot(surface.normal, to_eye)), 5.0) * smoothness * smoothness;
    return sky_to(reflect(-to_eye, surface.normal)) * sky.all * (0.04 * smoothness + 0.6 * edge);
}

// How much of what a surface sees in the open it still sees from its place. `Open.all` is the share of the upper half of the sky that is free, and in the open the surface itself hides the rest: a plane leaves free 1 - angle / pi, with the angle between its normal and the zenith.
// What looks down sees the ground, which lies in shadow below an overhang, so there nothing counts as more open than a wall. This has no source.
[ForceInline] float share_of_surroundings(SurfacePoint surface, Open sky) {
    return saturate(sky.all / max(1 - acos(clamp(surface.normal.y, -1.0, 1.0)) / 3.14159265, 0.5));
}

// An isometric view has one ray for all of a flat floor. There the surroundings lie on a ceiling over the world, so that they slide over the floor. The place repeats after 80 m, up to 20 m to each side (SANG at 5d13ed9b, sang/gpu_wgsl_env.blood, `env_map_reflect`).
[ForceInline] float3 way_to_ceiling(float3 position, float3 way) {
    float share = ceiling_share();
    if (view.ortho_span <= 0 || share <= 0) return way;
    float2 place = (abs(frac(position.xz / 80) * 2 - 1) * 2 - 1) * (20 * share);
    return normalize(way + float3(place.x, 0, place.y) * (saturate(way.y * 4) * max(way.y, 0.0)));
}

// The light from the surroundings on a surface with a real material. The parts and their names in brackets are from Fdez-Aguera, "A Multiple-Scattering Microfacet Model for Real-Time Image Based Lighting", 2019: what is mirrored after one bounce (FssEss), what comes out after more of them (Fms Ems), and what is left for the colour of the surface (Edss).
[ForceInline] ReflectedLight light_from_surroundings(SurfacePoint surface, float3 to_eye, Open sky) {
    float seen = share_of_surroundings(surface, sky) * surface.occlusion;
    float3 day = light_of_day();
    float3 onto = light_onto(surface.normal) * seen + light_in_the_dark(day, surface.normal) * surface.occlusion;
    // A rough surface mirrors more of what lies around its normal (Lagarde and de Rousiers 2014, `getSpecularDominantDir`, in the form of Filament).
    float a = surface.roughness * surface.roughness;
    float3 way = normalize(lerp(reflect(-to_eye, surface.normal), surface.normal, a * a));
    float3 mirrored = light_from(way_to_ceiling(surface.position, way), surface.roughness) * mirrored_opening(surface, to_eye, seen) + light_in_the_dark(day, way) * mirrored_opening(surface, to_eye, surface.occlusion);
    float3 upright = upright_reflectance(surface), once = mirrored_share(surface, to_eye);
    float2 parts = reflectance_parts(cosine_to_eye(surface, to_eye), surface.roughness);
    float lost = 1 - parts.x - parts.y;
    // The mean of Fresnel by Schlick over all directions (Favg).
    float3 mean = upright + (grazing_reflectance(surface) - upright) / 21, again = once * mean / max(1 - mean * lost, 1e-5) * lost;
    return { onto * (1 - once - again), mirrored * once + onto * again };
}

// What a surface gets from all sides, without the sun and the lamps.
[ForceInline] ReflectedLight light_from_all_sides(SurfacePoint surface, float3 to_eye, Open sky) {
    if (surface.has_material) return light_from_surroundings(surface, to_eye, sky);
    return { ambient_light(surface, sky) * surface.occlusion, mirrored_sky(surface, to_eye, sky) };
}
