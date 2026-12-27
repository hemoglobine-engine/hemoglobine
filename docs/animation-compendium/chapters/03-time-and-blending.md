# 03. Time, springs, rotations, blending, loops

`dt` is the time since the last update in seconds. All formulas give the same motion at 30, 60 and 144 frames per second.

### TIME-1 No NaN, ever
DO: Clamp before `acos`: `acos(min(1, max(-1, x)))`. Better: use `atan2(length(cross(a,b)), dot(a,b))` for angles. Never normalise a vector shorter than 1e-9: use the named fallback of the rule you follow.
CHECK: GATE-01.
IF BROKEN YOU SEE: the character disappears or explodes for one frame.
SOURCE: [B9] [F17] [O7].

### TIME-2 Smooth with this formula only
DO:
```
k = 1 - exp(-0.693147 * dt / halflife)      # halflife: seconds after which half of the distance is left
x = x + (goal - x) * k
```
NEVER: `x = lerp(x, goal, 0.1)` per frame, or `lerp(x, goal, rate * dt)`. The first depends on the frame rate. The second passes the goal when `rate * dt > 1`.
CHECK: Run 1 s at 30 and at 144 frames per second. The results differ by less than 0.1 %.
SOURCE: [B7] [B12] [O6].

### TIME-3 A spring that is exact at every dt
DO: Use this critically damped spring for anything that must follow a goal without overshoot: speed, heading, look direction, pelvis height.
```
y  = 1.386294 / halflife                     # 4 ln2 / halflife / 2
j0 = x - goal;  j1 = v + j0*y;  e = exp(-y*dt)
x  = e*(j0 + j1*dt) + goal
v  = e*(v - j1*y*dt)
```
For the ROOT of a character, put the spring on the velocity and integrate the place exactly (goal velocity `q`, velocity `v`, acceleration `a`, place `p`):
```
j0 = v - q;  j1 = a + j0*y;  e = exp(-y*dt)
p  = e*(-j1/(y*y) + (-j0 - j1*dt)/y) + j1/(y*y) + j0/y + q*dt + p
v  = e*(j0 + j1*dt) + q
a  = e*(a - j1*y*dt)
```
VALUE: from standstill the largest acceleration is `goal * y / 2.71828`, at `t = 1/y`. Choose the halflife from the acceleration you want: `halflife = 0.51 * speed / a_max`. Example: 0 to 5 m/s with at most 2 m/s^2 gives 1.27 s.
CHECK: No overshoot from rest: `x` never passes the goal.
NEVER: integrate a stiff spring with `v += a*dt; x += v*dt`. It explodes at large `dt`.
SOURCE: [O6] [O9]. Checked by computation for this book.

### TIME-4 Nothing may jump
DO: When the source of a pose changes (other gait, other target, IK on or off, other rule), do not replace the old value. Keep the difference and let it die away: TIME-9.
CHECK: GATE-10 (root at most 0.2 L per frame) and GATE-11 (no joint changes its speed by more than 2.5 m/s in one frame, 4.5 m/s in a run, and 5 times more than in the frames around it).
IF BROKEN YOU SEE: a snap, a twitch, a blink of the limb.
SOURCE: 0.2 L from [A1]. The two speed limits are set by this book: the reference walk and run stay below them. They are not from a study.

### TIME-5 Rotations take the short way
DO: Before every slerp, nlerp or difference of quaternions: `if dot(a, b) < 0: b = -b`. Normalise after every integration and every weighted sum.
```
d = clamp(dot(a, b), -1, 1)
if d > 0.9995: return normalize(a + t*(b - a))
w = acos(d) * t
return a*cos(w) + normalize(b - a*d)*sin(w)
```
Use nlerp between dense keys. Use slerp for one large swing: nlerp is off by 0.9 degrees for a 90 degree swing and 6.8 for 170.
NEVER: interpolate three Euler angles of a shoulder or hip separately. Never compare or limit the raw components of a quaternion.
CHECK: `dot` of the same bone in neighbouring frames is at least 0.
IF BROKEN YOU SEE: a limb that spins the long way round.
SOURCE: [B3] [B9] [B14] [O10] [O11] [S23].

### TIME-6 A loop closes in place AND in speed
DO: Store frames 0 to N-1. Frame N would equal frame 0 and is not stored. The clip lasts `N / fps`. The root does not loop: it keeps its travelled distance. If a recorded clip does not close, spread the difference over the seam with a curve that also carries the speed:
```
t = clamp(time_since_seam / blend, 0, 1);  d = pose difference;  c = speed difference * blend
offset = (2d + c)*t^3 + (-3d - 2c)*t^2 + c*t + d
```
CHECK: GATE-12, with `"loop": true`.
IF BROKEN YOU SEE: a hitch once per cycle. A doubled last frame shows as a short stop.
SOURCE: [B24] [O12] [O21].

### TIME-7 Blend gaits by phase, never by clock
DO: Keep ONE phase for the whole body. All gaits must have the left contact at phase 0. Read every gait at the same phase, then mix the poses, then plant the feet (FEET-1).
```
rate  = sum(weight[i] / duration[i])
phase = (phase + rate*dt) % 1
```
NEVER: `phase = time * rate`. When `rate` changes, this jumps. Phase is always accumulated.
CHECK: Change the speed from slow to fast in 2 s. GATE-11 and GATE-15 still pass.
IF BROKEN YOU SEE: straight-legged floating in the middle of a walk-to-run blend.
SOURCE: [B4] [B16] [B22] [B31].

