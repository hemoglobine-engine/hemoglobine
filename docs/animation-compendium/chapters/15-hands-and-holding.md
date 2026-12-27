# 15. Hands: grasp, pinch, hold, let go

Code: `code/hand.py`. It works on points, like the rest of the book. Examples that pass the gate: `code/demo_hands.py`. Gate: `code/check_hands.py` (CHECK-7).
Never set finger angles by eye. The angles come from CONTACT (HAND-5) or from a table of this chapter. A hand has about 20 angles, so a pose by feeling is always wrong somewhere.

### HAND-1 The hand has its own axes, prove them first
DO: Build this frame from the joints of YOUR rig, in the rest pose:
```
fingers = unit(base joint of the middle finger - wrist)
thumb   = unit(base joint of the index - base joint of the little finger), made perpendicular to fingers        points to the thumb side
palm    = cross(thumb, fingers) for the RIGHT hand,  cross(fingers, thumb) for the LEFT hand                    points OUT of the palm
```
`palm` is the side to which the fingers close. Joint names here: base (knuckle), middle, last, tip. Thumb: base (at the wrist), middle, last, tip.
Angle 0 = finger straight in the direction `fingers`. Positive = closing toward `palm`. Never copy angles between the hands by negating all of them: mirror the POINTS, then read the angles in the frame of the other hand.
CHECK: close the index by 30 degrees in the running program. `dot(tip now - tip before, palm) > 0`, on both hands. GATE-33.
IF BROKEN YOU SEE: fingers that open backwards through the back of the hand, a right hand on the left arm.
SOURCE: definition of this book.

### HAND-2 Size of the hand: read it from the rig
DO: Take bone lengths, place of the five base joints, thickness of a finger (`radius`) and of the palm (`palm_skin`: base joint to skin) from your mesh. Use table 15-1 only when there is no mesh.

**Table 15-1** Bone lengths in mm, average of 384 patients [H2]

| | Thumb | Index | Middle | Ring | Little |
|---|---|---|---|---|---|
| bone in the palm | 44.9 | 67.8 | NO SOURCE | NO SOURCE | 51.8 |
| first bone | 29.8 | 39.2 | 43.6 | 41.0 | 31.9 |
| middle bone | none | 21.3 | 25.8 | 24.5 | 17.1 |
| last bone | 20.9 | 15.3 | 16.2 | 16.6 | 14.9 |

The bones in the palm are computed from ratios [H3]. Hand 186 mm long, 82 mm wide [H5]. Thickness: NO SOURCE. The code uses 8 mm radius for fingers and 12 mm for the palm: replace them.
CHECK: GATE-32 with your own lengths.
IF BROKEN YOU SEE: fingers that hover over the thing or sink into it by a constant amount.

### HAND-3 Limits and joints that move together
VALUE:

| Degrees | Opening beyond straight | Closing, average | Closing, limit of the gate |
|---|---|---|---|
| base joint | 26 | 80 to 86 | 106 |
| middle joint | 14 | 97 to 104 | 114 |
| last joint | 6 | 68 to 82 | 90 |
| thumb middle joint | | 61 | 89 |
| thumb last joint | | 81 | 83 |

[H4] [H7]. Limit = average + 2 standard deviations of [H4].
DO: Middle and last joint are hinges: they turn about ONE axis, across the finger. Only the base joint may also go sideways (at most 20 degrees, NO SOURCE).
A free finger: last joint = 0.52 (index), 0.75 (middle), 0.52 (ring), 0.80 (little) of its middle joint (RIG-6).
When a person closes the hand, the middle joints of all four fingers go together, that is the largest shared movement. The base joints together are the second one [H5].
NEVER: one finger alone moves while the three others stand like stone. Let the neighbours follow a little: NO SOURCE for the amount.
CHECK: GATE-33, both lines.
IF BROKEN YOU SEE: broken fingers, claws, a finger that bends to the side in the middle.

### HAND-4 Choose the grasp from the thing
DO: Measure the thing: three sizes `a >= b >= c`, mass. Then take the FIRST line that fits:

| Thing | Grasp | Function |
|---|---|---|
| bar, handle, stick, rim, bottle, thickness 20 to 120 mm, or any thing above 400 g | whole hand round it, from the side, across the long direction | `power_grip` |
| flat and round (lid, disc, ball) 40 to 100 mm | from above, thumb against the finger tips round the rim | `power_grip` with a `Sphere`, or fingers one by one with `finger_to` |
| flat and thin (card, key, plate edge) | thumb pad against the SIDE of the index | `finger_to` for the thumb side: NO CODE for this grasp |
| below 20 mm and below 150 g | thumb pad against index pad | `pinch` |
| button, trigger, key of a keyboard | one finger | `finger_to` |

