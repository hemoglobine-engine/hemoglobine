// The sun and its shadow. `shadows.metal` says how much of the sun reaches a point. flat_renderer_sun.slang holds the same for the shaders in Slang: change both.

struct SunShadows { constant SunShadowData& data; SunShadowMaps maps; };
#define SUN_SHADOWS (SunShadows{ sun, SUN_SHADOW_MAPS })

// The map lies on the plane y = 0. Project the surface along the light and fade to the mean outside it.
static inline float light_under_clouds(constant View& view, Air air, float3 position) {
    if (air.data.ground_color.w <= 0) return 1;
    float2 ground = position.xz - view.sun.xz * (position.y / max(view.sun.y, 0.05));
    float2 uv = (ground - view.eye.xz) / air.data.ground_color.w + 0.5;
    float cover = air.data.night_light.w, mean = 1 - 0.95 * cover * sqrt(cover);
    float2 edge = abs(uv - 0.5);
    return mix(air.cloud_shadows.sample(air_sampler, uv).x, mean, smoothstep(0.4, 0.5, max(edge.x, edge.y)));
}

static inline void add_sun(thread ReflectedLight& sum, constant View& view, constant SkyData& sky_colors, Air air, SunShadows shadows, SurfacePoint surface, float3 to_eye) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return;
    float3 receiver = surface.position + surface.normal * (1.5 * shadows.data.static_texel * (1 - facing));
    float open = sunlight(view, shadows.data, shadows.maps, receiver, surface.normal, view_depth(view, surface.position)) * smoothstep(0.0, 0.08, facing) * light_under_clouds(view, air, surface.position);
    add_light(sum, surface, to_eye, { view.sun.xyz, sky_colors.sun.rgb * facing * open });
}
