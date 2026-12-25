// What the camera sees where nothing stands: the sky, the disc of the sun and the clouds.
#include "flat_renderer_data.slang"
#include "sky.slang"

// The cosines at the outer and the inner edge of the disc.
static const float2 SUN_DISC = float2(0.99985, 0.99992), SUN_DISC_IN_GLASS = float2(0.9995, 0.9999);

// The disc has its true size and place, and the air in front of it. Clouds dim it as `Sky.with_clouds` dims its light.
[ForceInline] float3 sun_in_air(float3 direction) {
    float share = 1 - smoothstep(0.95, 1.05, length(direction - air.sun.xyz) / SUN_RADIUS), height = camera_height(), covered = air.night_light.w;
    if (share <= 0) return 0;
    return air.sun_light.rgb * transmittance_to_top(height, direction.y) * (20 * share * disc_above_horizon(height, direction.y, 0.1 * SUN_RADIUS) * (1 - 0.95 * covered * sqrt(covered)));
}

[ForceInline] float3 sky_with_sun(float3 direction, float2 disc) {
    if (has_air()) return sky_to(direction) + sun_in_air(direction);
    float share = smoothstep(disc.x, disc.y, dot(direction, view.sun.xyz));
    return sky_to(direction) + sky_colors.sun.rgb * 20 * share;
}

static const float CLOUD_HEIGHT = 1400, CLOUD_SIZE = 900, CLOUD_SPEED = 9;

struct Clouds { float amount, threshold, density; };

[ForceInline] bool has_clouds(float3 direction) { return settings.cloud_cover > 0 && direction.y > 0.01; }

[ForceInline] Clouds clouds_at(float3 direction, float pixels_per_meter_at_1m) {
    float2 place = (view.eye.xz + direction.xz * (CLOUD_HEIGHT / direction.y) + float2(view.time * CLOUD_SPEED, 0)) / CLOUD_SIZE;
    float amount = 0, weight = 0.5, detail = 0.5 * CLOUD_SIZE * direction.y * direction.y * pixels_per_meter_at_1m / CLOUD_HEIGHT;
    for (int octave = 0; octave < 5; octave++) {
        amount += weight * lerp(0.5, noise2(place), saturate(detail * exp2(-float(octave)) - 1));
        place = float2(0.8 * place.x - 0.6 * place.y, 0.6 * place.x + 0.8 * place.y) * 2.03;
        weight *= 0.5;
    }
    float threshold = lerp(0.72, 0.12, settings.cloud_cover), density = smoothstep(threshold, threshold + 0.22, amount) * smoothstep(0.01, 0.12, direction.y);
    return { amount, threshold, density };
}

[ForceInline] float3 clouded(float3 direction, float3 sky, float pixels_per_meter_at_1m) {
    if (!has_clouds(direction)) return sky;
    Clouds clouds = clouds_at(direction, pixels_per_meter_at_1m);
    float3 lit = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.25) + sky_colors.sun.rgb * 0.18 * (1.3 - clouds.amount);
    return lerp(sky, lit * lerp(1.0, 0.72, settings.cloud_cover * smoothstep(clouds.threshold, 0.9, clouds.amount)), clouds.density);
}

[ForceInline] float3 sky_behind(float2 pixel) {
    float3 direction = normalize(point_at(pixel, 1) - view.eye.xyz);
    return clouded(direction, sky_with_sun(direction, SUN_DISC), view.pixels_per_meter_at_1m);
}

// The sky as the light from the surroundings takes it, in any direction and in a picture of any size. The disc of the sun is missing, because the sun lights each surface by itself. Who changes the sky changes it here and in `sky_behind`.
[ForceInline] float3 sky_without_sun(float3 direction, float pixels_per_meter_at_1m) { return clouded(direction, sky_to(direction), pixels_per_meter_at_1m); }
