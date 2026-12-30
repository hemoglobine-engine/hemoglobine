// The sum of all light at a surface. Each light has a file of its own, and this one only adds them up.
// `is_quick` is a constant for each call. It takes fewer samples of the shadows, for the presets Low and Medium.
// A light that needs one more buffer or texture declares its slot in its own file or in the header of its module, so no shader that lights a surface has to change.
#include "flat_renderer_ambient.slang"
#include "flat_renderer_lamps.slang"
#include "flat_renderer_mist.slang"
#include "flat_renderer_scatter.slang"
#include "flat_renderer_stored_light.slang"
#include "flat_renderer_sun.slang"

[ForceInline] ReflectedLight reflected_light(SurfacePoint surface, float3 to_eye, Open sky, float2 local = float2(1), float probe_coverage = 0, bool is_quick = false) {
    ReflectedLight around = light_from_all_sides(surface, to_eye, sky), sum = { around.diffuse * local.x, float3(0) };
    add_sun(sum, surface, to_eye, local.y, is_quick);
    add_lamps(sum, surface, to_eye, sky, probe_coverage, is_quick);
    add_stored_light(sum, surface, to_eye);
    if (surface.has_material) sum.shine *= all_bounces(surface, to_eye);
    sum.shine += around.shine;
    return sum;
}

[ForceInline] float3 lit_color(SurfacePoint surface, Open sky, float transmission = 0, float2 local = float2(1), float3 bounced = float3(0), float probe_coverage = 0, bool is_quick = false, bool is_skin = false) {
    ReflectedLight sum = reflected_light(surface, direction_to_eye(surface.position), sky, local, probe_coverage, is_quick);
    sum.diffuse += bounced * local.x;
    // A dry canopy represents many rough leaves. The plain gloss lobe
    // otherwise reflects the sun even on leaf cards facing away from us.
    // Keep diffuse backlighting below, and retain gloss as rain smooths leaves.
    if (transmission > 0 && !surface.has_material) sum.shine *= 1 - surface.roughness;
    // Thin leaves scatter sunlight from the back. Query the lit side of the
    // shadow map and keep the same cloud cover as the direct reflection.
    float back = -dot(surface.normal, view.sun.xyz);
    if (transmission > 0 && back > 0) {
        float open = sunlight(surface.position, -surface.normal, view_depth(surface.position), is_quick) * light_under_clouds(surface.position);
        sum.diffuse += sky_colors.sun.rgb * (transmission * back * open);
    }
    // A person has no thickness of its own, so only a shadow map gives the path.
    if (is_skin) sum.diffuse += scattered_light(surface.position, surface.normal, skin_extinction(), -1, surface.is_character);
    return misted(surface.position, float4(diffuse_color(surface) * sum.diffuse + sum.shine + (surface.color * surface.glow + surface.emission) * settings.glow_strength, 1));
}
