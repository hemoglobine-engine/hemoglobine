struct WaterCorner { packed_float2 plan; float y; float body; };
struct WaterBody { float level, speed; float2 spare; };
struct FlowMark { float4 at; float4 way; };

static inline float3 water_at(constant WaterCorner& c) { return float3(c.plan[0], c.y, c.plan[1]); }
static inline float flow_turn(const device FlowMark& m, float time) { return fract(time * m.way.z + m.at.w); }
