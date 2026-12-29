#include "camera.slang"
static const float Z_FIGHTING_DEPTH_SCALE = 1.002;

struct StreakFragment { float4 position : SV_Position; nointerpolation float2 start : START; nointerpolation float2 end : END; nointerpolation float4 color : COLOR; nointerpolation float2 half_widths : HALF_WIDTH; nointerpolation float2 opacities : OPACITY; nointerpolation float softness : SOFTNESS; };

[ForceInline] float2 clip_to_pixel(float4 clip) { return (clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy; }

[ForceInline] float soft_coverage(float distance, float half_width, float softness, float pixel) {
    return 1 - smoothstep(half_width * (1 - softness) - 0.5 * pixel, half_width + 0.5 * pixel, distance);
}

[shader("vertex")]
StreakFragment streak_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    StreakData streak = streaks[instance_id];
    float4 start_clip = to_clip(streak.start.xyz), end_clip = to_clip(streak.end.xyz);
    float near_limit = 1.01 * view.near_distance;
    if (start_clip.w < near_limit) start_clip = lerp(start_clip, end_clip, (near_limit - start_clip.w) / max(end_clip.w - start_clip.w, 1e-6));
    if (end_clip.w < near_limit) end_clip = lerp(end_clip, start_clip, (near_limit - end_clip.w) / max(start_clip.w - end_clip.w, 1e-6));
    StreakFragment out;
    out.start = clip_to_pixel(start_clip);
    out.end = clip_to_pixel(end_clip);
    float2 delta = out.end - out.start;
    float streak_length = length(delta);
    float2 direction = streak_length > 1e-4 ? delta / streak_length : float2(1, 0), normal = float2(-direction.y, direction.x);
    bool at_end = (vertex_id & 1) != 0;
    float margin = (at_end ? streak.end.w : streak.start.w) + 1;
    float overhang = (streak.flags & (at_end ? FLAT_END : FLAT_START)) != 0 ? 0.0 : (at_end ? margin : -margin);
    float2 pixel = (at_end ? out.end : out.start) + direction * overhang + normal * ((vertex_id & 2) != 0 ? margin : -margin);
    float4 clip = at_end ? end_clip : start_clip;
    out.position = float4((pixel.x * view.size.z * 2 - 1) * clip.w, (1 - pixel.y * view.size.w * 2) * clip.w, clip.z * Z_FIGHTING_DEPTH_SCALE, clip.w);
    out.color = streak.color;
    out.half_widths = float2(streak.start.w, streak.end.w);
    out.opacities = float2(streak.start_edge.w, streak.end_edge.w);
    out.softness = streak.softness;
    return out;
}

[shader("fragment")]
float4 streak_fs(StreakFragment in) : SV_Target {
    float2 delta = in.end - in.start;
    float fraction = saturate(dot(in.position.xy - in.start, delta) / max(dot(delta, delta), 1e-6));
    float half_width = lerp(in.half_widths.x, in.half_widths.y, fraction), opacity = lerp(in.opacities.x, in.opacities.y, fraction);
    return in.color * (opacity * soft_coverage(distance(in.position.xy, in.start + delta * fraction), half_width, in.softness, 1));
}

struct RingFragment { float4 position : SV_Position; float2 offset : OFFSET; nointerpolation float4 color : COLOR; nointerpolation float radius : RADIUS; nointerpolation float half_width : HALF_WIDTH; nointerpolation float softness : SOFTNESS; };

[shader("vertex")]
RingFragment ring_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    RingData ring = rings[instance_id];
    float extent = ring.center_radius.w + 3 * ring.half_width;
    RingFragment out;
    out.offset = float2((vertex_id & 1) != 0 ? extent : -extent, (vertex_id & 2) != 0 ? extent : -extent);
    out.position = to_clip(ring.center_radius.xyz + float3(out.offset.x, 0, out.offset.y));
    out.position.z *= Z_FIGHTING_DEPTH_SCALE;
    out.color = ring.color;
    out.radius = ring.center_radius.w;
    out.half_width = ring.half_width;
    out.softness = ring.softness;
    return out;
}

[shader("fragment")]
float4 ring_fs(RingFragment in) : SV_Target {
    float from_center = length(in.offset);
    return in.color * soft_coverage(abs(from_center - in.radius), in.half_width, in.softness, max(fwidth(from_center), 1e-6));
}

// World-sized quads share a single premultiplied pipeline. Zero source
// alpha adds light without attenuating the destination.
struct SpriteFragment {
    float4 position : SV_Position;
    float2 uv : TEXCOORD;
    float3 world : WORLD;
    nointerpolation float4 color : COLOR;
    float soft : SOFTNESS;
    nointerpolation uint shape : SHAPE;
    nointerpolation float2 seed : SEED;
};

