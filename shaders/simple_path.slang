// The simple path colours a solid model while it draws it, straight into the picture. modules/rendering/flat_renderer/simple_path.blood says when.
// character_renderer.metal holds the same light for the characters: change both.
#include "camera.slang"
#include "instance_effects.slang"
#include "materials.slang"
#include "model_placement.slang"
#include "model_textures.slang"

// One light from the sun and an even base light (SANG, sang/gpu_wgsl_geometry.blood, `fs_main` of `WGSL_R1_FS`, 5d13ed9).
[ForceInline] float3 simple_light_on(float3 color, float3 normal) { return color * (simple_light.base_light + (1 - simple_light.base_light) * saturate(dot(normal, view.sun.xyz))); }

// A plain highlight that only metal has. The lobe and its width come from the same shader of SANG. There it is white with a peak of a quarter, which nobody sees on a bright metal.
// So here it has the colour of the metal, and the factor that keeps the light of a lobe the same for each width (Akenine-Moeller, Haines and Hoffman, "Real-Time Rendering", 3rd edition, section 7.6).
[ForceInline] float3 metal_highlight(float3 color, float3 position, float3 normal, float roughness, float metallic) {
    float3 to_eye = view.ortho_span > 0 ? view.back.xyz : normalize(view.eye.xyz - position);
    // A curved surface spreads its highlight, so it does not flicker.
    float rough = saturate(roughness + (length(ddx(normal)) + length(ddy(normal))) * 0.8), power = 8 + 120 * (1 - rough);
    float lobe = (power + 8) / 8 * pow(saturate(dot(normal, normalize(view.sun.xyz + to_eye))), power) * saturate(dot(normal, view.sun.xyz));
    return color * ((1 - simple_light.base_light) * lobe * saturate(metallic) * (1 - rough));
}

// A light above the range of the picture keeps its hue. No film curve does it here.
[ForceInline] float3 glow_in_range(float3 glow) { return glow / max(max(glow.r, max(glow.g, glow.b)), 1.0); }

[ForceInline] float4 simple_output(float3 color, float3 glow, float4 flash) {
    color = saturate(lerp(color + glow_in_range(glow), flash.rgb, flash.a));
    return float4(simple_light.paper > 0 ? color * simple_light.paper : to_srgb(color), 1);
}

// The alpha of a tint is a glow from 128 on, see `surface_point` in flat_renderer_surface.slang.
[ForceInline] float glow_share(float alpha) { return max(round(alpha * 255) - 128, 0.0) / 127; }

// `color` is linear.
struct SimpleVertex { float4 at : SV_Position; float3 normal : NORMAL; float3 color : COLOR; float2 uv : TEXCOORD; nointerpolation float4 emissive_glow : EMISSIVE; nointerpolation float4 flash : FLASH; };

[ForceInline] SimpleVertex simple_vertex(uint i, uint k, float2 uv) {
    Stand instance = stands[shown[k]];
    SimpleVertex out;
    out.at = to_clip(placed(instance, verts[i], out.normal));
    float4 tint = unpackUnorm4x8ToFloat(tints[i]);
    out.color = to_linear(tint.rgb * unpackUnorm4x8ToFloat(instance.tint).rgb);
    out.uv = uv;
    out.emissive_glow = float4(emissive_light(instance), glow_share(tint.a));
    out.flash = flash_color(instance);
    return out;
}

[shader("vertex")]
SimpleVertex simple_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) { return simple_vertex(i, k, float2(0)); }

[shader("vertex")]
SimpleVertex simple_textured_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) { return simple_vertex(i, k, texture_coordinates[i]); }

[ForceInline] float4 simple_color(SimpleVertex in, float3 color) { return simple_output(simple_light_on(color, normalize(in.normal)), color * in.emissive_glow.a + in.emissive_glow.rgb, in.flash); }

[shader("fragment")]
float4 simple_fs(SimpleVertex in) : SV_Target { return simple_color(in, in.color); }

[shader("fragment")]
float4 simple_textured_fs(SimpleVertex in) : SV_Target { return simple_color(in, in.color * sample_repeating(model_texture, in.uv, view.texture_bias).rgb); }

// Only the pixels know the flags of a material, so the colour of the vertex goes to them beside the tint.
struct SimpleMaterialVertex { float4 at : SV_Position; float3 position : POSITION; float3 normal : NORMAL; float3 own_color : COLOR; float4 uv : TEXCOORD; nointerpolation float3 tint : TINT; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
SimpleMaterialVertex simple_material_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    PlacedCorner corner = placed_corner(instance, i);
    SimpleMaterialVertex out;
    out.at = to_clip(corner.position);
    out.position = corner.position;
    out.normal = corner.normal;
    out.tint = linear_tint(instance);
    out.own_color = vertex_color(i);
    out.uv = corner.uv;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

[shader("fragment")]
float4 simple_material_fs(SimpleMaterialVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    float4 color = base_color(in.uv, painted(in.tint, in.own_color));
    float3 normal = normalize(is_behind ? -in.normal : in.normal), numbers = occlusion_roughness_metal(in.uv);
    float3 lit = simple_light_on(color.rgb, normal) + metal_highlight(color.rgb, in.position, normal, numbers.y, numbers.z);
    float4 out = simple_output(lit, moving_emission(in.uv, in.position) + in.emissive, in.flash);
    if (is_cut_out(color.a)) discard;
    return out;
}
