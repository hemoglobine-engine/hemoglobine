// The sum of all light at a surface. Each light has a file of its own, and this one only adds them up. flat_renderer_lighting.slang holds the same for the shaders in Slang: change both.
#include "flat_renderer_data.metal"
#include "flat_renderer_surface.metal"
#include "surroundings.metal"
#include "flat_renderer_reflection.metal"
#include "flat_renderer_mist.metal"
#include "flat_renderer_fog.metal"
#include "flat_renderer_ambient.metal"
#include "flat_renderer_sun.metal"
#include "flat_renderer_lamps.metal"

// A light that needs one more buffer or texture puts it into its own struct and its own `ARGS`, so no shader that lights a surface has to change.
struct Lighting { constant View& view; constant SkyData& sky_colors; Air air; constant RenderSettings& settings; SunShadows sun; Lamps lamps; Surroundings around; };
#define LIGHTING_ARGS SKY_ARGS, AIR_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS, SURROUNDINGS_ARGS
#define LIGHTING(view) (Lighting{ view, sky_colors, AIR, settings, SUN_SHADOWS, LAMPS, SURROUNDINGS })

static inline ReflectedLight reflected_light(Lighting light, SurfacePoint surface, float3 to_eye, Open sky) {
    ReflectedLight around = light_from_all_sides(light.view, light.sky_colors, light.air, light.settings, light.around, surface, to_eye, sky), sum = { around.diffuse, float3(0) };
    add_sun(sum, light.view, light.sky_colors, light.air, light.sun, surface, to_eye);
    add_lamps(sum, light.view, light.lamps, light.around, surface, to_eye, sky);
    if (surface.has_material) sum.shine *= all_bounces(light.around, surface, to_eye);
    sum.shine += around.shine;
    return sum;
}

static inline float3 lit_color(Lighting light, SurfacePoint surface, Open sky) {
    ReflectedLight sum = reflected_light(light, surface, direction_to_eye(light.view, surface.position), sky);
    return misted(light.view, light.sky_colors, light.air, light.settings, surface.position, float4(diffuse_color(surface) * sum.diffuse + sum.shine + surface.color * surface.glow * light.settings.glow_strength, 1));
}
