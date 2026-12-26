#include "probe_light.slang"

// Nodes follow their parent. A miss skips the entire subtree in one step.
// Float4 records keep CPU, SPIR-V and Metal strides identical.
struct ProbeNode { float4 low_escape; float4 high_leaf; };
struct ProbeTriangle { float4 a_r; float4 ab_g; float4 ac_b; float4 emission; };
[[vk::binding(2, 0)]] StructuredBuffer<ProbeNode> probe_nodes : register(t2);
[[vk::binding(3, 0)]] StructuredBuffer<ProbeTriangle> probe_faces : register(t3);
[[vk::binding(0, 1)]] [format("rgba16f")] WTexture2D<float4> bounce_out : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture2D<float4> distance_out : register(u1);

// Two-sided Möller–Trumbore. No source for numerical tolerances.
float probe_hit(float3 origin, float3 ray, bool any_hit, out uint face) {
    float3 inv = (step(0, ray) * 2 - 1) / max(abs(ray), 1e-9);
    float best = probe_grid.sun_distance.w;
    face = 0;
    uint node = 0;
    while (node < uint(probe_grid.light_nodes.w)) {
        ProbeNode box = probe_nodes[node];
        float3 a = (box.low_escape.xyz - origin) * inv, b = (box.high_leaf.xyz - origin) * inv;
        float3 lo = min(a, b), hi = max(a, b);
        if (max(max(lo.x, lo.y), max(0, lo.z)) > min(min(hi.x, hi.y), min(best, hi.z))) {
            node = asuint(box.low_escape.w);
            continue;
        }
        ++node;
        uint leaf = asuint(box.high_leaf.w);
        uint first = leaf & 0x00ffffff;
        for (uint i = first; i < first + (leaf >> 24); ++i) {
            ProbeTriangle t = probe_faces[i];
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
                if (any_hit) return d;
                face = i;
                best = d;
            }
        }
    }
    return best;
}

groupshared float4 probe_rays[64];
groupshared float3 probe_light_samples[64];
[shader("compute")]
[numthreads(64, 1, 1)]
void trace_probes(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) {
    uint3 cell = group;
    cell.z += uint(probe_grid.sky_first.w);
    float3 origin = probe_grid.origin_step.xyz + float3(cell) * probe_grid.origin_step.w;
    // Spherical Fibonacci directions. No source for the sample budget.
    float y = (lane + 0.5) / 32 - 1;
    float angle = 2.39996323 * lane;
    float r = sqrt(1 - y * y);
    float3 ray = float3(r * cos(angle), y, r * sin(angle));
    uint face;
    float d = probe_hit(origin, ray, false, face);
    float3 light = 0; // Direct sky is already included in ambient lighting.
    if (d < probe_grid.sun_distance.w) {
        ProbeTriangle t = probe_faces[face];
        float3 n = normalize(cross(t.ab_g.xyz, t.ac_b.xyz));
        if (dot(n, ray) > 0) n = -n;
        float3 sun = probe_grid.sun_distance.xyz;
        float cosine = saturate(dot(n, sun));
        if (cosine > 0) {
            uint blocker;
            if (probe_hit(origin + ray * d + 0.002 * n, sun, true, blocker) < probe_grid.sun_distance.w) cosine = 0;
        }
        float3 incident = cosine * probe_grid.light_nodes.xyz + saturate(n.y) * probe_grid.sky_first.xyz;
        light = t.emission.xyz + float3(t.a_r.w, t.ab_g.w, t.ac_b.w) * incident * (1 / 3.14159265);
    }
    probe_rays[lane] = float4(ray, d);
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
    bounce_out.Store(at, float4(sum / weight, 1));
    distance_out.Store(at, float4(moments / weight, 0, 1));
}
