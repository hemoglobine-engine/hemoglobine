#include "camera.slang"

// Reversed depth. Every cell must keep the most distant sample including
// uncovered pixels. An odd row or column contributes to both adjacent cells.
[[vk::binding(0, 1)]] [format("r32f")] WTexture2D<float> next_depth : register(u0);
[[vk::binding(1, 1)]] Texture2D<float> depth_cells : register(t1);

[[vk::binding(2, 1)]] DepthTexture2D camera_depth : register(t2);

[ForceInline] void reduce_cells(uint2 cell, bool first_level) {
    uint2 size, previous;
    next_depth.GetDimensions(size.x, size.y);
    if (any(cell >= size)) return;
    if (first_level) camera_depth.GetDimensions(previous.x, previous.y);
    else depth_cells.GetDimensions(previous.x, previous.y);
    uint2 first = (cell * previous) / size;
    uint2 end = ((cell + 1) * previous + size - 1) / size;
    float farthest = 1;
    for (uint y = first.y; y < end.y; ++y)
        for (uint x = first.x; x < end.x; ++x)
            farthest = min(farthest, first_level ? camera_depth[uint2(x, y)] : depth_cells.Load(int3(x, y, 0)));
    next_depth.Store(cell, farthest);
}

// Metal distinguishes the camera depth attachment from a single-channel image.
[shader("compute")]
[numthreads(8, 8, 1)]
void reduce_camera_depth(uint2 cell : SV_DispatchThreadID) { reduce_cells(cell, true); }

[shader("compute")]
[numthreads(8, 8, 1)]
void reduce_depth(uint2 cell : SV_DispatchThreadID) { reduce_cells(cell, false); }

// The first and last world-space corner, the original row number, and 1 for a row that is drawn before the pyramid.
struct Candidate { float3 low; uint row; float3 high; uint skip; };
[[vk::binding(1, 0)]] StructuredBuffer<Candidate> boxes : register(t1);
[[vk::binding(2, 0)]] StructuredBuffer<uint4> batches : register(t2);
[[vk::binding(3, 0)]] RWStructuredBuffer<uint> kept_rows : register(u3);
[[vk::binding(4, 0)]] RWStructuredBuffer<uint> draw_words : register(u4);
[[vk::binding(5, 0)]] RWStructuredBuffer<uint> kept_counts : register(u5);

// Haar and Aaltonen, GPU-Driven Rendering Pipelines (2015). Use all eight
// corners. A box crossing the near plane must survive perspective division.
bool could_see(Candidate box) {
    float2 low = 1, high = 0;
    float closest = 0;
    for (uint i = 0; i < 8; i++) {
        float3 p = float3((i & 1) ? box.high.x : box.low.x,
                          (i & 2) ? box.high.y : box.low.y,
                          (i & 4) ? box.high.z : box.low.z);
        float4 clip = to_clip(p);
        if (!all(isfinite(clip)) || clip.w <= 0 || clip.z >= clip.w) return true;
        float3 ndc = clip.xyz / clip.w;
        float2 point = ndc.xy * float2(0.5, -0.5) + 0.5;
        low = min(low, point);
        high = max(high, point);
        closest = max(closest, ndc.z);
    }
    // A projected corner crossing the viewport or a depth precision
    // boundary is uncertain. Expand the tested area by one pyramid texel.
    if (any(low <= 0) || any(high >= 1) || any(low > high)) return true;
    uint width, height, levels;
    depth_cells.GetDimensions(0, width, height, levels);
    float2 margin = 1.0 / float2(width, height);
    low = saturate(low - margin);
    high = saturate(high + margin);
    closest = asfloat(asuint(closest) + 2u);
    float2 extent = (high - low) * float2(width, height);
    uint mip = min(levels - 1, uint(ceil(log2(max(1.0, max(extent.x, extent.y))))));
    uint2 size = max(uint2(width, height) >> mip, uint2(1, 1));
    uint2 first = min(uint2(low * size), size - 1);
    uint2 last = min(uint2(high * size), size - 1);
    // Test every touched cell, including a possible extra cell from rounding.
    for (uint y = first.y; y <= last.y; ++y)
        for (uint x = first.x; x <= last.x; ++x)
            if (depth_cells.Load(int3(x, y, mip)) <= closest) return true;
    return false;
}

// One group per batch. A prefix sum keeps the order of the CPU list even
// when different wavefronts reach a draw at different times.
groupshared uint prefix[64];
groupshared uint previous_count;
[shader("compute")]
[numthreads(64, 1, 1)]
void compact_visible(uint batch : SV_GroupID, uint lane : SV_GroupIndex) {
    uint4 data = batches[batch];
    if (lane == 0) previous_count = 0;
    GroupMemoryBarrierWithGroupSync();
    for (uint i = 0; i < data.y; i += 64) {
        uint row = 0;
        bool keep = false;
        if (i + lane < data.y) {
            Candidate box = boxes[data.x + i + lane];
            row = box.row;
            keep = box.skip == 0 && could_see(box);
        }
        prefix[lane] = keep ? 1 : 0;
        GroupMemoryBarrierWithGroupSync();
        for (uint step = 1; step < 64; step *= 2) {
            uint extra = lane >= step ? prefix[lane - step] : 0;
            GroupMemoryBarrierWithGroupSync();
            prefix[lane] += extra;
            GroupMemoryBarrierWithGroupSync();
        }
        if (keep) kept_rows[data.x + previous_count + prefix[lane] - 1] = row;
        GroupMemoryBarrierWithGroupSync();
        if (lane == 0) previous_count += prefix[63];
        GroupMemoryBarrierWithGroupSync();
    }
    if (lane == 0) kept_counts[batch] = previous_count;
    // MTLDrawIndexedPrimitivesIndirectArguments and VkDrawIndexedIndirectCommand.
    // Each surface owns a run of commands in batch order. The last barrier
    // made the shared row count visible to every lane in the group.
    for (uint i = lane; i < data.w; i += 64) {
        uint4 surface = batches[data.z + i];
        uint offset = (surface.z + batch - surface.w) * 5;
        draw_words[offset] = surface.y;
        draw_words[offset + 1] = previous_count;
        draw_words[offset + 2] = surface.x;
        draw_words[offset + 3] = 0;
        draw_words[offset + 4] = 0;
    }
}
