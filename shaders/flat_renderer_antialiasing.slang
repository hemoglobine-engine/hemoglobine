// Joins the light of this frame with the finished picture of the last one. Each frame looks at another place inside of each pixel, so after some frames a pixel knows all of its parts.
// It follows Karis, "High Quality Temporal Supersampling", SIGGRAPH 2014, and Yang, Liu and Salvi, "A Survey of Temporal Antialiasing Techniques", 2020, which the comments call the survey.
// The light can have fewer pixels than the picture. Then a pixel takes much of a sample that lies near to its middle, and little of one that lies far away.
// What is drawn over the light, such as glass, water, smoke and sparks, is in it already, and nobody knows how it moves. There a pixel takes almost all of the new frame, so a spark that it sees for one frame keeps its light. The edges of such things and what stands behind them flicker a little.
// Nobody knows how people move either. A pixel of a person looks at two places of the last picture: where it was if the person stands still in the world, and where it was if the camera follows the person. It takes more of the new frame and allows less of the old one than other pixels, so it flickers a little and does not smear.
#include "catmull_rom.slang"
#include "flat_renderer_data.slang"
#include "flat_renderer_motion.slang"
#include "fullscreen.slang"

// The numbers follow `Antialiasing.draw` in modules/rendering/flat_renderer/antialiasing.blood. The depth and the material are textures 0 and 4 of flat_renderer_surface.slang, and the motion is texture 2 of flat_renderer_motion.slang.
// The alpha of the light grows where something is drawn over it. Light that is only added has no alpha, so `light_below` holds the light before all of that.
[[vk::binding(1, 1)]] Texture2D<float4> new_light : register(t1);
// Its alpha holds the distance of the surface in the pixel.
[[vk::binding(3, 1)]] Texture2D<float4> last_picture : register(t3);
[[vk::binding(5, 1)]] Texture2D<float4> light_below : register(t5);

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
[ForceInline] float3 compressed(float3 color) {
    color = clamp(color, 0.0, FARTHEST);
    float3 parts = float3(dot(color, float3(0.25, 0.5, 0.25)), 0.5 * (color.r - color.b), dot(color, float3(-0.25, 0.5, -0.25)));
    return parts / (1 + parts.x);
}

[ForceInline] float3 expanded(float3 parts) {
    parts /= max(1 - parts.x, 1 / (1 + FARTHEST));
    return clamp(float3(parts.x + parts.y - parts.z, parts.x + parts.z, parts.x - parts.y - parts.z), 0.0, FARTHEST);
}

// Brings the light into the range from 0 to 1 (AMD, "FidelityFX Super Resolution 2", ffx_fsr2_common.h, `Tonemap`).
[ForceInline] float3 bounded(float3 light) { return light / (1 + max(light.r, max(light.g, light.b))); }

// `color` is for a pixel of the picture, and `soft_color` for one of the light, for a pixel that has no history. `confidence` is 1 when a sample lies in the middle of the pixel.
// `soft_light` is as `soft_color`, but a bright sample counts as much as a dark one. `drawn_over` says how much of the pixel is something that was drawn over the light.
// `nearest` is the place of the nearest surface around the pixel.
struct NewSamples { float3 color, soft_color, soft_light, mean, deviation; float confidence, drawn_over, depth, nearest_depth; uint2 nearest; };

// `pixel` counts in the pixels of the light, without the jitter.
[ForceInline] NewSamples samples_around(float2 pixel) {
    int2 middle = int2(floor(pixel + view.jitter)), last = int2(view.size.xy) - 1;
    float2 growth = output_size.xy * view.size.zw;
    float3 color = 0, soft_color = 0, soft_light = 0, sum = 0, squares = 0;
    float weights = 0, soft_weights = 0, confidence = 0, covered = 0, changed = 0, middle_depth = 0, nearest_depth = -1;
    uint2 nearest = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        int2 place = middle + int2(x, y);
        uint2 inside = uint2(clamp(place, int2(0), last));
        float4 lit = new_light[inside], below = light_below[inside];
        float3 light = clamp(lit.rgb, 0.0, FARTHEST), part = compressed(light);
        float2 way = float2(place) + 0.5 - view.jitter - pixel;
        float weight = exp2(-SAMPLE_FALLOFF * dot(way * growth, way * growth)), soft_weight = exp2(-SAMPLE_FALLOFF * dot(way, way));
        color += part * weight;
        soft_color += part * soft_weight;
        soft_light += light * soft_weight;
        weights += weight;
        soft_weights += soft_weight;
        confidence = max(confidence, weight);
        sum += part;
        squares += part * part;
        covered += saturate((lit.a - below.a) / max(1 - below.a, 1e-3)) * soft_weight;
        float3 change = abs(bounded(light) - bounded(clamp(below.rgb, 0.0, FARTHEST)));
        changed = max(changed, max(change.r, max(change.g, change.b)));
        float depth = surface_depth[inside];
        if (x == 0 && y == 0) middle_depth = depth;
        // An edge moves with the surface in front of it (Karis 2014).
        if (depth > nearest_depth) {
            nearest_depth = depth;
            nearest = inside;
        }
    }
    float3 mean = sum / 9;
    // The alpha, and the difference between the light with and without the effects, both as FidelityFX Super Resolution 2 takes them (README.md, "Reactive mask", and ffx_fsr2_autogen_reactive_pass.hlsl).
    // The difference is the largest around the pixel, so a spark that is thinner than a pixel keeps its light. The alpha is that of the pixel itself, so an edge in front of a lake stays smooth.
    float drawn_over = min(max(changed, covered / soft_weights), MOST_DRAWN_OVER);
    return { color / max(weights, 1e-30), soft_color / soft_weights, soft_light / soft_weights, mean, sqrt(max(squares / 9 - mean * mean, 0.0)), confidence, drawn_over, middle_depth, nearest_depth, nearest };
}

