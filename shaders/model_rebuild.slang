// A model that is built from the ground up. Below the cut it is finished, a glowing band lies on the cut, and the rest is a dark body with a glowing grid. The numbers come from `RebuildData` in modules/rendering/model_renderer/rebuild.blood.
// SANG (MIT, sang/gpu_wgsl_geometry.blood, `apply_instance_fx`) gives the dark colour, the fall of the band, the width of the lines and the pulse.
#include "camera.slang"
#include "model_placement.slang"

static const float3 REBUILD_DARK_COLOR = float3(0.02, 0.03, 0.05);
// At the cut the band has 2.2 times the scan colour and at its upper edge half of it.
static const float BAND_LEAST = 0.5, BAND_RISE = 1.7;
// The share of a cell that a line covers on both sides of its middle.
static const float GRID_HALF_LINE = 0.04;

[ForceInline] bool is_rebuilding(uint flags) { return (flags & INSTANCE_REBUILDS) != 0; }

[ForceInline] RebuildData rebuild_of(uint flags) { return rebuilds[flags & REBUILD_NUMBER]; }

// Such a row holds the number of its instance where the others hold the colour of their own light, so that colour stands in `rebuilds`.
[ForceInline] uint own_light_word(Stand instance) {
    uint word = asuint(instance.more.z);
    return is_rebuilding(word) ? rebuild_of(word).own_light : word;
}

// `height` counts from the cut.
[ForceInline] bool is_unfinished(RebuildData own, float height) { return height >= own.band_width; }

// `color` is linear. The finished part keeps its bits. The band lies on the dark surface: over a sunlit wall its light would turn white, as it does in SANG.
[ForceInline] float3 rebuilt_color(float3 color, float3 position, uint flags) {
    if (!is_rebuilding(flags)) return color;
    RebuildData own = rebuild_of(flags);
    return position.y >= own.band.w ? lerp(color, REBUILD_DARK_COLOR, own.darkness) : color;
}

// For a point of the picture whose shader has no place in the world.
[ForceInline] float3 rebuilt_color_at(float3 color, float4 at, uint flags) { return is_rebuilding(flags) ? rebuilt_color(color, point_at(at.xy, at.z), flags) : color; }

// The same for a colour in sRGB.
[ForceInline] float3 rebuilt_tint_at(float3 color, float4 at, uint flags) {
    if (!is_rebuilding(flags)) return color;
    RebuildData own = rebuild_of(flags);
    return point_at(at.xy, at.z).y >= own.band.w ? to_srgb(lerp(to_linear(color), REBUILD_DARK_COLOR, own.darkness)) : color;
}

// The integral of a row of pulses with the height 1. Each begins at a whole number and is as wide as `line`.
[ForceInline] float3 pulses_until(float3 place, float3 line) { return floor(place) * line + min(frac(place), line); }

// How much of a pixel the lines cover. They are the planes between cells of the world, cut by the surface.
// A plane that runs along the surface would light all of it. So each line gets the width that it has on a surface that stands across.
// The integral over the pixel keeps far lines from flickering (Quilez, "Filterable procedurals").
[ForceInline] float grid_share(float3 position, float lines_per_meter) {
    float3 step_x = ddx(position), step_y = ddy(position);
    float3 normal = cross(step_x, step_y);
    normal /= max(length(normal), 1e-20);
    float3 line = 2 * GRID_HALF_LINE * sqrt(saturate(1 - normal * normal));
    float3 size = max((abs(step_x) + abs(step_y)) * lines_per_meter, 1e-4);
    float3 from = position * lines_per_meter + 0.5 * line - 0.5 * size;
    // From the cell of the pixel on, so that a place far from the middle of the world loses no digits.
    from -= floor(from);
    float3 share = (pulses_until(from + size, line) - pulses_until(from, line)) / size;
    return max(share.x, max(share.y, share.z));
}

// What the surface gives off by itself, with the light of the band and the grid.
[ForceInline] float3 rebuilt_light(float3 light, float3 position, uint flags) {
    if (!is_rebuilding(flags)) return light;
    RebuildData own = rebuild_of(flags);
    float height = position.y - own.band.w;
    float share = grid_share(position, own.grid.w);
    if (height < 0) return light;
    if (!is_unfinished(own, height)) {
        float near = 1 - height / own.band_width;
        return light * (1 - own.darkness) + to_linear(own.band.rgb) * (own.strength * (BAND_LEAST + BAND_RISE * near * near));
    }
    float pulse = 0.75 + 0.25 * sin(view.time * 2 + position.y * 0.7);
    return light * (1 - own.darkness) + to_linear(own.grid.rgb) * (own.strength * share * pulse);
}
