// What the camera sees where nothing stands: the sky, the disc of the sun and the clouds. flat_renderer_sky.slang holds the same for the shaders in Slang: change both.

// The cosines at the outer and the inner edge of the disc.
constant float2 SUN_DISC = float2(0.99985, 0.99992), SUN_DISC_IN_GLASS = float2(0.9995, 0.9999);

static inline float3 sky_with_sun(constant View& view, constant SkyData& sky_colors, float3 direction, float2 disc) {
    float share = smoothstep(disc.x, disc.y, dot(direction, view.sun.xyz));
    return sky_to(view, sky_colors, direction) + sky_colors.sun.rgb * 20 * share;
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

static inline float3 sky_behind(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, float2 pixel) {
    float3 direction = normalize(point_at(view, pixel, 1) - view.eye.xyz);
    return clouded(view, sky_colors, settings, direction, sky_with_sun(view, sky_colors, direction, SUN_DISC));
}
