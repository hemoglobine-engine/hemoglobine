#include "camera.slang"
#include "atmosphere.slang"

struct Open { float3 light; float all; };

// The shell sees its own horizon even when the lower clouds are in shadow.
[ForceInline] float3 cirrus_beam(float3 up, float3 source, float radius, float3 light) {
    float cosine = dot(up, source);
    float visible = disc_above_horizon(CIRRUS_KM, cosine, radius);
    if (visible <= 0) return 0;
    return light * visible * transmittance_to_top(CIRRUS_KM, cosine);
}

[ForceInline] float3 cirrus_light(float3 direction, float km, float3 sky) {
    float height = camera_height();
    float3 up = (float3(0, GROUND_RADIUS + height, 0) + direction * km) / (GROUND_RADIUS + CIRRUS_KM);
    float3 sun = cirrus_beam(up, air.sun.xyz, SUN_RADIUS, air.sun_light.rgb);
    float3 moon = cirrus_beam(up, air.moon.xyz, air.moon.w, air.moon_light.rgb);
    // Isotropic single scattering: pi / (4 pi) for a direct beam,
    // with the zenith as a proxy for the upper hemisphere (2 pi).
    float3 incoming = (sun + moon) / 4 + sky_colors.zenith.rgb / 2;
    // Divide out the air beyond the sheet. Approximate the share of
    // sky radiance in front by the fraction of Rayleigh column below it.
    float3 beyond = transmittance_to_top(CIRRUS_KM, dot(up, direction));
    float3 through = saturate(transmittance_to_top(height, direction.y) / max(beyond, 1e-6));
    float foreground = 1 - exp((height - CIRRUS_KM) / RAYLEIGH_SCALE_HEIGHT);
    return through * incoming + sky * foreground;
}

// The last number of each cloud texel is the share of the sky behind it that shows through.
[ForceInline] float3 sky_with_air(float3 direction) {
    float opening;
    float4 cloud = lower_clouds(direction, opening);
    // sky_colors_cs stores the ambient cloud brightness in horizon.w.
    if (air.ground_color.w <= 0) cloud.rgb = CLOUD_COLOR * sky_colors.horizon.w * (1 - cloud.a);
    float3 behind = lerp(clear_sky(direction), sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
    Cirrus high = cirrus_to(direction, opening);
    if (high.opacity > 0 && cloud.a > 0) behind = lerp(behind, cirrus_light(direction, high.km, behind), high.opacity);
    return cloud.rgb + cloud.a * behind;
}

[ForceInline] float3 sky_to(float3 direction) {
    if (has_air()) return sky_with_air(direction);
    float elevation = saturate(direction.y), sun_cosine = saturate(dot(direction, view.sun.xyz));
    float3 color = lerp(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 1 - pow(1 - elevation, 2.6));
    color += sky_colors.sun.rgb * (0.05 * pow(sun_cosine, 10.0) + 0.12 * pow(sun_cosine, 160.0));
    return lerp(color, sky_colors.horizon.rgb * sky_colors.ground.rgb * 2, smoothstep(0.0, 0.3, -direction.y));
}

// `sky_light` has half the width and height of the other two.
[ForceInline] Open sky_filled(Texture2D<float4> sky_light, DepthTexture2D depth, Texture2D<float4> normals, float2 pixel, float3 position, float3 normal, float distance) {
    float2 half_position = (pixel - 0.5) / 2, half_cell = floor(half_position), fraction = half_position - half_cell;
    uint width, height;
    sky_light.GetDimensions(width, height);
    uint2 last_texel = uint2(width, height) - 1;
    // How far each of the four texels around the pixel lies from the plane of the surface. It needs only the parts of `point_at` along the normal.
    float2 across = float2(dot(view.right.xyz, normal), dot(view.up.xyz, normal)) / view.projection_scale;
    float back = dot(view.back.xyz, normal), plane = dot(position - view.eye.xyz, normal);
    float4 offsets;
    [ForceUnroll] for (int k = 0; k < 4; k++) {
        uint2 full_texel = min(2 * min(uint2(half_cell) + uint2(k & 1, k >> 1), last_texel), uint2(view.size.xy) - 1);
        float2 seen = (float2(full_texel) + 0.5 - view.jitter) * view.size.zw * float2(2, -2) + float2(-1, 1);
        offsets[k] = view.ortho_span > 0 ? dot(seen, across) - back * camera_distance(depth[full_texel]) - plane : view.near_distance / max(depth[full_texel], 1e-20) * (dot(seen, across) - back) - plane;
    }
    // Most pixels lie on a flat part, and there one linear read gives the same.
    if (all(abs(offsets) < 0.002 * distance)) {
        float4 even = sample_linear(sky_light, (half_position + 0.5) / float2(width, height));
        return { even.rgb, even.a };
    }
    float4 light_sum = 0;
    float weight_sum = 0;
    for (int i = 0; i < 4; i++) {
        float2 corner = float2(i & 1, i >> 1);
        uint2 half_texel = min(uint2(half_cell + corner), last_texel), full_texel = min(2 * half_texel, uint2(view.size.xy) - 1);
        float texel_depth = depth[full_texel];
        if (texel_depth <= 0) continue;
        float plane_offset = abs(dot(point_at(float2(full_texel) + 0.5, texel_depth) - position, normal)) / (0.01 * distance);
        float normal_match = saturate(dot(normals[full_texel].xyz, normal));
        float2 corner_weight = lerp(1 - fraction, fraction, corner);
        float weight = (corner_weight.x * corner_weight.y + 0.001) * (exp(-plane_offset * plane_offset) * normal_match * normal_match * normal_match * normal_match + 1e-4);
        light_sum += weight * sky_light[half_texel];
        weight_sum += weight;
    }
    light_sum /= max(weight_sum, 1e-9);
    return { light_sum.rgb, light_sum.a };
}
