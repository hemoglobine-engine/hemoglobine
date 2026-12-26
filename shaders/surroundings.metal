// What a point in the open sees around it. modules/rendering/environment_light computes it from the sky, and flat_renderer_ambient.metal puts it onto a surface. surroundings.slang holds the same for the shaders in Slang: change both.

struct Surroundings { const device float4* irradiance; texturecube<float> light; texture2d<float> table; };
#define SURROUNDINGS (Surroundings{ surrounding_irradiance, surrounding_light, reflectance_table })

// The steps between the mip levels follow Filament (`perceptualRoughnessToLod`). environment_light.slang turns this round.
static inline float level_of_roughness(float roughness) { return ROUGHEST_LEVEL * roughness * (2 - roughness); }

// What a surface of this roughness mirrors, if it looks straight at it. The rougher it is, the wider it looks around.
static inline float3 light_from(Surroundings around, float3 direction, float roughness) {
    constexpr sampler mip_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge);
    return around.light.sample(mip_sampler, direction, level(level_of_roughness(roughness))).rgb;
}

// All light that falls on a surface with this normal, as bright as a white surface shows it (Ramamoorthi and Hanrahan, "An Efficient Representation for Irradiance Environment Maps", 2001). The constants of the nine terms are in the rows already.
static inline float3 light_onto(Surroundings around, float3 n) {
    const device float4* rows = around.irradiance;
    float3 straight = rows[0].rgb + rows[1].rgb * n.y + rows[2].rgb * n.z + rows[3].rgb * n.x;
    float3 bent = rows[4].rgb * (n.x * n.y) + rows[5].rgb * (n.y * n.z) + rows[6].rgb * (3 * n.z * n.z - 1) + rows[7].rgb * (n.z * n.x) + rows[8].rgb * (n.x * n.x - n.y * n.y);
    return max(straight + bent, 0.0);
}

// The share of the light from all sides that a rough surface reflects after one bounce. It is x times what it reflects from straight above, plus y times what it reflects when the light only grazes it.
static inline float2 reflectance_parts(Surroundings around, float cosine, float roughness) {
    constexpr sampler linear_sampler(filter::linear, address::clamp_to_edge);
    return around.table.sample(linear_sampler, float2(cosine, roughness)).rg;
}
