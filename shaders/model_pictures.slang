#include "camera.slang"
#include "fullscreen.slang"
#include "model_placement.slang"
#include "model_textures.slang"
#include "model_vertices.slang"

static const float3 PICTURE_SKY_LIGHT = float3(0.34, 0.38, 0.44), PICTURE_SUN_LIGHT = float3(0.95, 0.90, 0.80);

[[vk::binding(0, 1)]] Texture2D<float4> large_picture : register(t0);

[ForceInline] float4 picture_color(float3 normal, float4 tint) {
    float3 unit_normal = normalize(normal);
    float material = round(tint.a * 255), glow = material < 128 ? 0 : (material - 128) / 127;
    float3 light = PICTURE_SKY_LIGHT * (0.7 + 0.3 * unit_normal.y) + PICTURE_SUN_LIGHT * saturate(dot(unit_normal, view.sun.xyz));
    return float4(to_linear(tint.rgb) * (light + glow), 1);
}

[shader("fragment")]
float4 picture_fs(SolidV in) : SV_Target { return picture_color(in.n, float4(in.color, in.material)); }

[shader("fragment")]
float4 textured_picture_fs(TexturedVertex in) : SV_Target { return picture_color(in.normal, textured_tint(in.uv, float4(in.color, in.material))); }

struct PictureGlassVertex { float4 at : SV_Position; nointerpolation float opacity : OPACITY; };

[shader("vertex")]
PictureGlassVertex picture_glass_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[0]];
    ModelPane pane = panes[shown[1] + k];
    float3 corner = i == 0 ? pane.a.xyz : i == 1 ? pane.b.xyz : pane.c.xyz, normal = float3(0, 1, 0);
    PictureGlassVertex out;
    out.at = to_clip(placed_point(instance, uint(pane.b.w), corner, normal));
    out.opacity = share_of(pane.a.w, instance.f);
    return out;
}

[shader("fragment")]
float4 picture_glass_fs(PictureGlassVertex in) : SV_Target { return float4(PICTURE_SKY_LIGHT * 0.3, 0.25) * in.opacity; }

// The canvas takes colours without their alpha, and filters them, so an empty pixel gets the colour of its neighbours.
[shader("fragment")]
float4 picture_resolve_fs(Full in) : SV_Target {
    uint width, height;
    large_picture.GetDimensions(width, height);
    int2 first = int2(in.at.xy) * PICTURE_SUPERSAMPLING, size = int2(width, height);
    float4 own = 0, nearby = 0;
    for (int y = -PICTURE_SUPERSAMPLING; y < 2 * PICTURE_SUPERSAMPLING; y++) for (int x = -PICTURE_SUPERSAMPLING; x < 2 * PICTURE_SUPERSAMPLING; x++) {
        int2 at = first + int2(x, y);
        if (any(at < 0) || any(at >= size)) continue;
        float4 color = large_picture[uint2(at)];
        nearby += color;
        if (min(x, y) >= 0 && max(x, y) < PICTURE_SUPERSAMPLING) own += color;
    }
    float4 sum = own.a > 0 ? own : nearby;
    return float4(to_srgb(min(sum.rgb / max(sum.a, 1e-4), 1.0)), own.a / (PICTURE_SUPERSAMPLING * PICTURE_SUPERSAMPLING));
}
