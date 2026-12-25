// shadows.metal holds the same for the shaders in Metal: change both.
#include "camera.slang"
#include "samplers.slang"

[ForceInline] float3 shadow_map_point(float4 rows[4], float3 position) { return (rows[0] * position.x + rows[1] * position.y + rows[2] * position.z + rows[3]).xyz; }

[ForceInline] float sample_shadow(DepthTexture2D shadow_map, float3 point, float texel_size) {
    float2 texel = point.xy / texel_size - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low_uv = (cell - 0.5 + w1 / low_weight) * texel_size, high_uv = (cell + 1.5 + w3 / high_weight) * texel_size;
    return low_weight.y * (low_weight.x * compare_depth(shadow_map, low_uv, point.z) + high_weight.x * compare_depth(shadow_map, float2(high_uv.x, low_uv.y), point.z))
         + high_weight.y * (low_weight.x * compare_depth(shadow_map, float2(low_uv.x, high_uv.y), point.z) + high_weight.x * compare_depth(shadow_map, high_uv, point.z));
}

static const float SUN_ANGULAR_SIZE = 0.0093;
[ForceInline] float sample_dynamic_shadow(float3 position, float pixel_size) {
    float3 point = shadow_map_point(sun.dynamic_matrix, position);
    if (any(point.xy <= 0.004) || any(point.xy >= 0.996) || point.z >= 1) return 1;
    float texel = sun.dynamic_texel, step = sun.uv_texel, receiver_depth = point.z + sun.dynamic_bias / sun.dynamic_depth;
    float penumbra = clamp(SUN_ANGULAR_SIZE * (1 - point.z) * sun.dynamic_depth, pixel_size, 0.3), radius = max(0.5 * penumbra / texel, 1.5), blocker_sum = 0, blocker_count = 0;
    for (int i = 0; i < 5; i++) {
        float2 corner = i == 4 ? float2(0) : float2((i & 1) != 0 ? 0.7 : -0.7, (i & 2) != 0 ? 0.7 : -0.7);
        float4 depths = gather_depths(sun_dynamic_map, point.xy + corner * radius * step), is_blocker = select(depths > max(receiver_depth, 0.0), float4(1), float4(0));
        blocker_sum += dot(depths, is_blocker);
        blocker_count += is_blocker.x + is_blocker.y + is_blocker.z + is_blocker.w;
    }
    if (blocker_count == 0) return 1;
    penumbra = clamp(SUN_ANGULAR_SIZE * (blocker_sum / blocker_count - point.z) * sun.dynamic_depth, pixel_size, 0.3);
    radius = 0.5 * penumbra / texel;
    float reference_depth = max(receiver_depth, 0.0);
    if (radius < 2) return sample_shadow(sun_dynamic_map, float3(point.xy, reference_depth), step);
    float light_sum = 0, weight_sum = 0;
    for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
        float2 sample_offset = (float2(x, y) - 2.5) / 3;
        float weight = (1.1 - abs(sample_offset.x)) * (1.1 - abs(sample_offset.y));
        light_sum += weight * compare_depth(sun_dynamic_map, point.xy + sample_offset * radius * step, reference_depth);
        weight_sum += weight;
    }
    return light_sum / weight_sum;
}

struct StaticShadowPoint { float3 position; float fade; };

[ForceInline] StaticShadowPoint static_shadow_point(float3 position, float3 normal, float depth) {
    if (view.shadow_strength <= 0 || depth >= sun.static_range) return { float3(0), 1 };
    float3 point = shadow_map_point(sun.static_matrix, position + normal * (sun.static_texel * (1 - saturate(dot(normal, view.sun.xyz)))));
    if (any(point.xy <= 0) || any(point.xy >= 1)) return { float3(0), 1 };
    return { point + float3(0, 0, sun.static_bias), smoothstep(0.9, 1.0, depth / sun.static_range) };
}

[ForceInline] float static_sunlight(StaticShadowPoint point) { return point.fade >= 1 ? 1 : lerp(sample_shadow(sun_static_map, point.position, sun.uv_texel), 1.0, point.fade); }

[ForceInline] float dynamic_sunlight(float3 position, float depth) { return view.shadow_strength > 0 && sun.has_dynamic > 0 ? sample_dynamic_shadow(position, 1 / pixels_per_meter_at(depth)) : 1; }

[ForceInline] float sunlight(float3 position, float3 normal, float depth) { return min(dynamic_sunlight(position, depth), static_sunlight(static_shadow_point(position, normal, depth))); }
