struct LandscapeTextures {
    texture2d<float> heights;
    texture2d<float> cliffs;
    texture2d<float> floors;
    texture2d<float> backdrop;
};

constant float CLIFF_HALF_WIDTH = 1.0, CLIFF_BLEND_HALF_WIDTH = 3.0;

struct GroundSample { float height; float2 slope; float2 shading_slope; bool is_cliff; };

static inline float catmull_rom(float p0, float p1, float p2, float p3, float fraction) {
    return p1 + 0.5 * fraction * (p2 - p0 + fraction * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3 + fraction * (3.0 * (p1 - p2) + p3 - p0)));
}
static inline float4 catmull_rom_rows(float4 p0, float4 p1, float4 p2, float4 p3, float fraction) {
    return p1 + 0.5 * fraction * (p2 - p0 + fraction * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3 + fraction * (3.0 * (p1 - p2) + p3 - p0)));
}
template <typename T> static inline T catmull_rom_slope(T p0, T p1, T p2, T p3, float fraction) {
    return 0.5 * (p2 - p0 + 2.0 * fraction * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) + 3.0 * fraction * fraction * (3.0 * (p1 - p2) + p3 - p0));
}
template <typename T> static inline T upper_bound(T p0, T p1, T p2, T p3) { return max(p1, p2) + 0.5 * max(T(0), min(p1 - p0, p2 - p3)); }
template <typename T> static inline T lower_bound(T p0, T p1, T p2, T p3) { return min(p1, p2) - 0.5 * max(T(0), min(p0 - p1, p3 - p2)); }

static inline float4x4 join_quads(float4 quad00, float4 quad10, float4 quad01, float4 quad11) {
    return float4x4(float4(quad00.w, quad00.x, quad01.w, quad01.x), float4(quad00.z, quad00.y, quad01.z, quad01.y), float4(quad10.w, quad10.x, quad11.w, quad11.x), float4(quad10.z, quad10.y, quad11.z, quad11.y));
}
static inline float4x4 read_height_patch(texture2d<float> heights, int2 cell, int stride, int2 size) {
    if (stride == 1 && all(cell > 0) && all(cell + 2 < size)) {
        constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);
        float2 texel_size = 1.0 / float2(heights.get_width(), heights.get_height()), uv = float2(cell) * texel_size;
        return join_quads(heights.gather(nearest_sampler, uv), heights.gather(nearest_sampler, uv + float2(2, 0) * texel_size), heights.gather(nearest_sampler, uv + float2(0, 2) * texel_size), heights.gather(nearest_sampler, uv + 2 * texel_size));
    }
    bool has_mips = heights.get_num_mip_levels() > 1;
    uint level = has_mips ? ctz(uint(stride)) : 0;
    int step = has_mips ? 1 : stride;
    int2 last = has_mips ? (size + stride - 2) / stride : size - 1;
    uint4 columns = uint4(clamp((cell.x + int4(-1, 0, 1, 2)) * step, 0, last.x)), rows = uint4(clamp((cell.y + int4(-1, 0, 1, 2)) * step, 0, last.y));
    #define COLUMN(column) float4(heights.read(uint2(column, rows.x), level).r, heights.read(uint2(column, rows.y), level).r, heights.read(uint2(column, rows.z), level).r, heights.read(uint2(column, rows.w), level).r)
    return float4x4(COLUMN(columns.x), COLUMN(columns.y), COLUMN(columns.z), COLUMN(columns.w));
    #undef COLUMN
}

static inline float4x4 read_cliff_distances(texture2d<float> cliffs, int2 cell) {
    constexpr sampler nearest_sampler(filter::nearest, address::clamp_to_edge);
    float2 texel_size = 1.0 / float2(cliffs.get_width(), cliffs.get_height()), uv = float2(cell) * texel_size;
    return join_quads(cliffs.gather(nearest_sampler, uv, int2(0), component::y), cliffs.gather(nearest_sampler, uv + float2(2, 0) * texel_size, int2(0), component::y),
                      cliffs.gather(nearest_sampler, uv + float2(0, 2) * texel_size, int2(0), component::y), cliffs.gather(nearest_sampler, uv + 2 * texel_size, int2(0), component::y));
}

