// The fog of war over the cells of a grid. The haze of the air is in flat_renderer_mist.metal. flat_renderer_fog.slang holds the same for the shaders in Slang: change both.
static inline float fog_level(constant FogData& fog, const device float* levels, float3 position) {
    if (fog.cols == 0) return 0;
    uint2 last = uint2(fog.cols, fog.rows) - 1;
    float2 place = clamp((position.xz - fog.origin) * fog.color_scale.w - 0.5, 0.0, float2(last));
    uint2 cell = uint2(place), next = min(cell + 1, last);
    float2 fraction = place - float2(cell);
    float near = mix(levels[cell.y * fog.cols + cell.x], levels[cell.y * fog.cols + next.x], fraction.x);
    return mix(near, mix(levels[next.y * fog.cols + cell.x], levels[next.y * fog.cols + next.x], fraction.x), fraction.y);
}

static inline float4 fogged(float4 color, constant FogData& fog, const device float* levels, float3 position) {
    return float4(mix(color.rgb, fog.color_scale.rgb * color.a, fog_level(fog, levels, position)), color.a);
}
