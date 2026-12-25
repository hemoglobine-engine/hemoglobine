// Lifts what lies on a surface toward the eye, so that the two do not flicker.
constant float DEPTH_SCALE = 1.002;

struct StreakV { float4 at [[position]]; float2 start [[flat]]; float2 end [[flat]]; float4 color [[flat]]; float half_width [[flat]]; float softness [[flat]]; };

static inline float2 pixel_of(constant View& v, float4 clip) { return (clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * v.size.xy; }

static inline float soft_cover(float distance, float half_width, float softness, float pixel) {
    return 1 - smoothstep(half_width * (1 - softness) - 0.5 * pixel, half_width + 0.5 * pixel, distance);
}

vertex StreakV streak_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], STREAK_ARGS) {
    const device StreakData& streak = streaks[k];
    float4 a = to_clip(v, streak.start.xyz), b = to_clip(v, streak.end.xyz);
    float nearest = 1.01 * v.back.w;
    if (a.w < nearest) a = mix(a, b, (nearest - a.w) / max(b.w - a.w, 1e-6));
    if (b.w < nearest) b = mix(b, a, (nearest - b.w) / max(a.w - b.w, 1e-6));
    StreakV o;
    o.start = pixel_of(v, a);
    o.end = pixel_of(v, b);
    float2 along = o.end - o.start;
    float len = length(along), room = streak.half_width + 1;
    float2 direction = len > 1e-4 ? along / len : float2(1, 0), side = float2(-direction.y, direction.x);
    bool at_end = (i & 1) != 0;
    float past = (streak.flags & (at_end ? FLAT_END : FLAT_START)) != 0 ? 0.0 : (at_end ? room : -room);
    float2 pixel = (at_end ? o.end : o.start) + direction * past + side * ((i & 2) != 0 ? room : -room);
    float4 clip = at_end ? b : a;
    o.at = float4((pixel.x * v.size.z * 2 - 1) * clip.w, (1 - pixel.y * v.size.w * 2) * clip.w, clip.z * DEPTH_SCALE, clip.w);
    o.color = streak.color;
    o.half_width = streak.half_width;
    o.softness = streak.softness;
    return o;
}

fragment float4 streak_fs(StreakV in [[stage_in]]) {
    float2 along = in.end - in.start;
    float t = saturate(dot(in.at.xy - in.start, along) / max(dot(along, along), 1e-6));
    return in.color * soft_cover(distance(in.at.xy, in.start + along * t), in.half_width, in.softness, 1);
}

struct RingV { float4 at [[position]]; float2 offset; float4 color [[flat]]; float radius [[flat]]; float half_width [[flat]]; float softness [[flat]]; };

vertex RingV ring_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], RING_ARGS) {
    const device RingData& ring = rings[k];
    float reach = ring.center_radius.w + 3 * ring.half_width;
    RingV o;
    o.offset = float2((i & 1) != 0 ? reach : -reach, (i & 2) != 0 ? reach : -reach);
    o.at = to_clip(v, ring.center_radius.xyz + float3(o.offset.x, 0, o.offset.y));
    o.at.z *= DEPTH_SCALE;
    o.color = ring.color;
    o.radius = ring.center_radius.w;
    o.half_width = ring.half_width;
    o.softness = ring.softness;
    return o;
}

fragment float4 ring_fs(RingV in [[stage_in]]) {
    float from_center = length(in.offset);
    return in.color * soft_cover(abs(from_center - in.radius), in.half_width, in.softness, max(fwidth(from_center), 1e-6));
}
