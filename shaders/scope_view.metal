static float lens_open(constant ScopeData& scope) { return 1.0 + 1.9 * pow(1.0 - scope.size.w, 1.6); }
static float2 lens_off(float2 at, constant ScopeData& scope) {
    float2 p = at - 0.5 * scope.size.xy;
    return float2(abs(p.x) - scope.lens.y * lens_open(scope), p.y);
}

static float lens_cross(float2 p, float reach, float px, constant ScopeData& scope) {
    float radius = scope.lens.x, near = max(abs(p.x), abs(p.y)), off = min(abs(p.x), abs(p.y));
    float post = smoothstep(scope.reticle_lines.x * radius - 2.0 * px, scope.reticle_lines.x * radius + 2.0 * px, near), w = mix(scope.reticle_lines.y * px, scope.reticle_lines.z * radius, post);
    float hair = saturate(0.5 * w + 0.5 - off) * step(near, reach);
    float apart = scope.reticle_dots.y * radius, k = round(near / apart);
    float dots = k >= 1.0 && k <= scope.reticle_dots.x ? saturate(scope.reticle_lines.w * radius + 0.5 - length(float2(near - apart * k, off))) : 0.0;
    return max(hair, dots) * smoothstep(0.75, 1.0, scope.size.w);
}

fragment float4 lens_fs(Full in [[stage_in]], constant ScopeData& scope [[buffer(0)]]) {
    float2 p = in.at.xy - 0.5 * scope.size.xy, q = lens_off(in.at.xy, scope);
    float radius = scope.lens.x, r = radius * lens_open(scope), px = scope.size.z;
    float left = length(q), d = left - r, soft = max(radius * 0.022, 3.0 * px);
    float shade = 0.34 * smoothstep(-0.34 * r, 0.0, d), black = smoothstep(-soft, soft * 0.6, d);
    float up = 0.5 - 0.5 * q.y / max(left, 1.0);
    float a1 = (d - soft * 2.4) / (soft * 1.3), a2 = (d - radius * 0.16) / (radius * 0.05), a3 = (d + soft * 0.75) / (soft * 0.42);
    float3 col = scope.tube_color.rgb + scope.sheen_color.rgb * exp(-a1 * a1) * (0.10 + 0.32 * up * up) + scope.sheen_color.rgb * exp(-a2 * a2) * 0.10 * up;
    float seam = exp(-a3 * a3) * 0.20, a = max(max(shade, black), seam);
    float3 c = mix(mix(float3(0), col, black), scope.rim_color.rgb, seam * (1.0 - black * 0.6));
    if (scope.lens.z > 0.5) {
        float hair = lens_cross(p, r, px, scope) * (1.0 - black);
        c = mix(c, scope.reticle_color.rgb, hair);
        a = max(a, hair * scope.reticle_dots.z);
    }
    if (scope.lens.w > 0.0) {
        float veil = scope.lens.w * (0.16 + 0.30 * saturate(0.5 - p.y / (2.0 * r))) * (1.0 - black);
        c = mix(c, scope.glare_color.rgb, veil / max(veil + a * (1.0 - veil), 1e-3));
        a = a + veil * (1.0 - a);
    }
    return float4(c, a * smoothstep(0.02, 0.30, scope.size.w));
}
