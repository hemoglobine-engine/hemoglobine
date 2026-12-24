struct Sky {
    float4 sun;
    float4 high;
    float4 low;
    float4 ground;
};

struct Open { float3 light; float all; };

static inline float3 sky_to(constant View& v, constant Sky& k, float3 d) {
    float up = saturate(d.y), near_sun = saturate(dot(d, v.sun.xyz));
    float3 c = mix(k.low.rgb, k.high.rgb, 1 - pow(1 - up, 2.6));
    c += k.sun.rgb * (0.05 * pow(near_sun, 10.0) + 0.12 * pow(near_sun, 160.0));
    return mix(c, k.low.rgb * k.ground.rgb * 2, smoothstep(0.0, 0.3, -d.y));
}

static inline Open sky_filled(constant View& v, texture2d<float> skylight, depth2d<float> depth, texture2d<float> normals, float2 frag, float3 p, float3 n, float far) {
    float2 at = (frag - 0.5) / 2, low = floor(at), part = at - low;
    uint2 top = uint2(skylight.get_width(), skylight.get_height()) - 1;
    float4 sum = 0;
    float all = 0;
    for (int i = 0; i < 4; i++) {
        float2 o = float2(i & 1, i >> 1);
        uint2 half_at = min(uint2(low + o), top), full = min(2 * half_at, uint2(v.size.xy) - 1);
        float z = depth.read(full);
        if (z <= 0) continue;
        float off = abs(dot(point_at(v, float2(full) + 0.5, z) - p, n)) / (0.01 * far);
        float same = saturate(dot(normals.read(full).xyz, n));
        float2 near = mix(1 - part, part, o);
        float w = (near.x * near.y + 0.001) * (exp(-off * off) * same * same * same * same + 1e-4);
        sum += w * skylight.read(half_at);
        all += w;
    }
    sum /= max(all, 1e-9);
    return { sum.rgb, sum.a };
}
