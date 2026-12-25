struct Land {
    float4 grid;
    float4 pts[16];
    float4 fade[8];
    float4 box[8];
    float4 far;
    float4 far_at;
    float4 cut_box;
    float4 cuts;
    float4 cut[96];
    uint4 cut_near[64];
};

struct LandTex {
    texture2d<float> h;
    texture2d<float> cliff;
    texture2d<float> floors;
    texture2d<float> far;
};

constant uint NEAR_CLIFF = 1, NEAR_FLOOR = 2;
constant float CLIFF_HALF = 1.0, CLIFF_SOFT = 3.0;
constant float LAND_NEAR = 200.0;

struct Rise { float h; float2 g; float2 lit; bool sharp; };

static inline float cat1(float a, float b, float c, float d, float t) {
    return b + 0.5 * t * (c - a + t * (2.0 * a - 5.0 * b + 4.0 * c - d + t * (3.0 * (b - c) + d - a)));
}
static inline float4 cat4(float4 a, float4 b, float4 c, float4 d, float t) {
    return b + 0.5 * t * (c - a + t * (2.0 * a - 5.0 * b + 4.0 * c - d + t * (3.0 * (b - c) + d - a)));
}
template <typename T> static inline T cat_slope(T a, T b, T c, T d, float t) {
    return 0.5 * (c - a + 2.0 * t * (2.0 * a - 5.0 * b + 4.0 * c - d) + 3.0 * t * t * (3.0 * (b - c) + d - a));
}
template <typename T> static inline T held_top(T a, T b, T c, T d) { return max(b, c) + 0.5 * max(T(0), min(b - a, c - d)); }
template <typename T> static inline T held_low(T a, T b, T c, T d) { return min(b, c) - 0.5 * max(T(0), min(a - b, d - c)); }

static inline float4x4 land_16(texture2d<float> t, int2 i, int s, int2 size) {
    if (s == 1 && all(i > 0) && all(i + 2 < size)) {
        constexpr sampler n(filter::nearest, address::clamp_to_edge);
        float2 px = 1.0 / float2(t.get_width(), t.get_height()), uv = float2(i) * px;
        float4 a = t.gather(n, uv), b = t.gather(n, uv + float2(2, 0) * px);
        float4 c = t.gather(n, uv + float2(0, 2) * px), d = t.gather(n, uv + 2 * px);
        return float4x4(float4(a.w, a.x, c.w, c.x), float4(a.z, a.y, c.z, c.y), float4(b.w, b.x, d.w, d.x), float4(b.z, b.y, d.z, d.y));
    }
    bool levels = t.get_num_mip_levels() > 1;
    uint level = levels ? ctz(uint(s)) : 0;
    int k = levels ? 1 : s;
    int2 last = levels ? (size + s - 2) / s : size - 1;
    uint4 x = uint4(clamp((i.x + int4(-1, 0, 1, 2)) * k, 0, last.x)), y = uint4(clamp((i.y + int4(-1, 0, 1, 2)) * k, 0, last.y));
    #define COLUMN(c) float4(t.read(uint2(c, y.x), level).r, t.read(uint2(c, y.y), level).r, t.read(uint2(c, y.z), level).r, t.read(uint2(c, y.w), level).r)
    return float4x4(COLUMN(x.x), COLUMN(x.y), COLUMN(x.z), COLUMN(x.w));
    #undef COLUMN
}

