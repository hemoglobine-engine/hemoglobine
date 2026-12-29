#include "camera.slang"
#include "weather.slang"

[ForceInline] float wind_gust(float4 wind, float time, float2 point) { return gust_strength((time - dot(point, wind.xy) / (16 * GUST_SPEED)) * wind.w); }
[ForceInline] float wind_push(float4 wind, float time, float2 point, float gust) {
    return wind.z * (0.45 + 0.3 * noise2(point / 240 - wind.xy * time * 0.35) + 0.75 * gust + 0.18 * sin(time * 4.7 + hash21(floor(point / 9)) * 6.2831853));
}

[ForceInline] float3 grass_sway(float4 wind, float time, float2 root) {
    if (wind.z <= 0) return 0;
    float2 point = root * 16;
    float push = wind_push(wind, time, point, wind_gust(wind, time, point));
    float flutter = sin(time * 6.1 + hash21(floor(point / 6)) * 6.2831853) * 0.12 * wind.z;
    float lean = clamp(push + flutter, -0.4, 1.4) * 0.5;
    return float3(wind.x * lean, -abs(lean) * 0.18, wind.y * lean);
}

[ForceInline] float tree_flexibility(float height) { return min(height * 0.4, 1.5); }
[ForceInline] float3 tree_sway(float4 wind, float time, float2 ground_position, float height, float4 field[3]) {
    if (field[0].w > 0) {
        float bend = tree_flexibility(height);
        float2 flow = wind_at(field, ground_position) / WIND_REFERENCE;
        return float3(flow.x, 0, flow.y) * (3.5 / 16.0 * bend * (0.35 + 0.65 * bend));
    }
    if (wind.z <= 0) return 0;
    float2 point = ground_position * 16;
    float flexibility = tree_flexibility(height), gust = wind_gust(wind, time, point);
    float swing = sin(time * 2.3 + hash21(floor(point)) * 6.2831853) * wind.z * (0.2 + 0.45 * gust);
    return float3(wind.x, 0, wind.y) * ((wind_push(wind, time, point, gust) + swing) * 3.5 / 16.0 * flexibility * (0.35 + 0.65 * flexibility));
}
[ForceInline] float tree_bend(float height_share) { height_share = saturate(height_share); return height_share * (0.35 + 0.65 * height_share); }

[ForceInline] float unpack_unorm16(uint packed) { return float(packed & 65535) / 65535; }
[ForceInline] float2 unpack_tuft_position(uint packed, float4 area) { return area.xy + float2(packed & ((1u << POSITION_BITS) - 1), packed >> POSITION_BITS) / float((1u << POSITION_BITS) - 1) * area.zw; }

[ForceInline] float plant_distance_share(float distance) { return lerp(1.0, THIN_SHARE, smoothstep(THIN_START, THIN_END, distance)) * (1 - smoothstep(THIN_END, PLANT_VIEW_DISTANCE, distance)); }
[ForceInline] float visible_tuft_share(float2 ground_slope, float3 to_eye, float distance, float pixels_per_meter) {
    float3 normal = normalize(float3(-ground_slope.x, 1, -ground_slope.y));
    float slope_share = 1 - (to_eye.y - dot(normal, to_eye)) / max(to_eye.y, 0.35);
    return min(min(slope_share, plant_distance_share(distance)), saturate(pixels_per_meter * pixels_per_meter * abs(to_eye.y) / FULL_TUFT_PIXELS));
}
