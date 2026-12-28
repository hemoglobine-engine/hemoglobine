#include "flat_renderer_lighting.metal"
#include "model_placement.metal"
#include "model_textures.metal"
#include "instance_effects.metal"
#include "flat_renderer_outlines.metal"
#include "flat_renderer_weather.metal"

// The plane's reverse depth is affine in screen pixels. Use the nearest
// corner of each 16x16 block as a conservative upper bound. Evaluate the
// direct view with Y reversed, so the result already has mirror orientation.
fragment float planar_mask_fs(Full in [[stage_in]], constant View& v [[buffer(VIEW_SLOT)]],
                              constant float2& plane [[buffer(1)]], depth2d<float> depth [[texture(0)]]) {
    float2 origin = floor(in.at.xy) * 16;
    float2 gradient = float2(v.right.y, v.up.y) / v.projection_scale;
    float2 center = (origin + 8) * v.size.zw * 2 - 1;
    float down = v.back.y - dot(gradient, center) + dot(abs(gradient), 16 * v.size.zw);
    // Include the lake height tolerance and round outward on the near side.
    float nearest = v.near_distance * (down + 0.0001) / (v.eye.y - plane.x - 0.001);
    if (nearest <= 0 || (plane.y > 0 && nearest < v.near_distance / plane.y)) return 0;
    // Linear depth comparison returns a positive value if any of the four
    // adjacent samples can see this plane, including clear depth and ties.
    constexpr sampler compare(filter::linear, address::clamp_to_edge, compare_func::greater_equal);
    float any_water = 0;
    #pragma clang loop unroll(full)
    for (uint y = 1; y < 16; y += 2) {
        #pragma clang loop unroll(full)
        for (uint x = 1; x < 16; x += 2) {
            float2 uv = (origin + float2(x, y)) * v.size.zw;
            any_water += depth.sample_compare(compare, float2(uv.x, 1 - uv.y), nearest);
        }
    }
    return any_water > 0 ? 1 : 0;
}

// Cover only unused 64x64 tiles at depth 1. The subsequent opaque mirror
// draw keeps its viewport, projections and material derivatives intact.
vertex Full planar_block_vs(uint i [[vertex_id]], uint k [[instance_id]],
                            constant float4& grid [[buffer(0)]], texture2d<float> mask [[texture(0)]]) {
    uint cols = (mask.get_width() + 3) / 4;
    uint2 base = uint2(k % cols, k / cols) * 4;
    int2 pad = int2(grid.zw);
    int2 first = max(int2(base) - pad, int2(0));
    int2 limit = min(int2(base) + 4 + pad, int2(mask.get_width(), mask.get_height()));
    float2 step = 1.0 / float2(mask.get_width(), mask.get_height());
    constexpr sampler mask_tap(filter::linear, address::clamp_to_edge);
    float sum = 0;
    for (int y = first.y; y < limit.y; y += 2) {
        for (int x = first.x; x < limit.x; x += 2) {
            sum += mask.sample(mask_tap, float2(x + 1, y + 1) * step, level(0.0)).r;
        }
    }
    if (sum > 0) return { float4(2, 2, 1, 1) };
    float2 pixel = float2(base) * 16 + float2(i & 1, i >> 1) * 64;
    return { float4(pixel / grid.xy * float2(2, -2) + float2(-1, 1), 1, 1) };
}

fragment float4 planar_block_fs() { return float4(0); }

// Opposite samples cancel a locally planar slope. Use a 13 cm radius
// projected at the surface and reject pairs across large depth jumps.
static inline float contact_light(depth2d<float> depth, int2 pixel, float axial, constant View& v) {
    int radius = clamp(int(v.pixels_per_meter_at_1m * 0.13 / axial), 2, 23);
    int2 last = int2(v.size.xy) - 1;
    float blocked = 0;
    #pragma clang loop unroll(full)
    for (int i = 0; i < 6; ++i) {
        int arm = i < 2 ? radius : max(radius / (i < 4 ? 3 : 2), 1);
        int2 offset = i < 4 ? (i % 2 ? int2(0, arm) : int2(arm, 0)) : int2(arm, i == 4 ? arm : -arm);
        float a = depth.read(uint2(clamp(pixel - offset, int2(0), last)));
        float b = depth.read(uint2(clamp(pixel + offset, int2(0), last)));
        if (a <= 0 || b <= 0) continue;
        float2 gap = axial - v.near_distance / float2(a, b);
        float weight = saturate(1 - 1.7 * max(abs(gap.x), abs(gap.y)));
        blocked += weight * saturate((gap.x + gap.y - 0.008) * 14);
    }
    return 1 - 0.074 * blocked;
}

