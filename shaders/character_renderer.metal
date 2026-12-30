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
