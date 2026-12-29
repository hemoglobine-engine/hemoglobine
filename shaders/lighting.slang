#include "samplers.slang"
#include "area_lights.slang"

// Only surfaces marked by a character draw can take a restricted lamp.
[ForceInline] bool receives_lamp(LightData lamp, bool is_character) {
    return is_character || (lamp.flags & LIGHT_CHARACTERS_ONLY) == 0;
}

// The number of the list for a point of the picture. `place` goes from 0 to 1 to the right and down, and modules/rendering/lighting/clusters.blood makes the lists.
[ForceInline] uint lamp_cluster(float2 place, float depth) {
    float3 cluster = clamp(floor(float3(place * LIGHT_CLUSTERS.xy, log2(max(depth, 1e-4)) * lamps.slice_scale + lamps.slice_offset)), 0, LIGHT_CLUSTERS - 1);
    return uint(cluster.x + LIGHT_CLUSTERS.x * (cluster.y + LIGHT_CLUSTERS.y * cluster.z));
}

// A grid of 4 x 4 points, in steps from its middle. First come its corners and two points near the middle.
static const float2 GRID[16] = {
    float2(-1.5, -1.5), float2(1.5, -1.5), float2(-1.5, 1.5), float2(1.5, 1.5), float2(-0.5, -0.5), float2(0.5, 0.5), float2(-0.5, -1.5), float2(0.5, -1.5),
    float2(-1.5, -0.5), float2(0.5, -0.5), float2(1.5, -0.5), float2(-1.5, 0.5), float2(-0.5, 0.5), float2(1.5, 0.5), float2(-0.5, 1.5), float2(0.5, 1.5)
};

// The share of the light at one point of a tile.
[ForceInline] float lamp_share(ShadowTile tile, float2 uv, int page, float reference_depth, float uv_texel, float tile_size, bool has_moving) {
    float2 place = float2(tile.right.w, tile.down.w) + clamp(uv, uv_texel, 1 - uv_texel) * tile_size;
    float share = compare_layer_depth(lamp_still_map, place, page, reference_depth);
    if (has_moving) share = min(share, compare_layer_depth(lamp_moving_map, place, page, reference_depth));
    return share;
}

// The mean of the grid around `uv`. `has_moving` and `is_quick` are constants for each call: a graphics card would otherwise read both maps for each point, although most tiles have nothing that moves.
[ForceInline] float lamp_shares(ShadowTile tile, float2 uv, float step, int page, float reference_depth, float uv_texel, float tile_size, bool has_moving, bool is_quick) {
    float visibility = 0;
    // The corners alone, moved in so far that their bilinear filters still meet. No source for the number.
    if (is_quick) {
        [ForceUnroll] for (int i = 0; i < 4; i++) visibility += lamp_share(tile, uv + GRID[i] * 0.6 * step, page, reference_depth, uv_texel, tile_size, has_moving);
        return visibility / 4;
    }
    // Most points lie in the full light or in the full shadow. There the first six say it all: a straight edge that crosses the grid parts its corners, and something thin meets the middle.
    [ForceUnroll] for (int i = 0; i < 6; i++) visibility += lamp_share(tile, uv + GRID[i] * step, page, reference_depth, uv_texel, tile_size, has_moving);
    if (visibility <= 0) return 0;
    if (visibility >= 6) return 1;
    [ForceUnroll] for (int i = 6; i < 16; i++) visibility += lamp_share(tile, uv + GRID[i] * step, page, reference_depth, uv_texel, tile_size, has_moving);
    return visibility / 16;
}

// Percentage-closer soft shadows (Fernando, 2005). All offsets are local to one face.
// In reversed perspective depth, near / z varies linearly across a plane in tile UV.
struct LampReceiver {
    float2 uv, slope;
    float depth, reference, texel, tile_size;
    int page;
};

[ForceInline] float2 lamp_tap(LampReceiver p, float2 offset) {
    // Leave room for both texels of a gather or bilinear comparison, even at a cube seam.
    return clamp(p.uv + offset, p.texel, 1 - p.texel);
}

