constant int EXPOSURE_COLUMNS = 16, EXPOSURE_ROWS = 9, EXPOSURE_SAMPLES = EXPOSURE_COLUMNS * EXPOSURE_ROWS;
constant int FIRST_MEASURED = EXPOSURE_SAMPLES / 2, LAST_MEASURED = EXPOSURE_SAMPLES * 95 / 100;

fragment float4 exposure_fs(Full in [[stage_in]], EXPOSURE_ARGS, texture2d<float> light [[texture(0)]], texture2d<float> previous [[texture(1)]]) {
    if (exposure_data.blend >= 1 && exposure_data.min_exposure == exposure_data.max_exposure) return float4(exposure_data.min_exposure);
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float mip = max(log2(float(light.get_width()) / EXPOSURE_COLUMNS), 0.0), sorted[EXPOSURE_SAMPLES];
    for (int i = 0; i < EXPOSURE_SAMPLES; i++) {
        float3 color = light.sample(s, (float2(i % EXPOSURE_COLUMNS, i / EXPOSURE_COLUMNS) + 0.5) / float2(EXPOSURE_COLUMNS, EXPOSURE_ROWS), level(mip)).rgb;
        float brightness = log2(clamp(dot(color, float3(0.2126, 0.7152, 0.0722)), 0.001, 8.0));
        int place = i;
        for (; place > 0 && sorted[place - 1] > brightness; place--) sorted[place] = sorted[place - 1];
        sorted[place] = brightness;
    }
    float sum = 0;
    for (int i = FIRST_MEASURED; i < LAST_MEASURED; i++) sum += sorted[i];
    float average = exp2(sum / (LAST_MEASURED - FIRST_MEASURED));
    float wanted = clamp(exposure_data.middle_brightness / average, exposure_data.min_exposure, exposure_data.max_exposure);
    if (exposure_data.blend >= 1) return float4(wanted);
    return float4(exp2(mix(log2(previous.read(uint2(0)).r), log2(wanted), exposure_data.blend)));
}
