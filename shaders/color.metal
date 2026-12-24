struct Look {
    float4 sun;
    float4 high;
    float4 low;
    float4 ground;
    float4 more;
};

constant int SKIES = 24;
struct Skies {
    float4 info;
    float4 rows[4 * SKIES];
};

struct SolidV { float4 at [[position]]; float3 n; float4 tint [[flat]]; };

static inline float3 placed(constant Stand& s, constant float4* bones, const device uint* d, thread float3& n) {
    float3 p = body_point(d, s.f);
    n = unpack_snorm4x8_to_float(d[3]).xyz;
    if (s.part > 0) {
        constant float4* b = bones + 3 * (s.part - 1 + (d[4] >> 24));
        float4 q = float4(p, 1);
        p = float3(dot(b[0], q), dot(b[1], q), dot(b[2], q));
        n = float3(dot(b[0].xyz, n), dot(b[1].xyz, n), dot(b[2].xyz, n));
    }
    n = turned(s, n);
    return stood(s, p);
}

vertex SolidV solid_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], const device uint* verts [[buffer(2)]],
                       constant Stand* stands [[buffer(3)]], const device uint* shown [[buffer(4)]], const device uint* tints [[buffer(5)]],
                       constant float4* bones [[buffer(6)]]) {
    constant Stand& s = stands[shown[k]];
    SolidV o;
    o.at = to_clip(v, placed(s, bones, verts + i * 9, o.n));
    float4 own = unpack_unorm4x8_to_float(tints[i]);
    o.tint = float4(own.rgb * unpack_unorm4x8_to_float(s.tint).rgb, own.a);
    return o;
}

struct CastV { float4 at [[position]]; };
vertex CastV solid_cast_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], const device uint* verts [[buffer(2)]],
                            constant Stand* stands [[buffer(3)]], const device uint* shown [[buffer(4)]], constant float4* bones [[buffer(6)]]) {
    float3 n;
    CastV o;
    o.at = to_clip(v, placed(stands[shown[k]], bones, verts + i * 9, n));
    return o;
}

struct Surface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };
fragment Surface solid_fs(SolidV in [[stage_in]]) {
    Surface o;
    o.normal = float4(normalize(in.n), 0);
    o.tint = in.tint;
    return o;
}

static inline float3 sky_to(constant View& v, constant Look& k, float3 d) {
    float up = saturate(d.y), near_sun = saturate(dot(d, v.sun.xyz));
    float3 c = mix(k.low.rgb, k.high.rgb, 1 - pow(1 - up, 2.6));
    c += k.sun.rgb * (0.05 * pow(near_sun, 10.0) + 0.12 * pow(near_sun, 160.0));
    return mix(c, k.low.rgb * k.ground.rgb * 2, smoothstep(0.0, 0.3, -d.y));
}

static inline float sky_read(depth2d<float> t, float2 at, float z) {
    constexpr sampler s(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float2 size = float2(t.get_width(), t.get_height()), p = at * size - 0.5, i = floor(p), f = p - i, u = 1 - f;
    float2 w0 = u * u * u / 6, w1 = (3 * f * f * f - 6 * f * f + 4) / 6, w3 = f * f * f / 6, g0 = w0 + w1, g1 = 1 - g0;
    float2 a = (i - 0.5 + w1 / g0) / size, b = (i + 1.5 + w3 / g1) / size;
    return g0.y * (g0.x * t.sample_compare(s, a, z) + g1.x * t.sample_compare(s, float2(b.x, a.y), z))
         + g1.y * (g0.x * t.sample_compare(s, float2(a.x, b.y), z) + g1.x * t.sample_compare(s, b, z));
}

struct Open { float3 light; float all; };
static inline Open sky_at(constant View& v, constant Look& k, constant Skies& skies, depth2d<float> map, float3 p, float3 n) {
    float2 cells = skies.info.zw;
    Open o = { 0, 0 };
    float count = 0;
    for (int i = 0; i < SKIES; i++) {
        constant float4* r = skies.rows + 4 * i;
        float3 way = r[3].xyz;
        float facing = dot(n, way), sure = smoothstep(0.02, 0.2, abs(facing));
        float4 q = float4(p + n * (skies.info.x * (facing > 0 ? 2.2 - 1.2 * facing : 2.2 * saturate(-n.y))), 1);
        float3 at = float3(dot(r[0], q), dot(r[1], q), dot(r[2], q));
        float2 rim = min(at.xy, 1 - at.xy);
        float open = 1, room = smoothstep(0.0, 0.08, min(rim.x, rim.y));
        if (room > 0) open = mix(1.0, sky_read(map, (float2(i % int(cells.x), i / int(cells.x)) + at.xy) / cells, at.z), room);
        o.all += open * sure;
        count += sure;
        o.light += open * sure * max(facing, 0.0) * mix(k.low.rgb, k.high.rgb, 1 - pow(1 - way.y, 2.6));
    }
    o.light *= 2.0 / SKIES;
    o.all /= count;
    return o;
}

fragment float4 sky_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant Look& k [[buffer(1)]], constant Skies& skies [[buffer(2)]],
                       depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], depth2d<float> sky_map [[texture(3)]]) {
    uint2 at = min(2 * uint2(in.at.xy), uint2(v.size.xy) - 1);
    float z = depth.read(at);
    if (z <= 0) return 0;
    Open o = sky_at(v, k, skies, sky_map, point_at(v, float2(at) + 0.5, z), normals.read(at).xyz);
    return float4(o.light, o.all);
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

static inline float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * (0.04 + 0.96 * pow(1 - lh, 5.0)) / max(4 * lh * lh, 0.2);
}

