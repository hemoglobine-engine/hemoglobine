#include "probe_light.slang"
#include "lighting.slang"

// Nodes follow their parent. A miss skips the entire subtree in one step.
// Float4 records keep CPU, SPIR-V and Metal strides identical.
struct ProbeNode { float4 low_escape; float4 high_leaf; };
struct ProbeTriangle { float4 a_r; float4 ab_g; float4 ac_b; float4 emission; };
[[vk::binding(2, 0)]] StructuredBuffer<ProbeNode> probe_nodes : register(t2);
[[vk::binding(3, 0)]] StructuredBuffer<ProbeTriangle> probe_faces : register(t3);
[[vk::binding(4, 0)]] StructuredBuffer<ProbeNode> moving_probe_nodes : register(t4);
[[vk::binding(5, 0)]] StructuredBuffer<ProbeTriangle> moving_probe_faces : register(t5);
struct ProbeInputs { float4 counts; float4 shift_refresh; };
[[vk::binding(6, 0)]] ConstantBuffer<ProbeInputs> probe_inputs : register(b6);
[[vk::binding(0, 1)]] [format("rgba16f")] WTexture2D<float4> bounce_out : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture2D<float4> distance_out : register(u1);

// The high bit selects the moving tree. Keep the same nearest distance
// across both traversals. A shadow segment stops before its light source.
ProbeTriangle probe_triangle(uint face) {
    if ((face & 0x80000000u) != 0) return moving_probe_faces[face & 0x7fffffffu];
    return probe_faces[face];
}

#if defined(PROBE_METAL_RAYS)
// A TLAS carries static and moving triangle trees at instance indices
// zero and one. Consume the same surface and light-owner data as probe_hit.
[[vk::binding(7, 0)]] RaytracingAccelerationStructure probe_scene : register(t7);
[[vk::binding(8, 0)]] StructuredBuffer<uint> probe_shadow_flags : register(t8);
float probe_hit(float3 origin, float3 ray, float limit, bool shadow, uint owner, out uint face) {
    RayDesc segment;
    segment.Origin = origin;
    segment.Direction = ray;
    segment.TMin = 0.001;
    segment.TMax = limit;
    RayQuery<RAY_FLAG_FORCE_NON_OPAQUE> query;
    query.TraceRayInline(probe_scene, RAY_FLAG_NONE, 255, segment);
    while (query.Proceed()) {
        if (query.CandidateType() != CANDIDATE_NON_OPAQUE_TRIANGLE) continue;
        uint tree = query.CandidateInstanceIndex();
        uint primitive = query.CandidatePrimitiveIndex();
        if (shadow) {
            uint at = primitive + (tree == 0 ? 0 : uint(probe_inputs.counts.z));
            if (probe_shadow_flags[at] == 0) continue;
            ProbeTriangle t = probe_triangle(primitive | (tree << 31));
            if (owner != 0 && asuint(t.emission.w) == owner) continue;
        }
        query.CommitNonOpaqueTriangleHit();
    }
    face = 0;
    if (query.CommittedStatus() != COMMITTED_TRIANGLE_HIT) return limit;
    face = query.CommittedPrimitiveIndex() | (query.CommittedInstanceIndex() << 31);
    return query.CommittedRayT();
}
#else
// Two-sided Möller–Trumbore. No source for numerical tolerances.
float probe_hit(float3 origin, float3 ray, float limit, bool shadow, uint owner, out uint face) {
    float3 inv = (step(0, ray) * 2 - 1) / max(abs(ray), 1e-9);
    float best = limit;
    face = 0;
    for (uint tree = 0; tree < 2; ++tree) {
        uint node = 0, count = uint(tree == 0 ? probe_grid.light_nodes.w : probe_inputs.counts.x);
        while (node < count) {
            ProbeNode box;
            if (tree == 0) box = probe_nodes[node];
            else box = moving_probe_nodes[node];
            float3 a = (box.low_escape.xyz - origin) * inv, b = (box.high_leaf.xyz - origin) * inv;
            float3 lo = min(a, b), hi = max(a, b);
            if (max(max(lo.x, lo.y), max(0, lo.z)) > min(min(hi.x, hi.y), min(best, hi.z))) {
                node = asuint(box.low_escape.w);
                continue;
            }
            ++node;
            uint leaf = asuint(box.high_leaf.w);
            uint first = leaf & 0x000fffffu, casters = (leaf >> 20) & 255;
            for (uint i = 0; i < (leaf >> 28); ++i) {
                if (shadow && ((casters >> i) & 1) == 0) continue;
                uint index = (first + i) | (tree << 31);
                ProbeTriangle t = probe_triangle(index);
                if (shadow && owner != 0 && asuint(t.emission.w) == owner) continue;
                float3 p = cross(ray, t.ac_b.xyz);
                float determinant = dot(t.ab_g.xyz, p);
                if (abs(determinant) < 1e-9) continue;
                float3 from = origin - t.a_r.xyz;
                float u = dot(p, from) / determinant;
                if (u < 0 || u > 1) continue;
                float3 q = cross(from, t.ab_g.xyz);
                float v = dot(q, ray) / determinant;
                if (v < 0 || u + v > 1) continue;
                float d = dot(q, t.ac_b.xyz) / determinant;
                if (d > 0.001 && d < best) {
                    if (shadow) return d;
                    face = index;
                    best = d;
                }
            }
        }
    }
    return best;
}
#endif

