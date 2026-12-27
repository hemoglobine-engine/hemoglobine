// The sum of all light at a surface. Each light has a file of its own, and this one only adds them up.
// A light that needs one more buffer or texture declares its slot in its own file or in the header of its module, so no shader that lights a surface has to change.
#include "flat_renderer_ambient.slang"
#include "flat_renderer_lamps.slang"
#include "flat_renderer_mist.slang"
#include "flat_renderer_sun.slang"

[ForceInline] ReflectedLight reflected_light(SurfacePoint surface, float3 to_eye, Open sky, float2 local = float2(1), float probe_coverage = 0) {
    ReflectedLight around = light_from_all_sides(surface, to_eye, sky), sum = { around.diffuse * local.x, float3(0) };
    add_sun(sum, surface, to_eye, local.y);
    add_lamps(sum, surface, to_eye, sky, probe_coverage);
    if (surface.has_material) sum.shine *= all_bounces(surface, to_eye);
    sum.shine += around.shine;
    return sum;
}

[ForceInline] float3 lit_color(SurfacePoint surface, Open sky, float transmission = 0, float2 local = float2(1), float3 bounced = float3(0), float probe_coverage = 0) {
    ReflectedLight sum = reflected_light(surface, direction_to_eye(surface.position), sky, local, probe_coverage);
    sum.diffuse += bounced * local.x;
    // Thin leaves scatter sunlight from the back. Query the lit side of the
    // shadow map and keep the same cloud cover as the direct reflection.
    float back = -dot(surface.normal, view.sun.xyz);
    if (transmission > 0 && back > 0) {
        float open = sunlight(surface.position, -surface.normal, view_depth(surface.position)) * light_under_clouds(surface.position);
        sum.diffuse += sky_colors.sun.rgb * (transmission * back * open);
    }
    return misted(surface.position, float4(diffuse_color(surface) * sum.diffuse + sum.shine + surface.color * surface.glow * settings.glow_strength, 1));
}
