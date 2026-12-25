// The light of bright places that spreads in a lens and in an eye.
// It follows Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014. The picture is halved again and again with 13 reads, so a small light does not flicker when it moves. On the way back each size is spread by a tent of 3 by 3 reads and joined with the next larger one.
#include "flat_renderer_data.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// The numbers follow `Bloom.draw` in modules/rendering/flat_renderer/bloom.blood.
[[vk::binding(0, 1)]] Texture2D<float4> bloom_source : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> smaller_bloom : register(t1);

// The largest blue that a target of `Rg11B10F` holds.
static const float BRIGHTEST_STORED = 64512;
// No size gives more light than this, so the disc of the sun does not fill the picture. The halo before the bloom had the same limit. No source.
static const float BRIGHTEST_BLOOM = 8;

[ForceInline] float brightness_of(float3 color) { return dot(color, float3(0.2126, 0.7152, 0.0722)); }

// Adds the mean of four reads. In the first step a bright mean counts less (Karis, "Tone Mapping", 2013, as in the talk), so that a single bright pixel does not make a flickering block.
[ForceInline] void add_block(inout float4 sum, float3 block, float share, bool is_first) {
    float weight = is_first ? share / (1 + brightness_of(block)) : share;
    sum += float4(block, 1) * weight;
}

[ForceInline] float4 halved(float2 place, bool is_first) {
    uint width, height;
    bloom_source.GetDimensions(width, height);
    float2 texel = 1 / float2(width, height);
    float3 outer[9], inner = 0;
    for (int i = 0; i < 9; i++) outer[i] = clamp(sample_linear(bloom_source, place + float2(i % 3 - 1, i / 3 - 1) * 2 * texel).rgb, 0.0, BRIGHTEST_STORED);
    for (int i = 0; i < 4; i++) inner += clamp(sample_linear(bloom_source, place + (float2(i & 1, i >> 1) * 2 - 1) * texel).rgb, 0.0, BRIGHTEST_STORED) / 4;
    float4 sum = 0;
    add_block(sum, inner, 0.5, is_first);
    for (int i = 0; i < 4; i++) {
        int corner = (i >> 1) * 3 + (i & 1);
        add_block(sum, (outer[corner] + outer[corner + 1] + outer[corner + 3] + outer[corner + 4]) / 4, 0.125, is_first);
    }
    return float4(sum.rgb / sum.a, 1);
}

[shader("fragment")]
float4 halve_first_fs(Full in) : SV_Target { return halved(in.at.xy * output_size.zw, true); }

[shader("fragment")]
float4 halve_fs(Full in) : SV_Target { return halved(in.at.xy * output_size.zw, false); }

[shader("fragment")]
float4 spread_fs(Full in) : SV_Target {
    uint width, height;
    smaller_bloom.GetDimensions(width, height);
    float2 place = in.at.xy * output_size.zw;
    float3 sum = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) sum += sample_linear(smaller_bloom, place + float2(x, y) / float2(width, height)).rgb * (2 - abs(x)) * (2 - abs(y));
    return float4(lerp(min(bloom_source[uint2(in.at.xy)].rgb, BRIGHTEST_BLOOM), min(sum / 16, BRIGHTEST_BLOOM), smaller_share.x), 1);
}