// A hit can be behind the camera, where no camera cluster or lamp tile
// describes it. The probe lamp rows carry the holder id in first_tile.
float3 probe_lamps(float3 hit, float3 normal, float3 to_probe) {
    float3 result = 0;
    float3 origin = hit + 0.002 * normal;
    for (uint i = 0; i < uint(probe_inputs.counts.y); ++i) {
        LightData lamp = lamp_rows[i];
        float3 delta = hit - lamp.position_range.xyz;
        float distance = length(delta);
        if (distance >= lamp.position_range.w || distance < 1e-4) continue;
        float attenuation = lamp_attenuation(lamp, delta, distance);
        if (attenuation <= 0) continue;
        float incident;
        if (lamp.panel.w != 0) incident = panel_diffuse(emitting_face(lamp, -delta), normal);
        else incident = lamp_reflection(lamp, normal, to_probe, -delta, 1).irradiance;
        if (incident <= 0) continue;
        float3 toward = lamp.position_range.xyz - origin;
        float extent = length(toward);
        uint blocker;
        if (extent > 0.002 && probe_hit(origin, toward / extent, extent, true, asuint(lamp.first_tile), blocker) < extent) continue;
        result += lamp.color.rgb * (attenuation * incident);
    }
    return result;
}

// The same direct radiance calculation serves both hits and both traversals.
float3 surface_radiance(float3 hit, float3 n, float3 ray, ProbeTriangle t, float3 albedo, float3 sky_sample) {
    float3 sun = probe_grid.sun_distance.xyz;
    float cosine = saturate(dot(n, sun));
    if (cosine > 0) {
        uint blocker;
        if (probe_hit(hit + 0.002 * n, sun, probe_grid.sun_distance.w, true, 0, blocker) < probe_grid.sun_distance.w) cosine = 0;
    }
    float3 incident = cosine * probe_grid.light_nodes.xyz;
    // The same cosine sampling as the second bounce, with axes permuted.
    // A vertical face can see the sky. A ceiling blocks it in a closed room.
    float3 up = n + sky_sample;
    if (up.y > 0 && dot(up, up) > 1e-9) {
        uint blocker;
        if (probe_hit(hit + 0.002 * n, normalize(up), probe_grid.sun_distance.w, true, 0, blocker) >= probe_grid.sun_distance.w)
            incident += probe_grid.sky_first.xyz;
    }
    incident += probe_lamps(hit, n, -ray);
    // add_light and add_panel express incident light as white diffuse
    // response. The normalized cosine average already divides by pi.
    return t.emission.xyz + albedo * incident;
}

// Spherical Fibonacci directions. As before, no source for the ray budget.
float3 probe_direction(uint index) {
    float y = (index + 0.5) / 32 - 1;
    float angle = 2.39996323 * index;
    float r = sqrt(1 - y * y);
    return float3(r * cos(angle), y, r * sin(angle));
}

groupshared float4 probe_rays[64];
groupshared float3 probe_light_samples[64];
groupshared float4 exits[6];

