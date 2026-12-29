// One virtual rain step. The terrain worker owns all four buffers.
// State = current height, erodability, incoming water, suspended soil.
// Flux = destination index, outgoing water, outgoing soil, local bed change.
[[vk::binding(0, 0)]] ConstantBuffer<float4> grid : register(b0);
[[vk::binding(1, 0)]] RWStructuredBuffer<float4> ground : register(u1);
[[vk::binding(2, 0)]] RWStructuredBuffer<float4> flux : register(u2);
[[vk::binding(3, 0)]] RWStructuredBuffer<float> transfer : register(u3);

// Gather in a fixed order. A cell can only send to an immediate neighbour.
// Eight directions, diagonal distances by Pythagoras. Group size follows
// model_visibility.slang. Even 2049 squared fits in the exact integers of f32.
[shader("compute")]
[numthreads(8, 8, 1)]
void erode_route(uint2 p : SV_DispatchThreadID) {
    if (any(p >= uint2(grid.xy))) return;
    uint i = p.y * uint(grid.x) + p.x;
    float4 cell = ground[i];
    uint target = i;
    float slope = 0, drop = 0, cover = 0;
    if (cell.y > 0) {
        for (int z = -1; z <= 1; ++z) for (int x = -1; x <= 1; ++x) {
            int2 q = int2(p) + int2(x, z);
            if (all(int2(x, z) == 0) || any(q < 0) || any(q >= int2(grid.xy))) continue;
            uint j = uint(q.y) * uint(grid.x) + uint(q.x);
            float2 other = ground[j].xy;
            float fall = cell.x - other.x;
            float grade = fall / (grid.z * length(float2(x, z)));
            if (other.y > 0 && grade > slope) {
                slope = grade;
                drop = fall;
                target = j;
                cover = min(cell.y, other.y);
            }
        }
    }
    // Flow-dependent capacity and transport after Mei et al. (2007),
    // simplified to steepest descent. No source for water retention,
    // entrainment rate, grade response or cut limit. Retain water only
    // while downhill. A closed sink deposits its entire incoming load.
    float water = target == i ? 0 : cell.y + 0.92 * cell.z;
    float capacity = grid.z * 0.085 * sqrt(water) * saturate(slope * 2) * cover;
    float load = min(capacity, cell.w + drop * 0.25);
    flux[i] = float4(float(target), water, load, cell.w - load);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void erode_collect(uint2 p : SV_DispatchThreadID) {
    if (any(p >= uint2(grid.xy))) return;
    uint i = p.y * uint(grid.x) + p.x;
    float4 cell = ground[i];
    float2 incoming = 0;
    if (cell.y > 0) {
        for (int z = -1; z <= 1; ++z) for (int x = -1; x <= 1; ++x) {
            int2 q = int2(p) + int2(x, z);
            if (any(q < 0) || any(q >= int2(grid.xy))) continue;
            float4 sent = flux[uint(q.y) * uint(grid.x) + uint(q.x)];
            if (uint(sent.x) == i) incoming += sent.yz;
        }
    }
    // Settle the last suspended load. At every step, the incoming
    // sediment minus the outgoing sediment equals the change to the bed.
    float delta = flux[i].w + (grid.w == 0 ? incoming.y : 0);
    transfer[i] += delta;
    ground[i] = float4(cell.x + delta, cell.y, incoming);
}
