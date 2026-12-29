// Depth moments and visibility weighting after Majercik et al., Dynamic
// Diffuse Global Illumination with Ray-Traced Irradiance Fields (2019).
// Six signed axes share each probe, in the order +X -X +Y -Y +Z -Z.
// No source for the bias, visibility floor or lobe resolution.
struct ProbeGrid {
    float4 origin_step;
    float4 size_strength;
    float4 sun_distance;
    float4 light_nodes;
    float4 sky_first;
    float4 wrap_bounces;
    float4 focus_cell;
};
[[vk::binding(30, 0)]] ConstantBuffer<ProbeGrid> probe_grid : register(b30);
[[vk::binding(42, 1)]] Texture2D<float4> probe_colors : register(t42);
[[vk::binding(43, 1)]] Texture2D<float4> probe_depths : register(t43);

[ForceInline] uint2 probe_corner(uint3 cell) {
    // Both readers and writers address the same world point after a scroll.
    uint3 size = uint3(probe_grid.size_strength.xyz);
    cell += uint3(probe_grid.wrap_bounces.xyz);
    cell -= select(cell >= size, size, uint3(0));
    return uint2(6 * cell.x, cell.z * uint(probe_grid.size_strength.y) + cell.y);
}

[ForceInline] float3 probe_indirect(float3 world, float3 normal, out float coverage) {
    coverage = 0;
    if (probe_grid.size_strength.w <= 0) return float3(0);
    float3 end = probe_grid.size_strength.xyz - 1;
    float3 grid = (world - probe_grid.origin_step.xyz) / probe_grid.origin_step.w;
    float3 margin = saturate(min(grid + 1, end - grid + 1));
    float3 sample_grid = grid;
    if (probe_grid.focus_cell.w > 0) {
        // Scroll at the half-cell. At that instant both lattices cover
        // this inner interval, so even the last sample is continuous.
        // Move its one-cell falloff with the focus, never in whole steps.
        float3 radius = 0.5 * (end - 1);
        float3 relative = grid - probe_grid.focus_cell.xyz;
        margin = saturate(radius + 1 - abs(relative));
        sample_grid = probe_grid.focus_cell.xyz + clamp(relative, -radius, radius);
    }
    float fade = margin.x * margin.y * margin.z;
    if (fade <= 0) return float3(0);
    coverage = saturate(probe_grid.size_strength.w * fade);
    float3 cell = min(floor(max(sample_grid, 0)), end - 1);
    float3 f = saturate(sample_grid - cell);
    float3 result = 0;
    float weight = 0;
    [loop] for (uint i = 0; i < 8; ++i) {
        float3 offset = float3(i & 1, (i >> 1) & 1, i >> 2);
        float3 factor = lerp(1 - f, f, offset);
        uint2 corner = probe_corner(uint3(cell + offset));
        float3 shift = float3(probe_depths[corner].zw, probe_colors[corner].w);
        float3 delta = grid + 0.12 * normal - cell - offset - shift;
        float distance = max(length(delta), 1e-5);
        float3 direction = delta / distance;
        float2 moments = 0;
        float3 color = 0;
        [unroll] for (uint j = 0; j < 3; ++j) {
            uint2 base = corner + uint2(j * 2, 0);
            color += probe_colors[base + uint2(normal[j] < 0 ? 1 : 0, 0)].rgb * (normal[j] * normal[j]);
            moments += probe_depths[base + uint2(direction[j] < 0 ? 1 : 0, 0)].xy * (direction[j] * direction[j]);
        }
        float variance = max(0.0001, moments.y - moments.x * moments.x);
        float gap = max(0, distance * probe_grid.origin_step.w - moments.x);
        float visible = variance / (variance + gap * gap);
        float facing = saturate(0.5 - 0.5 * dot(direction, normal));
        float w = factor.x * factor.y * factor.z * (0.05 + facing * facing) * visible * visible * visible;
        result += color * w;
        weight += w;
    }
    return result * (probe_grid.size_strength.w * fade / max(weight, 0.005));
}

[ForceInline] float3 probe_indirect(float3 world, float3 normal) {
    float coverage;
    return probe_indirect(world, normal, coverage);
}
