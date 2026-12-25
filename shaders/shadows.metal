// The shadow of the sun, from the cascades of modules/rendering/shadows. shadows.slang holds the same for the shaders in Slang: change both.
#define SUN_SHADOW_MAPS (SunShadowMaps{ sun_still_maps, sun_moving_maps })

struct SunShadowMaps { depth2d_array<float> still_maps, moving_maps; };

// The width of the sun in the sky, in radians. A penumbra is that much wider for each meter to what throws the shadow.
constant float SUN_ANGULAR_SIZE = 0.0093;
// A shadow begins at this distance from what throws it, in meters. No source.
constant float SHADOW_BIAS = 0.015;
// The point moves along its normal by this many texels where the light grazes the surface (Holbert, "Saying Goodbye to Shadow Acne", GDC 2011). No source for the number.
constant float NORMAL_OFFSET_TEXELS = 2.5;
// On a steeper surface the depth would change without a limit from texel to texel. No source.
constant float MIN_FACING = 1.0 / 6;
// The cubic filter is 4 texels wide, so a penumbra below that needs nothing else.
constant float SHARP_RADIUS = 2;
// The rings of the search for blockers, in texels. Each ring is so much wider than the last one that its four points still meet an edge that the last one misses. No source.
constant float FIRST_RING = 2.5, RING_GROWTH = 3;

// A point on a surface as one cascade sees it. `slope` says how much the depth of the surface changes along the map, so a wide filter does not find the surface itself.
struct ShadowPoint { int cascade; float3 place; float2 slope; float texel; float depth; bool has_moving; };

static inline float3 shadow_map_point(constant float4 (&rows)[4], float3 position) { return (rows[0] * position.x + rows[1] * position.y + rows[2] * position.z + rows[3]).xyz; }

static inline ShadowPoint shadow_point(constant View& view, constant SunShadowData& sun, int cascade, float3 position, float3 normal) {
    ShadowPoint point;
    constant float4 (&to_map)[4] = sun.cascades[cascade].to_map;
    point.cascade = cascade;
    point.texel = sun.cascades[cascade].texel;
    point.depth = sun.cascades[cascade].depth;
    point.has_moving = sun.cascades[cascade].has_moving > 0;
    point.place = shadow_map_point(to_map, position + normal * (NORMAL_OFFSET_TEXELS * point.texel * (1 - saturate(dot(normal, view.sun.xyz)))));
    float3 across = (to_map[0] * normal.x + to_map[1] * normal.y + to_map[2] * normal.z).xyz;
    float width = point.texel / sun.uv_texel;
    point.slope = across.xy * (-width * width / (max(across.z * point.depth, MIN_FACING) * point.depth));
    // The depth changes this much inside of one texel (Pettineo, "A Sampling of Shadow Techniques", `fractionalSamplingError`).
    point.place.z += SHADOW_BIAS / point.depth + sun.uv_texel * (abs(point.slope.x) + abs(point.slope.y));
    return point;
}

// The share of the light that both maps let through, at an offset in the map.
static inline float open_share(SunShadowMaps maps, ShadowPoint point, float2 map_offset) {
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 place = point.place.xy + map_offset;
    float depth = max(point.place.z + dot(point.slope, map_offset), 0.0), share = maps.still_maps.sample_compare(shadow_sampler, place, uint(point.cascade), depth);
    return point.has_moving ? min(share, maps.moving_maps.sample_compare(shadow_sampler, place, uint(point.cascade), depth)) : share;
}

// A cubic filter in four samples.
static inline float sharp_shadow(constant SunShadowData& sun, SunShadowMaps maps, ShadowPoint point) {
    float2 texel = point.place.xy / sun.uv_texel - 0.5, cell = floor(texel), fraction = texel - cell, inverse = 1 - fraction;
    float2 w0 = inverse * inverse * inverse / 6, w1 = (3 * fraction * fraction * fraction - 6 * fraction * fraction + 4) / 6, w3 = fraction * fraction * fraction / 6, low_weight = w0 + w1, high_weight = 1 - low_weight;
    float2 low = (w1 / low_weight - 1 - fraction) * sun.uv_texel, high = (w3 / high_weight + 1 - fraction) * sun.uv_texel;
    return low_weight.y * (low_weight.x * open_share(maps, point, low) + high_weight.x * open_share(maps, point, float2(high.x, low.y)))
         + high_weight.y * (low_weight.x * open_share(maps, point, float2(low.x, high.y)) + high_weight.x * open_share(maps, point, high));
}

