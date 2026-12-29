#include "weather.slang"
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

// One number from -1 to 1 for each lattice point. The multiplier is that of modules/foundation/rand/hashed_random.blood:23.
// The way of joining the three numbers: no source
[ForceInline] float lattice_random(int3 cell) {
    return particle_random(uint(cell.x) + 0x9E3779B9u * (uint(cell.y) + 0x9E3779B9u * uint(cell.z)));
}

// Value noise from -1 to 1 with the fade of Perlin, "Improving Noise" (2002), as in clouds.slang.
[ForceInline] float air_noise(float3 point) {
    float3 corner = floor(point), f = point - corner;
    f = f * f * f * (f * (f * 6 - 15) + 10);
    int3 c = int3(corner);
    float low = lerp(lerp(lattice_random(c), lattice_random(c + int3(1, 0, 0)), f.x), lerp(lattice_random(c + int3(0, 1, 0)), lattice_random(c + int3(1, 1, 0)), f.x), f.y);
    float high = lerp(lerp(lattice_random(c + int3(0, 0, 1)), lattice_random(c + int3(1, 0, 1)), f.x), lerp(lattice_random(c + int3(0, 1, 1)), lattice_random(c + int3(1, 1, 1)), f.x), f.y);
    return lerp(low, high, f.z);
}

// Bridson, Hourihan and Nordenstam, "Curl-Noise for Procedural Fluid Flow" (SIGGRAPH 2007), sections 2.1 and 2.2:
// the velocity is the curl of a potential, so it has no divergence. The three parts of the potential are one noise at large offsets.
// The values of the offsets: no source
[ForceInline] float3 air_potential(float3 point) {
    return float3(air_noise(point), air_noise(point + float3(31.4, 47.9, 12.7)), air_noise(point + float3(-19.1, 5.3, 71.2)));
}

// The same paper takes the derivatives as differences over a very small step.
[ForceInline] float3 curl_noise(float3 point) {
    const float step = 0.01; // in lattice cells. no source
    float3 dx = (air_potential(point + float3(step, 0, 0)) - air_potential(point - float3(step, 0, 0))) / (2 * step);
    float3 dy = (air_potential(point + float3(0, step, 0)) - air_potential(point - float3(0, step, 0))) / (2 * step);
    float3 dz = (air_potential(point + float3(0, 0, step)) - air_potential(point - float3(0, 0, step))) / (2 * step);
    return float3(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x);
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
    // Soft distance is nonnegative. Preserve its full magnitude and use
    // its sign bit for smoke, including particles with no depth fade.
    p.glow_soft.w = asfloat(asuint(abs(b.glow_soft.w)) | (b.jitter.w > 0 ? 0x80000000u : 0u));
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
            // The drag pulls a mote toward the air. The swirls rise at their own speed, so one turns over in eddy size / speed.
            float3 air = tick.wind.xyz;
            if (tick.field[0].w > 0) {
                air.y = 0;
                air.xz = wind_at(tick.field, before.xz);
            }
            if (p.tint.w > 0) air += p.tint.w * curl_noise((p.position_age.xyz - float3(0, p.tint.w * view.time, 0)) * abs(p.size.w));
            p.velocity_life.xyz += (p.acceleration_drag.xyz + drag * (air - old_velocity)) * factor;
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
    // Signed kind (ribbon +1, smoke -1, round 0), fractional age, random phase.
    nointerpolation float3 shape : SHAPE;
};