[shader("vertex")]
SpriteFragment sprite_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    SpriteData s = sprites[instance_id];
    SpriteFragment out;
    out.uv = float2((vertex_id & 1) != 0 ? 1 : -1, (vertex_id & 2) != 0 ? 1 : -1);
    out.world = s.center.xyz + (s.right.xyz * out.uv.x + s.up.xyz * out.uv.y) * s.center.w;
    // A floor sprite at exactly the floor must remain visible. Lift the quad
    // by its soft range along the view ray, capped at the existing ring bias.
    float gap = min(s.right.w, view_depth(out.world) * (Z_FIGHTING_DEPTH_SCALE - 1));
    out.world += view.back.xyz * (gap * s.up.w);
    out.position = to_clip(out.world);
    out.soft = s.up.w > 0 ? gap : s.right.w;
    out.color = s.color;
    out.shape = s.shape;
    uint hash = s.seed * 747796405u + 2891336453u; // PCG RXS-M-XS
    hash = ((hash >> ((hash >> 28u) + 4u)) ^ hash) * 277803737u;
    hash ^= hash >> 22u;
    out.seed = float2(hash & 65535u, hash >> 16u) / 1024;
    return out;
}

[ForceInline] float soft_intersection(float4 position, float3 world, float soft) {
    float depth = effect_depth[uint2(position.xy)];
    return depth > 0 ? smoothstep(0, max(soft, 1e-6), camera_distance(depth) - view_depth(world)) : 1;
}

// Artistic profiles in the unit square, including noise frequencies, glows
// and relative widths: no source. Noise coordinates never use frame or slot.
[ForceInline] float sprite_mask(float2 uv, uint shape, float2 seed) {
    float r = length(uv), t = uv.y * 0.5 + 0.5;
    float2 a = abs(uv);
    float pixel = max(fwidth(r), 1e-5);
    float rim = 1 - smoothstep(0.8, 1, r);
    if (shape == 0) return exp(-4 * r * r) * rim;
    if (shape == 1) {
        float w = 0.025 + 0.14 * t;
        float shaft = (1 - smoothstep(0, w + pixel, a.x)) * t * (1 - smoothstep(0.7, 1, t));
        return saturate(shaft + exp(-36 * dot(uv - float2(0, 0.4), uv - float2(0, 0.4)))) * rim;
    }
    if (shape == 2) {
        float d = abs(r - 0.74);
        return (0.7 * (1 - smoothstep(0.012, 0.04 + pixel, d)) + 0.3 * exp(-14 * d)) * rim;
    }
    if (shape == 3) {
        float cloud = noise2(uv * 3 + seed);
        float soot = noise2(uv * 9 + cloud + seed);
        return (1 - smoothstep(0.1, 1, r + 0.28 * (0.5 - cloud))) * (0.3 + 0.45 * cloud + 0.25 * soot) * rim;
    }
    if (shape == 4) {
        float swirl = noise2(uv * float2(3, 2) + seed) - 0.5;
        float tongue = noise2(uv * float2(9, 3) + seed);
        float d = length(float2((uv.x + swirl * t) / max(0.05, 0.85 - 0.75 * t), uv.y));
        return (1 - smoothstep(0.28, 1, d + 0.5 * t * (tongue - 0.5))) * rim;
    }
    if (shape == 5) {
        float x = noise2(seed + float2(0, 6 * t)) - 0.5;
        x += 0.38 * (noise2(seed + float2(1, 21 * t)) - 0.5) + 0.12 * (noise2(seed + float2(2, 49 * t)) - 0.5);
        float d = abs(uv.x - x * sin(t * 3.14159265));
        float core = 1 - smoothstep(0, 0.025 + fwidth(d), d);
        return (0.78 * core + 0.22 * exp(-15 * d)) * smoothstep(0, 0.08, min(t, 1 - t));
    }
    float ray = min(a.x, a.y) * (1 + 7 * max(a.x, a.y));
    return saturate(exp(-30 * r * r) + (1 - smoothstep(0, 0.12 + pixel, ray)) * (1 - r)) * rim;
}

[shader("fragment")]
float4 sprite_fs(SpriteFragment in) : SV_Target {
    float weight = sprite_mask(in.uv, in.shape, in.seed);
    return in.color * (weight * soft_intersection(in.position, in.world, in.soft));
}

struct RibbonFragment { float4 position : SV_Position; float3 world : WORLD; float across : ACROSS; float half_width : HALF_WIDTH; float opacity : OPACITY; nointerpolation float4 color : COLOR; nointerpolation float soft : SOFTNESS; };

[shader("vertex")]
RibbonFragment ribbon_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    StreakData piece = streaks[instance_id];
    bool at_end = (vertex_id & 1) != 0;
    float4 at = at_end ? piece.end : piece.start, edge = at_end ? piece.end_edge : piece.start_edge;
    // Below two pixels the band keeps its width and loses opacity, so a thin tip does not break into dots.
    float half_width = max(at.w, 1 / pixels_per_meter_at(view_depth(at.xyz)));
    RibbonFragment out;
    out.across = (vertex_id & 2) != 0 ? half_width : -half_width;
    out.world = at.xyz + edge.xyz * out.across;
    out.position = to_clip(out.world);
    out.half_width = half_width;
    out.opacity = edge.w * at.w / half_width;
    out.color = piece.color;
    out.soft = piece.softness;
    return out;
}

[shader("fragment")]
float4 ribbon_fs(RibbonFragment in) : SV_Target {
    // Both numbers run evenly over the piece, so their ratio has no seam between the two triangles of a tapering piece.
    float across = abs(in.across) / in.half_width;
    // The soft edge and the brighter core are those of SANG, fs_ribbon.
    float band = (1 - smoothstep(0.35, 1, across)) * (0.65 + 0.35 * (1 - smoothstep(0, 0.5, across)));
    return in.color * (band * in.opacity * soft_intersection(in.position, in.world, in.soft));
}
