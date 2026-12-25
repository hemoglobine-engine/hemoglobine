#include "model_placement.metal"
#include "model_textures.metal"
#include "flat_renderer_fog.metal"
#include "instance_effects.metal"
#include "flat_renderer_outlines.metal"

static inline float gloss(float3 n, float3 to_eye, float3 to_light, float rough) {
    float3 h = normalize(to_eye + to_light);
    float a = max(rough * rough, 0.02), a2 = a * a, nh = saturate(dot(n, h)), lh = saturate(dot(to_light, h));
    float d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * (0.04 + 0.96 * pow(1 - lh, 5.0)) / max(4 * lh * lh, 0.2);
}

static inline float3 misted(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, float3 p, float4 light) {
    float3 ray = p - v.eye.xyz;
    float dist = length(ray), lost = 1 - exp(-dist * settings.mist_density);
    return mix(light.rgb, sky_to(v, sky_colors, normalize(float3(ray.x, max(ray.y, 0.02 * dist), ray.z))) * light.a, lost);
}

// The exposure of the last frame is divided out, so a flash has the same colour on the screen at each time of the day.
static inline float4 instance_light(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, texture2d<float> last_exposure, float3 p, float3 emissive, float4 flash) {
    float exposure = max(settings.exposure * last_exposure.read(uint2(0)).r, 0.05);
    float4 light = float4(mix(emissive, flash.rgb / exposure, flash.a), flash.a);
    return float4(misted(v, sky_colors, settings, p, light), light.a);
}

struct SurfacePoint { float3 p, n, color; float rough, glows; };

static inline float3 lit_color(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings, constant SunShadowData& sun, SunShadowMaps sun_maps,
                               constant LightList& lamps, depth2d<float> lamp_map, SurfacePoint s, Open sky) {
    float3 p = s.p, n = s.n, ray = p - v.eye.xyz;
    float dist = length(ray), rough = s.rough;
    float3 to_eye = -ray / dist;
    float within = saturate(1 - 2.2 * sky.all), down = 0.5 - 0.5 * n.y;
    float3 day = sky_colors.sun.rgb * max(v.sun.y, 0.0) + mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.6);
    float3 light = sky.light + sky_colors.ground.rgb * day * sky.all * (0.35 + 0.65 * down) + settings.fill_light * day * (0.75 + 0.25 * n.y);
    float3 shine = 0;

    float facing = dot(n, v.sun.xyz);
    if (facing > 0) {
        float open = sunlight(v, sun, sun_maps, p + n * (1.5 * sun.static_texel * (1 - facing)), n, view_depth(v, p)) * smoothstep(0.0, 0.08, facing);
        light += sky_colors.sun.rgb * facing * open;
        shine += sky_colors.sun.rgb * facing * open * gloss(n, to_eye, v.sun.xyz, rough);
    }
    for (int i = 0; i < int(lamps.count); i++) {
        constant LightData& lamp = lamps.all[i];
        float3 r = p - lamp.position_range.xyz;
        float far = length(r);
        if (far >= lamp.position_range.w) continue;
        float3 to_lamp = -r / max(far, 1e-4), c = lamp.color.rgb * lamps.night * lamp_attenuation(lamp, r, far);
        float on = saturate(dot(n, to_lamp));
        light += c * within * 0.10 * (0.6 + 0.4 * dot(n, to_lamp)) / (far * far + 2);
        if (on <= 0) continue;
        if (lamp.first_shadow_cell >= 0) on *= lamp_open(lamps, lamp, lamp_map, r + n * (0.012 + 0.008 * far + 0.06 * sqrt(1 - on * on)));
        c *= on / (far * far + 0.15);
        light += c;
        shine += c * gloss(n, to_eye, to_lamp, rough);
    }
    float edge = pow(1 - saturate(dot(n, to_eye)), 5.0) * (1 - rough) * (1 - rough);
    shine += sky_to(v, sky_colors, reflect(-to_eye, n)) * sky.all * (0.04 * (1 - rough) + 0.6 * edge);

    return misted(v, sky_colors, settings, p, float4(s.color * light + shine + s.color * s.glows * settings.glow_strength, 1));
}

