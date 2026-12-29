#include "plants.slang"
#include "canopy_data.slang"
#include "flat_renderer_surface.slang"
#include "samplers.slang"

// No source for the palette, coverage thresholds, crown framing or fade.
// Each projection spans 1.2 tree heights about the stem midpoint. The
// transparent margin keeps bilinear taps inside the tile even at mip four.
static const float TAU_TREE = 6.283185307;
static const float SPAN = 1.2;
static const float2 GRID = float2(TREE_COLUMNS, TREE_ROWS * TREE_COUNT);

// Reuse one physical tile per pole. The other rows sample every bearing.
[ForceInline] float2 atlas_cell(uint index, float shape) {
    return float2(index % TREE_COLUMNS, index / TREE_COLUMNS + shape * TREE_ROWS);
}

struct Axes { float3 side, up, back; };

[ForceInline] Axes basis(float azimuth, float elevation) {
    float s, c, h, r;
    sincos(azimuth, s, c);
    sincos(elevation, h, r);
    return { float3(c, 0, -s), float3(-s*h, r, -c*h), float3(s*r, h, c*r) };
}

[ForceInline] Axes projection(float2 tile) {
    return basis(tile.x * TAU_TREE / TREE_VIEWS, (tile.y / (TREE_LEVELS - 1) - 0.5) * (TAU_TREE * 0.5));
}

// Rectangles measured in the Poly Haven Jacaranda and Fir Tree 01 leaf
// atlases. The stems begin on different edges of the two source maps.
[ForceInline] float3 pigment(float2 uv, float shade, float pine, inout float3 normal) {
    if (shade < 0) {
        // Bark Willow is one metre wide. The trunk UV repeats along the
        // height of the normalized tree, with its seam at the back.
        float2 coord = float2(uv.x, -uv.y * lerp(6, 9, pine));
        float3 albedo = sample_repeating(tree_bark, coord).rgb;
        float2 bump = sample_repeating(tree_normal, coord).xy * 2 - 1;
        float3 tangent = float3(-normal.z, 0, normal.x);
        normal = normalize(normal + 0.68 * (tangent * bump.x + cross(tangent, normal) * bump.y));
        return to_srgb(albedo) * (-shade);
    }
    float2 broad = float2(0.994 - 0.768 * uv.y, 0.581 + 0.416 * uv.x);
    float2 fir = float2(0.627 + 0.341 * uv.x, 0.836 - 0.406 * uv.y);
    float4 leaf = pine > 0 ? sample_image(tree_needles, fir) : sample_image(tree_sprays, broad);
    if (leaf.a < 0.5) discard;
    return to_srgb(leaf.rgb) * shade;
}

struct CrownVertex {
    float4 position : SV_Position;
    float3 normal : NORMAL;
    float4 spray : SPRAY;
};

// Bake all bearings and both hemispheres from the mesh in one pass.
// Store material and local normal, never the lighting or weather.
[shader("vertex")]
CrownVertex crown_vs(uint id : SV_VulkanVertexID, uint instance : SV_VulkanInstanceID) {
    CrownPoint p = crown_points[id - 4];
    uint index = instance % TREE_PROJECTIONS;
    float shape = float(instance / TREE_PROJECTIONS);
    float2 tile = atlas_cell(index, shape);
    uint ring = index > 0 ? index - 1 : 0;
    float2 view_id = float2(ring % uint(TREE_VIEWS), 1 + ring / uint(TREE_VIEWS));
    Axes axes = projection(index == 0 ? float2(0, 0) : view_id);
    float3 v = p.point.xyz - float3(0, 0.5, 0);
    float2 plane = float2(dot(axes.side, v), -dot(axes.up, v)) / SPAN;
    float2 clip = ((tile + 0.5 + plane) / GRID - 0.5) * float2(2, -2);
    CrownVertex out;
    out.position = float4(clip, 0.5 + dot(axes.back, v) / SPAN, 1);
    out.normal = p.normal.xyz;
    out.spray = float4(p.uv.xy, p.point.w, float(uint(shape) & 1));
    return out;
}

