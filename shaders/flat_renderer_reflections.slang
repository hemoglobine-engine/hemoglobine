#include "flat_renderer_lighting.slang"
#include "flat_renderer_fog.slang"
#include "flat_renderer_weather.slang"
#include "fullscreen.slang"

[ForceInline] float4 sample_room_cube(TextureCubeArray<float4> image, float3 direction, uint layer, float mip) {
    __target_switch {
    case metal:
        __requirePrelude("constexpr sampler mip_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge);");
        __intrinsic_asm "$0.sample(mip_sampler, $1, $2, level($3))";
    default: return image.SampleLevel(mip_sampler_slot, float4(direction, float(layer)), mip);
    }
}

// Local cubemaps with parallax correction (Lagarde and Zanuttini, 2012).
// Pick the room with the deepest fade at the receiver. A room's capture eye
// can be off-centre. Its walls and ceiling are the six planes of the box.
[ForceInline] float4 room_reflection(float3 position, float3 way, float roughness) {
    uint selected = 0;
    float weight = 0;
    for (uint i = 0; i < reflection.count; i++) {
        float3 margin = min(position - reflection.low[i].xyz, reflection.high[i].xyz - position);
        float edge = min(min(margin.x, margin.y), margin.z);
        if (edge < 0) continue;
        float blend = reflection.low[i].w;
        float inside = blend > 0 ? smoothstep(0, blend, edge) : 1;
        if (inside > weight) { weight = inside; selected = i; }
    }
    if (weight <= 0) return 0;
    float3 far_side = select(way >= 0, reflection.high[selected].xyz, reflection.low[selected].xyz);
    float3 exits = abs(far_side - position) / max(abs(way), 1e-6);
    float distance = min(min(exits.x, exits.y), exits.z);
    float3 direction = position + way * distance - reflection.eye[selected].xyz;
    direction.x *= reflection.eye[selected].w;
    float mip = level_of_roughness(roughness);
    return float4(sample_room_cube(room_maps, direction, selected, mip).rgb, weight);
}

// Projected stepping with perspective-correct depth (McGuire and Mara,
// Efficient GPU Screen-Space Ray Tracing, 2014). No source for the stride,
// bias, refinement count or fade distances.
[ForceInline] float4 screen_reflection(float3 position, float3 normal, float3 way, float roughness) {
    if (roughness >= reflection.max_roughness || reflection.distance <= 0) return 0;
    float3 origin = position + normal * 0.015;
    float distance = reflection.distance;
    float towards_camera = dot(way, view.back.xyz);
    if (towards_camera > 0) distance = min(distance, (view_depth(origin) - view.near_distance) / towards_camera);
    if (distance <= 0) return 0;
    float4 a = to_clip(origin), b = to_clip(origin + way * distance);
    if (a.w <= 0 || b.w <= 0) return 0;
    float2 start = (a.xy / a.w * float2(0.5, -0.5) + 0.5) * view.size.xy;
    float2 travel = (b.xy / b.w - a.xy / a.w) * float2(0.5, -0.5) * view.size.xy;
    if (any(start < 0) || any(start >= view.size.xy)) return 0;
    float2 edge = select(travel > 0, view.size.xy - start, start);
    float2 exits = edge / max(abs(travel), 1e-5);
    float end = min(1.0, min(exits.x, exits.y));
    float span = max(abs(travel.x), abs(travel.y)) * end;
    if (span < 2) return 0;
    uint count = min(reflection.steps, uint(ceil(span / 2)));
    float previous = 0;
    for (uint i = 1; i <= count; i++) {
        float t = end * i / count;
        float2 pixel = start + travel * t;
        if (any(pixel < 0) || any(pixel >= view.size.xy)) break;
        float depth = surface_depth[uint2(pixel)];
        float inverse = lerp(1 / a.w, 1 / b.w, t);
        if (depth <= view.near_distance * inverse) { previous = t; continue; }
        // At the first crossing, bracket the visible front of the hit.
        for (uint refine = 0; refine < 5; refine++) {
            float mid = (previous + t) * 0.5;
            float d = surface_depth[uint2(start + travel * mid)];
            if (d <= view.near_distance * lerp(1 / a.w, 1 / b.w, mid)) previous = mid;
            else t = mid;
        }
        pixel = start + travel * t;
        depth = surface_depth[uint2(pixel)];
        float gap = 1 / lerp(1 / a.w, 1 / b.w, t) - view.near_distance / max(depth, 1e-8);
        if (gap < 0 || gap > reflection.thickness || length(pixel - start) < 1.5) break;
        if (dot(surface_normal[uint2(pixel)].xyz, way) >= 0) break;
        float2 uv = pixel * view.size.zw;
        float2 border = min(uv, 1 - uv);
        float confidence = smoothstep(0, 0.05, min(border.x, border.y)) * (1 - smoothstep(0.8, 1.0, t));
        confidence *= 1 - smoothstep(0.8 * reflection.max_roughness, reflection.max_roughness, roughness);
        float mip = log2(1 + length(pixel - start) * roughness * roughness);
        return float4(sample_mip(opaque_light, uv, mip).rgb, confidence);
    }
    return 0;
}

// Replace only the single-bounce sky term. Direct lighting, diffuse light,
// multiple scattering and the alpha used by temporal AA stay in the picture.
[shader("fragment")]
float4 reflection_fs(Full in) : SV_Target {
    float2 pixel = in.at.xy;
    float4 lit = opaque_light[uint2(pixel)];
    float depth = surface_depth[uint2(pixel)];
    if (depth <= 0) return lit;
    SurfacePoint surface = read_surface(pixel, depth);
    Open sky = open_sky_at(pixel, surface);
    surface = weathered(surface, sky.all);
    float3 to_eye = direction_to_eye(surface.position);
    float3 way = reflect(-to_eye, surface.normal);
    float4 hit = screen_reflection(surface.position, surface.normal, way, surface.roughness);
    float4 local = hit.w < 1 ? room_reflection(surface.position, way, surface.roughness) : float4(0);
    float room_weight = local.w * (1 - hit.w);
    float weight = room_weight + hit.w;
    if (weight <= 0) return lit;
    float3 replacement = local.rgb * room_weight + hit.rgb * hit.w;
    float3 difference;
    if (surface.has_material) {
        float a = surface.roughness * surface.roughness;
        float3 sky_way = normalize(lerp(way, surface.normal, a * a));
        float seen = share_of_surroundings(surface, sky) * surface.occlusion;
        float3 old = light_from(sky_way, surface.roughness) * mirrored_opening(surface, to_eye, seen);
        difference = (replacement * mirrored_opening(surface, to_eye, surface.occlusion) - weight * old) * mirrored_share(surface, to_eye);
    } else {
        float smoothness = 1 - surface.roughness;
        float edge = pow(1 - saturate(dot(surface.normal, to_eye)), 5.0) * smoothness * smoothness;
        difference = replacement * (0.04 * smoothness + 0.6 * edge) - weight * mirrored_sky(surface, to_eye, sky);
    }
    float3 delta = fogged(float4(misted(surface.position, float4(difference, 0)), 0), surface.position).rgb;
    return float4(max(lit.rgb + delta, 0), lit.a);
}
