// The sun and its shadow. `shadows.slang` says how much of the sun reaches a point. flat_renderer_sun.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_reflection.slang"
#include "shadows.slang"
#include "sky.slang"

// The map lies on the plane y = 0. Project the surface along the light and fade to the mean outside it.
[ForceInline] float light_under_clouds(float3 position) {
    if (air.ground_color.w <= 0) return 1;
    float2 ground = position.xz - view.sun.xz * (position.y / max(view.sun.y, 0.05));
    float2 uv = (ground - view.eye.xz) / air.ground_color.w + 0.5;
    float cover = air.night_light.w, mean = 1 - 0.95 * cover * sqrt(cover);
    float2 edge = abs(uv - 0.5);
    return lerp(sample_linear(cloud_shadows, uv).x, mean, smoothstep(0.4, 0.5, max(edge.x, edge.y)));
}

[ForceInline] void add_sun(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return;
    float3 receiver = surface.position + surface.normal * (1.5 * sun.static_texel * (1 - facing));
    float open = sunlight(receiver, surface.normal, view_depth(surface.position)) * smoothstep(0.0, 0.08, facing) * light_under_clouds(surface.position);
    ArrivingLight light = { view.sun.xyz, sky_colors.sun.rgb * facing * open };
    add_light(sum, surface, to_eye, light);
}