// contact_strength > 1 selects near-field contact. Keep twelve depth
// reads, but test each tap against the receiver plane independently so a
// depth break on one side cannot cancel a nearby blocker on the other.
static inline float near_contact_light(depth2d<float> depth, int2 pixel, float axial, float3 n, constant View& v) {
    const float2 arms[6] = {
        float2(0.15, 0), float2(0, 0.24), float2(-0.35, 0.20),
        float2(0.29, 0.50), float2(-0.39, 0.68), float2(0.87, 0.50)
    };
    float radius = clamp(v.pixels_per_meter_at_1m * 0.18 / axial, 2.0, 48.0);
    // Keep the two taps equidistant even at the screen boundary. Clamping
    // just the depth lookup would project an invented slope onto the edge.
    float2 room = min(float2(pixel), v.size.xy - 1 - float2(pixel));
    radius = min(radius, min(room.x, room.y));
    float step = 1 / v.pixels_per_meter_at_1m;
    float2 ray = (float2(pixel) + 0.5 - 0.5 * v.size.xy) * step;
    float2 plane = float2(dot(n, v.right.xyz), -dot(n, v.up.xyz));
    float facing = dot(plane, ray) - dot(n, v.back.xyz);

    // Project a pair of depth differences onto the receiver normal.
    // A smooth depth cutoff keeps distant silhouettes from darkening the surface.
    float2 gap[6], rise[6];
    float highest = 0;
    constexpr sampler edge(coord::pixel, filter::nearest, address::clamp_to_edge);
    #pragma clang loop unroll(full)
    for (int i = 0; i < 6; ++i) {
        float2 offset = round(arms[i] * radius);
        float2 center = float2(pixel) + 0.5;
        float2 z = v.near_distance / max(float2(depth.sample(edge, center - offset), depth.sample(edge, center + offset)), 1e-7);
        gap[i] = z - axial;
        rise[i] = facing * gap[i] + float2(-1, 1) * dot(plane * step, offset) * z;
        highest = max(highest, max(rise[i].x, rise[i].y));
    }
    // Below the bias every saturated term is zero. Leave a margin for
    // contraction and keep the original pair order for any possible hit.
    if (highest < 0.00599) return 1;
    float2 blocked = 0;
    #pragma clang loop unroll(full)
    for (int i = 0; i < 6; ++i) {
        float2 weight = saturate(1 - gap[i] * gap[i] * (1 / (0.26 * 0.26)));
        blocked += saturate((rise[i] - 0.006) * 14) * weight * weight;
    }
    return 1 - 0.06 * (blocked.x + blocked.y);
}

static inline float4 light_pixel(Full in, constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings,
                                 depth2d<float> depth, texture2d<float> normals, texture2d<float> tints, texture2d<float> skylight,
                                 constant SunShadowData& sun, SunShadowMaps maps, constant LightList& lamps, depth2d<float> lamp_map,
                                 constant FogData& fog, const device float* fog_levels, bool points_only, bool quads = false, bool static_points = false, bool bounded = false) {
    uint2 at = uint2(in.at.xy);
    float z = depth.read(at);
    float halo = quads ? 0.0 : settings.lamp_halo;
    if (z <= 0) {
        float3 d = normalize(point_at(v, in.at.xy, 1) - v.eye.xyz);
        float disc = smoothstep(0.99985, 0.99992, dot(d, v.sun.xyz));
        float3 sky = (static_points || settings.cloud_tint[0] >= 0) ? layered_sky(sky_colors, settings, d)
                    : clouded(v, sky_colors, settings, d, sky_to(v, sky_colors, d) + sky_colors.sun.rgb * 20 * disc);
        return float4(sky + lamp_halo(v, lamps, d, INFINITY, halo), 1);
    }
    float3 p = point_at(v, in.at.xy, z), n = normals.read(at).xyz;
    float dist = length(p - v.eye.xyz);
    Open sky = { float3(0), 1 };
    if (!points_only && !(settings.diffuse_lighting > 0 && settings.diffuse_ambient[0] >= 0 && settings.wetness == 0 && settings.snow_cover <= 0))
        sky = sky_filled(v, skylight, depth, normals, in.at.xy, p, n, dist);
    SurfacePoint surface = surface_point(p, n, tints.read(at));
    if (!points_only && (settings.diffuse_lighting <= 0 || surface.glows <= 0)) surface = weathered(settings, surface, sky.all);
    float contact = 1;
    if (static_points || (settings.diffuse_lighting > 0 && settings.contact_strength > 0))
        contact = (static_points || settings.contact_strength > 1) ? near_contact_light(depth, int2(at), v.near_distance / z, n, v)
            : mix(1.0, contact_light(depth, int2(at), v.near_distance / z, v), saturate(settings.contact_strength));
    float3 color = lit_color(v, sky_colors, settings, sun, maps, lamps, lamp_map, surface, sky, contact, points_only, static_points, bounded, skylight);
    color += lamp_halo(v, lamps, (p - v.eye.xyz) / dist, dist, halo);
    if (static_points) return float4(color, 1);
    return fogged(float4(color, 1), fog, fog_levels, p);
}