[ForceInline] float lamp_reference(LampReceiver p, float2 tap) {
    return saturate(p.reference + dot(p.slope, tap - p.uv));
}

[ForceInline] void lamp_blockers(ShadowTile tile, LampReceiver p, float2 offset, float nearest, bool moving, inout float sum, inout float count) {
    float2 tap = lamp_tap(p, offset);
    float2 place = float2(tile.right.w, tile.down.w) + tap * p.tile_size;
    float4 depths = gather_layer_depths(lamp_still_map, place, p.page);
    if (moving) depths = max(depths, gather_layer_depths(lamp_moving_map, place, p.page));
    // Reject the receiver itself on sloping floors and the empty depth of zero.
    float4 hit = select(depths > max(nearest, lamp_reference(p, tap)), float4(1), float4(0));
    sum += dot(hit, LIGHT_SHADOW_NEAR / max(depths, p.depth));
    count += dot(hit, float4(1));
}

[ForceInline] float soft_lamp(ShadowTile tile, LampReceiver p, float distance, float radius_uv, bool moving, bool quick) {
    // From similar triangles the widest penumbra belongs to a blocker at the near plane.
    // Bound both search and filter to 32 texels. No source for the cap or ring schedule.
    float limit = min(32 * p.texel, radius_uv * (distance - LIGHT_SHADOW_NEAR) / LIGHT_SHADOW_NEAR);
    float sum = 0, count = 0;
    lamp_blockers(tile, p, float2(0), p.depth, moving, sum, count);
    // At the next ring only accept blockers whose projected penumbra reaches the previous ring.
    // Inverting radius_uv * (distance / blocker - 1) gives the minimum reversed depth.
    const float growth = 3;
    for (float ring = 2 * p.texel; ring < growth * limit; ring *= growth) {
        float r = min(ring, limit);
        float nearest = ring == 2 * p.texel ? p.depth : p.depth * (1 + ring / (growth * radius_uv));
        float2 offset = float2(r, 0);
        [ForceUnroll] for (int i = 0; i < 4; ++i) {
            lamp_blockers(tile, p, offset, nearest, moving, sum, count);
            if (!quick) lamp_blockers(tile, p, (offset + float2(-offset.y, offset.x)) / sqrt(2.0), nearest, moving, sum, count);
            offset = float2(-offset.y, offset.x);
        }
    }
    if (count == 0) return 1;
    float blocker = sum / count;
    float width = min(limit, radius_uv * (distance - blocker) / blocker);
    if (width <= p.texel) return lamp_share(tile, p.uv, p.page, p.reference, p.texel, p.tile_size, moving);

    // Equal areas on a disk, a golden angle between taps. Fixed orientation avoids temporal noise.
    // Fernando uses 64 comparisons. Start Quick at the existing GRID budget of 16.
    // For wider disks allow one comparison per texel of diameter, up to the same limit.
    // No source for this sampling density.
    const float angle = 3.141592653589793 * (3 - sqrt(5.0));
    float2 turn = float2(cos(angle), sin(angle)), direction = float2(1, 0);
    int samples = quick ? clamp(int(ceil(2 * width / p.texel)), 16, 64) : 64;
    float visibility = 0;
    for (int i = 0; i < samples; ++i) {
        float2 tap = lamp_tap(p, direction * (width * sqrt((i + 0.5) / samples)));
        visibility += lamp_share(tile, tap, p.page, lamp_reference(p, tap), p.texel, p.tile_size, moving);
        direction = direction.x * turn + direction.y * float2(-turn.y, turn.x);
    }
    return visibility / samples;
}

