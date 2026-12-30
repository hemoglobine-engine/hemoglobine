#include "flat_renderer_sun.slang"
#include "flat_renderer_mist.slang"
#include "flat_renderer_fog.slang"
#include "screen_trace.slang"
#include "sky_openness.slang"
#include "gerstner_wave.slang"

struct LakeFragment { float4 position : SV_Position; float3 world : WORLD; float depth : DEPTH; float3 flow : FLOW; float4 foam : FOAM; float2 current : CURRENT; float3 still : STILL; float level : LEVEL; };

[shader("vertex")]
LakeFragment lake_vs(uint vertex_id : SV_VulkanVertexID) {
    LakeFragment out;
    out.level = vertices[vertex_id].position.y;
    out.world = vertices[vertex_id].position.xyz;
    out.flow = vertices[vertex_id].flow.xyz;
    out.foam = lake_foams.bodies[uint(vertices[vertex_id].flow.w)];
    out.current = vertices[vertex_id].current;
    out.depth = vertices[vertex_id].position.w;
    out.still = gerstner_move(out.depth, out.world, out.depth);
    out.position = to_clip(out.world);
    return out;
}

[ForceInline] float2 ripple_slope(float2 place, float time, float2 wind, float pixel_size) {
    const float2 directions[5] = { float2(0.8, 0.6), float2(-0.45, 0.893), float2(0.96, -0.28), float2(0.2, -0.98), float2(-0.87, -0.493) };
    float2 slope = 0;
    float frequency = 1.1, amplitude = 0.02 + 0.07 * length(wind);
    for (int i = 0; i < 5; i++) {
        float2 direction = normalize(directions[i] + 1.5 * wind);
        float phase = dot(place, direction) * frequency - time * sqrt(9.81 * frequency) + 3 * noise2(place * 0.35 * frequency + float(i) * 17);
        slope += direction * (cos(phase) * amplitude * (1 - smoothstep(0.8, 2.5, frequency * pixel_size)));
        frequency *= 1.9;
        amplitude *= 0.85;
    }
    return slope;
}

#include "rain_rings.slang"
#include "shore_foam.slang"
#include "flow_map.slang"

// One sample of the generated wave pictures. `how` holds repeats per metre, a shift and the share in the slope. A byte holds 128 + 127 * value, and blue is the height of the normal.
[ForceInline] float2 picture_slope(Texture2D<float4> picture, float2 place, float4 how) {
    float3 tilt = (sample_repeating(picture, place * how.x + how.yz, view.texture_bias).rgb * 255 - 128) / 127;
    return -tilt.rg / max(tilt.b, 1.0 / 127) * how.w;
}

[ForceInline] float2 small_waves(float2 place, float pixel_size, bool has_pictures) {
    float2 slope;
    if (has_pictures) slope = picture_slope(ripple_picture, place, ripples.first) + picture_slope(next_ripple_picture, place, ripples.second);
    else slope = ripple_slope(place, view.time, lake.wind.xy, pixel_size);
    return slope;
}

