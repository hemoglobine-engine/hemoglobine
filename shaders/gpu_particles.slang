#include "flat_renderer_surface.slang"

// As in water_waves.slang, the PCG hash from Jarzynski and Olano (2020).
[ForceInline] float particle_random(uint k) {
    uint state = k * 747796405u + 2891336453u;
    uint word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return (float(((word >> 22u) ^ word) >> 9) + 0.5) / 4194304.0 - 1;
}

[ForceInline] float3 jitter3(uint seed) {
    return float3(particle_random(seed), particle_random(seed + 1), particle_random(seed + 2));
}

[ForceInline] GpuMote spawn_mote(uint number) {
    // The bursts carry cumulative end indices. The CPU never visits a particle.
    uint first = 0, last = tick.bursts - 1;
    while (first < last) {
        uint middle = (first + last) / 2;
        if (number < bursts[middle].limit) last = middle;
        else first = middle + 1;
    }
    GpuSpawn b = bursts[first];
    uint seed = b.seed + number * 6;
    GpuMote p;
    p.position_age = float4(b.origin_spread.xyz + b.origin_spread.w * jitter3(seed), 0);
    p.velocity_life = float4(b.velocity_life.xyz + b.jitter.xyz * jitter3(seed + 3), b.velocity_life.w);
    p.acceleration_drag = b.acceleration_drag;
    p.tint = b.tint;
    p.size = b.size;
    p.opacity_bounce = b.opacity_bounce;
    p.glow_soft = b.glow_soft;
    return p;
}

// The three keys follow effects.LifeCurve.sample.
[ForceInline] float particle_curve(float3 keys, float t) {
    return t < 0.5 ? lerp(keys.x, keys.y, 2 * t) : lerp(keys.y, keys.z, 2 * t - 1);
}

// A visible opaque pixel gives one local contact plane. Skip a surface already
// in front of the old centre, so occlusion alone does not pull particles forward.
[ForceInline] void collide(inout GpuMote p, float3 before, float radius) {
    float4 clip = to_clip(p.position_age.xyz);
    if (clip.w < view.near_distance || any(abs(clip.xy) >= clip.w)) return;
    uint2 pixel = min(uint2((clip.xy / clip.w * float2(0.5, -0.5) + 0.5) * view.size.xy), uint2(view.size.xy) - 1);
    float depth = surface_depth[pixel];
    float3 normal = surface_normal[pixel].xyz;
    if (depth <= 0 || dot(normal, normal) < 0.01) return;
    normal = normalize(normal);
    float3 hit = point_at(float2(pixel) + 0.5, depth);
    float gap = dot(p.position_age.xyz - hit, normal);
    float speed = dot(p.velocity_life.xyz, normal);
    if (gap >= radius || speed >= 0 || dot(before - hit, normal) < -radius) return;
    p.position_age.xyz += normal * (radius - gap);
    p.velocity_life.xyz -= normal * ((1 + p.opacity_bounce.w) * speed);
}

[shader("compute")]
[numthreads(128, 1, 1)]
void particle_simulate_cs(uint3 id : SV_DispatchThreadID) {
    uint slot = id.x;
    uint number = (slot + tick.capacity - tick.start) & (tick.capacity - 1);
    GpuMote p = {};
    if (number < tick.births) p = spawn_mote(number);
    else if (tick.reset == 0) p = states[slot];
    uint key = 0;
    if (p.velocity_life.w > 0) {
        p.position_age.w += tick.elapsed;
        if (p.position_age.w >= p.velocity_life.w) p.velocity_life.w = 0;
        else {
            float3 before = p.position_age.xyz;
            float3 old_velocity = p.velocity_life.xyz;
            float dt = tick.elapsed;
            float drag = p.acceleration_drag.w;
            float factor = drag * dt > 0.0001 ? (1 - exp(-drag * dt)) / drag : dt;
            p.velocity_life.xyz += (p.acceleration_drag.xyz - drag * old_velocity) * factor;
            p.position_age.xyz += (old_velocity + p.velocity_life.xyz) * (dt * 0.5);
            float radius = particle_curve(p.size.xyz, p.position_age.w / p.velocity_life.w);
            if (p.opacity_bounce.w >= 0 && dt > 0) collide(p, before, radius);
            float4 clip = to_clip(p.position_age.xyz);
            if (clip.w >= view.near_distance && radius > 0 && all(abs(clip.xy) < clip.w + radius * view.projection_scale.xy))
                key = asuint(clip.w);
        }
    }
    states[slot] = p;
    sorted_keys[slot] = uint2(key, slot);
}

// Batcher, Sorting networks and their applications (1968). Depth is positive,
// so the float bits sort numerically. Equal depths keep a stable pool order.
groupshared uint2 block_keys[SORT_BLOCK];

[ForceInline] uint pair_start(uint lane, uint stride) {
    return (lane / stride) * 2 * stride + lane % stride;
}