fragment float4 light_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant Look& k [[buffer(1)]],
                         depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], texture2d<float> tints [[texture(2)]],
                         texture2d<float> skylight [[texture(3)]], LIGHT_ARGS) {
    uint2 at = uint2(in.at.xy);
    float z = depth.read(at);
    if (z <= 0) {
        float3 d = normalize(point_at(v, in.at.xy, 1) - v.eye.xyz);
        float disc = smoothstep(0.99985, 0.99992, dot(d, v.sun.xyz));
        return float4(sky_to(v, k, d) + k.sun.rgb * 20 * disc, 1);
    }
    float3 p = point_at(v, in.at.xy, z), n = normals.read(at).xyz, ray = p - v.eye.xyz;
    float dist = length(ray);
    float3 to_eye = -ray / dist;
    float4 tint = tints.read(at);
    float kind = round(tint.a * 255), rough = kind < 128 ? 1 - kind / 127 : 1, glows = kind < 128 ? 0 : (kind - 128) / 127;
    float3 own = to_linear(tint.rgb);

    Open sky = sky_filled(v, skylight, depth, normals, in.at.xy, p, n, dist);
    float within = saturate(1 - 2.2 * sky.all), down = 0.5 - 0.5 * n.y;
    float3 day = k.sun.rgb * max(v.sun.y, 0.0) + mix(k.low.rgb, k.high.rgb, 0.6);
    float3 light = sky.light + k.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + k.more.x * day * (0.75 + 0.25 * n.y);
    float3 shine = 0;

    float facing = dot(n, v.sun.xyz);
    if (facing > 0) {
        Lit lit = sun_at(v, sun, SUN_TEX, p + n * (1.5 * sun.info.x * (1 - facing)), n, view_depth(v, p));
        float open = lit.common * lit.trees * smoothstep(0.0, 0.08, facing);
        light += k.sun.rgb * facing * open;
        shine += k.sun.rgb * facing * open * gloss(n, to_eye, v.sun.xyz, rough);
    }
    for (int i = 0; i < int(lamps.info.x); i++) {
        constant Lamp& a = lamps.all[i];
        float3 r = p - a.at.xyz;
        float far = length(r);
        if (far >= a.at.w) continue;
        float3 to_lamp = -r / max(far, 1e-4), c = a.color.rgb * lamps.info.y * lamp_falls(a, r, far);
        float on = saturate(dot(n, to_lamp));
        light += c * within * 0.10 * (0.6 + 0.4 * dot(n, to_lamp)) / (far * far + 2);
        if (on <= 0) continue;
        if (a.more.y >= 0) on *= lamp_open(lamps, a, lamp_map, r + n * (0.012 + 0.008 * far + 0.06 * sqrt(1 - on * on)));
        c *= on / (far * far + 0.15);
        light += c;
        shine += c * gloss(n, to_eye, to_lamp, rough);
    }
    float edge = pow(1 - saturate(dot(n, to_eye)), 5.0) * (1 - rough) * (1 - rough);
    shine += sky_to(v, k, reflect(-to_eye, n)) * sky.all * (0.04 * (1 - rough) + 0.6 * edge);

    float3 c = own * light + shine + own * glows * k.more.z;
    float lost = 1 - exp(-dist * k.more.w);
    return float4(mix(c, sky_to(v, k, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))), lost), 1);
}

static inline float3 fits(float3 c) {
    float low = min(c.r, min(c.g, c.b));
    c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
    float top = max(c.r, max(c.g, c.b));
    if (top < 0.76) return c;
    float all = 1 - 0.24 * 0.24 / (top + 0.24 - 0.76);
    c *= all / top;
    return mix(c, float3(all), 1 - 1 / (0.15 * (top - all) + 1));
}

fragment float4 halo_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], texture2d<float> light [[texture(0)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float2 at = in.at.xy * 4 * v.size.zw;
    float3 halo = 0;
    float high = log2(v.size.y / 1600);
    for (int l = 0; l < 4; l++) {
        float level = 3 + l + high;
        float2 step = exp2(level) * v.size.zw;
        float3 sum = 0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
            sum += light.sample(s, at + float2(x, y) * step, level).rgb * (2 - abs(x)) * (2 - abs(y));
        halo += min(sum / 16, 8.0) / 4;
    }
    return float4(halo, 1);
}

fragment float4 show_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], constant Look& k [[buffer(1)]], texture2d<float> light [[texture(0)]],
                        texture2d<float> halos [[texture(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float3 c = light.read(uint2(in.at.xy)).rgb, halo = halos.sample(s, in.at.xy * v.size.zw).rgb;
    c = to_srgb(fits(mix(c, halo, k.ground.w) * k.more.y));
    return float4(c + (hash21(in.at.xy) - 0.5) / 255, 1);
}
