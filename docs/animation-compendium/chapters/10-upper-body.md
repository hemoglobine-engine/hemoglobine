# 10. Upper body: gaze, breath, reach, throw, strike, hit, lift

No code for this chapter except `two_bone` in `code/ik.py`. Numbers with `±` are averages with their spread between people.

### UPPER-1 An arm that cannot reach takes the body with it
DO, in this order, until `distance(shoulder, target) <= 0.98 * (upper arm + forearm)`:
1. turn the chest toward the target
2. lean the trunk toward it, at most 40 degrees
3. make a step (FEET-10)
NEVER: stretch the arm. NEVER: let the hand stop short without a decision in the plan.
CHECK: `error` of `two_bone` below 1 mm in every frame. GATE-03.
IF BROKEN YOU SEE: a hand that hangs in the air in front of the cup, or a rubber arm.
SOURCE for the order: people twist the trunk during the whole reach, lean at its end when the arm is too short, and sometimes step [U16]. 0.98 has NO SOURCE. It keeps about 23 degrees of bend at the elbow, so that the bend plane stays defined.

### UPPER-2 The elbow points back, down and out
DO: bend direction for `two_bone` = `unit(back of the chest * 0.5 + down * 0.7 + out to the side * 0.5)`. Out is +x for the left arm and -x for the right one, seen in the axes of the CHEST. The three weights have NO SOURCE. Change them when the plan names another pose.
Two cases need another direction, else the plane is undefined: arm hanging straight down (use back) and arm straight back (use out).
VALUE: elbow flexion 0 to 166 degrees at most. 150 is a normal limit [S1].
CHECK: GATE-08. Angle between the bend direction and the line shoulder to wrist at least 10 degrees.
IF BROKEN YOU SEE: chicken wings, or an elbow that flips.

### UPPER-3 Limbs do not pass through the body
DO: Give each part a capsule: trunk 0.07 H, forearm 0.023 H, shank 0.026 H radius, or measure your mesh. Keep the path of the wrist outside the trunk capsule plus the forearm radius. When the straight way of a hand goes through the body, add a middle point beside or in front of it.
CHECK: GATE-14 with `radii` in the file.
IF BROKEN YOU SEE: hands in the belly, shanks that cross like scissors.
NOTE: the radii are those of the example body of this book, NO SOURCE.

### UPPER-4 A look is shared by eyes, head, chest and feet
| Turn of the look | Who moves |
|---|---|
| up to 20 degrees | eyes only, or nearly |
| 30 | the head does one third |
| 50 | the head does about 38 (between people 30 to 45) |
| more than 50 | the chest joins in, then the pelvis and the feet (MOVE-4) |

[U4]. LIMITS: eye in the head 45 to 55 degrees, more than 30 is not held for long. Head on the trunk 80 to 90 sideways, 60 to 70 up and down [U4].
DO: One share for each character, not a random share for each look: at 30 degrees one person turns the head by 12, another by 25.
Order: eyes and head start together within ±0.1 s. When a sound is the reason, the head starts first [U5].
While the head still turns, the eyes stay locked on the target and turn back against the head.
CHECK: the direction of the eyes meets the target within 2 degrees at the end and during the rest of the head turn.
IF BROKEN YOU SEE: an owl (head does all), a painting (eyes do all), a camera on a tripod (all start and stop together).

### UPPER-5 Speed of eyes, head and lids
VALUE:
```
eye jump:   duration = 0.025 s + 0.0025 s * degrees            20 degrees: 0.075 s        [U8]
            at most about 500 degrees per second. At least 0.2 s between two jumps       [U3] [U5]
head turn:  0.2 to 0.8 s. Calm: about 2 degrees per second of peak speed for each degree of the turn. Hurried: about 3   [U5] [U1]
large look: 90 degrees 0.32 s, 135 degrees 0.45 s, 180 degrees 0.60 s, all as fast as possible                         [U1]
blink:      16 per minute at rest, very irregular. The lid closes two times faster than it opens                         [U9]
```
DO: Eyes JUMP from target to target. They never glide, except when they follow a moving thing. Put a blink on a large look [U7].
A calm look behind has two or more parts, not one sweep.
NO SOURCE for the duration of a blink was readable.
CHECK: longest eye movement in the recording: below 0.3 s. Between two jumps the direction of the eyes in the world is constant.
IF BROKEN YOU SEE: eyes like marbles in oil.

### UPPER-6 Breath
VALUE [U10]:

| State | Breaths per minute | Volume against rest | Share of the time that is breathing in |
|---|---|---|---|
| rest | 16 | 1 | 41 % |
| light effort | 25 | 2 | 49 % |
| medium | 31 | 2.4 | 50 % |
| hard | 38 | 2.9 | 52 % |
| 3 minutes after | 24 | 2 | 50 % |

