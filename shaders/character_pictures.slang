// The surface of a character whose material has pictures. The points, bones and colours are those of character_renderer.metal, and the numbers and maps of a material those of materials.slang.
#include "camera.slang"
#include "flat_renderer_surface.slang"
#include "materials.slang"

// As `CHARACTER_VERTEX`, `CHARACTER_LOWEST` and `CHARACTER_STEPS` in character_renderer.metal.
// As in character_renderer/shader_data.blood and character_renderer.metal.
static const uint MATERIAL_PALETTE = 0x80000000u;
static const uint SKIN_GLOWS = 128;
static const uint SKIN_POINT_WORDS = 5;
static const float3 SKIN_LOWEST = float3(-2, -1, -2);
static const float SKIN_STEPS = 16383.75;

// As `character_normal` there.
[ForceInline] float3 skin_normal(uint bits) {
    float2 flat = float2(bits & 0xffff, bits >> 16) / 32767 - 1;
    float3 normal = float3(flat, 1 - abs(flat.x) - abs(flat.y));
    float under = max(-normal.z, 0.0);
    normal.xy += select(normal.xy >= 0, -under, under);
    return normalize(normal);
}

struct PictureVertex { float4 at : SV_Position; float3 normal : NORMAL; float4 tangent : TANGENT; float4 uv : TEXCOORD; nointerpolation float3 color : COLOR; nointerpolation float2 roughness_metal : SHINE; nointerpolation float3 glow : GLOW; };

[shader("vertex")]
PictureVertex character_picture_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    uint2 row = skin_rows[skin_shown[k]];
    uint first = i * SKIN_POINT_WORDS, second_word = skin_points[first + 1];
    float4 rest = float4(float3(skin_points[first] & 0xffff, skin_points[first] >> 16, second_word & 0xffff) / SKIN_STEPS + SKIN_LOWEST, 1);
    float4 x = 0, y = 0, z = 0, share = unpackUnorm4x8ToFloat(skin_points[first + 4]);
    for (uint n = 0; n < 4; n++) {
        if (share[n] <= 0) continue;
        uint bone = row.x + 3 * ((skin_points[first + 3] >> (8 * n)) & 255);
        x += share[n] * skin_bones[bone];
        y += share[n] * skin_bones[bone + 1];
        z += share[n] * skin_bones[bone + 2];
    }
    MaterialCorner corner = material_corners[i];
    float3 normal = skin_normal(skin_points[first + 2]), tangent = unpack_direction(corner.tangent);
    // The four values of this copy, as `push_material` in modules/rendering/character_renderer/renderer.blood packs them.
    uint own = (row.y & ~MATERIAL_PALETTE) + 3 * ((second_word >> 16) & 255);
    float4 material = unpackUnorm4x8ToFloat(skin_colors[own + 1]);
    PictureVertex out;
    out.at = to_clip(float3(dot(x, rest), dot(y, rest), dot(z, rest)));
    out.normal = normalize(float3(dot(x.xyz, normal), dot(y.xyz, normal), dot(z.xyz, normal)));
    out.tangent = float4(normalize(float3(dot(x.xyz, tangent), dot(y.xyz, tangent), dot(z.xyz, tangent))), (corner.tangent >> 16 & 1) != 0 ? 1.0 : -1.0);
    out.uv = float4(texture_coordinates[i], corner.second_uv);
    out.color = to_linear(unpackUnorm4x8ToFloat(skin_colors[own]).rgb);
    out.roughness_metal = material.gb;
    out.glow = (uint(round(material.a * 255)) & SKIN_GLOWS) != 0 ? shared_exponent_light(unpackUnorm4x8ToFloat(skin_colors[own + 2])) : float3(0);
    return out;
}

// The numbers of the material are 1 where the copy has a value, so the maps multiply that value. No flag for a motion, as for every other character.
[shader("fragment")]
SurfaceOutput character_picture_fs(PictureVertex in) {
    float4 color = base_color(in.uv, in.color);
    float3 numbers = occlusion_roughness_metal(in.uv);
    float roughness = steadied_roughness(numbers.y * in.roughness_metal.x, normalize(in.normal));
    float4 glow = shared_exponent(in.glow * emission_of(in.uv)), optics = optics_of(in.uv);
    SurfaceOutput out;
    out.normal = float4(bumped_normal(in.normal, in.tangent, in.uv, false), glow.a > 0 ? GLOWING_CHARACTER_ALPHA : normal_alpha(true));
    out.tint = float4(to_srgb(color.rgb), (1 - saturate(roughness)) * 127 / 255);
    out.material = float4(numbers.x, roughness, numbers.z * in.roughness_metal.y, SURFACE_HAS_MATERIAL / 255.0);
    out.motion = float2(0);
    out.optics = glow.a > 0 ? glow : float4(sqrt(saturate(optics.rgb)), optics.a);
    // A cut out part. The cutoff is 0 for every other material. The point goes last, so that its neighbours still know how fast the maps change.
    if (is_cut_out(color.a)) discard;
    return out;
}

// Same lighting and output range as character_lit_fs. Keep the skin vertex
// shader and its palette, UV selection and material bindings on both paths.
[shader("fragment")]
float4 character_picture_lit_fs(PictureVertex in) : SV_Target {
    float4 color = base_color(in.uv, in.color);
    float sun = saturate(dot(normalize(in.normal), view.sun.xyz));
    float3 lit = saturate(color.rgb * lerp(skin_light.x, 1.0, sun) + in.glow * emission_of(in.uv));
    if (is_cut_out(color.a)) discard;
    return float4(skin_light.y > 0 ? lit * skin_light.y : to_srgb(lit), 1);
}