// The four switches are constants for each call. Clear water reads the copies of the picture, for the view through it and for what it mirrors.
[ForceInline] float4 rippled_lake(LakeFragment in, bool has_pictures, bool has_flow, bool is_clear = false, bool has_mirror = false) {
    float grain = noise2(in.world.xz * 9 + view.time * 0.4);
    float line_share = shore_foam(in.depth, in.foam.w, grain);
    if (in.depth <= 0) discard;
    float3 ray = in.world - view.eye.xyz;
    float distance = length(ray);
    float3 to_eye = view.ortho_span > 0 ? view.back.xyz : -ray / distance;
    float pixel_size = 1 / (pixels_per_meter_at(distance) * max(abs(to_eye.y), 0.05));
    float2 slope = 0;
    if (has_flow) {
        // Each copy moves with the current only inside of its cycle. So the ripples never stretch for longer than that.
        float2 current = current_at(in.world.xz, in.current);
        for (int i = 0; i < 2; i++) if (flow_cycle.shares[i] > 0) slope += flow_cycle.shares[i] * small_waves(in.world.xz - current * flow_cycle.meters[i], pixel_size, has_pictures);
    } else slope = small_waves(in.world.xz, pixel_size, has_pictures);
    slope += rain_ring_slope(in.world.xz, view.time, lake.rain, pixel_size);
    // A pattern fixed in stream coordinates travels around bends.
    // No source for the 1 m/s drift, streak scale, contrast or tint.
    // Beyond an end the closest point is constant. Fade out streaks
    // as the stream coordinate stops changing across the surface.
    float gradient = length(float2(ddx(in.flow.x), ddy(in.flow.x)));
    float current_weight = saturate(gradient / pixel_size);
    float foam = 0;
    if (in.flow.z > 0) {
        float2 current = float2(in.flow.x - view.time, in.flow.y);
        float detail = noise2(current * float2(1.5, 8));
        foam = smoothstep(0.62, 0.9, detail) * 0.4 * current_weight;
        slope += (detail - 0.5) * 0.16 * current_weight;
    }
    float3 normal = gerstner_tilt(normalize(float3(-slope.x, 1, -slope.y)), in.still);
    float facing = saturate(dot(normal, to_eye)), mirror = 0.02 + 0.98 * pow(1 - facing, 5.0);
    float3 reflected = reflect(-to_eye, normal);
    reflected.y = abs(reflected.y);
    float open = sunlight(in.world, float3(0, 1, 0), view_depth(in.world)) * light_under_clouds(in.world);
    float3 sun_light = sky_colors.sun.rgb * open, sky_light = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float cover = 1 - exp(-in.depth / lake.clear_depth);
    float3 light = sky_light + sun_light * saturate(view.sun.y);
    float3 body = to_linear(lerp(lake.shallow_color.rgb, lake.deep_color.rgb, cover)) * light;
    float3 around;
    if (is_clear) around = mirrored_scene(in.world, reflected, has_mirror, in.level);
    else around = sky_to(reflected);
    float3 shine = around * mirror + sun_light * gloss(normal, to_eye, view.sun.xyz, 0.12 + 0.2 * length(lake.wind.xy)) * saturate(dot(normal, view.sun.xyz));
    if (is_clear && optics.sees_through > 0) {
        float path;
        float3 background = through_water(in, refract(-to_eye, normal, 1.0 / 1.333), path);
        return water_over_bed(in, background, path, light, shine, mirror, sky_light, foam * sqrt(cover), line_share);
    }
    float shore = saturate(in.depth / 0.08), opacity = saturate(cover + mirror) * shore;
    float4 color = float4(body * cover * (1 - mirror) * shore + shine * shore, opacity);
    color = lerp(color, float4(sky_light, 1), foam * shore * sqrt(cover));
    color = lerp(color, float4(in.foam.rgb * light, 1), line_share);
    return fogged(float4(misted(in.world, color), color.a), in.world);
}

[shader("fragment")]
float4 lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, false); }

[shader("fragment")]
float4 picture_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, true, false); }

[shader("fragment")]
float4 flow_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, true); }

[shader("fragment")]
float4 flow_picture_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, true, true); }

[shader("fragment")]
float4 clear_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, false, true, false); }

[shader("fragment")]
float4 clear_mirror_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, false, true, true); }

[shader("fragment")]
float4 flow_clear_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, true, true, false); }

[shader("fragment")]
float4 flow_clear_mirror_lake_fs(LakeFragment in) : SV_Target { return rippled_lake(in, false, true, true, true); }

// The same periodic field displaces vertices and gives the fragment its normal. `has_flow` is a constant for each call.
[ForceInline] LakeFragment raised_lake(uint vertex_id, bool has_flow) {
    float4 p = vertices[vertex_id].position;
    float3 world = p.xyz;
    float depth = p.w;
    float3 still = gerstner_move(p.w, world, depth);
    float height = 0;
    if (has_flow) {
        float2 current = current_at(world.xz, vertices[vertex_id].current);
        for (int i = 0; i < 2; i++) if (flow_cycle.shares[i] > 0) height += flow_cycle.shares[i] * sample_tile_base(wave_map, (world.xz - current * flow_cycle.meters[i]) * optics.absorption.w).z;
    } else height = sample_tile_base(wave_map, world.xz * optics.absorption.w).z;
    float displacement = height * smoothstep(0.0, 0.5, p.w);
    world += float3(0, displacement, 0);
    return { to_clip(world), world, depth + displacement, float3(0), lake_foams.bodies[uint(vertices[vertex_id].flow.w)], vertices[vertex_id].current, still, p.y };
}

[shader("vertex")]
LakeFragment wave_lake_vs(uint vertex_id : SV_VulkanVertexID) { return raised_lake(vertex_id, false); }

[shader("vertex")]
LakeFragment flow_wave_lake_vs(uint vertex_id : SV_VulkanVertexID) { return raised_lake(vertex_id, true); }