[shader("fragment")]
float4 crown_fs(CrownVertex in) : SV_Target0 {
    float3 normal = normalize(in.normal);
    float3 color = pigment(in.spray.xy, in.spray.z, in.spray.w, normal);
    // Encode leaf energy in blue and a zero for bark. Filtering a branch
    // against foliage now gives a mixture instead of a black classification seam.
    float energy = in.spray.z > 0 ? color.g : 0;
    return float4(normal.xz * 0.5 + 0.5, energy, 1);
}

struct CardVertex {
    float4 position : SV_Position;
    float3 now : NOW;
    float3 before : BEFORE;
    float4 low : LOW;
    float4 high : HIGH;
    nointerpolation float4 blend : BLEND;
    nointerpolation float4 leaf : LEAF;
    nointerpolation float4 bark : BARK;
    nointerpolation float4 pose : POSE;
};

[ForceInline] float3 turn(float3 p, float2 yaw) {
    return float3(p.x * yaw.y + p.z * yaw.x, p.y, p.z * yaw.y - p.x * yaw.x);
}

[ForceInline] float2 angles(float3 to_eye) {
    float radius = length(to_eye.xz);
    return float2(radius > 0.00001 ? atan2(to_eye.x, to_eye.z) : 0, atan2(to_eye.y, max(0.00001, radius)));
}

[ForceInline] float2 tile_uv(float2 tile, float3 plane, float shape) {
    // The pole has no bearing. Always sample the same overhead or underside
    // tile there, rotating its UVs in world space as the camera crosses it.
    if (tile.y == 0 || tile.y == TREE_LEVELS - 1) tile.x = 0;
    Axes frame = projection(tile);
    float2 p = float2(dot(frame.side, plane), -dot(frame.up, plane));
    tile.x = tile.x >= TREE_VIEWS ? 0 : tile.x;
    uint index = tile.y == 0 ? 0 : 1 + uint((tile.y - 1) * TREE_VIEWS + tile.x);
    // Do not clamp the corners. Clamping vertex coordinates would squash
    // an oblique projection. The fragment pass rejects the empty rim.
    return (atlas_cell(index, shape) + p + 0.5) / GRID;
}

[ForceInline] float size_at(float3 eye, float3 root, float height) {
    if (canopy.bark.w <= 0) return height;
    float2 away = abs(root.xz - eye.xz);
    return height * (1 - smoothstep(0.75, 1.0, max(away.x, away.y) / canopy.bark.w));
}

// Stable local growth. The key comes from the planted coordinates, never
// from an index in the streaming pool or an order in the visibility list.
[ForceInline] uint branch_hash(uint x) {
    // The same integer finalizer as rand.CellRandom.
    x = (x ^ (x >> 16)) * 0x7feb352du;
    x = (x ^ (x >> 15)) * 0x846ca68bu;
    return x ^ (x >> 16);
}

[ForceInline] float random_leaf(uint x) { return float(branch_hash(x) >> 8) / 16777216.0; }

// No source for growth, sizes, phyllotaxis, pigment or flutter. A continuous
// bend field gives connected joints the same displacement, even at a fork.
// Let the small differences settle into the baked shape before the handoff.
[ForceInline] float3 bend_joint(float3 joint, float seed, float pine) {
    float phase = seed * 97.0;
    float height = saturate(joint.y);
    float amount = smoothstep(0.035, 0.42, height) * lerp(1.0, 0.48, pine);
    float s, c;
    sincos(phase + joint.y * 8 + dot(joint.xz, float2(5,-3)), s, c);
    float3 twist = float3(joint.z, 0, -joint.x) * (0.48 * s);
    float3 drift = float3(0.039 * c, dot(joint.xz, float2(c,s)) * 0.32, 0.043 * s);
    return (twist + drift) * amount;
}

