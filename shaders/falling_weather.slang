#include "weather.slang"
#include "rain_depth.slang"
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

[ForceInline] FallFragment streak(uint vertex_id, float3 start, float3 end, float width, float alpha) {
    FallFragment out;
    out.world = end;
    out.position = float4(0, 0, -1, 1);
    out.start = out.end = 0;
    out.half_width = out.opacity = 0;
    if (alpha <= 0) return out;
    float start_depth = view_depth(start), end_depth = view_depth(end), depth = min(start_depth, end_depth);
    if (depth < NEAR_FADE_START) return out;
    float4 start_clip = to_clip(start), end_clip = to_clip(end);
    out.start = (start_clip.xy / start_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    out.end = (end_clip.xy / end_clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    float pixel_width = width * pixels_per_meter_at(end_depth);
    out.half_width = max(0.5 * pixel_width, 0.5);
    out.opacity = fall.tint.a * min(pixel_width, 1.0) * smoothstep(NEAR_FADE_START, NEAR_FADE_END, depth) * alpha;
    float2 delta = out.end - out.start;
    float streak_length = length(delta), margin = out.half_width + 1;
    float2 direction = streak_length > 1e-4 ? delta / streak_length : float2(1, 0), normal = float2(-direction.y, direction.x);
    bool at_end = (vertex_id & 1) != 0;
    float2 pixel = (at_end ? out.end : out.start) + direction * (at_end ? margin : -margin) + normal * ((vertex_id & 2) != 0 ? margin : -margin);
    float4 clip = at_end ? end_clip : start_clip;
    out.position = float4((pixel.x * view.size.z * 2 - 1) * clip.w, (1 - pixel.y * view.size.w * 2) * clip.w, clip.z, clip.w);
    return out;
}

[shader("vertex")]
FallFragment fall_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    float seed = float(instance_id);
    float3 random = float3(hash21(float2(seed, 1.7)), hash21(float2(seed, 5.3)), hash21(float2(seed, 9.1))), extent = fall.extent.xyz;
    float pace = (14 + floor(5 * hash21(float2(seed, 13.9)))) / PACE_STEPS, angle = random.z * 6.2831853 + fall.seconds * (0.9 + random.x);
    float3 place = random * extent + fall.offset.xyz * pace + fall.flutter * float3(sin(angle), 0, cos(angle * 0.83));
    bool rain = fall.center.w > 0 && skylight.rain.w > 0;
    float3 center = rain ? fall.center.xyz : view.eye.xyz;
    float3 share = frac((place - center) / extent) - 0.5, end = center + share * extent;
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
    bool covered = rain ? (under_cover(end, 0) || under_cover(start, 0)) : is_sheltered(end);
    float fade = smoothstep(0.5, 0.38, max(abs(share.x), abs(share.z)));
    return streak(vertex_id, start, end, fall.width, covered ? 0 : fade);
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

// Cross two world-locked stacks. Planes wrap only beyond the outer fade.
// Weight by projected area to avoid edge-on stripes when turning.
struct SheetFragment {
    float4 position : SV_Position;
    float3 world : WORLD;
    nointerpolation float2 axis : AXIS;
};

[shader("vertex")]
SheetFragment sheet_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    const uint planes = 2 * LAYERS + 1;
    float2 axis = instance_id < planes ? float2(1, 0) : float2(0, 1);
    float spacing = skylight.rain.w / (2 * (LAYERS + 1));
    float2 center = fall.center.xz;
    float index = round(dot(center, axis) / spacing) + int(instance_id % planes) - int(LAYERS);
    float reach = spacing * (LAYERS + 0.5);
    SheetFragment out;
    out.axis = axis;
    out.world.xz = axis * (index * spacing) + axis.yx * (center + ((vertex_id & 1) ? reach : -reach));
    out.world.y = fall.center.y + ((vertex_id & 2) ? reach : -reach);
    out.position = to_clip(out.world);
    return out;
}

// Periodic value noise. The advected offset wraps every PACE_STEPS
// boxes, so both ends of that interval must address the same cells.
[ForceInline] float curtain_noise(float2 p, float2 cells, float seed) {
    float2 q = p * cells, cell = floor(q), f = smoothstep(0.0, 1.0, frac(q));
    float2 period = cells * PACE_STEPS;
    float2 a = cell - period * floor(cell / period);
    float2 b = a + 1 - period * floor((a + 1) / period);
    return lerp(lerp(hash21(a + seed), hash21(float2(b.x, a.y) + seed), f.x),
                lerp(hash21(float2(a.x, b.y) + seed), hash21(b + seed), f.x), f.y);
}

[shader("fragment")]
float4 sheet_fs(SheetFragment in) : SV_Target {
    float3 relative = in.world - fall.center.xyz;
    float range = length(relative);
    float spacing = skylight.rain.w / (2 * (LAYERS + 1));
    float fade = smoothstep(0.38 * fall.extent.x, 0.5 * fall.extent.x, range)
               * (1 - smoothstep(LAYERS * spacing, (LAYERS + 0.5) * spacing, range));
    if (fade <= 0) discard;
    // Ease the curtain into the same ground or roof that shelters the rain.
    // A hard depth cut here otherwise draws the plane across the floor.
    float surface_y;
    if (rain_surface(in.world.xz, surface_y)) {
        const float contact_fade = 1.0; // # no source: metres above the exposed surface
        fade *= smoothstep(0.0, contact_fade, in.world.y - surface_y);
        if (fade <= 0) discard;
    }
    float2 axis = in.axis, across = axis.yx;
    float facing = abs(dot(axis, view.ortho_span > 0 ? view.back.xz : relative.xz / range));
    float2 drift = fall.field[0].w > 0 ? wind_at(fall.field, in.world.xz) * fall.velocity.w : fall.velocity.xz;
    float slant = dot(drift, across) / max(-fall.velocity.y, 1e-4);
    float x = dot(in.world.xz - fall.offset.xz, across) + in.world.y * slant;
    float2 uv = float2(x / dot(fall.extent.xz, across), (in.world.y - fall.offset.y) / fall.extent.y);
    float seed = dot(in.world.xz, axis);
    // # no source: cells per box, strand contrast and optical density.
    float broad = curtain_noise(uv, float2(4, 1), seed);
    float fine = curtain_noise(uv, float2(128, 4), seed);
    float opacity = fall.center.w * facing * facing * fade * (0.04 + 0.24 * broad * broad) * (0.5 + fine);
    float grey = dot(sky_colors.horizon.rgb, float3(1.0 / 3.0));
    return fogged(float4(float3(grey * opacity), opacity), in.world);
}

// One incoming drop and a crown of beads per slot. The incident drop
// targets the *next* site while the last crown is still in flight.
[shader("vertex")]
FallFragment splash_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    const float area = 20; // Lagarde, Water drop 2a, metres
    const float duration = 0.25; // # no source: seconds from contact to return
    const float gravity = 9.81; // compendium units, metres/s²
    float slot = float(instance_id / BURST_SIZE);
    uint bead = instance_id % BURST_SIZE;
    float cycles = fall.seconds / duration + hash21(float2(slot, 0));
    float event = floor(cycles) + (bead == 0 ? 1 : 0);
    float phase = frac(cycles);
    float2 key = float2(slot, event);
    float2 seed = float2(hash21(key), hash21(key.yx + 1));
    float2 share = frac(seed - fall.center.xz / area) - 0.5;
    float2 xz = fall.center.xz + area * share;
    float y;
    if (!rain_surface(xz, y)) return streak(vertex_id, 0, 0, 0, 0);
    float3 hit = float3(xz.x, y, xz.y);
    float fade = smoothstep(0.5, 0.38, max(abs(share.x), abs(share.y)));
    if (bead == 0) {
        float3 velocity = fall.velocity.xyz;
        if (fall.field[0].w > 0) velocity.xz = wind_at(fall.field, xz) * fall.velocity.w;
        float3 end = hit - velocity * (duration * (1 - phase));
        float3 start = end - velocity * fall.streak_seconds;
        if (under_cover(end, 0) || under_cover(start, 0)) fade = 0;
        return streak(vertex_id, start, end, fall.width, fade * smoothstep(0, fall.streak_seconds, phase * duration));
    }
    float angle = 6.2831853 * (seed.x + float(bead - 1) / float(BURST_SIZE - 1));
    float t = phase * duration;
    // # no source: radial speed as a fraction of launch speed, bead width
    // and shutter. Shorten the trail at launch so it never starts below the hit.
    float launch = gravity * duration * 0.5;
    float2 radial = float2(cos(angle), sin(angle)) * launch * (0.35 + 0.4 * hash21(key + float(bead)));
    float before = max(0.0, t - fall.streak_seconds * 0.5);
    float3 end = hit + float3(radial.x, launch - gravity * t * 0.5, radial.y) * t;
    float3 start = hit + float3(radial.x, launch - gravity * before * 0.5, radial.y) * before;
    if (under_cover(end, 0)) fade = 0;
    return streak(vertex_id, start, end, fall.width * 2, fade * (1 - smoothstep(0.5, 1.0, phase)));
}
