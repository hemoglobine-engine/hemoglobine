# 06. Walking

**Shortest way: use `code/walk.py`.** Fill in the rig sheet (RIG-1), then:
```python
from walk import Rig, Walker
rig = Rig(hip_half=.0875, thigh=.425, shank=.413, ankle_up=.074, ankle_fwd=.045, ball_fwd=.158, toe_fwd=.251,
          spine=.504, shoulder_half=.166, upper_arm=.325, forearm=.255, neck_head=.21, arm_hang_out=8)     # H = 1.75 m
walker = Walker(rig)
joints, gait = walker.step(speed, dt, turn)               # every frame: metres per second, seconds since the last frame, radians per second (+ = to the character's left)
```
`speed` and `turn` may change every frame, but SMOOTHLY: run your wishes through TIME-3 first, half-life 0.25 to 0.5 s. `speed = 0` and `turn = 0`: the character finishes the step, puts the feet side by side and stands. `turn` alone turns it on the spot with steps. Chapter 08 says what happens there.
On a fixed way instead: `Walker(rig, path=lambda s: (x, z, yaw))`, `s` = metres travelled, yaw in radians. Then `turn` is not used.
Start position and direction: set `walker.root.x`, `walker.root.z`, `walker.root.yaw` before the first `step`, never later.
`joints` holds the positions of all joints in book axes. Turn them into bone rotations on the side of your engine. In another language, port the file line by line. Keep the names.

The file passes all gates at 0.6, 1.26 and 1.9 m/s on a straight path and at 1.2 m/s on a circle of 3 m radius. It uses averages of 28 recorded adults (1014 strides) [Lencioni 2019]. Nothing in it was fitted by eye.

### WALK-1 Direction
DO: The chest, the pelvis and the feet point along the path. The front foot lands IN FRONT of the hips.
CHECK: GATE-13, GATE-18.
IF BROKEN YOU SEE: a moonwalk, or a person who falls backwards all the time.
LIMIT: walking backwards or sideways is NOT this table played in reverse. NO SOURCE with curves was found for them. Speeds of one recorded set: forward 1.75, sideways 1.5, backwards 1.25 m/s [B7].

### WALK-2 The two legs are half a cycle apart
DO: `phase_right = phase_left + 0.5`. Each foot is on the ground for the share `duty factor` of its cycle. Two times per stride both feet are on the ground, each time for `duty - 0.5` of the stride.
CHECK: GATE-15, GATE-16.

### WALK-3 One speed gives all other numbers
DO: Compute `v_hat = v / sqrt(9.81 * L)`. Read table 6-1 at `v_hat`, linear between two columns. Then `stride = share * L` and `period = stride / v`. Below the first column keep its values and multiply every movement by `v_hat / 0.233`. Above `v_hat` 0.75 refuse to walk. Use a run.
NEVER: choose the period or the step length by feel.
CHECK: GATE-20.

**Table 6-1. Average ± standard deviation between people**