static inline float4 spline_weights(float fraction) {
    float inverse = 1.0 - fraction;
    return float4(inverse * inverse * inverse, 3 * fraction * fraction * fraction - 6 * fraction * fraction + 4, 3 * inverse * inverse * inverse - 6 * inverse * inverse + 4, fraction * fraction * fraction) / 6;
}
static inline float4 spline_slope_weights(float fraction) {
    float inverse = 1.0 - fraction;
    return float4(-inverse * inverse, 3 * fraction * fraction - 4 * fraction, -(3 * inverse * inverse - 4 * inverse), fraction * fraction) * 0.5;
}
static inline float2 spline_slope(float4x4 values, float2 fraction) {
    float4 weights_x = spline_weights(fraction.x), slope_weights_x = spline_slope_weights(fraction.x);
    return float2(dot(spline_weights(fraction.y), slope_weights_x.x * values[0] + slope_weights_x.y * values[1] + slope_weights_x.z * values[2] + slope_weights_x.w * values[3]),
                  dot(spline_slope_weights(fraction.y), weights_x.x * values[0] + weights_x.y * values[1] + weights_x.z * values[2] + weights_x.w * values[3]));
}

static inline GroundSample interpolate_heights(float4x4 heights, float2 fraction, bool smooth_shading) {
    float4 interpolated = catmull_rom_rows(heights[0], heights[1], heights[2], heights[3], fraction.x);
    float4 lower = lower_bound(heights[0], heights[1], heights[2], heights[3]), upper = upper_bound(heights[0], heights[1], heights[2], heights[3]);
    float4 rows = clamp(interpolated, lower, upper);
    float4 row_slopes = catmull_rom_slope(heights[0], heights[1], heights[2], heights[3], fraction.x) * step(lower, interpolated) * step(interpolated, upper);
    GroundSample out;
    out.height = catmull_rom(rows.x, rows.y, rows.z, rows.w, fraction.y);
    float lower_limit = lower_bound(rows.x, rows.y, rows.z, rows.w), upper_limit = upper_bound(rows.x, rows.y, rows.z, rows.w);
    if (out.height < lower_limit) {
        out.height = lower_limit;
        out.slope = float2(rows.y < rows.z ? row_slopes.y : row_slopes.z, 0);
    } else if (out.height > upper_limit) {
        out.height = upper_limit;
        out.slope = float2(rows.y > rows.z ? row_slopes.y : row_slopes.z, 0);
    } else {
        out.slope = float2(catmull_rom(row_slopes.x, row_slopes.y, row_slopes.z, row_slopes.w, fraction.y), catmull_rom_slope(rows.x, rows.y, rows.z, rows.w, fraction.y));
    }
    out.shading_slope = out.slope;
    if (smooth_shading) out.shading_slope = spline_slope(heights, fraction);
    return out;
}

static inline float flat_floor_share(constant LandscapeData& data, float2 position) {
    float share = 0;
    for (int i = 0; i < int(data.floor_count); i++) {
        if (any(position < data.floors[i].min) || any(position > data.floors[i].max)) continue;
        constant float2* corners = data.floors[i].corners;
        bool is_inside = true;
        for (int corner = 0; corner < 4; corner++) {
            float2 edge = corners[(corner + 1) & 3] - corners[corner];
            if (edge.x * (position.y - corners[corner].y) - edge.y * (position.x - corners[corner].x) < 0) is_inside = false;
        }
        if (!is_inside) continue;
        float2 fade = data.floors[i].fade_end - data.floors[i].fade_start;
        float fade_length_squared = dot(fade, fade), fraction = fade_length_squared > 0 ? saturate(dot(position - data.floors[i].fade_start, fade) / fade_length_squared) : 0;
        share = max(share, 1 - fraction * fraction * (3 - 2 * fraction));
    }
    return share;
}

