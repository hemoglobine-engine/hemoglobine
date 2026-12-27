# 08. Start, stop, turn, curve, slope, stairs

`code/walk.py` does MOVE-1 to MOVE-5 and MOVE-7 by itself. Drive it without a path:
```python
walker = Walker(rig)
joints, gait = walker.step(speed, dt, turn)     # m/s, seconds, radians per second (+ turns left). All three may change every frame
```
Smooth `speed` and `turn` before you pass them (TIME-3, exact critically damped spring, half-life 0.35 s). Set them to exactly 0 when the wish is 0 and the value is below 0.01.

**Tested range, all gates pass, no foot slides:** starts and stops 0 to 1.9 m/s with half-life 0.25 to 0.5 s, at 30, 60 and 120 frames per second. Turning on the spot 59, 81 and 105 degrees per second. Walking at 1.2 m/s with 0.6 radians per second left, then right. Above 1 radian per second while walking the shanks can touch.
**Runner:** curves up to a lean of 10 degrees at 3 m/s and 9 at 3.5. At 4.5 m/s a lean of 8 degrees FAILS, less was not tested. Speed changes from -3 to +3 m/s per second.

### MOVE-1 Standing means that nothing below the hips moves
DO: When speed and turn are 0 and both feet are in place, stop the clock of the legs. Breathing and small movements of the trunk go on (chapter 10).
CHECK: both ankles move by 0.0 mm while standing.
IF BROKEN YOU SEE: marching on the spot, or feet that tremble.

### MOVE-2 The first step starts at once, with the foot on the side of the turn
DO: From standing, lift one foot in the first frames of the movement: the left one for a turn to the left, else either one. Its first swing starts from a FLAT foot. Its height grows during the swing.
VALUE: people need 5 ± 1 walking steps from standing to 2 m/s, and gain 0.42 m/s per second in the last three of them [R17].
CHECK: GATE-05 and GATE-11 over the first 1.5 s.
IF BROKEN YOU SEE: the body glides away before a foot moves, or the heel jumps up in one frame.

### MOVE-3 Move the swinging foot relative to the BODY, not between two points in the world
DO:
```
at lift-off:  start = position of the foot seen from the body (left, forward)
every frame:  goal  = position of the next print seen from the body AT THE LANDING
              foot  = start + (goal - start) * share(phase)        # share from the recording: 0 at lift-off, 1 at the landing
              world = body now + foot, turned by the yaw of the body
from leg phase 0.9 on: the next print does not move any more
```
A small step (start, stop, turn) lifts the foot less, but keeps the clearance of a full step above the ground at every moment. A foot that is less than 20 mm from its place stays where it is.
WHY: between two world points the foot runs ahead of a body that only starts to move. The leg becomes straight in the middle of the swing and the knee snaps.
CHECK: GATE-05, GATE-11 for: start, stop, speed change in the middle of a swing, bend left then right.

### MOVE-4 Turning on the spot is done with steps
DO: Never rotate a character on standing feet. No foot turns by more than 75 degrees in one step. Shorten the stride time when the wanted turn is faster: `period = min(period, 75 degrees / turn rate)`.
VALUE, turn of 180 degrees, 21 adults [X2]:

| | slow | normal | fast |
|---|---|---|---|
| Time | 3.05 s | 2.22 s | 1.72 s |
| Steps | 4.3 | 3.4 | 3.0 |
| Degrees per step | 73 | 75 | 79 |

CHECK: yaw of a planted foot changes by 0.0 degrees.
IF BROKEN YOU SEE: a figure on a turntable.

### MOVE-5 A turn starts at the head
DO: Order: head, chest, pelvis, leading foot, trailing foot.
VALUE [X2]:

| Starts after the head, s | slow | normal | fast |
|---|---|---|---|
| chest | 0.04 | 0.04 | 0.03 |
| pelvis | 0.12 | 0.06 | 0.05 |
| leading foot | 0.38 | 0.28 | 0.17 |
| trailing foot | 0.72 | 0.59 | 0.37 |
| most that the head is ahead of the chest, degrees | 16 | 18 | 22 |
| highest speed of the head, degrees per second | 137 | 181 | 272 |

