#include "samplers.slang"

// A picture in another size, sharp: the curve of Catmull and Rom with 5 reads instead of 16.
[ForceInline] float3 grown(Texture2D<float4> image, float2 uv) {
    uint width, height;
    image.GetDimensions(width, height);
    float2 size = float2(width, height), p = uv * size - 0.5, i = floor(p) + 0.5, f = p + 0.5 - i;
    float2 w0 = f * (-0.5 + f * (1 - 0.5 * f)), w1 = 1 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
    float2 w12 = w1 + w2, a = (i - 1) / size, b = (i + w2 / w12) / size, c = (i + 2) / size;
    float3 sum = sample_linear(image, float2(b.x, a.y)).rgb * w12.x * w0.y + sample_linear(image, float2(a.x, b.y)).rgb * w0.x * w12.y + sample_linear(image, b).rgb * w12.x * w12.y
               + sample_linear(image, float2(c.x, b.y)).rgb * w3.x * w12.y + sample_linear(image, float2(b.x, c.y)).rgb * w12.x * w3.y;
    return max(sum / (w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y), 0.0);
}
