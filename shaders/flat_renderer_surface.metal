// `material` holds the occlusion, the roughness, the metallic part and the flags, and `motion` is what `screen_motion` gives. A flag says that something of it is set.
// Without a flag everything is as in the first two targets: the light takes the shine from the alpha of `tint`, and the point has moved only because the camera has. The cleared targets say the same, for people, who write only the first two.
struct SurfaceOutput { float4 normal [[color(0)]]; float4 tint [[color(1)]]; float4 material [[color(2)]]; float2 motion [[color(3)]]; };

constant uint SURFACE_HAS_MOTION = 1;

// For something that stands still in the world.
static inline SurfaceOutput surface_output(float3 normal, float3 color, float roughness) { return { float4(normal, 0), float4(color, (1 - saturate(roughness)) * 127 / 255), float4(0), float2(0) }; }

// `tint` has the same alpha as the vertices of a model.
static inline SurfaceOutput moving_surface_output(float3 normal, float4 tint, float2 motion) { return { float4(normal, 0), tint, float4(0, 0, 0, SURFACE_HAS_MOTION / 255.0), motion }; }
