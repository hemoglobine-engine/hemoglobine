// The patterns that wear lays over plain surfaces: concrete, metal, ground and one large pattern of dirt. A compute shader makes them once, and no file holds them.
// Formulas and numbers: 96Ems/SANG at 5d13ed9b, sang/gpu_wgsl_env.blood, `WGSL_MAT_BAKE`.
// The first three hold the slope of the relief (x, y), the factor of the colour (z) and the change of the roughness (w). The dirt holds the level of a puddle (x), grime (y) and streaks (z). One half changes nothing.

// Every noise repeats after `period` cells, so each pattern goes on without a seam.
[ForceInline] float lattice(int2 cell, int2 period, uint seed) {
    uint2 at = uint2((cell % period + period) % period);
    uint x = at.x * 374761393u + at.y * 668265263u + seed * 2246822519u;
    x = (x ^ (x >> 13)) * 1274126177u;
    return float((x ^ (x >> 16)) & 0xffff) / 65535;
}

float value_noise(float2 uv, int2 period, uint seed) {
    float2 place = uv * float2(period), part = frac(place);
    int2 cell = int2(floor(place));
    float2 share = part * part * part * (part * (part * 6 - 15) + 10);
    float low = lerp(lattice(cell, period, seed), lattice(cell + int2(1, 0), period, seed), share.x);
    float high = lerp(lattice(cell + int2(0, 1), period, seed), lattice(cell + int2(1, 1), period, seed), share.x);
    return lerp(low, high, share.y);
}

float layered_noise(float2 uv, int2 period, uint octaves, uint seed) {
    float sum = 0, weight = 0.5, whole = 0;
    for (uint i = 0; i < octaves; i++) {
        sum += weight * value_noise(uv, period, seed + i);
        whole += weight;
        weight *= 0.5;
        period *= 2;
    }
    return sum / whole;
}

// How far the nearest point of a cell is, and the second nearest one.
float2 nearest_points(float2 uv, int period, uint seed) {
    float2 place = uv * float(period);
    int2 middle = int2(floor(place));
    float2 found = float2(9, 9);
    for (int i = 0; i < 9; i++) {
        int2 cell = middle + int2(i % 3, i / 3) - 1;
        float away = distance(place, float2(cell) + float2(lattice(cell, int2(period), seed), lattice(cell, int2(period), seed + 7)));
        found = away < found.x ? float2(away, found.x) : float2(found.x, min(found.y, away));
    }
    return found;
}

float cracks(float2 uv, int period, uint seed, float width) {
    float2 bent = float2(layered_noise(uv, int2(8), 4, seed + 11), layered_noise(uv, int2(8), 4, seed + 23)) - 0.5;
    float2 found = nearest_points(uv + bent * 0.1, period, seed);
    return (1 - smoothstep(0, width, found.y - found.x)) * smoothstep(0.52, 0.62, layered_noise(uv, int2(3), 3, seed + 31));
}

// The height, the factor of the colour and the change of the roughness.
float3 pattern_at(float2 uv, uint layer) {
    if (layer == WEAR_CONCRETE) {
        float waves = layered_noise(uv, int2(6), 5, 1), tone = layered_noise(uv, int2(5), 4, 40);
        float pore = 1 - smoothstep(0.08, 0.22, nearest_points(uv, 44, 5).x), crack = cracks(uv, 4, 9, 0.03);
        return float3(waves * 1.1 - pore * 0.18 - crack * 0.35, 0.5 + (tone - 0.5) * 0.7 - pore * 0.06 - crack * 0.16, 0.5 + (waves - 0.5) * 0.5 + crack * 0.2);
    }
    if (layer == WEAR_METAL) {
        float grain = value_noise(uv, int2(6, 256), 3) * 0.6 + value_noise(uv, int2(12, 128), 4) * 0.4;
        float dents = layered_noise(uv, int2(7), 3, 6), tarnish = smoothstep(0.5, 0.66, layered_noise(uv, int2(5), 5, 60));
        return float3(dents * 1.2 + grain * 0.05, 0.5 + (grain - 0.5) * 0.18 - tarnish * 0.2, 0.5 + (grain - 0.5) * 0.35 + tarnish * 0.42);
    }
    if (layer == WEAR_GROUND) {
        float grit = value_noise(uv, int2(170), 13) * 0.6 + value_noise(uv, int2(90), 14) * 0.4;
        float waves = layered_noise(uv, int2(19), 4, 15), crack = cracks(uv, 5, 17, 0.036);
        return float3(waves * 0.32 + grit * 0.1 - crack * 0.25, 0.5 + (grit - 0.5) * 0.28 + (waves - 0.5) * 0.3 - crack * 0.12, 0.5 + (grit - 0.5) * 0.35);
    }
    float2 bent = float2(layered_noise(uv, int2(6), 3, 70), layered_noise(uv, int2(6), 3, 75)) - 0.5;
    return float3(layered_noise(uv + bent * 0.1, int2(8), 5, 80), layered_noise(uv, int2(4), 5, 90), layered_noise(uv, int2(48, 3), 3, 95));
}

static const float2 WEAR_STEPS[5] = { float2(0, 0), float2(1, 0), float2(-1, 0), float2(0, 1), float2(0, -1) };

[shader("compute")]
[numthreads(8, 8, 1)]
void wear_patterns_cs(uint3 cell : SV_DispatchThreadID) {
    float2 uv = (float2(cell.xy) + 0.5) / WEAR_PATTERN_SIZE;
    float3 found[5];
    uint count = cell.z == WEAR_DIRT ? 1 : 5;
    for (uint i = 0; i < 5; i++) found[i] = i < count ? pattern_at(uv + WEAR_STEPS[i] / WEAR_PATTERN_SIZE, cell.z) : float3(0);
    if (cell.z == WEAR_DIRT) {
        wear_out.Store(cell, float4(saturate((found[0] - 0.5) * 1.6 + 0.5), 1));
        return;
    }
    float2 slope = clamp(float2(found[1].x - found[2].x, found[3].x - found[4].x) * 7, -1, 1);
    wear_out.Store(cell, float4(slope * 0.5 + 0.5, saturate(found[0].yz)));
}
