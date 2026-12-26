// One value per slice boundary, including a clear entry at the near plane.
#include "camera.slang"
#include "samplers.slang"

[ForceInline] float fog_coordinate(float depth) {
    return saturate(log2(max(depth, fog_grid.range.x) / fog_grid.range.x) / fog_grid.range.z);
}

[ForceInline] float4 fog_at(float2 uv, float t) {
    if (fog_grid.columns == 0) return float4(0, 0, 0, 1);
    float z = (t * fog_grid.layers + 0.5) / (fog_grid.layers + 1);
    return sample_volume(fog_integral, float3(uv, z));
}

[ForceInline] float4 fog_before(float3 position) {
    if (fog_grid.columns == 0) return float4(0, 0, 0, 1);
    float4 clip = to_clip(position);
    float2 uv = (clip.xy / max(clip.w, fog_grid.range.x)) * float2(0.5, -0.5) + 0.5;
    return fog_at(uv - view.jitter * view.size.zw, fog_coordinate(clip.w));
}

[ForceInline] float4 fog_to_sky(float2 pixel) { return fog_at((pixel - view.jitter) * view.size.zw, 1); }
