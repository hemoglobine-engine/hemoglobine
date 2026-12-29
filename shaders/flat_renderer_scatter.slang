// Light that goes through a body and comes out at the point that the eye sees: through the skin of a person, and through a material with a thickness and a diffuse transmission.
// The shadow maps say how many meters of the body lie between the point and the light (Jimenez and others, "Real-Time Realistic Skin Translucency", IEEE Computer Graphics and Applications 30(4), 2010).
#include "flat_renderer_data.slang"
#include "flat_renderer_lamps.slang"
#include "flat_renderer_sun.slang"

// Jensen and others, "A Practical Model for Subsurface Light Transport", SIGGRAPH 2001, table 1, row "Skin1": reduced scattering and absorption for red, green and blue, in 1/mm.
static const float3 SKIN_REDUCED_SCATTERING = float3(0.74, 0.88, 1.01), SKIN_ABSORPTION = float3(0.032, 0.17, 0.48);
static const float MILLIMETERS_PER_METER = 1000;

// The effective transport coefficient of the same paper, section 2, in 1/m.
[ForceInline] float3 skin_extinction() { return sqrt(3 * SKIN_ABSORPTION * (SKIN_ABSORPTION + SKIN_REDUCED_SCATTERING)) * MILLIMETERS_PER_METER; }

// A person writes only the first two targets, so the cleared material target has no flag. `PERSON_SKIN_SHINE` comes from the header of `flat_renderer`.
[ForceInline] bool is_person_skin(uint2 place) {
    if (uint(round(surface_tint[place].a * 255)) != PERSON_SKIN_SHINE) return false;
    return (uint(round(surface_material[place].a * 255)) & (SURFACE_HAS_MOTION | SURFACE_HAS_MATERIAL | SURFACE_STANDS_STILL)) == 0;
}

// The meters between the point and the first surface that the sun sees on the way to it. Below zero no map holds such a surface.
// It takes the nearest of the four texels around the point, as `add_blockers` in shadows.slang reads them: a path that is too long only makes the light darker, and one that is too short lets light through a wall.
[ForceInline] float sun_path(float3 position, float depth) {
    float path = -1;
    bool is_found = false;
    for (int i = 0; i < CASCADE_COUNT; i++) {
        if (is_found || depth >= sun.far_distances[i]) continue;
        float3 place = shadow_map_point(sun.cascades[i].to_map, position);
        if (any(place.xy <= 0) || any(place.xy >= 1)) continue;
        float4 depths = gather_layer_depths(sun_still_maps, place.xy, i);
        if (sun.cascades[i].has_moving > 0) depths = max(depths, gather_layer_depths(sun_moving_maps, place.xy, i));
        path = (max(max(depths.x, depths.y), max(depths.z, depths.w)) - place.z) * sun.cascades[i].depth;
        is_found = true;
    }
    return path;
}

// The same for a lamp with shadow tiles. The tile and the place in it are those of `lamp_open` and `lamp_share` in lighting.slang, where a tile stores LIGHT_SHADOW_NEAR divided by the distance along its axis.
[ForceInline] float lamp_path(LightData light, float3 position) {
    float3 from_light = position - light.shadow_position.xyz, magnitude = abs(from_light);
    float number = light.first_tile;
    if (light.direction_cone.w == LIGHT_NO_CONE) {
        if (magnitude.y >= magnitude.x && magnitude.y >= magnitude.z) {
            if (from_light.y > 0 && (light.flags & LIGHT_OMNIDIRECTIONAL) == 0) return -1;
            number += from_light.y > 0 ? 5 : 0;
        } else if (magnitude.x >= magnitude.z) {
            number += from_light.x > 0 ? 1 : 2;
        } else {
            number += from_light.z > 0 ? 3 : 4;
        }
    }
    ShadowTile tile = lamp_tiles[uint(number)];
    float distance = dot(from_light, tile.forward.xyz);
    if (distance < 2 * LIGHT_SHADOW_NEAR) return -1;
    float2 uv = float2(dot(from_light, tile.right.xyz), dot(from_light, tile.down.xyz)) / distance + 0.5;
    if (any(uv <= 0) || any(uv >= 1)) return -1;
    float uv_texel = light.shadow_texel, tile_size = 1 / (uv_texel * LIGHT_PAGE_SIZE);
    float2 place = float2(tile.right.w, tile.down.w) + clamp(uv, uv_texel, 1 - uv_texel) * tile_size;
    int page = int(tile.forward.w);
    float4 depths = gather_layer_depths(lamp_still_map, place, page);
    if (tile.forward.w > float(page)) depths = max(depths, gather_layer_depths(lamp_moving_map, place, page));
    float nearest = max(max(depths.x, depths.y), max(depths.z, depths.w));
    if (nearest <= 0) return -1;
    return (distance - LIGHT_SHADOW_NEAR / nearest) * length(from_light) / distance;
}

// What one light gives from behind. `to_light` has the length 1, and `color` is the light without its shadow, because the path takes the place of the shadow.
// Khronos glTF Sample Renderer, pbr.frag, `l_diffuse_btdf`, with the absorption of KHR_materials_volume over the path. `extinction` counts in 1/m.
[ForceInline] float3 light_through(float3 normal, float3 to_light, float3 color, float3 extinction, float path) {
    float back = -dot(normal, to_light);
    if (back <= 0 || path < 0) return float3(0);
    return color * back * exp(-extinction * path);
}

// The light of the sun and of the lamps that comes through a body to a point on it. The caller multiplies it with the colour of the surface.
// `fallback` is the path in meters where no shadow map holds a surface in front of the point. Below zero such a light gives nothing.
[ForceInline] float3 scattered_light(float3 position, float3 normal, float3 extinction, float fallback, bool is_character) {
    if (settings.subsurface <= 0) return float3(0);
    float3 sum = float3(0);
    if (dot(normal, view.sun.xyz) < 0) {
        float path = view.shadow_strength > 0 ? sun_path(position, view_depth(position)) : -1;
        sum += light_through(normal, view.sun.xyz, sky_colors.sun.rgb * light_under_clouds(position), extinction, path > 0 ? path : fallback);
    }
    if (lamps.count >= 1) {
        uint cluster = lamp_cluster_at(position), end = lamp_lists[cluster + 1];
        for (uint i = lamp_lists[cluster]; i < end; i++) {
            LightData lamp = lamp_rows[lamp_lists[i]];
            if (!receives_lamp(lamp, is_character)) continue;
            float3 from_lamp = position - lamp.position_range.xyz;
            float distance = length(from_lamp);
            if (distance >= lamp.position_range.w) continue;
            // The same lower bound as in `add_lamps`.
            float3 to_lamp = -from_lamp / max(distance, 1e-4);
            if (dot(normal, to_lamp) >= 0) continue;
            float3 color = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, from_lamp, distance);
            if (lamp.panel.w != 0) {
                if (dot(from_lamp, lamp.direction_cone.xyz) <= 0) continue;
                Panel p = emitting_face(lamp, -from_lamp);
                color *= panel_solid_angle(p) / p.area;
            } else color /= distance * distance + lamp.color.w;
            float path = lamp.shadow_position.w > 0 ? lamp_path(lamp, position) : -1;
            sum += light_through(normal, to_lamp, color, extinction, path > 0 ? path : fallback);
        }
    }
    return sum * settings.subsurface;
}
