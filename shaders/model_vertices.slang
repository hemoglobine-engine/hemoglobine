#include "camera.slang"
#include "model_placement.slang"

// `now` and `before` are for `screen_motion`.
struct SolidV { float4 at : SV_Position; float3 n : NORMAL; float3 color : COLOR; nointerpolation float material : MATERIAL; float3 now : NOW; float3 before : BEFORE; nointerpolation float edges : EDGES; };

[shader("vertex")]
SolidV solid_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand s = stands[shown[k]];
    SolidV o;
    o.at = to_clip(placed(s, verts[i], o.n));
    float4 own = unpackUnorm4x8ToFloat(tints[i]);
    o.color = own.rgb * unpackUnorm4x8ToFloat(s.tint).rgb;
    o.material = own.a;
    o.now = place_now(o.at);
    o.before = place_before(last_placed(s, verts[i]));
    o.edges = edge_band_flag(s);
    return o;
}

struct TexturedVertex { float4 at : SV_Position; float3 normal : NORMAL; float2 uv : TEXCOORD; float3 color : COLOR; nointerpolation float material : MATERIAL; float3 now : NOW; float3 before : BEFORE; nointerpolation float edges : EDGES; };

[shader("vertex")]
TexturedVertex textured_solid_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    TexturedVertex out;
    out.at = to_clip(placed(instance, verts[i], out.normal));
    float4 tint = unpackUnorm4x8ToFloat(tints[i]);
    out.color = tint.rgb * unpackUnorm4x8ToFloat(instance.tint).rgb;
    out.material = tint.a;
    out.uv = texture_coordinates[i];
    out.now = place_now(out.at);
    out.before = place_before(last_placed(instance, verts[i]));
    out.edges = edge_band_flag(instance);
    return out;
}