// Trace to the estimated bed, then use the opaque depth there to shorten the
// underwater path against submerged objects. Reject foreground silhouettes
// and screen edges instead of smearing them into the lake.
[ForceInline] float3 through_water(LakeFragment surface, float3 ray, out float path) {
    float2 here = surface.position.xy * view.size.zw;
    float from_eye = view_depth(surface.world);
    path = surface.depth / max(-ray.y, 0.05);
    float4 projected = to_clip(surface.world + path * ray);
    float2 uv = projected.xy / max(projected.w, 1e-5) * float2(0.5, -0.5) + 0.5;
    float2 edge = min(uv, 1 - uv);
    uv = lerp(here, uv, smoothstep(0.0, 0.04, min(edge.x, edge.y)) * step(0.0, projected.w));
    float stored = bed_depth[min(uint2(uv * view.size.xy), uint2(view.size.xy) - 1)];
    float depth = camera_distance(max(stored, 1e-7));
    if (depth <= from_eye || stored <= 0) {
        uv = here;
        stored = bed_depth[uint2(surface.position.xy)];
        depth = camera_distance(max(stored, 1e-7));
    }
    if (stored > 0) path = min(path, max(0, depth - from_eye) / max(-dot(ray, view.back.xyz), 0.05));
    return sample_linear(bed_color, uv).rgb;
}

// No source for these three: the points along a ray, how deep things go behind what the picture shows, and how bright something is that hides the sky from the water, as a share of the light of the sky.
static const uint MIRROR_STEPS = 24;
static const float MIRROR_THICKNESS = 4.0, HIDDEN_LIGHT = 0.06;
// The mirror counts for water up to this far above or below its height, in meters. It is MIRROR_MARGIN of flat_renderer_mirror.slang, which lights nothing farther away.
static const float MIRROR_FADE = 0.3;

// The picture itself shows most of what still water mirrors. A ray that leaves the picture asks the depth maps of the sky if something stands above the water there, such as the vault over a canal.
// With `has_mirror`, a constant for each call, the models of the mirror stand there too. The mirror has neither ground nor trees, so the picture goes first. `level` is the height of the still water.
[ForceInline] float3 mirrored_scene(float3 position, float3 way, bool has_mirror = false, float level = 0) {
    float3 beyond = sky_to(way);
    if (optics.mirror_distance <= 0) return beyond;
    ScreenHit hit = trace_screen(bed_depth, position, way, optics.mirror_distance, MIRROR_STEPS, MIRROR_THICKNESS);
    // The bilinear tap can straddle a model's edge. Reject it if any of
    // its four pixels is excluded, then use the same fallback as a miss.
    float2 uv = hit.pixel * view.size.zw;
    if (optics.filter_mirror > 0 && hit.share > 0) {
        uint4 flags = uint4(round(gather_alphas(bed_flags, uv) * 255));
        if (any((flags & SURFACE_NO_WATER_MIRROR) != 0)) hit.share = 0;
    }
    float3 shown = hit.share > 0 ? sample_linear(bed_color, uv).rgb : float3(0);
    if (hit.share >= 1) return shown;
    beyond = lerp(HIDDEN_LIGHT * lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6), beyond, sky_seen(sky_depths, position, way));
    if (has_mirror) {
        float fits = saturate(1 - abs(level - optics.mirror_height) / MIRROR_FADE);
        if (fits > 0) beyond = lerp(beyond, mirrored_models(position, way), fits);
    }
    return lerp(beyond, shown, hit.share);
}

// Where the mirror shows a point that lies as far below the water as the thing lies above it. The mirror is upside down.
[ForceInline] float2 place_in_mirror(float3 position) {
    float3 now = place_now(to_clip(position));
    return now.xy / max(now.z, 1e-4) * 0.5 + 0.5;
}

// The mirror holds what a flat surface would show here. Its alpha says how far away that is, so a wave can turn the ray and ask where the turned one ends.
[ForceInline] float3 mirrored_models(float3 position, float3 way) {
    float2 here = place_in_mirror(position);
    float4 flat = sample_linear(mirror_picture, here);
    float far = flat.a > 0.001 ? 1 / flat.a - 1 : 1000;
    float3 end = position + way * far;
    float2 step = place_in_mirror(float3(end.x, 2 * optics.mirror_height - end.y, end.z)) - here;
    step *= min(1, MIRROR_REACH / max(length(step), 1e-6));
    float4 shown = sample_linear(mirror_picture, here + step);
    if (shown.a < 0) shown = flat;
    return shown.a < 0 ? sky_to(way) : shown.rgb;
}

// The light of the water over the light of its bed. The bed has its haze already.
[ForceInline] float4 water_over_bed(LakeFragment in, float3 background, float path, float3 light, float3 shine, float mirror, float3 foam_light, float foam, float line_share) {
    // Beer-Lambert attenuation.
    float density = path / max(lake.clear_depth, 1e-3);
    float3 kept = exp(-max(0, optics.absorption.rgb) * density);
    float3 body = to_linear(lerp(lake.deep_color.rgb, lake.shallow_color.rgb, exp(-density))) * light;
    float shore = smoothstep(0.0, 0.08, in.depth);
    float3 water = lerp(body * (1 - kept) * (1 - mirror) + shine, foam_light, foam);
    float3 transmitted = kept * ((1 - mirror) * (1 - foam));
    // Opaque light already includes atmospheric haze. Add it only to the part
    // that comes from the lake, and preserve premultiplied coverage at shore.
    float weight = 1 - dot(transmitted, float3(1.0 / 3));
    float3 surface = fogged(float4(misted(in.world, float4(water, weight)), weight), in.world).rgb;
    float4 color = float4((surface + background * transmitted) * shore, shore);
    // The line lies on top of the clear edge, where the water itself fades out.
    float3 rim = fogged(float4(misted(in.world, float4(in.foam.rgb * light, 1)), 1), in.world).rgb;
    return lerp(color, float4(rim, 1), line_share);
}

