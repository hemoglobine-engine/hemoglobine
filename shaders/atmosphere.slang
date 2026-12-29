// Reads the tables of the air, which atmosphere_tables.slang fills. Only a sky with `air.sun.w` above 0 has them.
#include "camera.slang"
#include "samplers.slang"

// Heights and distances are in kilometres. A height counts from the ground, because the radius of the earth leaves no digits for the metres. `cosine` belongs to the angle between a direction and the zenith.
[ForceInline] bool has_air() { return air.sun.w > 0; }

// The same as in `Sky.with_clouds` in modules/rendering/skylight/sky.blood.
static const float3 CLOUD_COLOR = float3(0.95, 0.99, 1.08);

[ForceInline] float camera_height() { return clamp(air.moon_light.w + view.eye.y / 1000, 0.001, AIR_HEIGHT - 0.001); }

[ForceInline] float distance_to_top(float height, float cosine) {
    float along = (GROUND_RADIUS + height) * cosine;
    return max(sqrt(max(along * along + (AIR_HEIGHT - height) * (2 * GROUND_RADIUS + AIR_HEIGHT + height), 0.0)) - along, 0.0);
}

// From a share of a side of a table to its place in the texture, so that 0 and 1 are the middles of the outer texels.
[ForceInline] float2 table_place(float2 share, float2 size) { return (0.5 + share * (size - 1)) / size; }

// Original shape and erosion repeats from clouds.slang (no source).
static const float CLOUD_SHAPE_PERIOD = 8192, CLOUD_ROUGH_SCALE = 1024, WEATHER_PERIOD = 32768;

// A ground observer cannot see the layer by looking down. Spend the
// same texels on the visible hemisphere. Keep both poles from inside.
[ForceInline] float2 cloud_latitudes() {
    float eye = view.eye.y + air.moon_light.w * 1000;
    if (eye < CLOUD_BASE) return float2(0.0, 1.57079633);
    if (eye > CLOUD_BASE + CLOUD_THICKNESS) return float2(-1.57079633, 1.57079633);
    return float2(-1.57079633, 3.14159265);
}

[ForceInline] float2 cloud_place(float3 direction, float rows) {
    float around = abs(direction.x) + abs(direction.z) < 1e-6 ? 0.5 : atan2(direction.z, direction.x) / 6.2831853 + 0.5;
    float2 latitude = cloud_latitudes();
    float up = (asin(clamp(direction.y, -1.0, 1.0)) - latitude.x) / latitude.y;
    return float2(around, clamp(up, 0.5 / rows, 1 - 0.5 / rows));
}

// Reconstruct the fine boundary at the actual shading sample, outside
// history. The detail follows the same wind as density_at. Use the
// lower quarter of the layer as the proxy for visible edges (no source).
[ForceInline] float4 resolved_cloud(float3 direction, float rows, out float opening) {
    float strength = air.cloud_detail.z;
    if (strength <= 0) {
        float4 plain = sample_tile_base(cloud_view, cloud_place(direction, rows));
        opening = plain.a;
        return plain;
    }

    float height = CLOUD_BASE + 0.25 * CLOUD_THICKNESS - (view.eye.y + air.moon_light.w * 1000);
    // Stereographic projection about the zenith. A plane sampled at
    // height / y stretches without bound near the horizon. The local
    // scale here is between height and twice height in every direction.
    float scale = 2 * abs(height) / (1 + abs(direction.y));
    float2 point = view.eye.xz - air.cloud_detail.xy + direction.xz * scale;
    // Advect two scales of angular displacement. Move the integrated
    // radiance and transmission together so thin strands take on the
    // light of their parent billow. No source for scale or amplitude.
    float2 uv = point / CLOUD_ROUGH_SCALE;
    float pixels = view.pixels_per_meter_at_1m / max(scale, 1.0);
    float2 coarse = sample_tile_base(cloud_shape, uv).zw;
    float2 fine = sample_tile_base(cloud_shape, uv * 3 + coarse / 32).zw;
    float samples = (CLOUD_ROUGH_SCALE / 64) * pixels;
    float rough = dot(fine, saturate(samples * float2(2, 1) / 3 - 1));
    float2 curl = float2(coarse.x + coarse.y, fine.x + fine.y) * saturate(samples - 1);
    float3 tangent = normalize(cross(direction, float3(0, 1, 0)) + float3(1e-6, 0, 0));
    float3 displaced = normalize(direction + (tangent * curl.x + cross(tangent, direction) * curl.y) *
        (strength * 0.006 * smoothstep(0.0, 0.22, abs(direction.y))));
    float4 cloud = sample_tile_base(cloud_view, cloud_place(displaced, rows));
    opening = cloud.a;
    // Smoothstep plus erosion, with opacity factored out so there
    // is no division by zero in empty sky. No source for erosion gain.
    float opacity = 1 - cloud.a;
    float gain = max(0.0, 1 + strength * cloud.a * (1.2 * rough + 1.5 * opacity - 0.75));
    float edge = min(opacity * gain, 1.0);
    return float4(cloud.rgb * min(gain, 1 / max(opacity, 1e-6)), 1 - edge);
}

