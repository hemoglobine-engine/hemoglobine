#include "weather.slang"
#include "flat_renderer_surface.slang"

static const float GRASS_ROUGHNESS = 0.9;

// `now` and `before` are for `screen_motion`.
struct GrassFragment { float4 position : SV_Position; float3 normal : NORMAL; float3 color : COLOR; float3 now : NOW; float3 before : BEFORE; };

// How far the tip of a blade leans to the side, as a share of its height. `wind` is that of GrassStyleData.
[ForceInline] float2 blade_lean(float2 root, float2 lean_at_rest, float random, float4 wind, float time, float4 field[3]) {
    if (field[0].w > 0) return lean_at_rest + wind_at(field, root) / WIND_REFERENCE;
    float gust = noise2((root - wind.zw) * 0.16), flutter = 0.12 * sin(time * 6.1 + random * 40);
    return lean_at_rest + wind.xy * (0.25 + 1.3 * gust + flutter);
}

// `share` is 0 at the root and 1 at the tip.
[ForceInline] float3 on_blade(float3 root, float2 lean, float2 from_middle, float height, float share) {
    root.xz += share * lean * height + from_middle;
    root.y += share * height / sqrt(1 + dot(lean, lean));
    return root;
}

[shader("vertex")]
GrassFragment grass_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    GrassTuftData tuft = tufts[instance_id];
    float3 root = tuft.position.xyz;
    uint corner = vertex_id % 3;
    float blade = float(vertex_id / 3);
    float4 random = float4(hash21(float2(tuft.random * 971, blade)), hash21(float2(blade, tuft.random * 613)), hash21(float2(tuft.random * 383, blade + 7)), hash21(float2(blade + 11, tuft.random * 751)));
    // The game may fill its grass grid around the player even while the editor looks elsewhere.
    float2 center = view.ortho_span > 0 ? style.center : view.eye.xz;
    float distance = length(root.xz - center), last = GRASS_REACH * (0.35 + 0.65 * sqrt(tuft.random));
    float grown = 1 - smoothstep(0.8 * last, last, distance);
    GrassFragment out;
    out.position = float4(0, 0, -1, 1);
    out.normal = float3(0, 1, 0);
    out.color = out.now = out.before = 0;
    if (grown <= 0) return out;
    float angle = random.x * 6.2831853, height = style.blade_height * tuft.position.w * (0.55 + 0.45 * random.y) * grown;
    float2 facing = float2(cos(angle), sin(angle)), side = float2(-facing.y, facing.x);
    root.xz += facing * 0.13 * random.z;
    root.y += dot(facing * 0.13 * random.z, tuft.slope);
    float depth = view_depth(root), pixel = 1 / pixels_per_meter_at(depth), half_width = 0.5 * max(style.blade_width, 1.2 * pixel);
    float2 lean_at_rest = facing * (0.25 + 0.35 * random.w), from_middle = (corner == 2 ? 0 : (corner == 0 ? -half_width : half_width)) * side;
    float share = corner == 2 ? 1 : 0;
    float3 ground_normal = normalize(float3(-tuft.slope.x, 1, -tuft.slope.y));
    out.position = to_clip(on_blade(root, blade_lean(root.xz, lean_at_rest, tuft.random, style.wind, view.time, style.field), from_middle, height, share));
    out.now = place_now(out.position);
    out.before = place_before(on_blade(root, blade_lean(root.xz, lean_at_rest, tuft.random, style.last_wind, view.last_time, style.last_field), from_middle, height, share));
    out.normal = normalize(ground_normal + 0.35 * float3(facing.x, 0, facing.y));
    out.color = lerp(style.root_color.rgb, style.tip_color.rgb, share) * (0.88 + 0.24 * tuft.random);
    return out;
}

[shader("fragment")]
SurfaceOutput grass_fs(GrassFragment in) { return moving_surface_output(normalize(in.normal), float4(in.color, (1 - GRASS_ROUGHNESS) * 127 / 255), screen_motion(in.now, in.before)); }