// `has_mirror` and `has_flow` are constants for each call.
[ForceInline] float4 wave_lake(LakeFragment in, bool has_mirror, bool has_flow) {
    float3 to_eye = view.ortho_span > 0 ? view.back.xyz : normalize(view.eye.xyz - in.world);
    float2 uv = in.world.xz * optics.absorption.w;
    float4 wave = 0;
    if (has_flow) {
        float2 current = current_at(in.world.xz, in.current);
        for (int i = 0; i < 2; i++) if (flow_cycle.shares[i] > 0) wave += flow_cycle.shares[i] * sample_repeating(wave_map, uv - current * flow_cycle.meters[i] * optics.absorption.w, view.texture_bias);
    } else wave = sample_repeating(wave_map, uv, view.texture_bias);
    float pixel_size = 1 / (pixels_per_meter_at(distance(in.world, view.eye.xyz)) * max(abs(to_eye.y), 0.05));
    float2 slope = wave.xy * smoothstep(0.0, 0.5, in.depth) + rain_ring_slope(in.world.xz, view.time, lake.rain, pixel_size);
    float3 normal = gerstner_tilt(normalize(float3(-slope.x, 1, -slope.y)), in.still);
    // Snell refraction from air to water and Schlick's Fresnel approximation.
    float3 ray = refract(-to_eye, normal, 1.0 / 1.333);
    float path;
    float3 background = through_water(in, ray, path);
    float mirror = 0.02 + 0.98 * pow(1 - saturate(dot(normal, to_eye)), 5.0);
    float3 reflected = reflect(-to_eye, normal);
    reflected.y = abs(reflected.y);
    float open = sunlight(in.world, float3(0, 1, 0), view_depth(in.world)) * light_under_clouds(in.world);
    float3 sun = sky_colors.sun.rgb * open;
    float3 ambient = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    // Below a roof the water itself gets less light too.
    if (has_mirror || optics.mirror_distance > 0) ambient *= max(sky_seen(sky_depths, in.world, float3(0, 1, 0)), HIDDEN_LIGHT);
    float3 light = ambient + sun * saturate(view.sun.y);
    // No source for the thresholds of the foam on crests or
    // for this shallow-water approximation of focused sunlight at the bed.
    float density = path / max(lake.clear_depth, 1e-3);
    float3 around;
    if (has_mirror) around = mirrored_models(in.world, reflected);
    else around = mirrored_scene(in.world, reflected);
    float3 shine = around * mirror + sun * gloss(normal, to_eye, view.sun.xyz, 0.12 + 0.2 * length(lake.wind.xy)) * saturate(dot(normal, view.sun.xyz));
    float focus = max(0, 1 / max(0.25, 1 + 0.25 * path * wave.w) - 1);
    background *= 1 + focus * optics.caustics * open * saturate(view.sun.y) * exp(-density);
    float crest = smoothstep(0.55, 1.8, -wave.w) * smoothstep(0.02, 0.12, wave.z);
    float bubbles = noise2(in.world.xz * 9 + 2 * slope + view.time * 0.4);
    float line_share = shore_foam(in.depth, in.foam.w, bubbles);
    float foam = saturate(optics.foam * crest * smoothstep(0.18, 0.75, bubbles));
    return water_over_bed(in, background, path, light, shine, mirror, in.foam.rgb * light, foam, line_share);
}

[shader("fragment")]
float4 wave_lake_fs(LakeFragment in) : SV_Target {
    if (in.depth <= 0) discard;
    return wave_lake(in, false, false);
}

[shader("fragment")]
float4 mirror_lake_fs(LakeFragment in) : SV_Target {
    if (in.depth <= 0) discard;
    return wave_lake(in, true, false);
}

[shader("fragment")]
float4 flow_wave_lake_fs(LakeFragment in) : SV_Target {
    if (in.depth <= 0) discard;
    return wave_lake(in, false, true);
}

[shader("fragment")]
float4 flow_mirror_lake_fs(LakeFragment in) : SV_Target {
    if (in.depth <= 0) discard;
    return wave_lake(in, true, true);
}
