// The sum of all light at a surface. Each light has a file of its own, and this one only adds them up. flat_renderer_lighting.slang holds the same for the shaders in Slang: change both.
#include "flat_renderer_data.metal"
#include "flat_renderer_surface.metal"
#include "flat_renderer_reflection.metal"
#include "flat_renderer_mist.metal"
#include "flat_renderer_fog.metal"
#include "flat_renderer_ambient.metal"
#include "flat_renderer_sun.metal"
#include "flat_renderer_lamps.metal"

// A light that needs one more buffer or texture puts it into its own struct and its own `ARGS`, so no shader that lights a surface has to change.
struct Lighting { constant View& view; constant SkyData& sky_colors; constant RenderSettings& settings; SunShadows sun; Lamps lamps; };
#define LIGHTING_ARGS SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS
#define LIGHTING(view) (Lighting{ view, sky_colors, settings, SUN_SHADOWS, LAMPS })

static inline ReflectedLight reflected_light(Lighting light, SurfacePoint surface, float3 to_eye, Open sky) {
    ReflectedLight sum = { ambient_light(light.view, light.sky_colors, light.settings, surface, sky) * surface.occlusion, float3(0) };
    add_sun(sum, light.view, light.sky_colors, light.sun, surface, to_eye);
    add_lamps(sum, light.lamps, surface, to_eye, sky);
    sum.shine += mirrored_sky(light.view, light.sky_colors, light.settings, surface, to_eye, sky);
    return sum;
}

static inline float3 lit_color(Lighting light, SurfacePoint surface, Open sky) {
    ReflectedLight sum = reflected_light(light, surface, direction_to_eye(light.view, surface.position), sky);
    return misted(light.view, light.sky_colors, light.settings, surface.position, float4(diffuse_color(surface) * sum.diffuse + sum.shine + surface.color * surface.glow * light.settings.glow_strength, 1));
}