// Grow alternating blades on a real twig. All vertices on a blade share
// the same attachment, orientation, length, midrib and wind phase.
[ForceInline] CrownPoint grow_leaf(CrownPoint bud, uint blade, uint corner, uint key, float pine) {
    uint k = branch_hash(key ^ blade);
    float t = (float(blade % LEAVES_PER_TWIG) + random_leaf(k)) / float(LEAVES_PER_TWIG);
    float3 joint = lerp(bud.point.xyz, bud.normal.xyz, t);
    float angle = float(blade) * 2.39996 + random_leaf(k + 1) * 1.18 + random_leaf(key) * TAU_TREE;
    float s, c;
    sincos(angle, s, c);
    float3 side = float3(c, 0, -s);
    float3 axis = normalize(float3(s, random_leaf(k + 2) * 1.14 - 0.45, c) + 0.28 * bud.uv.xyz);
    float3 n = normalize(cross(axis, side));
    float length = bud.point.w * lerp(0.25, 0.145, pine) * (0.48 + random_leaf(k + 3));
    float width = lerp(0.32, 0.055, pine);
    float along = corner == 0 ? 0 : (corner == 2 ? 1 : 0.48);
    float across = corner == 1 ? -1 : (corner == 3 ? 1 : 0);
    float ridge = corner == 4 ? 0.095 : 0;
    float3 offset = (axis * along + side * (across * width) + n * ridge) * length;
    CrownPoint point;
    point.point = float4(joint + offset, (0.56 + random_leaf(k + 4) * 0.43) * (0.8 + 0.2 * along + ridge));
    point.normal = float4(normalize(n + side * (across * 0.44)), joint.y);
    point.uv = float4(across, along, joint.xz);
    return point;
}

