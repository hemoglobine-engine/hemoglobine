// Where the texels of a cube map look. Metal and Vulkan have the same order and the same sides of the faces (Vulkan, "Cube Map Face Selection").
static const float PI = 3.14159265;

// `place` goes from 0 to 1 over the face, to the right and down. The direction is as long as the way from the middle of the cube to the face, where the middle of a face has the distance 1.
[ForceInline] float3 way_to_face(uint face, float2 place) {
    float2 side = 2 * place - 1;
    switch (face) {
    case 0: return float3(1, -side.y, -side.x);
    case 1: return float3(-1, -side.y, side.x);
    case 2: return float3(side.x, 1, side.y);
    case 3: return float3(side.x, -1, -side.y);
    case 4: return float3(side.x, -side.y, 1);
    default: return float3(-side.x, -side.y, -1);
    }
}
