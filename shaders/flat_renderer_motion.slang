// How far a pixel of the picture has moved since the last frame, for the antialiasing and the motion blur.
#include "camera.slang"
#include "flat_renderer_surface.slang"

// The depth and the material are textures 0 and 4 of flat_renderer_surface.slang.
[[vk::binding(2, 1)]] Texture2D<float2> surface_motion : register(t2);

// The largest number that a target with 16 bits holds. The sky lies there.
static const float FARTHEST = 65504;

[ForceInline] float distance_of(float depth) { return depth <= 0 ? FARTHEST : min(view.near_distance / depth, FARTHEST); }

// Where the camera of the last frame saw what it sees now at `corner`, a place from -1 to 1. It is for `screen_motion`, and z is the distance. `eye_change` is the way of the eye since then.
// It counts from the eye, because the places in a large world are not exact enough.
[ForceInline] float3 place_in_last_view(float2 corner, float distance, bool is_sky, float3 eye_change) {
    float3 ray = view.right.xyz * (corner.x / view.projection_scale.x) + view.up.xyz * (corner.y / view.projection_scale.y) - view.back.xyz;
    float3 way = is_sky ? ray : ray * distance + eye_change;
    return (view.last_clip[0] * way.x + view.last_clip[1] * way.y + view.last_clip[2] * way.z).xyw;
}
