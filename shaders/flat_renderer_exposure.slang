#include "flat_renderer_data.slang"
#include "fullscreen.slang"
#include "samplers.slang"

static const int EXPOSURE_COLUMNS = 16, EXPOSURE_ROWS = 9, EXPOSURE_SAMPLES = EXPOSURE_COLUMNS * EXPOSURE_ROWS;
static const int FIRST_MEASURED = EXPOSURE_SAMPLES / 2, LAST_MEASURED = EXPOSURE_SAMPLES * 95 / 100;

[[vk::binding(0, 1)]] Texture2D<float4> measured_light : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> previous_exposure : register(t1);

// The darkest and the brightest light that count, as powers of 2: 0.001 and 8.
static const float LEAST_BRIGHTNESS = log2(0.001), MOST_BRIGHTNESS = 3;
[ForceInline] float measured_brightness(float3 color) { return log2(clamp(dot(color, float3(0.2126, 0.7152, 0.0722)), 0.001, 8.0)); }

// Goes from the last exposure towards the one that makes `average` as bright as the game wants.
[ForceInline] float4 exposure_for(float average) {
    float wanted = clamp(exposure_data.middle_brightness / average, exposure_data.min_exposure, exposure_data.max_exposure);
    if (exposure_data.blend >= 1) return float4(wanted);
    return float4(exp2(lerp(log2(previous_exposure[uint2(0)].r), log2(wanted), exposure_data.blend)));
}

[ForceInline] float brightness_at(int i, float mip) {
    float2 uv = (float2(i % EXPOSURE_COLUMNS, i / EXPOSURE_COLUMNS) + 0.5) / float2(EXPOSURE_COLUMNS, EXPOSURE_ROWS);
    return measured_brightness(sample_mip(measured_light, uv, mip).rgb);
}

[shader("fragment")]
float4 exposure_fs(Full in) : SV_Target {
    // A game that holds the exposure leaves nothing to measure.
    if (exposure_data.blend >= 1 && exposure_data.min_exposure >= exposure_data.max_exposure) return float4(exposure_data.max_exposure);
    uint width, height;
    measured_light.GetDimensions(width, height);
    float mip = max(log2(float(width) / EXPOSURE_COLUMNS), 0.0), sorted[EXPOSURE_SAMPLES];
    sorted[0] = brightness_at(0, mip);
    for (int i = 1; i < EXPOSURE_SAMPLES; i++) {
        float brightness = brightness_at(i, mip);
        int place = i;
        for (; place > 0 && sorted[place - 1] > brightness; place--) sorted[place] = sorted[place - 1];
        sorted[place] = brightness;
    }
    float sum = 0;
    for (int i = FIRST_MEASURED; i < LAST_MEASURED; i++) sum += sorted[i];
    return exposure_for(exp2(sum / (LAST_MEASURED - FIRST_MEASURED)));
}