static inline Rise land_held(float4x4 m, float2 f, bool soft) {
    float4 r = cat4(m[0], m[1], m[2], m[3], f.x);
    float4 lo = held_low(m[0], m[1], m[2], m[3]), hi = held_top(m[0], m[1], m[2], m[3]);
    float4 v = clamp(r, lo, hi);
    float4 d = cat_slope(m[0], m[1], m[2], m[3], f.x) * step(lo, r) * step(r, hi);
    Rise o;
    o.h = cat1(v.x, v.y, v.z, v.w, f.y);
    float low = held_low(v.x, v.y, v.z, v.w), top = held_top(v.x, v.y, v.z, v.w);
    if (o.h < low) {
        o.h = low;
        o.g = float2(v.y < v.z ? d.y : d.z, 0);
    } else if (o.h > top) {
        o.h = top;
        o.g = float2(v.y > v.z ? d.y : d.z, 0);
    } else {
        o.g = float2(cat1(d.x, d.y, d.z, d.w, f.y), cat_slope(v.x, v.y, v.z, v.w, f.y));
    }
    o.lit = o.g;
    if (soft) {
        float2 u = 1.0 - f;
        float4 bx = float4(u.x * u.x * u.x, 3 * f.x * f.x * f.x - 6 * f.x * f.x + 4, 3 * u.x * u.x * u.x - 6 * u.x * u.x + 4, f.x * f.x * f.x) / 6;
        float4 by = float4(u.y * u.y * u.y, 3 * f.y * f.y * f.y - 6 * f.y * f.y + 4, 3 * u.y * u.y * u.y - 6 * u.y * u.y + 4, f.y * f.y * f.y) / 6;
        float4 dx = float4(-u.x * u.x, 3 * f.x * f.x - 4 * f.x, -(3 * u.x * u.x - 4 * u.x), f.x * f.x) * 0.5;
        float4 dy = float4(-u.y * u.y, 3 * f.y * f.y - 4 * f.y, -(3 * u.y * u.y - 4 * u.y), f.y * f.y) * 0.5;
        o.lit = float2(dot(by, dx.x * m[0] + dx.y * m[1] + dx.z * m[2] + dx.w * m[3]), dot(dy, bx.x * m[0] + bx.y * m[1] + bx.z * m[2] + bx.w * m[3]));
    }
    return o;
}

static inline float floor_share(constant Land& l, float2 p) {
    float w = 0;
    for (int f = 0; f < int(l.grid.w); f++) {
        if (any(p < l.box[f].xy) || any(p > l.box[f].zw)) continue;
        float2 c[4] = { l.pts[f * 2].xy, l.pts[f * 2].zw, l.pts[f * 2 + 1].xy, l.pts[f * 2 + 1].zw };
        bool in = true;
        for (int k = 0; k < 4; k++) {
            float2 e = c[(k + 1) & 3] - c[k];
            if (e.x * (p.y - c[k].y) - e.y * (p.x - c[k].x) < 0) in = false;
        }
        if (!in) continue;
        float2 e = l.fade[f].zw - l.fade[f].xy;
        float e2 = dot(e, e), t = e2 > 0 ? saturate(dot(p - l.fade[f].xy, e) / e2) : 0;
        w = max(w, 1 - t * t * (3 - 2 * t));
    }
    return w;
}

static inline Rise land_at(constant Land& l, LandTex t, float2 p, int s, bool soft) {
    int2 size = int2(l.grid.xy);
    float st = l.grid.z * s;
    float2 g = clamp(p / st, float2(0), float2(size - 1) / s - 0.001), fl = floor(g);
    int2 i = int2(fl);
    float4x4 m = land_16(t.h, i, s, size);
    uint near = as_type<uint>(m[1][1]);
    Rise o = land_held(m, g - fl, soft);
    o.g /= st;
    o.lit /= st;
    o.sharp = false;
    if (near & NEAR_CLIFF) {
        float2 g1 = clamp(p / l.grid.z, float2(0), float2(size) - 1.001);
        uint2 c = uint2(g1);
        float2 c00 = t.cliff.read(c).rg, c10 = t.cliff.read(c + uint2(1, 0)).rg, c01 = t.cliff.read(c + uint2(0, 1)).rg, c11 = t.cliff.read(c + 1).rg;
        if (min(c00.x, min3(c10.x, c01.x, c11.x)) > 0) {
            float2 f = g1 - float2(c), q = mix(mix(c00, c10, f.x), mix(c01, c11, f.x), f.y);
            float a = saturate(0.5 + 0.5 * q.y / CLIFF_HALF), b = saturate(0.5 + 0.5 * q.y / CLIFF_SOFT);
            float along = 3 * a * (1 - a) / CLIFF_HALF - 3 * b * (1 - b) / CLIFF_SOFT;
            float2 slope = q.x * along * float2(mix(c10.y - c00.y, c11.y - c01.y, f.y), mix(c01.y - c00.y, c11.y - c10.y, f.x)) / l.grid.z;
            o.sharp = true;
            o.h += q.x * (a * a * (3 - 2 * a) - b * b * (3 - 2 * b));
            o.g += slope;
            o.lit += slope;
        }
    }
    float w = near & NEAR_FLOOR ? floor_share(l, p) : 0;
    if (w > 0) {
        Rise f = land_held(land_16(t.floors, i, s, size), g - fl, false);
        o.h = mix(o.h, f.h, w);
        o.g = mix(o.g, f.g / st, w);
        o.lit = mix(o.lit, f.g / st, w);
    }
    return o;
}

