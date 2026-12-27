# 11. Poses, timing, weight, mood

For every movement that has no table in this book: attacks, gestures, work, acting. Sources here are teachers and game studios, not measurements. A frame number without a frame rate was changed to seconds only when the source gives the rate.

### POSE-1 Build a movement from key poses, then the times, then the curves
DO: 1. Write the plan (WORK-2). 2. Make 3 to 6 key poses. 3. Test each pose alone (POSE-2). 4. Give each pose a time. 5. Join them with the curves of TIME-11. 6. Shift the parts in time (POSE-5). 7. Gate.
NEVER: start with noise and sine waves for a movement that has a goal.

| Pose | Question that it answers |
|---|---|
| Start | Where does the body come from? |
| Wind-up | Where does the force come from? It goes AGAINST the action |
| Contact or top | What is the action? |
| Past the target | How strong was it? |
| End | In what state is the body now? |

CHECK: the plan has a time for each key pose, and the motion passes through each one: largest distance of a joint to the key pose at that time below 20 mm.

### POSE-2 Five tests for each key pose
CHECK, all with numbers:
1. BALANCE: UPPER-16.
2. LEFT IS NOT RIGHT: no joint angle of the left arm equals that of the right arm within 5 degrees, the same for the legs. Except when the plan says that both do the same (push up, jump).
3. SILHOUETTE: project the joints to the plane of the camera. The acting hand is outside of the outline of the trunk, or the plan names the reason.
4. LINE: the angles pelvis, chest, neck, head bend to the same side (one curve), or change the side exactly once (S curve). Never twice.
5. LIMITS: RIG-5, GATE-07 to GATE-09.
SOURCE: [C1] [C13] [C26] [C29]. The 5 degrees are of this book, NO SOURCE.
IF BROKEN YOU SEE: a wooden figure, a figure that falls, an action that nobody can read.

### POSE-3 Wind-up
DO: Before each quick action a movement in the opposite direction. The faster the action, the longer the wind-up [C1].
VALUE: actions that people WATCH (enemies, scenes): 0.34 s at least for warning and strike together [C16], for a jump often longer than the jump [C11].
Actions of the PLAYER: something visible in the first frame, control within 0.1 s [C16]. The light parts show the wind-up while the body already goes [C18]. Even one frame is much better than none [C32].
CHECK: in the wind-up the hand, or the pelvis for a jump, moves against the direction of the action.
IF BROKEN YOU SEE: things that happen without a reason, or a player who curses the button.

### POSE-4 Spacing shows the weight
DO: Weight is seen in how speed changes, not in the pose.

| | Light | Heavy |
|---|---|---|
| start | at once | slow |
| stop | soon | slow, goes past, comes back |
| change of direction | quick | slow |
| step | short time on the ground | body goes lower after each contact |

[C1] [C20]. For the same body at another SIZE: time grows with the square root of the length. A giant of 4 times the height needs 2 times the time for each step. (Physics: `time ~ sqrt(L / g)`. The tables of chapters 06 and 07 already do this through `v_hat` and L.)
NEVER: equal distances between all frames, except for a machine.
CHECK: acceleration is not zero for more than 0.1 s in the hands, feet and head of an acting character.
IF BROKEN YOU SEE: hovering.

### POSE-5 Nothing starts or stops together
DO: The big part near the pelvis starts first, the end of the chain last. Delay 1 to 2 frames at 24 to 25 frames per second for each joint: 0.04 to 0.08 s [C2] [C20]. Head 0.12 to 0.16 s after the spine in a walk [C2]. In a throw use UPPER-10, in a turn MOVE-5: measured numbers win.
After the stop the end of the chain goes a little past its goal and comes back. One time, not more.
CODE: delay = read the SAME curve at `t - delay`. Overshoot = a spring of TIME-3 that follows the parent with damping below critical. NEVER a second set of keys by hand.
CHECK: times of the top speed of pelvis, chest, upper arm, forearm, hand: each later than the one before, no two in the same frame.
IF BROKEN YOU SEE: a robot (no delay), seaweed (too much).

### POSE-6 Ends are never dead
DO: After an action the body settles: 0.3 to 1.2 s with less and less speed. Then the standing of UPPER-7. A held pose moves on slowly in its last direction. Breath goes on.
Different parts come to rest at different times.
CHECK: no frame in which ALL joints have speed 0, while the character lives.
SOURCE: [C4] [C6] [C48]. The time has NO SOURCE except one student work [C47].
IF BROKEN YOU SEE: a corpse on its feet.

### POSE-7 Hands, feet and head move on curves
DO: Turns of joints give arcs by themselves. IK targets move in straight lines: add a middle point, 5 to 15 % of the distance beside the line. The size has NO SOURCE.
A head that turns to the side goes down or up a little in the middle [C26].
CHECK: draw the way of the wrist and count sharp corners: only at contacts.

### POSE-8 Number of frames between two poses changes the meaning
One head turn from shoulder to shoulder, film at 24 frames per second [C1]:

| Frames between | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reads as | hit by a huge force | hit by a stone | twitch | dodge | order | "come here" | sees something nice | wants to see better | searches | thinks | stretches the neck |

DO: Decide the meaning first, then the time.
CHECK: the time between the poses is written in the plan before the frames are made.

### POSE-9 Moods as changes of the walk
No source gives full curves. DO: change these inputs of the normal walk and nothing else.

| State | Speed | Trunk and head | Arms | Source |
|---|---|---|---|---|
| tired | slower, shorter steps | head late and low, chest sunk | less swing | [C44] |
| sad | slower | chest in, head down | less swing | [C2] [C29] |
| proud | | chest forward, head up | | [C29] |
| angry | faster | trunk forward | feet lifted higher | [C2] |
| old, 60 to 99 years | `1.669 - 0.0119 * age` m/s | | none above 86 | [C30] |
| nervous | | high quick breath | elbows near the body | [C6] [C27] |
| sneaking | 1 s per step | low, forward | hands up in front | [C23] [C24] |
| carrying a heavy box | much slower | leans back | straight | [C42] |

Old is not "slow": shorter and wider steps, longer time on both feet, less turn of the pelvis. Faster only through more steps per minute [C30].
Limp: the two legs need clearly different times. Bad leg: short on the ground, knee stiff. Trunk upright, a bent trunk reads as tired [C22].
Sizes are NOT given by the sources. Start with a change of 20 % or 10 degrees and mark it `# no source`.
CHECK: GATE-20 warns for an odd walk. Name the reason in the report.

### POSE-10 Squash and stretch
DO: A body with bones squashes by BENDING and stretches by straightening. Never scale bones (GATE-03).
Soft things without bones: scale `s` along the movement, `1/sqrt(s)` on both other axes. The volume stays [C1].
CHECK: GATE-03 for bones. For soft things: product of the three scales between 0.99 and 1.01.

### POSE-11 Control for the player
VALUE: answer within 0.05 to 0.1 s feels direct, above 0.1 s is noticed, 0.2 s feels slow [C16]. After an action give the control back BEFORE the end of the movement. Mark that frame.
DO: Every long movement has a list of frames at which it may be left.
Priority: control, then readability, then real times. Say in the plan where you left the measured times.
CHECK: time from the button to the first visible change (a joint moved by 20 mm): below 0.1 s.
