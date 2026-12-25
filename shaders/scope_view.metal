struct LensView {
    float4 size;
    float4 lens;
    float4 tube, sheen, seam, hair, glare;
    float4 cross;
    float4 dots;
};

static float lens_open(constant LensView& s) { return 1.0 + 1.9 * pow(1.0 - s.size.w, 1.6); }
static float2 lens_off(float2 at, constant LensView& s) {
    float2 p = at - 0.5 * s.size.xy;
    return float2(abs(p.x) - s.lens.y * lens_open(s), p.y);
}

static float lens_cross(float2 p, float reach, float px, constant LensView& s) {
    float radius = s.lens.x, near = max(abs(p.x), abs(p.y)), off = min(abs(p.x), abs(p.y));
    float post = smoothstep(s.cross.x * radius - 2.0 * px, s.cross.x * radius + 2.0 * px, near), w = mix(s.cross.y * px, s.cross.z * radius, post);
    float hair = saturate(0.5 * w + 0.5 - off) * step(near, reach);
    float apart = s.dots.y * radius, k = round(near / apart);
    float dots = k >= 1.0 && k <= s.dots.x ? saturate(s.cross.w * radius + 0.5 - length(float2(near - apart * k, off))) : 0.0;
    return max(hair, dots) * smoothstep(0.75, 1.0, s.size.w);
}

fragment float4 lens_fs(Full in [[stage_in]], constant LensView& s [[buffer(0)]]) {
    float2 p = in.at.xy - 0.5 * s.size.xy, q = lens_off(in.at.xy, s);
    float radius = s.lens.x, r = radius * lens_open(s), px = s.size.z;
    float left = length(q), d = left - r, soft = max(radius * 0.022, 3.0 * px);
    float shade = 0.34 * smoothstep(-0.34 * r, 0.0, d), black = smoothstep(-soft, soft * 0.6, d);
    float up = 0.5 - 0.5 * q.y / max(left, 1.0);
    float a1 = (d - soft * 2.4) / (soft * 1.3), a2 = (d - radius * 0.16) / (radius * 0.05), a3 = (d + soft * 0.75) / (soft * 0.42);
    float3 col = s.tube.rgb + s.sheen.rgb * exp(-a1 * a1) * (0.10 + 0.32 * up * up) + s.sheen.rgb * exp(-a2 * a2) * 0.10 * up;
    float seam = exp(-a3 * a3) * 0.20, a = max(max(shade, black), seam);
    float3 c = mix(mix(float3(0), col, black), s.seam.rgb, seam * (1.0 - black * 0.6));
    if (s.lens.z > 0.5) {
        float hair = lens_cross(p, r, px, s) * (1.0 - black);
        c = mix(c, s.hair.rgb, hair);
        a = max(a, hair * s.dots.z);
    }
    if (s.lens.w > 0.0) {
        float veil = s.lens.w * (0.16 + 0.30 * saturate(0.5 - p.y / (2.0 * r))) * (1.0 - black);
        c = mix(c, s.glare.rgb, veil / max(veil + a * (1.0 - veil), 1e-3));
        a = a + veil * (1.0 - a);
    }
    return float4(c, a * smoothstep(0.02, 0.30, s.size.w));
}
