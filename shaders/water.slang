[ForceInline] float3 water_corner_position(WaterCornerData corner) { return float3(corner.x, corner.y, corner.z); }
[ForceInline] float flow_phase(FlowMarkData mark, float time) { return frac(time * mark.turns_per_second + mark.phase); }
