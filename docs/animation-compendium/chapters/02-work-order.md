# 02. The work order: how an agent makes one animation

Follow the steps in this order. Do not skip a step because the motion looks simple. Each step ends with something you can show.

| Step | You produce | Chapter |
|---|---|---|
| 1 | the axis table filled in and AXES-1 to AXES-5 passed | 01 |
| 2 | the rig sheet (RIG-1) | 04 |
| 3 | the motion plan in words (WORK-2) | this one |
| 4 | the motion, made by code | 05 to 12 |
| 5 | `motion.json`, written from the RUNNING program (WORK-5) | 13 |
| 6 | `python3 code/check.py motion.json` with 0 FAIL | 13 |
| 7 | the picture check with fixed questions (WORK-7) | this one |
| 8 | the report (WORK-9) | this one |

### WORK-1 Code makes the frames, not you
DO: Write events, times, targets and curves. Let code compute every frame. Never write joint angles frame by frame.
CHECK: The source contains no list with one joint value per frame.
IF BROKEN YOU SEE: sliding feet, limbs through the body, bones that change length.
SOURCE: [A1] measured the change from values per frame to a compact program: accuracy 17.3 to 26.1 for one model, 47.0 to 50.7 for another. [A4], [A17] and [A22] come to the same method.

### WORK-2 Write the plan in words before any number
DO: Fill in this form. One line per phase. Every body part gets a word in every phase, also when it holds still.

```
MOTION: <name>            CHARACTER: <name>, H = <m>, L = <m>
PATH OF THE ROOT: <start, end, speed or time, facing>
PHASE | starts at (event) | seconds | pelvis | left foot | right foot | trunk | head and eyes | left arm | right arm
1     | ...
CONTACTS: left foot planted from <event> to <event>, right foot ..., hands ...
IN THE AIR: from <event> to <event>
RETURNS TO: <the pose at the end>
```
CHECK: Every phase has a start event and a length. Ends are computed as start + length. Gathering before the action and settling after it are phases of their own (chapter 11).
IF BROKEN YOU SEE: right poses in the wrong order, a missing wind-up, a limb that never comes back.
SOURCE: [A1] [A4] [A8] [A20]. In [A8] the plans scored 4.6 of 5, but limbs were placed right in only 50 to 75 % of the cases. The plan alone proves nothing: WORK-4.

### WORK-3 Name targets relative to the body or the world, never as a bare triple
DO: Write "left wrist: 0.10 m in front of the chest, 0.05 m to the character's left", then compute the point from the chest axes. Give distances in shares of `L` or `H` when the motion must fit other bodies.
CHECK: Every target in the code is built from named axes (`left`, `up`, `forward` of a named body part) or from a named object.
IF BROKEN YOU SEE: hands on the wrong side, characters far away from each other.
SOURCE: [A9] [A17] [A18] [A22].

### WORK-4 After each number with a sign, compute where the part went
DO: Evaluate the pose. Compute the position of the part in the axes of the pelvis. Compare it with the sentence of the plan: left or right, front or back, up or down.
CHECK: `side_of(point, pelvis, left) > 0` for a point that the plan puts on the left. The same with `up` and `forward`.
IF BROKEN YOU SEE: mirrored gestures, knees that bend backwards, a turn to the wrong side.
WHY: In a published example an agent wrote a positive number and explained it as the opposite direction. Vision models told the direction of a figure that faces the camera right in only 9 % of the cases, where guessing gives 25 %.
SOURCE: [A17] (example read by the authors of this book), [A19].

### WORK-5 Measure the running program
DO: Dump the joint positions from the program that draws the character, after every animation step, IK and physics. Format: head of `code/check.py`.
CHECK: The dump comes from the same code path as the picture. At least two strides for a gait, or the whole action with 0.5 s before and after. 60 frames per second or more.
IF BROKEN YOU SEE: a clean test and a broken game.

### WORK-6 One hard fault beats every good impression
DO: Run the gate. While one line says FAIL, the motion is not done. Read the rule named in the line. Change the cause, not the number of the gate.
CHECK: exit code 0.
SOURCE: a geometric fault as a veto agreed better with people than vision alone [A3]. One wrong joint ruins a motion with 97 % right joints [A8].

### WORK-7 Look at pictures only with fixed questions
DO: Render the motion from the FRONT and from the SIDE, 8 to 12 frames on each sheet, each with its time. Take half of the frames evenly spaced and half at the largest speeds and turns. Answer each question for one body part in one phase. Write view, time and what you see.

| Question | Allowed answers |
|---|---|
| Does the part move in the direction of the plan? | yes / opposite / does not move |
| Is the amount right against the plan? | right / too small / too large |
| Does something move that the plan holds still? | no / yes: which |
| Does the part return to the pose of the plan? | yes / no |
| Do two parts overlap that should not? | no / yes: which |
| Is the outline readable at the key pose (chapter 11)? | yes / no: which limb is hidden |

CHECK: No question of the kind "does it look good?" was used as proof.
WHY: Vision models say yes too easily. One accepted 85 % of real clips but found only 33 % of the impossible ones [A16]. With narrow questions and marked pictures a judge found 93.5 % of 168 planted faults [A20].
SOURCE: [A1] [A5] [A6] [A16] [A20].
LIMIT: Left and right are decided by computation (WORK-4), never by a picture.

### WORK-8 Work in rounds and keep the best one
DO: Run, measure, change one cause, run again. Accept a change only when the number that it should repair gets better and no other gate falls. Keep the best version. After four rounds without progress, go back to the plan (WORK-2): the structure is wrong, not a value.
CHECK: You can name for each round the changed cause and the gate value before and after.
SOURCE: useful loops had 2 to 5 rounds, the first gave most [A1] [A2] [A12] [A14] [A20]. Later rounds can make a motion worse [A14] [A23].

### WORK-9 Report what was measured
DO: Give the last output of the gate, the answers of WORK-7, and every rule that you could not follow, with its id.
CHECK: No sentence says "looks right" without a gate or an answer of WORK-7 behind it.

### WORK-10 Do not invent numbers
DO: Take values from this book. When the book says NO SOURCE, say so in the report and mark the value in the code with `# no source`. Do not change a sourced value because a picture looks odd. Look for the broken rule instead.
CHECK: each constant of the motion code has the id of a rule or table in a comment, or `# no source`.

### WORK-11 A fault that comes back is a structure fault
DO: When a foot slides, do not smooth the foot. When a knee pops, do not filter the knee. Use chapter 14 to find the cause.
CHECK: the change that you made touches the cause named in chapter 14, and no filter was added after the pose.
WHY: Smoothing hides the fault in the number and makes the motion dead. Low jitter and lively motion pull against each other [A10].

### WORK-12 Prove your checks can fail
DO: Before you trust a check of your own, feed it a motion with a planted fault: swapped sides, one frozen limb, reversed time. It must fail.
CHECK: you saw it fail. `code/check.py` was proven that way with 22 faults. Each one was found.
SOURCE: [A15] [A16] [A20].