struct Blockers { float distance_sum; float count; bool is_everywhere; };

// `radius` is the distance to the point in texels. The filter is at least as wide as the first ring, and further away only a blocker counts whose penumbra reaches the point.
static inline void add_blockers(thread Blockers& blockers, SunShadowMaps maps, ShadowPoint point, float2 map_offset, float radius) {
    float2 place = point.place.xy + map_offset;
    constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);
    float4 depths = maps.still_maps.gather(nearest_sampler, place, uint(point.cascade));
    if (point.has_moving) depths = max(depths, maps.moving_maps.gather(nearest_sampler, place, uint(point.cascade)));
    float4 distances = (depths - max(point.place.z + dot(point.slope, map_offset), 0.0)) * point.depth;
    float nearest = radius <= FIRST_RING ? 0 : radius * point.texel / (0.5 * SUN_ANGULAR_SIZE * RING_GROWTH * 1.4142);
    float4 is_blocker = select(float4(0), float4(1), distances > nearest);
    blockers.distance_sum += dot(distances, is_blocker);
    blockers.count += dot(is_blocker, float4(1));
    blockers.is_everywhere = blockers.is_everywhere && all(distances > 0);
}

// Percentage-closer soft shadows (Fernando 2005): the distance to what throws the shadow gives the width of the penumbra. It counts in meters, so it is the same in each cascade as long as the texels are small enough.
[[gnu::noinline]] static float soft_shadow(constant SunShadowData& sun, SunShadowMaps maps, ShadowPoint point, float pixel_size) {
    float widest = 0.5 * MAX_PENUMBRA / point.texel;
    if (widest < SHARP_RADIUS) return sharp_shadow(sun, maps, point);
    Blockers blockers = { 0, 0, true };
    add_blockers(blockers, maps, point, float2(0), 0);
    bool is_turned = false;
    for (float ring = FIRST_RING; ring < 2 * widest; ring *= RING_GROWTH) {
        float radius = min(ring, widest);
        float2 corner = is_turned ? float2(radius, 0) : float2(0.7071 * radius);
        corner *= sun.uv_texel;
        for (int i = 0; i < 4; i++) {
            add_blockers(blockers, maps, point, corner, radius);
            corner = float2(-corner.y, corner.x);
        }
        is_turned = !is_turned;
    }
    if (blockers.count == 0) return 1;
    if (blockers.is_everywhere) return 0;
    float penumbra = clamp(SUN_ANGULAR_SIZE * blockers.distance_sum / blockers.count, min(pixel_size, MAX_PENUMBRA), MAX_PENUMBRA), radius = 0.5 * penumbra / point.texel;
    if (radius < SHARP_RADIUS) return sharp_shadow(sun, maps, point);
    float light_sum = 0, weight_sum = 0;
    for (int y = 0; y < 6; y++) for (int x = 0; x < 6; x++) {
        float2 grid = (float2(x, y) - 2.5) / 3;
        float weight = (1.1 - abs(grid.x)) * (1.1 - abs(grid.y));
        // The grid is turned by one step in six, so an edge along the map meets the 36 samples one after the other and not in six rows.
        light_sum += weight * open_share(maps, point, float2(grid.x + grid.y / 6, grid.y - grid.x / 6) * (radius * sun.uv_texel));
        weight_sum += weight;
    }
    return light_sum / weight_sum;
}

// The share of the sun that reaches a point, from 0 to 1. `depth` is its distance from the camera.
static inline float sunlight(constant View& view, constant SunShadowData& sun, SunShadowMaps maps, float3 position, float3 normal, float depth) {
    if (view.shadow_strength <= 0) return 1;
    float light = 0, rest = 1, pixel_size = 1 / pixels_per_meter_at(view, depth);
    for (int i = 0; i < CASCADE_COUNT; i++) {
        if (depth >= sun.far_distances[i]) continue;
        ShadowPoint point = shadow_point(view, sun, i, position, normal);
        // A point that lies nearer than its cascade begins can be outside of the map. The next one is larger.
        if (any(point.place.xy <= 0) || any(point.place.xy >= 1)) continue;
        // Behind the last cascade everything is lit.
        float share = 1 - smoothstep(sun.blend_starts[i], sun.far_distances[i], depth);
        light += rest * share * soft_shadow(sun, maps, point, pixel_size);
        rest *= 1 - share;
        if (rest <= 0) break;
    }
    return light + rest;
}