Another study of 12 adults found that head, chest and pelvis start within 0.04 s of each other, and that the head is ahead by 9 degrees (slow) to 21 (fast) [C31]. Both agree on: head ahead in ANGLE, feet clearly later.
In the code: the head looks where the body will face 0.23 s later. In curves the head turns into the curve first in the same way.
CHECK: plot the yaw of head, chest and pelvis. Each curve is behind the one before it.
IF BROKEN YOU SEE: a robot that turns like one block.

### MOVE-6 Change between walk and run
DO: Speeds: RUN-1. Change when one foot has just taken the load. That foot keeps its print. The other leg goes on with its swing: do not restart it. Everything else fades with inertialization (TIME-9) over one step.
NEVER: a cross-fade of the walking feet and the running feet. While one gait has a foot on the ground and the other one has it in the air, the mean slides.
STATE OF THE CODE: `walk.py` and `run.py` are two separate programs. This change is NOT in them. Two tests for this book: fading offsets of whole feet slid by 300 mm and more. Letting the leg in the air finish its swing by this rule passed the gate in 73 of 192 runs, the others mostly showed a knee pop (GATE-11). If you need it, build it by this rule and prove it with GATE-05.
CHECK: record 1 s before and 2 s after the change with `kind: "action"`: GATE-05, GATE-11, GATE-03.
SOURCE: [R17] for the change step, [B6] for the fading of offsets.

### MOVE-7 Lean into a curve
DO: `lean = atan(speed * turn_rate / 9.81)` toward the inside. Turn the whole body about the ground under it: the pelvis goes inward by `sin(lean) * its height`, the trunk leans with it. The prints stay on the path.
VALUE: 1.2 m/s with 0.6 radians per second: 4 degrees. 3.5 m/s on a circle of 8 m radius: 9 degrees.
CHECK: GATE-14. Without the lean the inner shank runs through the outer one in tight curves.
SOURCE: physics, balance of weight and centrifugal force. No recording of walking in curves was found.

### MOVE-8 Stopping from a run
VALUE from a sprint of 20 m [R19]: 7.35 m/s to 0 in 1.5 s and 6.9 m, 4.4 m/s per second on average, 8.5 at most. Shorter sprints:

| Sprint before it, m | 5 | 10 | 15 | 20 |
|---|---|---|---|---|
| Distance to stop, m | 2.9 | 4.9 | 6.6 | 7.9 |
| Time to stop, s (another study) | 0.58 | 0.87 | 1.05 | 1.23 |

DO: The braking foot lands 0.39 to 0.44 m IN FRONT of the centre of mass. The knee is straighter at the contact than in a normal run and then bends up to 106 to 119 degrees in the hardest stops. The trunk leans back against the run.
NO SOURCE gives the backward lean in degrees. `run.py` does not contain this movement: it slows down by up to 3 m/s per second without a braking pose.
CHECK: distance and time to stop from the table for the same starting speed, within 25 %. At each braking contact the ankle is in front of the pelvis.
IF BROKEN YOU SEE: a runner who stops like a car without a driver.

### MOVE-9 Sharp turn in a run (cut)
VALUE [R19] [R20]:

| Turn | Last contact, s | Braking steps before it (run-up 4 m / 20 m) |
|---|---|---|
| 45 | 0.20 | 0.4 / 2.9 |
| 90 | 0.30 | 2.7 / 5.4 |
| 135 | | 3.3 / 6.4 |
| 180 | 0.51 | 3.3 / 6.3 |

90 degree cut at 4.6 m/s: the step before takes 1.1 m/s away. The foot is set 0.31 m to the outside, already turned by 17 degrees. Knee 23 degrees at the contact, 63 at most. Trunk 13 degrees forward, 15 to 27 degrees sideways.
DO: brake first, plant the outside foot, turn the body over it, push off in the new direction.
CHECK: the direction of travel changes only while a foot is on the ground (JUMP-1). Time of the last contact from the table.
IF BROKEN YOU SEE: the path has a corner, but the legs do not know it.

