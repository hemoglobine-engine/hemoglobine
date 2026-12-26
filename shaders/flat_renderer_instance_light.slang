// The light and the flash of an instance.
#include "flat_renderer_mist.slang"

// The exposure of the last frame is divided out, so a flash has the same colour on the screen at each time of the day.
[ForceInline] float4 instance_light(float3 p, float3 emissive, float4 flash) {
    float exposure = max(settings.exposure * last_exposure[uint2(0)].r, 0.05);
    float4 light = float4(lerp(emissive, flash.rgb / exposure, flash.a), flash.a);
    return float4(misted(p, light), light.a);
}

[ForceInline] float4 with_instance_light(float4 color, float4 light) { return color * (1 - light.a) + light; }
