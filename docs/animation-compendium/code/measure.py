"""Measuring functions of chapter 01. Book axes: +X character's left, +Y up, +Z forward. Metres. Copy as they are."""
import math
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a):
    n = length(a)
    if n < 1e-9: raise ValueError("zero vector: two joints are at the same place")
    return (a[0]/n, a[1]/n, a[2]/n)
def angle_deg(a, b):                                    # 0 to 180, never NaN
    return math.degrees(math.atan2(length(cross(a, b)), dot(a, b)))

def to_book(p, LEFT, UP, FWD, UNITS):
    return (dot(p, LEFT)/UNITS, dot(p, UP)/UNITS, dot(p, FWD)/UNITS)
def to_engine(p, LEFT, UP, FWD, UNITS):
    return tuple(UNITS*(p[0]*LEFT[i] + p[1]*UP[i] + p[2]*FWD[i]) for i in range(3))

def pelvis_frame(hip_l, hip_r, spine_base, spine_next): # left, up, forward of the pelvis
    left = unit(sub(hip_l, hip_r))
    fwd = unit(cross(left, sub(spine_next, spine_base)))
    return left, cross(fwd, left), fwd
def side_of(point, pelvis_pos, left):                   # > 0: character's left. < 0: its right
    return dot(sub(point, pelvis_pos), left)
def hip_flexion_deg(hip, knee, up, fwd):                # positive: knee in front
    t = sub(knee, hip)
    return math.degrees(math.atan2(dot(t, fwd), -dot(t, up)))
def knee_flexion_deg(hip, knee, ankle):                 # 0: straight
    return angle_deg(sub(knee, hip), sub(ankle, knee))
def knee_side(hip, knee, ankle, fwd):                   # > 0: bends the right way. < 0: broken knee
    axis = unit(sub(ankle, hip)); k = sub(knee, hip)
    return dot(sub(k, mul(axis, dot(k, axis))), fwd)
def foot_pitch_deg(heel, ball):                         # positive: toes up. Both points on the SOLE
    d = sub(ball, heel)
    return math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))

def rotate(v, axis, angle_rad):                         # right-hand rule, axis is a unit vector
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return add(add(mul(v, c), mul(cross(axis, v), s)), mul(axis, dot(axis, v)*(1-c)))
