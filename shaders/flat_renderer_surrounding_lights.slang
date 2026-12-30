// Light that only reflections and surfaces see. It lies over the sky of flat_renderer_surroundings.slang, in the cube map that environment_light.slang filters for each roughness. The sky behind the scene never shows it.
#include "cube_map.slang"
#include "fullscreen.slang"

// The height of the middle of the band and its width, for a direction of length 1 (SANG at 5d13ed9b, sang/gpu_wgsl_env.blood, `env_neon_radiance` without a blur).
static const float BAND_HEIGHT = 0.06, BAND_WIDTH = 0.10;

[ForceInline] float3 horizon_band(float3 direction) {
    float level = length(direction.xz);
    if (level < 0.0001) return 0;
    float facing = saturate(dot(direction.xz / level, surrounding_lights.band_way.xy)), off = (direction.y - BAND_HEIGHT) / BAND_WIDTH;
    return surrounding_lights.band_color.rgb * (pow(facing, surrounding_lights.band_way.z) * exp(-off * off));
}

// The alpha is the share of the sky that it hides.
[shader("fragment")]
float4 surrounding_lights_fs(Full in) : SV_Target {
    float3 direction = normalize(way_to_face(uint(drawn_face.x), in.at.xy / drawn_face.y));
    return float4(horizon_band(direction), 0);
}
