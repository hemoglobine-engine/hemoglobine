static inline float gust_share(float turns) {
    float s = turns * 6.2831853;
    float g = 0.5 + 0.3 * sin(s) + 0.2 * sin(s * 2.37 + 1.3) + 0.15 * sin(s * 0.61 + 4.1);
    return smoothstep(0.0, 1.0, saturate((g - 0.6) / 0.45));
}

struct Drop { packed_float2 at; float kind; float share; packed_float2 way; float size; float shape; };
struct FallView { float4 size; float4 dry[4]; };
struct GustPiece { float4 a, b; };

static inline float4 drop_point(constant FallView& f, float2 p) { return float4(p.x * f.size.x - 1, 1 - p.y * f.size.y, 0, 1); }

static inline bool stays_dry(constant FallView& f, float2 p) {
    int n = int(f.size.w);
    if (n < 3) return false;
    for (int i = 0; i < n; i++) {
        int j = (i + 1) % n;
        float2 a = i & 1 ? f.dry[i >> 1].zw : f.dry[i >> 1].xy, b = j & 1 ? f.dry[j >> 1].zw : f.dry[j >> 1].xy, e = b - a, q = p - a;
        if (e.x * q.y - e.y * q.x < 0) return false;
    }
    return true;
}
