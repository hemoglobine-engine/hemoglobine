constant int EXPOSURE_COLUMNS = 16, EXPOSURE_ROWS = 9;

fragment float4 exposure_fs(Full in [[stage_in]], EXPOSURE_ARGS, texture2d<float> light [[texture(0)]], texture2d<float> previous [[texture(1)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float mip = max(log2(float(light.get_width()) / EXPOSURE_COLUMNS), 0.0), sum = 0;
    for (int y = 0; y < EXPOSURE_ROWS; y++) for (int x = 0; x < EXPOSURE_COLUMNS; x++) {
        float3 color = light.sample(s, (float2(x, y) + 0.5) / float2(EXPOSURE_COLUMNS, EXPOSURE_ROWS), level(mip)).rgb;
        sum += log2(clamp(dot(color, float3(0.2126, 0.7152, 0.0722)), 0.001, 8.0));
    }
    float average = exp2(sum / (EXPOSURE_COLUMNS * EXPOSURE_ROWS));
    float wanted = clamp(exposure_data.middle_brightness / average, exposure_data.min_exposure, exposure_data.max_exposure);
    if (exposure_data.blend >= 1) return float4(wanted);
    return float4(exp2(mix(log2(previous.read(uint2(0)).r), log2(wanted), exposure_data.blend)));
}
