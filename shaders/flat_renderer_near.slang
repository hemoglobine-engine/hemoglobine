// Horizon integration from Jimenez et al., Practical Real-Time Strategies for
// Accurate Indirect Occlusion, equations 9–10. Two rotating slices at half size.
// No source for the sampling budget, rejection distances or history weights.
#include "flat_renderer_motion.slang"
#include "fullscreen.slang"

struct NearLight { float radius; float reach; float phase; float history; };
[[vk::binding(28, 0)]] ConstantBuffer<NearLight> near_light : register(b28);
[[vk::binding(56, 1)]] Texture2D<float4> last_near_light : register(t56);
[[vk::binding(57, 1)]] Texture2D<float4> local_visibility : register(t57);

static const float NEAR_PI = 3.14159265;

float search_horizon(float3 p, float3 to_eye, float2 pixel, float2 axis, float reach, float limit) {
    float best = -1;
    for (int i = 1; i <= 4; ++i) {
        float2 next = floor(pixel + axis * max(1.0, reach * (i * i / 16.0))) + 0.5;
        if (any(next < 0) || any(next >= view.size.xy)) break;
        float z = surface_depth[uint2(next)];
        if (z <= 0) continue;
        float3 d = point_at(next, z) - p;
        float r2 = dot(d, d);
        if (r2 < 1e-9 || r2 > limit * limit) continue;
        float cosine = dot(d, to_eye) * rsqrt(r2);
        best = max(best, lerp(cosine, -1.0, smoothstep(0.25, 1.0, r2 / (limit * limit))));
    }
    return acos(clamp(best, -1.0, 1.0));
}

float arc_light(float h, float tilt) {
    return 0.25 * (cos(tilt) + 2 * h * sin(tilt) - cos(2 * h - tilt));
}

float visible_arc(float3 p, float3 n, float2 pixel, float radius, float angle) {
    float3 v = normalize(view.eye.xyz - p);
    float2 axis = float2(cos(angle), sin(angle));
    float3 tangent = axis.x * view.right.xyz - axis.y * view.up.xyz;
    tangent = normalize(tangent - dot(tangent, v) * v);
    float2 projected = float2(dot(n, v), dot(n, tangent));
    float weight = length(projected);
    if (weight < 1e-5) return 0;
    float tilt = atan2(projected.y, max(0.0, projected.x));
    float scale = 0.5 * view.projection_scale.y * view.size.y / max(view.near_distance, view_depth(p));
    float pixels = min(48.0, scale * radius);
    float a = search_horizon(p, v, pixel, -axis, pixels, radius);
    float b = search_horizon(p, v, pixel, axis, pixels, radius);
    a = max(-a, tilt - NEAR_PI / 2);
    b = min(b, tilt + NEAR_PI / 2);
    return weight * (arc_light(a, tilt) + arc_light(b, tilt));
}

float contact_light(float3 p, float3 n, float reach) {
    if (reach <= 0 || dot(n, view.sun.xyz) <= 0) return 1;
    float bias = max(0.001, view_depth(p) / (view.projection_scale.y * view.size.y));
    for (int step = 1; step <= 8; ++step) {
        float t = step / 8.0;
        float4 clip = to_clip(p + bias * n + view.sun.xyz * (t * reach));
        if (clip.w <= view.near_distance) break;
        float2 uv = clip.xy / clip.w * float2(0.5, -0.5) + 0.5;
        if (any(uv < 0) || any(uv >= 1)) break;
        float z = surface_depth[uint2(uv * view.size.xy)];
        float gap = clip.w - distance_of(z);
        if (gap > bias && gap < 0.2 * reach) return smoothstep(0.65, 1.0, t);
    }
    return 1;
}

[shader("fragment")]
float4 nearby_light_fs(Full input) : SV_Target {
    uint2 cell = min(uint2(input.at.xy) * 2, uint2(view.size.xy) - 1);
    float2 pixel = float2(cell) + 0.5;
    float z = surface_depth[cell];
    if (z <= 0) return float4(1, 1, 0, 0);
    float3 p = point_at(pixel, z), n = surface_normal[cell].xyz;
    if (dot(n, n) < 1e-5) return float4(1, 1, 0, 0);
    n = normalize(n);
    float ambient = 1;
    if (near_light.radius > 0) {
        float phase = frac(near_light.phase + dot(float2(cell / 2), float2(0.25, 0.5)));
        float angle = phase * NEAR_PI;
        ambient = saturate(0.5 * (visible_arc(p, n, pixel, near_light.radius, angle)
            + visible_arc(p, n, pixel, near_light.radius, angle + NEAR_PI / 2)));
    }
    float2 value = float2(ambient, contact_light(p, n, near_light.reach));
    float age = 1;
    uint flags = uint(round(surface_material[cell].a * 255));
    if (near_light.history > 0 && (flags & (SURFACE_HAS_MOTION | SURFACE_STANDS_STILL)) != 0) {
        float3 before = place_before(p);
        float2 uv = (pixel - view.jitter) * view.size.zw;
        if ((flags & SURFACE_HAS_MOTION) != 0) uv -= surface_motion[cell];
        else if (before.z > 0) uv = before.xy / before.z * float2(0.5, -0.5) + 0.5;
        if (before.z > 0 && all(uv >= 0) && all(uv < 1)) {
            uint w, h;
            last_near_light.GetDimensions(w, h);
            float4 old = last_near_light[uint2(uv * float2(w, h))];
            if (old.w > 0 && abs(old.z - before.z) < max(0.01, before.z * 0.02)) {
                age = min(8.0, old.w + 1);
                value = lerp(old.xy, value, float2(1 / age, max(0.5, 1 / age)));
            }
        }
    }
    return float4(value, distance_of(z), age);
}

// At a silhouette the background must contribute no shadow to the foreground.
[ForceInline] float2 nearby_visibility(float2 pixel, float z) {
    if (near_light.radius <= 0 && near_light.reach <= 0) return 1;
    float2 small = (pixel - 0.5) * 0.5;
    float distance = distance_of(z);
    uint w, h;
    local_visibility.GetDimensions(w, h);
    float2 sum = 0;
    float total = 0;
    for (int i = 0; i < 4; i++) {
        float2 corner = floor(small) + float2(i & 1, i >> 1);
        float4 sample = local_visibility[uint2(min(corner, float2(w - 1, h - 1)))];
        float2 weights = 1 - abs(corner - small);
        float weight = weights.x * weights.y * saturate(1 - abs(sample.z - distance) / max(0.01, 0.04 * distance));
        sum += sample.xy * weight;
        total += weight;
    }
    return total > 0 ? sum / total : float2(1);
}