[ForceInline] float last_distance_at(float2 pixel) { return last_picture[uint2(clamp(pixel, 0.0, output_size.xy - 1))].a; }

// 1 when two surfaces are as good as one, and 0 when one of them lies far behind the other. `gap` is the way between them, and `distance` that to the one behind.
[ForceInline] float agreement(float gap, float distance) {
    if (gap <= 0) return 1;
    float pixels = length(view.size.xy), separation = DEPTH_SEPARATION * length(float3(1 / view.projection_scale, 1)) * pixels * distance;
    return pow(saturate(separation / gap), lerp(1.0, 3.0, saturate(pixels / length(float2(1920, 1080)))));
}

// What the last picture shows at a place. `misfit` says how far its colour lies from the mean of the new ones, in their deviations. `trust` is 0 where it shows another surface.
struct OldSample { float3 color; float misfit, trust; };

// The surface had a distance from `nearest` to `farthest` in the last frame.
[ForceInline] OldSample old_sample(NewSamples samples, float2 place, float nearest, float farthest, bool is_person) {
    OldSample old = { float3(0), 0, 0 };
    if (any(place < 0) || any(place > 1)) return old;
    old.color = compressed(grown(last_picture, place));
    float3 misfits = abs(old.color - samples.mean) / max(samples.deviation, 1e-6);
    old.misfit = max(misfits.x, max(misfits.y, misfits.z));
    // Something stood in front of this place in the last frame.
    // The new distance is that of the nearest surface around, and the last one that of the pixel alone. So an edge that the jitter moves in and out of a pixel does not count.
    float2 pixel = place * output_size.xy;
    float last_far = 0;
    for (int i = 0; i < 4; i++) last_far = max(last_far, last_distance_at(pixel + float2(i & 1, i >> 1) - 0.5));
    old.trust = agreement(nearest - last_far, nearest);
    if (!is_person) return old;
    // The person has come in front of what was here, if nobody was as near in the pixels of the light around it.
    float last_near = FARTHEST;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) last_near = min(last_near, last_distance_at(pixel + float2(x, y) * output_size.xy * view.size.zw));
    // A colour that surely lies outside of the new ones is that of another part of the body.
    old.trust *= agreement(last_near - farthest, last_near) * min(FARTHEST_OF_NINE / max(old.misfit, 1e-6), 1.0);
    return old;
}

// `parts` is what the frames give together. Where something is drawn over the light, the new light counts as it is, because `compressed` makes a thin bright thing much darker. The alpha is the distance, for the next frame.
[ForceInline] float4 finished(NewSamples samples, float3 parts) { return float4(lerp(expanded(parts), samples.soft_light, samples.drawn_over), distance_of(samples.depth)); }

[shader("fragment")]
float4 antialiasing_fs(Full in) : SV_Target {
    float2 place = in.at.xy * output_size.zw;
    NewSamples samples = samples_around(place * view.size.xy);
    if (history.has_history < 0.5) return finished(samples, samples.soft_color);

    float2 seen = (float2(samples.nearest) + 0.5 - view.jitter) * view.size.zw, corner = float2(seen.x * 2 - 1, 1 - seen.y * 2);
    bool is_sky = samples.nearest_depth <= 0;
    float distance = distance_of(samples.nearest_depth);
    float3 before = place_in_last_view(corner, distance, is_sky, history.eye_change.xyz);
    uint flags = uint(round(surface_material[samples.nearest].a * 255));
    bool is_person = !is_sky && (flags & (SURFACE_HAS_MOTION | SURFACE_STANDS_STILL)) == 0;
    float2 last_place = place - ((flags & SURFACE_HAS_MOTION) != 0 ? surface_motion[samples.nearest] : screen_motion(float3(corner, 1), before));
    OldSample old;
    if (is_person) {
        old = old_sample(samples, last_place, before.z, before.z, true);
        // The camera follows the person. The better one of the two is the one whose distance and colour are nearer to the new ones.
        OldSample followed = old_sample(samples, place, distance, distance, true);
        if (followed.trust / (1 + followed.misfit) > old.trust / (1 + old.misfit)) old = followed;
    } else {
        // A thing that moves with the camera keeps its distance, and one that stands still has that of `before`.
        old = old_sample(samples, last_place, is_sky ? FARTHEST : min(before.z, distance), is_sky ? FARTHEST : max(before.z, distance), false);
    }

    // The old colour moves towards the mean of the new ones until it is near enough (Karis 2014, with the box of Salvi 2016).
    float3 kept = samples.mean + (old.color - samples.mean) / max(old.misfit / (is_person ? ALLOWED_WITHOUT_MOTION : ALLOWED_DEVIATIONS), 1.0);
    // The survey, section 5.1.
    float share = is_person ? max(history.new_share, NEW_SHARE_WITHOUT_MOTION) : history.new_share * samples.confidence;
    return finished(samples, lerp(samples.soft_color, lerp(kept, samples.color, share), old.trust));
}
