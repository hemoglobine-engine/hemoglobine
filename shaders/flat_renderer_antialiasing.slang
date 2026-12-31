// Joins the light of this frame with the finished picture of the last one. Each frame looks at another place inside of each pixel, so after some frames a pixel knows all of its parts.
// It follows Karis, "High Quality Temporal Supersampling", SIGGRAPH 2014, and Yang, Liu and Salvi, "A Survey of Temporal Antialiasing Techniques", 2020, which the comments call the survey.
// The light can have fewer pixels than the picture. Then a pixel takes much of a sample that lies near to its middle, and little of one that lies far away.
// What is drawn over the light, such as glass, water, smoke and sparks, is in it already, and nobody knows how it moves. There a pixel takes almost all of the new frame, so a spark that it sees for one frame keeps its light. The edges of such things and what stands behind them flicker a little.
// Nobody knows how people move either. A pixel of a person looks at two places of the last picture: where it was if the person stands still in the world, and where it was if the camera follows the person. It takes more of the new frame and allows less of the old one than other pixels, so it flickers a little and does not smear.
#include "catmull_rom.slang"
#include "flat_renderer_data.slang"
#include "flat_renderer_motion.slang"
#include "fullscreen.slang"
#include "small_numbers.slang"

// The numbers follow `Antialiasing.draw` in modules/rendering/flat_renderer/antialiasing.blood. The depth and the material are textures 0 and 4 of flat_renderer_surface.slang, and the motion is texture 2 of flat_renderer_motion.slang.
// The alpha of the light grows where something is drawn over it. Light that is only added has no alpha, so `light_below` holds the light before all of that.
[[vk::binding(1, 1)]] Texture2D<float4> new_light : register(t1);
// Its alpha holds the distance of the surface in the pixel.
[[vk::binding(3, 1)]] Texture2D<float4> last_picture : register(t3);
[[vk::binding(5, 1)]] Texture2D<float4> light_below : register(t5);
// Has 0 where nothing is drawn over the light of a whole tile and of the pixels right around it. That is so for most of the picture, and there nobody has to read `light_below`.
[[vk::binding(6, 1)]] Texture2D<float4> drawn_over_tiles : register(t6);
// What `light_samples_fs` finds for each pixel of the light, in the order of `LightSamples`.
[[vk::binding(7, 1)]] Texture2D<float4> sample_parts : register(t7);
[[vk::binding(8, 1)]] Texture2D<float4> sample_means : register(t8);
[[vk::binding(9, 1)]] Texture2D<float4> sample_deviations : register(t9);
[[vk::binding(10, 1)]] Texture2D<float4> sample_ways : register(t10);
// The same number is in modules/rendering/flat_renderer/antialiasing.blood.
static const int DRAWN_OVER_TILE = 4;
// The places of the four texels that a gather gives, from the corner between them.
static const int2 GATHERED[4] = { int2(-1, 0), int2(0, 0), int2(0, -1), int2(-1, -1) };

// A Gaussian that fits a Blackman-Harris window with a width of 3.3 pixels, as a power of 2 (Karis 2014; the number is from Google, "Filament" 1.32, PostProcessManager.cpp).
static const float SAMPLE_FALLOFF = 3.3;
// How far a colour of the last frame may lie from the mean of the new ones, in standard deviations: 1 gives good results (Salvi, "An Excursion in Temporal Supersampling", GDC 2016), and 0.75 is the lowest that people take (the survey, section 4.2).
static const float ALLOWED_DEVIATIONS = 1, ALLOWED_WITHOUT_MOTION = 0.75;
// Unreal Engine 4 takes a quarter of the new frame where its material asks for "responsive" antialiasing (TemporalAA.usf).
static const float NEW_SHARE_WITHOUT_MOTION = 0.25;
// The most that a pixel takes of the new frame alone where something is drawn over the light (AMD, "FidelityFX Super Resolution 2", README.md, "Reactive mask").
static const float MOST_DRAWN_OVER = 0.9;
// No one of nine numbers lies farther from their mean, in standard deviations: the root of 8 (Samuelson, "How Deviant Can You Be?", 1968).
static const float FARTHEST_OF_NINE = 2.8284271;
// Two surfaces with a smaller gap look the same to a depth buffer (AMD, "FidelityFX Super Resolution 2", ffx_fsr2_depth_clip.h, `ComputeDepthClip`).
static const float DEPTH_SEPARATION = 1.37e-5;