__attribute__((noinline)) static Rise land_at_call(constant Land& l, LandTex t, float2 p, int s) { return land_at(l, t, p, s, false); }

static inline float land_rough(constant Land& l, LandTex t, float2 p, int s) {
    bool far = l.far.x > 0 && (any(p < 0) || any(p > l.far_at.zw));
    float st = far ? l.far.z : l.grid.z;
    int k = far ? max(1, s / 4) : s;
    float2 size = far ? l.far.xy : l.grid.xy, g = clamp((far ? p - l.far_at.xy : p) / st, float2(0), size - 1.001) / k, f = fract(g);
    uint2 i = uint2(g);
    uint level = ctz(uint(k));
    #define AT(x, y) (far ? t.far.read(i + uint2(x, y), level).r : t.h.read(i + uint2(x, y), level).r)
    return mix(mix(AT(0, 0), AT(1, 0), f.x), mix(AT(0, 1), AT(1, 1), f.x), f.y);
    #undef AT
}

static inline int land_stride(float d, thread float& blend) {
    float reach = LAND_NEAR;
    int s = 1;
    while (d >= reach && s < 64) { reach *= 2; s *= 2; }
    blend = s < 64 ? smoothstep(0.94 * reach, reach, d) : 0;
    return s;
}

__attribute__((noinline)) static Rise land_far(constant Land& l, LandTex t, float2 eye, float2 p, bool soft) {
    float b;
    int s = land_stride(distance(eye, p), b);
    int2 size = int2(l.far.xy);
    float2 g = clamp((p - l.far_at.xy) / l.far.z, float2(0), float2(size) - 1.001);
    int k = max(1, s / 4);
    Rise o = land_held(land_16(t.far, int2(floor(g / k)), k, size), fract(g / k), soft && k == 1);
    o.g /= l.far.z * k;
    o.lit /= l.far.z * k;
    o.sharp = false;
    if (b > 0 && s >= 4) {
        k *= 2;
        Rise q = land_held(land_16(t.far, int2(floor(g / k)), k, size), fract(g / k), false);
        o.h = mix(o.h, q.h, b);
        o.g = mix(o.g, q.g / (l.far.z * k), b);
        o.lit = mix(o.lit, q.g / (l.far.z * k), b);
    }
    float2 e = clamp(p, float2(0), l.far_at.zw), off = p - e;
    float d = length(off);
    if (d >= l.far.w || d <= 0) return o;
    Rise at = land_at_call(l, t, e, s);
    float2 c = clamp((e - l.far_at.xy) / l.far.z, float2(0), float2(size) - 1.001);
    Rise from = land_held(land_16(t.far, int2(floor(c)), 1, size), fract(c), false);
    float u = d / l.far.w, w = 1 - u * u * (3 - 2 * u), more = at.h - from.h;
    float2 slope = (at.g - from.g / l.far.z) * w * float2(off.x == 0, off.y == 0) + off * (more * -6 * u * (1 - u) / (l.far.w * d));
    o.h += more * w;
    o.g += slope;
    o.lit += slope;
    return o;
}

