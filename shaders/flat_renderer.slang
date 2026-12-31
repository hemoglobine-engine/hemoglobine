#include "flat_renderer_lighting.slang"
#include "flat_renderer_near.slang"
#include "probe_light.slang"
#include "flat_renderer_fog.slang"
#include "flat_renderer_instance_light.slang"
#include "flat_renderer_sky.slang"
#include "flat_renderer_weather.slang"
#include "flat_renderer_edges.slang"
#include "flat_renderer_wear.slang"
#include "fullscreen.slang"
#include "model_placement.slang"
#include "model_rebuild.slang"
#include "model_textures.slang"
#include "instance_effects.slang"
#include "flat_renderer_outlines.slang"
#include "flat_renderer_materials.slang"
#include "flat_renderer_scan.slang"
#include "flat_renderer_lamp_glow.slang"
#include "flat_renderer_surroundings.slang"
#include "flat_renderer_reflections.slang"

// The alpha stays 0 until something is drawn over the light, so that the antialiasing knows where that is.
// Both flags are constants for each call, so each entry point below holds only what its frames need. `LightPipelines` in modules/rendering/flat_renderer/light_pipelines.blood chooses one.
[ForceInline] float4 light_at(float2 pixel, bool has_materials, bool is_quick) {
    float depth = surface_depth[uint2(pixel)];
    if (depth <= 0) {
        float4 volume = fog_to_sky(pixel);
        return float4(sky_behind(pixel) * volume.a + volume.rgb, 0);
    }
    SurfacePoint surface;
    if (has_materials) surface = read_surface(pixel, depth);
    else surface = read_plain_surface(pixel, depth);
    Open sky = open_sky_at(pixel, surface);
    float coverage;
    float3 bounced = probe_indirect(surface.position, surface.normal, coverage);
    float pool;
    float2 floor_water;
    surface = worn(edged(surface, pixel), pixel, floor_water);
    float3 color = lit_color(weathered(surface, sky.all, ground_at(uint2(pixel)), floor_water, pool), sky, leaf_transmission(surface_normal[uint2(pixel)].w), nearby_visibility(pixel, depth), bounced, coverage, is_quick, is_person_skin(uint2(pixel)));
    return float4(fogged(float4(color, 1), surface.position).rgb, 0);
}

[shader("fragment")] float4 light_fs(Full in) : SV_Target { return light_at(in.at.xy, true, false); }
[shader("fragment")] float4 quick_light_fs(Full in) : SV_Target { return light_at(in.at.xy, true, true); }
[shader("fragment")] float4 plain_light_fs(Full in) : SV_Target { return light_at(in.at.xy, false, false); }
[shader("fragment")] float4 plain_quick_light_fs(Full in) : SV_Target { return light_at(in.at.xy, false, true); }

struct EmissionVertex { float4 at : SV_Position; float3 position : POSITION; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; nointerpolation uint flags : FLAGS; };

[shader("vertex")]
EmissionVertex emission_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    float3 normal;
    EmissionVertex out;
    out.position = placed(instance, verts[i], normal);
    out.at = to_clip(out.position);
    // Two shaders can round differently, so this surface lies a little in front of the lit one.
    out.at.z *= 1.00002;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    out.flags = instance_flags(instance);
    return out;
}

[shader("fragment")]
float4 emission_fs(EmissionVertex in) : SV_Target { return fogged(instance_light(in.position, rebuilt_light(in.emissive, in.position, in.flags), in.flash), in.position); }

// For flat_renderer_debug_views.slang.
[shader("fragment")]
float4 glow_alone_fs(EmissionVertex in) : SV_Target { return float4(rebuilt_light(in.emissive, in.position, in.flags), 0); }

