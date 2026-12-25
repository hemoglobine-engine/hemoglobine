// Serves where there is no slangc and no text in the cache, for example in an app for another Mac. model_pictures.slang draws the same: change both.
#include "model_placement.metal"
#include "model_textures.metal"
#include "model_vertices.metal"

constant float3 PICTURE_SKY_LIGHT = float3(0.34, 0.38, 0.44), PICTURE_SUN_LIGHT = float3(0.95, 0.90, 0.80);

static inline float4 picture_color(constant View& view, float3 normal, float4 tint) {
    float3 unit_normal = normalize(normal);
    float material = round(tint.a * 255), glow = material < 128 ? 0 : (material - 128) / 127;
    float3 light = PICTURE_SKY_LIGHT * (0.7 + 0.3 * unit_normal.y) + PICTURE_SUN_LIGHT * saturate(dot(unit_normal, view.sun.xyz));
    return float4(to_linear(tint.rgb) * (light + glow), 1);
}

fragment float4 picture_fs(SolidV in [[stage_in]], constant View& view [[buffer(0)]]) { return picture_color(view, in.n, float4(in.color, in.material)); }

fragment float4 textured_picture_fs(TexturedVertex in [[stage_in]], constant View& view [[buffer(0)]], MODEL_TEXTURE_ARGS) {
    return picture_color(view, in.normal, textured_tint(model_texture, in.uv, float4(in.color, in.material)));
}

struct PictureGlassVertex { float4 at [[position]]; float opacity [[flat]]; };

vertex PictureGlassVertex picture_glass_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS, MODEL_PANE_ARGS) {
    constant Stand& instance = stands[shown[0]];
    const device ModelPane& pane = panes[shown[1] + k];
    float3 corner = i == 0 ? pane.a.xyz : i == 1 ? pane.b.xyz : pane.c.xyz, normal = float3(0, 1, 0);
    PictureGlassVertex out;
    out.at = to_clip(view, placed_point(instance, bones, uint(pane.b.w), corner, normal));
    out.opacity = share_of(pane.a.w, instance.f);
    return out;
}

fragment float4 picture_glass_fs(PictureGlassVertex in [[stage_in]]) { return float4(PICTURE_SKY_LIGHT * 0.3, 0.25) * in.opacity; }

// The canvas takes colours without their alpha, and filters them, so an empty pixel gets the colour of its neighbours.
fragment float4 picture_resolve_fs(Full in [[stage_in]], texture2d<float> samples [[texture(0)]]) {
    int2 first = int2(in.at.xy) * PICTURE_SUPERSAMPLING, size = int2(samples.get_width(), samples.get_height());
    float4 own = 0, nearby = 0;
    for (int y = -PICTURE_SUPERSAMPLING; y < 2 * PICTURE_SUPERSAMPLING; y++) for (int x = -PICTURE_SUPERSAMPLING; x < 2 * PICTURE_SUPERSAMPLING; x++) {
        int2 at = first + int2(x, y);
        if (any(at < 0) || any(at >= size)) continue;
        float4 color = samples.read(uint2(at));
        nearby += color;
        if (min(x, y) >= 0 && max(x, y) < PICTURE_SUPERSAMPLING) own += color;
    }
    float4 sum = own.a > 0 ? own : nearby;
    return float4(to_srgb(min(sum.rgb / max(sum.a, 1e-4), 1.0)), own.a / (PICTURE_SUPERSAMPLING * PICTURE_SUPERSAMPLING));
}
