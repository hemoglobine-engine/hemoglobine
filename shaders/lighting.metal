// lighting.slang holds the same for the shaders in Slang: change both.
// All that the lights of a frame need. Each lamp has a row, each cluster has a list of rows, and each view of a lamp has a tile in the shadow map.
struct Lamps { constant LightGrid& grid; const device LightData* rows; const device uint* lists; const device ShadowTile* tiles; depth2d_array<float> still_map; depth2d_array<float> moving_map; };
#define LAMPS (Lamps{ lamps, lamp_rows, lamp_lists, lamp_tiles, lamp_still_map, lamp_moving_map })

// The number of the list for a point of the picture. `place` goes from 0 to 1 to the right and down, and modules/rendering/lighting/clusters.blood makes the lists.
static inline uint lamp_cluster(constant LightGrid& grid, float2 place, float depth) {
    float3 cluster = clamp(floor(float3(place * LIGHT_CLUSTERS.xy, log2(max(depth, 1e-4)) * grid.slice_scale + grid.slice_offset)), 0, LIGHT_CLUSTERS - 1);
    return uint(cluster.x + LIGHT_CLUSTERS.x * (cluster.y + LIGHT_CLUSTERS.y * cluster.z));
}

// `Light.tile_axes` in modules/rendering/lighting/lamp_shadows.blood has the same order of the faces.
[[gnu::noinline]] static float lamp_open(Lamps lamps, LightData light, float3 position) {
    float3 from_light = position - light.shadow_position.xyz, magnitude = abs(from_light);
    float number = light.first_tile;
    if (light.direction_cone.w == LIGHT_NO_CONE) {
        if (magnitude.y >= magnitude.x && magnitude.y >= magnitude.z) {
            if (from_light.y > 0 && light.is_omnidirectional < 0.5) return 1;
            number += from_light.y > 0 ? 5 : 0;
        } else if (magnitude.x >= magnitude.z) {
            number += from_light.x > 0 ? 1 : 2;
        } else {
            number += from_light.z > 0 ? 3 : 4;
        }
    }
    ShadowTile tile = lamps.tiles[uint(number)];
    float distance = dot(from_light, tile.forward.xyz);
    if (distance < 2 * LIGHT_SHADOW_NEAR) return 1;
    float2 uv = float2(dot(from_light, tile.right.xyz), dot(from_light, tile.down.xyz)) / distance + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return 1;
    float uv_texel = light.shadow_texel, texel = 2 * distance * light.shadow_tan_half * uv_texel, reference_depth = LIGHT_SHADOW_NEAR / max(distance - 0.03 - 1.5 * texel, LIGHT_SHADOW_NEAR);
    float step = max(uv_texel, 0.018 / (distance * light.shadow_tan_half)), tile_size = 1 / (uv_texel * LIGHT_PAGE_SIZE), visibility = 0;
    constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    uint page = uint(tile.forward.w);
    bool has_moving = tile.forward.w > float(page);
    for (int i = 0; i < 16; i++) {
        float2 sample_offset = (float2(i & 3, i >> 2) - 1.5) * step, place = float2(tile.right.w, tile.down.w) + clamp(uv + sample_offset, uv_texel, 1 - uv_texel) * tile_size;
        float share = lamps.still_map.sample_compare(shadow_sampler, place, page, reference_depth);
        visibility += has_moving ? min(share, lamps.moving_map.sample_compare(shadow_sampler, place, page, reference_depth)) : share;
    }
    return mix(1.0f, visibility / 16, light.shadow_position.w);
}

static inline float lamp_attenuation(LightData light, float3 from_light, float distance) {
    float squared_share = distance * distance / (light.position_range.w * light.position_range.w), attenuation = saturate(1 - squared_share * squared_share);
    attenuation *= attenuation;
    if (light.direction_cone.w == LIGHT_NO_CONE) return attenuation;
    float cone_share = (1 - max(dot(from_light / max(distance, 1e-4), light.direction_cone.xyz), light.direction_cone.w)) / (1 - light.direction_cone.w);
    return cone_share >= 1 ? 0 : attenuation * (1 - pow(max(cone_share, 1e-4), 0.6));
}

// The light of a lamp that reaches a surface, but for its color, its shadow and its end at the range.
// `direction` leads to the point of the lamp that the surface mirrors. `shine_share` makes the highlight of a large lamp as weak as it is large, so that no light is added.
struct LampReflection { float irradiance; float3 direction; float shine_share; };

// Lamps with a size, by the representative point of Karis, "Real Shading in Unreal Engine 4", course notes of SIGGRAPH 2013, equations 9 to 20. In equation 11 the notes have the wrong sign for the way to the ray.
// `alpha` is the squared roughness.
static inline LampReflection lamp_reflection(LightData light, float3 normal, float3 to_eye, float3 to_light, float alpha) {
    float3 mirror = reflect(-to_eye, normal), half_tube = light.half_tube.xyz, nearest = to_light;
    float softening = light.color.w, radius = light.half_tube.w, half_length = length(half_tube), distance = length(to_light);
    LampReflection result = { saturate(dot(normal, to_light) / max(distance, 1e-4)) / (distance * distance + softening), to_light, 1 };
    if (half_length > 0) {
        float3 first = to_light - half_tube, last = to_light + half_tube, tube = 2 * half_tube;
        float first_distance = max(length(first), 1e-4), last_distance = max(length(last), 1e-4);
        result.irradiance = 2 * saturate(0.5 * dot(normal, first) / first_distance + 0.5 * dot(normal, last) / last_distance) / (first_distance * last_distance + dot(first, last) + 2 * softening);
        float along = dot(mirror, tube);
        nearest = first + saturate((dot(mirror, first) * along - dot(first, tube)) / max(dot(tube, tube) - along * along, 1e-6)) * tube;
        // The half length of a tube takes the place of the radius.
        result.shine_share *= alpha / saturate(alpha + half_length / (3 * max(length(nearest), 1e-4)));
    }
    if (radius > 0) {
        float3 to_ray = dot(nearest, mirror) * mirror - nearest;
        float widened = alpha / saturate(alpha + radius / (3 * max(length(nearest), 1e-4)));
        result.shine_share *= widened * widened;
        nearest += to_ray * saturate(radius / max(length(to_ray), 1e-6));
    }
    result.direction = nearest / max(length(nearest), 1e-4);
    return result;
}
