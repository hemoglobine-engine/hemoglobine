// What the weather does to a surface. flat_renderer_weather.slang holds the same for the shaders in Slang: change both.
static inline SurfacePoint weathered(constant RenderSettings& settings, SurfacePoint surface, float open_sky) {
    float exposed = smoothstep(0.3, 0.8, open_sky), wetness = settings.wetness * exposed * saturate(0.4 + 0.6 * surface.normal.y);
    surface.color *= 1 - 0.45 * wetness;
    surface.roughness = mix(surface.roughness, min(surface.roughness, 0.25), wetness);
    if (settings.snow_cover <= 0) return surface;
    float snow = smoothstep(0.0, 0.3, 1.3 * settings.snow_cover - noise2(surface.position.xz * 0.7)) * smoothstep(0.5, 0.8, surface.normal.y) * exposed;
    surface.color = mix(surface.color, float3(0.78, 0.81, 0.86), snow);
    surface.roughness = mix(surface.roughness, 0.9, snow);
    return surface;
}
