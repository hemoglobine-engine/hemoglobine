// What the camera sees where nothing stands: the sky, the disc of the sun and the clouds. flat_renderer_sky.slang holds the same for the shaders in Slang: change both.

// The cosines at the outer and the inner edge of the disc.
constant float2 SUN_DISC = float2(0.99985, 0.99992), SUN_DISC_IN_GLASS = float2(0.9995, 0.9999);

// The disc has its true size and place. Only its light that gets through the air and clouds reaches the eye.
static inline float3 sun_in_air(constant View& view, Air air, float3 direction) {
    float share = 1 - smoothstep(0.95, 1.05, length(direction - air.data.sun.xyz) / SUN_RADIUS), height = camera_height(view, air.data);
    if (share <= 0) return 0;
    return air.data.sun_light.rgb * transmittance_to_top(air.transmittance_table, height, direction.y) * (20 * share * disc_above_horizon(height, direction.y, 0.1 * SUN_RADIUS) * clouds_to(air.data, air.cloud_view, direction).a);
}

static inline float3 sky_with_sun(constant View& view, constant SkyData& sky_colors, Air air, float3 direction, float2 disc) {
    if (has_air(air)) return sky_to(view, sky_colors, air, direction) + sun_in_air(view, air, direction);
    float share = smoothstep(disc.x, disc.y, dot(direction, view.sun.xyz));
    return sky_to(view, sky_colors, air, direction) + sky_colors.sun.rgb * 20 * share;
}

constant float CLOUD_HEIGHT = 1400, CLOUD_SIZE = 900, CLOUD_SPEED = 9;

struct Clouds { float amount, threshold, density; };

static inline bool has_clouds(constant RenderSettings& settings, float3 direction) { return settings.cloud_cover > 0 && direction.y > 0.01; }

static inline Clouds clouds_at(constant View& view, constant RenderSettings& settings, float3 direction) {
    float2 place = (view.eye.xz + direction.xz * (CLOUD_HEIGHT / direction.y) + float2(view.time * CLOUD_SPEED, 0)) / CLOUD_SIZE;
    float amount = 0, weight = 0.5, detail = 0.5 * CLOUD_SIZE * direction.y * direction.y * view.pixels_per_meter_at_1m / CLOUD_HEIGHT;
    for (int octave = 0; octave < 5; octave++) {
        amount += weight * mix(0.5, noise2(place), saturate(detail * exp2(-float(octave)) - 1));
        place = float2(0.8 * place.x - 0.6 * place.y, 0.6 * place.x + 0.8 * place.y) * 2.03;
        weight *= 0.5;
    }
    float threshold = mix(0.72, 0.12, settings.cloud_cover), density = smoothstep(threshold, threshold + 0.22, amount) * smoothstep(0.01, 0.12, direction.y);
    return { amount, threshold, density };
}

static inline float3 clouded(constant View& view, constant SkyData& sky_colors, constant RenderSettings& settings, float3 direction, float3 sky) {
    if (!has_clouds(settings, direction)) return sky;
    Clouds clouds = clouds_at(view, settings, direction);
    float3 lit = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.25) + sky_colors.sun.rgb * 0.18 * (1.3 - clouds.amount);
    return mix(sky, lit * mix(1.0, 0.72, settings.cloud_cover * smoothstep(clouds.threshold, 0.9, clouds.amount)), clouds.density);
}

static inline float3 sky_behind(constant View& view, constant SkyData& sky_colors, Air air, constant RenderSettings& settings, float2 pixel) {
    float3 direction = normalize(point_at(view, pixel, 1) - view.eye.xyz);
    float3 sky = sky_with_sun(view, sky_colors, air, direction, SUN_DISC);
    if (has_air(air)) return sky;
    return clouded(view, sky_colors, settings, direction, sky);
}
