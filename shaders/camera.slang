[ForceInline] float4 to_clip(float3 position) { return view.clip[0] * position.x + view.clip[1] * position.y + view.clip[2] * position.z + view.clip[3]; }