static inline SurfacePoint surface_point(float3 p, float3 n, float4 tint) {
    float kind = round(tint.a * 255);
    return { p, n, to_linear(tint.rgb), kind < 128 ? 1 - kind / 127 : 1, kind < 128 ? 0 : (kind - 128) / 127 };
}

fragment float4 light_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS,
                         depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], texture2d<float> tints [[texture(2)]],
                         texture2d<float> skylight [[texture(3)]], SUN_ARGS, LAMP_ARGS, FOG_ARGS) {
    uint2 at = uint2(in.at.xy);
    float z = depth.read(at);
    if (z <= 0) {
        float3 d = normalize(point_at(v, in.at.xy, 1) - v.eye.xyz);
        float disc = smoothstep(0.99985, 0.99992, dot(d, v.sun.xyz));
        return float4(sky_to(v, sky_colors, d) + sky_colors.sun.rgb * 20 * disc, 1);
    }
    float3 p = point_at(v, in.at.xy, z), n = normals.read(at).xyz;
    Open sky = sky_filled(v, skylight, depth, normals, in.at.xy, p, n, length(p - v.eye.xyz));
    return fogged(float4(lit_color(v, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lamp_map, surface_point(p, n, tints.read(at)), sky), 1), fog, fog_levels, p);
}

struct EmissionVertex { float4 at [[position]]; float3 position; float3 emissive [[flat]]; float4 flash [[flat]]; };

vertex EmissionVertex emission_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS) {
    constant Stand& instance = stands[shown[k]];
    float3 normal;
    EmissionVertex out;
    out.position = placed(instance, bones, verts + i * 9, normal);
    out.at = to_clip(view, out.position);
    // Two shaders can round differently, so this surface lies a little in front of the lit one.
    out.at.z *= 1.00002;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

fragment float4 emission_fs(EmissionVertex in [[stage_in]], constant View& view [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS) {
    return fogged(instance_light(view, sky_colors, settings, last_exposure, in.position, in.emissive, in.flash), fog, fog_levels, in.position);
}

struct TransparentV { float4 at [[position]]; float3 p, n, color; float material [[flat]]; float opacity [[flat]]; float3 emissive [[flat]]; float4 flash [[flat]]; };

vertex TransparentV transparent_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS) {
    constant Stand& s = stands[shown[k]];
    TransparentV o;
    o.p = placed(s, bones, verts + i * 9, o.n);
    o.at = to_clip(v, o.p);
    float4 own = unpack_unorm4x8_to_float(tints[i]);
    o.color = own.rgb * unpack_unorm4x8_to_float(s.tint).rgb;
    o.material = own.a;
    o.opacity = s.more.x;
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

static inline float4 with_instance_light(float4 color, float4 light) { return color * (1 - light.a) + light; }

fragment float4 transparent_fs(TransparentV in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS) {
    float3 n = normalize(in.n);
    Open sky = { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * n.y), 1 };
    float4 lit = float4(lit_color(v, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lamp_map, surface_point(in.p, n, float4(in.color, in.material)), sky), 1);
    return fogged(with_instance_light(lit, instance_light(v, sky_colors, settings, last_exposure, in.p, in.emissive, in.flash)), fog, fog_levels, in.p) * in.opacity;
}

struct TexturedTransparentVertex { float4 at [[position]]; float3 position, normal, color; float2 uv; float material [[flat]]; float opacity [[flat]]; float3 emissive [[flat]]; float4 flash [[flat]]; };

vertex TexturedTransparentVertex textured_transparent_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS, MODEL_TEXTURE_COORDINATE_ARGS) {
    constant Stand& instance = stands[shown[k]];
    TexturedTransparentVertex out;
    out.position = placed(instance, bones, verts + i * 9, out.normal);
    out.at = to_clip(view, out.position);
    float4 tint = unpack_unorm4x8_to_float(tints[i]);
    out.color = tint.rgb * unpack_unorm4x8_to_float(instance.tint).rgb;
    out.material = tint.a;
    out.uv = texture_coordinates[i];
    out.opacity = instance.more.x;
    out.emissive = emissive_light(instance);
    out.flash = flash_color(instance);
    return out;
}

