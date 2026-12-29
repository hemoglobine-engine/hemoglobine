// Fills the tables of the air: Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique" (2020). `Atmosphere.record` runs these functions in their order.
#include "atmosphere_walk.slang"

// Each function has one output. On Metal a storage texture takes the first number that is free, in the order of these two rows.
[[vk::binding(0, 1)]] [format("rgba16f")] WTexture2D<float4> table_output : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture3D<float4> volume_output : register(u1);
// The four colours of `SkyData`: the light that casts the shadows, the zenith, the horizon and the ground.
[[vk::binding(1, 0)]] RWStructuredBuffer<float4> measured_colors : register(u1);

static const float3 BRIGHTNESS = float3(0.2126, 0.7152, 0.0722);

[shader("compute")]
[numthreads(8, 8, 1)]
void transmittance_cs(uint2 cell : SV_DispatchThreadID) {
    float2 share = float2(cell) / (TRANSMITTANCE_SIZE - 1);
    float longest = sqrt(AIR_HEIGHT * (2 * GROUND_RADIUS + AIR_HEIGHT)), to_horizon = longest * share.y;
    float height = to_horizon * to_horizon / (sqrt(GROUND_RADIUS * GROUND_RADIUS + to_horizon * to_horizon) + GROUND_RADIUS), shortest = AIR_HEIGHT - height;
    float way = lerp(shortest, to_horizon + longest, share.x);
    float cosine = way < 1e-4 ? 1.0 : clamp((shortest * (2 * GROUND_RADIUS + AIR_HEIGHT + height) - way * way) / (2 * (GROUND_RADIUS + height) * way), -1.0, 1.0);
    float3 lost = 0;
    for (int i = 0; i < TRANSMITTANCE_STEPS; i++) lost += air_at(height_after(height, cosine, way * (i + 0.5) / TRANSMITTANCE_STEPS)).lost;
    table_output.Store(cell, float4(exp(-lost * way / TRANSMITTANCE_STEPS), 1));
}

static const int WAYS = 8, MULTIPLE_SCATTERING_STEPS = 20;

// All light that the air has thrown around twice or more often, for a light with the strength 1. It counts as equal from each side. The ground gives nothing back, as in the program of Hillaire.
[shader("compute")]
[numthreads(8, 8, 1)]
void multiple_scattering_cs(uint2 cell : SV_DispatchThreadID) {
    float2 share = float2(cell) / (MULTIPLE_SCATTERING_SIZE - 1);
    float light_cosine = share.x * 2 - 1, height = clamp(share.y * AIR_HEIGHT, 0.01, AIR_HEIGHT - 0.01), light_sine = sqrt(max(1 - light_cosine * light_cosine, 0.0));
    float3 light = 0, returned = 0;
    for (int i = 0; i < WAYS * WAYS; i++) {
        float cosine = 1 - 2 * (i / WAYS + 0.5) / WAYS, along_light = sqrt(1 - cosine * cosine) * cos(2 * PI * (i % WAYS + 0.5) / WAYS) * light_sine + cosine * light_cosine;
        float down = (GROUND_RADIUS + height) * cosine, below = down * down - height * (2 * GROUND_RADIUS + height);
        float way = down < 0 && below >= 0 ? height * (2 * GROUND_RADIUS + height) / (sqrt(below) - down) : distance_to_top(height, cosine);
        float step = way / MULTIPLE_SCATTERING_STEPS;
        float3 through = 1;
        for (int k = 0; k < MULTIPLE_SCATTERING_STEPS; k++) {
            float at = (k + 0.5) * step, place = height_after(height, cosine, at);
            float place_cosine = clamp(((GROUND_RADIUS + height) * light_cosine + at * along_light) / (GROUND_RADIUS + place), -1.0, 1.0);
            AirPoint point = air_at(place);
            float3 kept = exp(-point.lost * step), thrown = through * (point.gases + point.dust) * (1 - kept) / point.lost;
            light += thrown * transmittance_to_top(place, place_cosine) * disc_above_horizon(place, place_cosine, SUN_RADIUS) / (4 * PI);
            returned += thrown;
            through *= kept;
        }
    }
    table_output.Store(cell, float4(light / (WAYS * WAYS) / (1 - returned / (WAYS * WAYS)), 1));
}

static const int SKY_VIEW_STEPS = 30;