Real size at rest: belly 5 mm forward, lower ribs 3 mm up and forward, upper chest 2 mm [U11]. A visible breath in a game is larger. That is a style. Write the factor in the plan.
DO: belly first, then ribs, then chest. The hands and the head do not move with it. Counter the movement in the neck.
Change the rate slowly: 3 minutes after an effort it is still 1.5 times the rest.
CHECK: the phase of the breath is continuous when the rate changes: `phase += rate * dt`, never `sin(rate * time)`.
IF BROKEN YOU SEE: shoulders that pump up and down, or a breath that stutters when the state changes.

### UPPER-7 Standing is never still and never busy
DO: breath (UPPER-6). Slow sway below 1 Hz. Now and then a change of the leg that carries. Small looks (UPPER-4).
VALUE: a change of weight moves more than 10 % of the weight for at least 7.5 s. A shorter one is a fidget, 0.75 to 7.5 s [U12]. Sway frequency 0.06 to 0.6 Hz [U13].
NO SOURCE gives the size of the sway or the number of fidgets per minute.
The feet stay (MOVE-1). The pelvis moves over them, both legs solved by IK.
Two characters side by side must not breathe or sway together: give each one its own start phase and rate (TIME-14).
CHECK: 20 s of standing: ankles 0.0 mm, wrists and head never the same place for more than 0.5 s, no movement faster than 0.1 m/s without a reason in the plan.
IF BROKEN YOU SEE: a doll, or a person who needs a toilet.

### UPPER-8 Reaching
This rule is the way of the wrist. When the hand GRASPS something, use HAND-7: the fingers must get round the thing.
DO: The hand follows a slightly CURVED way. One smooth hill of speed with its top BEFORE the middle.
VALUE: top speed at 25 to 44 % of the time for reaching and at 21 to 46 % for carrying [U14]. Everyday reach of 0.38 to 0.85 m: 0.63 to 1.10 s, top speed 0.82 to 1.47 m/s [U14].
Time of a quick reach to a thing of width W mm at distance A mm: `T = -306 + 297*log10(A) + 0.65*W` ms [U15]. Calm people need 1.5 to 2 times that.
If you only have a symmetric curve, use minimum jerk: `s = 10u^3 - 15u^4 + 6u^5`, `u` = share of the time. Top speed 1.875 times the mean [U17]. For the early top use `u = share^0.8`: the top is then at 39 % (computed), inside the measured range.
Hand: opens during the way, widest at 72 to 81 % of the time [U14], about 46 mm wider than a small thing [U15].
Hand to a moving target: compute the target every frame. Mix `start` and `target now` with `s`.
CHECK: number of tops in the speed of the wrist: 1, at most 2 for a careful one. GATE-11.
IF BROKEN YOU SEE: a crane (constant speed), a magnet (fastest at the end).

### UPPER-9 Hands
Every grasp, pinch, hold and release: chapter 15. Doors, wheels, buttons: chapter 16. This rule is only the hand that does nothing.
DO: The rest pose of a hand is BENT, never flat:

| Degrees | Index | Middle | Ring | Little |
|---|---|---|---|---|
| first joint | 40 | 42 | 42 | 29 |
| second | 50 | 50 | 50 | 42 |
| last | 35 | 38 | 38 | 40 |

[U18], one person, no gravity. With a hanging arm the fingers open by 14 to 21, 24 to 30 and 28 to 35 degrees.
A finger that bends freely: last joint = 2/3 of the second one, by finger in RIG-6.
A hand that holds a thing is a CHILD of the thing or the thing is a child of the hand. Never both animated. Two hands on one thing: the thing follows the main hand, the other hand is solved by IK to its grip.
CHECK: distance between hand and grip below 2 mm in every frame of the hold.
IF BROKEN YOU SEE: forks instead of hands, a sword that swims in the fist.

### UPPER-10 Throwing goes from the ground to the hand
VALUE, hard throw, time before the release [U19]:

| ms | Event |
|---|---|
| -400 | the arm goes back |
| -270 | pelvis turned furthest back |
| -241 | chest turned furthest back |
| -145 | the ball starts forward |
| -112 | pelvis turns fastest, 521 degrees per second |
| -102 | elbow bent most, 102 degrees |
| -53 | chest turns fastest, 854 |
| -17 | elbow opens fastest, 1421 |
| 0 | release, elbow still bent by 53 degrees |

