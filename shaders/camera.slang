// camera.metal holds the same for the shaders in Metal: change both.
[ForceInline] float4 to_clip(float3 position) { return view.clip[0] * position.x + view.clip[1] * position.y + view.clip[2] * position.z + view.clip[3]; }

[ForceInline] float camera_distance(float depth) {
    return view.ortho_span > 0 ? view.near_distance + (1 - depth) * view.ortho_span : view.near_distance / depth;
}

[ForceInline] float3 point_at(float2 pixel, float depth) {
    float distance = camera_distance(depth);
    float scale = view.ortho_span > 0 ? 1 : distance;
    pixel -= view.jitter;
    float2 ndc = float2(pixel.x * view.size.z * 2 - 1, 1 - pixel.y * view.size.w * 2);
    return view.eye.xyz + view.right.xyz * (ndc.x * scale / view.projection_scale.x) + view.up.xyz * (ndc.y * scale / view.projection_scale.y) - view.back.xyz * distance;
}

// Where a point stands in the picture, for `screen_motion`. The jitter is no movement of the point, so it is taken out.
[ForceInline] float3 place_now(float4 clip) { return float3(clip.xy - float2(2, -2) * view.jitter * view.size.zw * clip.w, clip.w); }
// `last_position` is where the point was in the world in the last frame.
[ForceInline] float3 place_before(float3 last_position) { return (view.last_clip[0] * last_position.x + view.last_clip[1] * last_position.y + view.last_clip[2] * last_position.z + view.last_clip[3]).xyw; }
// The way from the last frame to this one, to the right and down, where 1 is the whole width or height of the picture.
[ForceInline] float2 screen_motion(float3 now, float3 before) {
    // The point was behind the camera. This puts its old place outside of the picture.
    if (before.z <= 0) return 2;
    return (now.xy / now.z - before.xy / before.z) * float2(0.5, -0.5);
}

[ForceInline] float view_depth(float3 position) { return dot(view.eye.xyz - position, view.back.xyz); }
[ForceInline] float pixels_per_meter_at(float distance) { return view.ortho_span > 0 ? view.pixels_per_meter_at_1m : view.pixels_per_meter_at_1m / max(distance, 1e-4); }

#include "color_space.slang"

[ForceInline] float hash21(float2 point) {
    float3 hash = frac(point.xyx * 0.1031);
    hash += dot(hash, hash.yzx + 33.33);
    return frac((hash.x + hash.y) * hash.z);
}
[ForceInline] float noise2(float2 point) {
    float2 cell = floor(point), fraction = point - cell;
    fraction = fraction * fraction * (3.0 - 2.0 * fraction);
    return lerp(lerp(hash21(cell), hash21(cell + float2(1, 0)), fraction.x), lerp(hash21(cell + float2(0, 1)), hash21(cell + float2(1, 1)), fraction.x), fraction.y);
}
