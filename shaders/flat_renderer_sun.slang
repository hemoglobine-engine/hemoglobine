// The sun and its shadow. `shadows.slang` says how much of the sun reaches a point. flat_renderer_sun.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_reflection.slang"
#include "shadows.slang"
#include "sky.slang"

[ForceInline] void add_sun(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return;
    float3 receiver = surface.position + surface.normal * (1.5 * sun.static_texel * (1 - facing));
    float open = sunlight(receiver, surface.normal, view_depth(surface.position)) * smoothstep(0.0, 0.08, facing);
    ArrivingLight light = { view.sun.xyz, sky_colors.sun.rgb * facing * open };
    add_light(sum, surface, to_eye, light);
}
