// The light of bright places that spreads in a lens, in the small way that a game gets without asking for a bloom. It reads four mip levels of the picture, each with a tent of 3 by 3 reads.
#include "fullscreen.slang"
#include "samplers.slang"

// The number follows `HaloPass.draw` in modules/rendering/flat_renderer/halo.blood.
[[vk::binding(0, 1)]] Texture2D<float4> halo_source : register(t0);

// The target has a quarter of the width and of the height of the picture.
[shader("fragment")]
float4 halo_fs(Full in) : SV_Target {
    uint width, height;
    halo_source.GetDimensions(width, height);
    float2 at = in.at.xy * 4 * (1 / float2(width, height));
    float3 halo = 0;
    float high = log2(float(height) / 1600);
    for (int l = 0; l < 4; l++) {
        float mip_level = 3 + l + high;
        float2 step = exp2(mip_level) / float2(width, height);
        float3 sum = 0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
            sum += sample_mip(halo_source, at + float2(x, y) * step, mip_level).rgb * (2 - abs(x)) * (2 - abs(y));
        halo += min(sum / 16, 8.0) / 4;
    }
    return float4(halo, 1);
}
