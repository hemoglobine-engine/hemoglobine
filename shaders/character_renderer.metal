constant uint CHARACTER_VERTEX = 5;
constant float3 CHARACTER_LOWEST = float3(-2, -1, -2);
constant float CHARACTER_STEPS = 16383.75;

struct CharacterPoint { float3 p, n; uint material; float tone; };

static inline float3 character_normal(uint bits) {
    float2 e = float2(bits & 0xffff, bits >> 16) / 32767 - 1;
    float3 n = float3(e, 1 - abs(e.x) - abs(e.y));
    float under = max(-n.z, 0.0);
    n.xy += select(float2(under), float2(-under), n.xy >= 0);
    return normalize(n);
}

static inline CharacterPoint character_point(const device uint* d, uint first, const device float4* bones) {
    float4 rest = float4(float3(d[0] & 0xffff, d[0] >> 16, d[1] & 0xffff) / CHARACTER_STEPS + CHARACTER_LOWEST, 1), x = 0, y = 0, z = 0;
    float4 share = unpack_unorm4x8_to_float(d[4]);
    for (uint k = 0; k < 4; k++) {
        if (share[k] <= 0) continue;
        const device float4* b = bones + first + 3 * ((d[3] >> (8 * k)) & 255);
        x += share[k] * b[0];
        y += share[k] * b[1];
        z += share[k] * b[2];
    }
    float3 n = character_normal(d[2]);
    CharacterPoint o;
    o.p = float3(dot(x, rest), dot(y, rest), dot(z, rest));
    o.n = float3(dot(x.xyz, n), dot(y.xyz, n), dot(z.xyz, n));
    o.material = (d[1] >> 16) & 255;
    o.tone = float(d[1] >> 24) / 128;
    return o;
}

struct CharacterV { float4 at [[position]]; float3 n; float3 tint; float gloss [[flat]]; };

vertex CharacterV character_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], CHARACTER_ARGS, CHARACTER_COLOR_ARGS) {
    uint2 row = rows[shown[k]];
    CharacterPoint c = character_point(verts + i * CHARACTER_VERTEX, row.x, bones);
    float4 color = unpack_unorm4x8_to_float(colors[row.y + c.material]);
    CharacterV o;
    o.at = to_clip(v, c.p);
    o.n = c.n;
    o.tint = saturate(color.rgb * (c.tone > 1 ? 1 - (c.tone - 1) * float3(0.08, 0.85, 0.75) : pow(float3(max(c.tone, 0.02)), float3(0.75, 1.1, 1.15))));
    o.gloss = color.a;
    return o;
}

struct CharacterCastV { float4 at [[position]]; };
vertex CharacterCastV character_cast_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], CHARACTER_ARGS) {
    CharacterCastV o;
    o.at = to_clip(v, character_point(verts + i * CHARACTER_VERTEX, rows[shown[k]].x, bones).p);
    return o;
}

struct CharacterSurface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };
fragment CharacterSurface character_fs(CharacterV in [[stage_in]]) {
    CharacterSurface o;
    // Negative normal alpha marks a character with zero leaf transmission (flat_renderer_surface).
    o.normal = float4(normalize(in.n), -1);
    o.tint = float4(in.tint, in.gloss);
    return o;
}

// The finished colour in one step, without the light pass. simple_path.slang holds the same light for the models: change both.
fragment float4 character_lit_fs(CharacterV in [[stage_in]], constant View& v [[buffer(0)]], CHARACTER_LIGHT_ARGS) {
    float glow = max(round(in.gloss * 255) - 128, 0.0) / 127;
    float3 color = to_linear(in.tint);
    color = saturate(color * (light.x + (1 - light.x) * saturate(dot(normalize(in.n), v.sun.xyz)) + glow));
    return float4(light.y > 0 ? color * light.y : to_srgb(color), 1);
}

struct CharacterScanV { float4 at [[position]]; float distance; float3 p; float3 n; uint scan [[flat]]; };

vertex CharacterScanV character_scan_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], CHARACTER_ARGS) {
    CharacterPoint c = character_point(verts + i * CHARACTER_VERTEX, rows[shown[k]].x, bones);
    CharacterScanV o;
    o.at = to_clip(v, c.p);
    o.distance = view_depth(v, c.p);
    o.p = c.p;
    o.n = c.n;
    o.scan = shown[k];
    return o;
}

// The scan of flat_renderer_scan.slang for the characters. It says why the farthest texel decides, and flat_renderer_outlines.slang has `covering_depth`: change both.
static inline bool scan_is_covered(constant View& v, float4 output_size, depth2d<float> scene_depth, float2 pixel, float distance) {
    float slope = (abs(dfdx(distance)) + abs(dfdy(distance))) * max(output_size.y * v.size.w, 1.0);
    float margin = min(1.5 * slope, 0.01 * distance) + 0.002 * distance;
    float covering = v.ortho_span > 0 ? 1 - (distance - margin - v.near_distance) / v.ortho_span : v.near_distance / (distance - margin);
    int2 texel = int2(max(pixel * output_size.zw * v.size.xy + v.jitter, 0.0)), last = int2(v.size.xy) - 1;
    float farthest = 1;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) farthest = min(farthest, scene_depth.read(uint2(clamp(texel + int2(x, y), 0, last))));
    return farthest > covering;
}

fragment uint character_scan_front_fs(CharacterScanV in [[stage_in]], constant View& v [[buffer(0)]], CHARACTER_SCAN_ARGS, depth2d<float> scene_depth [[texture(0)]]) {
    return scan_is_covered(v, output_size, scene_depth, in.at.xy, in.distance) ? 0 : scans[in.scan].owner;
}

fragment float4 character_scan_shape_fs(CharacterScanV in [[stage_in]], constant View& v [[buffer(0)]], CHARACTER_SCAN_ARGS, depth2d<float> scene_depth [[texture(0)]], texture2d<uint> fronts [[texture(1)]]) {
    ScanData scan = scans[in.scan];
    if (!scan_is_covered(v, output_size, scene_depth, in.at.xy, in.distance) || fronts.read(uint2(in.at.xy)).r == scan.owner) discard_fragment();
    float3 to_eye = v.ortho_span > 0 ? v.back.xyz : normalize(v.eye.xyz - in.p);
    return float4(abs(dot(normalize(in.n), to_eye)), scan.opacity, scan.density, 0);
}