| Quantity | walk_1 | walk_2 | walk_3 | walk_4 | walk_5 |
| --- | --- | --- | --- | --- | --- |
| speed, m/s at H = 1.75 | 0.69 ± 0.07 | 0.95 ± 0.06 | 1.25 ± 0.07 | 1.50 ± 0.07 | 1.91 ± 0.12 |
| `v_hat` = v / sqrt(g L) | 0.233 ± 0.019 | 0.323 ± 0.016 | 0.425 ± 0.018 | 0.505 ± 0.021 | 0.645 ± 0.042 |
| stride length / L | 1.227 ± 0.120 | 1.376 ± 0.101 | 1.532 ± 0.091 | 1.651 ± 0.077 | 1.829 ± 0.114 |
| steps per minute | 76 ± 8 | 94 ± 6 | 111 ± 5 | 121 ± 6 | 140 ± 9 |
| duty factor (share of the stride on the ground) | 0.650 ± 0.020 | 0.628 ± 0.019 | 0.610 ± 0.011 | 0.598 ± 0.013 | 0.584 ± 0.012 |
| step width / L (heel to heel, sideways) | 0.095 ± 0.022 | 0.104 ± 0.026 | 0.107 ± 0.026 | 0.118 ± 0.032 | 0.108 ± 0.017 |
| mean height of the hip joints / L | 0.969 ± 0.007 | 0.965 ± 0.006 | 0.960 ± 0.006 | 0.957 ± 0.007 | 0.954 ± 0.008 |
| ankle in front of the hips at contact / L | 0.252 ± 0.028 | 0.269 ± 0.026 | 0.292 ± 0.025 | 0.306 ± 0.017 | 0.328 ± 0.027 |
| foot pitch at contact, deg | 13.6 ± 2.6 | 15.4 ± 2.4 | 16.8 ± 2.8 | 18.1 ± 2.9 | 18.3 ± 3.9 |
| foot flat from, % of stride | 6.0 ± 1.0 | 7.5 ± 2.3 | 7.4 ± 2.3 | 7.9 ± 2.7 | 7.7 ± 2.7 |
| heel off at, % | 40.0 ± 4.9 | 37.7 ± 4.3 | 35.5 ± 3.3 | 32.5 ± 3.2 | 30.9 ± 3.1 |
| lowest toe in the swing, mm | 13.3 ± 7.0 | 13.2 ± 6.6 | 14.1 ± 5.9 | 16.7 ± 6.6 | 20.1 ± 9.9 |
|   at, % | 79 ± 2 | 79 ± 3 | 78 ± 2 | 77 ± 2 | 76 ± 3 |

Source: [Lencioni 2019], 28 adults, averaged first per person, then between people. The table was computed for this book.

### WALK-4 The root moves evenly
DO: Move the root along the path at the wanted speed, without surging. Add the small swing of the pelvis (WALK-6, WALK-8) on top of the root, not into it.
CHECK: root speed changes only when the wanted speed changes.

### WALK-5 The feet
DO: chapter 05. Curves: `heel_up_mL`, `ball_up_mL`, `toe_up_mL`, `ball_fwd_stride`, `foot_pitch` in `tables/human.json`. `mL` means thousandths of L. `ball_fwd_stride` goes from print to print: 0 at the old one, 1 at the new one, after subtracting its value at 25 %.
CHECK: GATE-04, GATE-05.

### WALK-6 The body is highest over the straight leg and lowest just after the contact
DO: Take the pelvis height from the leg that carries: place the hip so that this leg has its recorded knee angle. While both feet are down, move the load from the rear leg to the front leg with smoothstep. Then FEET-7.
VALUE: lowest at 2 % and 52 % of the stride, highest at 28 % and 78 %. Whole travel: table 6-4.
CHECK: GATE-19, GATE-21.
IF BROKEN YOU SEE: gliding as if on wheels (no travel), or a bounce at the wrong time that looks like a march on a trampoline.
NEVER: `sin(time)` with its top at the contact of the foot. That is upside down.

### WALK-7 Joint angles are the result. Compare them
CHECK: GATE-22 and this table. The averages of a good walk stay within 15 degrees of it.

**Table 6-2. Joint angles**

**walk_1, 0.69 m/s**, degrees at percent of the stride from the contact of the SAME leg

| % | 0 | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 55 | 60 | 65 | 70 | 75 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 29 | 27 | 24 | 19 | 15 | 7 | 0 | -5 | -6 | -4 | 4 | 13 | 21 | 27 | 30 | 29 |
| knee flexion | 5 | 7 | 9 | 9 | 8 | 7 | 7 | 10 | 14 | 25 | 41 | 54 | 56 | 46 | 14 | 3 |
| ankle, toes up + | -7 | -12 | -8 | -4 | -1 | 4 | 8 | 8 | 2 | -9 | -20 | -16 | -6 | -1 | -5 | -7 |
| foot pitch | 14 | 4 | 1 | 1 | 0 | -1 | -3 | -10 | -20 | -36 | -51 | -49 | -36 | -19 | 9 | 16 |

**walk_3, 1.25 m/s**, degrees at percent of the stride from the contact of the SAME leg