static inline GroundSample sample_heights(constant LandscapeData& data, LandscapeTextures textures, float2 position, int stride, bool smooth_shading) {
    int2 size = int2(data.size);
    float spacing = data.spacing * stride;
    float2 grid_position = clamp(position / spacing, float2(0), float2(size - 1) / stride - 0.001), grid_cell = floor(grid_position);
    int2 cell = int2(grid_cell);
    float4x4 heights = read_height_patch(textures.heights, cell, stride, size);
    uint flags = as_type<uint>(heights[1][1]);
    GroundSample out = interpolate_heights(heights, grid_position - grid_cell, smooth_shading);
    out.slope /= spacing;
    out.shading_slope /= spacing;
    out.is_cliff = false;
    if (flags & NEAR_CLIFF) {
        float2 cliff_position = clamp(position / data.spacing, float2(0), float2(size) - 1.001);
        uint2 cliff_cell = uint2(cliff_position);
        float2 cliff00 = textures.cliffs.read(cliff_cell).rg, cliff10 = textures.cliffs.read(cliff_cell + uint2(1, 0)).rg, cliff01 = textures.cliffs.read(cliff_cell + uint2(0, 1)).rg, cliff11 = textures.cliffs.read(cliff_cell + 1).rg;
        if (min(cliff00.x, min3(cliff10.x, cliff01.x, cliff11.x)) > 0) {
            float2 fraction = cliff_position - float2(cliff_cell), cliff = mix(mix(cliff00, cliff10, fraction.x), mix(cliff01, cliff11, fraction.x), fraction.y);
            float narrow_step = saturate(0.5 + 0.5 * cliff.y / CLIFF_HALF_WIDTH), wide_step = saturate(0.5 + 0.5 * cliff.y / CLIFF_BLEND_HALF_WIDTH);
            float step_slope = 3 * narrow_step * (1 - narrow_step) / CLIFF_HALF_WIDTH - 3 * wide_step * (1 - wide_step) / CLIFF_BLEND_HALF_WIDTH;
            float2 slope = cliff.x * step_slope * float2(mix(cliff10.y - cliff00.y, cliff11.y - cliff01.y, fraction.y), mix(cliff01.y - cliff00.y, cliff11.y - cliff10.y, fraction.x)) / data.spacing;
            out.is_cliff = true;
            out.height += cliff.x * (narrow_step * narrow_step * (3 - 2 * narrow_step) - wide_step * wide_step * (3 - 2 * wide_step));
            out.slope += slope;
            // The direction between four corners jumps at each cell and would cut the shade there.
            if (smooth_shading && all(cliff_cell > 0) && all(int2(cliff_cell) + 2 < size)) slope = cliff.x * step_slope * spline_slope(read_cliff_distances(textures.cliffs, int2(cliff_cell)), fraction) / data.spacing;
            out.shading_slope += slope;
        }
    }
    float floor_weight = flags & NEAR_FLOOR ? flat_floor_share(data, position) : 0;
    if (floor_weight > 0) {
        GroundSample floor_sample = interpolate_heights(read_height_patch(textures.floors, cell, stride, size), grid_position - grid_cell, false);
        out.height = mix(out.height, floor_sample.height, floor_weight);
        out.slope = mix(out.slope, floor_sample.slope / spacing, floor_weight);
        out.shading_slope = mix(out.shading_slope, floor_sample.slope / spacing, floor_weight);
    }
    return out;
}

__attribute__((noinline)) static GroundSample sample_heights_noinline(constant LandscapeData& data, LandscapeTextures textures, float2 position, int stride) { return sample_heights(data, textures, position, stride, false); }

template <bool HAS_BACKDROP = true> static inline float sample_height_fast(constant LandscapeData& data, LandscapeTextures textures, float2 position, int stride) {
    bool is_in_backdrop = HAS_BACKDROP && data.backdrop_size.x > 0 && (any(position < 0) || any(position > data.extent));
    float spacing = is_in_backdrop ? data.backdrop_spacing : data.spacing;
    int step = is_in_backdrop ? max(1, stride / 4) : stride;
    float2 size = is_in_backdrop ? data.backdrop_size : data.size, grid_position = clamp((is_in_backdrop ? position - data.backdrop_origin : position) / spacing, float2(0), size - 1.001) / step, fraction = fract(grid_position);
    uint2 cell = uint2(grid_position);
    uint level = ctz(uint(step));
    #define HEIGHT_AT(x, y) (is_in_backdrop ? textures.backdrop.read(cell + uint2(x, y), level).r : textures.heights.read(cell + uint2(x, y), level).r)
    return mix(mix(HEIGHT_AT(0, 0), HEIGHT_AT(1, 0), fraction.x), mix(HEIGHT_AT(0, 1), HEIGHT_AT(1, 1), fraction.x), fraction.y);
    #undef HEIGHT_AT
}

static inline int lod_stride(float distance, thread float& blend) {
    float range = LAND_NEAR;
    int stride = 1;
    while (distance >= range && stride < 64) { range *= 2; stride *= 2; }
    blend = stride < 64 ? smoothstep(0.94 * range, range, distance) : 0;
    return stride;
}

