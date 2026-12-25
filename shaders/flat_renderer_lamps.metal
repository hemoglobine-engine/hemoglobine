// The lamps and their shadows. `lighting.metal` says how much of one lamp reaches a point. flat_renderer_lamps.slang holds the same for the shaders in Slang: change both.

// The same for all points of a pixel, whatever they are: solid, transparent or glass.
static inline uint lamp_cluster_at(constant View& view, Lamps lamps, float3 position) {
    float3 offset = position - view.eye.xyz;
    float depth = view_depth(view, position);
    float2 ndc = float2(dot(offset, view.right.xyz), dot(offset, view.up.xyz)) * view.projection_scale / max(depth, 1e-4);
    return lamp_cluster(lamps.grid, float2(0.5, -0.5) * ndc + 0.5, depth);
}

static inline void add_lamps(thread ReflectedLight& sum, constant View& view, Lamps lamps, Surroundings around, SurfacePoint surface, float3 to_eye, Open sky) {
    if (lamps.grid.count < 1) return;
    float within = share_of_room(sky);
    uint cluster = lamp_cluster_at(view, lamps, surface.position), end = lamps.lists[cluster + 1];
    for (uint i = lamps.lists[cluster]; i < end; i++) {
        LightData lamp = lamps.rows[lamps.lists[i]];
        float3 from_lamp = surface.position - lamp.position_range.xyz;
        float distance = length(from_lamp);
        if (distance >= lamp.position_range.w) continue;
        float3 to_lamp = -from_lamp / max(distance, 1e-4), color = lamp.color.rgb * lamps.grid.night * lamp_attenuation(lamp, from_lamp, distance);
        float facing = dot(surface.normal, to_lamp), on = saturate(facing);
        float3 from_walls = lamp_light_from_walls(color, within, facing, distance) * surface.occlusion;
        sum.diffuse += from_walls;
        if (surface.has_material) sum.shine += from_walls * mirrored_share(around, surface, to_eye);
        bool has_size = any(lamp.half_tube != 0);
        if (on <= 0 && !has_size) continue;
        LampReflection reflection = { on / (distance * distance + lamp.color.w), to_lamp, 1 };
        // Use the same lower bound as the surface reflection.
        if (has_size) reflection = lamp_reflection(lamp, surface.normal, to_eye, -from_lamp, max(surface.roughness * surface.roughness, surface.has_material ? MIN_ROUGHNESS * MIN_ROUGHNESS : 0.02));
        if (reflection.irradiance <= 0) continue;
        if (lamp.shadow_position.w > 0) color *= lamp_open(lamps, lamp, surface.position + surface.normal * (0.012 + 0.008 * distance + 0.06 * sqrt(1 - on * on)));
        ArrivingLight light = { reflection.direction, color * reflection.irradiance };
        ReflectedLight own = { float3(0), float3(0) };
        add_light(own, surface, to_eye, light);
        sum.diffuse += own.diffuse;
        sum.shine += own.shine * reflection.shine_share;
    }
}

// What a pane mirrors of the lamps. `normal` is on the side of the eye.
static inline float3 lamps_in_glass(constant View& view, constant SkyData& sky_colors, Lamps lamps, Surroundings around, float3 position, float3 normal, float3 to_eye) {
    SurfacePoint pane = surface_point(position, normal, float4(0));
    pane.roughness = 0;
    ReflectedLight sum = { float3(0), float3(0) };
    add_lamps(sum, view, lamps, around, pane, to_eye, open_sky_over(sky_colors, normal));
    return sum.shine;
}
