// Fills the tables of the air: Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique" (2020). `Atmosphere.record` runs these functions in their order. atmosphere_tables.slang holds the same, and serves where there is slangc or its text in the cache: change both.

constant float PI = 3.14159265;
constant float3 BRIGHTNESS = float3(0.2126, 0.7152, 0.0722);

struct AirPoint { float3 gases; float dust; float3 lost; };

// What one kilometre of the air at this height throws around, and what it takes out of the light.
static inline AirPoint air_at(constant AirData& air_data, float height) {
    float gases = exp(-height / RAYLEIGH_SCALE_HEIGHT), dust = air_data.sun_light.w * exp(-height / MIE_SCALE_HEIGHT), ozone = max(1 - abs(height - OZONE_HEIGHT) / OZONE_HALF_WIDTH, 0.0);
    return { RAYLEIGH_SCATTERING * gases, MIE_SCATTERING * dust, RAYLEIGH_SCATTERING * gases + MIE_EXTINCTION * dust + OZONE_ABSORPTION * ozone };
}

// The height after a way through the air.
static inline float height_after(float height, float cosine, float way) {
    float rise = height * (2 * GROUND_RADIUS + height) + way * (2 * (GROUND_RADIUS + height) * cosine + way);
    return max(rise / (sqrt(GROUND_RADIUS * GROUND_RADIUS + rise) + GROUND_RADIUS), 0.0);
}

kernel void transmittance_cs(uint2 cell [[thread_position_in_grid]], constant AirData& air_data [[buffer(25)]], texture2d<float, access::write> table_output [[texture(0)]]) {
    float2 share = float2(cell) / (TRANSMITTANCE_SIZE - 1);
    float longest = sqrt(AIR_HEIGHT * (2 * GROUND_RADIUS + AIR_HEIGHT)), to_horizon = longest * share.y;
    float height = to_horizon * to_horizon / (sqrt(GROUND_RADIUS * GROUND_RADIUS + to_horizon * to_horizon) + GROUND_RADIUS), shortest = AIR_HEIGHT - height;
    float way = mix(shortest, to_horizon + longest, share.x);
    float cosine = way < 1e-4 ? 1.0 : clamp((shortest * (2 * GROUND_RADIUS + AIR_HEIGHT + height) - way * way) / (2 * (GROUND_RADIUS + height) * way), -1.0, 1.0);
    float3 lost = 0;
    for (int i = 0; i < TRANSMITTANCE_STEPS; i++) lost += air_at(air_data, height_after(height, cosine, way * (i + 0.5) / TRANSMITTANCE_STEPS)).lost;
    table_output.write(float4(exp(-lost * way / TRANSMITTANCE_STEPS), 1), cell);
}

constant int WAYS = 8, MULTIPLE_SCATTERING_STEPS = 20;

// All light that the air has thrown around twice or more often, for a light with the strength 1. It counts as equal from each side. The ground gives nothing back, as in the program of Hillaire.
kernel void multiple_scattering_cs(uint2 cell [[thread_position_in_grid]], constant AirData& air_data [[buffer(25)]], texture2d<float, access::write> table_output [[texture(0)]], texture2d<float> transmittance_table [[texture(50)]]) {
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
            AirPoint point = air_at(air_data, place);
            float3 kept = exp(-point.lost * step), thrown = through * (point.gases + point.dust) * (1 - kept) / point.lost;
            light += thrown * transmittance_to_top(transmittance_table, place, place_cosine) * disc_above_horizon(place, place_cosine, SUN_RADIUS) / (4 * PI);
            returned += thrown;
            through *= kept;
        }
    }
    table_output.write(float4(light / (WAYS * WAYS) / (1 - returned / (WAYS * WAYS)), 1), cell);
}

// A light above the air, as a way through the air meets it. `strength` is what arrives on a surface that faces it.
struct FarLight { float3 strength; float cosine, along, radius, gases_share, dust_share; };

static inline FarLight far_light(float3 color, float3 direction, float radius, float3 way) {
    float along = dot(way, direction), g = MIE_FORWARD_SHARE;
    // The gases throw light by the law of Rayleigh, and the dust by that of Cornette and Shanks.
    return { color * PI, direction.y, along, radius, 3 / (16 * PI) * (1 + along * along), 3 / (8 * PI) * (1 - g * g) / (2 + g * g) * (1 + along * along) / pow(1 + g * g - 2 * g * along, 1.5) };
}

static inline float3 thrown_light(texture2d<float> transmittance_table, texture2d<float> multiple_scattering, FarLight light, AirPoint point, float height, float place, float at) {
    float cosine = clamp(((GROUND_RADIUS + height) * light.cosine + at * light.along) / (GROUND_RADIUS + place), -1.0, 1.0);
    float3 direct = transmittance_to_top(transmittance_table, place, cosine) * disc_above_horizon(place, cosine, light.radius);
    float3 multiple = multiple_scattering.sample(air_sampler, table_place(float2(cosine * 0.5 + 0.5, saturate(place / AIR_HEIGHT)), MULTIPLE_SCATTERING_SIZE)).rgb;
    return light.strength * (direct * (point.gases * light.gases_share + point.dust * light.dust_share) + multiple * (point.gases + point.dust));
}

struct Walk { float3 light, through; };