// Specialize the common lighting calculation for dry diffuse surfaces
// with point lights. Other scenes keep the full material path.
#define LIGHT_INPUTS Full in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, \
    depth2d<float> depth [[texture(0)]], texture2d<float> normals [[texture(1)]], texture2d<float> tints [[texture(2)]], \
    texture2d<float> skylight [[texture(3)]], SUN_ARGS, LAMP_ARGS, FOG_ARGS
fragment float4 light_fs(LIGHT_INPUTS) {
    return light_pixel(in, v, sky_colors, settings, depth, normals, tints, skylight, sun, SUN_SHADOW_MAPS, lamps, lamp_map, fog, fog_levels, false);
}
fragment float4 point_light_fs(LIGHT_INPUTS) {
    return light_pixel(in, v, sky_colors, settings, depth, normals, tints, skylight, sun, SUN_SHADOW_MAPS, lamps, lamp_map, fog, fog_levels, true);
}
fragment float4 point_surface_fs(LIGHT_INPUTS) {
    return light_pixel(in, v, sky_colors, settings, depth, normals, tints, skylight, sun, SUN_SHADOW_MAPS, lamps, lamp_map, fog, fog_levels, true, true);
}
// Same twelve contact samples and shadow filters. The CPU verifies
// these frame-wide choices once, before dispatching the fullscreen draw.
fragment float4 static_point_surface_fs(LIGHT_INPUTS) {
    return light_pixel(in, v, sky_colors, settings, depth, normals, tints, skylight, sun, SUN_SHADOW_MAPS, lamps, lamp_map, fog, fog_levels, true, true, true);
}
fragment float4 bounded_point_surface_fs(LIGHT_INPUTS) {
    return light_pixel(in, v, sky_colors, settings, depth, normals, tints, skylight, sun, SUN_SHADOW_MAPS, lamps, lamp_map, fog, fog_levels, true, true, true, true);
}
#undef LIGHT_INPUTS

// One range per 4x4 block. The cubic filter reaches two texels beyond
// either edge. Include one extra texel on each side for rounding.
// Gather at texel boundaries so each lookup covers a full 2x2 square.
fragment float2 sun_bounds_fs(Full in [[stage_in]], depth2d<float> map [[texture(0)]]) {
    constexpr sampler edge(filter::nearest, address::clamp_to_edge);
    float2 step = 1.0 / float2(map.get_width(), map.get_height());
    float2 start = floor(in.at.xy) * 4 - 2;
    float4 lo = 1, hi = 0;
    #pragma clang loop unroll(full)
    for (int y = 0; y < 5; ++y) {
        #pragma clang loop unroll(full)
        for (int x = 0; x < 5; ++x) {
            float4 depths = map.gather(edge, (start + float2(x, y) * 2) * step);
            lo = min(lo, depths);
            hi = max(hi, depths);
        }
    }
    return float2(min(min(lo.x, lo.y), min(lo.z, lo.w)), max(max(hi.x, hi.y), max(hi.z, hi.w)));
}

// Restrict the depth-limited Gaussian to its projected sphere. Bounds
// are projected from tangents, or conservatively clipped at the eye.
struct LampQuad { float4 at [[position]]; float3 delta [[flat]]; float3 energy [[flat]]; };