fragment float4 textured_transparent_fs(TexturedTransparentVertex in [[stage_in]], constant View& view [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS, MODEL_TEXTURE_ARGS) {
    float3 normal = normalize(in.normal);
    Open sky = { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 };
    SurfacePoint surface = surface_point(in.position, normal, textured_tint(model_texture, in.uv, float4(in.color, in.material)));
    float4 lit = float4(lit_color(view, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lamp_map, surface, sky), 1);
    return fogged(with_instance_light(lit, instance_light(view, sky_colors, settings, last_exposure, in.position, in.emissive, in.flash)), fog, fog_levels, in.position) * in.opacity;
}

// Each face must turn counterclockwise seen from outside, or a pixel gets the decal twice.
constant uchar DECAL_BOX_CORNERS[36] = { 4, 5, 7, 4, 7, 6, 1, 0, 2, 1, 2, 3, 5, 1, 3, 5, 3, 7, 0, 4, 6, 0, 6, 2, 6, 7, 3, 6, 3, 2, 0, 1, 5, 0, 5, 4 };
constant float DECAL_MIN_FACING = 0.4;

struct DecalVertex { float4 at [[position]]; uint index [[flat]]; };

vertex DecalVertex decal_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], DECAL_ARGS) {
    constant DecalData& decal = decals[k];
    uint corner = DECAL_BOX_CORNERS[i];
    float3 side = float3(corner & 1, corner >> 1 & 1, corner >> 2 & 1) - 0.5;
    DecalVertex out;
    out.at = to_clip(view, decal.center.xyz + decal.right_width.xyz * (side.x * decal.right_width.w) + decal.up_height.xyz * (side.y * decal.up_height.w) + decal.normal_depth.xyz * (side.z * decal.normal_depth.w));
    out.index = k;
    return out;
}

static inline float3 step_on_surface(constant View& view, float2 pixel, float depth, float3 position, float3 normal) {
    float3 ray = point_at(view, pixel, depth) - view.eye.xyz;
    return view.eye.xyz + ray * (dot(position - view.eye.xyz, normal) / min(dot(ray, normal), -1e-5)) - position;
}

fragment float4 decal_fs(DecalVertex in [[stage_in]], constant View& view [[buffer(0)]], DECAL_ARGS, depth2d<float> depths [[texture(0)]],
                         texture2d<float> normals [[texture(1)]], DECAL_TEXTURE_ARGS, float4 surface_tint [[color(0)]]) {
    uint2 pixel = uint2(in.at.xy);
    float depth = depths.read(pixel);
    if (depth <= 0) return surface_tint;
    constant DecalData& decal = decals[in.index];
    float3 position = point_at(view, in.at.xy, depth), normal = normals.read(pixel).xyz, offset = position - decal.center.xyz;
    float3 right = decal.right_width.xyz / decal.right_width.w, up = decal.up_height.xyz / decal.up_height.w;
    float2 place = float2(dot(offset, right), -dot(offset, up));
    float2 inside = 0.5 - abs(place);
    if (min(inside.x, inside.y) <= 0 || abs(dot(offset, decal.normal_depth.xyz)) > 0.5 * decal.normal_depth.w || dot(normal, decal.normal_depth.xyz) < DECAL_MIN_FACING) return surface_tint;
    float3 step_x = step_on_surface(view, in.at.xy + float2(1, 0), depth, position, normal), step_y = step_on_surface(view, in.at.xy + float2(0, 1), depth, position, normal);
    float2 uv_x = float2(dot(step_x, right), -dot(step_x, up)), uv_y = float2(dot(step_y, right), -dot(step_y, up));
    float2 rim = saturate(inside / max(abs(uv_x) + abs(uv_y), 1e-6));
    constexpr sampler clamped(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(8));
    float4 color = decal_texture.sample(clamped, place + 0.5, gradient2d(uv_x, uv_y)) * (decal.tint.a * rim.x * rim.y);
    return float4(to_srgb(to_linear(surface_tint.rgb) * (1 - color.a) + color.rgb * to_linear(decal.tint.rgb)), surface_tint.a);
}

struct GlassV { float4 at [[position]]; float3 p; float3 n [[flat]]; float opacity [[flat]]; float3 emissive [[flat]]; float4 flash [[flat]]; };

