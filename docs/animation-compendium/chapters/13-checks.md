# 13. The gate: how to prove that a motion is good

### CHECK-1 Run the gate on positions that come from the RUNNING program
DO: Let the program write the world position of each joint in each frame after all IK, blending and physics (WORK-5). Not the plan, not the curves.
```bash
python3 code/check.py motion.json
```
Exit code 0: all passed. 1: at least one FAIL. 2: the file is not usable, the reason is printed. It needs Python 3 and nothing else.
Two examples that make such a file and pass:
```bash
python3 code/demo.py walk 1.3 walk.json && python3 code/check.py walk.json
python3 code/demo.py run 3.5 run.json && python3 code/check.py run.json
```
CHECK: the time stamp of `motion.json` is newer than your last change of the code.

### CHECK-2 The file
```
{ "kind": "walk" | "run" | "stand" | "jump" | "action",
  "fps": 60, "loop": false,
  "axes": {"left": [1,0,0], "up": [0,1,0], "forward": [0,0,1], "units_per_metre": 1},
  "travel": "forward",                 forward | backward | side | none
  "ground": 0.0,                       height of the floor in metres. Or a list with one entry per frame: {"heel_l": 0.0, "ball_l": 0.0, ...}
  "gravity": 9.81,                     only when the game has another one
  "radii": {"trunk": 0.12, "forearm": 0.04, "shank": 0.045},       metres. Without it GATE-14 is not tested
  "rest":   { joint: [x,y,z], ... },   the rest pose of the rig
  "frames": [ { joint: [x,y,z], ... }, ... ] }
```
Joints, 22 names: `pelvis spine chest head` and with `_l` and `_r`: `hip knee ankle heel ball toe shoulder elbow wrist`.
`pelvis` = the point in the middle between the two hip joints. `heel ball toe` = points on the SOLE, not bones. `head` = joint between neck and head. `_l` = the character's OWN left.
Positions stay in the axes and units of YOUR program. `axes` tells which way left, up and forward are there (AXES-1).
Send: walk and run at least 2.5 strides. A jump from standing to standing. 60 frames per second when you can, 30 at least.
CHECK: exit code is not 2.

### CHECK-3 The gates
FAIL = the motion is wrong. WARN = it is not like the recorded average: repair it or name the reason.

| Gate | For | Must be | Where the limit comes from | Rule |
|---|---|---|---|---|
| 01 | all | every number finite | | TIME-1 |
| 02 | all | left on the left, up is up, size of a person | | AXES-1 |
| 03 | all | bone length changes by 1 % at most | rigid bones, 1 % for rounding: this book | RIG-3 |
| 04 | all | no sole point deeper than 1 % of H | [F30] | FEET-4 |
| 05 | all | a point that touches moves 5 mm at most. The toe, while it peels off, 30 mm or 3 % of the stride | recorded feet: 0.9 to 6.6 mm, peel-off 20 to 30 mm [Lencioni 2019] | FEET-1 |
| 06 | walk, stand | both feet in the air in 2 % of the frames at most | | FEET-5 |
| 06 | run, jump | free fall within 10 % of 9.81, seen at the pelvis | physics | JUMP-1 |
| 07 | all | knee 0 to 164 degrees, never backwards | limits of the joint [S1] | FEET-9 |
| 08 | all | elbow 0 to 166 | [S1] | UPPER-2 |
| 09 | all | hip -42 to 159 | [S1] | RIG-5 |
| 10 | all | the root moves 0.2 L at most in one frame | this book | TIME-4 |
| 11 | all | no pops: speed of a joint changes in one frame by more than 1.5 times the speed of the body (at least 2.5 m/s, jump 4.5) and 5 times more than around it | this book: the reference motions stay below, one missing frame goes above | TIME-4 |
| 12 | loop | place and speed close at the seam | this book | TIME-6 |
| 13 | walk, run | moves where the chest points | | WALK-1 |
| 14 | with radii | limbs at most 1 % of H inside the trunk or each other | this book | UPPER-3 |
| 15 | walk, run | right foot lands at 0.45 to 0.55 of the left cycle | symmetric gait | WALK-2 |
| 16 | walk, run | time on the ground above 0.5 (walk), below 0.5 (run) | definition | WALK-2, RUN-2 |
| 17 | faster than 0.8 m/s | the opposite hand is in front at each landing | [W7] | WALK-9 |
| 18 | forward | the landing foot is the front foot | | WALK-1 |
| 19 | walk, run | body high in mid-stance (walk), low (run) | [Lencioni 2019] | WALK-6, RUN-4 |
| 20 WARN | walk | stride and time on the ground within 2 standard deviations | table 6-1 | WALK-3 |
| 21 WARN | walk | travel of the pelvis 0.5 to 1.5 times the recorded one | table 6-4 | WALK-6 |
| 22 WARN | walk | swing knee within 15 degrees | table 6-2 | WALK-7 |

