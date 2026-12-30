// Worn edges and grime in joints. The light pass lays both over a surface as thin bands, and no model file holds anything for them.
// A point lies in a band when the plane of a neighbour in the picture meets the plane of the point nearer than the width of the band, and the two normals turn by more than a hard edge from each other.
// Where each face lies below the plane of the other one, the edge is convex and gets the lighter edge band. Where each lies above the plane of the other one, the two form a joint and get the darker joint band.
// The picture alone says where the edges are. The curvature of the Workbench of Blender 3.6 (workbench_curvature_lib.glsl) reads the normals of the neighbours in the same way.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"

// Metres on each face, from the edge. 1/8 inch, the largest standard radius of an eased edge on lumber of 2 inches (NELMA, "Standard Grading Rules for Northeastern Lumber", section 10, 2021, paragraph 710.0 (a)).
static const float EDGE_BAND_WIDTH = 0.003175;
// Metres on each face, from the joint. No source.
static const float JOINT_BAND_WIDTH = 0.02;
// The cosine and the sine of 35 degrees. Faces that turn less than that count as one smooth surface (`SHARP` in tools/levels.py).
static const float HARD_EDGE_COSINE = 0.8191520, HARD_EDGE_SINE = 0.5735764;
// What the colour is multiplied with on a ridge at full strength: 1 + 2 * 0.25 / 0.5 (Blender 3.6, workbench_curvature_lib.glsl and workbench_effect_cavity.c, with the usual ridge factor 1).
static const float EDGE_GAIN = 2.0;
// What a valley at full strength keeps of the colour: 1 - 2 * 0.25 / 0.7 (the same files, with the usual valley factor 1).
static const float JOINT_KEPT = 0.2857143;
// Grime has no gloss. No source.
static const float JOINT_ROUGHNESS = 1.0;
// A band that is narrower than this many pixels is not drawn, and from twice as many on it has its full strength. Half a pixel is the miss that a level of detail is allowed (`MISS_PX` in tools/levels.py).
static const float SMALLEST_BAND_PIXELS = 0.5;
// 1 / cos(22.5 degrees). Eight taps at this share of a width see every edge that lies nearer than the width.
static const float RING_REACH = 1.0823922;
// The sky has the depth 0. This depth puts its place far behind every surface. No source: each small number gives the same picture.
static const float SKY_DEPTH = 1e-5;
// Eight directions for the edge band, and eight between them for the joint band: the cosine and the sine of each 22.5 degrees.
static const float2 EDGE_RING[16] = {
    float2(1, 0), float2(0.7071068, 0.7071068), float2(0, 1), float2(-0.7071068, 0.7071068), float2(-1, 0), float2(-0.7071068, -0.7071068), float2(0, -1), float2(0.7071068, -0.7071068),
    float2(0.9238795, 0.3826834), float2(0.3826834, 0.9238795), float2(-0.3826834, 0.9238795), float2(-0.9238795, 0.3826834), float2(-0.9238795, -0.3826834), float2(-0.3826834, -0.9238795), float2(0.3826834, -0.9238795), float2(0.9238795, -0.3826834)
};

// An instance of a model says with `SURFACE_TAKES_EDGE_BANDS` that it takes the bands. The third number of `edge_bands` gives them to every surface with a motion of its own.
[ForceInline] bool takes_edge_bands(uint flags) {
    return (flags & SURFACE_TAKES_EDGE_BANDS) != 0 || (settings.edge_bands.z > 0 && (flags & SURFACE_HAS_MOTION) != 0);
}

// The surface with its bands. `pixel` is the place of the surface in the picture.
[ForceInline] SurfacePoint edged(SurfacePoint surface, float2 pixel) {
    float2 strength = settings.edge_bands.xy;
    if (strength.x <= 0 && strength.y <= 0) return surface;
    float3 position = surface.position, normal = surface.normal;
    // A normal shorter than 0.5 is none, as in tools/levels.py. What glows is a light and has no worn edge.
    if (surface.glow > 0 || dot(normal, normal) < 0.25) return surface;
    uint flags = uint(round(surface_material[uint2(pixel)].a * 255));
    if (!takes_edge_bands(flags)) return surface;
    float per_meter = pixels_per_meter_at(view_depth(position));
    float2 widths = float2(EDGE_BAND_WIDTH, JOINT_BAND_WIDTH);
    strength *= saturate(widths * per_meter / SMALLEST_BAND_PIXELS - 1);
    if (strength.x <= 0 && strength.y <= 0) return surface;
    // A band is as wide as one pixel at the least, so that no pixel between two that have it misses it.
    float2 wide = max(widths, 1 / per_meter);
    // The same choice of a second axis as for a decal in modules/rendering/flat_renderer/decals.blood.
    float3 right = normalize(cross(abs(normal.y) > 0.99 ? float3(0, 0, -1) : float3(0, 1, 0), normal)), ahead = cross(normal, right);
    // How far the nearest edge and the nearest joint are, as shares of their widths. 1 is none.
    float edge = 1, joint = 1;
    float3 beyond = float3(0);
    uint count = strength.y > 0 ? 16 : 8;
    for (uint i = 0; i < count; i++) {
        bool is_inner = i < 8;
        float3 aside = (right * EDGE_RING[i].x + ahead * EDGE_RING[i].y) * ((is_inner ? wide.x : wide.y) * RING_REACH);
        float4 clip = to_clip(position + aside);
        if (clip.w <= view.near_distance) continue;
        float2 at = (clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
        if (any(at < 0) || any(at >= view.size.xy)) continue;
        uint2 place = uint2(at);
        if (all(place == uint2(pixel))) continue;
        float3 there = point_at(float2(place) + 0.5, max(surface_depth[place], SKY_DEPTH)) - position;
        float3 other = surface_normal[place].xyz;
        // How high the neighbour lies above the plane of the point, and the point above the plane of the neighbour.
        float over = dot(there, normal), under = -dot(there, other);
        bool is_met = false;
        if (dot(other, other) > 0.25 && dot(normal, other) < HARD_EDGE_COSINE && over * under > 0) {
            if (takes_edge_bands(uint(round(surface_material[place].a * 255)))) {
                // The way from the point to the line where the two planes meet, on the plane of the point. The lower bound is that of camera.slang.
                float away = abs(under) / max(length(cross(normal, other)), 1e-4);
                if (over > 0) joint = min(joint, away / wide.y);
                else if (away < edge * wide.x) {
                    edge = away / wide.x;
                    beyond = other;
                }
                is_met = true;
            }
        }
        // The face of the point ends before the neighbour, and what follows the face behind the edge is hidden. The edge lies between the two, so the middle of the band counts.
        if (!is_met && is_inner && (flags & SURFACE_CUT_RIM) == 0 && -over > HARD_EDGE_SINE * length(there) && edge > 0.5) {
            edge = 0.5;
            beyond = float3(0);
        }
    }
    float wear = (1 - edge) * strength.x, grime = (1 - joint) * strength.y;
    // On a convex edge the normal turns to the mean of the two faces, as on a rounded edge.
    surface.normal = normalize(normal + beyond * wear);
    surface.color = saturate(surface.color * (1 + (EDGE_GAIN - 1) * wear)) * (1 - (1 - JOINT_KEPT) * grime);
    surface.roughness = lerp(surface.roughness, JOINT_ROUGHNESS, grime);
    return surface;
}
