#define SUN_SHADOW_MAPS (SunShadowMaps{ sun_static_map, sun_dynamic_map })

struct SunShadowMaps { depth2d<float> static_map, dynamic_map; };

static inline float3 shadow_map_point(constant float4 (&matrix)[4], float3 position) { return (matrix[0] * position.x + matrix[1] * position.y + matrix[2] * position.z + matrix[3]).xyz; }

static inline float sample_shadow(depth2d<float> shadow_map, float3 point, float texel_size, float2 slope = float2(0)) {
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 texel = point.xy / texel_size - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low_uv = (cell - 0.5 + w1 / low_weight) * texel_size, high_uv = (cell + 1.5 + w3 / high_weight) * texel_size;
    // Each bilinear comparison follows the receiver plane at its own UV.
    float2 low = (low_uv - point.xy) * slope, high = (high_uv - point.xy) * slope;
    return low_weight.y * (low_weight.x * shadow_map.sample_compare(shadow_sampler, low_uv, point.z + low.x + low.y) + high_weight.x * shadow_map.sample_compare(shadow_sampler, float2(high_uv.x, low_uv.y), point.z + high.x + low.y))
         + high_weight.y * (low_weight.x * shadow_map.sample_compare(shadow_sampler, float2(low_uv.x, high_uv.y), point.z + low.x + high.y) + high_weight.x * shadow_map.sample_compare(shadow_sampler, high_uv, point.z + high.x + high.y));
}

constant float SUN_ANGULAR_SIZE = 0.0093;
[[gnu::noinline]] static float sample_dynamic_shadow(constant SunShadowData& sun, depth2d<float> shadow_map, float3 position, float pixel_size) {
    float3 point = shadow_map_point(sun.dynamic_matrix, position);
    if (any(point.xy <= 0.004) || any(point.xy >= 0.996) || point.z >= 1) return 1;
    constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float texel = sun.dynamic_texel, step = sun.uv_texel, receiver_depth = point.z + sun.dynamic_bias / sun.dynamic_depth;
    float penumbra = clamp(SUN_ANGULAR_SIZE * (1 - point.z) * sun.dynamic_depth, pixel_size, 0.3), radius = max(0.5 * penumbra / texel, 1.5), blocker_sum = 0, blocker_count = 0;
    for (int i = 0; i < 5; i++) {
        float2 corner = i == 4 ? float2(0) : float2(i & 1 ? 0.7 : -0.7, i & 2 ? 0.7 : -0.7);
        float4 depths = shadow_map.gather(nearest_sampler, point.xy + corner * radius * step), is_blocker = select(float4(0), float4(1), depths > max(receiver_depth, 0.0));
        blocker_sum += dot(depths, is_blocker);
        blocker_count += is_blocker.x + is_blocker.y + is_blocker.z + is_blocker.w;
    }
    if (blocker_count == 0) return 1;
    penumbra = clamp(SUN_ANGULAR_SIZE * (blocker_sum / blocker_count - point.z) * sun.dynamic_depth, pixel_size, 0.3);
    radius = 0.5 * penumbra / texel;
    float compare_depth = max(receiver_depth, 0.0);
    if (radius < 2) return sample_shadow(shadow_map, float3(point.xy, compare_depth), step);
    float light_sum = 0, weight_sum = 0;
    for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
        float2 sample_offset = (float2(x, y) - 2.5) / 3;
        float weight = (1.1 - abs(sample_offset.x)) * (1.1 - abs(sample_offset.y));
        light_sum += weight * shadow_map.sample_compare(shadow_sampler, point.xy + sample_offset * radius * step, compare_depth);
        weight_sum += weight;
    }
    return light_sum / weight_sum;
}

struct StaticShadowPoint { float3 position; float fade; float2 slope; };

static inline StaticShadowPoint static_shadow_point(constant View& view, constant SunShadowData& sun, float3 position, float3 normal, float depth) {
    if (view.shadow_strength <= 0 || depth >= sun.static_range) return { float3(0), 1, float2(0) };
    float facing = dot(normal, view.sun.xyz);
    float3 point = shadow_map_point(sun.static_matrix, position + normal * (sun.static_texel * (1 - saturate(facing))));
    if (any(point.xy <= 0) || any(point.xy >= 1)) return { float3(0), 1, float2(0) };
    float2 slope = 0;
    point.z += sun.static_bias;
    if (sun.static_uv_texel < sun.uv_texel) {
        float2 across = sun.static_matrix[0].xy * normal.x + sun.static_matrix[1].xy * normal.y + sun.static_matrix[2].xy * normal.z;
        slope = across * sun.static_slope_scale / max(facing, 1.0 / 6.0);
        // Cover the depth variation inside a bilinear footprint.
        point.z += sun.static_uv_texel * (abs(slope.x) + abs(slope.y));
    }
    return { point, smoothstep(0.9, 1.0, depth / sun.static_range), slope };
}

static inline float static_sunlight(constant SunShadowData& sun, depth2d<float> static_map, StaticShadowPoint point) {
    return point.fade >= 1 ? 1 : mix(sample_shadow(static_map, point.position, sun.static_uv_texel, point.slope), 1.0, point.fade);
}

// Only bypass the filter when all four bilinear comparisons agree.
// Each receiver depth moves by less than two texels of slope per axis.
// Widen both limits for roundoff and retain the distance fade.
static inline float bounded_sunlight(constant SunShadowData& sun, depth2d<float> map, StaticShadowPoint point, texture2d<float> bounds) {
    if (point.fade >= 1) return 1;
    uint2 block = uint2(point.position.xy * float2(bounds.get_width(), bounds.get_height()));
    float2 range = bounds.read(block).xy;
    float pad = 2.1 * sun.static_uv_texel * (abs(point.slope.x) + abs(point.slope.y)) + 0.000001;
    if (point.position.z - pad > range.y || point.position.z + pad < range.x)
        return mix(float(point.position.z > range.y), 1.0, point.fade);
    return static_sunlight(sun, map, point);
}

static inline float dynamic_sunlight(constant View& view, constant SunShadowData& sun, depth2d<float> dynamic_map, float3 position, float depth) {
    return view.shadow_strength > 0 && sun.has_dynamic > 0 ? sample_dynamic_shadow(sun, dynamic_map, position, 1 / pixels_per_meter_at(view, depth)) : 1;
}

static inline float sunlight(constant View& view, constant SunShadowData& sun, SunShadowMaps maps, float3 position, float3 normal, float depth) {
    return min(dynamic_sunlight(view, sun, maps.dynamic_map, position, depth), static_sunlight(sun, maps.static_map, static_shadow_point(view, sun, position, normal, depth)));
}
