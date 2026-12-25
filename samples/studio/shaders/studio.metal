struct GroundHit { bool is_hit; float distance; float3 position; };

static inline GroundHit ground_hit(constant View& view, float2 pixel) {
    float3 direction = normalize(point_at(view, pixel, 1) - view.eye.xyz);
    GroundHit ground;
    ground.distance = -view.eye.y / direction.y;
    ground.is_hit = direction.y != 0 && ground.distance > 0 && ground.distance < 200;
    ground.position = view.eye.xyz + direction * ground.distance;
    return ground;
}

static inline float grid_line(float2 position, float2 meters_per_pixel, float spacing, float half_width) {
    float2 pixel_size = max(meters_per_pixel, 1e-6);
    float2 distance = abs(fract(position / spacing - 0.5) - 0.5) * spacing / pixel_size;
    float2 line = saturate(half_width + 0.5 - distance) * saturate(spacing / pixel_size / 6 - 0.5);
    return max(line.x, line.y);
}

static inline float grid_opacity(float3 position, float2 meters_per_pixel, float pixel_scale) {
    float meter_line = grid_line(position.xz, meters_per_pixel, 1, 0.75 * pixel_scale), quarter_line = grid_line(position.xz, meters_per_pixel, 0.25, 0.5 * pixel_scale);
    return max(meter_line * 0.42, quarter_line * 0.17) * smoothstep(9.0, 3.0, length(position.xz));
}

fragment float4 grid_fs(Full in [[stage_in]], constant View& view [[buffer(0)]], constant float4& settings [[buffer(1)]], depth2d<float> depth_texture [[texture(0)]]) {
    GroundHit ground = ground_hit(view, in.at.xy);
    float2 meters_per_pixel = fwidth(ground.position.xz);
    if (!ground.is_hit) discard_fragment();
    float depth = depth_texture.read(uint2(in.at.xy));
    if (depth > 0 && length(point_at(view, in.at.xy, depth) - view.eye.xyz) < ground.distance * 0.9985 - 0.003) discard_fragment();
    return float4(0.05, 0.07, 0.10, grid_opacity(ground.position, meters_per_pixel, settings.x));
}

fragment float4 preview_fs(Full in [[stage_in]], constant View& view [[buffer(0)]], constant float4& settings [[buffer(1)]], depth2d<float> depth_texture [[texture(0)]],
                           texture2d<float> normals [[texture(1)]], texture2d<float> colors [[texture(2)]]) {
    uint2 pixel = uint2(in.at.xy);
    GroundHit ground = ground_hit(view, in.at.xy);
    float grid = grid_opacity(ground.position, fwidth(ground.position.xz), settings.x);
    float depth = depth_texture.read(pixel);
    float3 background = mix(float3(0.60, 0.63, 0.67), float3(0.72, 0.75, 0.79), in.at.y * view.size.w);
    if (depth <= 0) return float4(mix(background, float3(0.05, 0.07, 0.10), ground.is_hit ? grid : 0.0), 1);
    float3 normal = normals.read(pixel).xyz;
    float light = 0.32 + 0.30 * (0.5 + 0.5 * normal.y) + 0.62 * saturate(dot(normal, normalize(view.back.xyz * 0.7 + view.up.xyz * 0.8 + view.right.xyz * 0.5)));
    return float4(to_srgb(to_linear(colors.read(pixel).rgb) * light), 1);
}
