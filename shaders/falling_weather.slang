#include "weather.slang"
#include "sky.slang"
#include "flat_renderer_fog.slang"

[ForceInline] bool is_sheltered(float3 position) {
    int highest = SKY_DIRECTIONS - 1, columns = int(skylight.atlas_cells.x);
    SkyDirection sky_direction = skylight.directions[highest];
    float4 point = float4(position, 1);
    float2 place = float2(dot(sky_direction.x_row, point), dot(sky_direction.y_row, point));
    if (any(place <= 0) || any(place >= 1)) return false;
    float2 uv = (float2(highest % columns, highest / columns) + place) / skylight.atlas_cells;
    uint width, height;
    sky_depth.GetDimensions(width, height);
    return sky_depth[uint2(uv * float2(width, height))] > dot(sky_direction.depth_row, point);
}

struct FallFragment { float4 position : SV_Position; nointerpolation float2 start : START; nointerpolation float2 end : END; nointerpolation float half_width : HALF_WIDTH; nointerpolation float opacity : OPACITY; nointerpolation float3 world : WORLD; };

static const float NEAR_FADE_START = 0.4, NEAR_FADE_END = 1.2;

[shader("vertex")]
FallFragment fall_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    float seed = float(instance_id);
    float3 random = float3(hash21(float2(seed, 1.7)), hash21(float2(seed, 5.3)), hash21(float2(seed, 9.1))), extent = fall.extent.xyz;
    float pace = (14 + floor(5 * hash21(float2(seed, 13.9)))) / PACE_STEPS, angle = random.z * 6.2831853 + fall.seconds * (0.9 + random.x);
    float3 place = random * extent + fall.offset.xyz * pace + fall.flutter * float3(sin(angle), 0, cos(angle * 0.83));
    float3 share = frac((place - view.eye.xyz) / extent) - 0.5, end = view.eye.xyz + share * extent;
    float3 velocity = fall.velocity.xyz;
    if (fall.field[0].w > 0 && fall.streak_seconds > 0) {
        // Keep the integrated prevailing travel. Accumulate the difference
        // along this drop's path since entering the top of the rain box.
        // Sample earlier phases by moving downwind in the current field.
        float2 way = fall.field[0].xy;
        float2 base = way * fall.field[0].z;
        float age = (0.5 - share.y) * extent.y / (-velocity.y * pace);
        const int slices = 4; // # no source: midpoint quadrature budget
        float dt = age / slices;
        float2 drift = 0;
        for (int i = 0; i < slices; i++) {
            float ago = (slices - i - 0.5) * dt;
            float2 point = end.xz + drift + (way * GUST_SPEED - base * fall.velocity.w * pace) * ago;
            drift += (wind_at(fall.field, point) - base) * (dt * fall.velocity.w * pace);
        }
        end.xz += drift;
        velocity.xz = wind_at(fall.field, end.xz) * fall.velocity.w;
    }
    float3 start = end - velocity * (pace * fall.streak_seconds);
    FallFragment out;
    out.world = end;
    out.position = float4(0, 0, -1, 1);
    out.start = out.end = 0;
    out.half_width = out.opacity = 0;
    float start_depth = view_depth(start), end_depth = view_depth(end), depth = min(start_depth, end_depth);
    if (depth < NEAR_FADE_START || is_sheltered(end)) return out;
    float4 start_clip = to_clip(start), end_clip = to_clip(end);
    out.start = (start_clip.xy / start_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    out.end = (end_clip.xy / end_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    float pixel_width = fall.width * pixels_per_meter_at(end_depth);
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

[shader("fragment")]
float4 fall_fs(FallFragment in) : SV_Target {
    float2 delta = in.end - in.start;
    float fraction = saturate(dot(in.position.xy - in.start, delta) / max(dot(delta, delta), 1e-6));
    float coverage = 1 - smoothstep(in.half_width - 0.5, in.half_width + 0.5, distance(in.position.xy, in.start + delta * fraction));
    float3 light = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.4) + sky_colors.sun.rgb * 0.12;
    float opacity = in.opacity * coverage;
    return fogged(float4(tint.rgb * light * opacity, opacity), in.world);
}
