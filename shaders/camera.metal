static inline float4 to_clip(constant View& view, float3 position) { return view.clip[0] * position.x + view.clip[1] * position.y + view.clip[2] * position.z + view.clip[3]; }

static inline float3 point_at(constant View& view, float2 pixel, float depth) {
    float distance = view.near_distance / depth;
    float2 ndc = float2(pixel.x * view.size.z * 2 - 1, 1 - pixel.y * view.size.w * 2);
    return view.eye.xyz + view.right.xyz * (ndc.x * distance / view.projection_scale.x) + view.up.xyz * (ndc.y * distance / view.projection_scale.y) - view.back.xyz * distance;
}

static inline float view_depth(constant View& view, float3 position) { return dot(view.eye.xyz - position, view.back.xyz); }
static inline float pixels_per_meter_at(constant View& view, float distance) { return view.pixels_per_meter_at_1m / max(distance, 1e-4); }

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