[shader("vertex")]
CardVertex canopy_vs(uint id : SV_VulkanVertexID, uint instance : SV_VulkanInstanceID) {
    TreeData tree = card_trees[card_ids[instance]];
    float3 root = tree.foot.xyz;
    float height = tree.foot.w * card_heights[uint(tree.variant)];
    bool shadow = canopy.limits.w > 0;
    float reach = max(0.001, min(canopy.limits.x, height * canopy.limits.y));
    float range = (view.ortho_span > 0 ? 1 : distance(view.eye.xyz, root)) / reach;
    float fade = shadow ? 1 : smoothstep(0.72, 1.0, range);
    float size = size_at(view.eye.xyz, root, height);
    CardVertex out = {};
    out.position = float4(0, 0, -1, 1);
    bool sprite = id < 4;
    if (size <= 0 || (sprite ? fade <= 0 : fade >= 1)) return out;

    uint key = branch_hash(asuint(root.x) ^ branch_hash(asuint(root.z)) ^ uint(tree.variant));
    float seed = random_leaf(key);
    float pine = float(uint(tree.variant) & 1);
    float shape = pine + (seed < 0.5 ? 0 : 2);
    float2 yaw;
    sincos(seed * TAU_TREE, yaw.x, yaw.y);
    float old_size = size_at(canopy.last_eye.xyz, root, height);
    float3 p, before;
    float width = 0.84 + random_leaf(key + 1) * 0.3;
    float2 lean = (float2(random_leaf(key + 2), random_leaf(key + 3)) - 0.5) * lerp(0.135, 0.06, pine);
    out.blend = float4(0, 0, fade, pine);
    out.pose = float4(yaw, seed, sprite ? 1 : 0);
    if (!sprite) {
        uint first = uint(shape * canopy.limits.z);
        uint point = id - 4;
        bool blade = point >= uint(canopy.last_eye.w);
        CrownPoint v;
        float growth = 1;
        float old_growth = 1;
        float old_range = view.ortho_span > 0 ? range : distance(canopy.last_eye.xyz, root) / reach;
        if (blade) {
            old_growth = 1 - smoothstep(LEAF_REACH * 0.65, LEAF_REACH, old_range);
            growth = 1 - smoothstep(LEAF_REACH * 0.65, LEAF_REACH, range);
            if (growth <= 0) return out;
            uint address = point - uint(canopy.last_eye.w);
            uint number = address / 5;
            CrownPoint bud = crown_points[first + uint(canopy.last_eye.w) + number / LEAVES_PER_TWIG];
            v = grow_leaf(bud, number, address % 5, key, pine);
        } else {
            v = crown_points[first + point];
        }
        float3 joint = float3(v.uv.z, v.normal.w, v.uv.w);
        float individuality = 1 - smoothstep(0.52, 1, range);
        float3 bend = bend_joint(joint, seed, pine);
        float3 delta = v.point.xyz - joint;
        if (v.point.w > 0 && !blade) {
            // A shoot may shorten or open out, but its stem stays attached.
            float r = random_leaf(key ^ (point - uint(v.uv.y * 3 + v.uv.x * (1 - 2 * v.uv.y))));
            bend += (r - 0.5) * (delta * 0.54 + float3(delta.z, -delta.x, -delta.x) * 0.68);
            v.point.w *= 1 + individuality * (r - 0.5) * 0.27;
        }
        p = turn(joint + growth * delta + individuality * bend, yaw);
        before = turn(joint + old_growth * delta + (1 - smoothstep(0.52, 1, old_range)) * bend, yaw);
        // Sink roots into sloped ground without tilting the rest of the trunk.
        float slope = dot(p.xz, float2(tree.slope_x, tree.slope_z));
        float ground = (1 - smoothstep(0.0, 0.065, p.y)) * clamp(slope, -0.04, 0.04);
        p.y += ground;
        before.y += ground;
        out.low = float4(v.uv.xy, v.point.w, blade ? 1 : 0);
        out.high = float4(turn(v.normal.xyz, yaw), 0);
    } else {
        // The orthographic shadow matrix contains the light direction.
        // Its eye and back fields still belong to the perspective camera.
        float3 light = float3(view.clip[0].z, view.clip[1].z, view.clip[2].z);
        float3 mid = float3(0, 0.5, 0);
        float3 toward = shadow ? normalize(light) : view.ortho_span > 0 ? view.back.xyz : view.eye.xyz - root - mid * size;
        float2 angle = angles(toward);
        Axes frame = basis(angle.x, angle.y);
        float2 xy = float2(id == 0 || id == 3 ? -0.5 : 0.5, id < 2 ? -0.5 : 0.5);
        // Trim the empty flanks of each projection before rasterization.
        xy.x *= lerp(0.91, 0.67, pine);
        float3 plane = xy.x * frame.side + xy.y * frame.up;
        p = mid + plane * SPAN;
        // Shear along the ray to keep the projected trunk rooted. Ease
        // toward a horizontal billboard for a steep overhead view.
        p += frame.back * plane.y * SPAN * frame.back.y / max(0.62, frame.up.y * frame.up.y);
        before = p;
        if (!shadow) {
            float2 last = view.ortho_span > 0 ? angle : angles(canopy.last_eye.xyz - root - mid * old_size);
            Axes old = basis(last.x, last.y);
            // At the poles the billboard turns about its own normal.
            // Track material motion there, not the spinning quad corners.
            float3 last_plane = plane - old.back * dot(plane, old.back);
            before = mid + last_plane * SPAN;
            before += old.back * last_plane.y * SPAN * old.back.y / max(0.62, old.up.y * old.up.y);
        }
        // Reproject the quad into each neighbouring tile. This also turns
        // the overhead views around their poles without a seam at north.
        float2 at = (float2((angle.x / TAU_TREE) - seed, angle.y * 2 / TAU_TREE + 0.5));
        at = float2(frac(at.x) * TREE_VIEWS, saturate(at.y) * (TREE_LEVELS - 1));
        float2 cell = min(floor(at), float2(TREE_VIEWS - 1, TREE_LEVELS - 2));
        // Barycentric interpolation keeps continuity across the diagonal
        // with three filtered taps. Both triangles share the same edge.
        float2 f = at - cell;
        float2 corner = f.x > f.y ? float2(1, 0) : float2(0, 1);
        out.blend.xy = float2(abs(f.x - f.y), min(f.x, f.y));
        float3 local = turn(plane, float2(-yaw.x, yaw.y));
        out.low = float4(tile_uv(cell, local, shape), tile_uv(cell + corner, local, shape));
        out.high = float4(tile_uv(cell + 1, local, shape), xy);
    }
    p.xz = p.xz * width + lean * p.y;
    before.xz = before.xz * width + lean * before.y;
    float3 position = root + p * size;
    position += tree_sway(canopy.wind, view.time, root.xz, size, canopy.field) * tree_bend(p.y);
    if (!shadow) {
        float3 old = root + before * old_size + tree_sway(canopy.last_wind, view.last_time, root.xz, old_size, canopy.last_field) * tree_bend(before.y);
        out.before = place_before(old);
    }
    out.position = to_clip(position);
    out.now = place_now(out.position);
    float3 hue = lerp(float3(0.82, 0.93, 1.08), float3(0.74, 0.85, 0.98), pine);
    hue *= lerp(float3(0.83, 0.92, 1.04), float3(1.20, 1.08, 0.82), frac(seed * 13.3));
    out.leaf = float4(canopy.leaf.rgb * hue / float3(0.31, 0.45, 0.16), canopy.leaf.w);
    out.bark = float4(canopy.bark.rgb * lerp(0.84, 1.14, frac(seed * 5.51)) / float3(0.34, 0.28, 0.21), 0);
    return out;
}

