#include "plants.slang"
#include "canopy_data.slang"
#include "flat_renderer_surface.slang"

struct CardVertex {
    float4 position : SV_Position;
    float2 uv : UV;
    float3 now : NOW;
    float3 before : BEFORE;
    nointerpolation float3 right : SIDE;
    nointerpolation float2 variant : VARIANT;
    nointerpolation float4 leaf : LEAF;
    nointerpolation float3 bark : BARK;
};

// No source for the shapes and the mask. Odd variants have a tapering crown.
// Keep the central card in both levels and shrink the crossed pair before
// changing the draw. Only the central card turns with the viewer.
[shader("vertex")]
CardVertex canopy_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    TreeData tree = card_trees[card_ids[instance_id]];
    float3 root = tree.foot.xyz;
    float height = tree.foot.w * card_heights[uint(tree.variant)];
    // The trees end at canopy.bark.w, along x and z like the chunk range on the CPU.
    // No source for 0.75. It is the share of the side cards below.
    if (canopy.bark.w > 0) {
        float2 away = abs(root.xz - view.eye.xz);
        height *= 1 - smoothstep(0.75, 1.0, max(away.x, away.y) / canopy.bark.w);
    }
    float seed = hash21(root.xz);
    uint card = vertex_id / 6, corner = vertex_id % 6;
    float x = corner == 0 || corner == 3 || corner == 5 ? -1 : 1;
    float y = corner == 0 || corner == 1 || corner == 3 ? 0 : 1;
    float taper = float(uint(tree.variant) & 1);
    float half_width = height * lerp(0.26, 0.18, taper);
    float angle = 3.14159265 * seed + float(card) * 1.57079633;
    float3 right = card == 0 ? canopy.right.xyz : float3(cos(angle), 0, sin(angle));
    float3 last_right = card == 0 ? canopy.last_right.xyz : right;
    if (card != 0 && canopy.right.w > 0) {
        half_width *= 1 - smoothstep(0.75, 1.0, distance(view.eye.xyz, root) / canopy.right.w);
    }
    float3 stem = root + float3(0, height * y, 0);
    float3 position = stem + x * half_width * right + tree_sway(canopy.wind, view.time, root.xz, height) * tree_bend(y);
    float3 previous = stem + x * half_width * last_right + tree_sway(canopy.last_wind, view.last_time, root.xz, height) * tree_bend(y);
    CardVertex out;
    out.position = to_clip(position);
    out.uv = float2(x, y);
    out.now = place_now(out.position);
    out.before = place_before(previous);
    out.right = dot(float3(-right.z, 0, right.x), view.eye.xyz - root) < 0 ? -right : right;
    out.variant = float2(seed + card * 0.37, taper);
    out.leaf = float4(canopy.leaf.rgb * lerp(0.84, 1.16, seed), canopy.leaf.w);
    out.bark = canopy.bark.rgb;
    return out;
}

// Returns the cover of the leaf clusters. The same cutout goes to the sun and
// the surface. As individual leaves shrink below a pixel, keep the silhouette.
[ForceInline] float leaf_mask(CardVertex card) {
    float2 uv = card.uv, p = float2(uv.x, uv.y * 2);
    float seed = card.variant.x;
    float broad = 1 - length(float2(uv.x, (uv.y - 0.67) * 3.1));
    float conifer = min(uv.y - 0.2, (1 - uv.y) * 1.12 - abs(uv.x) + 0.095 * sin(uv.y * 54 + seed));
    float shape = lerp(broad, conifer, card.variant.y);
    shape += 0.24 * (noise2(5 * p + seed * 31) - 0.6);
    float2 cell = p * 32 + seed * 120;
    float2 square = floor(cell), local = frac(cell) - 0.5;
    float angle = hash21(square) * 6.28318531;
    float2 blade = float2(cos(angle), sin(angle));
    float ellipse = length(float2(dot(local, blade), 1.6 * dot(local, float2(-blade.y, blade.x))));
    float resolved = 1 - smoothstep(0.2, 1.0, max(fwidth(cell.x), fwidth(cell.y)));
    float edge = shape - resolved * max(0, ellipse - 0.37) * 0.9;
    float trunk = 0.072 - 0.06 * uv.y - abs(uv.x);
    if (edge < 0 && (uv.y > 0.62 || trunk < 0)) discard;
    return edge >= 0 ? 0.68 + 0.32 * noise2(p * 16 + seed * 73) : 0;
}

[shader("fragment")]
SurfaceOutput canopy_fs(CardVertex in) {
    float cover = leaf_mask(in);
    float3 facing = float3(-in.right.z, 0, in.right.x);
    float3 normal = normalize(facing + float3(0, 0.5 * in.uv.y, 0) + in.right * in.uv.x);
    float3 color = cover > 0 ? in.leaf.rgb * cover : in.bark;
    SurfaceOutput surface = moving_surface_output(normal, float4(color, 0), screen_motion(in.now, in.before));
    surface.normal.w = cover > 0 ? in.leaf.w : 0;
    return surface;
}

[shader("fragment")]
void canopy_shadow_fs(CardVertex in) { leaf_mask(in); }
