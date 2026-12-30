// Light that only reflections and surfaces see: the band at the horizon, a city and light cards. It lies over the sky of flat_renderer_surroundings.slang, in the cube map that environment_light.slang filters for each roughness. The sky behind the scene never shows it.
// The formulas are those of SANG at 5d13ed9b, sang/gpu_wgsl_env.blood: `env_neon_radiance` and `fs_env_bake`, each for a perfect mirror. SANG softens them for each roughness, and here the filter of the sky does that.
#include "cube_map.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// The height of the middle of the band and its width, for a direction of length 1.
static const float BAND_HEIGHT = 0.06, BAND_WIDTH = 0.10;

[ForceInline] float3 horizon_band(float3 direction) {
    float level = length(direction.xz);
    if (level < 0.0001) return 0;
    float facing = saturate(dot(direction.xz / level, surrounding_lights.band_way.xy)), off = (direction.y - BAND_HEIGHT) / BAND_WIDTH;
    return surrounding_lights.band_color.rgb * (pow(facing, surrounding_lights.band_way.z) * exp(-off * off));
}

// Blocks around the horizon, windows across a block, and rows of windows for each radian of height.
static const float BLOCKS = 46, WINDOWS = 7, ROWS = 58;
// How soft the roofs are, in radians.
static const float ROOF_EDGE = 0.008;
// How soft a card is: two texels of a face with 256, a quarter of a circle wide. A harder edge shows the grid of the cube as teeth. SANG takes 0.008.
static const float CARD_EDGE = 2 * (PI / 2) / 256;

// A number from 0 to 1 that belongs to one cell of the city.
[ForceInline] float city_number(int2 cell) {
    uint x = uint(cell.x) * 374761393u + uint(cell.y) * 668265263u + surrounding_lights.seed * 2246822519u;
    x = (x ^ (x >> 13)) * 1274126177u;
    return float((x ^ (x >> 16)) & 0xffffu) / 65535.0;
}

// The light of the city this way, times the share of the sky that it hides. The alpha is that share.
[ForceInline] float4 city_toward(float3 direction) {
    float around = atan2(direction.z, direction.x) / (2 * PI) + 0.5, height = asin(clamp(direction.y, -1.0, 1.0));
    float top = surrounding_lights.city.x * (0.25 + 0.75 * city_number(int2(int(floor(around * BLOCKS)), 1)));
    // The foot of the walls goes into the ground as flat_renderer_surroundings.slang brings it in, so no strip of sky lies between them.
    float wall = saturate(0.5 + 0.5 * (top - height) / ROOF_EDGE) * (1 - smoothstep(0.0, 0.3, -direction.y));
    if (wall <= 0) return 0;
    float2 place = float2(around * BLOCKS * WINDOWS, height * ROWS), off = abs(frac(place) - 0.5);
    float kind = city_number(int2(floor(place)) + int2(13, 57));
    // A row stands whole on its wall: between the horizon and the roof. SANG cuts its windows there.
    float row = floor(place.y);
    bool is_lit = kind > 0.80 && off.x < 0.30 && off.y < 0.28 && row >= 0 && row + 1 <= top * ROWS;
    float3 face = sky_colors.horizon.rgb * 0.34;
    if (is_lit) face += (kind < 0.94 ? surrounding_lights.window_color.rgb : surrounding_lights.rare_window_color.rgb) * surrounding_lights.city.y;
    return float4(face * wall, wall);
}

// How much of a strip with this half size covers the place x. SANG takes tanh here. The curve has the same slope in the middle of the edge and ends after 1.5 of its widths: the long tail of tanh shows the edges of the cube as hair lines, and Metal gives no number for tanh of a large one.
[ForceInline] float edge_of_strip(float distance) { return smoothstep(-1.5, 1.5, distance / CARD_EDGE); }
[ForceInline] float strip(float x, float half_size) { return saturate(edge_of_strip(half_size - x) + edge_of_strip(half_size + x) - 1); }

[ForceInline] float3 cards_toward(float3 direction) {
    float3 sum = 0;
    for (uint i = 0; i < surrounding_lights.card_count; i++) {
        float4 middle = surrounding_lights.cards[2 * i], light = surrounding_lights.cards[2 * i + 1];
        float facing = dot(direction, middle.xyz);
        if (facing <= -0.2) continue;
        float3 across = cross(float3(0, 1, 0), middle.xyz);
        across = dot(across, across) > 1e-12 ? normalize(across) : float3(1, 0, 0);
        float3 upward = cross(middle.xyz, across);
        float x = asin(clamp(dot(direction, across), -1.0, 1.0)), y = asin(clamp(dot(direction, upward), -1.0, 1.0));
        sum += light.rgb * (strip(x, middle.w) * strip(y, light.w) * smoothstep(-0.2, 0.2, facing));
    }
    return sum;
}

// A texel spans a third of a degree and a window two thirds, so each texel takes the mean of a square of points. No source for their number.
static const int CITY_POINTS = 4;

// Draws one face of the layer. The alpha is the share of the sky that it hides.
[shader("fragment")]
float4 surrounding_lights_fs(Full in) : SV_Target {
    uint face = uint(drawn_face.x);
    float3 direction = normalize(way_to_face(face, in.at.xy / drawn_face.y));
    float4 city = 0;
    if (surrounding_lights.city.x > 0) {
        for (int y = 0; y < CITY_POINTS; y++) for (int x = 0; x < CITY_POINTS; x++) {
            city += city_toward(normalize(way_to_face(face, (floor(in.at.xy) + (float2(x, y) + 0.5) / CITY_POINTS) / drawn_face.y)));
        }
        city /= CITY_POINTS * CITY_POINTS;
    }
    return float4(city.rgb + cards_toward(direction), city.a);
}

// The band moves independently behind the skyline. Only the uncovered part shines through.
[shader("fragment")]
float4 lay_surrounding_lights_fs(Full in) : SV_Target {
    float3 way = way_to_face(uint(drawn_face.x), in.at.xy / drawn_face.y);
    float4 layer = sample_cube_mip(surrounding_lights_layer, way, 0);
    return float4(layer.rgb + horizon_band(normalize(way)) * (1 - layer.a), layer.a);
}
