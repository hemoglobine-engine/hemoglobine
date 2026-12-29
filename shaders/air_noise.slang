// As in water_waves.slang, the PCG hash from Jarzynski and Olano (2020).
[ForceInline] float particle_random(uint k) {
    uint state = k * 747796405u + 2891336453u;
    uint word = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return (float(((word >> 22u) ^ word) >> 9) + 0.5) / 4194304.0 - 1;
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
