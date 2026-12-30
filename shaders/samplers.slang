// Metal gets each sampler as a constant of the shader, as in the .metal files. Vulkan has no such thing, so there each one has a slot, and the pipeline holds it as an immutable sampler.
[[vk::binding(8, 2)]] SamplerComparisonState shadow_sampler_slot : register(s8);
[[vk::binding(9, 2)]] SamplerState nearest_sampler_slot : register(s9);
[[vk::binding(10, 2)]] SamplerState linear_sampler_slot : register(s10);
[[vk::binding(11, 2)]] SamplerState mip_sampler_slot : register(s11);
[[vk::binding(12, 2)]] SamplerState sharp_sampler_slot : register(s12);
[[vk::binding(13, 2)]] SamplerState repeating_sampler_slot : register(s13);
[[vk::binding(14, 2)]] SamplerState tile_sampler_slot : register(s14);

// The share of the four texels around `place` that are not nearer to the light than `depth`.
[ForceInline] float compare_depth(DepthTexture2D depth_map, float2 place, float depth) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);");
        __intrinsic_asm "$0.sample_compare(shadow_sampler, $1, $2)";
    default: return depth_map.SampleCmpLevelZero(shadow_sampler_slot, place, depth);
    }
}

[ForceInline] float4 gather_heights(Texture2D<float4> heights, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);");
        __intrinsic_asm "$0.gather(nearest_sampler, $1)";
    default: return heights.GatherRed(nearest_sampler_slot, uv);
    }
}

[ForceInline] float4 gather_alphas(Texture2D<float4> image, float2 place) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);");
        __intrinsic_asm "$0.gather(nearest_sampler, $1, int2(0), component::w)";
    default: return image.GatherAlpha(nearest_sampler_slot, place);
    }
}

[ForceInline] float4 gather_depths(DepthTexture2D depth_map, float2 place) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);");
        __intrinsic_asm "$0.gather(nearest_sampler, $1)";
    default: return depth_map.Gather(nearest_sampler_slot, place);
    }
}

// The same for one layer of an array.
[ForceInline] float compare_layer_depth(DepthTexture2DArray depth_maps, float2 place, int layer, float depth) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler shadow_sampler(filter::linear, address::clamp_to_edge, compare_func::greater_equal);");
        __intrinsic_asm "$0.sample_compare(shadow_sampler, $1, uint($2), $3)";
    default: return depth_maps.SampleCmpLevelZero(shadow_sampler_slot, float3(place, layer), depth);
    }
}

[ForceInline] float4 gather_layer_depths(DepthTexture2DArray depth_maps, float2 place, int layer) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);");
        __intrinsic_asm "$0.gather(nearest_sampler, $1, uint($2))";
    default: return depth_maps.Gather(nearest_sampler_slot, float3(place, layer));
    }
}

// Only the largest mip level.
[ForceInline] float4 sample_linear(Texture2D<float4> image, float2 place) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler linear_sampler(filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(linear_sampler, $1)";
    default: return image.SampleLevel(linear_sampler_slot, place, 0);
    }
}

[ForceInline] float4 sample_volume(Texture3D<float4> volume, float3 place) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler linear_sampler(filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(linear_sampler, $1)";
    default: return volume.SampleLevel(linear_sampler_slot, place, 0);
    }
}

[ForceInline] float4 sample_mip(Texture2D<float4> image, float2 place, float mip_level) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler mip_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(mip_sampler, $1, level($2))";
    default: return image.SampleLevel(mip_sampler_slot, place, mip_level);
    }
}

// `direction` leads from the middle of the cube to the place, and its length does not matter.
[ForceInline] float4 sample_cube_mip(TextureCube<float4> image, float3 direction, float mip_level) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler mip_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(mip_sampler, $1, level($2))";
    default: return image.SampleLevel(mip_sampler_slot, direction, mip_level);
    }
}

// `step_x` and `step_y` say how far `place` moves from one pixel to the next.
[ForceInline] float4 sample_sharp(Texture2D<float4> image, float2 place, float2 step_x, float2 step_y) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler sharp_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(8));");
        __intrinsic_asm "$0.sample(sharp_sampler, $1, gradient2d($2, $3))";
    default: return image.SampleGrad(sharp_sampler_slot, place, step_x, step_y);
    }
}

// `bias` moves the mip level. A model gives it `view.texture_bias`.
[ForceInline] float4 sample_repeating(Texture2D<float4> image, float2 place, float bias = 0) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler repeating_sampler(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));");
        __intrinsic_asm "$0.sample(repeating_sampler, $1, bias($2))";
    default: return image.SampleBias(repeating_sampler_slot, place, bias);
    }
}

// The atlas stores pixel coordinates. Preserve the Metal pixel samplers and normalize for the Vulkan samplers.
// Each Metal intrinsic needs its own helper because it replaces the entire function.
[ForceInline] float glyph_nearest(Texture2D<float4> atlas, float2 pixel) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler nearest_glyph_sampler(coord::pixel, filter::nearest);");
        __intrinsic_asm "$0.sample(nearest_glyph_sampler, $1).r";
    default:
        uint width, height;
        atlas.GetDimensions(width, height);
        return atlas.SampleLevel(nearest_sampler_slot, pixel / float2(width, height), 0).r;
    }
}

[ForceInline] float glyph_linear(Texture2D<float4> atlas, float2 pixel) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler linear_glyph_sampler(coord::pixel, filter::linear);");
        __intrinsic_asm "$0.sample(linear_glyph_sampler, $1).r";
    default:
        uint width, height;
        atlas.GetDimensions(width, height);
        return atlas.SampleLevel(linear_sampler_slot, pixel / float2(width, height), 0).r;
    }
}

// Pictures with implicit derivatives. The grain uses only the first mip level.
[ForceInline] float4 sample_image(Texture2D<float4> image, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler mip_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(mip_sampler, $1)";
    default: return image.Sample(mip_sampler_slot, uv);
    }
}

[ForceInline] float4 sample_tile(Texture2D<float4> image, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler tile_sampler(filter::linear, mip_filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(tile_sampler, $1)";
    default: return image.Sample(tile_sampler_slot, uv);
    }
}

[ForceInline] float4 sample_grain(Texture2D<float4> image, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler repeat_sampler(filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(repeat_sampler, $1)";
    default: return image.SampleLevel(tile_sampler_slot, uv, 0);
    }
}

// Explicit gradients keep the mip level stable across the edge of a painted layer.
[ForceInline] float4 sample_tiled_gradient(Texture2D<float4> image, float2 uv, float2 step_x, float2 step_y) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler repeating_sampler(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(8));");
        __intrinsic_asm "$0.sample(repeating_sampler, $1, gradient2d($2, $3))";
    default: return image.SampleGrad(repeating_sampler_slot, uv, step_x, step_y);
    }
}

[ForceInline] float4 sample_tile_base(Texture2D<float4> image, float2 uv) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler tile_sampler(filter::linear, mip_filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(tile_sampler, $1, level(0.0))";
    default: return image.SampleLevel(tile_sampler_slot, uv, 0);
    }
}

// One layer of an array that repeats.
[ForceInline] float4 sample_tile_layer(Texture2DArray<float4> image, float2 uv, uint layer, float mip_level) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler tile_sampler(filter::linear, mip_filter::linear, address::repeat);");
        __intrinsic_asm "$0.sample(tile_sampler, $1, $2, level($3))";
    default: return image.SampleLevel(tile_sampler_slot, float3(uv, layer), mip_level);
    }
}