// RGB is the light of the clouds and alpha is the share of the sky behind them that reaches the eye.
[ForceInline] float4 lower_clouds(float3 direction, out float opening) {
    opening = 1;
    if (air.ground_color.w <= 0) {
        // Low uses the painted layer's scale, thresholds and horizon fade (flat_renderer_sky.slang).
        // Keep the noise fixed in world space. The discs and stars use the same transmission.
        float cover = air.night_light.w;
        if (cover <= 0 || direction.y <= 0.01) return float4(0, 0, 0, 1);
        float2 place = (view.eye.xz + direction.xz * (1400 / direction.y)) / 900;
        float amount = lerp(noise2(place), noise2(place * 2.03), 1.0 / 3.0); // first two octave weights, normalized
        float threshold = lerp(0.72, 0.12, cover);
        float density = smoothstep(threshold, threshold + 0.22, amount) * smoothstep(0.01, 0.12, direction.y);
        return float4(0, 0, 0, 1 - density);
    }
    // Near the horizon one angular row can span kilometres of the flat
    // layer. The broadest noise has four cells per repeat. Project one
    // cell at the layer entrance and fade below two angular samples.
    // Apply this after detail so the fade itself never grows wisps.
    float2 latitude = cloud_latitudes();
    if ((latitude.x == 0 && direction.y <= 0) || (latitude.x + latitude.y == 0 && direction.y >= 0)) return float4(0, 0, 0, 1);
    uint w, rows;
    cloud_view.GetDimensions(w, rows);
    float4 cloud = resolved_cloud(direction, float(rows), opening);
    float height = view.eye.y + air.moon_light.w * 1000;
    float gap = max(CLOUD_BASE - height, height - (CLOUD_BASE + CLOUD_THICKNESS));
    if (gap <= 0) return cloud;
    float angle = (CLOUD_SHAPE_PERIOD / 4) * direction.y * direction.y / gap;
    float resolved = smoothstep(0.0, 2 * latitude.y / rows, angle);
    // Fade across the final part of the finite march as well. Even at
    // high angular resolution a long flat layer ends before the horizon.
    resolved *= 1 - smoothstep(0.5, 1.0, gap / (abs(direction.y) * 1000 * HAZE_DEPTH));
    opening = lerp(1.0, opening, resolved);
    return lerp(float4(0, 0, 0, 1), cloud, resolved);
}

// Schneider and Vos (2015), slides 73 and 86–88. Sample a single thin
// sheet behind the resolved volume, outside its erosion and motion history.
struct Cirrus { float km, opacity; };

