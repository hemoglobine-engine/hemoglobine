// The lamps and their shadows. `lighting.slang` says how much of one lamp reaches a point.
#include "flat_renderer_ambient.slang"
#include "flat_renderer_reflection.slang"
#include "lighting.slang"

// The same for all points of a pixel, whatever they are: solid, transparent or glass.
[ForceInline] uint lamp_cluster_at(float3 position) {
    float3 offset = position - view.eye.xyz;
    float depth = view_depth(position);
    float2 ndc = float2(dot(offset, view.right.xyz), dot(offset, view.up.xyz)) * view.projection_scale / (view.ortho_span > 0 ? 1 : max(depth, 1e-4));
    return lamp_cluster(float2(0.5, -0.5) * ndc + 0.5, depth);
}

// An analytic approximation to the inverse LTC for GGX (no fitted tables).
// In the mirror plane x, shear the reflected ray onto +Z. Reflection doubles
// microfacet slopes, compressed across the plane by N.V. Blend to a cosine
// for a fully rough surface. This interpolation has no source.
[ForceInline] float3 panel_lobe(float3 v, float tilt, float cosine, float spread) {
    return float3(cosine * v.x - tilt * v.z, v.y / cosine, v.z * spread / cosine);
}

void add_panel(inout ReflectedLight sum, Panel p, SurfacePoint surface, float3 eye, float3 color) {
    float3 n = surface.normal;
    float nv = saturate(dot(n, eye));
    float3 t = n * dot(n, eye) - eye;
    float sine = length(t);
    p = face_in_frame(p, n, sine > 0 ? t / sine : panel_tangent(n));
    float3 radiance = color / p.area;
    sum.diffuse += radiance * panel_cosine(p);

    // Same minimum alpha and Fresnel terms as the other lamps. The engine
    // measures white diffuse response without the usual division by pi.
    float alpha = max(surface.roughness * surface.roughness, surface.has_material ? MIN_ROUGHNESS * MIN_ROUGHNESS : 0.02);
    float tilt = sine * (1 - alpha), cosine = lerp(nv, 1.0, alpha), spread = min(2 * alpha, 1.0);
    p.center = panel_lobe(p.center, tilt, cosine, spread);
    p.x = panel_lobe(p.x, tilt, cosine, spread);
    p.y = panel_lobe(p.y, tilt, cosine, spread);
    float3 reflectance = surface.has_material ? mirrored_share(surface, eye) : float3(fresnel(nv));
    sum.shine += radiance * reflectance * panel_cosine(p);
}

[ForceInline] void add_lamps(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, Open sky, float probe_coverage = 0, bool is_quick = false) {
    if (lamps.count < 1) return;
    // Keep the wall approximation outside the grid. Inside, the traced
    // bounce already includes lamps and can see a door blocking their light.
    float within = share_of_room(sky) * (1 - probe_coverage);
    // It is the same for every lamp.
    float3 wall_shine = within > 0 && surface.has_material ? mirrored_share(surface, to_eye) : float3(0);
    uint cluster = lamp_cluster_at(surface.position), end = lamp_lists[cluster + 1];
    for (uint i = lamp_lists[cluster]; i < end; i++) {
        LightData lamp = lamp_rows[lamp_lists[i]];
        if (!receives_lamp(lamp, surface.is_character)) continue;
        float3 from_lamp = surface.position - lamp.position_range.xyz;
        float distance = length(from_lamp);
        if (distance >= lamp.position_range.w) continue;
        float3 to_lamp = -from_lamp / max(distance, 1e-4), color = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, from_lamp, distance);
        float facing = dot(surface.normal, to_lamp), on = saturate(facing);
        if (within > 0 && receives_lamp(lamp, false)) {
            float3 from_walls = lamp_light_from_walls(color, within, facing, distance) * surface.occlusion;
            sum.diffuse += from_walls;
            sum.shine += from_walls * wall_shine;
        }
        [branch] if (lamp.panel.w != 0) {
            if (dot(from_lamp, lamp.direction_cone.xyz) <= 0) continue;
            if (lamp.shadow_position.w > 0) color *= lamp_open(lamp, surface.position, is_quick, surface.normal);
            add_panel(sum, emitting_face(lamp, -from_lamp), surface, to_eye, color);
            continue;
        }
        bool has_size = any(lamp.half_tube != 0);
        if (on <= 0 && !has_size) continue;
        LampReflection reflection = { on / (distance * distance + lamp.color.w), to_lamp, 1 };
        // Use the same lower bound as the surface reflection.
        if (has_size) reflection = lamp_reflection(lamp, surface.normal, to_eye, -from_lamp, max(surface.roughness * surface.roughness, surface.has_material ? MIN_ROUGHNESS * MIN_ROUGHNESS : 0.02));
        if (reflection.irradiance <= 0) continue;
        if (lamp.shadow_position.w > 0) {
            // Sized lamps bias depth on the receiver plane instead. Keep the old offset for the fixed filter.
            float bias = lamp.half_tube.w > 0 ? 0 : 0.012 + 0.008 * distance + 0.06 * sqrt(1 - on * on);
            color *= lamp_open(lamp, surface.position + surface.normal * bias, is_quick, surface.normal);
        }
        ArrivingLight light = { reflection.direction, color * reflection.irradiance };
        ReflectedLight own = { float3(0), float3(0) };
        add_light(own, surface, to_eye, light);
        sum.diffuse += own.diffuse;
        sum.shine += own.shine * reflection.shine_share;
    }
}

// What a pane mirrors of the lamps. `normal` is on the side of the eye.
[ForceInline] float3 lamps_in_glass(float3 position, float3 normal, float3 to_eye, bool is_character) {
    SurfacePoint pane = surface_point(position, normal, float4(0), is_character);
    pane.roughness = 0;
    ReflectedLight sum = { float3(0), float3(0) };
    add_lamps(sum, pane, to_eye, open_sky_over(normal));
    return sum.shine;
}
