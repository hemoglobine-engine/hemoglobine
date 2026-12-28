#include "camera.slang"
#include "samplers.slang"

struct ShimmerFragment {
    float4 position : SV_Position;
    float3 world : WORLD;
    float2 place : PLACE;
    nointerpolation float2 extent : EXTENT;
    nointerpolation float4 heat : HEAT;
    nointerpolation float4 rises : RISES;
    nointerpolation float refractivity : REFRACTIVITY;
};

[shader("vertex")]
ShimmerFragment shimmer_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    ShimmerData column = columns[instance_id];
    float across = (vertex_id & 1) != 0 ? 1 : -1, along = (vertex_id & 2) != 0 ? 1 : 0;
    float3 axis = float3(column.lean.x, column.base.w, column.lean.z);
    float3 on_axis = column.base.xyz + axis * along;
    float3 side = normalize(cross(axis, view.eye.xyz - on_axis));
    ShimmerFragment out;
    out.world = on_axis + side * (across * column.lean.w);
    out.position = to_clip(out.world);
    out.place = float2(across, along);
    out.extent = float2(column.base.w, column.lean.w);
    out.heat = column.heat;
    out.rises = column.rises;
    out.refractivity = column.optics.x;
    return out;
}

// The temperature rise on the axis follows Table 1 of McCaffrey, NBSIR 79-1910 (1979). The index of air minus 1 follows p/T.
// The rule for the angle, the difference of the index times the root of the count of swirls on the chord: no source
[shader("fragment")]
float4 shimmer_fs(ShimmerFragment in) : SV_Target {
    float height = in.place.y * in.extent.x;
    float scaled = max(height, 1e-3) / in.heat.x;
    float rise = scaled < FLAME_END ? in.rises.x : scaled < PLUME_START ? in.rises.y / scaled : in.rises.z * pow(scaled, -5.0 / 3.0);
    float bend = in.refractivity * rise / (in.rises.w + rise);
    float chord = 2 * in.extent.y * sqrt(saturate(1 - in.place.x * in.place.x));
    float angle = in.heat.w * bend * sqrt(chord / in.heat.z);
    float2 cell = float2(in.place.x * in.extent.y, height - in.heat.y * view.time) / in.heat.z;
    float2 way = 2 * float2(noise2(cell), noise2(cell + 37.2)) - 1; // the shift 37.2: no source
    float2 here = in.position.xy * view.size.zw;
    float2 shifted = saturate(here + way * angle * 0.5 * view.projection_scale.xy);
    float stored = behind_depth[min(uint2(shifted * view.size.xy), uint2(view.size.xy) - 1)];
    if (stored > 0 && view.near_distance / stored < view_depth(in.world)) shifted = here;
    return float4(sample_linear(behind_color, shifted).rgb, 1);
}

// A flame occupies a wind-sheared cylinder in world space. Project its bounds
// once per vertex. In the fragment shader stop at the opaque depth, including
// when the camera looks down the column or crosses inside the volume.
struct FlameFragment {
    float4 position : SV_Position;
    nointerpolation float4 source : SOURCE;
    nointerpolation float4 slope : SLOPE;
    nointerpolation float4 color : COLOR;
    nointerpolation float4 flow : FLOW;
    nointerpolation float4 pulse : PULSE;
};

static const float PLUME_RADIUS = 1.75; // extent in burner radii, no source
static const float PLUME_HEIGHT = 1.65; // includes the intermittent tips, no source

[shader("vertex")]
FlameFragment flame_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    FlameData flame = burners[instance_id];
    float2 lo = 1, hi = -1;
    [unroll] for (int i = 0; i < 8; i++) {
        float3 corner = flame.source.xyz + flame.slope.xyz * ((i & 4) ? PLUME_HEIGHT * flame.source.w : 0);
        corner.xz += float2((i & 1) ? 1 : -1, (i & 2) ? 1 : -1) * (flame.slope.w * PLUME_RADIUS);
        float4 clip = to_clip(corner);
        float2 ndc = clip.xy / max(clip.w, view.near_distance);
        lo = min(lo, ndc);
        hi = max(hi, ndc);
    }
    FlameFragment out;
    out.position = float4((vertex_id & 1) ? hi.x : lo.x, (vertex_id & 2) ? hi.y : lo.y, 1, 1);
    out.source = flame.source;
    out.slope = flame.slope;
    out.color = flame.color;
    out.flow = flame.flow;
    out.pulse = flame.pulse;
    return out;
}

// The two coordinates of this field twist different sections of a plume.
// All views sample the same rising folds. Noise is continuous across cells.
[ForceInline] float2 fire_flow(float3 p) {
    return 2 * float2(noise2(p.xy + p.z * float2(0.5, -0.25)),
                      noise2(p.zy - p.x * float2(0.5, 0.25) + 37.2)) - 1; // no source
}

#include "flat_renderer_fog.slang"
#include "flat_renderer_mist.slang"

