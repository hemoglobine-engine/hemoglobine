// The current at a place: the direction times the speed, from 0 to 1, of the flow map, and the steady current of a painted river.
// A byte of the direction holds 128 + 127 * value. Both stages read the same level, so waves and their normals move together.
[ForceInline] float2 current_at(float2 place, float2 river) {
    float3 map = sample_tile_base(flow_map, (place - flow_cycle.place.zw) * flow_cycle.place.xy).rgb;
    return (map.rg * 255 - 128) / 127 * map.b + river;
}
