// The picture that flat water mirrors. modules/rendering/flat_renderer/mirror.blood draws it with a camera below the water, so here `view` is that camera.
#include "flat_renderer_lighting.slang"
#include "flat_renderer_materials.slang"
#include "flat_renderer_sky.slang"
#include "flat_renderer_weather.slang"
#include "fullscreen.slang"
#include "model_rebuild.slang"
#include "sky_openness.slang"

// The water lies this much below or above its height, in meters, because it has waves. No source.
static const float MIRROR_MARGIN = 0.3;
// Waves hide the difference, and all directions take half of the time of this picture.
static const int MIRROR_SKY_STEP = 4;

// Tells if the picture shows water somewhere between two corners. In these vertex shaders alone `view` is the camera of the picture.
[ForceInline] bool shows_water(float2 low, float2 high) {
    for (int i = 0; i < 64; i++) {
        float2 place = lerp(low, high, (float2(i & 7, i >> 3) + 0.5) / 8);
        if (any(place < 0) || any(place > 1)) continue;
        float2 pixel = min(place * view.size.xy, view.size.xy - 1);
        // For each meter ahead.
        float3 way = point_at(pixel, view.near_distance) - view.eye.xyz;
        if (way.y >= 0) continue;
        float stored = mirror_scene_depth[uint2(pixel)], down = view.eye.y - mirror.x;
        if (stored <= 0 || view.near_distance / stored * -way.y > down - MIRROR_MARGIN) return true;
    }
    return false;
}

// Covers a block at the near end of the depth if no water is in it or near it. So the graphics card lights nothing there.
[shader("vertex")]
float4 mirror_block_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) : SV_Position {
    float2 size = 1 / mirror.zw, low = float2(k % uint(mirror.z), k / uint(mirror.z)) * size;
    // The mirror is upside down.
    float2 seen = float2(low.x, 1 - low.y - size.y);
    if (shows_water(seen, seen + size) || shows_water(seen - mirror.y, seen + size + mirror.y)) return float4(0, 0, 0, 1);
    float2 corner = low + size * float2(i & 1, i >> 1);
    return float4(corner.x * 2 - 1, 1 - corner.y * 2, 1, 1);
}

// Far below 0, so that a filter that touches such a block still says so.
[shader("fragment")]
float4 mirror_block_fs() : SV_Target { return float4(0, 0, 0, -1e4); }

// The light of a solid thing, with the mist between it and the water. The lake adds the rest of the mist.
[ForceInline] float4 mirrored_light(SurfacePoint surface, float3 own) {
    Open sky = sky_around(mirror_sky_depths, surface.position, surface.normal, MIRROR_SKY_STEP);
    surface = weathered(surface, sky.all);
    ReflectedLight sum = reflected_light(surface, direction_to_eye(surface.position), sky, float2(1), 0, true);
    float3 color = diffuse_color(surface) * sum.diffuse + sum.shine + surface.color * surface.glow * settings.glow_strength + own;
    float3 ray = surface.position - view.eye.xyz;
    float way = length(ray) * saturate((surface.position.y - mirror.x) / max(ray.y, 1e-4));
    float3 behind = mist_light(ray);
    return float4(lerp(behind, color, mist_kept(way)), 1 / (1 + way));
}

[shader("fragment")]
float4 mirror_fs(TransparentV in) : SV_Target { return mirrored_light(rebuilt_point(surface_point(in.p, normalize(in.n), float4(in.color, in.material), is_character(in.flags)), in.flags), rebuilt_light(in.emissive, in.p, in.flags)); }

[shader("fragment")]
float4 textured_mirror_fs(TexturedTransparentVertex in) : SV_Target {
    return mirrored_light(rebuilt_point(surface_point(in.position, normalize(in.normal), textured_tint(in.uv, float4(in.color, in.material)), is_character(in.flags)), in.flags), rebuilt_light(in.emissive, in.position, in.flags));
}

[shader("fragment")]
float4 material_mirror_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    BlendedPoint point = blended_point(in, is_behind);
    float4 color = mirrored_light(point.surface, given_light(in));
    if (point.is_cut) discard;
    return color;
}

[shader("fragment")]
float4 mirror_sky_fs(Full in) : SV_Target {
    float3 direction = normalize(point_at(in.at.xy, view.near_distance) - view.eye.xyz);
    return float4(sky_without_sun(direction, view.pixels_per_meter_at_1m), 0);
}