// Return signed distance inside the burning gas, in burner radii. The same
// wave that drives emission travels from the fuel bed to the tip in one lifetime.
[ForceInline] float burning_gas(float3 p, float4 flow, float4 pulse) {
    float height = p.y;
    float age = sqrt(height);
    float phase = pulse.x - pulse.y * age;
    float travel = height - flow.x;
    float3 cell = float3(p.x, travel, p.z) * flow.yzy;
    cell.xz += flow.w;
    float2 drift = fire_flow(cell);
    // The whole updraft rolls with the puff, strongest at the loose end.
    float2 roll = float2(sin(phase + flow.w), cos(phase - flow.w));
    float2 q = p.xz - (0.68 * drift + 0.45 * roll) * (min(height, 1.0) * pulse.w); // no source
    // Stretch the fine eddies vertically. Warp the sample coordinates
    // before the next octave to bend and fork the ridges.
    float3 fold = float3(q.x, travel, q.y) * flow.yzy;
    fold.xz += flow.w + drift * 0.23; // no source
    float2 billow = fire_flow(fold * float3(3, 1.15, 3)); // no source
    fold.xz += billow * 0.09; // no source
    float2 fray = fire_flow(fold * float3(9, 2.6, 9)); // no source
    float twist = pulse.w * (0.25 + min(height, 1.0)); // no source
    q += twist * (0.28 * billow + 0.09 * fray); // no source
    // A central updraft pulls smaller tongues of gas in from the rim.
    // Stagger their pulses so one tongue can stretch as another breaks free.
    // Shape, spacing, pulse weights and fine structure: no source
    float wave = pulse.z * age;
    float gas = 0.56 - 0.47 * height + wave * 0.62 * cos(phase) - length(q);
    float ring = 0.65 - 0.24 * height;
    float2 bend = float2(cos(flow.w), sin(flow.w)) * ring;
    float2 side = float2(-bend.y, bend.x);
    float4 radii = 0.34 - 0.45 * height + wave * 0.58 * float4(sin(phase), -sin(phase), cos(phase), -cos(phase));
    float4 tips = radii - float4(length(q - bend), length(q + bend), length(q - side), length(q + side));
    // Air entrained behind each rising puff pinches its connection to
    // the fuel. Advect the waist with the gas. The eddies stagger the tear
    // across the column so the side tongues can stay attached.
    float wake = pulse.x - pulse.y * height - 1.1 + 0.35 * drift.x + 0.32 * billow.y + dot(q, bend) + 0.3 * fray.x; // no source
    float neck = smoothstep(0.8, 0.99, cos(wake)) * smoothstep(0.42, 0.73, height); // no source
    gas -= pulse.z * 2.2 * neck; // no source
    gas = max(gas, max(max(tips.x, tips.y), max(tips.z, tips.w)));
    return gas + twist * (0.14 * (billow.x - billow.y) + 0.105 * (fray.x - fray.y));
}

[shader("fragment")]
float4 flame_fs(FlameFragment in) : SV_Target {
    float3 ray = normalize(point_at(in.position.xy, 1) - view.eye.xyz);
    float3 origin = view.eye.xyz - in.source.xyz;
    // Inverse shear and scale put a wind-bent flame back into still air.
    float3 units = float3(in.slope.w, in.source.w, in.slope.w);
    float3 o = origin;
    o.xz -= in.slope.xz * o.y;
    o /= units;
    float3 d = ray;
    d.xz -= in.slope.xz * d.y;
    d /= units;
    float3 inv = select(d < 0, float3(-1), float3(1)) / max(abs(d), 1e-6); // finite reciprocal for parallel rays, no source
    float3 a = (float3(-PLUME_RADIUS, 0, -PLUME_RADIUS) - o) * inv;
    float3 b = (float3(PLUME_RADIUS, PLUME_HEIGHT, PLUME_RADIUS) - o) * inv;
    float3 first = min(a, b), last = max(a, b);
    float near_t = view.near_distance / -dot(ray, view.back.xyz);
    float start = max(near_t, max(max(first.x, first.y), first.z));
    float end = min(min(last.x, last.y), last.z);
    float stored = behind_depth[uint2(in.position.xy)];
    if (stored > 0) end = min(end, near_t / stored);
    if (end <= start) discard;

    // Midpoint quadrature along the visible chord. Bound work by the
    // projected size so small distant flames do not pay for a close-up.
    float projected = in.slope.w * pixels_per_meter_at(start);
    int samples = int(clamp(ceil(projected * 0.5), 8, 24)); // no source
    float step_m = (end - start) / samples;
    float step_r = step_m / in.slope.w;
    float column = 0, hot = 0, mixed = 0;
    [loop] for (int i = 0; i < samples; ++i) {
        float3 p = o + d * (start + (i + 0.5) * step_m);
        float inside = burning_gas(p, in.flow, in.pulse);
        float density = saturate(inside * 12) * saturate((PLUME_HEIGHT - p.y) * 4); // no source
        column += step_r * density;
        mixed += step_r * density * smoothstep(0.25, 0.9, p.y); // no source
        hot += step_r * density * saturate(inside) * saturate(1 - p.y);
    }
    if (column <= 0) discard;
    // Beer-Lambert coverage. The game supplies the radiance colour. More
    // incandescent gas along the ray drives the colour towards white.
    float alpha = 1 - exp(-column * in.color.a);
    // Thin sheets at the fuel-air boundary can still be incandescent.
    // Along a thick chord this contribution is hidden by the core.
    float sheet = saturate(mixed * 3) * saturate(1 - column); // no source
    float heat = saturate(hot * 1.25 + column * 0.4 + sheet * 0.38); // no source
    float intensity = max(1.0, max(in.color.r, max(in.color.g, in.color.b)));
    float3 tint = max(in.color.rgb, 0) / intensity;
    float3 fringe = tint * tint * tint;
    float3 core = sqrt(tint);
    float3 radiance = lerp(fringe, tint, saturate(heat * 2)); // no source
    radiance = lerp(radiance, core, heat * heat) * (1 + 4 * heat * heat); // no source
    float3 world = view.eye.xyz + ray * ((start + end) * 0.5);
    return fogged(float4(misted(world, float4(radiance * intensity * alpha * settings.glow_strength, alpha)), alpha), world);
}