### TIME-8 How long a transition lasts
DO: Take the length from this table. Shorten it when the player must see the reaction at once. Then use TIME-9 and not a longer fade.

| Case | Seconds | Source |
|---|---|---|
| walk, run, idle, turn against each other, best length measured per pair | 0.17 to 1.17 | [B17] |
| one walk into another walk, best | 0.5 | [B17] |
| worked example of inertialization in a shipped game | 0.5, cut to 0.3 by its overshoot rule | [B13] |
| older systems, fixed | 0.33 | [B17] |

People notice a difference of about 0.25 s in the length. Finer tuning is useless [B17]. NO SOURCE exists for a table per action (attack, hit, land) of shipped games.
NEVER: hide the wind-up of a new action under a long blend. Start the wind-up when the weight of the new action is above one half (one half: no source).
CHECK: the outgoing motion still moves until its weight is 0. A frozen outgoing pose makes the body lose speed.
SOURCE: [B15] [B17].

### TIME-9 Change the source, keep the difference (inertialization)
DO: At the switch, for each channel: `x0 = old_output - new_value`, `v0 = old_speed - new_speed`. From then on draw `new_value + offset(t)`.
```
t      = clamp(time_since_switch / T, 0, 1)
offset = (2t^3 - 3t^2 + 1)*x0 + (t^3 - 2t^2 + t)*T*v0
```
Rotation: `x0 = 2*log(shortest(old * inverse(new)))` as a rotation vector, output `exp(offset/2) * new`.
If the offset still runs when the next switch comes, add its present value and speed to the new `x0` and `v0`. Always take the OUTPUT that was drawn as "old", not the source.
CHECK: at the switch the drawn pose and its speed do not change (GATE-11).
LIMIT: a large `v0` makes the offset pass zero. Then shorten: `T = min(T, 5*|x0|/|v0|)` when `v0` points toward zero, and set `v0 = 0` when it points away.
SOURCE: [B6] [B10] [B13]. Do not extrapolate the old motion for more than 0.2 s [O8].

### TIME-10 Mix several rotations around the rest pose
DO: `avg = rest * exp(sum(w[i] * log(shortest(inverse(rest) * q[i]))))`, with weights that add to 1.
NEVER: add quaternions one after another with a flip against the running sum. The result depends on the order and can jump.
CHECK: change the order of the inputs. The result differs by less than 0.01 degrees.
SOURCE: [B8].

### TIME-11 Curves between keys
DO: Use a Hermite curve with real speeds at the inner keys. An ease with zero speed at both ends belongs only where the part really stops.
```
p(x) = (2x^3-3x^2+1)*p0 + (3x^2-2x^3)*p1 + (x^3-2x^2+x)*T*v0 + (x^3-x^2)*T*v1        x = time / T
```
Speed at an inner key: `v = (difference before + difference after)/2 per second`. If the two differences have opposite signs, `v = 0`. Else limit it to 3 times the smaller difference. This stops the curve from running past the key, for example a hand through a wall.

| Curve, x in 0..1 | Formula | Use |
|---|---|---|
| smoothstep | `x*x*(3-2*x)` | start and end at rest. Largest speed 1.5 times the mean |
| quintic, minimum jerk | `x*x*x*(x*(6*x-15)+10)` | a reaching hand (chapter 10). Largest speed 1.875 times the mean |

NEVER: linear keys for a body part. The speed jumps at each key.
CHECK: sample the curve 100 times between two keys whose neighbours lie on the outside. No sample is below the smaller or above the larger key by more than 1 % of their difference.
SOURCE: [B1] [B13] [B26].

### TIME-12 Additive layers
DO: Take the layer as a difference to ONE reference pose, the same one in making and in using. Order: mix the normal poses, then add the layers, then compute the skeleton, then IK. Add aiming in the space of the whole body, not in the local space of the bone.
CHECK: a layer with weight 0 changes nothing. A layer made from the reference pose itself changes nothing at weight 1.
IF BROKEN YOU SEE: a constant twist, or an aim that goes sideways when the body leans.
SOURCE: [B10] [B23] [B27].

### TIME-13 Fixed step for physics, smooth step for pictures
DO: Step springs, ropes and ragdolls with a fixed `dt` (0.01 s in the source), at most 0.25 s of catching up per frame. Draw a mix of the last two states: `alpha = rest / dt`. Quaternions with slerp.
On a teleport: set both states and all speeds to the new place. Otherwise the character draws a streak and the springs explode.
CHECK: play the same 5 s at 30 and at 144 pictures per second. The states after the same number of fixed steps are equal.
SOURCE: [B2] [B10].

### TIME-14 Variation without jitter
DO: Vary per swing, not per frame. At each extreme of a joint's swing draw `A = random(-1, 1) * 0.16 * (range of this joint)`. Between extremes go smoothly from A to A with zero slope at the extremes. Arms and head only.
NEVER: noise on the legs of a planted character (slides). Never white noise. Never noise on the output of a spring: put it on its goal.
VALUE: people liked 15 to 17 % of the range. Measured for the arms in running only.
CHECK: planted feet move as before (GATE-05). The number of extremes per second of the joint did not grow.
SOURCE: [B18]. NO SOURCE gives noise settings for standing still.
