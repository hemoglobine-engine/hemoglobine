struct PortraitVertex { float4 position_tone; float4 normal_layer; float4 bone_weights; };

struct PortraitFragment { float4 position [[position]]; float3 normal; float3 color [[flat]]; float tone; };

vertex PortraitFragment figure_vs(uint vertex_id [[vertex_id]], constant View& view [[buffer(0)]], constant PortraitVertex* vertices [[buffer(1)]], constant float4* bones [[buffer(2)]], constant PortraitData& data [[buffer(3)]]) {
    constant PortraitVertex& point = vertices[vertex_id];
    Skinned skin = skinned(point.position_tone.xyz, point.bone_weights, bones);
    PortraitFragment out;
    out.position = to_clip(view, skin.p);
    out.normal = skin.turn * point.normal_layer.xyz;
    out.color = data.palette[min(uint(point.normal_layer.w + 0.5), MAX_PALETTE_COLORS - 1)].rgb;
    out.tone = point.position_tone.w;
    return out;
}

fragment float4 figure_fs(PortraitFragment in [[stage_in]], constant View& view [[buffer(0)]], constant PortraitData& data [[buffer(3)]]) {
    float3 normal = normalize(in.normal);
    float3 light = data.sky_color.rgb * (0.7 + 0.3 * normal.y) + data.sun_color.rgb * saturate(dot(normal, view.sun.xyz));
    return float4(to_srgb(in.color * (1 - 0.7 * in.tone) * light), 1);
}
