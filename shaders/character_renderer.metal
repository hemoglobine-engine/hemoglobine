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

// An imported character with named materials. `push_material` in modules/rendering/character_renderer/renderer.blood packs three numbers for each: the tint, the material and the optics as the targets of flat_renderer_surface.slang hold them.
struct CharacterMaterialV { float4 at [[position]]; float3 n; float4 tint [[flat]]; float4 material [[flat]]; float4 optics [[flat]]; };

vertex CharacterMaterialV character_material_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], CHARACTER_ARGS, CHARACTER_COLOR_ARGS) {
    uint2 row = rows[shown[k]];
    CharacterPoint c = character_point(verts + i * CHARACTER_VERTEX, row.x, bones);
    const device uint* own = colors + row.y + 3 * c.material;
    CharacterMaterialV o;
    o.at = to_clip(v, c.p);
    o.n = c.n;
    o.tint = unpack_unorm4x8_to_float(own[0]);
    o.material = unpack_unorm4x8_to_float(own[1]);
    o.optics = unpack_unorm4x8_to_float(own[2]);
    return o;
}

// The material has no flag for a motion, so the point has moved only because the camera has, as for every other character.
struct CharacterMaterialSurface { float4 normal [[color(0)]]; float4 tint [[color(1)]]; float4 material [[color(2)]]; float2 motion [[color(3)]]; float4 optics [[color(4)]]; };
fragment CharacterMaterialSurface character_material_fs(CharacterMaterialV in [[stage_in]]) {
    CharacterMaterialSurface o;
    o.normal = float4(normalize(in.n), -1);
    o.tint = in.tint;
    o.material = in.material;
    o.motion = 0;
    o.optics = in.optics;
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
