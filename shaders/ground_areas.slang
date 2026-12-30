// Marked areas on the ground. The profiles and their numbers are those of SANG (MIT), fx_decal_alpha in sang/gpu_wgsl_fx.blood.
#include "camera.slang"

// The share of the distance to the camera by which an area lies in front of the ground. Z_FIGHTING_DEPTH_SCALE in area_fill.slang is 1 more.
static const float AREA_DEPTH_BIAS = 0.002;
static const float HIDDEN_STRENGTH = 0.5;

struct AreaFragment {
    float4 position : SV_Position;
    float2 uv : TEXCOORD;
    nointerpolation float4 color : COLOR;
    nointerpolation float2 seed : SEED;
    nointerpolation float fill : FILL;
    nointerpolation uint shape : SHAPE;
};

// `uv.x` runs from -1 to 1 along the length, and `uv.y` along the width.
[ForceInline] AreaFragment area_corner(AreaData area, uint vertex_id) {
    AreaFragment out;
    out.uv = float2((vertex_id & 1) != 0 ? 1 : -1, (vertex_id & 2) != 0 ? 1 : -1);
    float3 world = area.center.xyz + area.along.xyz * out.uv.x + area.across.xyz * out.uv.y;
    out.position = to_clip(world);
    out.position.z += AREA_DEPTH_BIAS * (view.ortho_span > 0 ? view_depth(world) / view.ortho_span : out.position.z);
    out.color = area.color;
    // The noise repeats nowhere near an offset below 64, which is the range of the seeds in effects_view.slang.
    float2 words = float2(area.seed & 65535u, area.seed >> 16u);
    out.seed = 64 * float2(hash21(words), hash21(words + 0.5));
    out.fill = area.fill;
    out.shape = area.shape;
    return out;
}

[ForceInline] float burn_noise(float2 point) { return 0.65 * noise2(point) + 0.35 * noise2(point * 2.03 + float2(11.3, 5.7)); }

[ForceInline] float area_mask(float2 uv, uint shape, float fill, float2 seed) {
    float r = length(uv), t = uv.x * 0.5 + 0.5, side = abs(uv.y);
    if (shape == 0) return (1 - smoothstep(0.92, 1, r)) * (1 - smoothstep(fill - 0.03, fill, r));
    if (shape == 1) {
        float band = smoothstep(0.90, 0.95, r) * (1 - smoothstep(0.985, 1, r));
        // It fills clockwise from local -X, seen from above.
        float around = atan2(uv.y, uv.x) / 6.2831853 + 0.5;
        return fill < 0.999 ? band * (1 - smoothstep(fill - 0.02, fill, around)) : band;
    }
    if (shape == 2) return smoothstep(0, 0.08, t - side) * smoothstep(0, 0.04, t) * (1 - smoothstep(0.94, 1, t)) * (1 - smoothstep(fill - 0.04, fill, t));
    if (shape == 3) return (1 - smoothstep(0.78, 1, side)) * (1 - smoothstep(0.94, 1, t)) * (1 - smoothstep(fill - 0.03, fill, t));
    float soot = burn_noise(uv * 2.6 + seed);
    float rim = 0.75 + 0.2 * soot;
    float density = 0.55 + 0.45 * smoothstep(0.25, 0.75, soot);
    return (1 - smoothstep(rim * 0.72, rim, r)) * (1 - smoothstep(fill - 0.04, fill, r)) * density;
}

[shader("vertex")]
AreaFragment ground_area_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) { return area_corner(areas[instance_id], vertex_id); }

[shader("fragment")]
float4 ground_area_fs(AreaFragment in) : SV_Target { return in.color * area_mask(in.uv, in.shape, in.fill, in.seed); }

// An area without the option shrinks to a point here.
[shader("vertex")]
AreaFragment hidden_area_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    AreaData area = areas[instance_id];
    AreaFragment out = area_corner(area, vertex_id);
    if (area.see_through == 0) out.position = float4(0, 0, 0, 1);
    return out;
}

// A solid thing is in front of each of these pixels. Only a character has a negative alpha there, see normal_alpha in flat_renderer_surface.slang.
[shader("fragment")]
float4 hidden_area_fs(AreaFragment in) : SV_Target {
    if (surface_normals[uint2(in.position.xy)].a < 0) discard;
    return in.color * (HIDDEN_STRENGTH * area_mask(in.uv, in.shape, in.fill, in.seed));
}
