static inline float4 textured_tint(texture2d<float> model_texture, float2 uv, float4 tint) {
    constexpr sampler repeating(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));
    float3 color = model_texture.sample(repeating, uv).rgb;
#ifdef HEMOGLOBINE_CRISP_TEXTURES
    // Measure the unwrapped coordinates so crossing a repeat keeps the same footprint.
    float2 size = float2(model_texture.get_width(), model_texture.get_height());
    float width = max(length(dfdx(uv) * size), length(dfdy(uv) * size));
    // Fade from the closest texel to the usual anisotropic filter over half a mip.
    float filtered = saturate(1.0f + 2.0f * log2(max(width, 0.0001f)));
    constexpr sampler nearest(filter::nearest, address::repeat);
    // The nearest sample contributes only inside the magnification transition.
    if (filtered < 1) color = mix(model_texture.sample(nearest, uv, level(0.0f)).rgb, color, filtered);
#endif
    return float4(to_srgb(to_linear(tint.rgb) * color), tint.a);
}
