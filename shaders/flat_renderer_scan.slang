// The hidden parts of a character as a grid with a bright rim and one line that sweeps down the picture. The pattern and its numbers are those of SANG, sang/gpu_wgsl_geometry.blood, WGSL_XRAY_FS.
// Three passes draw it. The fronts say where a character is itself the nearest thing. The shapes keep the nearest hidden surface. The last pass puts the pattern over the picture.
#include "flat_renderer_outlines.slang"
#include "flat_renderer_materials.slang"
#include "fullscreen.slang"

static const float MIN_GRID_SPACING = 2, GRID_SHARE = 0.95, RIM_POWER = 2, SWEEP_SHARE = 0.4, SWEEP_REACH = 24;

// The two mask passes read the depth of the scene from slot 0, as the mask of the outlines does.
[[vk::binding(1, 1)]] Texture2D<uint> scan_fronts : register(t1);
[[vk::binding(0, 1)]] Texture2D<float4> scan_shapes : register(t0);

struct ScanVertex { float4 at : SV_Position; float distance : DISTANCE; float3 position : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD; nointerpolation uint scan : SCAN; };

[ForceInline] ScanVertex scan_vertex(uint i, uint k, float2 uv) {
    uint instance = shown[k];
    ScanVertex out;
    out.position = placed(stands[instance], verts[i], out.normal);
    out.at = to_clip(out.position);
    out.distance = view_depth(out.position);
    out.uv = uv;
    out.scan = scan_indices[instance];
    return out;
}

[shader("vertex")]
ScanVertex scan_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) { return scan_vertex(i, k, 0); }

// For the materials with a mask of their own.
[shader("vertex")]
ScanVertex masked_scan_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) { return scan_vertex(i, k, texture_coordinates[i]); }

// The scene has another size and another jitter than the picture. So along the edge of an arm the nearest texel can hold the arm, where this picture shows the body behind it. The farthest of the texels around the pixel cannot.
[ForceInline] bool is_covered(float2 pixel, float distance) {
    float covering = covering_depth(distance);
    int2 texel = int2(max(pixel * output_size.zw * view.size.xy + view.jitter, 0.0)), last = int2(view.size.xy) - 1;
    float farthest = 1;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) farthest = min(farthest, scene_depth_for_mask[uint2(clamp(texel + int2(x, y), 0, last))]);
    return farthest > covering;
}

// The number of the character that is seen here, or 0 where something else hides the nearest of them.
[ForceInline] uint scan_front(ScanVertex in) { return is_covered(in.at.xy, in.distance) ? 0 : scans[in.scan].owner; }

// How much the surface faces the eye, then the opacity and the density of its character. A character that is seen here hides its other parts by itself, so these do not count.
[ForceInline] float4 scan_shape(ScanVertex in) {
    ScanData scan = scans[in.scan];
    if (!is_covered(in.at.xy, in.distance) || scan_fronts[uint2(in.at.xy)] == scan.owner) discard;
    float3 to_eye = view.ortho_span > 0 ? view.back.xyz : normalize(view.eye.xyz - in.position);
    return float4(abs(dot(normalize(in.normal), to_eye)), scan.opacity, scan.density, 0);
}

[ForceInline] bool is_scan_cut_out(ScanVertex in) { return is_cut_out(base_color(float4(in.uv, in.uv), float3(1)).a); }

[shader("fragment")]
uint scan_front_fs(ScanVertex in) : SV_Target { return scan_front(in); }

[shader("fragment")]
uint masked_scan_front_fs(ScanVertex in) : SV_Target {
    bool is_cut = is_scan_cut_out(in);
    uint number = scan_front(in);
    if (is_cut) discard;
    return number;
}

[shader("fragment")]
float4 scan_shape_fs(ScanVertex in) : SV_Target { return scan_shape(in); }

[shader("fragment")]
float4 masked_scan_shape_fs(ScanVertex in) : SV_Target {
    bool is_cut = is_scan_cut_out(in);
    float4 shape = scan_shape(in);
    if (is_cut) discard;
    return shape;
}

[ForceInline] float scan_pattern(float2 pixel) {
    float4 shape = scan_shapes[uint2(pixel)];
    if (shape.y <= 0) discard;
    // At pitches of four pixels or less the fractional stripe can fall
    // entirely between pixel centres. Align a one-pixel line there, blending
    // back to the original fractional width and phase at the usual pitch.
    float pitch = max(scan_fill.grid_spacing / shape.z, MIN_GRID_SPACING);
    float fine = saturate((7.0 - pitch) / 3.0);
    float2 nearest = abs(frac((pixel - 0.5 * fine) / pitch + 0.5) - 0.5) * pitch;
    float grid = 1 - smoothstep(0.03 * pitch, lerp(0.12 * pitch, 1.0, fine), min(nearest.x, nearest.y));
    float rim = pow(saturate(1 - shape.x), RIM_POWER);
    float sweep = 1 - smoothstep(0.0, SWEEP_REACH, abs(pixel.y - scan_fill.sweep_row));
    return saturate(grid * GRID_SHARE + rim * scan_fill.rim + sweep * SWEEP_SHARE) * shape.y;
}

[shader("fragment")]
float4 scan_fs(Full in) : SV_Target { return float4(scan_fill.color.rgb, scan_pattern(in.at.xy)); }

[shader("fragment")]
float4 scan_linear_fs(Full in) : SV_Target { return float4(to_linear(saturate(scan_fill.color.rgb)) * film.display.x, scan_pattern(in.at.xy)); }
