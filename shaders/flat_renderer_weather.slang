// What the weather does to a surface.
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"
#include "rain_depth.slang"
#include "rain_rings.slang"

// Lagarde, Water drop 2b. The X component follows the blended height
// texture. The Y component crosses a continuous world-space shoreline.
// # no source for the crack cutoffs, sub-grid relief frequencies and weights.
[ForceInline] float2 standing_water(float2 xz, float4 ground) {
    float cracks = settings.water.x * smoothstep(0, 0.1, 0.4 * settings.water.x - ground.x);
    float pools = 0;
    if (settings.water.y > 0) {
        float2 survey = (ground.zw * 255 - 128) / 127;
        float uneven = noise2(xz * 0.65) + 0.35 * noise2(xz * 2.5) + 0.15 * noise2(xz * 9);
        float threshold = saturate(uneven + 0.2 - survey.x);
        // Positive brush marks lower the sill, negative ones raise it.
        threshold = lerp(threshold, survey.y < 0 ? 1.0 : 0.0, abs(survey.y));
        pools = smoothstep(0, 0.4, settings.water.y - threshold);
    }
    return float2(cracks, pools) * ground.y;
}

[ForceInline] void flood(inout SurfacePoint surface, float water, float pool) {
    float3 normal = float3(0, 1, 0);
    if (pool > 0 && settings.water.z > 0) {
        float3 ray = surface.position - view.eye.xyz;
        float distance = length(ray);
        float cosine = view.ortho_span > 0 ? view.back.y : -ray.y / distance;
        // Same projected footprint and grazing clamp as lake_fs.
        float pixel_size = 1 / (pixels_per_meter_at(distance) * max(abs(cosine), 0.05));
        float time = settings.water.w < 0 ? view.time : settings.water.w;
        float2 slope = rain_ring_slope(surface.position.xz, time, settings.water.z, pixel_size);
        normal = normalize(float3(-slope.x * pool, 1, -slope.y * pool));
    }
    surface.normal = normalize(lerp(surface.normal, normal, water));
    surface.roughness = lerp(surface.roughness, MIN_ROUGHNESS, water);
    // Air to water at normal incidence, IOR 1.33 (Water drop 2b).
    surface.optics = lerp(surface.optics, float4(0.02, 0.02, 0.02, 1), water);
}

// Only deferred passes bind the terrain targets. Forward draws in the
// lake mirror use the same thin film without reading the scene textures.
[ForceInline] float4 ground_at(uint2 pixel) {
    if (settings.water.x <= 0 || (uint(round(surface_material[pixel].a * 255)) & SURFACE_GROUND) == 0) return 0;
    return surface_optics[pixel];
}

// `floor_water` is the share of a puddle on flat ground with a map, and 0 where a dry zone keeps all water away.
[ForceInline] SurfacePoint weathered(SurfacePoint surface, float open_sky, float4 ground, float2 floor_water, out float pool) {
    pool = 0;
    float exposed = smoothstep(0.3, 0.8, open_sky);
    if (settings.wetness > 0 && exposed > 0 && !under_cover(surface.position, skylight.texel)) {
        float2 standing = 0;
        if (ground.y > 0) standing = standing_water(surface.position.xz, ground) * exposed;
        standing.y = max(standing.y, floor_water.x * exposed);
        pool = standing.y;
        float water = max(standing.x, pool);
        float film = settings.wetness * exposed * saturate(0.4 + 0.6 * surface.normal.y);
        if (floor_water.y < 1) film *= floor_water.y;
        float wetness = max(water, film);
        // Roughness estimates porosity. At full saturation retain 0.2 of
        // diffuse and apply half the gloss change (Lagarde, Water drop 3b).
        float absorbed = (1 - 0.2) * surface.roughness * (1 - surface.metallic) * wetness;
        surface.color *= 1 - absorbed;
        surface.roughness *= 1 - 0.5 * absorbed;
        if (water > 0) flood(surface, water, pool);
    }
    if (settings.snow_cover <= 0) return surface;
    float snow = smoothstep(0.0, 0.3, 1.3 * settings.snow_cover - noise2(surface.position.xz * 0.7)) * smoothstep(0.5, 0.8, surface.normal.y) * exposed;
    pool *= 1 - snow;
    surface.color = lerp(surface.color, float3(0.78, 0.81, 0.86), snow);
    surface.roughness = lerp(surface.roughness, 0.9, snow);
    surface.metallic *= 1 - snow;
    return surface;
}

[ForceInline] SurfacePoint weathered(SurfacePoint surface, float open_sky) {
    float pool;
    return weathered(surface, open_sky, float4(0), float2(0, 1), pool);
}
