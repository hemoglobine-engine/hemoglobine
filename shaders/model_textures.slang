#include "camera.slang"
#include "model_placement.slang"
#include "samplers.slang"

[ForceInline] float4 textured_tint(float2 uv, float4 tint) { return float4(to_srgb(to_linear(tint.rgb) * sample_repeating(model_texture, uv, view.texture_bias).rgb), tint.a); }
