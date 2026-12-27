# 09. Jump, land, trip, fall, get up

There is no reference code for this chapter. Build each movement as poses with times (chapter 11) from the tables, solve the legs with FEET-7 and FEET-8, and check with `kind: "jump"` or `"action"`.

### JUMP-1 In the air only gravity moves the body
DO: From the last toe off the ground to the first contact:
```
position = p0 + v0*t + (0, -9.81, 0)*t*t/2        # of the centre of mass. For a stiff pose use the pelvis
speed at take-off for a height h:   vy = sqrt(2*9.81*h)
time in the air back to the same height:   t = 2*vy/9.81
```
| Height, m | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 1.0 |
|---|---|---|---|---|---|---|
| vy, m/s | 1.40 | 1.98 | 2.43 | 2.80 | 3.13 | 4.43 |
| time in the air, s | 0.29 | 0.40 | 0.49 | 0.57 | 0.64 | 0.90 |

A game may choose another gravity. Then use ONE value for the whole jump, for all characters, and tell it to `check.py`: field `gravity`.
The sideways speed is constant in the air. The body cannot start or stop to turn as a whole. It can only bring parts closer (faster) or further away (slower).
NEVER: an ease curve or spline for the height. Never a hold at the top.
CHECK: GATE-06.
IF BROKEN YOU SEE: a body on a wire.

### JUMP-2 Before a jump the body goes down
DO: standing, down, up, take-off. Never straight up from standing.
VALUE, jump on the spot:

| | Own choice, highest jump | As quick as possible |
|---|---|---|
| Depth of the centre of mass, m | 0.36 ± 0.05 | 0.12 ± 0.04 |
| Time down, s | 0.70 ± 0.19 | 0.28 ± 0.06 |
| Time up to take-off, s | 0.30 ± 0.03 | 0.17 |
| Height, m | 0.37 ± 0.04 | 0.29 |

[R21] [R24]. Whole time to take-off of 178 professionals: 0.85 ± 0.24 s [R23]. Two thirds down, one third up [R25].
Fastest down 1.15 m/s, fastest up 2.68 m/s, at take-off 2.54 m/s: the body is a little slower again in the last moment [R22].
FOR A GAME: a player who presses a button cannot wait 0.85 s. Shorten the time down, keep the pose. The shortest measured whole time is 0.45 s. Below that you leave human timing: write it in the plan as a decision.
CHECK: lowest point of the pelvis before the take-off, 0.12 to 0.42 m below standing.
IF BROKEN YOU SEE: a rocket.

### JUMP-3 Joints of the jump
VALUE at the lowest point, flexion in degrees: knee 108 ± 10, hip 104 ± 10 (volleyball players, deep) [R25]. Professionals of basketball bend less: knee 49, hip 41, ankle 16 more than in standing [R23].
DO: The hips open first, then the knees 0.06 to 0.2 s later, then the ankles 0.06 to 0.08 s later, take-off 0.12 to 0.13 s after that [R26].
Arms: back during the way down. They swing up from 76 % of the time to take-off. The legs begin to push at 66 % [R25]. Arms give 38 % more height.
At take-off the body is stretched and stands on the toes. NO SOURCE gives the joint angles there.
CHECK: order of the three joints in a plot of the angles.

### JUMP-4 In the air the legs prepare the landing
DO: The knees are straightest 0.055 s before the contact, 6 to 8 degrees (two legs) or 2 to 5 (one leg). At the contact they are already bent: 16 to 18 (two legs), 9 to 10 (one leg) [R27].
Toes touch first: ankle 8 to 21 degrees pointed at the contact [R28].
Give the time of the landing from JUMP-1 to the legs. Do not wait for a contact sensor.
CHECK: knee at the contact 9 to 32 degrees.
IF BROKEN YOU SEE: legs that hang like ropes, then break at the ground.

### JUMP-5 Landing bends the legs, always
VALUE, largest knee flexion [R29] [R28]:

| Style | from 0.22 m | from 0.44 m | from 0.76 m |
|---|---|---|---|
| soft | 76 | 88 | |
| natural | 51 | 67 | 92 ± 16 |
| stiff | 45 | 59 | |

Hip at most 51 to 61 degrees. The deepest point comes 0.23 ± 0.07 s after the contact.
The feet do not move after the contact. The body moves down over them: speed at the contact goes to 0 without a jump.
NO SOURCE gives the time until the body stands again.
CHECK: GATE-05, GATE-11. Pelvis speed just before the contact and just after it: difference below 20 %.
IF BROKEN YOU SEE: a statue that is put down on the floor.

### JUMP-6 Running jump
NO SOURCE was read for the angles. DO: the last contact as in a run (table 7-1), take-off from ONE foot, JUMP-1 in the air, JUMP-4 and JUMP-5 for the landing, then the run goes on with the other foot. Mark all other numbers as `# no source`.
CHECK: GATE-06. Sideways speed of the pelvis in the air is constant within 2 %.

### JUMP-7 Trip
VALUE, foot stopped in the middle of the swing at 1.1 m/s [R32]: 0.51 to 0.62 s from the hit to the landing of the saving step. That step is 0.87 to 1.05 m long. The trunk leans forward by 16 to 19 degrees at this landing and by 18 to 23 during the next 0.1 s.
Two ways: put the caught foot down at once and step over with the other leg (87 % for a brick), or lift the caught foot over it (13 %).
DO: The caught foot stops. The body goes on.
CHECK: the caught foot has speed 0 while it is caught. The pelvis keeps at least half of its speed until the saving foot lands.
IF BROKEN YOU SEE: the whole body stops with the foot.

### JUMP-8 Fall
VALUE [R33]: 0.70 to 0.75 s from the loss of balance to the ground. The first 0.2 to 0.3 s are passive: the head keeps its place in space for 0.14 s, the trunk for 0.11 s. Arms start after 0.07 to 0.11 s.
DO: The hands reach for the ground in every direction of the fall. Hand and pelvis hit within 0.05 s of each other in most falls [R34]. Forward after a trip, backward or sideways after a slip.
Height of the hips while falling freely: JUMP-1. A body that tips over its feet is slower at first.
CHECK: a hand touches before or within 0.05 s of the pelvis.
IF BROKEN YOU SEE: a tree.

### JUMP-9 Get up
VALUE, 20 people of 66 to 81 years from lying on the back [R35]: 6.4 ± 2.0 s. Hip up to 89 to 97 degrees, knee 118 to 129, ankle 30.
Order used most (60 %): sit up, turn to the side, hands and knees or one knee, stand up.
NO SOURCE for young adults was readable. A game makes it shorter: 1.5 to 2.5 s is a decision, not a measurement. Keep the ORDER of the supports: at each moment something carries the body (FEET-5).
CHECK: the centre of mass is over the supporting hands, knees and feet in each key pose.
IF BROKEN YOU SEE: a body that is pulled up by its chest.

### JUMP-10 Roll
NO SOURCE. Physics only: the point that touches the ground does not slide, so the body moves forward by the arc that rolled over the ground. Radius of the curled body times angle in radians = distance.
CHECK: distance of the pelvis per full turn = 2 * pi * radius, within 10 %.
