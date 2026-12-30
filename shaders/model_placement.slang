#include "models.slang"

// The high bits of the packed emissive colour are per-instance flags.
[ForceInline] uint instance_flags(Stand instance) { return asuint(instance.more.z); }
[ForceInline] bool is_character(uint flags) { return (flags & INSTANCE_CHARACTER) != 0; }

static const uint VERTEX_NORMAL_WORD = 3, VERTEX_BONE_WORD = 4;

// The transform of this frame and that of the last one.
struct Bone { float4 now[ROWS_PER_TRANSFORM]; float4 before[ROWS_PER_TRANSFORM]; };

[ForceInline] float3 placed_point(Stand instance, uint bone, float3 position, inout float3 normal) {
    if (instance.part > 0) {
        Bone own = bones[instance.part - 1 + bone];
        float4 point = float4(position, 1);
        position = float3(dot(own.now[0], point), dot(own.now[1], point), dot(own.now[2], point));
        normal = float3(dot(own.now[0].xyz, normal), dot(own.now[1].xyz, normal), dot(own.now[2].xyz, normal));
    }
    normal = turned(instance, normal);
    return stood(instance, position);
}

[ForceInline] float3 placed(Stand instance, VertexWords vertex, out float3 normal) {
    normal = unpackSnorm4x8ToFloat(vertex.words[VERTEX_NORMAL_WORD]).xyz;
    return placed_point(instance, vertex.words[VERTEX_BONE_WORD] >> 24, body_point(vertex, instance.f), normal);
}

// Where the vertex stood in the last frame.
[ForceInline] float3 last_placed(Stand instance, VertexWords vertex) {
    float4 point = float4(body_point(vertex, instance.f), 1);
    if (instance.part > 0) {
        Bone own = bones[instance.part - 1 + (vertex.words[VERTEX_BONE_WORD] >> 24)];
        point.xyz = float3(dot(own.before[0], point), dot(own.before[1], point), dot(own.before[2], point));
    }
    return float3(dot(instance.last_x, point), dot(instance.last_y, point), dot(instance.last_z, point));
}