struct TransparentV { float4 at : SV_Position; float3 p : POSITION; float3 n : NORMAL; float3 color : COLOR; nointerpolation float material : MATERIAL; nointerpolation float opacity : OPACITY; nointerpolation uint flags : FLAGS; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
TransparentV transparent_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand s = stands[shown[k]];
    TransparentV o;
    o.p = placed(s, verts[i], o.n);
    o.at = to_clip(o.p);
    float4 own = unpackUnorm4x8ToFloat(tints[i]);
    o.color = own.rgb * unpackUnorm4x8ToFloat(s.tint).rgb;
    o.material = own.a;
    o.opacity = s.more.x;
    o.flags = instance_flags(s);
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

[shader("fragment")]
float4 transparent_fs(TransparentV in) : SV_Target {
    SurfacePoint surface = rebuilt_point(surface_point(in.p, normalize(in.n), float4(in.color, in.material), is_character(in.flags)), in.flags);
    float4 lit = float4(lit_color(surface, open_sky_over(surface.normal)), 1);
    return fogged(with_instance_light(lit, instance_light(in.p, rebuilt_light(in.emissive, in.p, in.flags), in.flash)), in.p) * in.opacity;
}

struct TexturedTransparentVertex { float4 at : SV_Position; float3 position : POSITION; float3 normal : NORMAL; float3 color : COLOR; float2 uv : TEXCOORD; nointerpolation float material : MATERIAL; nointerpolation float opacity : OPACITY; nointerpolation uint flags : FLAGS; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
TexturedTransparentVertex textured_transparent_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    TexturedTransparentVertex out;
    out.position = placed(instance, verts[i], out.normal);
    out.at = to_clip(out.position);
    float4 tint = unpackUnorm4x8ToFloat(tints[i]);
    out.color = tint.rgb * unpackUnorm4x8ToFloat(instance.tint).rgb;
    out.material = tint.a;
    out.uv = texture_coordinates[i];
    out.opacity = instance.more.x;
    out.flags = instance_flags(instance);
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

[shader("fragment")]
float4 textured_transparent_fs(TexturedTransparentVertex in) : SV_Target {
    SurfacePoint surface = rebuilt_point(surface_point(in.position, normalize(in.normal), textured_tint(in.uv, float4(in.color, in.material)), is_character(in.flags)), in.flags);
    float4 lit = float4(lit_color(surface, open_sky_over(surface.normal)), 1);
    return fogged(with_instance_light(lit, instance_light(in.position, rebuilt_light(in.emissive, in.position, in.flags), in.flash)), in.position) * in.opacity;
}

// Each face must turn counterclockwise seen from outside, or a pixel gets the decal twice.
static const uint DECAL_BOX_CORNERS[36] = { 4, 5, 7, 4, 7, 6, 1, 0, 2, 1, 2, 3, 5, 1, 3, 5, 3, 7, 0, 4, 6, 0, 6, 2, 6, 7, 3, 6, 3, 2, 0, 1, 5, 0, 5, 4 };
static const float DECAL_MIN_FACING = 0.4;

// The tint that the target holds already. Metal takes the number of the target from `input_attachment_index`.
// On Vulkan a fixed blend into the sRGB view keeps that same order.
[[vk::input_attachment_index(0)]] [[vk::binding(0, 3)]] SubpassInput<float4> tint_below;

struct DecalVertex { float4 at : SV_Position; nointerpolation uint index : INDEX; };

[shader("vertex")]
DecalVertex decal_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    DecalData decal = decals[k];
    uint corner = DECAL_BOX_CORNERS[i];
    float3 side = float3(corner & 1, corner >> 1 & 1, corner >> 2 & 1) - 0.5;
    DecalVertex out;
    out.at = to_clip(decal.center.xyz + decal.right_width.xyz * (side.x * decal.right_width.w) + decal.up_height.xyz * (side.y * decal.up_height.w) + decal.normal_depth.xyz * (side.z * decal.normal_depth.w));
    out.index = k;
    return out;
}

[ForceInline] float3 step_on_surface(float2 pixel, float depth, float3 position, float3 normal) {
    if (view.ortho_span > 0) {
        float3 offset = point_at(pixel, depth) - position;
        return offset - view.back.xyz * (dot(offset, normal) / max(dot(view.back.xyz, normal), 1e-5));
    }
    float3 ray = point_at(pixel, depth) - view.eye.xyz;
    return view.eye.xyz + ray * (dot(position - view.eye.xyz, normal) / min(dot(ray, normal), -1e-5)) - position;
}

[ForceInline] float4 decal_overlay(DecalVertex in) {
    uint2 pixel = uint2(in.at.xy);
    float depth = surface_depth[pixel];
    if (depth <= 0) return 0;
    DecalData decal = decals[in.index];
    float3 position = point_at(in.at.xy, depth), normal = surface_normal[pixel].xyz, offset = position - decal.center.xyz;
    float3 right = decal.right_width.xyz / decal.right_width.w, up = decal.up_height.xyz / decal.up_height.w;
    float2 place = float2(dot(offset, right), -dot(offset, up));
    float2 inside = 0.5 - abs(place);
    if (min(inside.x, inside.y) <= 0 || abs(dot(offset, decal.normal_depth.xyz)) > 0.5 * decal.normal_depth.w || dot(normal, decal.normal_depth.xyz) < DECAL_MIN_FACING) return 0;
    float3 step_x = step_on_surface(in.at.xy + float2(1, 0), depth, position, normal), step_y = step_on_surface(in.at.xy + float2(0, 1), depth, position, normal);
    float2 uv_x = float2(dot(step_x, right), -dot(step_x, up)), uv_y = float2(dot(step_y, right), -dot(step_y, up));
    float2 rim = saturate(inside / max(abs(uv_x) + abs(uv_y), 1e-6));
    float4 color = sample_sharp(decal_texture, place + 0.5, uv_x, uv_y) * (decal.tint.a * rim.x * rim.y);
    return float4(color.rgb * to_linear(decal.tint.rgb), color.a);
}

[shader("fragment")]
float4 decal_fs(DecalVertex in) : SV_Target {
    float4 below = tint_below.SubpassLoad();
    float4 color = decal_overlay(in);
    if (all(color == 0)) return below;
    return float4(to_srgb(to_linear(below.rgb) * (1 - color.a) + color.rgb), below.a);
}

// PremultipliedRgb preserves the shine or glow in the alpha channel.
[shader("fragment")]
float4 decal_blend_fs(DecalVertex in) : SV_Target {
    return decal_overlay(in);
}

struct GlassV { float4 at : SV_Position; float3 p : POSITION; nointerpolation float3 n : NORMAL; nointerpolation float opacity : OPACITY; nointerpolation uint flags : FLAGS; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
GlassV glass_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand s = stands[shown[2 * k]];
    ModelPane pane = panes[shown[2 * k + 1]];
    float3 corner = i == 0 ? pane.a.xyz : i == 1 ? pane.b.xyz : pane.c.xyz;
    GlassV o;
    o.n = normalize(cross(pane.b.xyz - pane.a.xyz, pane.c.xyz - pane.a.xyz));
    o.p = placed_point(s, uint(pane.b.w), corner, o.n);
    o.at = to_clip(o.p);
    o.opacity = s.more.x * share_of(pane.a.w, s.f);
    o.flags = instance_flags(s);
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

static const float GLASS_ABSORPTION = 0.08;

[shader("fragment")]
float4 glass_fs(GlassV in) : SV_Target {
    float3 to_eye = direction_to_eye(in.p), n = dot(in.n, to_eye) < 0 ? -in.n : in.n;
    float mirrored = fresnel(saturate(dot(n, to_eye)));
    float3 c = sky_with_sun(reflect(-to_eye, n), SUN_DISC_IN_GLASS);
    float4 glass = float4(c * mirrored + lamps_in_glass(in.p, n, to_eye, is_character(in.flags)), mirrored + GLASS_ABSORPTION * (1 - mirrored)) * air_kept(in.p);
    return fogged(with_instance_light(glass, instance_light(in.p, rebuilt_light(in.emissive, in.p, in.flags), in.flash)), in.p) * in.opacity;
}

#include "flat_renderer_exposure.slang"
#include "flat_renderer_histogram.slang"
#include "flat_renderer_antialiasing.slang"
#include "flat_renderer_mirror.slang"
#include "flat_renderer_cutout.slang"
#include "flat_renderer_motion_blur.slang"
#include "flat_renderer_depth_of_field.slang"
#include "flat_renderer_halo.slang"
#include "flat_renderer_bloom.slang"
#include "flat_renderer_film.slang"
#include "flat_renderer_fxaa.slang"
#include "flat_renderer_smaa.slang"
#include "flat_renderer_debug_views.slang"
