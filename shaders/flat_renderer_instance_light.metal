// The light and the flash of an instance. flat_renderer_instance_light.slang holds the same for the shaders in Slang: change both.

// The exposure of the last frame is divided out, so a flash has the same colour on the screen at each time of the day.
static inline float4 instance_light(constant View& v, constant SkyData& sky_colors, Air air, constant RenderSettings& settings, texture2d<float> last_exposure, float3 p, float3 emissive, float4 flash) {
    float exposure = max(settings.exposure * last_exposure.read(uint2(0)).r, 0.05);
    float4 light = float4(mix(emissive, flash.rgb / exposure, flash.a), flash.a);
    return float4(misted(v, sky_colors, air, settings, p, light), light.a);
}

static inline float4 with_instance_light(float4 color, float4 light) { return color * (1 - light.a) + light; }