CHECK: every FAIL is gone, every WARN is repaired or has a reason in the report.

### CHECK-4 What the gate can not see
It knows the points of the joints. It does not know the mesh, the twist of a bone, the face, the meaning. Fingers and held things have their own gate: CHECK-7. For these:
- twist and skin: RIG-7, RIG-8, pictures with fixed questions (WORK-7)
- balance: UPPER-16
- order of the parts: POSE-5, UPPER-10, MOVE-5, by computing the time of the top speed of each part
- does it say what it must say: POSE-2 number 3, and a person
CHECK: the report says for each of these four lines: tested how, or not tested.

### CHECK-5 Prove that the gate sees YOUR faults
Before you trust a green result, break the motion on purpose, one fault at a time, in a copy of the file: swap `_l` and `_r`. Lower all points by 3 cm. Move one ankle by 10 % of the travel. Leave out one frame of one leg. Each one must FAIL (WORK-12). If one passes, the file or its `axes` are wrong.
For this book 22 faults were planted into the reference motions. Each fired at least one gate. Both motions without faults passed.
CHECK: the report names the faults that you planted and the gates that fired.

### CHECK-6 Never change the gate to pass it
NEVER: change a limit, delete a joint, lower `fps`, shorten the recording, rename the `kind` or leave out `radii` because a gate fails.
Allowed: `"feet_planted": false` for `kind: "action"` ONLY when the plan says that the feet slide (ice, a slide on the knees). Say it in the report.
CHECK: `code/check.py` and `code/check_hands.py` are the same files as in this book.

### CHECK-7 The gate for hands, held things and first person
DO:
```bash
python3 code/check_hands.py hands.json
```
An example that makes such a file and passes:
```bash
python3 code/demo_hands.py cup cup.json && python3 code/check_hands.py cup.json
```
The end is 0 = pass, 1 = fail, 2 = the file is not readable. Dump the file from the RUNNING program like in CHECK-1. Leave nothing out: a joint that is missing ends with 2.
```json
{ "fps": 60,
  "axes": { "left": [1,0,0], "up": [0,1,0], "forward": [0,0,1], "units_per_metre": 1 },
  "finger_radius": 0.008,
  "palm_skin": 0.012,
  "trunk_radius": 0.12,
  "holds": [ { "hand": "r", "thing": "cup", "from": 55, "to": 134, "pivot": false } ],
  "view": { "fov": 90, "aspect": 1.78, "near": 0.05, "free": 2.0, "own": ["grip", "body"] },
  "frames": [ {
      "r": { "shoulder": [0,0,0], "elbow": [0,0,0], "wrist": [0,0,0],
             "thumb":  [[0,0,0], [0,0,0], [0,0,0], [0,0,0]],
             "index":  [[0,0,0], [0,0,0], [0,0,0], [0,0,0]],
             "middle": [[0,0,0], [0,0,0], [0,0,0], [0,0,0]],
             "ring":   [[0,0,0], [0,0,0], [0,0,0], [0,0,0]],
             "little": [[0,0,0], [0,0,0], [0,0,0], [0,0,0]] },
      "things": { "cup":   { "capsule": [[0,0,0], [0,1,0], 0.03] },
                  "ball":  { "sphere":  [[0,0,0], 0.035] },
                  "wheel": { "ring":    [[0,0,0], [0,0,1], 0.19, 0.015] },
                  "leaf":  { "box":     [[0,0,0], [1,0,0], [0,1,0], [0,0,1], [0.43, 1.0, 0.02]] } },
      "marks":  { "cup": [0,0,0] },
      "look":   { "eye": [0,1.62,0], "at": [0,1,1] },
      "trunk":  [0,1.2,0],
      "camera": { "pos": [0,1.62,0], "forward": [0,0,1], "up": [0,1,0] } } ] }
```

