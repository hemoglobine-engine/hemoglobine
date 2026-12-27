# 05. Feet, ground and inverse kinematics

This is the most important chapter. Viewers see sliding feet first. Read all of it before you move a leg.

**The law of this book: feet and pelvis drive the legs. Joint angles are only a check.**
Proof: we played recorded joint angles of real people on an average body. The planted foot slid by 47 mm. With planned footprints and IK it slid by 0.00 mm.

### FEET-1 The point that touches the ground does not move
DO: When a foot lands, store the place of its footprint in WORLD space. Until it leaves the ground, compute the foot from that stored place. Never compute a planted foot from the body, the hip or an angle.
CHECK: GATE-05: at most 5 mm in one contact. During the last 5 % of the stride the toe may peel off, at most 3 % of the stride length.
IF BROKEN YOU SEE: skating.
SOURCE: Recorded people move 1 to 3 mm at the ball and 3 to 7 mm at the heel while the foot is flat [Lencioni 2019, measured for this book]. Their toe travels 20 to 30 mm before it is 2 mm off the ground. Sliding below 21 mm is still seen in most conditions [Prazak 2011, abstract only].

### FEET-2 The order inside one frame
Do these steps in this order, every frame. Never swap two of them.
```
1 move the root along its path by speed * dt
2 advance the phase by dt / period
3 for each leg: planted or swinging? (FEET-3)
4 planted: foot from its stored print (FEET-6). swinging: foot between two prints (FEET-10)
5 place the pelvis: height from the leg that carries, then lower it if a leg cannot reach (FEET-7)
6 solve both legs with two-bone IK (FEET-8, FEET-9)
7 trunk, then arms, then head
8 nothing after step 6 may move the pelvis, the root or a leg
```
CHECK: read your code. The pelvis is written before the IK and never after it.
IF BROKEN YOU SEE: feet that shake by a few millimetres, or slide exactly as much as the body bobs.
SOURCE: [F7] [F9] [F11] [F22] [O13].

### FEET-3 The plan decides about contact, not a sensor
DO: A leg is planted while `leg_phase < duty`. Do not detect contacts from height or speed in a motion that you make yourself.
For RECORDED clips only: contact while the point is lower than `lowest + 0.4*(h - lowest)`, where `h` is the mean height at the two ends of a window around the stance. Drop contacts shorter than 0.1 s.
CHECK: the list of planted frames of each foot from the plan equals the list from GATE-05 (`heel`, `ball` or `toe` within 5 mm) within 3 % of the stride at both ends.
SOURCE: [F2] [F3] [F22].

### FEET-4 Never under the ground
DO: Compute heel, ball and toe of the SOLE. If the ball is less than one toe length above the ground, the toes may point down by at most `asin(ball_height / toe_length)`.
CHECK: GATE-04: lowest sole point at most 0.01 H under the ground. The reference walk stays within 0.6 mm.
IF BROKEN YOU SEE: toes in the floor at the end of a step.
SOURCE: limit from [A1].

### FEET-5 In a walk one foot is always down
CHECK: GATE-06. If both feet are up, it is a run or a jump, and JUMP-1 applies.
IF BROKEN YOU SEE: hovering.

### FEET-6 The foot rolls over three points
DO: Turn the foot around the point that touches: first the back of the heel, then nothing (flat), then the ball, then the tip of the toe. Never around the ankle.
```
pitch > 0  (toes up):    heel point fixed.  ball = heel + ball_fwd * (cos pitch, sin pitch)
pitch = 0  (flat):       heel and ball fixed
pitch < 0, ball down:    ball fixed.  heel = ball - ball_fwd * (cos pitch, sin pitch)
pitch < 0, ball lifts:   toe tip fixed.  toe angle = asin(ball_height / toe_length)
```
Ready code: `stance_foot` in `code/walk.py`.
VALUE, walk at 1.25 m/s, percent of the stride: heel until 7, flat until 35, ball until 52, toe tip until 61. Other speeds: table 6-1.
CHECK: GATE-05 for all three points.
IF BROKEN YOU SEE: the shoe grinds on the floor when it turns.
SOURCE: measured from [Lencioni 2019]. The method: [F1] [F3] [F22].

### FEET-7 A leg that cannot reach lowers the pelvis
DO: After the feet are placed, compute for each leg the highest hip that still reaches. Take the lower one. Move the pelvis down to it.
```
full     = thigh + shank
x        = distance(hip joint at the wanted height, ankle) / full
r        = full * x                                                         when x <= 0.9937
         = full * (0.9937 + 0.0061 * (1 - exp(-(x - 0.9937) / 0.0061)))     else. Never above 0.9998: knee at 2.2 degrees
highest  = ankle.y + sqrt(r*r - dx*dx - dz*dz)            # dx, dz: ankle to hip joint, flat
pelvis.y = min(highest_left - offset_left, highest_right - offset_right)
```
`offset` = height of the hip joint above the pelvis point. The curve slows down before the leg is straight. A hard limit makes the knee snap when the leg comes back from it. Code: `soft_reach` in `code/walk.py`.
CHECK: the distance between the wanted and the solved ankle is below 0.1 mm in every frame (`miss_l`, `miss_r`). Also GATE-03 and GATE-05.
IF BROKEN YOU SEE: the foot leaves its print at the end of a long step, or the leg gets longer.
WHY 0.9998: Many tools limit the leg to 0.985 of its length. That forces every knee to at least 20 degrees and gives the crouched robot walk. Recorded knees reach 3 to 7 degrees in stance and 2.2 degrees at the end of the swing.
LIMIT: near a straight leg 1 % of leg length is 16 degrees of knee. So never derive the knee from a guessed pelvis height. Derive the pelvis height from the recorded knee (WALK-6).
SOURCE: [Lencioni 2019] for the angles and for 0.9937, the leg of a standing person. [F20] for the curve, [F1] for the sensitivity, [F22] for the method and for 0.985.

