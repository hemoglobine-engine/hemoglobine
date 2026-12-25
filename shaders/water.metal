static inline float3 water_at(constant WaterCornerData& corner) { return float3(corner.x, corner.y, corner.z); }
static inline float flow_turn(const device FlowMarkData& mark, float time) { return fract(time * mark.turns_per_second + mark.phase); }