[shader("vertex")]
ParticleFragment particle_vs(uint vertex_id : SV_VulkanVertexID, uint instance_id : SV_VulkanInstanceID) {
    GpuMote p = particles[draw_order[instance_id].y];
    float t = p.position_age.w / p.velocity_life.w;
    float radius = particle_curve(p.size.xyz, t);
    ParticleFragment out;
    out.offset = float2((vertex_id & 1) ? 1 : -1, (vertex_id & 2) ? 1 : -1);
    float2 offset = radius * out.offset;
    out.shape = 0;
    if (p.size.w < 0) {
        // Align a narrow wisp with its projected velocity. Keep it inside
        // the simulation's culling radius. Aspect and bend below: no source
        float2 along = float2(dot(p.velocity_life.xyz, view.right.xyz), dot(p.velocity_life.xyz, view.up.xyz));
        along = dot(along, along) > 0 ? normalize(along) : float2(0, 1);
        float2 across = float2(along.y, -along.x);
        offset = radius * (0.32 * out.offset.x * across + 0.93 * out.offset.y * along);
        out.shape = float3(1, t, particle_random(draw_order[instance_id].y));
    } else if ((asuint(p.glow_soft.w) & 0x80000000u) != 0) {
        out.shape = float3(-1, t, particle_random(draw_order[instance_id].y));
    }
    out.world = p.position_age.xyz + offset.x * view.right.xyz + offset.y * view.up.xyz;
    out.position = to_clip(out.world);
    out.tint = float4(p.tint.rgb, particle_curve(p.opacity_bounce.xyz, t));
    out.glow_soft = float2(particle_curve(p.glow_soft.xyz, t), abs(p.glow_soft.w));
    return out;
}

// A rough dielectric takes the diffuse environment probe as well as the sun
// and the lamp cluster at the fragment's world position.
[ForceInline] float3 particle_light(float3 world, float3 normal, float3 tint, float glow) {
    SurfacePoint surface = { world, normal, tint, 1, 1, 0, glow, DEFAULT_OPTICS, true, false };
    return lit_color(surface, open_sky_over(normal), 0, float2(1), probe_indirect(world, normal));
}

[shader("fragment")]
float4 particle_fs(ParticleFragment in) : SV_Target {
    float distance2 = dot(in.offset, in.offset);
    if (in.tint.a <= 0) discard;
    float opacity = in.tint.a;
    if (in.shape.x > 0) {
        // Taper both ends, letting the tip curl back as the wisp ages.
        // Profile, phase, birth fade and emission weights: no source
        float u = in.offset.y * 0.5 + 0.5;
        float bend = in.shape.z * 0.48 * sin(5 * (u - in.shape.y));
        float width = max(0.5 * (1 - u * u), 1e-6); // no source
        opacity *= (1 - smoothstep(0, width, abs(in.offset.x - bend))) * smoothstep(0, 0.4, u);
        opacity *= smoothstep(0, 0.25, in.shape.y) * (1 - u);
    } else {
        if (distance2 >= 1) discard;
        opacity *= 1 - smoothstep(0, 1, distance2);
    }
    float depth = surface_depth[uint2(in.position.xy)];
    if (depth > 0 && in.glow_soft.y > 0) {
        float gap = camera_distance(depth) - view_depth(in.world);
        opacity *= saturate(gap / in.glow_soft.y);
    }
    if (opacity <= 0) discard;
    if (in.shape.x > 0) {
        float3 light = in.tint.rgb * in.tint.rgb * in.glow_soft.x * settings.glow_strength;
        float4 wisp = float4(light * opacity, opacity * 0.25); // no source
        return fogged(float4(misted(in.world, wisp), wisp.a), in.world);
    }
    if (in.shape.x < 0) {
        // A cloud has no shiny surface normal. Scatter the upper sky
        // isotropically and let the optical depth vary inside the eddy.
        // The two scales, drift, seed shift and soot absorption: no source
        float2 cell = in.offset * 2 + in.shape.z * 37.2;
        cell.y -= in.shape.y * 3;
        float billow = noise2(cell);
        float fine = noise2(3 * cell + billow);
        opacity = 1 - exp(-opacity * (billow + fine));
        float3 sky = open_sky_over(float3(0, 1, 0)).light;
        float3 smoke = in.tint.rgb * (sky * 0.25 + in.glow_soft.x * settings.glow_strength);
        return fogged(float4(misted(in.world, float4(smoke * opacity, opacity)), opacity), in.world);
    }
    float3 normal = view.right.xyz * in.offset.x + view.up.xyz * in.offset.y + view.back.xyz * sqrt(saturate(1 - distance2));
    float3 color = particle_light(in.world, normal, in.tint.rgb, in.glow_soft.x);
    return fogged(float4(color * opacity, opacity), in.world);
}
