// One ingredient of the picture alone, straight from the targets of the surfaces and the maps of the sun. No exposure, bloom, film, grain or antialiasing comes into it.
// A direction, a metal, a roughness and a share of the sun are the bytes of the screen themselves: byte / 255 gives the value back. A colour and a distance go through the curve of the screen (SANG, sang/gpu_wgsl_post.blood, `debug_view`, which leaves that to an sRGB target), so a distance has more steps near the camera.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"
#include "flat_renderer_stored_light.slang"
#include "fullscreen.slang"
#include "shadows.slang"

// The other textures are those of the surface. The numbers follow `Renderer.draw_debug_view` in modules/rendering/flat_renderer/debug_views.blood.
[[vk::binding(3, 1)]] Texture2D<float4> glow_picture : register(t3);

// A bright glow keeps its shape at this share of its strength (SANG, sang/gpu_hdr.blood, `GPU_DEBUG_EMISSIVE`).
static const float GLOW_SHARE_SHOWN = 0.25;

// Near is dark and far is light. `share` is the part of the way to the distance that counts as far.
[ForceInline] float3 distance_shown(float share) { return to_srgb(float3(saturate(share))); }

// The maps of the four cascades side by side, from the nearest one on the left to the farthest one on the right. What stands nearer to the sun is darker, and a place that throws no shadow is white.
[ForceInline] float3 sun_maps_shown(float2 at) {
    float side = floor(min(output_size.x / CASCADE_COUNT, output_size.y));
    float2 place = at - 0.5 * (output_size.xy - float2(side * CASCADE_COUNT, side));
    int cascade = int(floor(place.x / side));
    float2 inside = place - float2(cascade * side, 0);
    // A dark line stands between two maps.
    if (cascade < 0 || cascade >= CASCADE_COUNT || inside.y < 0 || inside.y >= side || inside.x < 1) return float3(0);
    float4 depths = gather_layer_depths(sun_still_maps, inside / side, cascade);
    if (sun.cascades[cascade].has_moving > 0) depths = max(depths, gather_layer_depths(sun_moving_maps, inside / side, cascade));
    // A map also looks far towards the sun, for things that throw a shadow from there. What takes the shadow lies in a ball as wide as the map, at its far end (`CascadePlace.depth`). So these meters take all greys, and what stands nearer to the sun is black.
    float width = sun.cascades[cascade].texel / sun.uv_texel;
    return distance_shown(1 - max(max(depths.x, depths.y), max(depths.z, depths.w)) * sun.cascades[cascade].depth / width);
}

// How much of the sun reaches the surface, without the clouds. A surface that faces away from the sun gets nothing. The edge is that of `add_sun` in flat_renderer_sun.slang.
[ForceInline] float sun_share(SurfacePoint surface) {
    float facing = dot(surface.normal, view.sun.xyz);
    if (facing <= 0) return 0;
    return sunlight(surface.position, surface.normal, view_depth(surface.position)) * smoothstep(0.0, 0.08, facing);
}

// What a standard screen gets.
[ForceInline] float3 ingredient_at(float2 at) {
    uint kind = debug_view.kind;
    if (kind == DEBUG_VIEW_SHADOW_MAP) return sun_maps_shown(at);
    // The targets can be smaller than the picture. One of their pixels stays one colour, because a mix of two values is the value of no surface.
    uint2 place = min(uint2(at * output_size.zw * view.size.xy), uint2(view.size.xy) - 1);
    float depth = surface_depth[place];
    bool is_sky = depth <= 0;
    // The end of the last cascade is as far as the engine looks at anything in detail. A camera with a perspective has no far end of its own.
    if (kind == DEBUG_VIEW_DEPTH) return distance_shown(is_sky ? 1.0 : camera_distance(depth) / sun.far_distances[CASCADE_COUNT - 1]);
    // Convert either projection to metres before using the isometric range.
    if (kind == DEBUG_VIEW_ISOMETRIC_DEPTH) return distance_shown(is_sky ? 1.0 : camera_distance(depth) / debug_view.isometric_far);
    // Glow models are in a picture of their own. Other models have a glow at their vertices.
    float3 glow = glow_picture[place].rgb;
    if (is_sky) return kind == DEBUG_VIEW_GLOW ? to_srgb(glow * GLOW_SHARE_SHOWN) : float3(kind == DEBUG_VIEW_SUN_SHADOW ? 1.0 : 0.0);
    SurfacePoint surface = read_surface(float2(place) + 0.5, depth);
    if (kind == DEBUG_VIEW_GLOW) return to_srgb((glow + (surface.color * surface.glow + surface.emission) * settings.glow_strength) * GLOW_SHARE_SHOWN);
    if (kind == DEBUG_VIEW_DIRECTION) return surface.normal * 0.5 + 0.5;
    if (kind == DEBUG_VIEW_BASE_COLOR) return to_srgb(surface.color);
    if (kind == DEBUG_VIEW_METAL) return float3(surface.metallic);
    if (kind == DEBUG_VIEW_ROUGHNESS) return float3(surface.roughness);
    if (kind == DEBUG_VIEW_STORED_LIGHT) {
        // SANG's volume view (sang/gpu_wgsl_lighting.blood, view 10) shows only the stored diffuse light on this surface.
        ReflectedLight stored = { float3(0), float3(0) };
        add_stored_light(stored, surface, direction_to_eye(surface.position), true);
        return to_srgb(stored.diffuse * surface.color);
    }
    return float3(sun_share(surface));
}

[shader("fragment")]
float4 debug_view_fs(Full in) : SV_Target { return float4(saturate(ingredient_at(in.at.xy)), 1); }

// For a linear display. The same colours as on a standard screen, with white at the brightness of paper.
[shader("fragment")]
float4 debug_view_linear_fs(Full in) : SV_Target { return float4(to_linear(saturate(ingredient_at(in.at.xy))) * debug_view.paper, 1); }
