# 01. The contract: axes, signs, units, words

Every number in this book uses the definitions on this page. If your engine uses others, convert at the border (section 1.2). Never convert inside a formula.

## 1.1 Axes

The book uses one right-handed space.

| Axis | Direction, seen by the character itself |
|---|---|
| +X | to the character's own LEFT |
| +Y | up, against gravity |
| +Z | forward, where the chest points |

"Left" always means the character's own left. When the character faces the camera, its left hand is on the RIGHT side of the picture. Never decide left or right from a picture. Decide with `side_of` in 1.6.

## 1.2 Converting from your engine

Fill in this table once, before any other work. Write the engine's axis, with its sign, for each row.

| Question about your engine | Your answer |
|---|---|
| Which axis points up? | |
| Which axis points forward out of the character's chest in the rest pose? | |
| Which axis points to the character's own left in the rest pose? | |
| How many engine units are 1 metre? | |

Then use only these two functions at the border. `LEFT`, `UP`, `FWD` are the three answers as unit vectors in engine axes. `UNITS` is the last answer.

```python
def to_book(p, LEFT, UP, FWD, UNITS):
    dot = lambda a, b: a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
    return (dot(p, LEFT)/UNITS, dot(p, UP)/UNITS, dot(p, FWD)/UNITS)

def to_engine(p, LEFT, UP, FWD, UNITS):
    return tuple(UNITS*(p[0]*LEFT[i] + p[1]*UP[i] + p[2]*FWD[i]) for i in range(3))
```

These functions also work for left-handed engines, because they convert positions, not rotations. For a left-handed engine, do not copy quaternions or Euler angles across the border. Send joint positions across and build the rotations on the engine's side.

## 1.3 Units

| Quantity | Unit |
|---|---|
| length | metre (m). Small lengths are in millimetres (mm) and say so |
| time | second (s) |
| angle in text and tables | degree |
| angle inside code | radian. A name that ends in `_deg` holds degrees |
| speed | m/s |
| frame count | always written with its rate: "4 frames at 30 fps". A frame count without a rate is not a value |

Body sizes used for scaling:

| Symbol | Meaning |
|---|---|
| `H` | standing height, sole to top of head, rest pose |
| `L` | straight leg: length of the thigh + length of the shank + height of the ankle joint above the sole. Add the three bone measures. Do NOT read the height of the hip from the rest pose: a rest pose may stand with bent knees |
| `v_hat` | speed without units: `v / sqrt(g * L)`. Two characters of different size move alike at the same `v_hat` |
| `g` | 9.81 m/s^2 |

## 1.4 Joint angles

Angles are defined by the geometry of the body, never by the local axes of a bone. Two rigs give the same number for the same pose.

| Angle | Zero | Positive means | Same motion as a rotation about |
|---|---|---|---|
| hip flexion | thigh in line with the pelvis | knee goes FORWARD | -X |
| knee flexion | leg straight | heel goes to the buttock. Never negative | +X |
| ankle dorsiflexion | foot at 90 degrees to the shank | toes go UP toward the shin | -X |
| foot pitch | sole flat on level ground | toes higher than the heel | -X |
| trunk lean | trunk vertical | chest goes FORWARD | +X |
| shoulder flexion | arm hangs | hand goes FORWARD | -X |
| elbow flexion | arm straight | hand goes to the shoulder. Never negative | -X |
| yaw | facing +Z | turns to the character's LEFT | +Y |
| roll | level | the LEFT side goes UP | +Z |

"Rotation about +X" follows the right-hand rule: thumb along +X, fingers curl in the positive direction. It carries +Y toward +Z.

## 1.5 Words with one meaning

| Word | Meaning in this book | Do not confuse with |
|---|---|---|
| step | from the contact of one foot to the next contact of the OTHER foot | stride |
| stride, cycle | from the contact of one foot to the next contact of the SAME foot. Two steps for a biped | step |
| step length | forward distance between the two footprints of one step | stride length, which is twice as long |
| cadence | steps per minute | strides per minute |
| phase | position in the cycle, 0 up to but not including 1. Phase 0 is the contact of the LEFT foot. The right foot contacts at 0.5 | time |
| leg phase | phase counted from the contact of THAT leg. Left: `phase`. Right: `(phase + 0.5) % 1` | phase |
| contact | the first instant at which any part of the foot touches the ground | foot flat |
| foot flat | heel and ball both on the ground | contact |
| toe-off | the last instant at which any part of the foot touches the ground | heel-off |
| stance | contact to toe-off of one foot | foot flat |
| swing | toe-off to the next contact of the same foot | flight |
| duty factor | stance time divided by cycle time, for one foot | |
| flight | no foot touches the ground | swing |
| planted | in stance. The touching point must not move over the ground | |
| root | the point that carries the character through the world, on the ground below the pelvis | pelvis |
| rest pose | the pose in which the mesh was bound to the skeleton | idle pose |

## 1.6 The measuring functions

Every check in this book uses these functions. They take joint POSITIONS in book axes, so they work for any rig. The file `code/measure.py` holds them. Use the file or copy them as they are.

```python
import math
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def length(a): return math.sqrt(dot(a, a))
def unit(a):
    n = length(a)
    if n < 1e-9: raise ValueError("zero vector: two joints are at the same place")
    return (a[0]/n, a[1]/n, a[2]/n)
def angle_deg(a, b):                                   # 0 to 180, never NaN
    return math.degrees(math.atan2(length(cross(a, b)), dot(a, b)))

def pelvis_frame(hip_l, hip_r, spine_base, spine_next): # returns left, up, forward of the pelvis
    left = unit(sub(hip_l, hip_r))
    up = sub(spine_next, spine_base)
    fwd = unit(cross(left, up))
    return left, cross(fwd, left), fwd

def side_of(point, pelvis_pos, left):                   # > 0: character's left. < 0: its right
    return dot(sub(point, pelvis_pos), left)

def hip_flexion_deg(hip, knee, up, fwd):                # positive: knee in front
    t = sub(knee, hip)
    return math.degrees(math.atan2(dot(t, fwd), -dot(t, up)))

def knee_flexion_deg(hip, knee, ankle):                 # 0: straight
    return angle_deg(sub(knee, hip), sub(ankle, knee))

def knee_side(hip, knee, ankle, fwd):                   # > 0: bends the right way. < 0: broken knee
    axis = unit(sub(ankle, hip)); k = sub(knee, hip); s = dot(k, axis)
    return dot(sub(k, (axis[0]*s, axis[1]*s, axis[2]*s)), fwd)

def foot_pitch_deg(heel, ball):                         # positive: toes up. Both points on the SOLE
    d = sub(ball, heel)
    return math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
```

`fwd` in `knee_side` is the forward direction of the pelvis. If the character lies, rolls or flips, the pelvis carries `fwd` with it, so the test stays valid. Do not replace it with world +Z.

## 1.7 Proof that your conversion is right

Do this before any animation. Load the character in its rest pose, read the joint positions, convert them with `to_book`, and check every line. If one line fails, the table in 1.2 is wrong. Fix the table. Never fix it by flipping a sign somewhere else.

| Id | Check | Must be |
|---|---|---|
| AXES-1 | y of the head minus y of the ankles | above 0 |
| AXES-2 | x of the left hand minus x of the right hand | above 0 |
| AXES-3 | z of the left toe minus z of the left heel | above 0 |
| AXES-4 | y of the head | between 0.5 and 3.0 for a human. Outside: `UNITS` is wrong |
| AXES-5 | `to_engine(to_book(p))` minus `p`, for any joint | below 0.0001 units in every axis |
