// What a model that opens around the player draws over the lit picture, and the oval ring for a player behind scenery that does not open.
// Each function below draws like the one that it calls and leaves out the open part. The colours are premultiplied, so the darker edge keeps the opacity.
#include "camera.slang"
#include "flat_renderer_materials.slang"
#include "model_cutout.slang"

[ForceInline] float4 cut_light(float4 color, float share) {
    if (is_open(share)) discard;
    return float4(color.rgb * cutout_edge(share), color.a);
}

[shader("fragment")]
float4 cut_emission_fs(EmissionVertex in) : SV_Target { return cut_light(emission_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_transparent_fs(TransparentV in) : SV_Target { return cut_light(transparent_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_textured_transparent_fs(TexturedTransparentVertex in) : SV_Target { return cut_light(textured_transparent_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_glass_fs(GlassV in) : SV_Target { return cut_light(glass_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_material_light_fs(MaterialLightVertex in, bool is_behind : SV_IsFrontFace) : SV_Target { return cut_light(material_light_fs(in, is_behind), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_glow_alone_fs(EmissionVertex in) : SV_Target { return cut_light(glow_alone_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_material_glow_alone_fs(MaterialLightVertex in) : SV_Target { return cut_light(material_glow_alone_fs(in), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_blended_material_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target { return cut_light(blended_material_fs(in, is_behind), cutout_share(in.at, in.flags)); }

[shader("fragment")]
float4 cut_glass_material_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target { return cut_light(glass_material_fs(in, is_behind), cutout_share(in.at, in.flags)); }

// This one multiplies what is behind the glass, so the edge must not darken it a second time.
[shader("fragment")]
float4 cut_glass_color_fs(BlendedVertex in, bool is_behind : SV_IsFrontFace) : SV_Target {
    float4 color = glass_color_fs(in, is_behind);
    if (is_open(cutout_share(in.at, in.flags))) discard;
    return color;
}

struct RingVertex { float4 at : SV_Position; float2 place : PLACE; float distance : DISTANCE; };

[shader("vertex")]
RingVertex hidden_ring_vs(uint i : SV_VulkanVertexID) {
    float2 place = float2(i & 1, i >> 1) * 2 - 1;
    float3 to_eye = view.ortho_span > 0 ? view.back.xyz : normalize(view.eye.xyz - ring.center.xyz);
    float3 side = abs(to_eye.y) > 0.99 ? float3(1, 0, 0) : float3(0, 1, 0);
    float3 right = normalize(cross(side, to_eye)), up = cross(to_eye, right);
    float3 position = ring.center.xyz + right * (place.x * ring.size.x) + up * (place.y * ring.size.y);
    RingVertex out;
    out.at = to_clip(position);
    out.place = place;
    out.distance = view_depth(position);
    return out;
}

// The depth is that of the opened picture. So where a wall has opened, the player is not hidden and no ring appears.
[shader("fragment")]
float4 hidden_ring_fs(RingVertex in) : SV_Target {
    float distance = view_depth(ring.center.xyz);
    if (distance <= view.near_distance) discard;
    float4 clip = to_clip(ring.center.xyz);
    float2 middle = (clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    if (any(middle < 0) || any(middle >= view.size.xy)) discard;
    float depth = ring_scene_depth[uint2(middle)];
    // The body itself stands up to `size.x` in front of its middle.
    if (depth <= 0 || camera_distance(depth) >= distance - ring.size.x) discard;
    float here = ring_scene_depth[uint2(in.at.xy)];
    if (here <= 0 || camera_distance(here) >= in.distance - RING_DEPTH_MARGIN) discard;
    float radius = length(in.place);
    float alpha = smoothstep(RING_INNER_START, RING_INNER_END, radius) * (1 - smoothstep(RING_OUTER_START, 1.0, radius)) * ring.color.a;
    return float4(ring.color.rgb * alpha, alpha);
}
