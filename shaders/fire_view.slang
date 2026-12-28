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
