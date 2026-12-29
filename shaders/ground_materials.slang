// Tri-planar projection follows Geiss, GPU Gems 3, chapter 1. Blend perturbations
// in world space instead of treating the three tangent frames as one.
struct GroundLayerSample { float4 color_height; float3 slope; float roughness; };
struct GroundProjection { float3 p, dx, dy, axes; };

[ForceInline] GroundLayerSample ground_layer(Texture2D<float4> albedo, Texture2D<float4> bump, GroundProjection place, float4 row, float paint) {
    GroundLayerSample layer = { float4(0), float3(0), 0 };
    if (paint <= 0) return layer;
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

[ForceInline] SurfaceOutput painted_ground(float3 world, float3 normal, float3 far_color, float4 paint) {
    float3 dx = ddx(world) * exp2(view.texture_bias), dy = ddy(world) * exp2(view.texture_bias);
    float4 scale = float4(ground_layers.rows[0].w, ground_layers.rows[1].w, ground_layers.rows[2].w, ground_layers.rows[3].w);
    paint *= step(1e-8, scale);
    float total = dot(paint, float4(1));
    // No source. Fade fine detail to the landscape's macro color over the near LOD.
    float detail = saturate(total) * (1 - smoothstep(0.4 * LAND_NEAR, LAND_NEAR, view.ortho_span > 0 ? 1 : distance(view.eye.xyz, world)));
    if (detail <= 0) return surface_output(normal, far_color, 1);
    paint /= total;
    // Avoid sampling the two vertical planes on level ground.
    float3 axes = max(abs(normal) - 0.2, 0);
    axes *= axes;
    axes *= axes;
    GroundProjection place = { world, dx, dy, axes / dot(axes, float3(1)) };
    GroundLayerSample a = ground_layer(albedo_height_0, normal_roughness_0, place, ground_layers.rows[0], paint.x);
    GroundLayerSample b = ground_layer(albedo_height_1, normal_roughness_1, place, ground_layers.rows[1], paint.y);
    GroundLayerSample c = ground_layer(albedo_height_2, normal_roughness_2, place, ground_layers.rows[2], paint.z);
    GroundLayerSample d = ground_layer(albedo_height_3, normal_roughness_3, place, ground_layers.rows[3], paint.w);
    // No source. Raised features stay visible longer at a brush transition.
    float4 level = paint + float4(a.color_height.w, b.color_height.w, c.color_height.w, d.color_height.w);
    float highest = max(max(level.x, level.y), max(level.z, level.w));
    float4 weights = paint * max(level - highest + 0.25, 0);
    weights /= dot(weights, float4(1));
    float3 color = a.color_height.rgb * weights.x + b.color_height.rgb * weights.y + c.color_height.rgb * weights.z + d.color_height.rgb * weights.w;
    float roughness = dot(weights, float4(a.roughness, b.roughness, c.roughness, d.roughness));
    float3 slope = a.slope * weights.x + b.slope * weights.y + c.slope * weights.z + d.slope * weights.w;
    normal = normalize(normal + detail * (slope - normal * dot(normal, slope)));
    // The weather pass uses the resulting normal and open sky for wetness and snow.
    SurfaceOutput surface = material_surface_output(normal, lerp(to_linear(far_color), color, detail), 1, lerp(1.0, roughness, detail), 0, float2(0));
    surface.material.a = (SURFACE_STANDS_STILL | SURFACE_HAS_MATERIAL) / 255.0;
    return surface;
}
