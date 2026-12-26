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
