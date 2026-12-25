constant uint VERTEX_NORMAL_WORD = 3, VERTEX_BONE_WORD = 4;

static inline float3 placed_point(constant Stand& instance, constant float4* bones, uint bone, float3 position, thread float3& normal) {
    if (instance.part > 0) {
        constant float4* bone_rows = bones + 3 * (instance.part - 1 + bone);
        float4 point = float4(position, 1);
        position = float3(dot(bone_rows[0], point), dot(bone_rows[1], point), dot(bone_rows[2], point));
        normal = float3(dot(bone_rows[0].xyz, normal), dot(bone_rows[1].xyz, normal), dot(bone_rows[2].xyz, normal));
    }
    normal = turned(instance, normal);
    return stood(instance, position);
}

static inline float3 placed(constant Stand& instance, constant float4* bones, const device uint* vertex_words, thread float3& normal) {
    normal = unpack_snorm4x8_to_float(vertex_words[VERTEX_NORMAL_WORD]).xyz;
    return placed_point(instance, bones, vertex_words[VERTEX_BONE_WORD] >> 24, body_point(vertex_words, instance.f), normal);
}
