// The materials of models: where their vertices stand, and what their numbers and maps say about one point. The slots and `MaterialData` come from modules/rendering/model_renderer/materials.blood.
#include "camera.slang"
#include "flat_renderer_surface.slang"
#include "model_placement.slang"

// The numbers of the maps in `MaterialData.flags` and `MaterialData.places`. The base colour has no row in `places`.
static const uint BASE_MAP = 0, NORMAL_MAP = 1, SURFACE_MAP = 2, OCCLUSION_MAP = 3, EMISSION_MAP = 4, TRANSMISSION_MAP = 5;
static const uint SPECULAR_MAP = 6, SPECULAR_COLOR_MAP = 7, THICKNESS_MAP = 8;

struct PlacedCorner { float3 position, normal; float4 tangent, uv; };

// Cigolle and others, "A Survey of Efficient Representations for Independent Unit Vectors", JCGT 2014.
[ForceInline] float3 unpack_direction(uint word) {
    float2 flat = unpackSnorm2x16ToFloat(word);
    float3 direction = float3(flat, 1 - abs(flat.x) - abs(flat.y));
    if (direction.z < 0) direction.xy = (1 - abs(flat.yx)) * select(flat < 0, -1.0, 1.0);
    return normalize(direction);
}

// A tangent lies in the surface, so it turns and stretches with it. A normal does not, see `turned`.
[ForceInline] float3 placed_tangent(Stand instance, uint bone, float3 tangent) {
    if (instance.part > 0) {
        Bone own = bones[instance.part - 1 + bone];
        tangent = float3(dot(own.now[0].xyz, tangent), dot(own.now[1].xyz, tangent), dot(own.now[2].xyz, tangent));
    }
    return normalize(float3(dot(instance.x.xyz, tangent), dot(instance.y.xyz, tangent), dot(instance.z.xyz, tangent)));
}

// `tangent.w` is the side of the bitangent, and `uv` holds both sets of texture coordinates.
[ForceInline] PlacedCorner placed_corner(Stand instance, uint i) {
    MaterialCorner corner = material_corners[i];
    uint bone = verts[i].words[VERTEX_BONE_WORD] >> 24;
    PlacedCorner out;
    out.normal = unpack_direction(corner.normal);
    out.position = placed_point(instance, bone, body_point(verts[i], instance.f), out.normal);
    out.tangent = float4(placed_tangent(instance, bone, unpack_direction(corner.tangent)), (corner.tangent >> 16 & 1) != 0 ? 1.0 : -1.0);
    out.uv = float4(texture_coordinates[i], corner.second_uv);
    return out;
}

[ForceInline] float3 linear_tint(Stand instance) { return to_linear(unpackUnorm4x8ToFloat(instance.tint).rgb); }

// Linear. A material without colours at its vertices takes no notice of it.
[ForceInline] float3 vertex_color(uint i) { return to_linear(unpackUnorm4x8ToFloat(tints[i]).rgb); }

[ForceInline] float3 painted(float3 tint, float3 own) { return (material_data.flags & MATERIAL_HAS_VERTEX_COLORS) != 0 ? tint * own : tint; }

[ForceInline] bool has_map(uint number) { return (material_data.flags >> number & 1) != 0; }

[ForceInline] float4 sample_map(Texture2D<float4> map, uint number, float2 place) {
    return (material_data.flags >> (MATERIAL_SAMPLER_BIT + number) & 1) != 0 ? map.SampleBias(second_material_sampler, place, view.texture_bias) : map.SampleBias(material_sampler, place, view.texture_bias);
}

[ForceInline] float2 place_on_map(uint number, float4 uv) {
    float4 row_u = material_data.places[2 * (number - NORMAL_MAP)], row_v = material_data.places[2 * (number - NORMAL_MAP) + 1];
    float3 place = float3(row_u.w > 0 ? uv.zw : uv.xy, 1);
    return float2(dot(row_u.xyz, place), dot(row_v.xyz, place));
}

// Linear, with the opacity in alpha.
[ForceInline] float4 base_color(float4 uv, float3 tint) {
    float4 color = material_data.base_color * float4(tint, 1);
    return has_map(BASE_MAP) ? color * sample_map(base_color_map, BASE_MAP, uv.xy) : color;
}

// Tells if nothing is there. The cutoff is 0 without a mask.
[ForceInline] bool is_cut_out(float opacity) { return opacity < material_data.emission_cutoff.w; }

// MikkTSpace counts on a normal and a tangent as they arrive from the corners, so only the sum gets the length 1. A surface that is seen from behind turns its normal.
[ForceInline] float3 bumped_normal(float3 normal, float4 tangent, float4 uv, bool is_behind) {
    float3 bumped = normal;
    if (has_map(NORMAL_MAP)) {
        float2 slope = 2 * sample_map(normal_map, NORMAL_MAP, place_on_map(NORMAL_MAP, uv)).rg - 1;
        float height = sqrt(saturate(1 - dot(slope, slope)));
        slope *= material_data.normal_scale;
        bumped = slope.x * tangent.xyz + slope.y * (tangent.w * cross(normal, tangent.xyz)) + height * normal;
    }
    bumped = normalize(bumped);
    return is_behind ? -bumped : bumped;
}