| % | 0 | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 55 | 60 | 65 | 70 | 75 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 32 | 31 | 28 | 22 | 17 | 5 | -6 | -11 | -10 | -5 | 5 | 14 | 23 | 28 | 30 | 30 |
| knee flexion | 7 | 12 | 18 | 17 | 15 | 8 | 5 | 12 | 22 | 37 | 53 | 60 | 59 | 49 | 13 | 3 |
| ankle, toes up + | -7 | -11 | -7 | -3 | -1 | 3 | 6 | 3 | -8 | -23 | -24 | -15 | -7 | -4 | -6 | -7 |
| foot pitch | 17 | 6 | 1 | 0 | -0 | -2 | -5 | -18 | -34 | -52 | -54 | -47 | -35 | -19 | 11 | 20 |

**walk_5, 1.91 m/s**, degrees at percent of the stride from the contact of the SAME leg

| % | 0 | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 55 | 60 | 65 | 70 | 75 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 39 | 39 | 37 | 32 | 24 | 7 | -8 | -13 | -10 | -3 | 7 | 17 | 26 | 32 | 36 | 35 |
| knee flexion | 12 | 18 | 26 | 26 | 22 | 8 | 3 | 14 | 26 | 43 | 56 | 62 | 59 | 50 | 18 | 8 |
| ankle, toes up + | -7 | -12 | -7 | -3 | -0 | 2 | 1 | -9 | -23 | -30 | -22 | -13 | -6 | -2 | -5 | -7 |
| foot pitch | 19 | 7 | 2 | -0 | -1 | -3 | -11 | -31 | -49 | -54 | -52 | -44 | -31 | -16 | 13 | 21 |

The ankle is given against its value with the flat foot under the body (15 to 30 %).
KNOWN DIFFERENCE of `code/walk.py`: root mean square 5 to 7 degrees at the stance knee up to 1.4 m/s, 7 to 10 above. Largest: 22 instead of 11 degrees at 4 %, 15 instead of 25 at 56 %.

### WALK-8 Pelvis and shoulders
DO: Use table 6-3. The pelvis turns the hip of the landing leg FORWARD. The shoulders turn against the pelvis. The hip of the leg that carries is HIGHER than the other one during the first third of the stance. The pelvis moves toward the standing foot.

**Table 6-3. One stride of the body at 1.25 m/s. 0 is the contact of the LEFT foot**

| walk_3, 1.25 m/s, % of the LEFT stride | 0 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 90 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pelvis up and down, mm at L = 0.91 m | -19 | -9 | 10 | 18 | 1 | -19 | -9 | 10 | 18 | 1 |
| pelvis to the side, mm (+ left) | -10 | 7 | 15 | 18 | 15 | 10 | -7 | -15 | -18 | -15 |
| pelvis yaw, deg (+ left) | -3.5 | -3.2 | -3.8 | -1.9 | 0.8 | 3.5 | 3.2 | 3.8 | 1.9 | -0.8 |
| pelvis roll, deg (+ left side up) | 0.2 | 3.7 | 2.8 | 0.4 | -0.2 | -0.2 | -3.7 | -2.8 | -0.4 | 0.2 |
| shoulder yaw, deg | 3.0 | 2.3 | -0.5 | -2.7 | -3.6 | -3.0 | -2.3 | 0.5 | 2.7 | 3.6 |
| shoulder roll, deg | -0.8 | -1.7 | -1.4 | -0.3 | 0.5 | 0.8 | 1.7 | 1.4 | 0.3 | -0.5 |
| trunk lean, deg (+ forward) | 3.6 | 2.5 | 3.1 | 3.6 | 3.8 | 3.6 | 2.5 | 3.1 | 3.6 | 3.8 |
| head yaw, deg | 1.6 | 0.9 | 0.6 | -0.3 | -1.4 | -1.6 | -0.9 | -0.6 | 0.3 | 1.4 |
| upper arm, deg (+ forward), same-side contact at 0 | -19 | -16 | -11 | -4 | 1 | 2 | -3 | -7 | -13 | -18 |
| elbow flexion, deg | 23 | 21 | 25 | 32 | 39 | 41 | 38 | 31 | 27 | 25 |

**Table 6-4. Size of the movements by speed**