DO: The pelvis is 30 to 60 ms ahead of the chest when the feet are on the ground. The order pelvis, then chest is fixed. The order of the last parts differs between people [U22].
After the release the arm goes on and slows down. It does not stop.
The thrown thing leaves with the velocity of the hand at the release: `v = (p[i] - p[i-1]) / dt`.
CHECK: plot the turning speeds. The tops come in the order of the table.
IF BROKEN YOU SEE: a throw with the arm only.

### UPPER-11 Punch
VALUE: 0.32 to 0.39 s in all [U23]. Order: hip, shoulder, arm. Top speeds: hip 1.5 to 2.5 m/s, shoulder 2.9 to 3.4, fist 8.1 to 8.4. Boxing: cross 8.1, hook 11.2, uppercut 10.2 m/s [U24].
DO: The fist is fastest BEFORE the arm is straight. The elbow is never fully straight at the hit. Most of the weight goes on the front foot: 61 % [U24].
CHECK: top speed of the wrist comes before the contact, elbow flexion at the contact above 10 degrees.
IF BROKEN YOU SEE: a push instead of a punch.

### UPPER-12 Swinging a weapon
NO SOURCE measured a sword cut joint by joint. Nearest data: a two-handed bat turns pelvis 389, chest 601, tip 1953 degrees per second, in this order [U25]. A thrust is the other way round: arm first, legs after [U26].
DO: Pelvis, chest, arm, blade. The blade is fastest at 60 to 70 % of its arc and goes 30 to 60 degrees past the target [U33]. Both hands stay on the grip (UPPER-9). The trunk drives the swing, not the arms.
The path of the tip is a curve. Draw it: positions of the tip in all frames.
CHECK: no two neighbour frames of the tip path make an angle above 30 degrees outside of the turning points.
IF BROKEN YOU SEE: a fly swatter.

### UPPER-13 Times of an attack in a game
VALUE, taken from guides for games, NOT from people:

| Part | Light | Heavy | Source |
|---|---|---|---|
| Wind-up | 0.1 to 0.2 s | longer, whole body | [U33] |
| Swing | 0.2 to 0.4 s | 0.4 to 0.8 s | [U33] |
| Return | | 0.8 to 1.5 s | [U33] |
| All | 0.7 to 1.2 s | 1.5 to 2.7 s | [U33] |
| Freeze at the hit | 1 to 4 frames of 30 per second, fighting games 8 to 15 of 60 | | [U33] [U31] |

An attack of an ENEMY must be readable: people react after 0.265 s. Below 0.25 s nobody can react, 0.45 s is easy when it is the main danger, 0.75 s is easy for beginners [U32]. The silhouette must change in the FIRST frames of the wind-up.
An attack of the PLAYER: visible change within 0.1 s after the button [C16].
CHECK: write the three times of each attack in the report. For an enemy: wind-up plus swing at least 0.34 s [C16].

### UPPER-14 Being hit
DO: 1. the part that is hit moves first, in the direction of the hit. 2. the neighbours follow 1 to 2 frames later each. 3. the feet: a saving step only after 0.28 to 0.32 s, it takes 0.25 to 0.33 s and is 0.5 m long forward, 0.4 m backward [U36]. (Measured on people after a stroke. Healthy people may be faster.)
VALUE: a small hit reaction in a game lasts 0.3 to 0.5 s and may be cut off by the next one [U33].
Shot recoil: the push lasts 0.024 to 0.035 s. All that follows is the body coming back [U38].
CHECK: first frame with a speed above 0.1 m/s: the part that was hit, then its neighbours, then the head, then a foot.
IF BROKEN YOU SEE: a foot that steps in the frame of the hit, as if the person knew it.

### UPPER-15 Stand up, sit down, lift, carry
VALUE:
- Standing up from a chair: 1.6 s. First 0.76 s the trunk leans forward by 38 degrees, only then the hips rise for 0.84 s [U27].
- Sitting down: knees bend 73 to 81 degrees more [U49]. Hips go BACK first. No time was found.
- Lifting from the floor: stooped (knee under 45, trunk 90), half (90 and 45), squat (135 and under 30) [U28].
- Pack of 15 % of the weight on the back: 5 degrees more lean forward. In front: about 1 degree [U29].
DO: The centre of mass (RIG-10) is over the feet from the moment the seat is left.
CHECK: ground point of the centre of mass inside the outline of both feet when the seat is free.
IF BROKEN YOU SEE: a body that rises straight up out of the chair like a lift.

### UPPER-16 Balance test for any pose
DO: Compute the centre of mass from RIG-10. Drop it to the ground.
- standing or slow: it lies inside the outline of the feet that touch
- walking: it lies between the two feet, seen from the side
- leaning on a hand or a wall: the hand is part of the outline
- in the air: no condition
CHECK: this number for each key pose, before you look at a picture.
IF BROKEN YOU SEE: a figure that must fall, but does not.
