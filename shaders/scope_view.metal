static float lens_radius_scale(constant ScopeData& scope) { return 1.0 + 1.9 * pow(1.0 - scope.size.w, 1.6); }
static float2 lens_offset(float2 pixel, constant ScopeData& scope) {
    float2 from_center = pixel - 0.5 * scope.size.xy;
    return float2(abs(from_center.x) - scope.lens.y * lens_radius_scale(scope), from_center.y);
}

static float reticle_coverage(float2 from_center, float reach, float pixel_size, constant ScopeData& scope) {
    float radius = scope.lens.x, along = max(abs(from_center.x), abs(from_center.y)), across = min(abs(from_center.x), abs(from_center.y));
    float post_share = smoothstep(scope.reticle_lines.x * radius - 2.0 * pixel_size, scope.reticle_lines.x * radius + 2.0 * pixel_size, along), line_width = mix(scope.reticle_lines.y * pixel_size, scope.reticle_lines.z * radius, post_share);
    float hair_coverage = saturate(0.5 * line_width + 0.5 - across) * step(along, reach);
    float dot_spacing = scope.reticle_dots.y * radius, dot_index = round(along / dot_spacing);
    float dot_coverage = dot_index >= 1.0 && dot_index <= scope.reticle_dots.x ? saturate(scope.reticle_lines.w * radius + 0.5 - length(float2(along - dot_spacing * dot_index, across))) : 0.0;
    return max(hair_coverage, dot_coverage) * smoothstep(0.75, 1.0, scope.size.w);
}

fragment float4 lens_fs(Full in [[stage_in]], constant ScopeData& scope [[buffer(0)]]) {
    float2 from_center = in.at.xy - 0.5 * scope.size.xy, from_lens = lens_offset(in.at.xy, scope);
    float radius = scope.lens.x, lens_radius = radius * lens_radius_scale(scope), pixel_size = scope.size.z;
    float lens_distance = length(from_lens), edge_distance = lens_distance - lens_radius, softness = max(radius * 0.022, 3.0 * pixel_size);
    float shade = 0.34 * smoothstep(-0.34 * lens_radius, 0.0, edge_distance), black = smoothstep(-softness, softness * 0.6, edge_distance);
    float upper_share = 0.5 - 0.5 * from_lens.y / max(lens_distance, 1.0);
    float inner_band = (edge_distance - softness * 2.4) / (softness * 1.3), outer_band = (edge_distance - radius * 0.16) / (radius * 0.05), seam_band = (edge_distance + softness * 0.75) / (softness * 0.42);
    float3 tube_color = scope.tube_color.rgb + scope.sheen_color.rgb * exp(-inner_band * inner_band) * (0.10 + 0.32 * upper_share * upper_share) + scope.sheen_color.rgb * exp(-outer_band * outer_band) * 0.10 * upper_share;
    float seam = exp(-seam_band * seam_band) * 0.20, alpha = max(max(shade, black), seam);
    float3 color = mix(mix(float3(0), tube_color, black), scope.rim_color.rgb, seam * (1.0 - black * 0.6));
    if (scope.lens.z > 0.5) {
        float reticle = reticle_coverage(from_center, lens_radius, pixel_size, scope) * (1.0 - black);
        color = mix(color, scope.reticle_color.rgb, reticle);
        alpha = max(alpha, reticle * scope.reticle_dots.z);
    }
    if (scope.lens.w > 0.0) {
        float glare = scope.lens.w * (0.16 + 0.30 * saturate(0.5 - from_center.y / (2.0 * lens_radius))) * (1.0 - black);
        color = mix(color, scope.glare_color.rgb, glare / max(glare + alpha * (1.0 - glare), 1e-3));
        alpha = alpha + glare * (1.0 - alpha);
    }
    return float4(color, alpha * smoothstep(0.02, 0.30, scope.size.w));
}