// Brightness, orange and green, divided by 1 + brightness. So a mean of very bright and dark samples has no hard edge, and a single bright sample does not flicker (Karis 2014).
// The clamp also stops a colour that is no number. It would stay in the picture for ever.
[ForceInline] small3 compressed(small3 color) {
    color = clamp(color, small(0), small(FARTHEST));
    small around = small(0.25) * (color.r + color.b), green = small(0.5) * color.g;
    small3 parts = small3(around + green, small(0.5) * (color.r - color.b), green - around);
    return parts * (small(1) / (small(1) + parts.x));
}

[ForceInline] float3 expanded(float3 parts) {
    parts /= max(1 - parts.x, 1 / (1 + FARTHEST));
    return clamp(float3(parts.x + parts.y - parts.z, parts.x + parts.z, parts.x - parts.y - parts.z), 0.0, FARTHEST);
}

// Brings the light into the range from 0 to 1 (AMD, "FidelityFX Super Resolution 2", ffx_fsr2_common.h, `Tonemap`).
[ForceInline] float3 bounded(float3 light) { return light / (1 + max(light.r, max(light.g, light.b))); }

// What is the same for all pixels of the picture that lie in one pixel of the light. With half the width and height that is four of them, so it has a pass of its own then.
// `part` is the light of the pixel as `compressed` gives it, and its alpha says how much was drawn over it.
// `mean` and `deviation` are those of the nine pixels around it. The alpha of the mean holds the flags, and that of the deviation is the largest change through what was drawn over the light.
// `way` is how far the nearest surface has moved on the screen, and then its nearest and its farthest distance in the last frame. For a person those are the distance of a person who stands still and that of one whom the camera follows.
struct LightSamples { float4 part : SV_Target0; float4 mean : SV_Target1; float4 deviation : SV_Target2; float4 way : SV_Target3; };

static const uint SAMPLES_SHOW_PERSON = 1, SAMPLES_HAVE_EFFECTS = 2;

// And what belongs to one pixel of the picture. `color` is for this pixel, and `soft_color` is as wide as a pixel of the light, for a pixel that has no history. Its alpha says how much was drawn over the light. `soft_light` is as `soft_color`, but a bright sample counts as much as a dark one.
struct SamplesAround { LightSamples shared; float3 color; float4 soft_color; float3 soft_light; float middle_depth; };