// RTXGI-style relocation. Look for the nearest outward crossing of a
// thin solid along the six axes. Stay within the probe's own half cell.
// No source for clearance or the short-ray limit.
float3 relocation(float3 origin, uint lane) {
    float step = probe_grid.origin_step.w;
    float limit = 0.4 * step;
    if (lane < 6) {
        float3 direction = 0;
        direction[lane / 2] = (lane & 1) == 0 ? 1 : -1;
        uint face;
        // Begin just behind the point to catch a surface coincident with
        // the lattice. Stop the same clearance beyond the outward crossing.
        float d = probe_hit(origin - 0.05 * step * direction, direction, limit, false, 0, face);
        if (d < limit) {
            ProbeTriangle t = probe_triangle(face);
            // Model fronts are clockwise (docs/model_format.md).
            if (dot(cross(t.ac_b.xyz, t.ab_g.xyz), direction) <= 0) d = limit;
        }
        exits[lane] = float4(direction, d);
    }
    GroupMemoryBarrierWithGroupSync();
    float4 best = float4(0, 0, 0, limit);
    [unroll] for (uint i = 0; i < 6; ++i) if (exits[i].w < best.w) best = exits[i];
    return best.xyz * (best.w / step);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void trace_probes(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) {
    uint3 cell = group;
    cell.z += uint(probe_grid.sky_first.w);
    float4 shift = probe_inputs.shift_refresh;
    float3 old = float3(cell) + shift.xyz;
    if (any(shift.xyz != 0) && all(old >= 0) && all(old < probe_grid.size_strength.xyz) && cell.z != shift.w) return;
    float3 origin = probe_grid.origin_step.xyz + float3(cell) * probe_grid.origin_step.w;
    float3 offset = relocation(origin, lane);
    origin += offset * probe_grid.origin_step.w;
    float3 primary = probe_direction(lane);
    // Reverse the six lane bits to decorrelate samples without temporal noise.
    float3 sample_vector = probe_direction(reversebits(lane) >> 26);
    float3 ray = primary;
    float3 light = 0;
    float3 throughput = 1;
    float d = probe_grid.sun_distance.w;
    [loop] for (uint bounce = 0; bounce < uint(probe_grid.wrap_bounces.w); ++bounce) {
        uint face;
        float distance = probe_hit(origin, ray, probe_grid.sun_distance.w, false, 0, face);
        if (bounce == 0) d = distance; // Only the first distance belongs in visibility.
        if (distance >= probe_grid.sun_distance.w) break; // Sky is already in the direct term.
        ProbeTriangle t = probe_triangle(face);
        float3 n = normalize(cross(t.ab_g.xyz, t.ac_b.xyz));
        if (dot(n, ray) > 0) n = -n;
        float3 hit = origin + ray * distance;
        float3 albedo = float3(t.a_r.w, t.ab_g.w, t.ac_b.w);
        light += throughput * surface_radiance(hit, n, ray, t, albedo, sample_vector.zxy);
        if (bounce != 0 || probe_grid.wrap_bounces.w < 2) break;
        // Normal plus a uniform sphere vector samples cos(theta)/pi, so
        // Lambert's cosine and 1/pi cancel the PDF.
        float3 secondary = n + sample_vector;
        if (dot(secondary, secondary) < 1e-9) break;
        ray = normalize(secondary);
        origin = hit + 0.002 * n;
        throughput *= saturate(albedo);
    }
    probe_rays[lane] = float4(primary, d);
    probe_light_samples[lane] = light;
    GroupMemoryBarrierWithGroupSync();
    if (lane >= 6) return;
    float weight = 0;
    float2 moments = 0;
    float3 sum = 0;
    for (uint i = 0; i < 64; ++i) {
        float4 sample_ray = probe_rays[i];
        float w = saturate(sample_ray[lane / 2] * ((lane & 1) == 0 ? 1 : -1));
        sum += probe_light_samples[i] * w;
        moments += float2(sample_ray.w, sample_ray.w * sample_ray.w) * w;
        weight += w;
    }
    uint2 at = probe_corner(cell) + uint2(lane, 0);
    bounce_out.Store(at, float4(sum / weight, offset.z));
    distance_out.Store(at, float4(moments / weight, offset.xy));
}