__attribute__((noinline)) static GroundSample sample_backdrop(constant LandscapeData& data, LandscapeTextures textures, float2 eye, float2 position, bool smooth_shading) {
    float blend;
    int stride = lod_stride(distance(eye, position), blend);
    int2 size = int2(data.backdrop_size);
    float2 grid_position = clamp((position - data.backdrop_origin) / data.backdrop_spacing, float2(0), float2(size) - 1.001);
    int step = max(1, stride / 4);
    GroundSample out = interpolate_heights(read_height_patch(textures.backdrop, int2(floor(grid_position / step)), step, size), fract(grid_position / step), smooth_shading && step == 1);
    out.slope /= data.backdrop_spacing * step;
    out.shading_slope /= data.backdrop_spacing * step;
    out.is_cliff = false;
    if (blend > 0 && stride >= 4) {
        step *= 2;
        GroundSample coarse = interpolate_heights(read_height_patch(textures.backdrop, int2(floor(grid_position / step)), step, size), fract(grid_position / step), false);
        out.height = mix(out.height, coarse.height, blend);
        out.slope = mix(out.slope, coarse.slope / (data.backdrop_spacing * step), blend);
        out.shading_slope = mix(out.shading_slope, coarse.slope / (data.backdrop_spacing * step), blend);
    }
    float2 edge_point = clamp(position, float2(0), data.extent), edge_offset = position - edge_point;
    float edge_distance = length(edge_offset);
    if (edge_distance >= data.backdrop_blend_width || edge_distance <= 0) return out;
    GroundSample landscape_edge = sample_heights_noinline(data, textures, edge_point, stride);
    float2 edge_grid_position = clamp((edge_point - data.backdrop_origin) / data.backdrop_spacing, float2(0), float2(size) - 1.001);
    GroundSample backdrop_edge = interpolate_heights(read_height_patch(textures.backdrop, int2(floor(edge_grid_position)), 1, size), fract(edge_grid_position), false);
    float blend_fraction = edge_distance / data.backdrop_blend_width, weight = 1 - blend_fraction * blend_fraction * (3 - 2 * blend_fraction), height_difference = landscape_edge.height - backdrop_edge.height;
    float2 slope = (landscape_edge.slope - backdrop_edge.slope / data.backdrop_spacing) * weight * float2(edge_offset.x == 0, edge_offset.y == 0) + edge_offset * (height_difference * -6 * blend_fraction * (1 - blend_fraction) / (data.backdrop_blend_width * edge_distance));
    out.height += height_difference * weight;
    out.slope += slope;
    out.shading_slope += slope;
    return out;
}

static inline float ramp_share(float distance) {
    float rounded = clamp(distance + RAMP_ROUNDING, 0.0, 2 * RAMP_ROUNDING);
    return min((rounded * rounded / (4 * RAMP_ROUNDING) + max(distance - RAMP_ROUNDING, 0.0)) / RAMP_LENGTH, 1.0);
}
static inline float trench_height(constant LandscapeData& data, float2 position) {
    if (any(position < data.trench_min) || any(position > data.trench_max)) return 0;
    float depth = 0, opening = 0, nearest_edge = 1e9, bank_share = 0;
    uint2 cell = min(uint2((position - data.trench_min) * data.trench_grid_scale), uint2(TRENCH_GRID_SIZE - 1));
    for (uint trench_mask = data.trench_cells[cell.y * TRENCH_GRID_SIZE + cell.x]; trench_mask != 0; trench_mask &= trench_mask - 1) {
        uint i = ctz(trench_mask);
        constant TrenchData& trench = data.trenches[i];
        float2 direction = trench.end - trench.start;
        float segment_length = length(direction);
        direction /= segment_length;
        float along = dot(position - trench.start, direction), clamped_along = clamp(along, 0.0, segment_length), trench_distance = trench.start_distance + clamped_along;
        bool has_start = trench.has_start_ramp > 0.5, has_end = trench.has_end_ramp > 0.5;
        bool is_before_start = has_start && trench.start_distance <= 0 && along < 0, is_after_end = has_end && trench.start_distance + segment_length >= trench.total_length - 1e-3 && along > segment_length;
        if (is_before_start || is_after_end) trench_distance = trench.start_distance + along;
        if (trench_distance < -RAMP_ROUNDING || trench_distance > trench.total_length + RAMP_ROUNDING) continue;
        float edge_distance = (is_before_start || is_after_end ? abs(dot(position - trench.start, float2(-direction.y, direction.x))) : distance(position, trench.start + direction * clamped_along)) - trench.half_width;
        float ramp = min(has_start ? ramp_share(trench_distance) : 1.0, has_end ? ramp_share(trench.total_length - trench_distance) : 1.0);
        float hole_share = 1 - smoothstep(-0.12, 0.1, edge_distance);
        depth = max(depth, hole_share * (trench.depth + trench.extra_depth * saturate((trench_distance - 0.1) / 1.2)) * ramp);
        opening = max(opening, hole_share);
        if (edge_distance < nearest_edge) { nearest_edge = edge_distance; bank_share = ramp * ramp * (3 - 2 * ramp); }
    }
    return nearest_edge >= 1e9 ? 0 : BANK_HEIGHT * bank_share * (1 - opening) * (1 - smoothstep(0.5, 1.7, nearest_edge)) - depth;
}
static inline float2 trench_slope(constant LandscapeData& data, float2 position) {
    if (any(position < data.trench_min) || any(position > data.trench_max)) return float2(0);
    const float step_size = 0.04;
    return float2(trench_height(data, position + float2(step_size, 0)) - trench_height(data, position - float2(step_size, 0)), trench_height(data, position + float2(0, step_size)) - trench_height(data, position - float2(0, step_size))) / (2 * step_size);
}