// `away` is how far the middle one of the nine pixels lies from the pixel of the picture. What each of them counts is the product of a number for its row and one for its column.
[ForceInline] SamplesAround samples_around(int2 middle, float2 away, float2 falloff) {
    int2 last = int2(view.size.xy) - 1;
    small3 across = small3(-1, 0, 1) + small(away.x), down = small3(-1, 0, 1) + small(away.y);
    small3 columns = exp2(small(-falloff.x) * across * across), rows = exp2(small(-falloff.y) * down * down);
    small3 soft_columns = exp2(small(-SAMPLE_FALLOFF) * across * across), soft_rows = exp2(small(-SAMPLE_FALLOFF) * down * down);
    small3 sum = 0, own = 0, color = 0, soft_color = 0;
    small weights = 0, soft_weights = 0;
    float3 squares = 0, soft_light = 0;
    float covered = 0, soft_covered = 0, changed = 0, middle_depth = 0, nearest_depth = -1;
    uint2 nearest = 0;
    bool has_effects = drawn_over_tiles[uint2(middle) / DRAWN_OVER_TILE].r > 0;
    [ForceUnroll] for (int y = -1; y <= 1; y++) [ForceUnroll] for (int x = -1; x <= 1; x++) {
        uint2 inside = uint2(clamp(middle + int2(x, y), int2(0), last));
        float4 lit = new_light[inside];
        small3 light = small3(clamp(lit.rgb, 0.0, FARTHEST)), part = compressed(light);
        bool is_middle = x == 0 && y == 0;
        if (is_middle) own = part;
        sum += part;
        squares += float3(part) * float3(part);
        small weight = columns[x + 1] * rows[y + 1], soft_weight = soft_columns[x + 1] * soft_rows[y + 1];
        color += part * weight;
        weights += weight;
        soft_color += part * soft_weight;
        soft_light += float3(light) * float(soft_weight);
        soft_weights += soft_weight;
        if (!has_effects) continue;
        float4 below = light_below[inside];
        // Without motion, whatever is drawn over the light may move.
        float cover = history.knows_motion > 0 ? saturate((lit.a - below.a) / max(1 - below.a, 1e-3)) : any(lit.rgb != below.rgb) ? 1 : 0;
        if (is_middle) covered = cover;
        soft_covered += cover * soft_weight;
        float3 change = abs(bounded(light) - bounded(clamp(below.rgb, 0.0, FARTHEST)));
        changed = max(changed, max(change.r, max(change.g, change.b)));
    }
    // Around each corner of the pixel in the middle lie four pixels, and together they are all nine.
    [ForceUnroll] for (int i = 0; i < 4; i++) {
        int2 corner = middle + int2(i & 1, i >> 1);
        float4 depths = gather_depths(surface_depth, float2(corner) * view.size.zw);
        if (i == 3) middle_depth = depths.w;
        [ForceUnroll] for (int j = 0; j < 4; j++) {
            // An edge moves with the surface in front of it (Karis 2014).
            if (depths[j] <= nearest_depth) continue;
            nearest_depth = depths[j];
            nearest = uint2(clamp(corner + GATHERED[j], int2(0), last));
        }
    }
    float3 mean = float3(sum) / 9;
    float2 seen = (float2(nearest) + 0.5 - view.jitter) * view.size.zw, at = float2(seen.x * 2 - 1, 1 - seen.y * 2);
    bool is_sky = nearest_depth <= 0;
    float distance = distance_of(nearest_depth);
    float3 before = place_in_last_view(at, distance, is_sky, history.eye_change.xyz);
    uint flags = history.knows_motion > 0 ? uint(round(surface_material[nearest].a * 255)) : SURFACE_STANDS_STILL;
    bool is_person = !is_sky && (flags & (SURFACE_HAS_MOTION | SURFACE_STANDS_STILL)) == 0;
    float2 moved = (flags & SURFACE_HAS_MOTION) != 0 ? surface_motion[nearest] : screen_motion(float3(at, 1), before);
    // A thing that moves with the camera keeps its distance, and one that stands still has that of `before`.
    if (view.ortho_span > 0) before.z = distance - dot(history.eye_change.xyz, view.back.xyz);
    float2 distances = is_sky ? float2(FARTHEST) : is_person ? float2(before.z, distance) : float2(min(before.z, distance), max(before.z, distance));
    uint shown = (is_person ? SAMPLES_SHOW_PERSON : 0) | (has_effects ? SAMPLES_HAVE_EFFECTS : 0);
    LightSamples shared = { float4(float3(own), covered), float4(mean, float(shown)), float4(sqrt(max(squares / 9 - mean * mean, 0.0)), changed), float4(moved, clamp(distances, 0.0, FARTHEST)) };
    return { shared, float3(color) / max(float(weights), 1e-6), float4(float3(soft_color), soft_covered) / float(soft_weights), soft_light / float(soft_weights), middle_depth };
}

[shader("fragment")]
LightSamples light_samples_fs(Full in) { return samples_around(int2(in.at.xy), float2(0), float2(0)).shared; }

// The three pixels of the light along one side that lie around a pixel of the picture, and what each counts. Two that lie side by side have the same sign, so one linear read takes both.
struct SideWeights { float first, second, first_share, second_share; };

// `away` is how far the middle one of the three lies from the pixel of the picture, and `at` is the place of its middle.
[ForceInline] SideWeights side_weights(float away, float at, float falloff) {
    float3 shares = exp2(-falloff * (float3(-1, 0, 1) + away) * (float3(-1, 0, 1) + away));
    float both = shares.x + shares.y, all = both + shares.z;
    return { at - 1 + shares.y / both, at + 1, both / all, shares.z / all };
}

// All nine pixels around `at` in four reads.
[ForceInline] float4 nine_samples(float2 away, float2 at, float2 falloff) {
    SideWeights across = side_weights(away.x, at.x, falloff.x), down = side_weights(away.y, at.y, falloff.y);
    float2 texel = view.size.zw;
    return (sample_linear(sample_parts, float2(across.first, down.first) * texel) * across.first_share + sample_linear(sample_parts, float2(across.second, down.first) * texel) * across.second_share) * down.first_share
         + (sample_linear(sample_parts, float2(across.first, down.second) * texel) * across.first_share + sample_linear(sample_parts, float2(across.second, down.second) * texel) * across.second_share) * down.second_share;
}

