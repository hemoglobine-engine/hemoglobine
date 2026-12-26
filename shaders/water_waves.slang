// Tessendorf, "Simulating Ocean Water", 2001. Each Fourier mode of a periodic
// Phillips spectrum travels at its deep-water dispersion frequency. Adding the
// conjugate at the opposite frequency makes the spatial height real.
static const float TURN = 6.28318530718, GRAVITY = 9.81;
groupshared float2 line[WAVE_SIZE];

[ForceInline] float2 product(float2 a, float2 b) {
    return float2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

// Box and Muller (1958). The integer permutation follows the PCG hash in
// Jarzynski and Olano, "Hash Functions for GPU Rendering", 2020.
[ForceInline] float uniform_wave(uint k) {
    uint state = k * 747796405u + 2891336453u;
    uint word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return (float(((word >> 22u) ^ word) >> 9) + 0.5) / 8388608.0;
}

[ForceInline] float2 initial_mode(int2 index, float2 k, float power) {
    uint2 cell = uint2(index) & (WAVE_SIZE - 1);
    uint seed = 2 * (cell.y * WAVE_SIZE + cell.x) + waves.seed * 2 * WAVE_SIZE * WAVE_SIZE;
    float angle = TURN * uniform_wave(seed);
    // No source. Weaken waves travelling against the wind.
    float energy = dot(k, waves.wind) > 0 ? 0.08 : 1;
    return float2(cos(angle), sin(angle)) * sqrt(-log(uniform_wave(seed + 1)) * power * energy);
}

[ForceInline] float2 spectrum(uint2 cell) {
    int2 index = int2((cell + WAVE_SIZE / 2) % WAVE_SIZE) - int(WAVE_SIZE / 2);
    float speed2 = dot(waves.wind, waves.wind);
    if (speed2 < 1e-6 || all(index == 0) || any(abs(index) == int(WAVE_SIZE / 2))) return 0;
    float spacing = TURN / waves.size;
    float2 k = float2(index) * spacing;
    float k2 = dot(k, k), L = speed2 / GRAVITY;
    float alignment = dot(k, waves.wind) * rsqrt(k2 * speed2);
    // No source for the amplitude and short-wave damping. The transform
    // evaluates a Fourier sum, so the coefficients include the cell area.
    float power = 0.0002 * spacing * spacing * alignment * alignment * exp(-1 / (k2 * L * L) - 0.003 * k2) / (k2 * k2);
    float angle = waves.seconds * sqrt(GRAVITY * sqrt(k2));
    float2 phase = float2(cos(angle), sin(angle));
    return waves.strength * (product(initial_mode(index, k, power), phase)
        + product(initial_mode(-index, -k, power), phase) * float2(1, -1));
}

// Cooley and Tukey (1965), inverse radix-two transform. The two lanes of a
// butterfly are read and written by one thread, with a barrier between stages.
[ForceInline] float2 inverse_line(float2 value, uint lane) {
    line[reversebits(lane) >> (32 - WAVE_BITS)] = value;
    GroupMemoryBarrierWithGroupSync();
    for (uint step = 1; step < WAVE_SIZE; step *= 2) {
        if (lane < WAVE_SIZE / 2) {
            uint offset = lane % step, first = (lane / step) * 2 * step + offset;
            float angle = TURN * float(offset) / (2 * step);
            float2 a = line[first], b = product(line[first + step], float2(cos(angle), sin(angle)));
            line[first] = a + b;
            line[first + step] = a - b;
        }
        GroupMemoryBarrierWithGroupSync();
    }
    return line[lane];
}

[shader("compute")]
[numthreads(WAVE_SIZE, 1, 1)]
void wave_rows_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) {
    uint2 cell = uint2(lane, group.x);
    wave_out.Store(cell, float4(inverse_line(spectrum(cell), lane), 0, 0));
}

[shader("compute")]
[numthreads(WAVE_SIZE, 1, 1)]
void wave_columns_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) {
    uint2 cell = uint2(group.x, lane);
    wave_out.Store(cell, float4(inverse_line(wave_input[cell].xy, lane), 0, 0));
}

// Periodic central differences. Store slope, displacement and the Laplacian,
// which locates crests and estimates where refracted rays converge on the bed.
[shader("compute")]
[numthreads(8, 8, 1)]
void wave_slopes_cs(uint2 p : SV_DispatchThreadID) {
    uint mask = WAVE_SIZE - 1;
    float center = wave_input[p].x;
    float left = wave_input[(p - uint2(1, 0)) & mask].x, right = wave_input[(p + uint2(1, 0)) & mask].x;
    float north = wave_input[(p - uint2(0, 1)) & mask].x, south = wave_input[(p + uint2(0, 1)) & mask].x;
    float rate = WAVE_SIZE / waves.size;
    wave_out.Store(p, float4(float2(right - left, south - north) * (0.5 * rate), center, (left + right + north + south - 4 * center) * rate * rate));
}
