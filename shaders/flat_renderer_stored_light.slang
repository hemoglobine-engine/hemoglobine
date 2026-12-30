// The light of the lamps that stand still, from the box of `stored_light.slang`. The colours of the groups come with each frame, so a game changes them without storing again.
#include "flat_renderer_reflection.slang"
#include "lighting.slang"

// One highlight stands for all stored lamps around, so it is never sharper than this (SANG, sang/gpu_wgsl_lighting.blood at 5d13ed9b, `soft`).
static const float STORED_SHINE_ROUGHNESS = 0.34;

// What all groups throw on one face of a cell. The faces lie side by side in the texture, and half a texel from the rim the filter does not read the next one.
[ForceInline] float3 stored_face(float3 place, uint face) {
    float x = clamp(place.x, 0.5 / STORED_CELLS.x, 1 - 0.5 / STORED_CELLS.x);
    float4 groups = sample_volume(stored_faces, float3((face + x) / STORED_FACES, place.z, place.y));
    return groups.x * lamps.group_colors[0].rgb + groups.y * lamps.group_colors[1].rgb + groups.z * lamps.group_colors[2].rgb + groups.w * lamps.group_colors[3].rgb;
}

[ForceInline] void add_stored_light(inout ReflectedLight sum, SurfacePoint surface, float3 to_eye, bool diffuse_only = false) {
    [branch] if (lamps.box_low.w <= 0) return;
    // Half a cell off the surface, no neighbour of the place lies deeper than half a cell in the wall, where its share is next to nothing. Farther off a lamp near the wall would stand at too flat an angle.
    float3 normal = surface.normal, place = (surface.position - lamps.box_low.xyz) * lamps.box_scale.xyz + 0.5 * normal / STORED_CELLS;
    if (any(place < 0) || any(place > 1)) return;
    float4 toward = sample_volume(stored_toward, place.xzy);
    if (toward.w <= 0) return;
    float3 x = stored_face(place, normal.x < 0 ? 1 : 0), y = stored_face(place, normal.y < 0 ? 3 : 2), z = stored_face(place, normal.z < 0 ? 5 : 4);
    // The mean direction of all lamps. It is as long as their light comes from one side: 1 for a single lamp, 0 when it comes from everywhere.
    float3 mean = toward.xyz / toward.w;
    float directed = saturate(length(mean)), brightness = lamps.night / toward.w;
    ArrivingLight light;
    light.direction = mean / max(directed, 1e-5);
    // A wall along the axes takes its own face as it is, whatever comes from behind it. Between the faces, the sum with the weights |n| holds the light of one lamp, but for the part of the faces that it lights from beyond the horizon of the surface. The weights n * n hold light from everywhere.
    float3 share = abs(normal), lit = share * max(select(normal < 0, -light.direction, light.direction), 0);
    float facing = dot(normal, light.direction), faces = lit.x + lit.y + lit.z;
    float above = faces > 1e-4 ? saturate(facing / faces) : 1;
    float3 one_sided = (share.x * x + share.y * y + share.z * z) * (brightness * directed * above);
    float3 around = (share.x * share.x * x + share.y * share.y * y + share.z * share.z * z) * (brightness * (1 - directed));
    sum.diffuse += one_sided + around;
    if (diffuse_only) return;
    if (surface.has_material) sum.shine += around * mirrored_share(surface, to_eye);
    // The highlight fades in over the first 6 degrees above the horizon, because the main direction can also lie behind a wall that other lamps light. No source for the number.
    light.color = one_sided * saturate(facing * 10);
    // On a smooth pane or a polished floor one wide highlight looks like fog, so these keep only a part of it. A metal has no other light and keeps all.
    float kept = lerp(saturate(surface.roughness / STORED_SHINE_ROUGHNESS), 1, surface.metallic);
    surface.roughness = max(surface.roughness, STORED_SHINE_ROUGHNESS);
    ReflectedLight own = { float3(0), float3(0) };
    add_light(own, surface, to_eye, light);
    sum.shine += own.shine * kept;
}
