#include "sky.slang"

// Inverse of Skylight.prepare_rain. Clear depth is zero. Never extrapolate
// the edge texel or turn a hole in the ground into a splash plane.
[ForceInline] bool rain_surface(float2 xz, out float height) {
    height = 0;
    if (skylight.rain.w <= 0) return false;
    float2 uv = (xz - skylight.rain.xz) / skylight.rain.w + 0.5;
    if (any(uv < 0) || any(uv >= 1)) return false;
    uint w, h;
    rain_depth.GetDimensions(w, h);
    float depth = rain_depth[uint2(uv * float2(w, h))];
    height = skylight.rain.y + (depth - 0.5) * skylight.rain.w;
    return depth > 0;
}

[ForceInline] bool under_cover(float3 world, float bias) {
    float height;
    return rain_surface(world.xz, height) && height > world.y + bias;
}
