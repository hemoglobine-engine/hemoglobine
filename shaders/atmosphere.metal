// Reads the tables of the air, which atmosphere_tables.slang fills. Only a sky with `air.data.sun.w` above 0 has them. atmosphere.slang holds the same for the shaders in Slang: change both.
constexpr sampler air_sampler(filter::linear, address::clamp_to_edge);

struct Air { constant AirData& data; texture2d<float> sky_view; texture3d<float> haze_volume; texture2d<float> transmittance_table; texture2d<float> cloud_shadows; texture2d<float> cloud_view; };
#define AIR (Air{ air_data, sky_view, haze_volume, transmittance_table, cloud_shadows, cloud_view })

// Heights and distances are in kilometres. A height counts from the ground, because the radius of the earth leaves no digits for the metres. `cosine` belongs to the angle between a direction and the zenith.
static inline bool has_air(Air air) { return air.data.sun.w > 0; }

// The same as in `Sky.with_clouds` in modules/rendering/skylight/sky.blood.
constant float3 CLOUD_COLOR = float3(0.95, 0.99, 1.08);

static inline float camera_height(constant View& view, constant AirData& air_data) { return clamp(air_data.moon_light.w + view.eye.y / 1000, 0.001, AIR_HEIGHT - 0.001); }

static inline float distance_to_top(float height, float cosine) {
    float along = (GROUND_RADIUS + height) * cosine;
    return max(sqrt(max(along * along + (AIR_HEIGHT - height) * (2 * GROUND_RADIUS + AIR_HEIGHT + height), 0.0)) - along, 0.0);
}

// From a share of a side of a table to its place in the texture, so that 0 and 1 are the middles of the outer texels.
static inline float2 table_place(float2 share, float2 size) { return (0.5 + share * (size - 1)) / size; }

static inline float2 cloud_place(float3 direction) {
    float around = abs(direction.x) + abs(direction.z) < 1e-6 ? 0.5 : atan2(direction.z, direction.x) / 6.2831853 + 0.5;
    return table_place(float2(around, asin(clamp(direction.y, -1.0, 1.0)) / 3.14159265 + 0.5), CLOUD_VIEW_SIZE);
}

static inline float4 clouds_to(constant AirData& air_data, texture2d<float> cloud_view, float3 direction) {
    if (air_data.ground_color.w <= 0) return float4(0, 0, 0, 1);
    return cloud_view.sample(air_sampler, cloud_place(direction), level(0.0));
}

// The share of the light that comes from outside of the air. The places in the table are those of Bruneton and Neyret, "Precomputed Atmospheric Scattering" (2008).
static inline float3 transmittance_to_top(texture2d<float> transmittance_table, float height, float cosine) {
    float to_horizon = sqrt(height * (2 * GROUND_RADIUS + height)), longest = sqrt(AIR_HEIGHT * (2 * GROUND_RADIUS + AIR_HEIGHT)), shortest = AIR_HEIGHT - height;
    float2 share = float2((distance_to_top(height, cosine) - shortest) / max(to_horizon + longest - shortest, 1e-6), to_horizon / longest);
    return transmittance_table.sample(air_sampler, table_place(saturate(share), TRANSMITTANCE_SIZE)).rgb;
}

// The share of the sun or the moon that stands above the horizon. `radius` is that of the disc in radians.
static inline float disc_above_horizon(float height, float cosine, float radius) {
    float sine_down = GROUND_RADIUS / (GROUND_RADIUS + height), cosine_down = -sqrt(height * (2 * GROUND_RADIUS + height)) / (GROUND_RADIUS + height);
    return smoothstep(-sine_down * radius, sine_down * radius, cosine - cosine_down);
}

// The sky above the horizon, without the discs, the stars and the clouds. The rows lie close together at the horizon, as in the table of Hillaire.
static inline float3 clear_sky(texture2d<float> sky_view, float3 direction) {
    float around = abs(direction.x) + abs(direction.z) < 1e-6 ? 0.5 : atan2(direction.z, direction.x) / 6.2831853 + 0.5;
    float up = sqrt(asin(saturate(direction.y)) / 1.5707963);
    return sky_view.sample(air_sampler, table_place(float2(around, up), SKY_VIEW_SIZE)).rgb;
}

// The light that the air adds between the camera and a point, and in the last number the share of the light that comes through.
static inline float4 haze_before(constant View& view, texture3d<float> haze_volume, float3 position) {
    float4 clip = to_clip(view, position);
    float2 share = saturate(float2(0.5, -0.5) * clip.xy / max(clip.w, 1e-6) + 0.5);
    float depth = sqrt(saturate(length(position - view.eye.xyz) / (1000 * HAZE_DEPTH))), first = 0.5 / HAZE_SIZE;
    float4 haze = haze_volume.sample(air_sampler, float3(table_place(share, float2(HAZE_SIZE)), depth));
    // Before the middle of the first layer there is no other layer to go on from.
    return mix(float4(0, 0, 0, 1), haze, saturate(depth * depth / (first * first)));
}
