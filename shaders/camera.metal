// camera.slang holds the same for the shaders in Slang, and fullscreen.slang holds `full_vs`: change both.
static inline float4 to_clip(constant View& view, float3 position) { return view.clip[0] * position.x + view.clip[1] * position.y + view.clip[2] * position.z + view.clip[3]; }

static inline float camera_distance(constant View& view, float depth) {
    return view.ortho_span > 0 ? view.near_distance + (1 - depth) * view.ortho_span : view.near_distance / depth;
}

static inline float3 point_at(constant View& view, float2 pixel, float depth) {
    float distance = camera_distance(view, depth);
    float scale = view.ortho_span > 0 ? 1 : distance;
    pixel -= view.jitter;
    float2 ndc = float2(pixel.x * view.size.z * 2 - 1, 1 - pixel.y * view.size.w * 2);
    return view.eye.xyz + view.right.xyz * (ndc.x * scale / view.projection_scale.x) + view.up.xyz * (ndc.y * scale / view.projection_scale.y) - view.back.xyz * distance;
}

// Where a point stands in the picture, for `screen_motion`. The jitter is no movement of the point, so it is taken out.
static inline float3 place_now(constant View& view, float4 clip) { return float3(clip.xy - float2(2, -2) * view.jitter * view.size.zw * clip.w, clip.w); }
// `last_position` is where the point was in the world in the last frame.
static inline float3 place_before(constant View& view, float3 last_position) { return (view.last_clip[0] * last_position.x + view.last_clip[1] * last_position.y + view.last_clip[2] * last_position.z + view.last_clip[3]).xyw; }
// The way from the last frame to this one, to the right and down, where 1 is the whole width or height of the picture.
static inline float2 screen_motion(float3 now, float3 before) {
    // The point was behind the camera. This puts its old place outside of the picture.
    if (before.z <= 0) return 2;
    return (now.xy / now.z - before.xy / before.z) * float2(0.5, -0.5);
}

static inline float view_depth(constant View& view, float3 position) { return dot(view.eye.xyz - position, view.back.xyz); }
static inline float pixels_per_meter_at(constant View& view, float distance) { return view.ortho_span > 0 ? view.pixels_per_meter_at_1m : view.pixels_per_meter_at_1m / max(distance, 1e-4); }

static inline float3 to_srgb(float3 color) { return select(1.055 * pow(max(color, 0.0), 1.0 / 2.4) - 0.055, color * 12.92, color < 0.0031308); }
static inline float3 to_linear(float3 color) { return select(pow((color + 0.055) / 1.055, 2.4), color / 12.92, color < 0.04045); }

static inline float hash21(float2 point) {
    float3 hash = fract(point.xyx * 0.1031);
    hash += dot(hash, hash.yzx + 33.33);
    return fract((hash.x + hash.y) * hash.z);
}
static inline float noise2(float2 point) {
    float2 cell = floor(point), fraction = point - cell;
    fraction = fraction * fraction * (3.0 - 2.0 * fraction);
    return mix(mix(hash21(cell), hash21(cell + float2(1, 0)), fraction.x), mix(hash21(cell + float2(0, 1)), hash21(cell + float2(1, 1)), fraction.x), fraction.y);
}

struct Full { float4 at [[position]]; };
vertex Full full_vs(uint vertex_id [[vertex_id]]) {
    Full out;
    out.at = float4(vertex_id == 1 ? 3 : -1, vertex_id == 2 ? 3 : -1, 0, 1);
    return out;
}
