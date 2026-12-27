# 07. Running

**Shortest way: `code/run.py`** for 2.2 to 5 m/s, used like the walk: `Runner(rig, path).step(speed, dt)`. It passes all gates at 3.0 and 4.5 m/s straight and at 3.5 m/s on a circle of 8 m radius. Read RUN-10 for its known difference.

### RUN-1 When to run
DO: Change from walk to run at 2.0 m/s when speeding up. Change back at a lower speed, 1.9 m/s, so that the gait does not flicker. Do not stay between 2.0 and 2.9 m/s for long: people avoid that range.
Before the change: the trunk leans further forward and the knee stays more bent at the end of the last walking swing. The change step is longer, and the speed jumps by 0.4 m/s in it.
CHECK: raise the speed slowly from 1.5 to 3 m/s and lower it again. Exactly one change up and one change down.
SOURCE: change at 1.96 ± 0.17 m/s [R18]. Avoided range [R16]. The change step [R17]. The return speed: one project uses 2.2 up and 1.9 down [F22]. No study was readable for it.

### RUN-2 In a run each foot is down for less than half of the cycle
DO: contact, flight, contact of the other foot, flight. Legs half a cycle apart.
CHECK: GATE-15, GATE-16.
IF BROKEN YOU SEE: a fast walk played quicker.

### RUN-3 Numbers by speed
**Table 7-1**

| Speed m/s | Contact s | Flight s | Steps per minute | Step length m | Source |
|---|---|---|---|---|---|
| 2.5 | 0.279 | 0.092 | 162 | 0.93 | [R1] [R3] |
| 3.1 | 0.250 | 0.111 | | | [R3] |
| 3.5 | 0.228 at 3.6 | 0.122 at 3.6 | 171 | 1.23 | [R1] [R3] |
| 4.5 | | | 183 | 1.48 | [R1] |
| 5.1 | 0.190 | 0.150 | | 1.55 | [R4] |
| 5.8 | 0.170 | 0.130 | | 1.61 | [R4] |
| 7.7 | 0.134 | 0.127 | 230 | 2.00 | [R6] |
| 8.4 | 0.124 | 0.118 | 248 | 2.04 | [R6] |
| 9.4 | 0.107 | 0.124 | 260 | 2.17 | [R6] |
| 10.6 | 0.090 | 0.124 | 283 | 2.25 | [R7] |

For 3 to 10 m/s these formulas agree with it: contact `0.78 * v^-0.89` s, steps per second `0.31*v + 1.58`, step length `0.72 * v^0.49` m [R5].
RULE OF THUMB: the time in the air hardly changes, 0.09 to 0.15 s. Speed comes from longer steps first, then from shorter contacts.
Width between left and right prints: 0.10 m at 2.5 m/s, 0.09 at 3.5, 0.08 at 4.5 [R1].
CHECK: `step length * steps per minute / 60 = speed` within 5 %.
IF BROKEN YOU SEE: slow motion running (steps too rare), or a cartoon with whirling feet.

### RUN-4 The body falls freely and is lowest in the contact
DO: In the air use JUMP-1 and nothing else. In the contact use the force of one half sine. Both join without a jump in speed (`tc` contact, `tf` flight, `h0` height at the contact, `t` from the contact):
```
contact:  y = h0 - g*tf/2*t - g*t*t/2 + g*(tc+tf)/2*(t - tc/pi*sin(pi*t/tc))
flight:   y = h0 + g*tf/2*t - g*t*t/2                    (t from the toe-off)
```
VALUE: whole travel 80 to 95 mm in recordings [R13] [R14]. The formula gives 66 to 73 mm.
CHECK: GATE-06, GATE-19.
IF BROKEN YOU SEE: a floating run (highest in the middle of the contact is a WALK).
SOURCE: free fall is physics. The half sine is a usual simplification of the ground force. NO page with it was opened for this book. The curve was checked by computation: height and speed are continuous.

### RUN-5 The foot
DO: FEET-6 with these points: contact with the heel first (68 % of runners at 2.5 and 3.5 m/s, 61 % at 4.5). 14 to 21 % land on the middle of the foot, 14 to 18 % on the front [R1]. Sprinters land on the front half.
The foot already moves BACKWARDS against the body when it touches the ground: 8.2 m/s backwards and 2.2 m/s down at a running speed of 10.6 m/s [R7].
CHECK: GATE-05. In the last 0.03 s before the contact the ankle moves backwards against the pelvis.
IF BROKEN YOU SEE: a foot that stamps down in front and brakes in each step.

### RUN-6 The legs
**Table 7-2. Joint angles, percent of the stride from the contact of the same leg.** 39 runners [Fukuchi 2017], averaged for this book.

2.5 m/s, toe-off at 39.6 %

| % | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 50 | 60 | 70 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 33 | 32 | 32 | 29 | 24 | 15 | 7 | 0 | -3 | 0 | 10 | 30 | 43 | 40 | 36 |
| knee flexion | 11 | 21 | 36 | 43 | 41 | 35 | 25 | 17 | 16 | 40 | 76 | 93 | 73 | 30 | 13 |
| ankle, toes up + | 3 | 2 | 10 | 18 | 22 | 21 | 11 | -3 | -14 | -18 | -12 | -2 | 2 | 4 | 4 |

3.5 m/s, toe-off at 35.5 %

| % | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 50 | 60 | 70 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 38 | 36 | 36 | 32 | 24 | 13 | 2 | -5 | -7 | -1 | 12 | 38 | 52 | 48 | 43 |
| knee flexion | 11 | 22 | 37 | 44 | 41 | 32 | 21 | 14 | 18 | 53 | 92 | 106 | 80 | 33 | 15 |
| ankle, toes up + | 4 | 1 | 9 | 19 | 23 | 19 | 5 | -13 | -21 | -19 | -13 | -4 | 1 | 5 | 5 |

4.5 m/s, toe-off at 33.1 %

| % | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 50 | 60 | 70 | 80 | 90 | 95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hip flexion | 42 | 39 | 39 | 33 | 22 | 9 | -3 | -10 | -10 | -4 | 13 | 44 | 59 | 56 | 48 |
| knee flexion | 13 | 23 | 38 | 44 | 40 | 30 | 18 | 12 | 22 | 62 | 103 | 114 | 86 | 38 | 18 |
| ankle, toes up + | 2 | -1 | 7 | 18 | 23 | 15 | -4 | -22 | -24 | -23 | -15 | -6 | -2 | 3 | 4 |

Faster than 4.5 m/s: per 1 m/s add about 8 degrees to the largest hip flexion, 13 to the swing knee, 4 to the hip extension [R1]. At top speed the thigh goes 76 degrees forward and 25 back from the vertical, 30 forward at the contact and 24 back at toe-off [R7]. The knee at the contact is 33 to 35 degrees bent there [R6].
CHECK: swing knee above 85 degrees at 2.5 m/s, above 100 at 3.5.
IF BROKEN YOU SEE: a shuffle with stiff legs (swing knee too small).

### RUN-7 Trunk
| Situation | Lean forward from the vertical, deg | Source |
|---|---|---|
| steady 2.6 m/s | 12 to 17, two small nods per stride, most forward in the middle of the contact | [R2] |
| top speed | 6 to 11 | [R6] [R11] |
| first step of a sprint | 46 to 48 | [R11] |
| second step | 33 to 34 | [R11] |

DO: Lean follows ACCELERATION, not speed. People at the same speed differ by 20 degrees: use it for character [R12].
The reference code uses 10 degrees.
CHECK: angle of the line pelvis to chest against `up`, mean of one stride, inside the row of the table.

### RUN-8 Arms
DO: Elbows bent 90 to 125 degrees all the time. The elbow opens and closes by 25 degrees once per stride and is most bent just after the toe-off of its own side. Arm against leg: WALK-9.
VALUE: first step of a sprint: the arm that swings back travels 69 degrees at the shoulder [X3]. Pelvis turns 5 to 28 degrees in all [R12].
NO SOURCE gives the shoulder swing of steady running. The reference code uses 34 degrees in all around 13 degrees behind the vertical, marked as no source.
CHECK: GATE-17, GATE-08.
IF BROKEN YOU SEE: a runner with straight arms.

### RUN-9 Sprint start
DO: Steps 1 to 4: the foot lands behind or under the body. From step 5 on it lands in front, 0.26 m at step 24 [R9]. Contacts 0.175, 0.171, 0.138, 0.136 s with only 0.044 to 0.072 s in the air before each of them [R10]. The knee starts 58 to 68 degrees bent at the first contacts and still has 29 to 33 at toe-off [R11]. The step rate is almost at its top after 4 steps. Step length keeps growing.
CHECK: lean falls from step to step (RUN-7) while the speed grows.

### RUN-10 Known difference of `code/run.py`
The body height is not recorded in the table. It is computed from RUN-4 and the recorded knees at both ends of the contact. The result carries the knee of the standing leg too bent: 52 to 65 degrees at most against 43 to 44 in the recordings, root mean square 9 to 18. It looks slightly crouched. Everything else passes the gates. Thigh from the vertical: 27 forward and 26 back at 3.5 m/s, measured 29 and 29 [R5].
Do not hide this by hand. Say it in the report, or replace the height by a recording of the pelvis.
CHECK: largest knee flexion in stance is written in the report.
LIMIT, tested at 60 frames per second: steady 2.4 to 5 m/s. Changes of speed between 2.5 and 4.5 m/s: up to 3 m/s per second in both directions. Curves: 3 m/s up to 0.6 radians per second, 3.5 m/s up to 0.44. At 4.5 m/s a turn of 0.3 radians per second FAILS GATE-14: the shanks touch. The speed changes only while a foot is on the ground. The direction in a curve also turns in the air, which is not physical.