vertex LampQuad lamp_quad_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], constant LightList& lamps [[buffer(LAMP_SLOT)]], SETTINGS_ARGS) {
    constant LightData& lamp = lamps.all[k];
    float3 delta = lamp.position_range.xyz - v.eye.xyz;
    float3 energy = lamp.color.rgb * (settings.lamp_halo * lamps.night);
    float peak = max(max(abs(energy.x), abs(energy.y)), abs(energy.z));
    float z = -dot(delta, v.back.xyz);
    // Beyond one metre the broad Gaussian times 0.03 bounds both
    // terms. Keep the combined tail below 1e-6 linear intensity per lamp.
    float r = sqrt(max(1.0, log(max(1.0, 0.03 * 1e6 * peak)) / 1.8));
    if (peak <= 0 || z <= -r || lamp.is_omnidirectional < 0.5 || lamp.direction_cone.w != LIGHT_NO_CONE)
        return {float4(-2, -2, 0, 1), 0, 0};
    float2 p = float2(dot(delta, v.right.xyz), dot(delta, v.up.xyz));
    float2 lo, hi;
    float d = z * z - r * r;
    if (z > r && d > 0.0001) {
        float2 span = r * sqrt(p * p + d);
        lo = (p * z - span) * v.projection_scale / d;
        hi = (p * z + span) * v.projection_scale / d;
    } else {
        float2 q = abs(p);
        float2 span = r * sqrt(max(p * p + d, 0.0));
        float2 edge = (p * p - r * r) * v.projection_scale / max(q * z + span, 1e-6);
        lo = select(float2(-1), edge, p > r);
        hi = select(float2(1), -edge, p < -r);
    }
    float2 xy = clamp(select(lo, hi, bool2((i & 1) != 0, i >= 2)), -1.0, 1.0);
    return {float4(xy, 0, 1), float3(p.x, -p.y, z), energy};
}

