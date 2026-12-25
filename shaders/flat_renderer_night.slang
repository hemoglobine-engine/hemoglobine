// The stars and the moon. They add their light to the sky behind the picture. flat_renderer_night.metal holds the same: change both.
#include "flat_renderer_data.slang"
#include "flat_renderer_sky.slang"

// `NightSky.draw` binds them. tools/night_sky.py says what the two numbers of a star hold.
[[vk::binding(2, 0)]] StructuredBuffer<uint2> stars : register(t2);

static const float2 QUAD_CORNERS[6] = { float2(-1, -1), float2(1, -1), float2(1, 1), float2(-1, -1), float2(1, 1), float2(-1, 1) };
static const float4 NOWHERE = float4(2, 2, 0, 1);

// Something endlessly far away. The depth 0 lies behind everything that has been drawn.
[ForceInline] float4 far_clip(float3 direction) { float4 clip = view.clip[0] * direction.x + view.clip[1] * direction.y + view.clip[2] * direction.z; return float4(clip.xy, 0, clip.w); }

// What the clouds and the air leave of the light of a star.
[ForceInline] float3 light_through_sky(float3 direction) {
    float height = camera_height();
    float3 light = transmittance_to_top(height, direction.y) * (disc_above_horizon(height, direction.y, 0.1 * SUN_RADIUS) * (1 - 0.92 * air.night_light.w));
    return has_clouds(direction) ? light * (1 - clouds_at(direction, view.pixels_per_meter_at_1m).density) : light;
}

struct StarVertex { float4 at : SV_Position; float2 place : PLACE; nointerpolation float3 light : LIGHT; };

[shader("vertex")]
StarVertex star_vs(uint vertex_id : SV_VulkanVertexID) {
    uint2 star = stars[vertex_id / 6];
    float turn = (star.x & 0xffff) / 65536.0 * 6.2831853, height = (int(star.x) >> 16) / 32767.0 * 1.5707963, magnitude = 0.04 * (star.y & 0xff) - 1.6;
    float3 color = float3(star.y >> 8 & 0xff, star.y >> 16 & 0xff, star.y >> 24) / 255;
    float3 place = float3(cos(height) * cos(turn), cos(height) * sin(turn), sin(height));
    float3 direction = float3(dot(night.star_rows[0].xyz, place), dot(night.star_rows[1].xyz, place), dot(night.star_rows[2].xyz, place));
    StarVertex out;
    out.at = NOWHERE;
    out.place = 0;
    out.light = 0;
    if (direction.y < -0.01 || length(direction - air.moon.xyz) < air.moon.w || magnitude > night.star_limit) return out;
    // The faintest star that the eye can see is as bright as the sky behind it. The eye sees nothing of a star that is fainter.
    float3 through = light_through_sky(direction);
    float strength = pow(10.0, 0.4 * (night.star_limit - magnitude)) * dot(through, float3(0.2126, 0.7152, 0.0722)) - 1;
    float4 clip = far_clip(direction);
    if (strength <= 0 || clip.w <= 0) return out;
    // A star gives the light of one point of the window, and spreads it like a bell. A bell that is narrower than a pixel would flicker. No source for its width.
    float width = max(0.5 * view.pixels_per_point, 0.5);
    out.place = QUAD_CORNERS[vertex_id % 6] * 3;
    out.at = float4(clip.xy + out.place * width * 2 * view.size.zw * clip.w, clip.zw);
    out.light = color / dot(color, float3(0.2126, 0.7152, 0.0722)) * night.star_light * strength * view.pixels_per_point * view.pixels_per_point / (6.2831853 * width * width);
    return out;
}

[shader("fragment")]
float4 star_fs(StarVertex in) : SV_Target { return float4(in.light * exp(-0.5 * dot(in.place, in.place)), 0); }

// Slot 51 of the range of the atmosphere.
[[vk::binding(51, 1)]] Texture2D<float4> moon_picture : register(t51);

struct MoonVertex { float4 at : SV_Position; float2 place : PLACE; };

[shader("vertex")]
MoonVertex moon_vs(uint vertex_id : SV_VulkanVertexID) {
    MoonVertex out;
    // A little more than the disc, for its soft edge.
    out.place = QUAD_CORNERS[vertex_id] * 1.2;
    out.at = far_clip(air.moon.xyz + (night.moon_right.xyz * out.place.x + night.moon_up.xyz * out.place.y) * air.moon.w);
    return out;
}

// The dust of the moon throws light back by the law of Lommel and Seeliger, which makes a full moon as bright at its edge as in its middle.
[shader("fragment")]
float4 moon_fs(MoonVertex in) : SV_Target {
    float2 picture = 0.5 + float2(0.5, -0.5) * in.place, picture_step_x = ddx(picture), picture_step_y = ddy(picture);
    float distance = length(in.place), edge = 2 * length(picture_step_x), inside = 1 - smoothstep(1 - edge, 1 + edge, distance);
    if (inside <= 0) return 0;
    float2 place = in.place / max(distance, 1.0);
    float toward = sqrt(max(1 - dot(place, place), 0.0));
    float3 normal = night.moon_right.xyz * place.x + night.moon_up.xyz * place.y - air.moon.xyz * toward;
    float to_sun = max(dot(normal, night.sun_from_moon.xyz), 0.0);
    float3 direction = normalize(air.moon.xyz + (night.moon_right.xyz * in.place.x + night.moon_up.xyz * in.place.y) * air.moon.w);
    float3 color = sample_sharp(moon_picture, picture, picture_step_x, picture_step_y).rgb;
    return float4(color * light_through_sky(direction) * (night.moon_brightness * inside * 2 * to_sun / max(to_sun + toward, 1e-3)), 0);
}
