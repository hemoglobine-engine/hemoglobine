// Joins the light of this frame with the finished picture of the last one. Each frame looks at another place inside of each pixel, so after some frames a pixel knows all of its parts.
// It follows Karis, "High Quality Temporal Supersampling", SIGGRAPH 2014, and Yang, Liu and Salvi, "A Survey of Temporal Antialiasing Techniques", 2020, which the comments call the survey.
// The light can have fewer pixels than the picture. Then a pixel takes much of a sample that lies near to its middle, and little of one that lies far away.
// What is drawn over the light, such as glass, water, smoke and lines, is in it already, and nobody knows how it moves. The same is true for people. Their pixels take more of the new frame and allow less of the old one, so they flicker a little and do not smear.
#include "catmull_rom.slang"
#include "flat_renderer_data.slang"
#include "flat_renderer_surface.slang"
#include "fullscreen.slang"

// The numbers follow `Antialiasing.draw` in modules/rendering/flat_renderer/antialiasing.blood. The depth and the material are textures 0 and 4 of flat_renderer_surface.slang.
// The alpha of the light says how much of the pixel is covered by something that was drawn over the light.
[[vk::binding(1, 1)]] Texture2D<float4> new_light : register(t1);
[[vk::binding(2, 1)]] Texture2D<float2> surface_motion : register(t2);
// Its alpha holds the distance of the surface in the pixel.
[[vk::binding(3, 1)]] Texture2D<float4> last_picture : register(t3);

// The largest number that a target with 16 bits holds. The sky lies there.
static const float FARTHEST = 65504;
// A Gaussian that fits a Blackman-Harris window with a width of 3.3 pixels, as a power of 2 (Karis 2014; the number is from Google, "Filament" 1.32, PostProcessManager.cpp).
static const float SAMPLE_FALLOFF = 3.3;
// How far a colour of the last frame may lie from the mean of the new ones, in standard deviations: 1 gives good results (Salvi, "An Excursion in Temporal Supersampling", GDC 2016), and 0.75 is the lowest that people take (the survey, section 4.2).
static const float ALLOWED_DEVIATIONS = 1, ALLOWED_WITHOUT_MOTION = 0.75;
// Unreal Engine 4 takes a quarter of the new frame where its material asks for "responsive" antialiasing (TemporalAA.usf).
static const float NEW_SHARE_WITHOUT_MOTION = 0.25;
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

// `color` is for a pixel of the picture, and `soft_color` for one of the light, for a pixel that has no history. `confidence` is 1 when a sample lies in the middle of the pixel.
// `nearest` is the place of the nearest surface around the pixel.
struct NewSamples { float3 color, soft_color, mean, deviation; float confidence, covered, depth, nearest_depth; uint2 nearest; };

// `pixel` counts in the pixels of the light, without the jitter.
[ForceInline] NewSamples samples_around(float2 pixel) {
    int2 middle = int2(floor(pixel + view.jitter)), last = int2(view.size.xy) - 1;
    float2 growth = output_size.xy * view.size.zw;
    float3 color = 0, soft_color = 0, sum = 0, squares = 0;
    float weights = 0, soft_weights = 0, confidence = 0, covered = 0, middle_depth = 0, nearest_depth = -1;
    uint2 nearest = 0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        int2 place = middle + int2(x, y);
        uint2 inside = uint2(clamp(place, int2(0), last));
        float4 light = new_light[inside];
        float3 part = compressed(light.rgb);
        float2 way = float2(place) + 0.5 - view.jitter - pixel;
        float weight = exp2(-SAMPLE_FALLOFF * dot(way * growth, way * growth)), soft_weight = exp2(-SAMPLE_FALLOFF * dot(way, way));
        color += part * weight;
        soft_color += part * soft_weight;
        weights += weight;
        soft_weights += soft_weight;
        confidence = max(confidence, weight);
        sum += part;
        squares += part * part;
        covered = max(covered, light.a);
        float depth = surface_depth[inside];
        if (x == 0 && y == 0) middle_depth = depth;
        // An edge moves with the surface in front of it (Karis 2014).
        if (depth > nearest_depth) {
            nearest_depth = depth;
            nearest = inside;
        }
    }
    float3 mean = sum / 9;
    return { color / max(weights, 1e-30), soft_color / soft_weights, mean, sqrt(max(squares / 9 - mean * mean, 0.0)), confidence, saturate(covered), middle_depth, nearest_depth, nearest };
}

