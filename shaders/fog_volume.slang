// Camera-aligned volume, after Wronski (2014) and Hillaire (2015).
// One work item lights each froxel. One per column integrates the results.
#include "fog_medium.slang"
#include "air_noise.slang"
#include "cloud_shadow.slang"
#include "shadows.slang"
#include "lighting.slang"
#include "surroundings.slang"
#include "probe_light.slang"

[ForceInline] float layer_depth(float layer) {
    return fog_grid.range.x * exp2(layer * fog_grid.range.z / fog_grid.layers);
}

// Henyey and Greenstein (1941). The incoming and outgoing ray directions
// are both reversed, leaving their dot product unchanged.
[ForceInline] float fog_phase(float cosine) {
    float g = fog_grid.medium.w;
    float d = 1 + g * g - 2 * g * clamp(cosine, -1.0, 1.0);
    return (1 - g * g) / (12.56637061 * d * sqrt(d));
}

[ForceInline] float fog_sunlight(float3 position, float depth) {
    float light = 0, rest = 1;
    for (int i = 0; i < CASCADE_COUNT; i++) {
        if (depth >= sun.far_distances[i]) continue;
        ShadowPoint point = shadow_point(i, position, view.sun.xyz);
        if (any(point.place.xy <= 0) || any(point.place.xy >= 1)) continue;
        float share = 1 - smoothstep(sun.blend_starts[i], sun.far_distances[i], depth);
        light += rest * share * open_share(point, float2(0));
        rest *= 1 - share;
        if (rest <= 0) break;
    }
    return lerp(1, light + rest, view.shadow_strength) * light_under_clouds(position);
}

[ForceInline] float3 fog_lamps(float2 uv, float depth, float3 position, float3 ray) {
    if (lamps.count < 1) return 0;
    uint cluster = lamp_cluster(uv, depth), end = lamp_lists[cluster + 1];
    float3 result = 0;
    for (uint i = lamp_lists[cluster]; i < end; i++) {
        LightData lamp = lamp_rows[lamp_lists[i]];
        if (!receives_lamp(lamp, false)) continue;
        float3 delta = position - lamp.position_range.xyz;
        float distance = length(delta);
        if (distance >= lamp.position_range.w) continue;
        float attenuation = lamp_attenuation(lamp, delta, distance);
        if (attenuation <= 0) continue;
        if (lamp.shadow_position.w > 0) attenuation *= lamp_open(lamp, position);
        float angle = -dot(delta, ray) / max(distance, 1e-4);
        if (lamp.panel.w != 0) {
            Panel p = emitting_face(lamp, -delta);
            result += lamp.color.rgb * (lamps.night * attenuation * fog_phase(angle) * panel_solid_angle(p) / p.area);
        } else result += lamp.color.rgb * (lamps.night * attenuation * fog_phase(angle) / max(distance * distance + lamp.color.w, 1e-4));
    }
    return result;
}

// Turn the noise lattice away from the ground plane. These orthogonal
// rows give a 60 degree turn about the unit cube diagonal.
[ForceInline] float3 fog_turn(float3 p) {
    return (2 * p + 2 * p.zxy - p.yzx) / 3;
}

// Sample upstream. The gust deforms only its neighbourhood, with the
// same radial falloff as weather.WindField.pulse. The layer stays in place.
[ForceInline] float fog_wisps(float3 point, float span) {
    float4 drift = fog_grid.drift;
    float3 gust = fog_grid.gust.xyz;
    if (gust.z > 0) {
        float radius = length(point.xz - gust.xy);
        point.xz -= drift.zw * (1 - smoothstep(0, gust.z, radius));
    }
    point.xz -= drift.xy;
    // Bend the wisps before adding smaller curls. Rotate successive
    // octaves so that lattice faces cannot stack into straight stripes.
    // No source for compression, warp, octave weights or contrast curve.
    float size = fog_grid.variation.y;
    float width = span / size;
    float3 p = point * float3(1, 3, 1) / size;
    float roll = air_noise(fog_turn(0.65 * p));
    p.y += 0.7 * roll;
    float3 q = fog_turn(p);
    float shape = air_noise(q);
    // Low-pass each octave as the slice thickness approaches its period.
    if (width < 0.5) {
        q = fog_turn(float3(q.x, -q.z, q.y) * 2);
        shape += 0.55 * air_noise(q) * (1 - smoothstep(0.5, 1, 2 * width));
        if (width < 0.25) {
            q = fog_turn(float3(q.y, q.x, -q.z) * 2);
            shape += 0.3 * air_noise(q) * (1 - smoothstep(0.5, 1, 4 * width));
        }
    }
    float t = smoothstep(-0.65, 0.75, shape);
    float contrast = fog_grid.variation.x * (1 - smoothstep(0.5, 1, width));
    return lerp(1, 0.08 + 2.85 * t * t, contrast);
}