// `lost` is the roughness that the lost bumps give a mirror, see modules/rendering/model_renderer/lost_bumps.blood. The rule of Toksvig for a material with a roughness of its own is then symmetric in both.
[ForceInline] float rougher(float roughness, float lost) {
    if (lost <= 0) return roughness;
    float own = roughness * roughness, more = lost * lost;
    own *= own;
    more *= more;
    return sqrt(sqrt(saturate(1 - (1 - own) * (1 - more) / max(1 - own * more, 1e-6))));
}

// In this order.
[ForceInline] float3 occlusion_roughness_metal(float4 uv) {
    float3 numbers = float3(1, material_data.roughness, material_data.metallic);
    if (has_map(SURFACE_MAP)) {
        float3 texel = sample_map(surface_map, SURFACE_MAP, place_on_map(SURFACE_MAP, uv)).rgb;
        numbers.yz *= texel.gb;
        if ((material_data.flags & MATERIAL_JOINS_OCCLUSION) != 0) numbers.x = texel.r;
    }
    if ((material_data.flags & MATERIAL_HAS_LOST_BUMPS) != 0) numbers.y = rougher(numbers.y, sample_map(lost_bumps_map, NORMAL_MAP, place_on_map(NORMAL_MAP, uv)).r);
    if (has_map(OCCLUSION_MAP)) numbers.x = sample_map(occlusion_map, OCCLUSION_MAP, place_on_map(OCCLUSION_MAP, uv)).r;
    numbers.x = 1 + material_data.occlusion_strength * (numbers.x - 1);
    return numbers;
}

// As a share of `glow_strength`, like the glow of a model without materials.
[ForceInline] float3 emission_of(float4 uv) {
    float3 emission = material_data.emission_cutoff.rgb;
    return has_map(EMISSION_MAP) ? emission * sample_map(emission_map, EMISSION_MAP, place_on_map(EMISSION_MAP, uv)).rgb : emission;
}

// The share of the emission that shows now at a place in the world. The rhythm follows the clock of the scene, and the phase shifts it.
// SANG (MIT, sang/gpu_wgsl_geometry.blood, `skin_glow_emissive`). Breathe goes from 0.4 to 1 and takes 2 pi / 2.4 = 2.6 s. Flow sends a band from 0.18 to 1 through the model. Overdrive flickers by 0.32.
[ForceInline] float glow_share(float3 position) {
    uint mode = uint(material_data.glow.x);
    float phase = material_data.glow.y;
    if (mode == GLOW_BREATHE) return 0.70 + 0.30 * sin(view.time * 2.4 + phase);
    if (mode == GLOW_FLOW) {
        float band = 0.5 + 0.5 * sin(dot(position, float3(1.4, 4.6, 1.0)) - view.time * 3.6 + phase);
        return 0.18 + 0.82 * band * band;
    }
    return 1.0 + 0.32 * sin(view.time * 24.0 + phase);
}

// A steady material keeps the bits of its emission.
[ForceInline] float3 moving_emission(float4 uv, float3 position) {
    float3 emission = emission_of(uv);
    return uint(material_data.glow.x) == GLOW_STEADY ? emission : emission * glow_share(position);
}

[ForceInline] float transmission_of(float4 uv) {
    return has_map(TRANSMISSION_MAP) ? material_data.transmission * sample_map(transmission_map, TRANSMISSION_MAP, place_on_map(TRANSMISSION_MAP, uv)).r : material_data.transmission;
}

// KHR_materials_ior and KHR_materials_specular. The importer stores
// specular alpha as linear red and decodes the tint through an sRGB view.
[ForceInline] float4 optics_of(float4 uv) {
    float4 specular = material_data.specular_tint_strength;
    if (has_map(SPECULAR_MAP)) specular.a *= sample_map(specular_map, SPECULAR_MAP, place_on_map(SPECULAR_MAP, uv)).r;
    if (has_map(SPECULAR_COLOR_MAP)) specular.rgb *= sample_map(specular_color_map, SPECULAR_COLOR_MAP, place_on_map(SPECULAR_COLOR_MAP, uv)).rgb;
    float strength = saturate(specular.a);
    return float4(saturate(material_data.reflectance * specular.rgb) * strength, strength);
}

[ForceInline] float thickness_of(float4 uv) {
    float meters = material_data.thickness_ior.x;
    if (has_map(THICKNESS_MAP)) meters *= sample_map(thickness_map, THICKNESS_MAP, place_on_map(THICKNESS_MAP, uv)).r;
    return meters;
}

// Both numbers are the defaults of Filament ("Filament Materials Guide", `specularAntiAliasingVariance` and `specularAntiAliasingThreshold`).
static const float SHINE_VARIANCE = 0.15, SHINE_THRESHOLD = 0.2;

// Where the surface bends a lot within one pixel, its highlight is smaller than the pixel and flickers. There it gets as rough as the bend is strong (Tokuyoshi and Kaplanyan, "Improved Geometric Specular Antialiasing", 2019, as `normalFiltering` in Filament).
[ForceInline] float steadied_roughness(float roughness, float3 normal) {
    float3 step_x = ddx(normal), step_y = ddy(normal);
    float bend = min(2 * SHINE_VARIANCE * (dot(step_x, step_x) + dot(step_y, step_y)), SHINE_THRESHOLD), a = roughness * roughness;
    return sqrt(sqrt(saturate(a * a + bend)));
}
