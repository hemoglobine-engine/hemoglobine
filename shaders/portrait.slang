#include "camera.slang"

struct PortraitFragment { float4 position : SV_Position; float3 normal : NORMAL; nointerpolation float3 color : COLOR; float tone : TONE; };

[shader("vertex")]
PortraitFragment figure_vs(uint vertex_id : SV_VulkanVertexID) {
    PortraitVertex point = vertices[vertex_id];
    // The bones hold three rows each. Apply them directly so the matrix layout never depends on the target.
    float4 bind = point.bone_weights;
    uint b = uint(bind.x);
    float last = floor(bind.w), third = bind.w - last;
    uint4 bone = uint4(b & 255, (b >> 8) & 255, b >> 16, uint(last));
    float4 w = float4(bind.yz, third, max(1 - bind.y - bind.z - third, 0.0)), r0 = 0, r1 = 0, r2 = 0;
    for (int k = 0; k < 4; k++) {
        uint i = bone[k] * 3;
        r0 += w[k] * bones[i];
        r1 += w[k] * bones[i + 1];
        r2 += w[k] * bones[i + 2];
    }
    float4 q = float4(point.position_tone.xyz, 1);
    float3 n = point.normal_layer.xyz;
    PortraitFragment out;
    out.position = to_clip(float3(dot(r0, q), dot(r1, q), dot(r2, q)));
    out.normal = float3(dot(r0.xyz, n), dot(r1.xyz, n), dot(r2.xyz, n));
    out.color = data.palette[min(uint(point.normal_layer.w + 0.5), MAX_PALETTE_COLORS - 1)].rgb;
    out.tone = point.position_tone.w;
    return out;
}

[shader("fragment")]
float4 figure_fs(PortraitFragment in) : SV_Target {
    float3 normal = normalize(in.normal);
    float3 light = data.sky_color.rgb * (0.7 + 0.3 * normal.y) + data.sun_color.rgb * saturate(dot(normal, view.sun.xyz));
    return float4(to_srgb(in.color * (1 - 0.7 * in.tone) * light), 1);
}
