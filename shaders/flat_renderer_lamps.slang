// The lamps and their shadows. `lighting.slang` says how much of one lamp reaches a point. flat_renderer_lamps.metal holds the same for the shaders in Metal: change both.
#include "flat_renderer_ambient.slang"
#include "flat_renderer_reflection.slang"
#include "lighting.slang"

[ForceInline] void add_lamps(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, Open sky) {
    float within = share_of_room(sky);
    for (int i = 0; i < int(lamps.count); i++) {
        LightData lamp = lamps.all[i];
        float3 from_lamp = surface.position - lamp.position_range.xyz;
        float distance = length(from_lamp);
        if (distance >= lamp.position_range.w) continue;
        float3 to_lamp = -from_lamp / max(distance, 1e-4), color = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, from_lamp, distance);
        float facing = dot(surface.normal, to_lamp), on = saturate(facing);
        float3 from_walls = lamp_light_from_walls(color, within, facing, distance) * surface.occlusion;
        sum.diffuse += from_walls;
        if (surface.has_material) sum.shine += from_walls * mirrored_share(surface, to_eye);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamp, from_lamp + surface.normal * (0.012 + 0.008 * distance + 0.06 * sqrt(1 - on * on)));
        ArrivingLight light = { to_lamp, color * (on / (distance * distance + 0.15)) };
        add_light(sum, surface, to_eye, light);
    }
}
