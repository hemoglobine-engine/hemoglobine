#include "camera.slang"
#include "model_rebuild.slang"
#include "models.slang"

[ForceInline] float3 emissive_light(Stand instance) { return to_linear(unpackUnorm4x8ToFloat(own_light_word(instance)).rgb) * instance.more.y; }

// The alpha is the share of the flash.
[ForceInline] float4 flash_color(Stand instance) { return float4(to_linear(unpackUnorm4x8ToFloat(asuint(instance.more.w)).rgb), unpackUnorm4x8ToFloat(instance.tint).a); }
