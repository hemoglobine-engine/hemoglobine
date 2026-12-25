// instance_effects.slang holds the same for the shaders in Slang: change both.
static inline float3 emissive_light(constant Stand& instance) { return to_linear(unpack_unorm4x8_to_float(as_type<uint>(instance.more.z)).rgb) * instance.more.y; }

// The alpha is the share of the flash.
static inline float4 flash_color(constant Stand& instance) { return float4(to_linear(unpack_unorm4x8_to_float(as_type<uint>(instance.more.w)).rgb), unpack_unorm4x8_to_float(instance.tint).a); }
