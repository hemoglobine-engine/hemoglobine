// Stores the light of lamps that stand still in the cells of a box, one layer for each call. modules/rendering/lighting/stored_light.blood runs it once, and flat_renderer_stored_light.slang lights surfaces from the box.
// The groups and the blocked paths follow SANG, sang/gpu_wgsl_lighting.blood at 5d13ed9b, `fs_vol_bake`. The fall-off is that of the live lamps.
// SANG keeps the sum of each group and one direction for all of them, so a wall would take the light of a garland from the direction of the brightest lamp around. Here a cell holds what each group throws on six faces, in the order +X -X +Y -Y +Z -Z, as the probe grid does.
#include "lighting.slang"

[[vk::binding(0, 1)]] [format("rgba16f")] WTexture3D<float4> faces_out : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture3D<float4> toward_out : register(u1);

// The part of the way that lies in the box, as a share of it. Without one the first number is the larger one.
[ForceInline] float2 way_in_box(LightBlocker box, float3 from, float3 way) {
    float3 start = turned_into(box, from - box.center.xyz), along = turned_into(box, way);
    // A way along a face would give 0 * infinity.
    along = select(abs(along) < 1e-6, float3(1e-6), along);
    float3 first = (-box.half_size.xyz - start) / along, last = (box.half_size.xyz - start) / along;
    float3 near = min(first, last), far = max(first, last);
    return float2(max(max(near.x, near.y), near.z), min(min(far.x, far.y), far.z));
}

[ForceInline] bool is_in_box(LightBlocker box, float3 place) { return all(abs(turned_into(box, place - box.center.xyz)) <= box.half_size.xyz); }

[shader("compute")]
[numthreads(8, 8, 1)]
void store_light_cs(uint3 id : SV_DispatchThreadID) {
    float3 cell = float3(id.x, storing.layer, id.y);
    float3 place = storing.low.xyz + (cell + 0.5) * storing.cell.xyz;
    // A cell in a box has no say beside a free neighbour, so that no wall is dark at its foot. But what is seen inside a box, such as the panel of a door, needs light. No source for the share.
    float share = 1;
    for (uint b = 0; b < storing.blockers; b++) if (is_in_box(light_blockers[b], place)) share = 1.0 / 1024;
    float4 faces[STORED_FACES] = { 0, 0, 0, 0, 0, 0 };
    float3 toward = 0;
    float sum = 0;
    // No place of the cell is meant to be nearer than this, so a lamp in the middle of a cell does not outshine it.
    float nearest = 0.5 * max(storing.cell.x, max(storing.cell.y, storing.cell.z));
    for (uint i = 0; i < storing.lamps; i++) {
        LightData lamp = lamp_rows[i];
        float3 from_lamp = place - lamp.position_range.xyz;
        float distance = length(from_lamp);
        if (distance >= lamp.position_range.w) continue;
        bool is_blocked = false;
        for (uint b = 0; b < storing.blockers && !is_blocked; b++) {
            float2 inside = way_in_box(light_blockers[b], place, -from_lamp);
            // A box around the lamp is its shade, and one around the cell hides nothing from it.
            is_blocked = inside.x <= inside.y && inside.x > 0 && inside.y < 1;
        }
        if (is_blocked) continue;
        float light = lamp.color.x * lamp_attenuation(lamp, from_lamp, distance) / (max(distance * distance, nearest * nearest) + lamp.color.w);
        float3 way = -from_lamp / max(distance, 1e-4);
        [unroll] for (uint f = 0; f < STORED_FACES; f++) faces[f][uint(lamp.first_tile)] += light * max((f & 1) != 0 ? -way[f / 2] : way[f / 2], 0.0);
        toward += way * light;
        sum += light;
    }
    // The largest number of the format.
    [unroll] for (uint f = 0; f < STORED_FACES; f++) faces_out.Store(uint3(id.x + f * uint(STORED_CELLS.x), id.y, storing.layer), min(faces[f] * share, 65504));
    toward_out.Store(uint3(id.x, id.y, storing.layer), float4(sum > 0 ? toward / sum : float3(0), 1) * share);
}
