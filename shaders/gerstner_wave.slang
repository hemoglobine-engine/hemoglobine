// One long wave that also pushes the water sideways. water.GerstnerWave.point
// computes the same points for the game, so change both together.
// Finch, "Effective Water Simulation from Physical Models", GPU Gems, 2004.

[ForceInline] float gerstner_phase(float2 still) { return gerstner.wave_number * (dot(gerstner.way, still) - gerstner.travel); }

[ForceInline] float3 gerstner_shift(float2 still) {
    float phase = gerstner_phase(still), aside = gerstner.reach * cos(phase);
    return float3(gerstner.way.x * aside, gerstner.height * sin(phase), gerstner.way.y * aside);
}

// Moves a vertex of still water with the wave. Only the corners of the parts
// follow it, and between them the surface stays flat. So the shore keeps its
// fine mesh with few parts too. Returns the still place and the share of the
// height that is left near the shore, for gerstner_tilt. Without a wave it
// changes nothing.
[ForceInline] float3 gerstner_move(float still_depth, inout float3 world, inout float depth) {
    if (gerstner.height <= 0) return float3(0);
    float3 still = float3(world.xz, smoothstep(0.0, gerstner.full_depth, still_depth));
    float2 place = (world.xz - gerstner.corner) / gerstner.part, cell = floor(place), inside = place - cell;
    float2 first = gerstner.corner + cell * gerstner.part;
    // The same diagonal as in build_lake_vertices.
    bool far = inside.x + inside.y > 1;
    float2 share = far ? 1 - inside.yx : inside;
    float3 shift = gerstner_shift(far ? first + gerstner.part : first) * (1 - share.x - share.y);
    shift += gerstner_shift(first + float2(gerstner.part, 0)) * share.x + gerstner_shift(first + float2(0, gerstner.part)) * share.y;
    world += shift * still.z;
    depth += shift.y * still.z;
    return still;
}

// Adds the slope of the wave to the normal of the small waves.
[ForceInline] float3 gerstner_tilt(float3 normal, float3 still) {
    if (gerstner.height <= 0) return normal;
    float phase = gerstner_phase(still.xy), rate = gerstner.wave_number * still.z;
    float slope = gerstner.height * rate * cos(phase), upright = 1 - gerstner.reach * rate * sin(phase);
    float2 across = -gerstner.way * slope + upright * normal.xz / normal.y;
    float3 tilted = float3(across.x, upright, across.y);
    // The tip of a crest that is as sharp as possible has no slope.
    return dot(tilted, tilted) > 1e-8 ? normalize(tilted) : float3(0, 1, 0);
}