[ForceInline] Cirrus cirrus_to(float3 direction, float opening) {
    // Lose contrast through a foreground bank. Use transmission before
    // edge erosion so tiny holes don't turn into points of direct light.
    float strength = air.cloud_detail.w * smoothstep(0.0, 1.0, opening);
    float height = camera_height();
    if (strength <= 0 || direction.y <= 0 || height >= CIRRUS_KM) return { 0, 0 };

    // Positive root for the intersection with the shell, rationalized
    // to keep precision overhead. The radial cosine sets the footprint.
    float along = (GROUND_RADIUS + height) * direction.y;
    float rise = (CIRRUS_KM - height) * (2 * GROUND_RADIUS + CIRRUS_KM + height);
    float radial = sqrt(along * along + rise);
    float km = rise / (radial + along);
    float metres = km * 1000;
    float footprint = metres * (GROUND_RADIUS + CIRRUS_KM) / (radial * view.pixels_per_meter_at_1m);

    // Stretch along the prevailing X wind. Bend whole banks with the
    // smooth weather channel, then curl the ends on a shorter scale.
    // No source for the aspect ratio, shear, bend, density or peak opacity.
    const float stretch = 8;
    float cell = WEATHER_PERIOD / (16 * stretch); // weather octaves 16, 32, 64
    float samples = cell / max(footprint, 1.0);
    if (samples <= 1) return { km, 0 };
    float2 uv = (view.eye.xz - air.cloud_detail.xy + direction.xz * metres) / WEATHER_PERIOD;
    float4 weather = sample_tile_base(cloud_shape, uv);
    float4 curl = sample_tile_base(cloud_shape, uv * 4);
    float bend = weather.y + (weather.z + weather.w) / 16 + (curl.z + curl.w) / 32;
    float2 streak = float2(uv.x + uv.y, uv.y * stretch + bend);
    float4 bands = sample_tile_base(cloud_shape, streak);
    // Break long fibres into tufts with a second, less elongated field.
    // Fade each octave as its cells approach the size of a pixel.
    float4 tufts = sample_tile_base(cloud_shape, streak * float2(4, 2) + curl.zw / 16);
    float bank = smoothstep(0.35, 0.85, bands.x) * smoothstep(0.25, 0.65, weather.x);
    float fibres = bands.z * saturate(samples / 2 - 1) + bands.w * saturate(samples / 4 - 1);
    float fine = tufts.z * saturate(samples / 4 - 1) + tufts.w * saturate(samples / 8 - 1);
    float density = bank * saturate(0.3 + fibres) * saturate(0.65 + fine + curl.x - 0.5);
    float opacity = 0.6 * strength * sqrt(air.night_light.w) * density;
    return { km, opacity * saturate(samples - 1) };
}

// The discs and stars pass through both layers.
[ForceInline] float cloud_transmission(float3 direction) {
    float opening;
    float through = lower_clouds(direction, opening).a;
    return through * (1 - cirrus_to(direction, opening).opacity);
}

// The share of the light that comes from outside of the air. The places in the table are those of Bruneton and Neyret, "Precomputed Atmospheric Scattering" (2008).
[ForceInline] float3 transmittance_to_top(float height, float cosine) {
    float to_horizon = sqrt(height * (2 * GROUND_RADIUS + height)), longest = sqrt(AIR_HEIGHT * (2 * GROUND_RADIUS + AIR_HEIGHT)), shortest = AIR_HEIGHT - height;
    float2 share = float2((distance_to_top(height, cosine) - shortest) / max(to_horizon + longest - shortest, 1e-6), to_horizon / longest);
    return sample_linear(transmittance_table, table_place(saturate(share), TRANSMITTANCE_SIZE)).rgb;
}

// The share of the sun or the moon that stands above the horizon. `radius` is that of the disc in radians.
[ForceInline] float disc_above_horizon(float height, float cosine, float radius) {
    float sine_down = GROUND_RADIUS / (GROUND_RADIUS + height), cosine_down = -sqrt(height * (2 * GROUND_RADIUS + height)) / (GROUND_RADIUS + height);
    return smoothstep(-sine_down * radius, sine_down * radius, cosine - cosine_down);
}

// The sky above the horizon, without the discs, the stars and the clouds. The rows lie close together at the horizon, as in the table of Hillaire.
[ForceInline] float3 clear_sky(float3 direction) {
    float around = abs(direction.x) + abs(direction.z) < 1e-6 ? 0.5 : atan2(direction.z, direction.x) / 6.2831853 + 0.5;
    float up = sqrt(asin(saturate(direction.y)) / 1.5707963);
    return sample_linear(sky_view, table_place(float2(around, up), SKY_VIEW_SIZE)).rgb;
}

// The light that the air adds between the camera and a point, and in the last number the share of the light that comes through.
[ForceInline] float4 haze_before(float3 position) {
    float4 clip = to_clip(position);
    float2 share = saturate(float2(0.5, -0.5) * clip.xy / max(clip.w, 1e-6) + 0.5);
    float depth = sqrt(saturate(length(position - view.eye.xyz) / (1000 * HAZE_DEPTH))), first = 0.5 / HAZE_SIZE;
    float4 haze = sample_volume(haze_volume, float3(table_place(share, float2(HAZE_SIZE)), depth));
    // Before the middle of the first layer there is no other layer to go on from.
    return lerp(float4(0, 0, 0, 1), haze, saturate(depth * depth / (first * first)));
}
