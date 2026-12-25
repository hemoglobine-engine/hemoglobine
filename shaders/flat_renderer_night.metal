// The stars and the moon. They add their light to the sky behind the picture. flat_renderer_night.slang holds the same, and serves where there is slangc or its text in the cache: change both.
#include "flat_renderer_data.metal"
#include "flat_renderer_sky.metal"

constexpr sampler moon_sampler(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(8));

constant float2 QUAD_CORNERS[6] = { float2(-1, -1), float2(1, -1), float2(1, 1), float2(-1, -1), float2(1, 1), float2(-1, 1) };
constant float4 NOWHERE = float4(2, 2, 0, 1);

// Something endlessly far away. The depth 0 lies behind everything that has been drawn.
static inline float4 far_clip(constant View& view, float3 direction) { float4 clip = view.clip[0] * direction.x + view.clip[1] * direction.y + view.clip[2] * direction.z; return float4(clip.xy, 0, clip.w); }

// What the clouds and the air leave of the light of a star.
static inline float3 light_through_sky(constant View& view, constant AirData& air_data, texture2d<float> transmittance_table, constant RenderSettings& settings, float3 direction) {
    float height = camera_height(view, air_data);
    float3 light = transmittance_to_top(transmittance_table, height, direction.y) * (disc_above_horizon(height, direction.y, 0.1 * SUN_RADIUS) * (1 - 0.92 * air_data.night_light.w));
    return has_clouds(settings, direction) ? light * (1 - clouds_at(view, settings, direction).density) : light;
}

struct StarVertex { float4 at [[position]]; float2 place; float3 light [[flat]]; };

vertex StarVertex star_vs(uint vertex_id [[vertex_id]], constant View& view [[buffer(0)]], constant AirData& air_data [[buffer(25)]], NIGHT_ARGS, const device uint2* stars [[buffer(2)]], texture2d<float> transmittance_table [[texture(50)]], SETTINGS_ARGS) {
    uint2 star = stars[vertex_id / 6];
    float turn = (star.x & 0xffff) / 65536.0 * 6.2831853, height = (int(star.x) >> 16) / 32767.0 * 1.5707963, magnitude = 0.04 * (star.y & 0xff) - 1.6;
    float3 color = float3(star.y >> 8 & 0xff, star.y >> 16 & 0xff, star.y >> 24) / 255;
    float3 place = float3(cos(height) * cos(turn), cos(height) * sin(turn), sin(height));
    float3 direction = float3(dot(night.star_rows[0].xyz, place), dot(night.star_rows[1].xyz, place), dot(night.star_rows[2].xyz, place));
    StarVertex out;
    out.at = NOWHERE;
    out.place = 0;
    out.light = 0;
    if (direction.y < -0.01 || length(direction - air_data.moon.xyz) < air_data.moon.w || magnitude > night.star_limit) return out;
    // The faintest star that the eye can see is as bright as the sky behind it. The eye sees nothing of a star that is fainter.
    float3 through = light_through_sky(view, air_data, transmittance_table, settings, direction);
    float strength = pow(10.0, 0.4 * (night.star_limit - magnitude)) * dot(through, float3(0.2126, 0.7152, 0.0722)) - 1;
    float4 clip = far_clip(view, direction);
    if (strength <= 0 || clip.w <= 0) return out;
    // A star gives the light of one point of the window, and spreads it like a bell. A bell that is narrower than a pixel would flicker. No source for its width.
    float width = max(0.5 * view.pixels_per_point, 0.5);
    out.place = QUAD_CORNERS[vertex_id % 6] * 3;
    out.at = float4(clip.xy + out.place * width * 2 * view.size.zw * clip.w, clip.zw);
    out.light = color / dot(color, float3(0.2126, 0.7152, 0.0722)) * night.star_light * strength * view.pixels_per_point * view.pixels_per_point / (6.2831853 * width * width);
    return out;
}

fragment float4 star_fs(StarVertex in [[stage_in]]) { return float4(in.light * exp(-0.5 * dot(in.place, in.place)), 0); }

struct MoonVertex { float4 at [[position]]; float2 place; };

vertex MoonVertex moon_vs(uint vertex_id [[vertex_id]], constant View& view [[buffer(0)]], constant AirData& air_data [[buffer(25)]], NIGHT_ARGS) {
    MoonVertex out;
    // A little more than the disc, for its soft edge.
    out.place = QUAD_CORNERS[vertex_id] * 1.2;
    out.at = far_clip(view, air_data.moon.xyz + (night.moon_right.xyz * out.place.x + night.moon_up.xyz * out.place.y) * air_data.moon.w);
    return out;
}

// The dust of the moon throws light back by the law of Lommel and Seeliger, which makes a full moon as bright at its edge as in its middle.
fragment float4 moon_fs(MoonVertex in [[stage_in]], constant View& view [[buffer(0)]], constant AirData& air_data [[buffer(25)]], NIGHT_ARGS, texture2d<float> transmittance_table [[texture(50)]], SETTINGS_ARGS, texture2d<float> moon_picture [[texture(51)]]) {
    float2 picture = 0.5 + float2(0.5, -0.5) * in.place, picture_step_x = dfdx(picture), picture_step_y = dfdy(picture);
    float distance = length(in.place), edge = 2 * length(picture_step_x), inside = 1 - smoothstep(1 - edge, 1 + edge, distance);
    if (inside <= 0) return 0;
    float2 place = in.place / max(distance, 1.0);
    float toward = sqrt(max(1 - dot(place, place), 0.0));
    float3 normal = night.moon_right.xyz * place.x + night.moon_up.xyz * place.y - air_data.moon.xyz * toward;
    float to_sun = max(dot(normal, night.sun_from_moon.xyz), 0.0);
    float3 direction = normalize(air_data.moon.xyz + (night.moon_right.xyz * in.place.x + night.moon_up.xyz * in.place.y) * air_data.moon.w);
    float3 color = moon_picture.sample(moon_sampler, picture, gradient2d(picture_step_x, picture_step_y)).rgb;
    return float4(color * light_through_sky(view, air_data, transmittance_table, settings, direction) * (night.moon_brightness * inside * 2 * to_sun / max(to_sun + toward, 1e-3)), 0);
}
