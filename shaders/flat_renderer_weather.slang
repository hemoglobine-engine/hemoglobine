// What the weather does to a surface.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"

[ForceInline] SurfacePoint weathered(SurfacePoint surface, float open_sky) {
    float exposed = smoothstep(0.3, 0.8, open_sky), wetness = settings.wetness * exposed * saturate(0.4 + 0.6 * surface.normal.y);
    surface.color *= 1 - 0.45 * wetness;
    surface.roughness = lerp(surface.roughness, min(surface.roughness, 0.25), wetness);
    if (settings.snow_cover <= 0) return surface;
    float snow = smoothstep(0.0, 0.3, 1.3 * settings.snow_cover - noise2(surface.position.xz * 0.7)) * smoothstep(0.5, 0.8, surface.normal.y) * exposed;
    surface.color = lerp(surface.color, float3(0.78, 0.81, 0.86), snow);
    surface.roughness = lerp(surface.roughness, 0.9, snow);
    return surface;
}
