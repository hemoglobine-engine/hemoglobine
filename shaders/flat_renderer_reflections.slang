#include "flat_renderer_lighting.slang"
#include "flat_renderer_fog.slang"
#include "flat_renderer_weather.slang"
#include "flat_renderer_edges.slang"
#include "flat_renderer_wear.slang"
#include "fullscreen.slang"
#include "screen_trace.slang"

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
    return float4(sample_room_cube(room_maps, direction, selected, mip).rgb, weight * reflection.high[selected].w);
}

// What the picture itself shows in the mirror. The last number is how much that counts.
[ForceInline] float4 screen_reflection(float3 position, float3 normal, float3 way, float roughness) {
    if (roughness >= reflection.max_roughness || reflection.distance <= 0) return 0;
    ScreenHit hit = trace_screen(surface_depth, position + normal * 0.015, way, reflection.distance, reflection.steps, reflection.thickness);
    if (hit.share <= 0 || dot(surface_normal[uint2(hit.pixel)].xyz, way) >= 0) return 0;
    float mip = log2(1 + hit.pixels_away * roughness * roughness);
    return float4(sample_mip(opaque_light, hit.pixel * view.size.zw, mip).rgb, hit.share * (1 - smoothstep(0.8 * reflection.max_roughness, reflection.max_roughness, roughness)));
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
    float pool;
    float2 floor_water;
    surface = worn(edged(surface, pixel), pixel, floor_water);
    surface = weathered(surface, sky.all, ground_at(uint2(pixel)), floor_water, pool);
    float strength = reflection.puddles_only != 0 ? pool : 1;
    if (strength <= 0) return lit;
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
    return float4(max(lit.rgb + strength * delta, 0), lit.a);
}
