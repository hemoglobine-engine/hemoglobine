struct Veil { float4 box; };

static inline float veil_smooth(texture2d<float> t, float2 uv) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 size = float2(t.get_width(), t.get_height()), p = uv * size - 0.5, i = floor(p), f = p - i;
    float2 w0 = (1 - f) * (1 - f) * (1 - f) / 6, w1 = (3 * f * f * f - 6 * f * f + 4) / 6, w3 = f * f * f / 6, w2 = 1 - w0 - w1 - w3;
    float2 g0 = w0 + w1, g1 = w2 + w3, a = (i - 0.5 + w1 / g0) / size, b = (i + 1.5 + w3 / g1) / size;
    return mix(mix(t.sample(s, a).r, t.sample(s, float2(b.x, a.y)).r, g1.x), mix(t.sample(s, float2(a.x, b.y)).r, t.sample(s, b).r, g1.x), g1.y);
}

struct ViewFan {
    float4 at;
    float4 far;
    float4 own;
};
// Must match `COLS` and `ROWS` in `fog_of_war/vision_fan.blood`.
constant int FAN_COLS = 98, FAN_ROWS = 66;

struct FanPoint {
    float d, a, off, half_span;
    bool in_span, inside;
    float3 zones;
};

static inline float3 fan_node(device const uint* n, int k, int c, int r) {
    uint w = n[(k * FAN_ROWS + clamp(r, 0, FAN_ROWS - 1)) * FAN_COLS + clamp(c, 0, FAN_COLS - 1)];
    return float3(w & 255, (w >> 8) & 255, (w >> 16) & 255) / 255.0;
}

static inline FanPoint fan_point(constant ViewFan& f, device const uint* nodes, int k, float2 p) {
    float2 rel = p - f.at.xy;
    FanPoint o;
    o.d = length(rel);
    o.a = atan2(rel.y, rel.x);
    o.half_span = 0.5 * f.at.w * float(FAN_COLS - 3);
    o.off = o.a - f.at.z - o.half_span;
    o.off -= 2 * M_PI_F * floor((o.off + M_PI_F) / (2 * M_PI_F));
    o.in_span = abs(o.off) <= o.half_span;
    o.inside = o.in_span && o.d <= f.far.x;
    float c = 1 + (clamp(o.off, -o.half_span, o.half_span) + o.half_span) / max(f.at.w, 1e-6), r = min(o.d / f.far.x, 1.0) * float(FAN_ROWS - 2);
    int ci = int(floor(c)), ri = int(floor(r));
    float cf = c - ci, rf = r - ri;
    o.zones = mix(mix(fan_node(nodes, k, ci, ri), fan_node(nodes, k, ci + 1, ri), cf), mix(fan_node(nodes, k, ci, ri + 1), fan_node(nodes, k, ci + 1, ri + 1), cf), rf);
    return o;
}