### MOVE-10 Slopes
DO: FEET-12 for the feet. In addition the POSE changes. Interpolate table 8-1 by the angle of the slope.
VALUE, lean of the trunk forward: level -1 to 2 degrees, 7.5 up: 5 to 7, 10 up: 7 to 9, 7.5 down: -2 to 0, 10 down: -2 to -1. That is against the vertical, NOT against the slope.
CHECK: uphill the largest hip flexion is 47 degrees at 7.5 and 55 at 10 (level 30).
IF BROKEN YOU SEE: a body at a right angle to the slope, that would fall.
SOURCE: [Vielemeyer 2026], averaged for this book.

**Table 8-1. Slopes, percent of the stride from the contact**

Hip flexion

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 degrees down | 22 | 24 | 17 | 8 | 2 | -4 | 1 | 16 | 24 | 22 |
| 7.5 down | 22 | 24 | 16 | 6 | -1 | -6 | -1 | 15 | 24 | 23 |
| level | 30 | 27 | 16 | 4 | -6 | -12 | -7 | 13 | 27 | 29 |
| 7.5 up | 47 | 41 | 27 | 13 | -1 | -9 | -3 | 17 | 35 | 44 |
| 10 up | 55 | 47 | 32 | 15 | 1 | -9 | -2 | 20 | 40 | 51 |

Knee flexion

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 degrees down | -1 | 19 | 25 | 21 | 22 | 29 | 53 | 70 | 50 | 10 |
| 7.5 down | -2 | 17 | 21 | 15 | 15 | 22 | 47 | 67 | 49 | 9 |
| level | -3 | 10 | 10 | 3 | -3 | 3 | 28 | 58 | 49 | 12 |
| 7.5 up | 17 | 25 | 20 | 9 | -0 | 1 | 24 | 56 | 53 | 26 |
| 10 up | 27 | 33 | 25 | 10 | -1 | -1 | 21 | 55 | 56 | 36 |

Ankle, toes up +

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 degrees down | 1 | -10 | -2 | 3 | 9 | 15 | -5 | -7 | -2 | -1 |
| 7.5 down | -0 | -9 | -2 | 2 | 7 | 13 | -7 | -10 | -4 | -2 |
| level | -2 | -8 | -2 | 2 | 5 | 9 | -10 | -17 | -6 | -4 |
| 7.5 up | 2 | 2 | 7 | 9 | 11 | 11 | -10 | -16 | -2 | 0 |
| 10 up | 7 | 8 | 13 | 13 | 13 | 11 | -12 | -16 | -0 | 4 |

### MOVE-11 Stairs
DO:
1. The print of each foot lies on a real step, the whole length of the foot when the step allows it.
2. Up: land FLAT (sole -2 ± 4 degrees). Down: land on the BALL of the foot (toes down by 20 ± 3 degrees), then lower the heel.
3. The body follows the straight line over the step edges. It never jumps from step to step (FEET-12 d).
4. Raise the swinging foot over the edge of the next step: recorded clearance of the toe going down 34 mm at 92 %.
VALUE: contact share 0.68 up, 0.69 down. 71 steps per minute up, 88 down. Riser of the recording about 0.17 m.
CHECK: GATE-04 with the height of each step, GATE-05.
IF BROKEN YOU SEE: toes that go through the edge, or a body that shakes at each step.
LIMIT: the recording is the LAST stride before a platform, not steady climbing. NO SOURCE for steady climbing was opened.
SOURCE: [Lencioni 2019], averaged for this book. [F22] [F24] [F29] for 3.

**Table 8-2. Stairs, percent of the stride from the contact**

Hip flexion

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| up | 64 | 61 | 46 | 27 | 14 | 7 | 5 | 9 | 22 | 27 |
| down | 20 | 19 | 16 | 10 | 9 | 12 | 15 | 23 | 32 | 29 |

Knee flexion

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| up | 63 | 65 | 50 | 29 | 17 | 14 | 15 | 24 | 56 | 46 |
| down | 10 | 22 | 26 | 24 | 35 | 53 | 73 | 90 | 85 | 52 |

Ankle, toes up +

| Movement | 0 % | 10 % | 20 % | 30 % | 40 % | 50 % | 60 % | 70 % | 80 % | 90 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| up | -17 | -5 | -4 | -8 | -10 | -9 | -18 | -38 | -24 | -12 |
| down | -46 | -14 | -5 | -3 | 0 | 1 | -6 | -18 | -16 | -16 |

