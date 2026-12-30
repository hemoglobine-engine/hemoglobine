// Computes what surroundings.slang reads, from the picture of the sky in a cube map. No other file declares a texture here: Metal gives a storage texture the first free number, so one more texture would move them.
#include "cube_map.slang"
#include "samplers.slang"

[[vk::binding(0, 1)]] [format("rgba16f")] WTexture2DArray<float4> written : register(u0);
[[vk::binding(1, 0)]] RWStructuredBuffer<float4> irradiance_rows : register(u1);

// Points that lie evenly in a square, the same ones for each texel (Hammersley).
[ForceInline] float2 even_point(uint i, uint count) { return float2(float(i) / count, reversebits(i) * 2.3283064365386963e-10); }

// The normals of the tiny mirrors of a rough surface, as often as GGX says, around the z axis. `a` is the square of the roughness (Karis, "Real Shading in Unreal Engine 4", 2013, `ImportanceSampleGGX`).
[ForceInline] float3 tiny_mirror(float2 point, float a) {
    float cosine = sqrt((1 - point.y) / (1 + (a * a - 1) * point.y)), sine = sqrt(saturate(1 - cosine * cosine)), angle = 2 * PI * point.x;
    return float3(sine * cos(angle), sine * sin(angle), cosine);
}

// 40 samples are enough for a sphere, when each one reads the mip level whose texel is as large as the part of the sky that the sample stands for, and one level more (Colbert and Krivanek, "GPU-Based Importance Sampling", GPU Gems 3, chapter 20).
static const uint MIRROR_SAMPLES = 40;
static const float LEVELS_OF_OVERLAP = 1;

// One texel of what a rough surface mirrors. The surface looks straight into the direction of the texel, as in the split sum of Karis (2013, `PrefilterEnvMap`).
[shader("compute")]
[numthreads(8, 8, 1)]
void mirrored_light_cs(uint3 id : SV_DispatchThreadID) {
    uint face = filter.first_face + id.z;
    float3 forward = normalize(way_to_face(face, (float2(id.xy) + 0.5) / filter.side));
    float3 sideways = normalize(cross(abs(forward.y) < 0.9 ? float3(0, 1, 0) : float3(1, 0, 0), forward)), upward = cross(forward, sideways);
    float a = filter.roughness * filter.roughness, texel_angle = 4 * PI / (6 * filter.sky_side * filter.sky_side);
    float4 sum = 0;
    if (a <= 0) sum = float4(sample_cube_mip(sky_around, forward, 0).rgb, 1);
    else for (uint i = 0; i < MIRROR_SAMPLES; i++) {
        float3 mirror = tiny_mirror(even_point(i, MIRROR_SAMPLES), a), to_light = float3(2 * mirror.z * mirror.xy, 2 * mirror.z * mirror.z - 1);
        if (to_light.z <= 0) continue;
        float d = mirror.z * mirror.z * (a * a - 1) + 1, density = a * a / (4 * PI * d * d);
        float level = max(0.5 * log2(1 / (MIRROR_SAMPLES * density * texel_angle)) + LEVELS_OF_OVERLAP, 0.0);
        sum += float4(sample_cube_mip(sky_around, to_light.x * sideways + to_light.y * upward + to_light.z * forward, level).rgb, 1) * to_light.z;
    }
    written.Store(uint3(id.xy, face), float4(sum.rgb / sum.w, 1));
}

// The nine functions of light_onto in surroundings.slang.
[ForceInline] float direction_term(uint term, float3 n) {
    switch (term) {
    case 0: return 1;
    case 1: return n.y;
    case 2: return n.z;
    case 3: return n.x;
    case 4: return n.x * n.y;
    case 5: return n.y * n.z;
    case 6: return 3 * n.z * n.z - 1;
    case 7: return n.z * n.x;
    default: return n.x * n.x - n.y * n.y;
    }
}

// For each term the square of the constant of its spherical harmonic, times the share of its band that a matt surface keeps: 1, 2/3 and 1/4 (Ramamoorthi and Hanrahan 2001, equations 3 and 8, without the pi of a white surface).
static const float TERM_SCALES[9] = { 1 / (4 * PI), 1 / (2 * PI), 1 / (2 * PI), 1 / (2 * PI), 15 / (16 * PI), 15 / (16 * PI), 5 / (64 * PI), 15 / (16 * PI), 15 / (64 * PI) };

// The faces are read at this size, where a texel spans 7 degrees at the most. No source for the number: the nine terms hold nothing finer than a quarter of a circle.
static const uint IRRADIANCE_SIDE = 16;

// Each thread computes one row.
[shader("compute")]
[numthreads(9, 1, 1)]
void irradiance_cs(uint3 id : SV_DispatchThreadID) {
    float level = log2(filter.sky_side / IRRADIANCE_SIDE);
    float4 sum = 0;
    for (uint face = 0; face < 6; face++) for (uint y = 0; y < IRRADIANCE_SIDE; y++) for (uint x = 0; x < IRRADIANCE_SIDE; x++) {
        float3 way = way_to_face(face, (float2(x, y) + 0.5) / IRRADIANCE_SIDE);
        // A texel at a corner of the cube covers less of the sky than one in the middle of a face.
        float distance = length(way), covered = 1 / (distance * distance * distance);
        float3 direction = way / distance;
        sum += float4(sample_cube_mip(sky_around, direction, level).rgb * direction_term(id.x, direction), 1) * covered;
    }
    irradiance_rows[id.x] = float4(sum.rgb / sum.w * (4 * PI * TERM_SCALES[id.x]), id.x == 0 ? filter.ceiling_share : 0);
}

// The number of samples is that of Karis (2013, `IntegrateBRDF`).
static const uint TABLE_SAMPLES = 1024;

// What `reflectance_parts` reads: the cosine to the eye goes to the right and the roughness down. The sum is that of "Physically Based Rendering in Filament" (`DFV`), with the term for light and eye together of `material_gloss`.
[shader("compute")]
[numthreads(8, 8, 1)]
void reflectance_table_cs(uint3 id : SV_DispatchThreadID) {
    float2 place = (float2(id.xy) + 0.5) / filter.side;
    float nv = place.x, a = place.y * place.y, a2 = a * a;
    float3 to_eye = float3(sqrt(1 - nv * nv), 0, nv);
    float2 sum = 0;
    for (uint i = 0; i < TABLE_SAMPLES; i++) {
        float3 mirror = tiny_mirror(even_point(i, TABLE_SAMPLES), a);
        float vh = saturate(dot(to_eye, mirror)), nh = mirror.z, nl = 2 * vh * nh - nv;
        if (nl <= 0) continue;
        float seen = 0.5 / (nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2)), grazing = pow(1 - vh, 5.0);
        sum += float2(1 - grazing, grazing) * (4 * seen * nl * vh / nh);
    }
    written.Store(uint3(id.xy, 0), float4(sum / TABLE_SAMPLES, 0, 0));
}
