// Hillaire (2020). Shared by the sky and haze tables and by the full-sphere
// cloud rays, including those outside the camera's haze volume.
#include "atmosphere.slang"
[[vk::binding(6, 1)]] Texture2D<float4> multiple_scattering : register(t6);

static const float PI = 3.14159265;

struct AirPoint { float3 gases; float dust; float3 lost; };

// What one kilometre of the air at this height throws around, and what it takes out of the light.
[ForceInline] AirPoint air_at(float height) {
    float gases = exp(-height / RAYLEIGH_SCALE_HEIGHT), dust = air.sun_light.w * exp(-height / MIE_SCALE_HEIGHT), ozone = max(1 - abs(height - OZONE_HEIGHT) / OZONE_HALF_WIDTH, 0.0);
    return { RAYLEIGH_SCATTERING * gases, MIE_SCATTERING * dust, RAYLEIGH_SCATTERING * gases + MIE_EXTINCTION * dust + OZONE_ABSORPTION * ozone };
}

// The height after a way through the air.
[ForceInline] float height_after(float height, float cosine, float way) {
    float rise = height * (2 * GROUND_RADIUS + height) + way * (2 * (GROUND_RADIUS + height) * cosine + way);
    return max(rise / (sqrt(GROUND_RADIUS * GROUND_RADIUS + rise) + GROUND_RADIUS), 0.0);
}

// A light above the air, as a way through the air meets it. `strength` is what arrives on a surface that faces it.
struct FarLight { float3 strength; float cosine, along, radius, gases_share, dust_share; };

[ForceInline] FarLight far_light(float3 color, float3 direction, float radius, float3 way) {
    float along = dot(way, direction), g = MIE_FORWARD_SHARE;
    // The gases throw light by the law of Rayleigh, and the dust by that of Cornette and Shanks.
    return { color * PI, direction.y, along, radius, 3 / (16 * PI) * (1 + along * along), 3 / (8 * PI) * (1 - g * g) / (2 + g * g) * (1 + along * along) / pow(1 + g * g - 2 * g * along, 1.5) };
}

// Project onto the radial up vector at the sample, including the change
// in local horizon on long, nearly horizontal rays.
[ForceInline] float local_cosine(FarLight light, float height, float place, float at) {
    return clamp(((GROUND_RADIUS + height) * light.cosine + at * light.along) / (GROUND_RADIUS + place), -1.0, 1.0);
}

[ForceInline] float3 thrown_light(FarLight light, AirPoint point, float height, float place, float at) {
    float cosine = local_cosine(light, height, place, at);
    float3 direct = transmittance_to_top(place, cosine) * disc_above_horizon(place, cosine, light.radius);
    float3 multiple = sample_linear(multiple_scattering, table_place(float2(cosine * 0.5 + 0.5, saturate(place / AIR_HEIGHT)), MULTIPLE_SCATTERING_SIZE)).rgb;
    return light.strength * (direct * (point.gases * light.gases_share + point.dust * light.dust_share) + multiple * (point.gases + point.dust));
}

struct Walk { float3 light, through; };

// `at` is where the light is measured in this step.
[ForceInline] void walk(inout Walk done, FarLight sun, FarLight moon, float height, float cosine, float at, float step) {
    float place = height_after(height, cosine, at);
    AirPoint point = air_at(place);
    float3 kept = exp(-point.lost * step), thrown = thrown_light(sun, point, height, place, at) + thrown_light(moon, point, height, place, at);
    done.light += done.through * thrown * (1 - kept) / point.lost;
    done.through *= kept;
}
