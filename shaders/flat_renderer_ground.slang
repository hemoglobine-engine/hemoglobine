// Water, worn lanes and slabs on flat ground. One map shows the ground from above: the level that water reaches (x), the wear by those who walk there (y) and how strong the slabs show (z).
// Formulas and numbers: 96Ems/SANG at 5d13ed9b, sang/gpu_wgsl_env.blood, `surface_apply` and `dry_mask`. The weather of flat_renderer_weather.slang draws the water itself, with the rings and reflections of the landscape.
#include "flat_renderer_data.slang"
#include "flat_renderer_edges.slang"
#include "flat_renderer_surface.slang"
#include "samplers.slang"

// `ground_data.numbers` holds the height up to which the map counts, the side of a slab, the count of the dry zones and 1 with a map.
[ForceInline] bool on_ground_map(float3 position, float3 normal) {
    float2 place = (position.xz - ground_data.area.xy) * ground_data.area.zw;
    return ground_data.numbers.w > 0 && normal.y > 0.7 && position.y < ground_data.numbers.x && all(place >= 0) && all(place <= 1);
}

// 0 in a dry zone and 1 outside of all. A zone holds its middle (x, y), its outer radius (z) and its inner one (w), which is below 0 for a disc. Its rim is soft over 0.4 m.
[ForceInline] float outside_dry_zones(float2 place) {
    float share = 1;
    for (uint i = 0; i < uint(ground_data.numbers.z); i++) {
        float4 zone = ground_data.zones[i];
        float away = distance(place, zone.xy);
        share = min(share, max(smoothstep(zone.z + 0.05, zone.z + 0.45, away), 1 - smoothstep(zone.w - 0.45, zone.w - 0.05, away)));
    }
    return share;
}

// Two numbers from 0 to 1 that belong to one slab (`surf_hash`).
[ForceInline] float2 slab_numbers(int2 slab) {
    uint mixed = uint(slab.x) * 374761393u + uint(slab.y) * 668265263u + 17u;
    mixed = (mixed ^ (mixed >> 13)) * 1274126177u;
    mixed ^= mixed >> 16;
    return float2(mixed & 0xffff, (mixed >> 8) & 0xffff) / 65535;
}

// The colour and the roughness of the ground, and in `water` the share of a puddle (x) and 0 where a dry zone keeps all water away (y). `grit` is the colour of the pattern of the ground around 0.
[ForceInline] SurfacePoint walked_on(SurfacePoint surface, float grit, out float2 water) {
    float2 place = surface.position.xz;
    float4 cell = sample_linear(ground_map, (place - ground_data.area.xy) * ground_data.area.zw);
    float side = max(ground_data.numbers.y, 0.01);
    float2 slab = place / side, rim = (0.5 - abs(frac(slab) - 0.5)) * side, own = slab_numbers(int2(floor(slab)) + 512) - 0.5;
    float away = min(rim.x, rim.y), joint = (1 - smoothstep(0.02, 0.2 + 0.3 * grit, away)) * cell.z;
    // SANG darkens a joint by 14 % at most, which drowns in the grain of the ground from the height of a person. So the joint itself also gets the grime of a joint between two faces, with its width and its strength (flat_renderer_edges.slang). A pixel wider than the joint takes its share of it. Its size on a flat floor is that of the rain rings in flat_renderer_weather.slang.
    float3 ray = surface.position - view.eye.xyz;
    float cosine = view.ortho_span > 0 ? view.back.y : -ray.y / length(ray);
    float width = max(JOINT_BAND_WIDTH, 1 / (pixels_per_meter_at(length(ray)) * max(abs(cosine), 0.05)));
    float grime = saturate(1 - away / width) * JOINT_BAND_WIDTH / width * cell.z;
    surface.color = saturate(surface.color * (0.8 + 0.36 * cell.y) * (1 + own.x * 0.1 * cell.z) * (1 - 0.14 * joint) * (1 - (1 - JOINT_KEPT) * grime));
    surface.roughness = clamp(surface.roughness + (0.5 - cell.y) * 0.34 + own.y * 0.26 * cell.z + joint * 0.15, MIN_ROUGHNESS, 1);
    surface.roughness = lerp(surface.roughness, JOINT_ROUGHNESS, grime);
    // The shore of SANG goes from 0.86 at the wetness 0 to 0.5 at 1, and at 0 a full puddle still holds water. So over the first third of the wetness, which fills cracks and no pools in modules/environment/weather/ground_cover.blood, the shore sinks to that of SANG from 1.21, above the highest level: 1 + 0.5 * 0.22 + 0.1.
    float level = cell.x + grit * 0.22 * smoothstep(0.05, 0.3, cell.x), shore = lerp(0.86, 0.5, settings.wetness) + 0.35 * (1 - smoothstep(0, 1.0 / 3, settings.wetness));
    float dry = outside_dry_zones(place);
    water = float2(dry * smoothstep(shore - 0.1, shore + 0.42, level), dry);
    return surface;
}