[shader("compute")]
[numthreads(8, 8, 1)]
void sky_view_cs(uint2 cell : SV_DispatchThreadID) {
    float2 share = float2(cell) / (SKY_VIEW_SIZE - 1);
    float around = (share.x - 0.5) * 2 * PI, up = share.y * share.y * PI / 2;
    float3 direction = float3(cos(around) * cos(up), sin(up), sin(around) * cos(up));
    float height = camera_height(), way = distance_to_top(height, direction.y);
    FarLight sun = far_light(air.sun_light.rgb, air.sun.xyz, SUN_RADIUS, direction), moon = far_light(air.moon_light.rgb, air.moon.xyz, air.moon.w, direction);
    Walk done = { float3(0), float3(1) };
    // The steps grow with the distance, and the light is measured at 0.3 of each, as in the program of Hillaire.
    for (int i = 0; i < SKY_VIEW_STEPS; i++) {
        float first = float(i) / SKY_VIEW_STEPS, last = float(i + 1) / SKY_VIEW_STEPS, step = (last * last - first * first) * way;
        walk(done, sun, moon, height, direction.y, first * first * way + 0.3 * step, step);
    }
    table_output.Store(cell, float4(done.light + air.night_light.rgb, 1));
}

groupshared float3 group_light[256];

// Finds the two colours of the sky whose mix by height comes nearest to the whole sky, and then covers them with clouds. They give a flat ground as much light as the sky does.
// The mix is that of `sky_to` in sky.slang, and the clouds are those of `Sky.with_clouds` in modules/rendering/skylight/sky.blood.
[shader("compute")]
[numthreads(16, 16, 1)]
void sky_colors_cs(uint2 cell : SV_DispatchThreadID, uint index : SV_GroupIndex) {
    float up = (cell.y + 0.5) / 16, flat = sqrt(1 - up * up);
    float3 light = 0;
    for (int i = 0; i < 4; i++) {
        float around = 2 * PI * (cell.x * 4 + i + 0.5) / 64;
        light += clear_sky(float3(cos(around) * flat, up, sin(around) * flat)) / 4;
    }
    group_light[index] = light;
    GroupMemoryBarrierWithGroupSync();
    if (index > 0) return;
    float weight = 0, share_sum = 0, square_sum = 0;
    float3 light_sum = 0, shared_sum = 0;
    for (int i = 0; i < 256; i++) {
        float height = (i / 16 + 0.5) / 16, share = 1 - pow(1 - height, 2.6);
        weight += height;
        share_sum += height * share;
        square_sum += height * share * share;
        light_sum += height * group_light[i];
        shared_sum += height * share * group_light[i];
    }
    float3 rise = (shared_sum * weight - light_sum * share_sum) / (square_sum * weight - share_sum * share_sum), horizon = (light_sum - rise * share_sum) / weight, zenith = max(horizon + rise, 0.0);
    horizon = max(horizon, 0.0);
    float covered = 0.92 * air.night_light.w, cloud_light = dot(lerp(zenith, horizon, 0.5), BRIGHTNESS) + air.ground_light.w;
    measured_colors[0] = float4(air.ground_light.rgb, 0);
    measured_colors[1] = float4(lerp(zenith, CLOUD_COLOR * cloud_light * 0.8, covered), covered);
    measured_colors[2] = float4(lerp(horizon, CLOUD_COLOR * cloud_light, covered), cloud_light);
    measured_colors[3] = float4(air.ground_color.rgb, 0);
    // Cosine-weighted clear hemisphere (irradiance / pi). Keep it outside
    // SkyData so clouds never light themselves with the overcast fit.
    measured_colors[4] = float4(light_sum / weight, 0);
}

static const int STEPS_PER_LAYER = 2;

// The program of Hillaire walks to each cell anew, with two steps for each layer before it. One walk through all layers takes the same steps.
[shader("compute")]
[numthreads(8, 8, 1)]
void haze_cs(uint2 cell : SV_DispatchThreadID) {
    float3 direction = view.ortho_span > 0 ? -view.back.xyz : normalize(point_at(float2(cell) / (HAZE_SIZE - 1) * view.size.xy, 1) - view.eye.xyz);
    float height = camera_height(), done_way = 0;
    FarLight sun = far_light(air.sun_light.rgb, air.sun.xyz, SUN_RADIUS, direction), moon = far_light(air.moon_light.rgb, air.moon.xyz, air.moon.w, direction);
    float3 clouds = CLOUD_COLOR * measured_colors[2].w;
    float covered = measured_colors[1].w;
    Walk done = { float3(0), float3(1) };
    for (int layer = 0; layer < HAZE_SIZE; layer++) {
        float share = (layer + 0.5) / HAZE_SIZE, end = share * share * HAZE_DEPTH, step = (end - done_way) / STEPS_PER_LAYER;
        for (int i = 0; i < STEPS_PER_LAYER; i++) walk(done, sun, moon, height, direction.y, done_way + (i + 0.5) * step, step);
        done_way = end;
        float kept = dot(done.through, float3(1.0 / 3));
        float3 light = done.light + air.night_light.rgb * (1 - done.through);
        volume_output.Store(uint3(cell, layer), float4(lerp(light, clouds * (1 - kept), covered), kept));
    }
}
