static inline float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * (0.04 + 0.96 * pow(1 - lh, 5.0)) / max(4 * lh * lh, 0.2);
}

fragment float4 light_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS,
                         depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], texture2d<float> tints [[texture(2)]],
                         texture2d<float> skylight [[texture(3)]], SUN_ARGS, LAMP_ARGS) {
    uint2 at = uint2(in.at.xy);
    float z = depth.read(at);
    if (z <= 0) {
        float3 d = normalize(point_at(v, in.at.xy, 1) - v.eye.xyz);
        float disc = smoothstep(0.99985, 0.99992, dot(d, v.sun.xyz));
        return float4(sky_to(v, sky_colors, d) + sky_colors.sun.rgb * 20 * disc, 1);
    }
    float3 p = point_at(v, in.at.xy, z), n = normals.read(at).xyz, ray = p - v.eye.xyz;
    float dist = length(ray);
    float3 to_eye = -ray / dist;
    float4 tint = tints.read(at);
    float kind = round(tint.a * 255), rough = kind < 128 ? 1 - kind / 127 : 1, glows = kind < 128 ? 0 : (kind - 128) / 127;
    float3 own = to_linear(tint.rgb);

    Open sky = sky_filled(v, skylight, depth, normals, in.at.xy, p, n, dist);
    float within = saturate(1 - 2.2 * sky.all), down = 0.5 - 0.5 * n.y;
    float3 day = sky_colors.sun.rgb * max(v.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float3 light = sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * n.y);
    float3 shine = 0;

    float facing = dot(n, v.sun.xyz);
    if (facing > 0) {
        Lit lit = sun_at(v, sun, SUN_TEX, p + n * (1.5 * sun.static_texel * (1 - facing)), n, view_depth(v, p));
        float open = lit.common * lit.trees * smoothstep(0.0, 0.08, facing);
        light += sky_colors.sun.rgb * facing * open;
        shine += sky_colors.sun.rgb * facing * open * gloss(n, to_eye, v.sun.xyz, rough);
    }
    for (int i = 0; i < int(lamps.count); i++) {
        constant LightData& lamp = lamps.all[i];
        float3 r = p - lamp.position_range.xyz;
        float far = length(r);
        if (far >= lamp.position_range.w) continue;
        float3 to_lamp = -r / max(far, 1e-4), c = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, r, far);
        float on = saturate(dot(n, to_lamp));
        light += c * within * 0.10 * (0.6 + 0.4 * dot(n, to_lamp)) / (far * far + 2);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamps, lamp, lamp_map, r + n * (0.012 + 0.008 * far + 0.06 * sqrt(1 - on * on)));
        c *= on / (far * far + 0.15);
        light += c;
        shine += c * gloss(n, to_eye, to_lamp, rough);
    }
    float edge = pow(1 - saturate(dot(n, to_eye)), 5.0) * (1 - rough) * (1 - rough);
    shine += sky_to(v, sky_colors, reflect(-to_eye, n)) * sky.all * (0.04 * (1 - rough) + 0.6 * edge);

    float3 c = own * light + shine + own * glows * settings.glow_strength;
    float lost = 1 - exp(-dist * settings.mist_density);
    return float4(mix(c, sky_to(v, sky_colors, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))), lost), 1);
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

static inline float3 grown(texture2d<float> t, float2 uv) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 size = float2(t.get_width(), t.get_height()), p = uv * size - 0.5, i = floor(p) + 0.5, f = p + 0.5 - i;
    float2 w0 = f * (-0.5 + f * (1 - 0.5 * f)), w1 = 1 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
    float2 w12 = w1 + w2, a = (i - 1) / size, b = (i + w2 / w12) / size, c = (i + 2) / size;
    float3 sum = t.sample(s, float2(b.x, a.y)).rgb * w12.x * w0.y + t.sample(s, float2(a.x, b.y)).rgb * w0.x * w12.y + t.sample(s, b).rgb * w12.x * w12.y
               + t.sample(s, float2(c.x, b.y)).rgb * w3.x * w12.y + t.sample(s, float2(b.x, c.y)).rgb * w12.x * w3.y;
    return max(sum / (w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y), 0.0);
}

fragment float4 show_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], SETTINGS_ARGS, OUTPUT_ARGS,
                        texture2d<float> light [[texture(0)]], texture2d<float> halos [[texture(1)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = in.at.xy * out.zw;
    float3 c = all(out.xy == v.size.xy) ? light.read(uint2(in.at.xy)).rgb : grown(light, uv);
    c = to_srgb(fits(mix(c, halos.sample(s, uv).rgb, settings.halo_strength) * settings.exposure));
    return float4(c + (hash21(in.at.xy) - 0.5) / 255, 1);
}