constant float RAMP_M = 2.2, RAMP_SOFT_M = 0.5;
static inline float ramp_up(float at) {
    float s = clamp(at + RAMP_SOFT_M, 0.0, 2 * RAMP_SOFT_M);
    return min((s * s / (4 * RAMP_SOFT_M) + max(at - RAMP_SOFT_M, 0.0)) / RAMP_M, 1.0);
}
static inline float land_cut(constant Land& l, float2 p) {
    if (any(p < l.cut_box.xy) || any(p > l.cut_box.zw)) return 0;
    float cut = 0, open = 0, edge = 1e9, stands = 0;
    uint2 at = min(uint2((p - l.cut_box.xy) * l.cuts.yz), uint2(15));
    for (uint near = l.cut_near[at.y * 4 + at.x / 4][at.x % 4]; near != 0; near &= near - 1) {
        uint i = ctz(near);
        float4 q = l.cut[i * 3], m = l.cut[i * 3 + 1], n = l.cut[i * 3 + 2];
        float2 e = q.zw - q.xy;
        float len = length(e);
        e /= len;
        float along = dot(p - q.xy, e), t = clamp(along, 0.0, len), g = m.y + t;
        bool first = n.y > 0.5, last = n.z > 0.5;
        bool before = first && m.y <= 0 && along < 0, after = last && m.y + len >= m.z - 1e-3 && along > len;
        if (before || after) g = m.y + along;
        if (g < -RAMP_SOFT_M || g > m.z + RAMP_SOFT_M) continue;
        float off = (before || after ? abs(dot(p - q.xy, float2(-e.y, e.x))) : distance(p, q.xy + e * t)) - m.x;
        float up = min(first ? ramp_up(g) : 1.0, last ? ramp_up(m.z - g) : 1.0);
        float hole = 1 - smoothstep(-0.12, 0.1, off);
        cut = max(cut, hole * (m.w + n.x * saturate((g - 0.1) / 1.2)) * up);
        open = max(open, hole);
        if (off < edge) { edge = off; stands = up * up * (3 - 2 * up); }
    }
    return edge >= 1e9 ? 0 : 0.28 * stands * (1 - open) * (1 - smoothstep(0.5, 1.7, edge)) - cut;
}
static inline float2 land_cut_slope(constant Land& l, float2 p) {
    if (any(p < l.cut_box.xy) || any(p > l.cut_box.zw)) return float2(0);
    const float e = 0.04;
    return float2(land_cut(l, p + float2(e, 0)) - land_cut(l, p - float2(e, 0)), land_cut(l, p + float2(0, e)) - land_cut(l, p - float2(0, e))) / (2 * e);
}

static inline float land_out(constant Land& l, float2 p) { return distance(p, clamp(p, float2(0), l.far_at.zw)); }
static inline float land_drop(constant Land& l, float out) { return out * out / l.cuts.w; }

static inline Rise land(constant Land& l, LandTex t, float2 eye, float2 p, bool soft) {
    if (l.far.x > 0 && (any(p < 0) || any(p > l.far_at.zw))) return land_far(l, t, eye, p, soft);
    float b;
    int s = land_stride(distance(eye, p), b);
    Rise o = land_at(l, t, p, s, soft && s == 1);
    if (b > 0) {
        Rise q = land_at_call(l, t, p, s * 2);
        o.h = mix(o.h, q.h, b);
        o.g = mix(o.g, q.g, b);
        o.lit = mix(o.lit, q.lit, b);
    }
    if (l.cuts.x > 0 && all(p >= l.cut_box.xy) && all(p <= l.cut_box.zw)) {
        float2 slope = land_cut_slope(l, p);
        o.h += land_cut(l, p);
        o.g += slope;
        o.lit += slope;
    }
    return o;
}

#define LAND_ARGS constant Land& land_data [[buffer(10)]], texture2d<float> land_h [[texture(10)]], texture2d<float> land_c [[texture(11)]], texture2d<float> land_f [[texture(12)]], texture2d<float> land_p [[texture(18)]]
#define LAND_TEX (LandTex{ land_h, land_c, land_f, land_p })

struct LandPatch { float2 at; float cell; float reach; };
struct LandPoint { float3 at; float2 plan; };

static inline LandPoint land_patch(constant View& v, constant Land& l, LandTex t, constant LandPatch& p, uint i) {
    float2 g = float2(i % 33, i / 33), low = l.far.x > 0 ? l.far_at.xy : float2(0);
    float2 top = l.far.x > 0 ? low + (l.far.xy - 1) * l.far.z : l.far_at.zw;
    float2 whole = round(p.at / p.cell) + g;
    float2 at = clamp(whole * p.cell, low, top);
    float y = land(l, t, v.eye.xz, at, false).h;
    float k = saturate((distance(v.eye.xyz, float3(at.x, y, at.y)) / p.reach - 0.75) / 0.2);
    if (k > 0) {
        at = clamp((whole - fmod(g, 2.0) * k) * p.cell, low, top);
        y = land(l, t, v.eye.xz, at, false).h;
    }
    return LandPoint{ float3(at.x, y - 0.15 * p.cell * (1 + k), at.y), at };
}

static inline bool in_hole(constant float4* holes, float n, float2 p) {
    for (int k = 0; k < int(n); k++) if (all(p >= holes[k].xy) && all(p <= holes[k].zw)) return true;
    return false;
}