fragment float4 lamp_quad_fs(LampQuad in [[stage_in]], constant View& v [[buffer(0)]], depth2d<float> depth [[texture(0)]], FOG_ARGS) {
    float z = depth.read(uint2(in.at.xy));
    float3 ray = float3((in.at.xy - 0.5 * v.size.xy) / v.pixels_per_meter_at_1m, 1);
    float inv = rsqrt(dot(ray, ray));
    ray *= inv;
    float along = dot(in.delta, ray);
    if (along < 0 || (along - 0.21) * z * inv > v.near_distance) return 0;
    float3 radial = in.delta - ray * along;
    float w = exp(-1.8 * dot(radial, radial)), w2 = w * w;
    float power = w * (0.029 + 0.128 * w2 * w2);
    if (fog.cols > 0 && z > 0) power *= 1 - fog_level(fog, fog_levels, point_at(v, in.at.xy, z));
    // Premultiplied alpha with zero alpha adds light without changing coverage.
    return float4(in.energy * power, 0);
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

#define FORWARD_FIELDS float4 at [[position]]; float3 p, n, color; float material [[flat]]; float opacity [[flat]]; float3 emissive [[flat]]; float4 flash [[flat]]; float2 mirror_flags [[flat]];
struct TransparentV { FORWARD_FIELDS float clip [[clip_distance]][1]; };
struct TransparentVIn { FORWARD_FIELDS };
#undef FORWARD_FIELDS

vertex TransparentV transparent_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& v [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS, FORWARD_CLIP_ARGS) {
    constant Stand& s = stands[shown[k]];
    TransparentV o;
    o.p = placed(s, bones, verts + i * 9, o.n);
    o.mirror_flags = plane.xz;
    o.clip[0] = plane.x * o.p.y + plane.y;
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

// A constant choice inside each arm keeps the static point filter
// independent of the general material and moving-shadow paths.
static inline float3 forward_light(constant View& v, constant SkyData& sky_colors, constant RenderSettings& settings,
                                   constant SunShadowData& sun, SunShadowMaps maps, constant LightList& lamps,
                                   depth2d<float> lamp_map, SurfacePoint surface, Open sky, float mode) {
    if (mode > 1) return lit_color(v, sky_colors, settings, sun, maps, lamps, lamp_map, surface, sky, 1.0, true, true);
    return lit_color(v, sky_colors, settings, sun, maps, lamps, lamp_map, surface, sky, 1.0, mode > 0);
}

fragment float4 transparent_fs(TransparentVIn in [[stage_in]], constant View& v [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS) {
    float3 n = normalize(in.n);
    if (in.mirror_flags.x > 0 && dot(n, in.p - v.eye.xyz) > 0) n = -n;
    Open sky = { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * n.y), 1 };
    float4 lit = float4(forward_light(v, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lamp_map, surface_point(in.p, n, float4(in.color, in.material)), sky, in.mirror_flags.y), 1);
    return fogged(with_instance_light(lit, instance_light(v, sky_colors, settings, last_exposure, in.p, in.emissive, in.flash)), fog, fog_levels, in.p) * in.opacity;
}

#define FORWARD_TEXTURED_FIELDS float4 at [[position]]; float3 position, normal, color; float2 uv; float material [[flat]]; float opacity [[flat]]; float3 emissive [[flat]]; float4 flash [[flat]]; float2 mirror_flags [[flat]];
struct TexturedTransparentVertex { FORWARD_TEXTURED_FIELDS float clip [[clip_distance]][1]; };
struct TexturedTransparentVertexIn { FORWARD_TEXTURED_FIELDS };
#undef FORWARD_TEXTURED_FIELDS

vertex TexturedTransparentVertex textured_transparent_vs(uint i [[vertex_id]], uint k [[instance_id]], constant View& view [[buffer(0)]], MODEL_ARGS, MODEL_TINT_ARGS, MODEL_TEXTURE_COORDINATE_ARGS, FORWARD_CLIP_ARGS) {
    constant Stand& instance = stands[shown[k]];
    TexturedTransparentVertex out;
    out.position = placed(instance, bones, verts + i * 9, out.normal);
    out.mirror_flags = plane.xz;
    out.clip[0] = plane.x * out.position.y + plane.y;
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

fragment float4 textured_transparent_fs(TexturedTransparentVertexIn in [[stage_in]], constant View& view [[buffer(0)]], SKY_ARGS, SETTINGS_ARGS, SUN_ARGS, LAMP_ARGS, FOG_ARGS, LAST_EXPOSURE_ARGS, MODEL_TEXTURE_ARGS) {
    float3 normal = normalize(in.normal);
    if (in.mirror_flags.x > 0 && dot(normal, in.position - view.eye.xyz) > 0) normal = -normal;
    Open sky = { mix(sky_colors.horizon.rgb, sky_colors.zenith.rgb, 0.5 + 0.5 * normal.y), 1 };
    SurfacePoint surface = surface_point(in.position, normal, textured_tint(model_texture, in.uv, float4(in.color, in.material)));
    float4 lit = float4(forward_light(view, sky_colors, settings, sun, SUN_SHADOW_MAPS, lamps, lamp_map, surface, sky, in.mirror_flags.y), 1);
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

// A centred Bayer threshold in encoded colour. The same rank on all three
// channels keeps greys neutral. The pattern stays fixed on the scene grid.
constant uint BAYER_RANKS[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };

static inline float3 display_levels(float3 color, uint2 pixel, constant RenderSettings& settings) {
    float steps = float(clamp(settings.color_levels, 2u, 256u) - 1u);
    float rank = BAYER_RANKS[(pixel.y % 4) * 4 + pixel.x % 4];
    float offset = saturate(settings.ordered_dither) * ((rank + 0.5) / 16 - 0.5);
    return saturate(floor(color * steps + 0.5 + offset) / steps);
}

// Narkowicz, "ACES Filmic Tone Mapping Curve" (2016), applied per channel.
static inline float3 film_fit(float3 light) {
    float3 x = max(light, 0.0);
    return saturate((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14));
}

static inline float4 display_pixel(float3 c, uint2 pixel, float2 position, constant RenderSettings& settings) {
    c = to_srgb(settings.film_curve == 1 ? film_fit(c) : fits(c));
    if (settings.color_levels != 0) return float4(display_levels(c, pixel, settings), 1);
    return float4(c + (hash21(position) - 0.5) / 255, 1);
}

fragment float4 show_fs(Full in [[stage_in]], constant View& v [[buffer(0)]], SETTINGS_ARGS, OUTPUT_ARGS,
                        texture2d<float> light [[texture(0)]], texture2d<float> halos [[texture(1)]], texture2d<float> exposure [[texture(2)]]) {
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = in.at.xy * out.zw;
    uint2 pixel = uint2(in.at.xy);
    if (settings.color_levels != 0) {
        pixel = min(uint2(uv * v.size.xy), uint2(v.size.xy) - 1u);
        uv = (float2(pixel) + 0.5) * v.size.zw;
    }
    float3 c = settings.color_levels != 0 || all(out.xy == v.size.xy) ? light.read(pixel).rgb : grown(light, uv);
    if (settings.halo_strength != 0) c = mix(c, halos.sample(s, uv).rgb, settings.halo_strength);
    return display_pixel(c * settings.exposure * exposure.read(uint2(0)).r, pixel, in.at.xy, settings);
}

struct TileDisplay { float4 color [[color(1)]]; };

// Fetch the half-float result after the ordinary lake blend. This path
// only runs at native size with fixed exposure and no halo sampling.
fragment TileDisplay tile_show_fs(Full in [[stage_in]], SETTINGS_ARGS, float4 light [[color(0)]]) {
    return TileDisplay{display_pixel(light.rgb * settings.exposure, uint2(in.at.xy), in.at.xy, settings)};
}
