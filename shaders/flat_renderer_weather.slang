// What the weather does to a surface.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"
#include "rain_depth.slang"

[ForceInline] SurfacePoint weathered(SurfacePoint surface, float open_sky) {
    float exposed = smoothstep(0.3, 0.8, open_sky), wetness = settings.wetness * exposed * saturate(0.4 + 0.6 * surface.normal.y);
    // One texel of tolerance for the receiver itself on slopes.
    if (wetness > 0 && under_cover(surface.position, skylight.texel)) wetness = 0;
    // Water darkens what soaks it up, and a metal does not (Lagarde, "Water drop 3a", 2013).
    surface.color *= 1 - 0.45 * wetness * (1 - surface.metallic);
    surface.roughness = lerp(surface.roughness, min(surface.roughness, 0.25), wetness);
    if (settings.snow_cover <= 0) return surface;
    float snow = smoothstep(0.0, 0.3, 1.3 * settings.snow_cover - noise2(surface.position.xz * 0.7)) * smoothstep(0.5, 0.8, surface.normal.y) * exposed;
    surface.color = lerp(surface.color, float3(0.78, 0.81, 0.86), snow);
    surface.roughness = lerp(surface.roughness, 0.9, snow);
    surface.metallic *= 1 - snow;
    return surface;
}
