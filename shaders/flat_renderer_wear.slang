// Wear on the open faces of still models. Its patterns lie in the world, so a plain box needs no texture and no texture coordinates.
// Metal gets grain, dents and tarnish, upward faces the grit and the cracks of a ground, and everything else the pores and the cracks of concrete. Large dirt lies over all of it, and walls get streaks of rain and dirt at their foot.
// Formulas and numbers: 96Ems/SANG at 5d13ed9b, sang/gpu_wgsl_env.blood, `surface_apply`. The patterns are in wear_patterns.slang.
#include "flat_renderer_data.slang"
#include "flat_renderer_ground.slang"
#include "flat_renderer_surface.slang"
#include "samplers.slang"

// Metres above the ground, up to which rain throws dirt against a wall.
static const float WEAR_FOOT_HEIGHT = 1.6;

// How far the surface moves from this pixel to a neighbour along `way`. Of the two neighbours the one with the nearer depth lies on the same face.
[ForceInline] float3 step_on_face(int2 place, int2 way, float depth, float3 position) {
    int2 end = int2(view.size.xy) - 1, after = place + way, before = place - way;
    float depth_after = all(after <= end) ? surface_depth[uint2(after)] : 0, depth_before = all(before >= 0) ? surface_depth[uint2(before)] : 0;
    if (abs(depth_after - depth) <= abs(depth_before - depth)) return point_at(float2(after) + 0.5, max(depth_after, 1e-5)) - position;
    return position - point_at(float2(before) + 0.5, max(depth_before, 1e-5));
}

// The normal of the face, which no normal map turns (`ng` of SANG). A plain surface has it already. The lower bound of the depth is that of flat_renderer_edges.slang.
[ForceInline] float3 face_normal(SurfacePoint surface, int2 place, float3 normal) {
    if (!surface.has_material) return normal;
    float depth = surface_depth[uint2(place)];
    float3 face = cross(step_on_face(place, int2(0, 1), depth, surface.position), step_on_face(place, int2(1, 0), depth, surface.position));
    float size = length(face);
    if (size <= 0) return normal;
    return face * (sign(dot(face, normal)) / size);
}

// The surface with its wear. `pixel` is the place of the surface in the picture. The worn edges and joints of flat_renderer_edges.slang come first, because they measure with the normal of the face.
// `water` is what `walked_on` says of flat ground with a map. Everywhere else it is (0, 1).
[ForceInline] SurfacePoint worn(SurfacePoint surface, float2 pixel, out float2 water) {
    water = float2(0, 1);
    // The repeats in one metre, and the strengths of the colour, the roughness and the relief.
    float4 wear = settings.wear;
    if (all(wear.yzw <= 0) && ground_data.numbers.w <= 0) return surface;
    uint2 place = uint2(pixel);
    float3 normal = surface_normal[place].xyz;
    // What glows is a light and shows no wear.
    if ((uint(round(surface_material[place].a * 255)) & SURFACE_TAKES_WEAR) == 0 || surface.glow > 0 || dot(normal, normal) < 0.25) return surface;
    // The face chooses the pattern and the side from which it lies on the surface, or a normal map would tear both.
    normal = face_normal(surface, int2(place), normal);
    float3 position = surface.position;
    uint layer = surface.metallic > 0.35 ? WEAR_METAL : normal.y > 0.7 ? WEAR_GROUND : WEAR_CONCRETE;
    bool is_mapped = layer == WEAR_GROUND && on_ground_map(position, normal);
    if (!is_mapped && all(wear.yzw <= 0)) return surface;
    float3 facing = abs(normal);
    bool is_level = facing.y >= max(facing.x, facing.z), is_side = !is_level && facing.x > facing.z;
    float2 uv = is_level ? position.xz : is_side ? position.zy : position.xy;
    float3 right = is_side ? float3(0, 0, 1) : float3(1, 0, 0), ahead = is_level ? float3(0, 0, 1) : float3(0, 1, 0);
    // The mip level whose texels are as large as a pixel, with half of the way that a slanted face stretches it.
    float seen = max(abs(dot(normal, direction_to_eye(position))), 0.1);
    float level = log2(max(wear.x * WEAR_PATTERN_SIZE / pixels_per_meter_at(view_depth(position)), 1e-4)) - 0.5 * log2(seen);
    // The dirt is six times as large, 2.6 = log2(6).
    float4 dirt = sample_tile_layer(wear_patterns, uv * (wear.x / 6) + float2(0.37, 0.11), WEAR_DIRT, max(level - 2.6, 0));
    // Without this the same crack comes back after each repeat, which an eye near a wall sees. The large pattern chooses among eight places of the small one: Quilez, "Texture Repetition", technique 3, with its numbers.
    float choice = dirt.x * 8;
    float4 one = sample_tile_layer(wear_patterns, uv * wear.x + sin(float2(3, 7) * floor(choice)), layer, max(level, 0));
    float4 other = sample_tile_layer(wear_patterns, uv * wear.x + sin(float2(3, 7) * (floor(choice) + 1)), layer, max(level, 0));
    float4 pattern = lerp(one, other, smoothstep(0.2, 0.8, frac(choice) - 0.1 * dot(one - other, float4(1))));
    // On mapped ground the map says where the dirt is.
    if (is_mapped) dirt = float4(0.5);
    if (wear.y > 0) {
        float tone = (0.3 + 1.4 * pattern.z) * (0.76 + 0.48 * dirt.y);
        surface.color *= lerp(1, tone, wear.y);
        if (!is_level) {
            float foot = 1 - smoothstep(0, WEAR_FOOT_HEIGHT, position.y - settings.ground.x + (dirt.y - 0.5) * 1.2);
            surface.color *= 1 - wear.y * (0.3 * foot + 0.6 * max(dirt.z - 0.5, 0));
        }
        surface.color = saturate(surface.color);
    }
    if (wear.z > 0) surface.roughness = clamp(surface.roughness + wear.z * ((pattern.w - 0.5) * 0.7 + (dirt.y - 0.5) * 0.35), MIN_ROUGHNESS, 1);
    if (wear.w > 0) {
        float2 slope = (pattern.xy * 2 - 1) * wear.w;
        surface.normal = normalize(surface.normal - right * slope.x - ahead * slope.y);
    }
    if (is_mapped) surface = walked_on(surface, pattern.z - 0.5, water);
    return surface;
}
