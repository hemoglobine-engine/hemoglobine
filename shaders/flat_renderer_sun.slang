// The sun and its shadow. `shadows.slang` says how much of the sun reaches a point.
#include "flat_renderer_reflection.slang"
#include "shadows.slang"
#include "sky.slang"

#include "cloud_shadow.slang"

[ForceInline] void add_sun(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, float contact, bool is_quick = false) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return;
    float open = sunlight(surface.position, surface.normal, view_depth(surface.position), is_quick) * smoothstep(0.0, 0.08, facing) * light_under_clouds(surface.position);
    ArrivingLight light = { view.sun.xyz, sky_colors.sun.rgb * facing * open * contact };
    add_light(sum, surface, to_eye, light);
}
