// One triangle over the whole picture. It stands alone, because each file that includes an entry point compiles it. camera.metal holds the same for the shaders in Metal.
struct Full { float4 at : SV_Position; };

[shader("vertex")]
Full full_vs(uint vertex_id : SV_VulkanVertexID) {
    Full out;
    out.at = float4(vertex_id == 1 ? 3 : -1, vertex_id == 2 ? 3 : -1, 0, 1);
    return out;
}
