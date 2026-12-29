// The light of a lamp that the air around it throws to the eye. Each lamp gets one square that faces the eye, so a lamp costs only the pixels around it.
#include "flat_renderer_lamps.slang"
#include "flat_renderer_mist.slang"

// The glow is a wide Gaussian and a narrow one, which is the fifth power of the wide one: a bright heart in a soft ring. No source for the numbers.
static const float GLOW_FALLOFF = 1.8, WIDE_GLOW = 0.029, NARROW_GLOW = 0.128;
// Here the wide one is down to a five hundredth.
static const float GLOW_RADIUS = 1.86;
// The square stands this much nearer to the eye than the lamp, so that the bowl or the post of the lamp does not cut it. No source.
static const float GLOW_NEARER = 0.21;

struct LampGlowVertex { float4 at : SV_Position; float3 position : POSITION; nointerpolation float3 lamp : LAMP; nointerpolation float3 color : COLOR; };

[shader("vertex")]
LampGlowVertex lamp_glow_vs(uint i : SV_VulkanVertexID, uint k : SV_VulkanInstanceID) {
    LightData lamp = lamp_rows[k];
    LampGlowVertex out = { float4(0, 0, 0, 1), float3(0), lamp.position_range.xyz, lamp.color.rgb };
    float3 way = lamp.position_range.xyz - view.eye.xyz;
    float distance = length(way), nearest = 1.5 * view.near_distance;
    // The light of a cone goes only one way, and a lamp behind the eye glows for nobody.
    if (!receives_lamp(lamp, false) || lamp.panel.w != 0 || lamp.direction_cone.w != LIGHT_NO_CONE || dot(way, view.back.xyz) > -nearest) return out;
    way /= distance;
    float3 right = normalize(cross(way, abs(way.y) > 0.99 ? float3(1, 0, 0) : float3(0, 1, 0))), up = cross(right, way);
    float2 corner = float2(i == 1 || i == 2 || i == 4 ? 1 : -1, i == 2 || i == 4 || i == 5 ? 1 : -1);
    out.position = view.eye.xyz + way * max(distance - GLOW_NEARER, nearest) + (right * corner.x + up * corner.y) * GLOW_RADIUS;
    out.at = to_clip(out.position);
    return out;
}

[shader("fragment")]
float4 lamp_glow_fs(LampGlowVertex in) : SV_Target {
    float3 to_lamp = in.lamp - view.eye.xyz, ray = normalize(in.position - view.eye.xyz), aside = to_lamp - ray * dot(to_lamp, ray);
    float wide = exp(-GLOW_FALLOFF * dot(aside, aside)), square = wide * wide;
    float3 glow = in.color * (settings.lamp_glow * lamps.night * wide * (WIDE_GLOW + NARROW_GLOW * square * square));
    // Its edge ends softly. The alpha stays as it is, as for all light that is only added.
    return float4(misted(in.lamp, float4(glow * saturate((wide - 0.002) * 100), 0)), 0);
}
