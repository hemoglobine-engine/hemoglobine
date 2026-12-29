// Uniform one-sided emitters. Direction is the front normal. The two spanning
// vectors follow the group even when the face is vertical or rolled.
static const float PANEL_PI = 3.14159265;
struct Panel { float3 center, x, y; float area; int edges; };

[ForceInline] Panel emitting_face(LightData lamp, float3 to_light) {
    float width = length(lamp.panel.xyz), height = abs(lamp.panel.w);
    bool disc = lamp.panel.w < 0;
    // Match level_commands.CIRCLE_PARTS for the rim.
    Panel p = { to_light, lamp.panel.xyz, cross(lamp.direction_cone.xyz, lamp.panel.xyz) * (height / width),
                disc ? PANEL_PI * height * height : 4 * width * height, disc ? 32 : 4 };
    return p;
}

[ForceInline] float3 rim_point(Panel p, int i) {
    if (p.edges == 4) return p.center + (i == 1 || i == 2 ? p.x : -p.x) + (i >= 2 ? p.y : -p.y);
    float angle = (2 * PANEL_PI / p.edges) * i;
    return p.center + cos(angle) * p.x + sin(angle) * p.y;
}

// Heitz, Dupuy, Hill and Neubelt (SIGGRAPH 2016). Projected solid angle
// is half the signed sum of great-circle arcs times their axial cosines.
// Unnormalised endpoints cancel in both the angle and the projection.
[ForceInline] float projected_arc(float3 a, float3 b) {
    float3 axis = cross(a, b);
    float sine = length(axis);
    if (sine == 0) return 0;
    return (axis.z / sine) * atan2(sine, dot(a, b));
}

float panel_cosine(Panel p) {
    float sum = 0;
    float3 enter = 0, leave = 0;
    float3 a = rim_point(p, p.edges - 1);
    for (int i = 0; i < p.edges; ++i) {
        float3 b = rim_point(p, i);
        // A convex face crosses the horizon at most twice. Close the clipped
        // polygon along the horizon, including when the centre is below it.
        if (a.z > 0 && b.z > 0) sum += projected_arc(a, b);
        else if ((a.z > 0) != (b.z > 0)) {
            float3 cut = float3(lerp(a.xy, b.xy, a.z / (a.z - b.z)), 0);
            if (a.z > 0) {
                sum += projected_arc(a, cut);
                leave = cut;
            } else {
                sum += projected_arc(cut, b);
                enter = cut;
            }
        }
        a = b;
    }
    return min(PANEL_PI, abs(sum + projected_arc(leave, enter)) * 0.5);
}

// Fog has no receiver plane. Sum triangle solid angles (van Oosterom
// and Strackee, 1983) and evaluate phase in the centre direction.
float panel_solid_angle(Panel p) {
    float3 c = normalize(p.center), a = normalize(rim_point(p, p.edges - 1));
    float sum = 0;
    for (int i = 0; i < p.edges; ++i) {
        float3 b = normalize(rim_point(p, i));
        sum += atan2(abs(dot(c, cross(a, b))), 1 + dot(c, a) + dot(c + a, b));
        a = b;
    }
    return 2 * sum;
}

[ForceInline] Panel face_in_frame(Panel p, float3 normal, float3 tangent) {
    float3 side = cross(normal, tangent);
    float3x3 frame = float3x3(tangent, side, normal);
    p.center = mul(frame, p.center);
    p.x = mul(frame, p.x);
    p.y = mul(frame, p.y);
    return p;
}

[ForceInline] float3 panel_tangent(float3 normal) {
    return normalize(cross(normal, abs(normal.x) < abs(normal.y) ? float3(1, 0, 0) : float3(0, 1, 0)));
}

[ForceInline] float panel_diffuse(Panel p, float3 normal) {
    return panel_cosine(face_in_frame(p, normal, panel_tangent(normal))) / p.area;
}
