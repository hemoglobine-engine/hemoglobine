// Tri-planar projection follows Geiss, GPU Gems 3, chapter 1. Blend perturbations
// in world space instead of treating the three tangent frames as one.
struct GroundLayerSample { float4 color_height; float3 slope; float roughness; };
struct GroundProjection { float3 p, dx, dy, axes; };

[ForceInline] GroundLayerSample ground_layer(Texture2D<float4> albedo, Texture2D<float4> bump, GroundProjection place, float4 row) {
    GroundLayerSample layer = { float4(0), float3(0), 0 };
    float3 p = place.p * row.w, dx = place.dx * row.w, dy = place.dy * row.w;
    float3 axes = place.axes;
    // Texture v increases downward. A positive normal-map y points up the texture.
    if (axes.y > 0) {
        float4 nr = sample_tiled_gradient(bump, p.xz, dx.xz, dy.xz);
        layer.color_height += axes.y * sample_tiled_gradient(albedo, p.xz, dx.xz, dy.xz);
        layer.slope.xz += axes.y * (nr.xy * 2 - 1) * float2(1, -1);
        layer.roughness += axes.y * nr.w;
    }
    if (axes.x > 0) {
        float2 uv = float2(p.z, -p.y), u = float2(dx.z, -dx.y), v = float2(dy.z, -dy.y);
        float4 nr = sample_tiled_gradient(bump, uv, u, v);
        layer.color_height += axes.x * sample_tiled_gradient(albedo, uv, u, v);
        layer.slope.zy += axes.x * (nr.xy * 2 - 1);
        layer.roughness += axes.x * nr.w;
    }
    if (axes.z > 0) {
        float2 uv = float2(p.x, -p.y), u = float2(dx.x, -dx.y), v = float2(dy.x, -dy.y);
        float4 nr = sample_tiled_gradient(bump, uv, u, v);
        layer.color_height += axes.z * sample_tiled_gradient(albedo, uv, u, v);
        layer.slope.xy += axes.z * (nr.xy * 2 - 1);
        layer.roughness += axes.z * nr.w;
    }
    layer.color_height.rgb *= row.rgb;
    return layer;
}

// Insert in palette order. Only strictly smaller entries move down, so
// lower slot numbers win ties. Four retained entries match the original
// height blend. Filter weights before ranking, never material numbers.
[ForceInline] void consider_ground(inout float4 best, inout uint4 slots, float weight, uint slot) {
    bool4 shift = best < weight;
    bool4 carry = bool4(false, shift.xyz);
    best = select(carry, best.xxyz, max(best, weight));
    slots = select(carry, slots.xxyz, select(shift, uint4(slot), slots));
}

[ForceInline] void consider_group(inout float4 best, inout uint4 slots, float4 group, uint base) {
    [unroll] for (uint i = 0; i < 4; ++i) consider_ground(best, slots, group[i], base + i);
}

// Explicit bindings keep independent sizes and mip chains on both targets.
[ForceInline] GroundLayerSample ground_at_slot(uint slot, GroundProjection place, float paint) {
    GroundLayerSample empty = { float4(0), float3(0), 0 };
    if (paint <= 0) return empty;
    float4 row = ground_layers.rows[slot];
    switch (slot) {
        case 0: return ground_layer(albedo_height_0, normal_roughness_0, place, row);
        case 1: return ground_layer(albedo_height_1, normal_roughness_1, place, row);
        case 2: return ground_layer(albedo_height_2, normal_roughness_2, place, row);
        case 3: return ground_layer(albedo_height_3, normal_roughness_3, place, row);
        case 4: return ground_layer(albedo_height_4, normal_roughness_4, place, row);
        case 5: return ground_layer(albedo_height_5, normal_roughness_5, place, row);
        case 6: return ground_layer(albedo_height_6, normal_roughness_6, place, row);
        case 7: return ground_layer(albedo_height_7, normal_roughness_7, place, row);
        case 8: return ground_layer(albedo_height_8, normal_roughness_8, place, row);
        case 9: return ground_layer(albedo_height_9, normal_roughness_9, place, row);
        case 10: return ground_layer(albedo_height_10, normal_roughness_10, place, row);
        case 11: return ground_layer(albedo_height_11, normal_roughness_11, place, row);
        case 12: return ground_layer(albedo_height_12, normal_roughness_12, place, row);
        case 13: return ground_layer(albedo_height_13, normal_roughness_13, place, row);
        case 14: return ground_layer(albedo_height_14, normal_roughness_14, place, row);
        case 15: return ground_layer(albedo_height_15, normal_roughness_15, place, row);
    }
    return empty;
}