// The nearest four pixels in one read. From twice the width and height on, each of the other five counts less than a thousandth of these.
[ForceInline] float4 four_samples(float2 away, float2 at, float2 falloff) {
    float2 side = select(away > 0, float2(-1), float2(1)), other = away + side, own_share = exp2(-falloff * away * away), other_share = exp2(-falloff * other * other);
    return sample_linear(sample_parts, (at + side * other_share / (own_share + other_share)) * view.size.zw);
}

// `color` is for a pixel of the picture. `confidence` is 1 when a sample lies in the middle of the pixel.
struct NewSamples { float3 color, mean, deviation; float confidence; };

[ForceInline] float last_distance_at(float2 pixel) { return last_picture[uint2(clamp(pixel, 0.0, output_size.xy - 1))].a; }

// 1 when two surfaces are as good as one, and 0 when one of them lies far behind the other. `gap` is the way between them, and `distance` that to the one behind.
[ForceInline] float agreement(float gap, float distance) {
    if (gap <= 0) return 1;
    float pixels = length(view.size.xy), separation = DEPTH_SEPARATION * length(float3(1 / view.projection_scale, 1)) * pixels * (view.ortho_span > 0 ? 1 : distance);
    return pow(saturate(separation / gap), lerp(1.0, 3.0, saturate(pixels / length(float2(1920, 1080)))));
}

// What the last picture shows at a place. `misfit` says how far its colour lies from the mean of the new ones, in their deviations. `trust` is 0 where it shows another surface.
struct OldSample { float3 color; float misfit, trust; };

// The surface had a distance from `nearest` to `farthest` in the last frame.
[ForceInline] OldSample old_sample(NewSamples samples, float2 place, float nearest, float farthest, bool is_person) {
    OldSample old = { float3(0), 0, 0 };
    if (any(place < 0) || any(place > 1)) return old;
    old.color = compressed(small3(min(grown(last_picture, place), FARTHEST)));
    float3 misfits = abs(old.color - samples.mean) / max(samples.deviation, 1e-6);
    old.misfit = max(misfits.x, max(misfits.y, misfits.z));
    // Something stood in front of this place in the last frame.
    // The new distance is that of the nearest surface around, and the last one that of the pixel alone. So an edge that the jitter moves in and out of a pixel does not count.
    float2 pixel = place * output_size.xy;
    float4 last_distances = gather_alphas(last_picture, place);
    float last_far = max(max(last_distances.x, last_distances.y), max(last_distances.z, last_distances.w));
    old.trust = agreement(nearest - last_far, nearest);
    if (!is_person) return old;
    // The person has come in front of what was here, if nobody was as near in the pixels of the light around it.
    float last_near = FARTHEST;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) last_near = min(last_near, last_distance_at(pixel + float2(x, y) * output_size.xy * view.size.zw));
    // A colour that surely lies outside of the new ones is that of another part of the body.
    old.trust *= agreement(last_near - farthest, last_near) * min(FARTHEST_OF_NINE / max(old.misfit, 1e-6), 1.0);
    return old;
}

// The light of the new frame around a pixel of the picture, where a bright sample counts as much as a dark one.
[ForceInline] float3 soft_light(float2 away, int2 middle, int2 last) {
    float3 sum = 0;
    float weights = 0;
    [ForceUnroll] for (int y = -1; y <= 1; y++) [ForceUnroll] for (int x = -1; x <= 1; x++) {
        float2 offset = float2(x, y) + away;
        float weight = exp2(-SAMPLE_FALLOFF * dot(offset, offset));
        sum += clamp(new_light[uint2(clamp(middle + int2(x, y), int2(0), last))].rgb, 0.0, FARTHEST) * weight;
        weights += weight;
    }
    return sum / weights;
}

// One pixel for each tile of the light. The tile has a border of one pixel, so the nine pixels around any of its own are in it.
[shader("fragment")]
float4 drawn_over_fs(Full in) : SV_Target {
    uint width, height;
    new_light.GetDimensions(width, height);
    // Each read gives the mean of four pixels. The light below is a copy, so the means are equal to the last bit where nothing has come over it.
    float2 first = floor(in.at.xy) * DRAWN_OVER_TILE, texel = 1 / float2(width, height);
    float4 difference = 0;
    [ForceUnroll] for (int y = 0; y <= DRAWN_OVER_TILE; y += 2) [ForceUnroll] for (int x = 0; x <= DRAWN_OVER_TILE; x += 2) {
        float2 place = (first + float2(x, y)) * texel;
        difference += abs(sample_linear(new_light, place) - sample_linear(light_below, place));
    }
    return any(difference != 0) ? 1 : 0;
}