static inline float outside_distance(constant LandscapeData& data, float2 position) { return distance(position, clamp(position, float2(0), data.extent)); }
static inline float curvature_drop(constant LandscapeData& data, float distance) { return distance * distance / data.curvature_diameter; }

template <bool HAS_BACKDROP = true, bool HAS_TRENCHES = true> static inline GroundSample sample_landscape(constant LandscapeData& data, LandscapeTextures textures, float2 eye, float2 position, bool smooth_shading) {
    if (HAS_BACKDROP && data.backdrop_size.x > 0 && (any(position < 0) || any(position > data.extent))) return sample_backdrop(data, textures, eye, position, smooth_shading);
    float blend;
    int stride = lod_stride(distance(eye, position), blend);
    GroundSample out = sample_heights(data, textures, position, stride, smooth_shading && stride == 1);
    if (blend > 0) {
        GroundSample coarse = sample_heights_noinline(data, textures, position, stride * 2);
        out.height = mix(out.height, coarse.height, blend);
        out.slope = mix(out.slope, coarse.slope, blend);
        out.shading_slope = mix(out.shading_slope, coarse.shading_slope, blend);
    }
    if (HAS_TRENCHES && data.trench_count > 0 && all(position >= data.trench_min) && all(position <= data.trench_max)) {
        float2 slope = trench_slope(data, position);
        out.height += trench_height(data, position);
        out.slope += slope;
        out.shading_slope += slope;
    }
    return out;
}

#define LANDSCAPE_TEXTURES (LandscapeTextures{ land_heights, land_cliffs, land_floors, land_backdrop })

struct PatchVertex { float3 position; float2 ground_position; float height_offset; };

static inline bool touches_finer_patch(uint finer_sides, uint2 cell) {
    bool2 is_low = cell == 0, is_high = cell == PATCH_POINTS - 1;
    uint sides = (is_low.x ? 1 : 0) | (is_high.x ? 2 : 0) | (is_low.y ? 4 : 0) | (is_high.y ? 8 : 0);
    if (all(is_low || is_high)) sides |= 16u << (uint(is_high.x) + 2 * uint(is_high.y));
    return (finer_sides & sides) != 0;
}

static inline PatchVertex patch_vertex(constant View& view, constant LandscapeData& data, LandscapeTextures textures, constant LandscapePatch& patch, uint vertex_index) {
    float2 patch_cell = float2(vertex_index % PATCH_POINTS, vertex_index / PATCH_POINTS), area_min = data.backdrop_size.x > 0 ? data.backdrop_origin : float2(0);
    float2 area_max = data.backdrop_size.x > 0 ? area_min + (data.backdrop_size - 1) * data.backdrop_spacing : data.extent;
    float2 grid_cell = round(patch.origin / patch.cell_size) + patch_cell;
    float2 ground_position = clamp(grid_cell * patch.cell_size, area_min, area_max);
    float height = sample_landscape(data, textures, view.eye.xz, ground_position, false).height;
    float morph = saturate((distance(view.eye.xyz, float3(ground_position.x, height, ground_position.y)) / patch.range - 0.75) / 0.2);
    if (touches_finer_patch(patch.finer_sides, uint2(vertex_index % PATCH_POINTS, vertex_index / PATCH_POINTS))) morph = 0;
    if (morph > 0) {
        ground_position = clamp((grid_cell - fmod(patch_cell, 2.0) * morph) * patch.cell_size, area_min, area_max);
        height = sample_landscape(data, textures, view.eye.xz, ground_position, false).height;
    }
    float height_offset = 0.15 * patch.cell_size * (1 + morph);
    return PatchVertex{ float3(ground_position.x, height - height_offset, ground_position.y), ground_position, height_offset };
}

static inline bool is_in_hole(constant float4* holes, float hole_count, float2 position) {
    for (int i = 0; i < int(hole_count); i++) if (all(position >= holes[i].xy) && all(position <= holes[i].zw)) return true;
    return false;
}
