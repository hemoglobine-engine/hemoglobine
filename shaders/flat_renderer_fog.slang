// The fog of war over the cells of a grid. The haze of the air is in flat_renderer_mist.slang. flat_renderer_fog.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_data.slang"

[ForceInline] float fog_level(float3 position) {
    if (fog.cols == 0) return 0;
    uint2 last = uint2(fog.cols, fog.rows) - 1;
    float2 place = clamp((position.xz - fog.origin) * fog.color_scale.w - 0.5, 0.0, float2(last));
    uint2 cell = uint2(place), next = min(cell + 1, last);
    float2 fraction = place - float2(cell);
    float near = lerp(fog_levels[cell.y * fog.cols + cell.x], fog_levels[cell.y * fog.cols + next.x], fraction.x);
    return lerp(near, lerp(fog_levels[next.y * fog.cols + cell.x], fog_levels[next.y * fog.cols + next.x], fraction.x), fraction.y);
}

[ForceInline] float4 fogged(float4 color, float3 position) { return float4(lerp(color.rgb, fog.color_scale.rgb * color.a, fog_level(position)), color.a); }