[ForceInline] SurfaceOutput painted_ground(float3 world, float3 normal, float3 far_color, float2 uv, out float height, out float bias) {
    height = 1;
    bias = 0;
    float3 dx = ddx(world) * exp2(view.texture_bias), dy = ddy(world) * exp2(view.texture_bias);
    float4 paint = sample_linear(ground_weights_0, uv);
    uint4 slots = uint4(0, 1, 2, 3);
    // A palette of four or fewer needs no ranking. An unused row has zero scale.
    float total;
    if (ground_layers.rows[4].w == 0) {
        float4 scale = float4(ground_layers.rows[0].w, ground_layers.rows[1].w, ground_layers.rows[2].w, ground_layers.rows[3].w);
        paint = select(scale > 0, paint, float4(0));
        total = dot(paint, float4(1));
    } else {
        float4 first = paint;
        float4 second = sample_linear(ground_weights_1, uv);
        float4 third = ground_layers.rows[8].w > 0 ? sample_linear(ground_weights_2, uv) : float4(0);
        float4 fourth = ground_layers.rows[12].w > 0 ? sample_linear(ground_weights_3, uv) : float4(0);
        total = dot(first + second + third + fourth, float4(1));
        paint = float4(0);
        consider_group(paint, slots, first, 0);
        consider_group(paint, slots, second, 4);
        consider_group(paint, slots, third, 8);
        consider_group(paint, slots, fourth, 12);
    }
    // No source. Fade fine detail to the landscape's macro color over the near LOD.
    float detail = saturate(total) * (1 - smoothstep(0.4 * LAND_NEAR, LAND_NEAR, view.ortho_span > 0 ? 1 : distance(view.eye.xyz, world)));
    if (total <= 0) return surface_output(normal, far_color, 1);
    paint /= dot(paint, float4(1));
    // Use the unmodified stroke for drainage. A bumpy texture must not
    // displace the painted boundary or make it vanish at the detail cutoff.
    for (uint j = 0; j < 4; ++j) bias += paint[j] * ground_layers.puddle_bias[slots[j]];
    if (detail <= 0) return surface_output(normal, far_color, 1);
    // Avoid sampling the two vertical planes on level ground.
    float3 axes = max(abs(normal) - 0.2, 0);
    axes *= axes;
    axes *= axes;
    GroundProjection place = { world, dx, dy, axes / dot(axes, float3(1)) };
    GroundLayerSample layers[4];
    [loop] for (uint i = 0; i < 4; ++i) layers[i] = ground_at_slot(slots[i], place, paint[i]);
    GroundLayerSample a = layers[0], b = layers[1], c = layers[2], d = layers[3];
    // No source. Raised features stay visible longer at a brush transition.
    float4 heights = float4(a.color_height.w, b.color_height.w, c.color_height.w, d.color_height.w);
    float4 level = paint + heights;
    float highest = max(max(level.x, level.y), max(level.z, level.w));
    float4 weights = paint * max(level - highest + 0.25, 0);
    weights /= dot(weights, float4(1));
    height = lerp(1.0, dot(weights, heights), detail);
    float3 color = a.color_height.rgb * weights.x + b.color_height.rgb * weights.y + c.color_height.rgb * weights.z + d.color_height.rgb * weights.w;
    float roughness = dot(weights, float4(a.roughness, b.roughness, c.roughness, d.roughness));
    float3 slope = a.slope * weights.x + b.slope * weights.y + c.slope * weights.z + d.slope * weights.w;
    normal = normalize(normal + detail * (slope - normal * dot(normal, slope)));
    // The weather pass uses the resulting normal and open sky for wetness and snow.
    SurfaceOutput surface = material_surface_output(normal, lerp(to_linear(far_color), color, detail), 1, lerp(1.0, roughness, detail), 0, float2(0));
    surface.material.a = (SURFACE_STANDS_STILL | SURFACE_HAS_MATERIAL) / 255.0;
    return surface;
}
