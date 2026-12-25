// The sun and its shadow. `shadows.metal` says how much of the sun reaches a point. flat_renderer_sun.slang holds the same for the shaders in Slang: change both.

struct SunShadows { constant SunShadowData& data; SunShadowMaps maps; };
#define SUN_SHADOWS (SunShadows{ sun, SUN_SHADOW_MAPS })

static inline void add_sun(thread ReflectedLight& sum, constant View& view, constant SkyData& sky_colors, SunShadows shadows, SurfacePoint surface, float3 to_eye) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return;
    float3 receiver = surface.position + surface.normal * (1.5 * shadows.data.static_texel * (1 - facing));
    float open = sunlight(view, shadows.data, shadows.maps, receiver, surface.normal, view_depth(view, surface.position)) * smoothstep(0.0, 0.08, facing);
    add_light(sum, surface, to_eye, { view.sun.xyz, sky_colors.sun.rgb * facing * open });
}