[ForceInline] float distance_of(float depth) { return depth <= 0 ? FARTHEST : min(view.near_distance / depth, FARTHEST); }

[ForceInline] float last_distance_at(float2 pixel) { return last_picture[uint2(clamp(pixel, 0.0, output_size.xy - 1))].a; }

// Moves a colour of the last frame towards the mean of the new ones until it is near enough (Karis 2014, with the box of Salvi 2016).
[ForceInline] float3 clipped(float3 color, float3 mean, float3 allowed) {
    float3 way = color - mean, shares = abs(way) / max(allowed, 1e-6);
    return mean + way / max(max(shares.x, max(shares.y, shares.z)), 1.0);
}

// Where the camera of the last frame saw what it sees now at `corner`, a place from -1 to 1. It is for `screen_motion`, and z is the distance.
// It counts from the eye, because the places in a large world are not exact enough.
[ForceInline] float3 place_in_last_view(float2 corner, float distance, bool is_sky) {
    float3 ray = view.right.xyz * (corner.x / view.projection_scale.x) + view.up.xyz * (corner.y / view.projection_scale.y) - view.back.xyz;
    float3 way = is_sky ? ray : ray * distance + history.eye_change.xyz;
    return (view.last_clip[0] * way.x + view.last_clip[1] * way.y + view.last_clip[2] * way.z).xyw;
}

// 1 when two surfaces are as good as one, and 0 when one of them lies far behind the other. `gap` is the way between them, and `distance` that to the one behind.
[ForceInline] float agreement(float gap, float distance) {
    if (gap <= 0) return 1;
    float pixels = length(view.size.xy), separation = DEPTH_SEPARATION * length(float3(1 / view.projection_scale, 1)) * pixels * distance;
    return pow(saturate(separation / gap), lerp(1.0, 3.0, saturate(pixels / length(float2(1920, 1080)))));
}

[shader("fragment")]
float4 antialiasing_fs(Full in) : SV_Target {
    float2 place = in.at.xy * output_size.zw;
    NewSamples samples = samples_around(place * view.size.xy);
    float4 alone = float4(expanded(samples.soft_color), distance_of(samples.depth));
    if (history.has_history < 0.5) return alone;

    float2 seen = (float2(samples.nearest) + 0.5 - view.jitter) * view.size.zw, corner = float2(seen.x * 2 - 1, 1 - seen.y * 2);
    bool is_sky = samples.nearest_depth <= 0;
    float distance = distance_of(samples.nearest_depth);
    float3 before = place_in_last_view(corner, distance, is_sky);
    uint flags = uint(round(surface_material[samples.nearest].a * 255));
    float2 last_place = place - ((flags & SURFACE_HAS_MOTION) != 0 ? surface_motion[samples.nearest] : screen_motion(float3(corner, 1), before));
    if (any(last_place < 0) || any(last_place > 1)) return alone;

    // Something stood in front of this place in the last frame. A thing that moves with the camera keeps its distance, and one that stands still has that of `before`.
    // The new distance is that of the nearest surface around, and the last one that of the pixel alone. So an edge that the jitter moves in and out of a pixel does not count.
    float2 last_pixel = last_place * output_size.xy;
    float nearest = is_sky ? FARTHEST : min(before.z, distance), farthest = is_sky ? FARTHEST : max(before.z, distance), last_far = 0;
    for (int i = 0; i < 4; i++) last_far = max(last_far, last_distance_at(last_pixel + float2(i & 1, i >> 1) - 0.5));
    float trust = agreement(nearest - last_far, nearest);
    bool has_known_motion = is_sky || (flags & (SURFACE_HAS_MOTION | SURFACE_STANDS_STILL)) != 0;
    if (!has_known_motion) {
        // Somebody has come in front of what was here, if nobody was as near in the pixels of the light around it.
        float last_near = FARTHEST;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) last_near = min(last_near, last_distance_at(last_pixel + float2(x, y) * output_size.xy * view.size.zw));
        trust *= agreement(last_near - farthest, last_near);
    }

    float unknown = has_known_motion ? samples.covered : 1;
    float3 old = clipped(compressed(grown(last_picture, last_place)), samples.mean, samples.deviation * lerp(ALLOWED_DEVIATIONS, ALLOWED_WITHOUT_MOTION, unknown));
    // The survey, section 5.1.
    float share = lerp(history.new_share * samples.confidence, max(history.new_share, NEW_SHARE_WITHOUT_MOTION), unknown);
    return float4(expanded(lerp(samples.soft_color, lerp(old, samples.color, share), trust)), alone.a);
}