// `has_own_pass` says that `light_samples_fs` has run. It is a constant for each call.
[ForceInline] float4 joined(Full in, bool has_own_pass) {
    // `light_place` counts in the pixels of the light, with the jitter.
    float2 place = in.at.xy * output_size.zw, light_place = place * view.size.xy + view.jitter, growth = output_size.xy * view.size.zw;
    int2 middle = int2(floor(light_place)), last = int2(view.size.xy) - 1;
    uint2 inside = uint2(clamp(middle, int2(0), last));
    float2 at = float2(middle) + 0.5, away = at - light_place, falloff = SAMPLE_FALLOFF * growth * growth;
    SamplesAround around;
    if (has_own_pass) {
        around.shared = { float4(0), sample_means[inside], sample_deviations[inside], sample_ways[inside] };
        around.color = all(growth >= 2) ? four_samples(away, at, falloff).rgb : nine_samples(away, at, falloff).rgb;
        around.soft_color = 0;
        around.soft_light = 0;
        around.middle_depth = surface_depth[inside];
    } else around = samples_around(middle, away, falloff);
    float4 way = around.shared.way;
    uint shown = uint(around.shared.mean.a + 0.5);
    bool is_person = (shown & SAMPLES_SHOW_PERSON) != 0;
    NewSamples samples = { around.color, around.shared.mean.rgb, around.shared.deviation.rgb, exp2(-dot(falloff, away * away)) };

    float3 parts = samples.color;
    float trust = 0;
    if (history.has_history >= 0.5) {
        float2 last_place = place - way.xy;
        OldSample old = old_sample(samples, last_place, way.z, is_person ? way.z : way.w, is_person);
        if (is_person) {
            // The camera follows the person. The better one of the two is the one whose distance and colour are nearer to the new ones.
            OldSample followed = old_sample(samples, place, way.w, way.w, true);
            if (followed.trust / (1 + followed.misfit) > old.trust / (1 + old.misfit)) old = followed;
        }
        // The old colour moves towards the mean of the new ones until it is near enough (Karis 2014, with the box of Salvi 2016).
        float3 kept = samples.mean + (old.color - samples.mean) / max(old.misfit / (is_person ? ALLOWED_WITHOUT_MOTION : ALLOWED_DEVIATIONS), 1.0);
        // The survey, section 5.1.
        float share = is_person ? max(history.new_share, NEW_SHARE_WITHOUT_MOTION) : history.new_share * samples.confidence;
        parts = lerp(kept, samples.color, share);
        trust = old.trust;
    }
    bool has_effects = (shown & SAMPLES_HAVE_EFFECTS) != 0;
    float covered = 0;
    if (trust < 1 || has_effects) {
        float4 soft = has_own_pass ? nine_samples(away, at, float2(SAMPLE_FALLOFF)) : around.soft_color;
        parts = lerp(soft.rgb, parts, trust);
        covered = soft.a;
    }
    float3 light = expanded(parts);
    // The alpha, and the difference between the light with and without the effects, both as FidelityFX Super Resolution 2 takes them (README.md, "Reactive mask", and ffx_fsr2_autogen_reactive_pass.hlsl).
    // The difference is the largest around the pixel, so a spark that is thinner than a pixel keeps its light. The alpha is that of the pixel itself, so an edge in front of a lake stays smooth.
    // There the new light counts as it is, because `compressed` makes a thin bright thing much darker.
    if (has_effects) light = lerp(light, has_own_pass ? soft_light(away, middle, last) : around.soft_light, min(max(around.shared.deviation.a, covered), MOST_DRAWN_OVER));
    // The alpha is the distance, for the next frame.
    return float4(light, distance_of(around.middle_depth));
}

[shader("fragment")]
float4 antialiasing_fs(Full in) : SV_Target { return joined(in, false); }

[shader("fragment")]
float4 antialiasing_of_samples_fs(Full in) : SV_Target { return joined(in, true); }