[ForceInline] bool exchange(uint2 a, uint2 b, uint index, uint stage) {
    bool first = a.x > b.x || (a.x == b.x && a.y < b.y);
    return first != ((index & stage) == 0);
}

// Sort blocks independently, then finish each merge in group memory once its
// compare distance is below a block. All lanes execute the same barriers.
[shader("compute")]
[numthreads(128, 1, 1)]
void particle_block_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) {
    uint base = group.x * SORT_BLOCK;
    block_keys[lane] = sorted_keys[base + lane];
    block_keys[lane + SORT_BLOCK / 2] = sorted_keys[base + lane + SORT_BLOCK / 2];
    GroupMemoryBarrierWithGroupSync();
    uint start = tick.stage == 0 ? 2 : tick.stage;
    uint end = tick.stage == 0 ? SORT_BLOCK : tick.stage;
    for (uint stage = start; stage <= end; stage *= 2) {
        for (uint stride = min(stage, SORT_BLOCK) / 2; stride > 0; stride /= 2) {
            uint i = pair_start(lane, stride);
            uint2 a = block_keys[i], b = block_keys[i + stride];
            if (exchange(a, b, base + i, stage)) {
                block_keys[i] = b;
                block_keys[i + stride] = a;
            }
            GroupMemoryBarrierWithGroupSync();
        }
    }
    sorted_keys[base + lane] = block_keys[lane];
    sorted_keys[base + lane + SORT_BLOCK / 2] = block_keys[lane + SORT_BLOCK / 2];
}

[shader("compute")]
[numthreads(128, 1, 1)]
void particle_merge_cs(uint3 id : SV_DispatchThreadID) {
    uint i = pair_start(id.x, tick.stride);
    uint2 a = sorted_keys[i], b = sorted_keys[i + tick.stride];
    if (exchange(a, b, i, tick.stage)) {
        sorted_keys[i] = b;
        sorted_keys[i + tick.stride] = a;
    }
}

// Dead and culled particles have key zero. Find the first one on the GPU.
[shader("compute")]
[numthreads(1, 1, 1)]
void particle_count_cs() {
    uint first = 0, end = tick.capacity;
    while (first < end) {
        uint mid = (first + end) / 2;
        if (sorted_keys[mid].x == 0) end = mid;
        else first = mid + 1;
    }
    draw_args[0] = 4;
    draw_args[1] = first;
    draw_args[2] = 0;
    draw_args[3] = 0;
}

#include "flat_renderer_lighting.slang"
#include "flat_renderer_fog.slang"
#include "probe_light.slang"

struct ParticleFragment {
    float4 position : SV_Position;
    float2 offset : OFFSET;
    float3 world : WORLD;
    nointerpolation float4 tint : COLOR;
    nointerpolation float2 glow_soft : GLOW_SOFT;
};

[shader("vertex")]
ParticleFragment particle_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    GpuMote p = particles[draw_order[instance_id].y];
    float t = p.position_age.w / p.velocity_life.w;
    float radius = particle_curve(p.size.xyz, t);
    ParticleFragment out;
    out.offset = float2((vertex_id & 1) ? 1 : -1, (vertex_id & 2) ? 1 : -1);
    out.world = p.position_age.xyz + radius * (out.offset.x * view.right.xyz + out.offset.y * view.up.xyz);
    out.position = to_clip(out.world);
    out.tint = float4(p.tint.rgb, particle_curve(p.opacity_bounce.xyz, t));
    out.glow_soft = float2(particle_curve(p.glow_soft.xyz, t), p.glow_soft.w);
    return out;
}

// A rough dielectric takes the diffuse environment probe as well as the sun
// and the lamp cluster at the fragment's world position.
[ForceInline] float3 particle_light(float3 world, float3 normal, float3 tint, float glow) {
    SurfacePoint surface = { world, normal, tint, 1, 1, 0, glow, REFLECTANCE_OF_GLASS, true };
    return lit_color(surface, open_sky_over(normal), 0, float2(1), probe_indirect(world, normal));
}

[shader("fragment")]
float4 particle_fs(ParticleFragment in) : SV_Target {
    float distance2 = dot(in.offset, in.offset);
    if (distance2 >= 1 || in.tint.a <= 0) discard;
    float opacity = in.tint.a * (1 - smoothstep(0, 1, distance2));
    float depth = surface_depth[uint2(in.position.xy)];
    if (depth > 0 && in.glow_soft.y > 0) {
        float gap = view.near_distance / depth - view_depth(in.world);
        opacity *= saturate(gap / in.glow_soft.y);
    }
    if (opacity <= 0) discard;
    float3 normal = view.right.xyz * in.offset.x + view.up.xyz * in.offset.y + view.back.xyz * sqrt(saturate(1 - distance2));
    float3 color = particle_light(in.world, normal, in.tint.rgb, in.glow_soft.x);
    return fogged(float4(color * opacity, opacity), in.world);
}
