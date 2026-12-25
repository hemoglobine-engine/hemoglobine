// The sum of all light at a surface. Each light has a file of its own, and this one only adds them up. flat_renderer_lighting.metal holds the same for the shaders in Metal: change both.
// A light that needs one more buffer or texture declares its slot in its own file or in the header of its module, so no shader that lights a surface has to change.
#include "flat_renderer_ambient.slang"
#include "flat_renderer_lamps.slang"
#include "flat_renderer_mist.slang"
#include "flat_renderer_sun.slang"

[ForceInline] ReflectedLight reflected_light(SurfacePoint surface, float3 to_eye, Open sky) {
    ReflectedLight sum = { ambient_light(surface, sky) * surface.occlusion, float3(0) };
    add_sun(sum, surface, to_eye);
    add_lamps(sum, surface, to_eye, sky);
    sum.shine += mirrored_sky(surface, to_eye, sky);
    return sum;
}

[ForceInline] float3 lit_color(SurfacePoint surface, Open sky) {
    ReflectedLight sum = reflected_light(surface, direction_to_eye(surface.position), sky);
    return misted(surface.position, float4(diffuse_color(surface) * sum.diffuse + sum.shine + surface.color * surface.glow * settings.glow_strength, 1));
}
