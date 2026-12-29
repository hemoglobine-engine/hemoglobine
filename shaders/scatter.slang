#include "flat_renderer_surface.slang"

// Integer finalizer and 24-bit unit interval from canopy.slang (CellRandom).
uint scatter_hash(uint x) {
    x = (x ^ (x >> 16)) * 0x7feb352du;
    x = (x ^ (x >> 15)) * 0x846ca68bu;
    return x ^ (x >> 16);
}
float unit_sample(uint key) { return float(scatter_hash(key) >> 8) / 16777216.0; }

// Same clamped Catmull-Rom interpolation and edge extension as interfaces.cubic_height.
float cubic_sample(float4 p, float t) {
    float a = p.x, b = p.y, c = p.z, d = p.w;
    float v = b + 0.5*t*(c-a + t*(2*a-5*b+4*c-d + t*(3*(b-c)+d-a)));
    float hi = max(b,c) + 0.5*max(0.0, min(b-a,c-d));
    float lo = min(b,c) - 0.5*max(0.0, min(a-b,d-c));
    return clamp(v, lo, hi);
}
float ground_at(float2 p) {
    int2 start = int2(p) - 1;
    float4 rows;
    [unroll] for (int r = 0; r < 4; ++r) {
        float4 h;
        [unroll] for (int c = 0; c < 4; ++c) {
            uint2 q = uint2(clamp(start + int2(c,r), int2(0), int2(area.cols,area.rows)-1));
            h[c] = asfloat(ground_grid[q.y * area.cols + q.x].x);
        }
        rows[r] = cubic_sample(h, frac(p.x));
    }
    return cubic_sample(rows, frac(p.y));
}

// Four words per platform.DrawArguments. Counts follow the triangles below.
// No source for blade, petal or rock facet counts.
static const uint BLADES = 18, PETALS = 6, SIDES = 7;
[shader("compute")]
[numthreads(1, 1, 1)]
void clear_scatter() {
    for (uint k = 0; k < 3; ++k) {
        uint triangles = k == 0 ? BLADES : k == 1 ? 4 + 2 + 3 * PETALS : 3 * SIDES;
        draws[4*k] = 3 * triangles;
        draws[4*k+1] = draws[4*k+2] = draws[4*k+3] = 0;
    }
}

// One candidate per half metre cell per kind. A nearest mask sample owns
// the entire patch around it, so zero never leaks an adjacent kind into it.
[shader("compute")]
[numthreads(8, 8, 1)]
void place_scatter(uint3 id : SV_DispatchThreadID) {
    float2 cell = area.start + float2(id.xy);
    if (any(cell < 0)) return;
    uint k = id.z;
    uint2 seed_cell = uint2(cell + area.seed_offset);
    uint key = scatter_hash(seed_cell.x ^ scatter_hash(seed_cell.y * 3 + k));
    float2 local = (cell + float2(unit_sample(key),unit_sample(key+1))) * area.pitch;
    float2 p = local / area.spacing;
    if (any(p > float2(area.cols-1,area.rows-1))) return;
    uint2 near_point = uint2(p + 0.5);
    uint packed = ground_grid[near_point.y * area.cols + near_point.x].y;
    uint density = (packed >> (8*k)) & 255;
    if (scatter_hash(key+2) % 255 >= density) return;

    // Only the order of writes can vary. A full mask fits without a cap.
    uint index;
    InterlockedAdd(draws[4*k+1], 1u, index);
    float2 xz = area.origin + local;
    // The low 16 bits are variation, exactly representable beside a kind.
    float style = float(k) + float(scatter_hash(key+3) & 65535) / 65536.0;
    placed[k * SIDE * SIDE + index] = float4(xz.x,ground_at(p),xz.y,style);
}

struct ScatterFragment { float4 position : SV_Position; float3 normal : NORMAL; float3 color : COLOR; };
static const float TURN = 6.28318530718; // 2 pi
float3 radial(float a) { return float3(cos(a),0,sin(a)); }
float3 across(float3 dir) { return float3(-dir.z,0,dir.x); }
static const float3 UP = float3(0,1,0);

