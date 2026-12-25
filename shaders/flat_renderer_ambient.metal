// Light that comes from all sides: from the open sky, and back from the ground and the walls. flat_renderer_ambient.slang holds the same for the shaders in Slang: change both.

static inline Open open_sky_at(constant View& view, texture2d<float> skylight, SurfaceTargets targets, float2 pixel, SurfacePoint surface) {
    return sky_filled(view, skylight, targets.depth, targets.normal, pixel, surface.position, surface.normal, length(surface.position - view.eye.xyz));
}

// For what is in no target, such as a transparent model. It counts as standing in the open.
static inline Open open_sky_over(constant SkyData& sky_colors, float3 normal) { return { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 }; }

// The light on the open ground.
static inline float3 light_of_day(constant View& view, constant SkyData& sky_colors) { return sky_colors.sun.rgb * max(view.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6); }

// What a place gets where nothing else shines, so that no room is black.
static inline float3 light_in_the_dark(constant RenderSettings& settings, float3 day, float3 direction) { return settings.fill_light * day * (0.75 + 0.25 * direction.y); }

static inline float3 ambient_light(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, SurfacePoint surface, Open sky) {
    float down = 0.5 - 0.5 * surface.normal.y;
    float3 day = light_of_day(view, sky_colors);
    return sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + light_in_the_dark(settings, day, surface.normal);
}

// In a room the walls throw the light of a lamp back. `within` says how much of a room it is.
static inline float share_of_room(Open sky) { return saturate(1 - 2.2 * sky.all); }
static inline float3 lamp_light_from_walls(float3 color, float within, float facing, float distance) { return color * within * 0.10 * (0.6 + 0.4 * facing) / (distance * distance + 2); }

static inline float3 mirrored_sky(constant View& view, constant SkyData& sky_colors, Air air, SurfacePoint surface, float3 to_eye, Open sky) {
    float smoothness = 1 - surface.roughness, edge = pow(1 - saturate(dot(surface.normal, to_eye)), 5.0) * smoothness * smoothness;
    return sky_to(view, sky_colors, air, reflect(-to_eye, surface.normal)) * sky.all * (0.04 * smoothness + 0.6 * edge);
}

// How much of what a surface sees in the open it still sees from its place. `Open.all` is the share of the upper half of the sky that is free, and in the open the surface itself hides the rest: a plane leaves free 1 - angle / pi, with the angle between its normal and the zenith.
// What looks down sees the ground, which lies in shadow below an overhang, so there nothing counts as more open than a wall. This has no source.
static inline float share_of_surroundings(SurfacePoint surface, Open sky) {
    return saturate(sky.all / max(1 - acos(clamp(surface.normal.y, -1.0, 1.0)) / 3.14159265, 0.5));
}

// The light from the surroundings on a surface with a real material. The parts and their names in brackets are from Fdez-Aguera, "A Multiple-Scattering Microfacet Model for Real-Time Image Based Lighting", 2019: what is mirrored after one bounce (FssEss), what comes out after more of them (Fms Ems), and what is left for the colour of the surface (Edss).
static inline ReflectedLight light_from_surroundings(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, Surroundings around, SurfacePoint surface, float3 to_eye, Open sky) {
    float seen = share_of_surroundings(surface, sky) * surface.occlusion;
    float3 day = light_of_day(view, sky_colors);
    float3 onto = light_onto(around, surface.normal) * seen + light_in_the_dark(settings, day, surface.normal) * surface.occlusion;
    // A rough surface mirrors more of what lies around its normal (Lagarde and de Rousiers 2014, `getSpecularDominantDir`, in the form of Filament).
    float a = surface.roughness * surface.roughness;
    float3 way = normalize(mix(reflect(-to_eye, surface.normal), surface.normal, a * a));
    float3 mirrored = light_from(around, way, surface.roughness) * mirrored_opening(surface, to_eye, seen) + light_in_the_dark(settings, day, way) * mirrored_opening(surface, to_eye, surface.occlusion);
    float3 upright = upright_reflectance(surface), once = mirrored_share(around, surface, to_eye);
    float2 parts = reflectance_parts(around, cosine_to_eye(surface, to_eye), surface.roughness);
    float lost = 1 - parts.x - parts.y;
    // The mean of Fresnel by Schlick over all directions (Favg).
    float3 mean = upright + (1 - upright) / 21, again = once * mean / (1 - mean * lost) * lost;
    return { onto * (1 - once - again), mirrored * once + onto * again };
}

// What a surface gets from all sides, without the sun and the lamps.
static inline ReflectedLight light_from_all_sides(constant View& view, constant SkyData& sky_colors, Air air, constant RenderSettings& settings, Surroundings around, SurfacePoint surface, float3 to_eye, Open sky) {
    if (surface.has_material) return light_from_surroundings(view, sky_colors, settings, around, surface, to_eye, sky);
    return { ambient_light(view, sky_colors, settings, surface, sky) * surface.occlusion, mirrored_sky(view, sky_colors, air, surface, to_eye, sky) };
}
