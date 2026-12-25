// Light that comes from all sides: from the open sky, and back from the ground and the walls. flat_renderer_ambient.slang holds the same for the shaders in Slang: change both.

static inline Open open_sky_at(constant View& view, texture2d<float> skylight, SurfaceTargets targets, float2 pixel, SurfacePoint surface) {
    return sky_filled(view, skylight, targets.depth, targets.normal, pixel, surface.position, surface.normal, length(surface.position - view.eye.xyz));
}

// For what is in no target, such as a transparent model. It counts as standing in the open.
static inline Open open_sky_over(constant SkyData& sky_colors, float3 normal) { return { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 }; }

static inline float3 ambient_light(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, SurfacePoint surface, Open sky) {
    float down = 0.5 - 0.5 * surface.normal.y;
    float3 day = sky_colors.sun.rgb * max(view.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    return sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * surface.normal.y);
}

// In a room the walls throw the light of a lamp back. `within` says how much of a room it is.
static inline float share_of_room(Open sky) { return saturate(1 - 2.2 * sky.all); }
static inline float3 lamp_light_from_walls(float3 color, float within, float facing, float distance) { return color * within * 0.10 * (0.6 + 0.4 * facing) / (distance * distance + 2); }

// The rougher the surface, the wider it looks around, and a wide look sees the same light as the ambient one. There is no source for the way from one to the other.
static inline float3 mirrored_sky_in_material(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, SurfacePoint surface, float3 to_eye, Open sky) {
    float3 clear = sky_to(view, sky_colors, reflect(-to_eye, surface.normal)) * sky.all;
    return mix(clear, ambient_light(view, sky_colors, settings, surface, sky), surface.roughness) * mirrored_share(surface, to_eye) * mirrored_opening(surface, to_eye);
}

static inline float3 mirrored_sky(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, SurfacePoint surface, float3 to_eye, Open sky) {
    if (surface.has_material) return mirrored_sky_in_material(view, sky_colors, settings, surface, to_eye, sky);
    float smoothness = 1 - surface.roughness, edge = pow(1 - saturate(dot(surface.normal, to_eye)), 5.0) * smoothness * smoothness;
    return sky_to(view, sky_colors, reflect(-to_eye, surface.normal)) * sky.all * (0.04 * smoothness + 0.6 * edge);
}