// Coverage and pigment are filtered together through the mip pyramid.
// The texture stores premultiplied attributes over transparent black.
[ForceInline] float4 sprite_sample(CardVertex in) {
    // Mesh generation limits the radius to 0.55 / SPAN. Reject samples
    // in the transparent gutter before reaching the next atlas cell.
    if (dot(in.high.zw, in.high.zw) > 0.47 * 0.47) discard;
    float4 a = sample_image(tree_atlas, in.low.xy);
    float4 b = sample_image(tree_atlas, in.low.zw);
    float4 c = sample_image(tree_atlas, in.high.xy);
    float4 texel = a * (1 - in.blend.x - in.blend.y) + b * in.blend.x + c * in.blend.y;
    if (texel.w < 0.36) discard;
    return texel;
}

[shader("fragment")]
SurfaceOutput canopy_fs(CardVertex in) {
    bool sprite = in.pose.w > 0;
    if (in.blend.z > 0 && in.blend.z < 1) {
        // Complementary screen-door coverage preserves opaque depth.
        float threshold = frac(52.982 * frac(dot(floor(in.position.xy), float2(0.06711, 0.00584)) + in.pose.z));
        if (sprite != (threshold < in.blend.z)) discard;
    }
    float3 normal;
    float3 color;
    float foliage;
    if (sprite) {
        float4 texel = sprite_sample(in);
        float3 data = texel.xyz / texel.w;
        float2 n = data.xy * 2 - 1;
        float3 local = float3(n.x, sqrt(saturate(1 - dot(n, n))), n.y);
        normal = turn(local, in.pose.xy);
        foliage = smoothstep(0.015, 0.22, data.z);
        float3 ratio = lerp(float3(0.80, 1, 0.57), float3(0.84, 1, 0.68), in.blend.w);
        color = lerp(in.bark.rgb * float3(0.28, 0.235, 0.185), in.leaf.rgb * ratio * max(0.22, data.z), foliage);
    } else {
        normal = normalize(in.high.xyz);
        if (in.low.w > 0) color = lerp(float3(0.40, 0.53, 0.22), float3(0.26, 0.41, 0.2), in.blend.w) * in.low.z;
        else color = pigment(in.low.xy, in.low.z, in.blend.w, normal);
        foliage = in.low.z > 0 ? 1 : 0;
        color *= lerp(in.bark.rgb, in.leaf.rgb, foliage);
    }
    SurfaceOutput surface = moving_surface_output(normalize(normal), float4(color, 0), screen_motion(in.now, in.before));
    surface.normal.w = foliage * in.leaf.w;
    return surface;
}

[shader("fragment")]
void canopy_shadow_fs(CardVertex in) { sprite_sample(in); }
