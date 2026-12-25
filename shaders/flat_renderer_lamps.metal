// The lamps and their shadows. `lighting.metal` says how much of one lamp reaches a point. flat_renderer_lamps.slang holds the same for the shaders in Slang: change both.

struct Lamps { constant LightList& list; depth2d<float> shadow_map; };
#define LAMPS (Lamps{ lamps, lamp_map })

static inline void add_lamps(thread ReflectedLight& sum, Lamps lamps, Surroundings around, SurfacePoint surface, float3 to_eye, Open sky) {
    float within = share_of_room(sky);
    for (int i = 0; i < int(lamps.list.count); i++) {
        constant LightData& lamp = lamps.list.all[i];
        float3 from_lamp = surface.position - lamp.position_range.xyz;
        float distance = length(from_lamp);
        if (distance >= lamp.position_range.w) continue;
        float3 to_lamp = -from_lamp / max(distance, 1e-4), color = lamp.color.rgb * lamps.list.night * lamp_attenuation(lamp, from_lamp, distance);
        float facing = dot(surface.normal, to_lamp), on = saturate(facing);
        float3 from_walls = lamp_light_from_walls(color, within, facing, distance) * surface.occlusion;
        sum.diffuse += from_walls;
        if (surface.has_material) sum.shine += from_walls * mirrored_share(around, surface, to_eye);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamps.list, lamp, lamps.shadow_map, from_lamp + surface.normal * (0.012 + 0.008 * distance + 0.06 * sqrt(1 - on * on)));
        add_light(sum, surface, to_eye, { to_lamp, color * (on / (distance * distance + 0.15)) });
    }
}
