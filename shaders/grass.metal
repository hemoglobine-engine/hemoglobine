#include "flat_renderer_surface.metal"

struct GrassFragment { float4 position [[position]]; float3 normal; float3 color; };

vertex GrassFragment grass_vs(uint vertex_id [[vertex_id]], uint instance_id [[instance_id]], constant View& view [[buffer(VIEW_SLOT)]], GRASS_ARGS) {
    GrassTuftData tuft = tufts[instance_id];
    float3 root = tuft.position.xyz;
    uint corner = vertex_id % 3;
    float blade = float(vertex_id / 3);
    float4 random = float4(hash21(float2(tuft.random * 971, blade)), hash21(float2(blade, tuft.random * 613)), hash21(float2(tuft.random * 383, blade + 7)), hash21(float2(blade + 11, tuft.random * 751)));
    float distance = length(root.xz - view.eye.xz), last = GRASS_REACH * (0.35 + 0.65 * sqrt(tuft.random));
    float grown = 1 - smoothstep(0.8 * last, last, distance);
    GrassFragment out;
    out.position = float4(0, 0, -1, 1);
    out.normal = float3(0, 1, 0);
    out.color = 0;
    if (grown <= 0) return out;
    float angle = random.x * 6.2831853, height = style.blade_height * tuft.position.w * (0.55 + 0.45 * random.y) * grown;
    float2 facing = float2(cos(angle), sin(angle)), side = float2(-facing.y, facing.x);
    root.xz += facing * 0.13 * random.z;
    root.y += dot(facing * 0.13 * random.z, tuft.slope);
    float depth = view_depth(view, root), pixel = 1 / pixels_per_meter_at(view, depth), half_width = 0.5 * max(style.blade_width, 1.2 * pixel);
    float gust = noise2((root.xz - style.wind.zw) * 0.16), flutter = 0.12 * sin(view.time * 6.1 + tuft.random * 40);
    float2 lean = facing * (0.25 + 0.35 * random.w) + style.wind.xy * (0.25 + 1.3 * gust + flutter);
    float share = corner == 2 ? 1 : 0;
    float3 position = root;
    position.xz += share * lean * height + (corner == 2 ? 0 : (corner == 0 ? -half_width : half_width)) * side;
    position.y += share * height / sqrt(1 + dot(lean, lean));
    float3 ground_normal = normalize(float3(-tuft.slope.x, 1, -tuft.slope.y));
    out.position = to_clip(view, position);
    out.normal = normalize(ground_normal + 0.35 * float3(facing.x, 0, facing.y));
    out.color = mix(style.root_color.rgb, style.tip_color.rgb, share) * (0.88 + 0.24 * tuft.random);
    return out;
}

fragment SurfaceOutput grass_fs(GrassFragment in [[stage_in]]) { return surface_output(normalize(in.normal), in.color, 0.9); }