// Art direction for all three shapes below (sizes, angles, tints and
// variation) has no source. Blade height and palette start at GrassStyle.
float3 blade(uint t, uint corner, float v, out float3 normal, out float3 color) {
    uint seed = uint(v * 65536) * BLADES + t;
    float3 dir = radial(TURN * unit_sample(seed));
    float h = 0.38 * (0.55 + 0.45 * unit_sample(seed+BLADES));
    float reach = 0.18 * unit_sample(seed+2*BLADES);
    bool tip = corner == 2;
    normal = normalize(UP + 0.35*dir);
    color = tip ? float3(0.47,0.58,0.27) : float3(0.10,0.21,0.055);
    return dir * reach + (tip ? UP*h + dir*(0.24*h+reach*0.5) : across(dir)*(corner == 0 ? -0.021 : 0.021) - UP*0.035);
}

float3 flower(uint t, uint corner, float v, out float3 normal, out float3 color) {
    float3 lean = radial(TURN*v);
    float3 crown = UP * 0.49 + lean * 0.06;
    normal = normalize(UP + 0.4*lean);
    color = float3(0.12,0.29,0.04);
    // Crossed stem quads and a pair of pointed leaves.
    if (t < 4) {
        uint j = (t % 2 == 0 ? corner : 3 - corner);
        return (j >= 2 ? crown : -UP*0.02) + (t < 2 ? lean : across(lean)) * (j % 2 == 0 ? -0.009 : 0.009);
    }
    if (t < 6) {
        float3 d = t == 4 ? lean : -lean;
        return crown*0.3 + (corner == 2 ? d*0.16 + UP*0.11 : across(d)*(corner == 0 ? -0.038 : 0.038));
    }
    // Folded petals around a gold centre, each with a raised tip.
    uint segment = (t-6)/3, part = (t-6)%3;
    float angle = TURN*(v + float(segment)/PETALS);
    float3 d = radial(angle);
    float3 edge = crown + d*0.069 + across(d)*(part == 0 ? -0.036 : 0.036);
    if (part == 2) {
        color = float3(1,0.55,0.025);
        return crown + UP*0.012 + (corner == 2 ? UP*0.019 : radial(angle + TURN*corner/PETALS)*0.036);
    }
    color = v < 0.5 ? float3(1,0.89,0.65) : float3(0.86,0.16,0.29);
    normal = normalize(UP - d*0.3 + across(d)*(part == 0 ? 0.3 : -0.3));
    return corner == 0 ? crown : corner == 1 ? edge : crown + d*0.118 + UP*0.039;
}

float3 rim(uint i, float v, bool upper) {
    float3 d = radial(TURN*(v + float(i % SIDES)/SIDES));
    float r = 0.15 + 0.065*unit_sample(uint(v*65536) + i % SIDES);
    return d*r*(upper ? 0.73 : 1.0) + UP*(upper ? 0.09+0.045*d.x : -0.075);
}
float3 stone(uint t, uint corner, float v, out float3 normal, out float3 color) {
    uint i = t / 3, part = t % 3;
    float3 a = rim(i,v,true), b = rim(i+1,v,true);
    float3 c = part == 2 ? float3(-0.025,0.18,0.023) : rim(i+1,v,false);
    if (part == 0) b = rim(i,v,false);
    normal = normalize(cross(b-a,c-a));
    if (dot(normal, a+b+c) < 0) normal = -normal;
    color = lerp(float3(0.12,0.13,0.15),float3(0.40,0.33,0.26),v);
    return corner == 0 ? a : corner == 1 ? b : c;
}

[shader("vertex")]
ScatterFragment scatter_vs(uint vertex : SV_VulkanVertexID, uint instance : SV_VulkanInstanceID) {
    float4 root = roots[instance];
    float v = frac(root.w);
    uint t = vertex/3, corner = vertex%3;
    ScatterFragment o;
    float3 offset;
    if (root.w < 1) offset = blade(t,corner,v,o.normal,o.color);
    else if (root.w < 2) offset = flower(t,corner,v,o.normal,o.color);
    else offset = stone(t,corner,v,o.normal,o.color);
    // Size range from Grass.fill_chunk.
    o.position = to_clip(root.xyz + offset*(0.65 + 0.7*v));
    return o;
}

[shader("fragment")]
SurfaceOutput scatter_fs(ScatterFragment input) {
    return surface_output(normalize(input.normal), input.color, 0.9); // grass.slang roughness
}
