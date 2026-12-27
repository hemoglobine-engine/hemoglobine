[ForceInline] float3 to_srgb(float3 color) { return select(color < 0.0031308, color * 12.92, 1.055 * pow(max(color, 0.0), 1.0 / 2.4) - 0.055); }
[ForceInline] float3 to_linear(float3 color) { return select(color < 0.04045, color / 12.92, pow((color + 0.055) / 1.055, 2.4)); }
