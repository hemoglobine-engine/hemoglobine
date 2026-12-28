// Haze and display treatment for another renderer, in GLSL 3.30. Hemoglobine does not load this file: README.md names its own settings.
// World-space haze. air and scene must use the same radiometric scale.
vec3 applyHaze(vec3 scene, vec3 air, float rayMetres, float halfDistance) {
    float t = exp2(-max(rayMetres, 0.0) / max(halfDistance, 0.001));
    return mix(air, scene, t);
}
// Input and return value are both encoded SDR display RGB in [0,1].
// Supply integer pixel coordinates on your chosen world grid before UI.
// Set enabled=false for an exact bypass. No temporal phase. No implicit gamma.
vec3 finishWorld(vec3 encoded, ivec2 pixel, int levels, float strength, bool enabled) {
    if (!enabled) return encoded;
    const int order[16] = int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);
    int index = (pixel.x & 3) + 4 * (pixel.y & 3);
    float d = ((float(order[index])+0.5)/16.0 - 0.5) * clamp(strength,0.0,1.0);
    float r = float(max(levels,2)-1);
    return clamp(floor(clamp(encoded,0.0,1.0)*r+0.5+d)/r,0.0,1.0);
}
