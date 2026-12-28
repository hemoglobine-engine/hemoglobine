static const float FINEST_GROW = 0.8;

// The last three are x, y and z of the last frame.
struct Stand { float4 x, y, z; float f, size; uint part, tint; float4 more; float4 last_x, last_y, last_z; };

// 1 for an instance that takes edge bands. Bit 24 of the third number of `more` says so, above the colour of its own light. modules/rendering/model_renderer/instance_blocks.blood writes it.
[ForceInline] float edge_band_flag(Stand s) { return float((asuint(s.more.z) >> 24) & 1u); }

// A buffer of these and not of single words, because an index such as `first + 3` costs an addition for each read.
struct VertexWords { uint words[9]; };

[ForceInline] float share_of(float s, float f) { return 1 - smoothstep(FINEST_GROW * s, s, f); }

[ForceInline] float3 body_point(VertexWords d, float f) {
    float3 p = float3(asfloat(d.words[0]), asfloat(d.words[1]), asfloat(d.words[2]));
    float4 rise = float4(unpackHalf2x16ToFloat(d.words[5]), unpackHalf2x16ToFloat(d.words[6]));
    float4 sink = float4(unpackHalf2x16ToFloat(d.words[7]), unpackHalf2x16ToFloat(d.words[8]));
    if (rise.w > 0) p = lerp(p, rise.xyz, share_of(rise.w, f));
    if (sink.w > 0) p = lerp(sink.xyz, p, share_of(sink.w, f));
    return p;
}

[ForceInline] float3 stood(Stand s, float3 p) {
    float4 q = float4(p, 1);
    return float3(dot(s.x, q), dot(s.y, q), dot(s.z, q));
}

[ForceInline] float3 turned(Stand s, float3 n) {
    float3 x = float3(s.x.x, s.y.x, s.z.x), y = float3(s.x.y, s.y.y, s.z.y), z = float3(s.x.z, s.y.z, s.z.z);
    return normalize(cross(y, z) * n.x + cross(z, x) * n.y + cross(x, y) * n.z);
}
