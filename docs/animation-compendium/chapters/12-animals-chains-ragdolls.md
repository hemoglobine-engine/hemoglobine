# 12. Four legs and more, birds, snakes, fish, wings, chains, ragdolls

Chapters 01 to 05 hold for every body with legs. This chapter gives the ORDER of the legs and the wave of the body. `check.py` knows only two-legged bodies: for others write the checks named here.

**Joint names.** The "knee that bends backwards" of a dog, horse or bird is the ANKLE. Count from the body: hip, knee (points forward, often hidden in the trunk), ankle (points back), toes. The front leg: shoulder blade (slides on the ribs, no joint with a bone), shoulder, elbow (points back), wrist.

### BEAST-1 Choose the gait from the speed and the size
DO: `Fr = v*v / (9.81 * leg)`, `leg` = height of the hip in standing, in metres.

| Fr | Gait |
|---|---|
| below 0.5 | walk |
| 0.5 to 2 or 3 | trot |
| above | canter, gallop |

[O28]. Animals differ: ponies trot from 2 m/s and gallop from 4 to 5 m/s, elephants never fly with the whole body [Q3] [Q21]. Give the change a gap: go up at the value, go back at 0.9 of it, so that the gait does not flicker (0.9 has NO SOURCE).
CHECK: raise the speed slowly from 0 to the highest and lower it again. Each gait appears once on the way up and once on the way down.

### BEAST-2 One table gives the order of the legs
DO: Each leg has `phase_leg = phase - offset`. The leg is on the ground while `frac(phase_leg) < duty`. Offsets as share of the stride, left hind = 0:

| Gait | Left hind | Right hind | Left fore | Right fore | Duty | In the air |
|---|---|---|---|---|---|---|
| Walk, horse | 0 | 0.50 | 0.25 | 0.75 | 0.60 | never |
| Walk, dog | 0 | 0.50 | 0.15 | 0.65 | 0.66 | never |
| Trot, horse | 0 | 0.50 | 0.47 | 0.97 | 0.45 | 2 short times |
| Pace, camel-like | 0 | 0.50 | 0.10 | 0.60 | 0.38 | 2 |
| Canter, right lead | 0 | 0.25 | 0.25 | 0.50 | 0.40 | once, before the left hind |
| Gallop, dog (transverse) | 0 | 0.20 | 0.23 | 0.54 | 0.30 | once, legs gathered, 0.88 to 1.00 |
| Gallop, cheetah, greyhound (rotary) | 0 | 0.13 | 0.63 | 0.49 | 0.20 | twice: stretched 0.33 to 0.50, gathered 0.84 to 1.00 |

[Q2] [Q3] [Q7] [Q9] [Q36]. Canter: from a drawing in [Q4]. For the other lead swap left and right.
CHECK: list the landings of one stride. Walk: left hind, left fore, right hind, right fore. Trot: diagonal pairs together. Count the legs on the ground per frame: a walk has always 2 or 3.
IF BROKEN YOU SEE: two people in a horse costume (pace instead of walk), or a rocking horse (front pair and hind pair together: only a bound of mice and rabbits).

### BEAST-3 Stride time
VALUE: horse: walk 1.0 to 1.3 s, trot 0.6 to 0.8, canter 0.5, gallop 0.54 at 7 m/s, 0.50 at 10, 0.47 at 13 [Q2] [Q1] [Q5]. Greyhound at 16 m/s 0.29 s [Q36]. Dog 17 kg running 3.5 m/s: 0.44 s [Q20].
Unknown animal walking at its own speed, mass `M` in kg [Q19]: strides per second `1.62 * M^-0.15`, duty `0.62 * M^0.02`, swing `0.25 * M^0.11` s.
DO: `stride = v * period` (FEET-15). More speed shortens the time on the ground. The swing time stays nearly the same.
CHECK: small animals step more often than large ones at the same speed.

### BEAST-4 Body of a four-legged animal
DO: Walk: the shoulders are lowest at the landing of a fore foot and highest over the middle of its stance. The same for the pelvis with the hind feet, 0.2 to 0.3 of a stride apart. Trot: all go up and down together, lowest in the middle of each pair's stance. Two waves per stride in both.
VALUE, horse, whole travel: walk: shoulders 27 to 36 mm, pelvis 66 to 79, head 79 to 117. Trot: 47 to 92, 56 to 89, 61 to 78 [Q2].
Spine: walk bends SIDEWAYS (wave from front to back, 3 to 9 degrees per joint). Trot is stiff. Gallop bends UP AND DOWN: rounded when the legs are gathered, stretched when they are apart [Q9] [Q14] [Q22]. NO SOURCE gives degrees for the gallop.
The body stands between the feet: pitch from the height of front and hind feet, roll from left and right.
CHECK: the height of the shoulders has 2 tops per stride in walk and trot, 1 in the gallop.
IF BROKEN YOU SEE: a table with walking legs.

### BEAST-5 Legs of a four-legged animal
DO: Three moving bones: use FABRIK, or two-bone IK for hip to ankle plus a direction of the foot taken from the phase.
Fold order in the swing: ankle and wrist fold first and strongly, knee and elbow have their peak in the middle, all stretch before the landing [Q15]. In stance the front leg is a strut with a straight wrist, the hind leg works like a spring [Q3].
VALUE, walking shepherd dog: hip moves 31 degrees, knee 27, ankle 24 [Q14].
CHECK: knee points forward, elbow back, ankle back, wrist straight or folding BACK in every frame.

### BEAST-6 Six, eight and many legs
DO: On each side the steps run as a wave from BACK to FRONT. Left and right of one pair are half a cycle apart.