| Part | Meaning |
|---|---|
| `fps` | at least 60 for hands |
| `axes` | the axes of YOUR program, as in CHECK-1. All other vectors of the file are in your axes and units. The four sizes `finger_radius`, `palm_skin`, `trunk_radius`, `near` and the sizes in `things` are metres |
| `r`, `l` | one or both hands. The same hands in every frame |
| four points of a digit | base joint, middle joint, last joint, tip. Never the bind pose, never local places: places in the world |
| `capsule` | end, end, radius |
| `sphere` | centre, radius |
| `ring` | centre, axis, radius to the middle of the tube, half thickness of the tube |
| `box` | centre, its three axes, its three HALF sizes |
| `marks` | one point for each thing that is held. It is FIXED to the thing and lies in the middle of the grip |
| `holds` | first and last frame of each grip, both included, counted from 0. `"pivot": true`: the hand may turn on a round bar (lever, rim). `"slides": true`: a hand that slides on purpose |
| `view` with `camera` | only for first person. `free` = degrees round the middle of the picture (VIEW-4). `own` = names of the things that belong to the weapon. `"aiming": true` = looks through the sights |
| `look`, `trunk`, `view`, `camera`, `trunk_radius` | leave out what does not exist. Their gates are then not printed, and you say in the report that they were not tested |

| Gate | Fails when | Rule |
|---|---|---|
| GATE-31 | a number is not finite | TIME-1 |
| GATE-32 | a bone of arm or finger changes its length by more than 1 % | RIG-3, HAND-2 |
| GATE-33 | a finger bends backwards, beyond its limit, or out of its plane by more than 5 degrees | HAND-1, HAND-3 |
| GATE-34 | a finger is more than 2 mm inside a thing, in ANY frame | HAND-5, HAND-7 |
| GATE-35 | fingers go through each other by more than 2 mm | HAND-5 |
| GATE-36 | the hand is not closed round the thing during a hold | HAND-6 |
| GATE-37 | the thing moves in the hand by more than 2 mm or 2 degrees | HAND-8 |
| GATE-38 | wrist, forearm or elbow beyond the limits. WARN: forearm twists more than most people can | USE-3, RIG-5 |
| GATE-39 | WARN: the eyes are on the thing less than 0.2 s before the grasp | USE-1 |
| GATE-40 | WARN: the hand opens less than 10 mm wider than the thing | HAND-7 |
| GATE-41 | arm or finger jumps | TIME-4 |
| GATE-42 | the trunk is inside a thing | USE-5 |
| GATE-43 | hand or weapon covers the aim point | VIEW-4 |
| GATE-44 | the near plane cuts hand or weapon | VIEW-6 |
| GATE-45 | the end of the arm is in the picture | VIEW-5 |

A WARN needs one sentence in the report: why it is right here.
Proof: six motions pass without FAIL and WARN (`demo_hands.py cup, pull, push, wheel, wheel2, gun`). 20 faults were planted: 19 ended with FAIL or as not readable, late eyes with WARN. The motions without faults passed.
The file for legs and trunk (CHECK-1) is a second file: run both gates when the whole body moves.
CHECK: both outputs are in the report.
LIMIT: the gate knows capsules, not the skin. It does not see the thickness of a sleeve, the twist of the forearm mesh, or whether the grasp makes sense for the thing (HAND-4).