// Extinction adds in overlapping volumes. RGB is the scattering coefficient.
[ForceInline] float4 fog_medium_at(float3 point, float depth) {
    float density = fog_grid.medium.x * exp(-max(point.y - fog_grid.medium.y, 0) / fog_grid.medium.z);
    float4 medium = float4(fog_grid.albedo_phase.rgb, 1) * density;
    for (uint i = 0; i < fog_grid.regions; i++) {
        float4 center = fog_regions.center_density[i];
        float4 size = fog_regions.radii_feather[i];
        float3 offset = point - center.xyz;
        // Reject distant cells with the bounding sphere before rotating.
        if (dot(offset, offset) > dot(size.xyz, size.xyz)) continue;
        float4 q = fog_regions.inverse_turn[i];
        // Vector part of q * (offset, 0) * conjugate(q), for a unit quaternion.
        float3 local = offset + 2 * cross(q.xyz, cross(q.xyz, offset) + q.w * offset);
        float3 margin = size.xyz - abs(local);
        float edge = min(min(margin.x, margin.y), margin.z);
        if (edge < 0) continue;
        float4 color = fog_regions.color_shape[i];
        if (color.w > 0) {
            // Similar inner ellipsoids, with feather measured on the shortest axis.
            edge = (1 - length(local / size.xyz)) * min(min(size.x, size.y), size.z);
            if (edge < 0) continue;
        }
        float share = size.w > 0 ? smoothstep(0, size.w, edge) : 1;
        medium += float4(color.rgb, 1) * (center.w * share);
    }
    // Scale extinction and scattering together, preserving the albedo
    // and the feathered boundaries even where several volumes overlap.
    if (medium.w > 0) {
        float4 v = fog_grid.variation;
        if (v.x > 0) {
            float span = depth * (exp2(fog_grid.range.z / fog_grid.layers) - 1);
            if (span < v.y) medium *= fog_wisps(point, span);
        }
        // No source for the one-metre transition or fourfold maximum.
        if (v.z > 0) medium *= 1 + 3 * v.z * smoothstep(0, 1, v.w - point.y);
    }
    return medium;
}

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_light_cs(uint3 cell : SV_DispatchThreadID) {
    if (any(cell >= uint3(fog_grid.columns, fog_grid.rows, fog_grid.layers))) return;
    // No source for the jitter sequence. A still picture samples the centre.
    float3 offset = frac(0.5 + fog_grid.albedo_phase.w * float3(0.75487767, 0.56984029, 0.61803399));
    float2 uv = (float2(cell.xy) + offset.xy) / float2(fog_grid.columns, fog_grid.rows);
    float depth = layer_depth(cell.z + offset.z);
    float3 point = point_at(uv * view.size.xy + view.jitter, view.near_distance / depth);
    float4 medium = fog_medium_at(point, depth);
    float4 field = 0;
    if (medium.w > 0) {
        float3 ray = normalize(point - view.eye.xyz);
        float3 sunlight = sky_colors.sun.rgb * (fog_sunlight(point, depth) * fog_phase(dot(ray, view.sun.xyz)));
        float3 ambient = 0.5 * (light_onto(float3(0, 1, 0)) + light_onto(float3(0, -1, 0)));
        ambient += probe_indirect(point, -ray);
        float3 lit = sunlight + ambient + fog_lamps(uv, depth, point, ray);
        field = float4((medium.rgb / medium.w) * lit, medium.w);
        if (fog_grid.range.w > 0) {
            float3 last = place_before(point);
            if (last.z > fog_grid.range.x && last.z < fog_grid.range.y && all(abs(last.xy) < last.z)) {
                float2 xy = (last.xy / last.z) * float2(0.5, -0.5) + 0.5;
                float4 history = sample_volume(fog_previous, float3(xy, fog_coordinate(last.z)));
                // A change of density or a sudden light change weakens history.
                float density_change = abs(field.w - history.w) / max(field.w, 1e-5);
                float light_change = length(field.rgb - history.rgb) / max(length(field.rgb) + length(history.rgb), 1e-4);
                float keep = fog_grid.range.w * saturate(1 - density_change - light_change);
                field = lerp(field, history, keep);
            }
        }
    }
    fog_output.Store(cell, clamp(field, 0, 65504));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void fog_integrate_cs(uint3 id : SV_DispatchThreadID) {
    if (id.x >= fog_grid.columns || id.y >= fog_grid.rows) return;
    float2 pixel = (float2(id.xy) + 0.5) * view.size.xy / float2(fog_grid.columns, fog_grid.rows);
    float ray_scale = length(point_at(pixel + view.jitter, view.near_distance) - view.eye.xyz);
    float4 result = float4(0, 0, 0, 1);
    fog_output.Store(uint3(id.xy, 0), result);
    float near = fog_grid.range.x;
    for (uint i = 0; i < fog_grid.layers; i++) {
        float far = layer_depth(i + 1);
        float4 field = fog_current[uint3(id.xy, i)];
        // Analytic transmittance across a homogeneous slice, including the
        // extra distance along rays away from the optical axis.
        float through = exp(-field.a * (far - near) * ray_scale);
        result.rgb += field.rgb * (result.a * (1 - through));
        result.a *= through;
        fog_output.Store(uint3(id.xy, i + 1), result);
        near = far;
    }
}
