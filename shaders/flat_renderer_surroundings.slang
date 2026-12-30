// Draws one face of the cube map that environment_light.slang filters: the sky, and below it the ground.
#include "cube_map.slang"
#include "flat_renderer_ambient.slang"
#include "flat_renderer_sky.slang"
#include "flat_renderer_surrounding_lights.slang"
#include "fullscreen.slang"

// `drawn_face` holds the number of the face and the count of texels along it.
[shader("fragment")]
float4 surroundings_fs(Full in) : SV_Target {
    float side = drawn_face.y;
    float3 direction = normalize(way_to_face(uint(drawn_face.x), in.at.xy / side));
    // A face is 2 m wide at a distance of 1 m.
    float3 sky = sky_without_sun(direction, side / 2);
    // The ground is as bright as `ambient_light` takes it, and it meets the sky in the same haze as in `sky_to`.
    return float4(lerp(sky, sky_colors.ground.rgb * light_of_day(), smoothstep(0.0, 0.3, -direction.y)), 1);
}
