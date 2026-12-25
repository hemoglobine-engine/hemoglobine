// model_textures.slang holds the same for the shaders in Slang: change both.
static inline float4 textured_tint(texture2d<float> model_texture, float2 uv, float4 tint) {
    constexpr sampler repeating(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));
    return float4(to_srgb(to_linear(tint.rgb) * model_texture.sample(repeating, uv).rgb), tint.a);
}
