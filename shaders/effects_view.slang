#include "camera.slang"
static const float Z_FIGHTING_DEPTH_SCALE = 1.002;

struct StreakFragment { float4 position : SV_Position; nointerpolation float2 start : START; nointerpolation float2 end : END; nointerpolation float4 color : COLOR; nointerpolation float half_width : HALF_WIDTH; nointerpolation float softness : SOFTNESS; };

[ForceInline] float2 clip_to_pixel(float4 clip) { return (clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy; }

[ForceInline] float soft_coverage(float distance, float half_width, float softness, float pixel) {
    return 1 - smoothstep(half_width * (1 - softness) - 0.5 * pixel, half_width + 0.5 * pixel, distance);
}

[shader("vertex")]
StreakFragment streak_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    StreakData streak = streaks[instance_id];
    float4 start_clip = to_clip(streak.start.xyz), end_clip = to_clip(streak.end.xyz);
    float near_limit = 1.01 * view.near_distance;
    if (start_clip.w < near_limit) start_clip = lerp(start_clip, end_clip, (near_limit - start_clip.w) / max(end_clip.w - start_clip.w, 1e-6));
    if (end_clip.w < near_limit) end_clip = lerp(end_clip, start_clip, (near_limit - end_clip.w) / max(start_clip.w - end_clip.w, 1e-6));
    StreakFragment out;
    out.start = clip_to_pixel(start_clip);
    out.end = clip_to_pixel(end_clip);
    float2 delta = out.end - out.start;
    float streak_length = length(delta), margin = streak.half_width + 1;
    float2 direction = streak_length > 1e-4 ? delta / streak_length : float2(1, 0), normal = float2(-direction.y, direction.x);
    bool at_end = (vertex_id & 1) != 0;
    float overhang = (streak.flags & (at_end ? FLAT_END : FLAT_START)) != 0 ? 0.0 : (at_end ? margin : -margin);
    float2 pixel = (at_end ? out.end : out.start) + direction * overhang + normal * ((vertex_id & 2) != 0 ? margin : -margin);
    float4 clip = at_end ? end_clip : start_clip;
    out.position = float4((pixel.x * view.size.z * 2 - 1) * clip.w, (1 - pixel.y * view.size.w * 2) * clip.w, clip.z * Z_FIGHTING_DEPTH_SCALE, clip.w);
    out.color = streak.color;
    out.half_width = streak.half_width;
    out.softness = streak.softness;
    return out;
}

[shader("fragment")]
float4 streak_fs(StreakFragment in) : SV_Target {
    float2 delta = in.end - in.start;
    float fraction = saturate(dot(in.position.xy - in.start, delta) / max(dot(delta, delta), 1e-6));
    return in.color * soft_coverage(distance(in.position.xy, in.start + delta * fraction), in.half_width, in.softness, 1);
}

struct RingFragment { float4 position : SV_Position; float2 offset : OFFSET; nointerpolation float4 color : COLOR; nointerpolation float radius : RADIUS; nointerpolation float half_width : HALF_WIDTH; nointerpolation float softness : SOFTNESS; };

[shader("vertex")]
RingFragment ring_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    RingData ring = rings[instance_id];
    float extent = ring.center_radius.w + 3 * ring.half_width;
    RingFragment out;
    out.offset = float2((vertex_id & 1) != 0 ? extent : -extent, (vertex_id & 2) != 0 ? extent : -extent);
    out.position = to_clip(ring.center_radius.xyz + float3(out.offset.x, 0, out.offset.y));
    out.position.z *= Z_FIGHTING_DEPTH_SCALE;
    out.color = ring.color;
    out.radius = ring.center_radius.w;
    out.half_width = ring.half_width;
    out.softness = ring.softness;
    return out;
}

[shader("fragment")]
float4 ring_fs(RingFragment in) : SV_Target {
    float from_center = length(in.offset);
    return in.color * soft_coverage(abs(from_center - in.radius), in.half_width, in.softness, max(fwidth(from_center), 1e-6));
}