### FEET-8 Two-bone IK on positions
DO: Use `two_bone` in `code/ik.py`. It keeps both bone lengths, clamps every root and reports the error. Set the bone rotations from the three positions afterwards.
CHECK: returned `error` below 0.0001 m. If not: FEET-7 for a leg, UPPER-1 for an arm.
NEVER: CCD for a leg: it bends the ankle too much and depends on the last frame. FABRIK is for spines, tails and ropes.
SOURCE: [F9] [F15] [F17] [F18] [O7] [O14] [O15].

### FEET-9 The knee points where the pelvis and the foot point
DO: bend direction = `unit(forward of the pelvis + forward of the foot)`. Compute it every frame from the body. When the body lies, rolls or flips, this vector turns with it.
NEVER: a fixed point in the world. Never the cross product of the two bones: it is undefined for a straight leg.
CHECK: GATE-07. Angle between the bend direction and the line hip to ankle at least 10 degrees. If smaller (high kick), use the DOWN direction of the pelvis for a leg that points forward.
IF BROKEN YOU SEE: the knee flips to the side or backwards for a frame.
SOURCE: [F19] [F22] [A22] [O17]. The 10 degrees: set by this book.

### FEET-10 The swinging foot moves between two prints
DO: Take the share `u` (0 at the old print, 1 at the new print) and the height from the recorded curves (`swing_foot` in `code/walk.py`). Move the foot relative to the body (MOVE-3), and pass the standing foot at the distance of one step width, or the foot goes through the standing leg.
CHECK: At lift-off and at landing the foot joins the stance without a jump (GATE-11). Lowest toe height in mid-swing 13 to 20 mm (table 6-1). GATE-14 on a circle.
IF BROKEN YOU SEE: tripping feet, or feet lifted like in mud.
SOURCE: [Lencioni 2019]. The idea to store progress and offset between prints: [F6] [O1].

### FEET-11 The next print is a prediction until the foot lands
DO: Every frame compute where the root will be when the foot lands: `path(s + speed * time_left)`. Put the next print there. Let it move until leg phase 0.9. From there on it stays: the recorded heel is then less than 12 mm above the ground.
CHECK: change speed or direction in the middle of a swing. The planted foot does not move and the swinging foot does not jump.
IF BROKEN YOU SEE: a foot that lands and then slides to its right place.
SOURCE: [F6] [F22] [O1].

### FEET-12 Uneven ground
DO, in addition to FEET-2:
```
a  before step 4: cast a ray down at the heel and at the ball of each PRINT, from 0.5 m above to 0.5 m below.
   Ignore the character itself. Ignore hits steeper than 53 degrees (normal.y < 0.6).
b  height and slope of the print come from the two hits. The slope of the foot is at most 30 degrees.
c  ankle over a slope with normal n:  ankle = sole point + n * ankle_up      (not straight up)
d  pelvis: follow the ramp under both feet, not each step edge. Then FEET-7. Lower it by at most 0.4 m.
e  smooth the pelvis with TIME-3, halflife 0.10 s. Never smooth a planted foot.
```
CHECK: GATE-04 and GATE-05 with the ground heights in the file.
IF BROKEN YOU SEE: heel or toe in the slope, one foot in the air, a body that hops up the stairs.
SOURCE: [F9] [F22] [F23] [F29] [F30] [O13].

### FEET-13 The swinging foot does not copy the ground
DO: Align a foot to the slope only while it is planted. In the swing go from the old slope to the new one with smoothstep. Look ahead for obstacles: raise the foot over the highest hit on its way by the clearance of table 6-1.
CHECK: in the swing the lowest sole point is above the ground under it in every frame, and pitch of the foot has no jump at lift-off and landing (GATE-11).
SOURCE: [F10] [F24] [F30].

### FEET-14 Locking feet of a recorded clip
DO: At the start of a contact, lock the point where the foot is DRAWN now, at ground height. Release when the contact ends, or when the lock is more than 0.2 m from the clip. Lock and release with TIME-9, 0.1 s halflife or a cubic over 0.17 to 0.33 s. To lock again the distance must be clearly smaller than the release distance.
CHECK: GATE-05, GATE-11.
SOURCE: [F1] [F7] [F10].

### FEET-15 Speed of the body and speed of the feet are one number
DO: `period = stride length / speed`. Change the speed: read the new stride length from table 6-1 and compute the period. Never set period, stride and speed separately.
For clips: scale the step length by `speed wanted / speed of the clip`. A shipped game used up to 60 % by step length and 15 % by playing faster.
CHECK: GATE-05.
IF BROKEN YOU SEE: moonwalk or treadmill.
SOURCE: [F25] [O16].

### FEET-16 Moving ground
DO: Store the print in the axes of the platform, not of the world. Move root and prints with the platform.
CHECK: GATE-05 in the axes of the platform.
LIMIT: NO SOURCE gives a complete tested method. [F10] and [F29] show the faults of a lock in world space: floating, sinking, dragging.
