// What a point in the open sees around it. modules/rendering/environment_light computes it from the sky, and flat_renderer_ambient.slang puts it onto a surface.
#include "samplers.slang"

// The steps between the mip levels follow Filament (`perceptualRoughnessToLod`). environment_light.slang turns this round.
[ForceInline] float level_of_roughness(float roughness) { return ROUGHEST_LEVEL * roughness * (2 - roughness); }

// What a surface of this roughness mirrors, if it looks straight at it. The rougher it is, the wider it looks around.
[ForceInline] float3 light_from(float3 direction, float roughness) { return sample_cube_mip(surrounding_light, direction, level_of_roughness(roughness)).rgb; }

// 1 over the height of the ceiling that carries the reflections in an isometric view, or 0 without one.
[ForceInline] float ceiling_share() { return surrounding_irradiance[0].w; }

// All light that falls on a surface with this normal, as bright as a white surface shows it (Ramamoorthi and Hanrahan, "An Efficient Representation for Irradiance Environment Maps", 2001). The constants of the nine terms are in the rows already.
[ForceInline] float3 light_onto(float3 n) {
    float3 straight = surrounding_irradiance[0].rgb + surrounding_irradiance[1].rgb * n.y + surrounding_irradiance[2].rgb * n.z + surrounding_irradiance[3].rgb * n.x;
    float3 bent = surrounding_irradiance[4].rgb * (n.x * n.y) + surrounding_irradiance[5].rgb * (n.y * n.z) + surrounding_irradiance[6].rgb * (3 * n.z * n.z - 1) + surrounding_irradiance[7].rgb * (n.z * n.x) + surrounding_irradiance[8].rgb * (n.x * n.x - n.y * n.y);
    return max(straight + bent, 0.0);
}

// The share of the light from all sides that a rough surface reflects after one bounce. It is x times what it reflects from straight above, plus y times what it reflects when the light only grazes it.
[ForceInline] float2 reflectance_parts(float cosine, float roughness) { return sample_linear(reflectance_table, float2(cosine, roughness)).rg; }