// `at` is where the light is measured in this step.
static inline void walk(thread Walk& done, constant AirData& air_data, texture2d<float> transmittance_table, texture2d<float> multiple_scattering, FarLight sun, FarLight moon, float height, float cosine, float at, float step) {
    float place = height_after(height, cosine, at);
    AirPoint point = air_at(air_data, place);
    float3 kept = exp(-point.lost * step), thrown = thrown_light(transmittance_table, multiple_scattering, sun, point, height, place, at) + thrown_light(transmittance_table, multiple_scattering, moon, point, height, place, at);
    done.light += done.through * thrown * (1 - kept) / point.lost;
    done.through *= kept;
}

constant int SKY_VIEW_STEPS = 30;

kernel void sky_view_cs(uint2 cell [[thread_position_in_grid]], constant View& view [[buffer(0)]], constant AirData& air_data [[buffer(25)]], texture2d<float, access::write> table_output [[texture(0)]], texture2d<float> multiple_scattering [[texture(2)]], texture2d<float> transmittance_table [[texture(50)]]) {
    float2 share = float2(cell) / (SKY_VIEW_SIZE - 1);
    float around = (share.x - 0.5) * 2 * PI, up = share.y * share.y * PI / 2;
    float3 direction = float3(cos(around) * cos(up), sin(up), sin(around) * cos(up));
    float height = camera_height(view, air_data), way = distance_to_top(height, direction.y);
    FarLight sun = far_light(air_data.sun_light.rgb, air_data.sun.xyz, SUN_RADIUS, direction), moon = far_light(air_data.moon_light.rgb, air_data.moon.xyz, air_data.moon.w, direction);
    Walk done = { float3(0), float3(1) };
    // The steps grow with the distance, and the light is measured at 0.3 of each, as in the program of Hillaire.
    for (int i = 0; i < SKY_VIEW_STEPS; i++) {
        float first = float(i) / SKY_VIEW_STEPS, last = float(i + 1) / SKY_VIEW_STEPS, step = (last * last - first * first) * way;
        walk(done, air_data, transmittance_table, multiple_scattering, sun, moon, height, direction.y, first * first * way + 0.3 * step, step);
    }
    table_output.write(float4(done.light + air_data.night_light.rgb, 1), cell);
}

// Finds the two colours of the sky whose mix by height comes nearest to the whole sky, and then covers them with clouds. They give a flat ground as much light as the sky does.
// The mix is that of `sky_to` in sky.metal, and the clouds are those of `Sky.with_clouds` in modules/rendering/skylight/sky.blood.
kernel void sky_colors_cs(uint2 cell [[thread_position_in_grid]], uint index [[thread_index_in_threadgroup]], constant AirData& air_data [[buffer(25)]], device float4* measured_colors [[buffer(1)]], texture2d<float> sky_view [[texture(48)]]) {
    float up = (cell.y + 0.5) / 16, flat = sqrt(1 - up * up);
    float3 light = 0;
    for (int i = 0; i < 4; i++) {
        float around = 2 * PI * (cell.x * 4 + i + 0.5) / 64;
        light += clear_sky(sky_view, float3(cos(around) * flat, up, sin(around) * flat)) / 4;
    }
    threadgroup float3 group_light[256];
    group_light[index] = light;
    threadgroup_barrier(mem_flags::mem_threadgroup);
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
    float covered = 0.92 * air_data.night_light.w, cloud_light = dot(mix(zenith, horizon, 0.5), BRIGHTNESS) + air_data.ground_light.w;
    measured_colors[0] = float4(air_data.ground_light.rgb, 0);
    measured_colors[1] = float4(mix(zenith, CLOUD_COLOR * cloud_light * 0.8, covered), covered);
    measured_colors[2] = float4(mix(horizon, CLOUD_COLOR * cloud_light, covered), cloud_light);
    measured_colors[3] = float4(air_data.ground_color.rgb, 0);
}

constant int STEPS_PER_LAYER = 2;

// The program of Hillaire walks to each cell anew, with two steps for each layer before it. One walk through all layers takes the same steps.
kernel void haze_cs(uint2 cell [[thread_position_in_grid]], constant View& view [[buffer(0)]], constant AirData& air_data [[buffer(25)]], const device float4* measured_colors [[buffer(1)]], texture3d<float, access::write> volume_output [[texture(1)]], texture2d<float> multiple_scattering [[texture(2)]], texture2d<float> transmittance_table [[texture(50)]]) {
    float3 direction = normalize(point_at(view, float2(cell) / (HAZE_SIZE - 1) * view.size.xy, 1) - view.eye.xyz);
    float height = camera_height(view, air_data), done_way = 0;
    FarLight sun = far_light(air_data.sun_light.rgb, air_data.sun.xyz, SUN_RADIUS, direction), moon = far_light(air_data.moon_light.rgb, air_data.moon.xyz, air_data.moon.w, direction);
    float3 clouds = CLOUD_COLOR * measured_colors[2].w;
    float covered = measured_colors[1].w;
    Walk done = { float3(0), float3(1) };
    for (int layer = 0; layer < HAZE_SIZE; layer++) {
        float share = (layer + 0.5) / HAZE_SIZE, end = share * share * HAZE_DEPTH, step = (end - done_way) / STEPS_PER_LAYER;
        for (int i = 0; i < STEPS_PER_LAYER; i++) walk(done, air_data, transmittance_table, multiple_scattering, sun, moon, height, direction.y, done_way + (i + 0.5) * step, step);
        done_way = end;
        float kept = dot(done.through, float3(1.0 / 3));
        float3 light = done.light + air_data.night_light.rgb * (1 - done.through);
        volume_output.write(float4(mix(light, clouds * (1 - kept), covered), kept), uint3(cell, layer));
    }
}
