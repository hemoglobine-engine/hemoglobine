// Counts how bright the pixels of the picture are, and takes the exposure from those between two shares of all, such as the lighter half without the brightest 5 %.
// `exposure_fs` measures 144 places instead. Here every pixel counts, so a small bright thing that moves past such a place does not change the exposure.
// The counting follows Epic Games, "Unreal Engine" 4, PostProcessHistogramCommon.ush: 64 steps, each pixel between two of them, and the mean of what the two shares leave.
#include "flat_renderer_data.slang"
#include "flat_renderer_exposure.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// `AutoExposure.count_brightness` binds it, and gives the number of groups. The counts are buffer BRIGHTNESS_COUNTS_SLOT of the header.
[[vk::binding(0, 1)]] Texture2D<float4> counted_light : register(t0);

static const uint COUNT_STEPS = 64;
// A read gives 256 parts to its two steps, so a count is full after 16 million reads, or 64 million pixels.
static const float PARTS = 256;

groupshared uint group_counts[COUNT_STEPS];

[shader("compute")]
[numthreads(64, 1, 1)]
void clear_brightness(uint step : SV_DispatchThreadID) { brightness_counts[step] = 0; }

// One read for four pixels. Every group is whole, also at the edge of the picture, because each of its first 64 threads takes care of one step.
[shader("compute")]
[numthreads(16, 16, 1)]
void count_brightness(uint2 cell : SV_DispatchThreadID, uint index : SV_GroupIndex) {
    if (index < COUNT_STEPS) group_counts[index] = 0;
    GroupMemoryBarrierWithGroupSync();
    uint width, height;
    counted_light.GetDimensions(width, height);
    float2 place = (float2(cell) * 2 + 1) / float2(width, height);
    if (all(place < 1)) {
        float step = (measured_brightness(sample_mip(counted_light, place, 0).rgb) - LEAST_BRIGHTNESS) / (MOST_BRIGHTNESS - LEAST_BRIGHTNESS) * (COUNT_STEPS - 1);
        uint low = min(uint(step), COUNT_STEPS - 2), upper_parts = uint(round((step - low) * PARTS));
        InterlockedAdd(group_counts[low], uint(PARTS) - upper_parts);
        InterlockedAdd(group_counts[low + 1], upper_parts);
    }
    GroupMemoryBarrierWithGroupSync();
    if (index < COUNT_STEPS) InterlockedAdd(brightness_counts[index], group_counts[index]);
}

[shader("fragment")]
float4 histogram_exposure_fs(Full in) : SV_Target {
    float total = 0, sum = 0, weights = 0;
    for (uint i = 0; i < COUNT_STEPS; i++) total += counted_brightness[i];
    float below = total * exposure_data.low_share, rest = total * exposure_data.high_share - below;
    for (uint i = 0; i < COUNT_STEPS; i++) {
        float count = counted_brightness[i], left_out = min(count, below);
        below -= left_out;
        count = min(count - left_out, rest);
        rest -= count;
        sum += count * i;
        weights += count;
    }
    return exposure_for(exp2(lerp(LEAST_BRIGHTNESS, MOST_BRIGHTNESS, sum / max(weights, 1.0) / (COUNT_STEPS - 1))));
}