| Pattern | Next leg in front starts later by | Speed |
|---|---|---|
| wave | 1/6 | slow |
| 4 on the ground | 1/3 | middle |
| tripod | 1/2: front and hind left with middle right, then the others | fast |

[Q23]. These are points on one scale: with more speed the delay goes smoothly to 1/2, the time on the ground gets shorter, the swing time stays.
Spider: legs 1 and 3 left with 2 and 4 right, then the others. Duty 0.68, 1.55 s per cycle at 0.11 m/s for a tarantula [Q24].
Centipede: neighbours 0.05 of a cycle apart, duty 0.5, 6 cycles per second [Q25].
CHECK: never two neighbours of one side in the air together, except when it runs. The body stays inside the outline of the feet on the ground.

### BEAST-7 Free legs (feet that step when needed)
For a robot, a monster, a climbing body without a fixed gait:
```
home   = resting place of the foot under the body, moved ahead by v * (time that the foot will stand) / 2
error  = distance(foot, home)
step   when error > 0.25 of the leg length  AND  no neighbour leg is in the air  AND  the foot has stood for 0.1 s
take   the leg with the largest error first
swing  by MOVE-3 with an arch, time = min(0.3 s, half of the time that the other legs need)
```
The three limits have NO SOURCE. The structure has: [P9] [O1] [F22].
CHECK: FEET-1. At full speed no foot is behind its home by more than half of the leg length.
IF BROKEN YOU SEE: legs that all wait and then jump together.

### BEAST-8 Birds on the ground
DO: The thigh hardly moves, the KNEE bends during stance (quail: 120 degrees inside the joint at the landing, 60 at lift-off), the ankle does the rest [Q29]. The body pitches back 10 degrees. No flight phase in small birds while running.
Head: it does not nod. HOLD: it stays fixed in the world while the body moves under it. THRUST: it shoots forward to the next point. Two times per stride. Share of the hold: `0.59 - 0.31 * v` (v in m/s), none when it runs fast [Q26].
CHECK: speed of the head in the world is 0 during the hold.

### BEAST-9 Snakes
DO: The head follows the path. Every other point follows the SAME path later (this is what makes a snake). Shape: wave from head to tail, wave length 0.4 of the body, sideways 0.10 of the body to each side, 2 s per wave, speed 0.22 body lengths per wave for a small snake on cloth [Q31]. In grass with fixed points it does not slip: speed = wave length per wave.
Sidewinding: a second wave up and down, same length, a quarter of a cycle apart. 44 % of the body on the ground. Those parts do not slip [Q30].
CHECK: sideways speed of a point that lies on the ground, against the direction of the body there: near 0.
IF BROKEN YOU SEE: a flag in the wind: the body waves and does not travel.

### BEAST-10 Fish
DO: Side movement at place `x` (0 snout, 1 tail tip), in body lengths:
```
half_width(x) = (0.05 - 0.13*x + 0.28*x*x) / 2
y(x, t) = half_width(x) * sin(2*pi*(x / wavelength - beat * t))       wavelength 1.0, eel 0.58
```
[Q32]. Faster means more beats, not wider ones. The wave runs from head to tail. In a turn the head goes first and the body bends to the inside.
Fish beat sideways. Whales and dolphins beat UP AND DOWN.
CHECK: the crest of the wave moves toward the tail.

### BEAST-11 Wings
VALUE, beats per second: small songbird 14, pigeon 5 to 7, gull 4, large albatross 2.8 [Q34] [Q37].
DO: Tip of the wing: a sine, about ±37 degrees for a small bird. The down stroke takes 0.45 to 0.50 of the beat. Down: wing spread. Up: wing FOLDED to 0.3 to 0.4 of its span at elbow and wrist [Q37]. The body goes up a little in the down stroke.
A turn: roll into the curve first, as MOVE-7. Large birds glide. NO SOURCE for the share of gliding.
CHECK: distance shoulder to wing tip at the middle of the up stroke is below 0.5 of the same in the down stroke.
IF BROKEN YOU SEE: a wooden toy with two boards.

### BEAST-12 Tails, hair, ropes, cloth strips
DO: Fixed time step 1/60 s or shorter (TIME-13). Then:
```
for each point:  new = p + (p - previous) * 0.99 + (0, -9.81, 0) * dt*dt
repeat 4 times:  for each bone from the root: put both ends back at the bone length (the fixed root does not move)
                 push points out of the capsules of the body and out of the ground
then:            turn each bone from its parent to the next point (swing only, twist from the parent)
```
To hold a shape: add a pull to the rest direction in the frame of the parent. Never strong springs: they explode [P12].
On a jump of the character to another place (respawn): move all points with it.
CHECK: bone lengths within 1 %. After 10 s without movement the speed of all points is below 1 mm/s.
SOURCE: [P12] [P14].
IF BROKEN YOU SEE: hair that shakes when the frame rate changes, or a tail through the leg.

### BEAST-13 Ragdolls
DO: Capsules with the masses of RIG-10. Hinge limits at knees and elbows (RIG-5). No collision between neighbour bones. Twist limited.
At the moment of the change each body part gets the velocity of the animation: `(p[i] - p[i-1]) / dt`, and the same for the turning.
Back to animation: take the pose of the ragdoll as "old pose" of TIME-9, choose the get-up by the side that is up, move the root under the pelvis first.
An active ragdoll: one hidden body plays the animation, the physical body is pulled to its joint angles by motors [P17] [P23].
NEVER: push the pelvis by hand each frame. Never limits smaller than 5 degrees: they tremble [P18].
CHECK: total energy falls after the contact. No joint outside of its limits by more than 5 degrees for more than 0.1 s. All bodies sleep within 5 s.
