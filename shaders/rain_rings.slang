// Shared world-space drop waves, with the original lake scales and timing.
#include "camera.slang"

[ForceInline] float2 rain_ring_slope(float2 place, float time, float rain, float pixel_size) {
    float strength = rain * (1 - smoothstep(0.02, 0.08, pixel_size));
    if (strength <= 0) return 0;
    float2 slope = 0;
    for (int layer = 0; layer < 3; layer++) {
        float2 shifted = place * 2.5 + float(layer) * float2(5.2, 1.3), cell = floor(shifted);
        float start = hash21(cell + float(layer) * 31), cycle = time * 1.3 + start, age = frac(cycle);
        float2 center = 0.3 + 0.4 * float2(hash21(cell + floor(cycle)), hash21(cell.yx + floor(cycle) + 9)), offset = shifted - cell - center;
        float radius = length(offset), wave = (radius - age * 0.3) * 40;
        slope += offset / max(radius, 1e-3) * sin(wave) * exp(-wave * wave * 0.15) * (1 - age);
    }
    return slope * strength * 0.35;
}
