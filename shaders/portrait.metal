struct FigurePoint { float4 place; float4 out; float4 bind; };

struct FigureV { float4 at [[position]]; float3 out; float3 paint [[flat]]; float tone; };

vertex FigureV figure_vs(uint i [[vertex_id]], constant View& v [[buffer(0)]], constant FigurePoint* ps [[buffer(1)]], constant float4* bones [[buffer(2)]], constant PortraitData& data [[buffer(3)]]) {
    constant FigurePoint& p = ps[i];
    Skinned k = skinned(p.place.xyz, p.bind, bones);
    FigureV o;
    o.at = to_clip(v, k.p);
    o.out = k.turn * p.out.xyz;
    o.paint = data.palette[min(uint(p.out.w + 0.5), MAX_PALETTE_COLORS - 1)].rgb;
    o.tone = p.place.w;
    return o;
}

fragment float4 figure_fs(FigureV i [[stage_in]], constant View& v [[buffer(0)]], constant PortraitData& data [[buffer(3)]]) {
    float3 n = normalize(i.out);
    float3 lit = data.sky_color.rgb * (0.7 + 0.3 * n.y) + data.sun_color.rgb * saturate(dot(n, v.sun.xyz));
    return float4(to_srgb(i.paint * (1 - 0.7 * i.tone) * lit), 1);
}