DO: Close over the SMALLEST size: people do that in 94 % of the grasps [H8]. Long things are taken from the side, discs round the rim, flat blocks at the thin side [H8].
VALUE: medians: whole hand 45 mm and 400 g, thumb against the side of the index 20 mm and 150 g, thumb and two fingers 10 mm and 105 g. 98 % of all grasped sizes are below 100 mm [H8]. The borders in the table lie between these medians: decision of this book. Time shares: whole hand 23 %, disc 17 %, side of the index 8 % [H9].
A handle that you design yourself: 19.7 % of the length of the hand feels best [H6]: 37 mm for a hand of 186 mm.
CHECK: size of the thing between thumb and fingers <= 100 mm. Larger: two hands.
IF BROKEN YOU SEE: a pen in the fist, a hammer between two finger tips.

### HAND-5 Close until it touches
DO, for each digit, in the frame of the hand:
```
1. seat:   put the thing where the bent fingers of table 15-2 touch it best: seat(hand, diameter)
2. open:   start at angles 0
3. close:  base, middle and last joint grow together in the PROPORTION of table 15-2 for this diameter
4. bone k touches (distance to the surface = radius of the finger): joints 1..k stop. The joints after k go on
5. end:    the last bone touches or its limit is reached
6. thumb:  last. It closes against the thing AND against the fingers, in the plane through its base and the pads of index and middle finger
```
Function: `power_grip(hand, thing seen from the hand, diameter)`.

**Table 15-2** Angles of the finger joints round a cylinder, degrees, 10 men [H1]. Between the diameters: straight line. Outside 10 to 120 mm: not used.

| Diameter | Joint | Index | Middle | Ring | Little |
|---|---|---|---|---|---|
| 10 mm | base | 66 | 76 | 77 | 64 |
| | middle | 106 | 105 | 111 | 93 |
| | last | 48 | 65 | 57 | 66 |
| 60 mm | base | 40 | 46 | 39 | 35 |
| | middle | 48 | 48 | 49 | 33 |
| | last | 35 | 35 | 27 | 30 |
| 120 mm | base | 32 | 23 | 15 | 13 |
| | middle | 24 | 26 | 25 | 15 |
| | last | 19 | 20 | 16 | 12 |

Proof: with the bones of table 15-1, which come from other people, the angles found by contact differ from table 15-2 by 3 to 6 degrees on average and by 19 at most, for nine diameters from 10 to 120 mm. The spread between people is 6 to 23 degrees.
A bar does not lie square to the fingers. It lies along the row of the knuckles: 11 degrees slanted in the example hand (`slant`, computed from the rig).
NEVER: play a fixed "fist" clip on every thing. NEVER: turn all joints until the TIP touches: the middle of the finger goes through the thing.
CHECK: GATE-34: no bone deeper than 2 mm. GATE-35: no finger through another one, the thumb included. GATE-36.
IF BROKEN YOU SEE: fingers inside the cup, or a hand that holds air.
LIMIT: skin is hard here. Real pads flatten. The middle bones stay up to 7 mm over thin bars. NO SOURCE for the angles of the thumb: its place differs very much between people [H1]. The code opens it so that its tip comes nearest to the pads of index and middle finger.

### HAND-6 A hold needs two sides
DO: The thing is between two things that push against each other: palm against fingers, or thumb against fingers.
CHECK: GATE-36: at least two of {palm, thumb, 4 fingers} touch (gap at most 2 mm), and two of the touching directions are at least 90 degrees apart. In every frame of the hold.
NEVER: hold by touch on one side only, except lying ON the hand (plate on the palm).
IF BROKEN YOU SEE: a thing glued to the finger tips, a sword that sticks to an open hand.
SOURCE: opposition of two sides is the definition of a grasp in [H10]. The 90 degrees: decision of this book.

### HAND-7 The way to the thing: open, beside, in, closed
DO: `reach(hand, start, end, pose0, grip, width, u)`, `u` = share of the time. `end` = frame of the hand when it HOLDS the thing, computed first (`grip_on` in `use.py`).

| Share of the time | Wrist | Fingers |
|---|---|---|
| 0 to 0.45 | on the way to a point BESIDE the thing, already turned like at the end | open |
| 0.30 to 0.92 | goes in: straight, through the gap between thumb and finger tips | open until 0.76 |
| 0.76 to 1 | arrives, very slow | close. Thumb and index touch last |

VALUE: top speed of the wrist at 25 to 44 % of the time. Hand widest at 72 to 81 %, 46 mm wider than a small thing at a quick grasp [U14] [U15]. In the examples the top is at 27 to 30 %. The index touches 40 ms before the thumb [H11].
Time: `T = 1.75 * (-306 + 297*log10(A) + 0.65*W)` ms, A = way in mm, W = width in mm (UPPER-8). 0.19 m to a cup 63 mm wide: 0.72 s, 0.30 m: 0.82 s.
The direction "in": `way_in` tries all straight ways and takes the one with the most room. When there is none the hand opens wider. A leaf, a wall or a table behind the thing must be passed as `solid`.
NEVER: move the wrist on a straight line to the end with a closed or a half open hand: the fingers go through the thing.
NEVER: open the hand only when it arrives.
CHECK: GATE-34 in ALL frames, not only in the hold. GATE-40. Number of tops in the speed of the wrist: 1 or 2.
IF BROKEN YOU SEE: fingers that pass through the handle, a claw that snaps shut.
NO SOURCE for 0.30, 0.45, 0.62, 0.92. They were set so that the top of the speed lies in the measured range.

