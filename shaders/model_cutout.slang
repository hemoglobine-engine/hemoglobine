// The opening that a marked model gets between the camera and the point that a game follows. The numbers come from modules/rendering/model_renderer/cutout.blood.
// SANG (MIT, sang/gpu_wgsl_geometry.blood, `fx_cutout_value`) gives the ramps, the sum of both parts and the darker edge.
#include "camera.slang"
#include "model_placement.slang"

// What lies on the ground itself stays, in metres.
static const float CUTOUT_GROUND_MARGIN = 0.1;
static const float CUTOUT_OPEN = 0.5, CUTOUT_EDGE_START = 0.25, CUTOUT_EDGE_BRIGHTNESS = 0.5;

// The round part, whatever the depth. The jitter is no movement of the picture, so it is taken out.
[ForceInline] float cutout_disc(float2 pixel) {
    float4 disc = cutouts[0].numbers.disc;
    return 1 - smoothstep(disc.z - disc.w, disc.z + disc.w, length(pixel - view.jitter - disc.xy));
}

[ForceInline] float4 path_texel(int2 place) {
    place = clamp(place, 0, int(CUTOUT_PATH_SIZE) - 1);
    return unpackUnorm4x8ToFloat(cutouts[0].path[place.y * int(CUTOUT_PATH_SIZE) + place.x]);
}

// The path as it is seen from the ground point behind a place. The outer texels are 0, so nothing opens past them.
[ForceInline] float4 path_openness(float2 ground) {
    float4 path = cutouts[0].numbers.path;
    float2 place = clamp((ground - path.xy) * path.z - 0.5, -1.0, float(CUTOUT_PATH_SIZE));
    float2 cell = floor(place), share = place - cell;
    int2 first = int2(cell);
    return lerp(lerp(path_texel(first), path_texel(first + int2(1, 0)), share.x), lerp(path_texel(first + int2(0, 1)), path_texel(first + int2(1, 1)), share.x), share.y);
}

// How far this point of a surface is open. Above `CUTOUT_OPEN` nothing of it is there. The disc and the path add up, so both share one edge.
float cutout_share(float4 at, uint flags) {
    if ((flags & INSTANCE_OPENS) == 0) return 0;
    CutoutData numbers = cutouts[0].numbers;
    float3 position = point_at(at.xy, at.z);
    float share = 0;
    if (numbers.disc.z >= 1 && camera_distance(at.z) < numbers.limits.x && position.y > numbers.limits.y + CUTOUT_GROUND_MARGIN) share = cutout_disc(at.xy);
    if (numbers.path.w > 0) {
        float rise = position.y - numbers.ray.z;
        float height = rise - CUTOUT_GROUND_MARGIN;
        if (height >= 0 && ((flags & INSTANCE_IS_PROP) == 0 || rise >= numbers.ray.w)) {
            float4 open = path_openness(position.xz + numbers.ray.xy * rise);
            float slice = min(height * numbers.path.w, 3.0);
            float2 pair = slice >= 2 ? open.zw : slice >= 1 ? open.yz : open.xy;
            share += lerp(pair.x, pair.y, slice - min(floor(slice), 2.0));
        }
    }
    return share;
}

[ForceInline] bool is_open(float share) { return share > CUTOUT_OPEN; }

// Falls from 1 to one half where the surface ends.
[ForceInline] float cutout_edge(float share) { return lerp(1.0, CUTOUT_EDGE_BRIGHTNESS, smoothstep(CUTOUT_EDGE_START, CUTOUT_OPEN, share)); }

// For a colour in sRGB. A point away from the edge keeps its bits.
[ForceInline] float3 cutout_shade(float3 color, float share) { return share <= CUTOUT_EDGE_START ? color : to_srgb(to_linear(color) * cutout_edge(share)); }