// `Light.tile_axes` in modules/rendering/lighting/lamp_shadows.blood has the same order of the faces.
[ForceInline] float lamp_open(LightData light, float3 position, bool is_quick = false, float3 normal = float3(0)) {
    float3 from_light = position - light.shadow_position.xyz, magnitude = abs(from_light);
    float number = light.first_tile;
    if (light.direction_cone.w == LIGHT_NO_CONE) {
        if (magnitude.y >= magnitude.x && magnitude.y >= magnitude.z) {
            if (from_light.y > 0 && (light.flags & LIGHT_OMNIDIRECTIONAL) == 0) return 1;
            number += from_light.y > 0 ? 5 : 0;
        } else if (magnitude.x >= magnitude.z) {
            number += from_light.x > 0 ? 1 : 2;
        } else {
            number += from_light.z > 0 ? 3 : 4;
        }
    }
    ShadowTile tile = lamp_tiles[uint(number)];
    float distance = dot(from_light, tile.forward.xyz);
    if (distance < 2 * LIGHT_SHADOW_NEAR) return 1;
    float2 uv = float2(dot(from_light, tile.right.xyz), dot(from_light, tile.down.xyz)) / distance + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return 1;
    float uv_texel = light.shadow_texel, tile_size = 1 / (uv_texel * LIGHT_PAGE_SIZE), visibility;
    int page = int(tile.forward.w);
    [branch] if (light.half_tube.w > 0) {
        float depth = LIGHT_SHADOW_NEAR / distance;
        float span = 2 * light.shadow_tan_half;
        // Tile axes are scaled by 1/span. Intersect each sample ray with the tangent plane.
        // Fog has no surface normal. Limit grazing slopes as for the sun in shadows.slang.
        float2 across = float2(dot(tile.right.xyz, normal), dot(tile.down.xyz, normal));
        float2 slope = -LIGHT_SHADOW_NEAR * span * span * across / max(-dot(normal, from_light), distance / 6);
        // Cover one texel of depth variation and one texel of relative bias (no source).
        float reference = depth + uv_texel * (depth + abs(slope.x) + abs(slope.y));
        LampReceiver p = { uv, slope, depth, reference, uv_texel, tile_size, page };
        float radius_uv = light.half_tube.w / (distance * span);
        [branch] if (tile.forward.w > float(page)) visibility = soft_lamp(tile, p, distance, radius_uv, true, is_quick);
        else visibility = soft_lamp(tile, p, distance, radius_uv, false, is_quick);
    } else {
        float texel = 2 * distance * light.shadow_tan_half * uv_texel, reference_depth = LIGHT_SHADOW_NEAR / max(distance - 0.03 - 1.5 * texel, LIGHT_SHADOW_NEAR);
        float step = max(uv_texel, 0.018 / (distance * light.shadow_tan_half));
        [branch] if (tile.forward.w > float(page)) visibility = lamp_shares(tile, uv, step, page, reference_depth, uv_texel, tile_size, true, is_quick);
        else visibility = lamp_shares(tile, uv, step, page, reference_depth, uv_texel, tile_size, false, is_quick);
    }
    return lerp(1, visibility, light.shadow_position.w);
}

[ForceInline] float lamp_attenuation(LightData light, float3 from_light, float distance) {
    float squared_share = distance * distance / (light.position_range.w * light.position_range.w), attenuation = saturate(1 - squared_share * squared_share);
    attenuation *= attenuation;
    if (light.panel.w != 0 && dot(from_light, light.direction_cone.xyz) <= 0) return 0;
    if (light.direction_cone.w == LIGHT_NO_CONE) return attenuation;
    float cone_share = (1 - max(dot(from_light / max(distance, 1e-4), light.direction_cone.xyz), light.direction_cone.w)) / (1 - light.direction_cone.w);
    return cone_share >= 1 ? 0 : attenuation * (1 - pow(max(cone_share, 1e-4), 0.6));
}

// The light of a lamp that reaches a surface, but for its color, its shadow and its end at the range.
// `direction` leads to the point of the lamp that the surface mirrors. `shine_share` makes the highlight of a large lamp as weak as it is large, so that no light is added.
struct LampReflection { float irradiance; float3 direction; float shine_share; };

// Lamps with a size, by the representative point of Karis, "Real Shading in Unreal Engine 4", course notes of SIGGRAPH 2013, equations 9 to 20. In equation 11 the notes have the wrong sign for the way to the ray.
// `alpha` is the squared roughness.
[ForceInline] LampReflection lamp_reflection(LightData light, float3 normal, float3 to_eye, float3 to_light, float alpha) {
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