### HAND-8 One is the parent, the other one the child
DO: Decide for each moment who leads, and write it into the plan:

| Situation | Parent | Child |
|---|---|---|
| cup, tool, weapon in one hand | hand | thing |
| lever, wheel, ladder, rail: fixed to the world | thing | hand |
| two hands on one thing | main hand, or the target of the thing | thing, then the second hand |
| weapon in first person | target of the weapon (VIEW-7) | both hands |

DO: At the first touching frame save the frame of the child IN the parent once. From then on: `child = parent * saved`. Order in one frame: parent, child, IK of the arm, fingers.
CHECK: GATE-37: the thing moves at most 2 mm and 2 degrees in the hand between the first and the last frame of the hold.
NEVER: animate both. NEVER: let physics move a held thing while the hand follows one frame later: at 1.5 m/s and 60 frames per second it is 25 mm away.
IF BROKEN YOU SEE: a cup that swims in the fist, a second hand beside the rifle.

### HAND-9 Take, hand over, let go
DO: Taking: the parent changes in the frame in which the fingers touch, at a moment when both have the same speed. A thing on a table has speed 0, so the hand has speed 0.
Change of the hand: the second hand is closed BEFORE the first one opens. At least one frame with both.
Letting go: the thing stands or lies first, its speed is 0. Then open the fingers with the hand STANDING STILL, at least 0.1 s. Then leave by the same way backwards: out through the gap, then away. Pass the same `solid` (leaf, wall, table) as on the way in: without it the little finger went 5 mm into the door, only when leaving.
VALUE: carrying over 0.6 to 1.07 m: 1.32 to 1.68 s, top speed 0.90 to 1.47 m/s at 21 to 46 % [U14]. The code opens in 0.25 s: NO SOURCE.
Let fall: the fingers open in one go, the thing flies with the speed of the hand (JUMP-1). The hand does not follow it.
CHECK: the thing does not move in the frame of the change by more than 2 mm beside its smooth way. GATE-41 also for the thing.
IF BROKEN YOU SEE: a cup that hops at the moment of the grasp, a cup that hangs on a finger tip.

### HAND-10 Pinch
DO: `pinch(hand, width)` gives finger angles, the place between the pads and the direction from index to thumb. Put the hand so that this place lies on the thing: `wrist = thing - R * place`.
Computed for the example hand, base / middle / last joint:

| Width | Index | Thumb middle / last joint |
|---|---|---|
| 1 mm | 45 / 81 / 42 | 22 / 15 |
| 20 mm | 51 / 78 / 41 | 24 / 16 |
| 60 mm | 51 / 72 / 37 | 32 / 22 |

The other three fingers stay in the relaxed pose of UPPER-9, not straight and not closed.
CHECK: distance between the skins of thumb and index = width, within 2 mm. The pads look at each other within 50 degrees (computed: 50 at 1 mm, 40 at 20 mm, 30 at 60 mm).
NO SOURCE for measured angles of a pinch. The function takes the pose in which the pads meet and which leaves the relaxed hand [U18] least.
IF BROKEN YOU SEE: tips that cross, a coin that floats beside the finger.

### HAND-11 A hand at rest is alive
DO: Between two actions the hand goes back to the relaxed pose (UPPER-9), not to the bind pose. After letting go the wrist falls into it in 0.41 to 0.48 s and the fingers in 0.38 ± 0.13 s [U18].
With the arm hanging the fingers are more open (UPPER-9). In a run or in fear the fist is closed: `power_grip` round a bar of 10 mm.
Give each finger a slightly different time: NO SOURCE for the differences. Start with 0.02 s from finger to finger and say so in the report.
CHECK: no finger straight (middle joint above 10 degrees) while the hand does nothing.
IF BROKEN YOU SEE: forks, gloves on a stand.

### HAND-12 Other hands, other sizes
DO: Compute the grip again when the size of the hand OR of the thing changes. When the engine can only store poses: store them for hands of 0.8, 1.0 and 1.2 times the size and blend [H26]. Mirror for the other hand (HAND-1).
A program that grabs by the player's own fingers needs two limits, not one: pinch on below 16 to 20 mm, off above 30 mm. Fist on above 0.90 of the closing, off below 0.85 [H25]. With one limit it trembles.
CHECK: run the gate with the smallest and the largest character.
IF BROKEN YOU SEE: a child whose fingers end inside the bottle.
