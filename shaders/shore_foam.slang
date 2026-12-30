// The pale line along a shore. It is strongest where the depth is 0 and ends at `width` meters of depth.
// Noise only takes strength away, and never more than three quarters of it, so the line stays closed.
[ForceInline] float shore_foam(float depth, float width, float grain) {
    if (width <= 0) return 0;
    float near = saturate(1 - depth / width), band = near * near * (3 - 2 * near);
    float uneven = lerp(1, 0.25 + 0.75 * smoothstep(0.25, 0.75, grain), lake.foam_irregularity);
    // The first pixel at the edge covers its share of the water alone.
    float edge = saturate(depth / max(fwidth(depth), 1e-5));
    return saturate(0.9 * lake.foam * band * (0.85 + 0.15 * grain) * uneven) * edge;
}
