#include "flat_renderer_lighting.metal"

struct FallFragment { float4 position [[position]]; float2 start [[flat]]; float2 end [[flat]]; float half_width [[flat]]; float opacity [[flat]]; float3 world [[flat]]; };

constant float NEAR_FADE_START = 0.4, NEAR_FADE_END = 1.2;

vertex FallFragment fall_vs(uint vertex_id [[vertex_id]], uint instance_id [[instance_id]], constant View& view [[buffer(VIEW_SLOT)]], FALL_ARGS, SKY_SHELTER_ARGS) {
    float seed = float(instance_id);
    float3 random = float3(hash21(float2(seed, 1.7)), hash21(float2(seed, 5.3)), hash21(float2(seed, 9.1))), extent = fall.extent.xyz;
    float pace = (14 + floor(5 * hash21(float2(seed, 13.9)))) / PACE_STEPS, angle = random.z * 6.2831853 + fall.seconds * (0.9 + random.x);
    float3 place = random * extent + fall.offset.xyz * pace + fall.flutter * float3(sin(angle), 0, cos(angle * 0.83));
    float3 share = fract((place - view.eye.xyz) / extent) - 0.5, end = view.eye.xyz + share * extent, start = end - fall.velocity.xyz * (pace * fall.streak_seconds);
    FallFragment out;
    out.world = end;
    out.position = float4(0, 0, -1, 1);
    out.start = out.end = 0;
    out.half_width = out.opacity = 0;
    float start_depth = view_depth(view, start), end_depth = view_depth(view, end), depth = min(start_depth, end_depth);
    if (depth < NEAR_FADE_START || is_sheltered(skylight, sky_depth, end)) return out;
    float4 start_clip = to_clip(view, start), end_clip = to_clip(view, end);
    out.start = (start_clip.xy / start_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    out.end = (end_clip.xy / end_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    float pixel_width = fall.width * pixels_per_meter_at(view, end_depth);
    out.half_width = max(0.5 * pixel_width, 0.5);
    out.opacity = fall.tint.a * min(pixel_width, 1.0) * smoothstep(NEAR_FADE_START, NEAR_FADE_END, depth) * smoothstep(0.5, 0.38, max(abs(share.x), abs(share.z)));
    float2 delta = out.end - out.start;
    float streak_length = length(delta), margin = out.half_width + 1;
    float2 direction = streak_length > 1e-4 ? delta / streak_length : float2(1, 0), normal = float2(-direction.y, direction.x);
    bool at_end = (vertex_id & 1) != 0;
    float2 pixel = (at_end ? out.end : out.start) + direction * (at_end ? margin : -margin) + normal * ((vertex_id & 2) != 0 ? margin : -margin);
    float4 clip = at_end ? end_clip : start_clip;
    out.position = float4((pixel.x * view.size.z * 2 - 1) * clip.w, (1 - pixel.y * view.size.w * 2) * clip.w, clip.z, clip.w);
    return out;
}

fragment float4 fall_fs(FallFragment in [[stage_in]], constant View& view [[buffer(VIEW_SLOT)]], SKY_ARGS, SETTINGS_ARGS, FOG_ARGS, constant float4& tint [[buffer(3)]]) {
    float2 delta = in.end - in.start;
    float fraction = saturate(dot(in.position.xy - in.start, delta) / max(dot(delta, delta), 1e-6));
    float coverage = 1 - smoothstep(in.half_width - 0.5, in.half_width + 0.5, distance(in.position.xy, in.start + delta * fraction));
    float3 light = mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.4) + sky_colors.sun.rgb * 0.12;
    float opacity = in.opacity * coverage;
    return fogged(float4(tint.rgb * light * opacity, opacity), fog, fog_levels, in.world);
}
