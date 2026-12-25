struct SurfaceOutput { float4 normal [[color(0)]]; float4 tint [[color(1)]]; };

static inline SurfaceOutput surface_output(float3 normal, float3 color, float roughness) { return { float4(normal, 0), float4(color, (1 - saturate(roughness)) * 127 / 255) }; }
