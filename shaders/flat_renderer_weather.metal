static inline SurfacePoint weathered(constant RenderSettings& settings, SurfacePoint surface, float open_sky) {
    float exposed = smoothstep(0.3, 0.8, open_sky), wetness = settings.wetness * exposed * saturate(0.4 + 0.6 * surface.n.y);
    surface.color *= 1 - 0.45 * wetness;
    surface.rough = mix(surface.rough, min(surface.rough, 0.25), wetness);
    if (settings.snow_cover <= 0) return surface;
    float snow = smoothstep(0.0, 0.3, 1.3 * settings.snow_cover - noise2(surface.p.xz * 0.7)) * smoothstep(0.5, 0.8, surface.n.y) * exposed;
    surface.color = mix(surface.color, float3(0.78, 0.81, 0.86), snow);
    surface.rough = mix(surface.rough, 0.9, snow);
    return surface;
}

constant float CLOUD_HEIGHT = 1400, CLOUD_SIZE = 900, CLOUD_SPEED = 9;

static inline float3 clouded(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, float3 direction, float3 sky) {
    if (settings.cloud_cover <= 0 || direction.y <= 0.01) return sky;
    float2 place = (view.eye.xz + direction.xz * (CLOUD_HEIGHT / direction.y) + float2(view.time * CLOUD_SPEED, 0)) / CLOUD_SIZE;
    float amount = 0, weight = 0.5, detail = 0.5 * CLOUD_SIZE * direction.y * direction.y * view.pixels_per_meter_at_1m / CLOUD_HEIGHT;
    for (int octave = 0; octave < 5; octave++) {
        amount += weight * mix(0.5, noise2(place), saturate(detail * exp2(-float(octave)) - 1));
        place = float2(0.8 * place.x - 0.6 * place.y, 0.6 * place.x + 0.8 * place.y) * 2.03;
        weight *= 0.5;
    }
    float threshold = mix(0.72, 0.12, settings.cloud_cover), density = smoothstep(threshold, threshold + 0.22, amount) * smoothstep(0.01, 0.12, direction.y);
    float3 lit = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.25) + sky_colors.sun.rgb * 0.18 * (1.3 - amount);
    return mix(sky, lit * mix(1.0, 0.72, settings.cloud_cover * smoothstep(threshold, 0.9, amount)), density);
}