vertex GlassV glass_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_PANE_ARGS) {
    constant Stand& s = stands[shown[2 * k]];
    const device ModelPane& pane = panes[shown[2 * k + 1]];
    float3 corner = i == 0 ? pane.a.xyz : i == 1 ? pane.b.xyz : pane.c.xyz;
    GlassV o;
    o.n = normalize(cross(pane.b.xyz - pane.a.xyz, pane.c.xyz - pane.a.xyz));
    o.p = placed_point(s, bones, uint(pane.b.w), corner, o.n);
    o.at = to_clip(v, o.p);
    o.opacity = s.more.x * share_of(pane.a.w, s.f);
    o.emissive = emissive_light(s);
    o.flash = flash_color(s);
    return o;
}

constant float GLASS_ABSORPTION = 0.08;

fragment float4 glass_fs(GlassV in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS) {
    float3 ray = in.p - v.eye.xyz;
    float dist = length(ray);
    float3 to_eye = -ray / dist, n = dot(in.n, to_eye) < 0 ? -in.n : in.n, mirrored = reflect(-to_eye, n);
    float fresnel = 0.04 + 0.96 * pow(1 - saturate(dot(n, to_eye)), 5.0), kept = exp(-dist * settings.mist_density);
    float3 c = sky_to(v, sky_colors, mirrored) + sky_colors.sun.rgb * 20 * smoothstep(0.9995, 0.9999, dot(mirrored, v.sun.xyz));
    float4 glass = float4(c * fresnel, fresnel + GLASS_ABSORPTION * (1 - fresnel)) * kept;
    return fogged(with_instance_light(glass, instance_light(v, sky_colors, settings, last_exposure, in.p, in.emissive, in.flash)), fog, fog_levels, in.p) * in.opacity;
}

static inline float3 fits(float3 c) {
    float low = min(c.r, min(c.g, c.b));
    c -= low < 0.08 ? low - 6.25 * low * low : 0.04;
    float top = max(c.r, max(c.g, c.b));
    if (top < 0.76) return c;
    float all = 1 - 0.24 * 0.24 / (top + 0.24 - 0.76);
    c *= all / top;
    return mix(c, float3(all), 1 - 1 / (0.15 * (top - all) + 1));
}

#include "flat_renderer_exposure.metal"

fragment float4 halo_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], texture2d<float> light [[texture(0)]]) {
    constexpr sampler s(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float2 at = in.at.xy * 4 * v.size.zw;
    float3 halo = 0;
    float high = log2(v.size.y / 1600);
    for (int l = 0; l < 4; l++) {
        float mip_level = 3 + l + high;
        float2 step = exp2(mip_level) * v.size.zw;
        float3 sum = 0;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++)
            sum += light.sample(s, at + float2(x, y) * step, level(mip_level)).rgb * (2 - abs(x)) * (2 - abs(y));
        halo += min(sum / 16, 8.0) / 4;
    }
    return float4(halo, 1);
}

static inline float3 grown(texture2d<float> t, float2 uv) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 size = float2(t.get_width(), t.get_height()), p = uv * size - 0.5, i = floor(p) + 0.5, f = p + 0.5 - i;
    float2 w0 = f * (-0.5 + f * (1 - 0.5 * f)), w1 = 1 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);
    float2 w12 = w1 + w2, a = (i - 1) / size, b = (i + w2 / w12) / size, c = (i + 2) / size;
    float3 sum = t.sample(s, float2(b.x, a.y)).rgb * w12.x * w0.y + t.sample(s, float2(a.x, b.y)).rgb * w0.x * w12.y + t.sample(s, b).rgb * w12.x * w12.y
               + t.sample(s, float2(c.x, b.y)).rgb * w3.x * w12.y + t.sample(s, float2(b.x, c.y)).rgb * w12.x * w3.y;
    return max(sum / (w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y), 0.0);
}

fragment float4 show_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], SETTINGS_ARGS, OUTPUT_ARGS,
                        texture2d<float> light [[texture(0)]], texture2d<float> halos [[texture(1)]], texture2d<float> exposure [[texture(2)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = in.at.xy * out.zw;
    float3 c = all(out.xy == v.size.xy) ? light.read(uint2(in.at.xy)).rgb : grown(light, uv);
    c = to_srgb(fits(mix(c, halos.sample(s, uv).rgb, settings.halo_strength) * settings.exposure * exposure.read(uint2(0)).r));
    return float4(c + (hash21(in.at.xy) - 0.5) / 255, 1);
}
