// The picture as static: tiny dots at random places. A dot shines when the light at its place beats a random number.
// Light makes the dots closer, larger and hotter, so a round thing looks round without a face or an outline.
constant int DOT_LAYERS = 4;

static inline float dot_random(float2 cell, float moment, int layer, int kind) {
    uint3 p = uint3(int3(int2(cell), int(moment) * 64 + layer * 8 + kind)) * uint3(1597334677u, 3812015801u, 2798796415u);
    uint hash = (p.x ^ p.y ^ p.z) * 1597334677u;
    hash = (hash ^ (hash >> 15)) * 2246822519u;
    return float((hash ^ (hash >> 13)) >> 8) / 16777216.0;
}

// `scale` is the number of pixels in a point. Each layer is a grid that lies askew to the others, with one dot in a random place of each cell, so no rows show.
static inline float3 dotted(constant RenderSettings& settings, float2 pixel, float scale, float seconds, float2 pixel_to_uv, float exposure, texture2d<float> light, texture2d<float> halos) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float largest = max(settings.dot_size * scale * 0.65, 0.5), size = largest * 2.6;
    float3 sum = 0;
    for (int layer = 0; layer < DOT_LAYERS; layer++) {
        float angle = 0.4 + 0.71 * layer;
        float2x2 askew = float2x2(cos(angle), sin(angle), -sin(angle), cos(angle));
        float2 place = askew * pixel / size + 17.3 * layer, cell = floor(place);
        // Each dot changes at a moment of its own, so the whole picture never blinks.
        float moment = floor(seconds * settings.dot_flicker + dot_random(cell, 0, layer, 0));
        float room = 1 - 2 * largest / size;
        float2 center = cell + 0.5 + (float2(dot_random(cell, moment, layer, 1), dot_random(cell, moment, layer, 2)) - 0.5) * room;
        float away = distance(place, center) * size;
        if (away > largest + 0.5) continue;
        // Most dots stay at their shape, and a few drift far from it.
        float turn = 6.2831853 * dot_random(cell, moment, layer, 3), reach = dot_random(cell, moment, layer, 4);
        reach = reach * reach * reach * reach;
        float2 from = transpose(askew) * ((center - 17.3 * layer) * size) + float2(cos(turn), sin(turn)) * (reach * settings.dot_scatter * scale);
        float3 color = mix(light.sample(s, from * pixel_to_uv).rgb, halos.sample(s, from * pixel_to_uv).rgb, settings.halo_strength) * exposure;
        float bright = max(color.r, max(color.g, color.b));
        if (1 - exp(-pow(bright, 1.4) * settings.dot_density) <= dot_random(cell, moment, layer, 5)) continue;
        float level = saturate(bright), radius = largest * mix(0.5, 1.0, level);
        float3 hue = color / max(bright, 1e-5);
        // Very bright places get hot, like metal that glows.
        hue = mix(hue, max(hue, 0.42), 0.55 * smoothstep(0.9, 3.0, bright));
        sum = max(sum, hue * (saturate(radius + 0.5 - away) * mix(0.10, 1.0, level) * mix(0.6, 1.0, dot_random(cell, moment, layer, 6))));
    }
    return sum;
}
