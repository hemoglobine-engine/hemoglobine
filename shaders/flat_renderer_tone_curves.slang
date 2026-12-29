// The curves that bring the light into the range of a screen. Each takes linear light after the exposure and gives back linear light from 0 to 1.

// Khronos, "PBR Neutral Tone Mapper". It keeps the colour of a thing as it is up to 0.76.
[ForceInline] float3 fits(float3 c) {
    float low = min(c.r, min(c.g, c.b));
    c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
    float top = max(c.r, max(c.g, c.b));
    if (top < 0.76) return c;
    float all = 1 - 0.24 * 0.24 / (top + 0.24 - 0.76);
    c *= all / top;
    return lerp(c, float3(all), 1 - 1 / (0.15 * (top - all) + 1));
}

// AgX of Troy Sobotka, with the matrices and the polynomial of Benjamin Wrensch, "Minimal AgX Implementation", 2023. Bright colours go softly to white, as on film. Its result is made for a screen with a gamma of 2.2.
[ForceInline] float3 agx(float3 color) {
    const float LEAST_STOPS = -12.47393, MOST_STOPS = 4.026069;
    color = float3(dot(color, float3(0.842479062253094, 0.0784335999999992, 0.0792237451477643)), dot(color, float3(0.0423282422610123, 0.878468636469772, 0.0791661274605434)), dot(color, float3(0.0423756549057051, 0.0784336, 0.879142973793104)));
    float3 x = (clamp(log2(max(color, 1e-10)), LEAST_STOPS, MOST_STOPS) - LEAST_STOPS) / (MOST_STOPS - LEAST_STOPS), x2 = x * x, x4 = x2 * x2;
    color = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
    color = float3(dot(color, float3(1.19687900512017, -0.0980208811401368, -0.0990297440797205)), dot(color, float3(-0.0528968517574562, 1.15190312990417, -0.0989611768448433)), dot(color, float3(-0.0529716355144438, -0.0980434501171241, 1.15107367264116)));
    return pow(saturate(color), 2.2);
}

// The fit of Stephen Hill to the reference and output transforms of ACES (Pettineo and Neubelt, "Baking Lab", ACES.hlsl). It has much contrast and is darker than the other two.
[ForceInline] float3 aces(float3 color) {
    color = float3(dot(color, float3(0.59719, 0.35458, 0.04823)), dot(color, float3(0.07600, 0.90834, 0.01566)), dot(color, float3(0.02840, 0.13383, 0.83777)));
    color = (color * (color + 0.0245786) - 0.000090537) / (color * (0.983729 * color + 0.4329510) + 0.238081);
    return saturate(float3(dot(color, float3(1.60475, -0.53108, -0.07367)), dot(color, float3(-0.10208, 1.10813, -0.00605)), dot(color, float3(-0.00327, -0.07276, 1.07602))));
}

// SANG hdr_filmic_fit (5d13ed9), the soft toe on the Narkowicz ACES fit.
// Map the strongest channel and give the others the same gain. This keeps
// their ratios and puts every channel in range without clipping any one.
[ForceInline] float3 soft_toe(float3 color) {
    color = max(color, 0.0);
    float v = max(color.r, max(color.g, color.b));
    if (v == 0) return 0;
    float mapped = saturate(v * (2.51 * v + 0.14) / (v * (2.43 * v + 0.67) + 0.22));
    return color * (mapped / v);
}