| Whole range, lowest to highest | walk_1 | walk_2 | walk_3 | walk_4 | walk_5 |
| --- | --- | --- | --- | --- | --- |
| pelvis up and down, mm at L = 0.91 m | 25 | 31 | 38 | 43 | 47 |
| pelvis to the side, mm | 55 | 41 | 35 | 30 | 27 |
| pelvis yaw, deg | 9 | 8 | 8 | 8 | 10 |
| pelvis roll, deg | 5 | 6 | 8 | 8 | 11 |
| shoulder yaw, deg | 7 | 8 | 7 | 7 | 7 |
| upper arm, deg | 11 | 17 | 22 | 26 | 31 |
| elbow, deg | 11 | 14 | 21 | 27 | 33 |
| head up and down, mm | 24 | 30 | 37 | 40 | 42 |

CHECK: at the left contact: x of the pelvis moves to the left afterwards, yaw of the pelvis is negative, yaw of the shoulders is positive.
IF BROKEN YOU SEE: a catwalk (too large), a toy soldier (zero), a drunk (sideways in the wrong phase).

### WALK-9 Arms swing against the legs
DO: The LEFT arm is furthest back when the LEFT foot lands, and furthest forward at the contact of the right foot. The elbow bends more in front than behind. The curve is in `upperarm_flex` and `elbow_flex`. Below 0.8 m/s the arms may swing twice per stride [W7].
CHECK: GATE-17.
IF BROKEN YOU SEE: a pacing camel.
LIMIT: `upperarm_flex` was measured with skin markers. Its zero is a few degrees off the hanging arm.

### WALK-10 Trunk and head
DO: Lean the trunk forward by 2 to 4 degrees. Keep the head almost still in space: it turns by less than 2 degrees and looks where the character goes.
CHECK: head yaw against the path below 5 degrees unless the plan says that it looks at something.

### WALK-11 Standing
DO: Feet side by side, `step width` of table 6-1 apart or more, knees nearly straight (recorded standing leg length: 0.994 of thigh + shank). The hip joints stand 0.066 H in front of the ankles in quiet standing. Weight between the feet. Breathing: chapter 10.
NEVER: play the walk at speed 0.
CHECK: `kind: "stand"`: GATE-05, GATE-06, and the ground point of the centre of mass inside the outline of the feet (UPPER-16).
SOURCE: [Lencioni 2019], standing trial.

### WALK-12 Other kinds of walk
**Table 6-5**

| Quantity | toe walk | heel walk | walk_3 |
| --- | --- | --- | --- |
| speed, m/s at H = 1.75 | 1.04 ± 0.19 | 0.71 ± 0.14 | 1.25 ± 0.07 |
| `v_hat` = v / sqrt(g L) | 0.352 ± 0.060 | 0.239 ± 0.040 | 0.425 ± 0.018 |
| stride length / L | 1.298 ± 0.147 | 0.804 ± 0.129 | 1.532 ± 0.091 |
| steps per minute | 108 ± 14 | 121 ± 17 | 111 ± 5 |
| duty factor (share of the stride on the ground) | 0.617 ± 0.017 | 0.570 ± 0.025 | 0.610 ± 0.011 |
| step width / L (heel to heel, sideways) | 0.129 ± 0.036 | 0.181 ± 0.041 | 0.107 ± 0.026 |
| mean height of the hip joints / L | 1.011 ± 0.019 | 0.985 ± 0.006 | 0.960 ± 0.006 |
| ankle in front of the hips at contact / L | 0.202 ± 0.043 | 0.185 ± 0.042 | 0.292 ± 0.025 |
| foot pitch at contact, deg | -16.2 ± 5.4 | 22.0 ± 2.9 | 16.8 ± 2.8 |
| foot flat from, % of stride | 0.0 ± 0.0 | 31.5 ± 3.5 | 7.4 ± 2.3 |
| heel off at, % | 20.3 ± 0.7 | 56.1 ± 2.7 | 35.5 ± 3.3 |
| lowest toe in the swing, mm | 16.6 ± 6.6 | 33.3 ± 17.4 | 14.1 ± 5.9 |
|   at, % | 80 ± 4 | 66 ± 2 | 78 ± 2 |

The curves `toe_walk` and `heel_walk` are in the same file. Differences between sneaking, tired, proud and sad walks: chapter 11. For those, NO SOURCE gives full curves.
CHECK: toe walk: the heel never touches. Heel walk: ball and toe never touch. GATE-05.
