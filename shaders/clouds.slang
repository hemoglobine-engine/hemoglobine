// The two scales of noise, the weather map and the layer follow Schneider and Vos, "The Real-time Volumetric Cloudscapes of Horizon Zero Dawn" (2015) and Schneider, "Nubis" (2017).
#include "atmosphere.slang"

// Metal numbers the writable textures in declaration order.
[[vk::binding(0, 1)]] [format("rgba16f")] WTexture3D<float4> noise_out : register(u0);
[[vk::binding(1, 1)]] [format("rgba16f")] WTexture2D<float4> map_out : register(u1);
[[vk::binding(2, 1)]] Texture3D<float4> cloud_noise : register(t2);
[[vk::binding(3, 1)]] Texture2D<float4> weather_map : register(t3);
struct CloudFrame { float2 wind_offset; float2 spare; };
[[vk::binding(2, 0)]] ConstantBuffer<CloudFrame> cloud_frame : register(b2);

// The hash follows hash21 in camera.slang. Wrap the index before hashing so all three axes repeat.
[ForceInline] float3 feature(float3 cell, float period) {
    float3 p = frac((cell - floor(cell / period) * period) * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return frac((p.xxy + p.yxx) * p.zyx);
}

// Perlin, "Improving Noise" (2002). Use the same lattice for the large shapes and the weather.
[ForceInline] float gradient_noise(float3 uv, float period) {
    float3 p = uv * period, corner = floor(p), part = frac(p);
    float3 fade = part * part * part * (part * (part * 6 - 15) + 10);
    float sum = 0;
    for (int i = 0; i < 8; i++) {
        float3 at = float3(i & 1, (i >> 1) & 1, i >> 2);
        float3 gradient = feature(corner + at, period) * 2 - 1;
        float3 w = lerp(1 - fade, fade, at);
        sum += w.x * w.y * w.z * dot(gradient, part - at) * rsqrt(max(dot(gradient, gradient), 1e-6));
    }
    return sum;
}

// Worley, "A Cellular Texture Basis Function" (1996). White at a feature point.
[ForceInline] float cells(float3 uv, float period) {
    float3 p = uv * period, corner = floor(p), part = frac(p);
    float nearest = 1;
    for (int i = 0; i < 27; i++) {
        float3 at = float3(i % 3, i / 3 % 3, i / 9) - 1;
        float3 delta = at + feature(corner + at, period) - part;
        nearest = min(nearest, dot(delta, delta));
    }
    return 1 - sqrt(nearest);
}

// No source for the frequencies, weights or dimensions of this particular sky.
[shader("compute")]
[numthreads(4, 4, 4)]
void cloud_noise_cs(uint3 cell : SV_DispatchThreadID) {
    uint w, h, d;
    noise_out.GetDimensions(w, h, d);
    float3 uv = (float3(cell) + 0.5) / float3(w, h, d);
    float rounded = cells(uv, 4), medium = cells(uv, 8), small = cells(uv, 16);
    float shape = saturate(0.5 + gradient_noise(uv, 4) + 0.5 * gradient_noise(uv, 8));
    noise_out.Store(cell, float4(lerp(rounded, 1.0, shape), rounded, medium, small));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_weather_cs(uint2 cell : SV_DispatchThreadID) {
    uint w, h;
    map_out.GetDimensions(w, h);
    float3 uv = float3((float2(cell) + 0.5) / float2(w, h), 0.5);
    float cover = 0.5 + gradient_noise(uv, 4) + 0.5 * gradient_noise(uv, 8) + 0.25 * gradient_noise(uv, 16);
    float type = 0.5 + gradient_noise(uv + 0.5, 3);
    map_out.Store(cell, float4(saturate(cover), saturate(type), 0, 1));
}

[ForceInline] float4 repeat_volume(Texture3D<float4> volume, float3 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler cloud_sampler(filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(cloud_sampler, $1, level(0.0))";
    default: return volume.SampleLevel(repeating_sampler_slot, uv, 0);
    }
}

[ForceInline] float4 repeat_map(Texture2D<float4> image, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler cloud_sampler(filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(cloud_sampler, $1, level(0.0))";
    default: return image.SampleLevel(repeating_sampler_slot, uv, 0);
    }
}

// All positions are in meters. Base height follows the original sky. No source for thickness, scales and extinction.
static const float CLOUD_BASE = 1400, CLOUD_THICKNESS = 2400, CLOUD_EXTINCTION = 0.008;

[ForceInline] float density_at(float3 position, bool detail) {
    float height = (position.y - CLOUD_BASE) / CLOUD_THICKNESS;
    if (height <= 0 || height >= 1) return 0;
    position.xz -= cloud_frame.wind_offset;
    float2 weather = repeat_map(weather_map, position.xz / 32768).xy;
    float cover = smoothstep(0.80, 1.12, air.night_light.w + weather.x);
    float top = lerp(0.25, 1.0, weather.y);
    float profile = smoothstep(0.0, 0.12, height) * (1 - smoothstep(top * 0.5, top, height));
    if (cover * profile == 0) return 0;
    float4 base = repeat_volume(cloud_noise, position / 8192);
    float erosion = dot(base.yzw, float3(0.625, 0.25, 0.125));
    float density = saturate((base.x - (1 - erosion) * 0.45) * profile - (1 - cover)) * cover;
    if (detail && density > 0) {
        float3 rough = repeat_volume(cloud_noise, position / 1024).yzw;
        density = max(density - 0.2 * (1 - dot(rough, float3(0.625, 0.25, 0.125))), 0.0);
    }
    return density;
}

// Integrate from the bottom of the layer along the direction that casts shadows.
// No source for the number of samples and the shallowest angle.
[shader("compute")]
[numthreads(8, 8, 1)]
void cloud_shadow_cs(uint2 cell : SV_DispatchThreadID) {
    uint w, h;
    map_out.GetDimensions(w, h);
    float2 uv = (float2(cell) + 0.5) / float2(w, h);
    float2 ground = view.eye.xz + (uv - 0.5) * air.ground_color.w;
    float3 slope = float3(view.sun.x / max(view.sun.y, 0.05), 1, view.sun.z / max(view.sun.y, 0.05));
    float3 start = float3(ground.x, 0, ground.y) + slope * (CLOUD_BASE - 1000 * air.moon_light.w);
    start.y = CLOUD_BASE;
    float3 step = slope * (CLOUD_THICKNESS / 12);
    float depth = 0;
    for (int i = 0; i < 12; i++) depth += density_at(start + (i + 0.5) * step, false);
    float through = exp(-depth * length(step) * CLOUD_EXTINCTION);
    map_out.Store(cell, float4(through, 0, 0, 1));
}
