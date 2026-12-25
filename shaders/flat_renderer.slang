#include "flat_renderer_lighting.slang"
#include "flat_renderer_fog.slang"
#include "flat_renderer_instance_light.slang"
#include "flat_renderer_sky.slang"
#include "flat_renderer_weather.slang"
#include "fullscreen.slang"
#include "model_placement.slang"
#include "model_textures.slang"
#include "instance_effects.slang"
#include "flat_renderer_outlines.slang"
#include "flat_renderer_materials.slang"
#include "flat_renderer_surroundings.slang"

[shader("fragment")]
float4 light_fs(Full in) : SV_Target {
    float2 pixel = in.at.xy;
    float depth = surface_depth[uint2(pixel)];
    if (depth <= 0) return float4(sky_behind(pixel), 1);
    SurfacePoint surface = read_surface(pixel, depth);
    Open sky = open_sky_at(pixel, surface);
    return fogged(float4(lit_color(weathered(surface, sky.all), sky), 1), surface.position);
}

struct EmissionVertex { float4 at : SV_Position; float3 position : POSITION; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
EmissionVertex emission_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    float3 normal;
    EmissionVertex out;
    out.position = placed(instance, verts[i], normal);
    out.at = to_clip(out.position);
    // Two shaders can round differently, so this surface lies a little in front of the lit one.
    out.at.z *= 1.00002;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

[shader("fragment")]
float4 emission_fs(EmissionVertex in) : SV_Target { return fogged(instance_light(in.position, in.emissive, in.flash), in.position); }

struct TransparentV { float4 at : SV_Position; float3 p : POSITION; float3 n : NORMAL; float3 color : COLOR; nointerpolation float material : MATERIAL; nointerpolation float opacity : OPACITY; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
TransparentV transparent_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand s = stands[shown[k]];
    TransparentV o;
    o.p = placed(s, verts[i], o.n);
    o.at = to_clip(o.p);
    float4 own = unpackUnorm4x8ToFloat(tints[i]);
    o.color = own.rgb * unpackUnorm4x8ToFloat(s.tint).rgb;
    o.material = own.a;
    o.opacity = s.more.x;
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

[shader("fragment")]
float4 transparent_fs(TransparentV in) : SV_Target {
    SurfacePoint surface = surface_point(in.p, normalize(in.n), float4(in.color, in.material));
    float4 lit = float4(lit_color(surface, open_sky_over(surface.normal)), 1);
    return fogged(with_instance_light(lit, instance_light(in.p, in.emissive, in.flash)), in.p) * in.opacity;
}

struct TexturedTransparentVertex { float4 at : SV_Position; float3 position : POSITION; float3 normal : NORMAL; float3 color : COLOR; float2 uv : TEXCOORD; nointerpolation float material : MATERIAL; nointerpolation float opacity : OPACITY; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
TexturedTransparentVertex textured_transparent_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand instance = stands[shown[k]];
    TexturedTransparentVertex out;
    out.position = placed(instance, verts[i], out.normal);
    out.at = to_clip(out.position);
    float4 tint = unpackUnorm4x8ToFloat(tints[i]);
    out.color = tint.rgb * unpackUnorm4x8ToFloat(instance.tint).rgb;
    out.material = tint.a;
    out.uv = texture_coordinates[i];
    out.opacity = instance.more.x;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

[shader("fragment")]
float4 textured_transparent_fs(TexturedTransparentVertex in) : SV_Target {
    SurfacePoint surface = surface_point(in.position, normalize(in.normal), textured_tint(in.uv, float4(in.color, in.material)));
    float4 lit = float4(lit_color(surface, open_sky_over(surface.normal)), 1);
    return fogged(with_instance_light(lit, instance_light(in.position, in.emissive, in.flash)), in.position) * in.opacity;
}

// Each face must turn counterclockwise seen from outside, or a pixel gets the decal twice.
static const uint DECAL_BOX_CORNERS[36] = { 4, 5, 7, 4, 7, 6, 1, 0, 2, 1, 2, 3, 5, 1, 3, 5, 3, 7, 0, 4, 6, 0, 6, 2, 6, 7, 3, 6, 3, 2, 0, 1, 5, 0, 5, 4 };
static const float DECAL_MIN_FACING = 0.4;

// The tint that the target holds already. Metal takes the number of the target from `input_attachment_index`.
// Decals that overlap must blend in the order of their rows. Metal keeps this order, and Vulkan has to be told: docs/roadmap.md says how.
[[vk::input_attachment_index(0)]] [[vk::binding(0, 3)]] SubpassInput<float4> tint_below;

struct DecalVertex { float4 at : SV_Position; nointerpolation uint index : INDEX; };

[shader("vertex")]
DecalVertex decal_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    DecalData decal = decals[k];
    uint corner = DECAL_BOX_CORNERS[i];
    float3 side = float3(corner & 1, corner >> 1 & 1, corner >> 2 & 1) - 0.5;
    DecalVertex out;
    out.at = to_clip(decal.center.xyz + decal.right_width.xyz * (side.x * decal.right_width.w) + decal.up_height.xyz * (side.y * decal.up_height.w) + decal.normal_depth.xyz * (side.z * decal.normal_depth.w));
    out.index = k;
    return out;
}

[ForceInline] float3 step_on_surface(float2 pixel, float depth, float3 position, float3 normal) {
    float3 ray = point_at(pixel, depth) - view.eye.xyz;
    return view.eye.xyz + ray * (dot(position - view.eye.xyz, normal) / min(dot(ray, normal), -1e-5)) - position;
}

[shader("fragment")]
float4 decal_fs(DecalVertex in) : SV_Target {
    uint2 pixel = uint2(in.at.xy);
    float4 below = tint_below.SubpassLoad();
    float depth = surface_depth[pixel];
    if (depth <= 0) return below;
    DecalData decal = decals[in.index];
    float3 position = point_at(in.at.xy, depth), normal = surface_normal[pixel].xyz, offset = position - decal.center.xyz;
    float3 right = decal.right_width.xyz / decal.right_width.w, up = decal.up_height.xyz / decal.up_height.w;
    float2 place = float2(dot(offset, right), -dot(offset, up));
    float2 inside = 0.5 - abs(place);
    if (min(inside.x, inside.y) <= 0 || abs(dot(offset, decal.normal_depth.xyz)) > 0.5 * decal.normal_depth.w || dot(normal, decal.normal_depth.xyz) < DECAL_MIN_FACING) return below;
    float3 step_x = step_on_surface(in.at.xy + float2(1, 0), depth, position, normal), step_y = step_on_surface(in.at.xy + float2(0, 1), depth, position, normal);
    float2 uv_x = float2(dot(step_x, right), -dot(step_x, up)), uv_y = float2(dot(step_y, right), -dot(step_y, up));
    float2 rim = saturate(inside / max(abs(uv_x) + abs(uv_y), 1e-6));
    float4 color = sample_sharp(decal_texture, place + 0.5, uv_x, uv_y) * (decal.tint.a * rim.x * rim.y);
    return float4(to_srgb(to_linear(below.rgb) * (1 - color.a) + color.rgb * to_linear(decal.tint.rgb)), below.a);
}

struct GlassV { float4 at : SV_Position; float3 p : POSITION; nointerpolation float3 n : NORMAL; nointerpolation float opacity : OPACITY; nointerpolation float3 emissive : EMISSIVE; nointerpolation float4 flash : FLASH; };

[shader("vertex")]
GlassV glass_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    Stand s = stands[shown[2 * k]];
    ModelPane pane = panes[shown[2 * k + 1]];
    float3 corner = i == 0 ? pane.a.xyz : i == 1 ? pane.b.xyz : pane.c.xyz;
    GlassV o;
    o.n = normalize(cross(pane.b.xyz - pane.a.xyz, pane.c.xyz - pane.a.xyz));
    o.p = placed_point(s, uint(pane.b.w), corner, o.n);
    o.at = to_clip(o.p);
    o.opacity = s.more.x * share_of(pane.a.w, s.f);
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

static const float GLASS_ABSORPTION = 0.08;

[shader("fragment")]
float4 glass_fs(GlassV in) : SV_Target {
    float3 to_eye = direction_to_eye(in.p), n = dot(in.n, to_eye) < 0 ? -in.n : in.n;
    float mirrored = fresnel(saturate(dot(n, to_eye)));
    float3 c = sky_with_sun(reflect(-to_eye, n), SUN_DISC_IN_GLASS);
    float4 glass = float4(c * mirrored + lamps_in_glass(in.p, n, to_eye), mirrored + GLASS_ABSORPTION * (1 - mirrored)) * mist_kept(length(in.p - view.eye.xyz));
    return fogged(with_instance_light(glass, instance_light(in.p, in.emissive, in.flash)), in.p) * in.opacity;
}

[ForceInline] float3 fits(float3 c) {
    float low = min(c.r, min(c.g, c.b));
    c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
    float top = max(c.r, max(c.g, c.b));
    if (top < 0.76) return c;
    float all = 1 - 0.24 * 0.24 / (top + 0.24 - 0.76);
    c *= all / top;
    return lerp(c, float3(all), 1 - 1 / (0.15 * (top - all) + 1));
}

#include "flat_renderer_exposure.slang"

[[vk::binding(0, 1)]] Texture2D<float4> lit_picture : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> halo_picture : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> measured_exposure : register(t2);

[shader("fragment")]
float4 halo_fs(Full in) : SV_Target {
    float2 at = in.at.xy * 4 * view.size.zw;
    float3 halo = 0;
    float high = log2(view.size.y / 1600);
    for (int l = 0; l < 4; l++) {
        float mip_level = 3 + l + high;
        float2 step = exp2(mip_level) * view.size.zw;
        float3 sum = 0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
            sum += sample_mip(lit_picture, at + float2(x, y) * step, mip_level).rgb * (2 - abs(x)) * (2 - abs(y));
        halo += min(sum / 16, 8.0) / 4;
    }
    return float4(halo, 1);
}

[ForceInline] float3 grown(Texture2D<float4> image, float2 uv) {
    uint width, height;
    image.GetDimensions(width, height);
    float2 size = float2(width, height), p = uv * size - 0.5, i = floor(p) + 0.5, f = p + 0.5 - i;
    float2 w0 = f * (-0.5 + f * (1 - 0.5 * f)), w1 = 1 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
    float2 w12 = w1 + w2, a = (i - 1) / size, b = (i + w2 / w12) / size, c = (i + 2) / size;
    float3 sum = sample_linear(image, float2(b.x, a.y)).rgb * w12.x * w0.y + sample_linear(image, float2(a.x, b.y)).rgb * w0.x * w12.y + sample_linear(image, b).rgb * w12.x * w12.y
               + sample_linear(image, float2(c.x, b.y)).rgb * w3.x * w12.y + sample_linear(image, float2(b.x, c.y)).rgb * w12.x * w3.y;
    return max(sum / (w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y), 0.0);
}

[shader("fragment")]
float4 show_fs(Full in) : SV_Target {
    float2 uv = in.at.xy * output_size.zw;
    float3 c = all(output_size.xy == view.size.xy) ? lit_picture[uint2(in.at.xy)].rgb : grown(lit_picture, uv);
    c = to_srgb(fits(lerp(c, sample_linear(halo_picture, uv).rgb, settings.halo_strength) * settings.exposure * measured_exposure[uint2(0)].r));
    return float4(c + (hash21(in.at.xy) - 0.5) / 255, 1);
}
