# 04. The rig: sizes, limits, skin

### RIG-1 Fill in the rig sheet before any motion
DO: Load the character in its REST pose. Convert the joints to book axes (chapter 01). Measure, do not guess. Write the sheet into the project.

| Name in `code/walk.py` | How to measure | Average adult, share of H |
|---|---|---|
| `H` | top of the head to the sole | 1 |
| `hip_half` | half of the distance between the two hip JOINTS | 0.050 |
| `thigh` | hip joint to knee joint | 0.243 |
| `shank` | knee joint to ankle joint | 0.236 |
| `ankle_up` | ankle joint above the sole | 0.042 |
| `ankle_fwd` | ankle joint in front of the back of the heel | 0.026 |
| `ball_fwd` | ball of the foot in front of the back of the heel | 0.091 |
| `toe_fwd` | tip of the toes in front of the back of the heel | 0.144 |
| `L` | `thigh + shank + ankle_up` | 0.522 |
| `spine` | point between the hip joints to the base of the neck | 0.288 |
| `shoulder_half` | half of the distance between the shoulder JOINTS | 0.095 |
| `upper_arm` | shoulder joint to elbow joint | 0.186 |
| `forearm` | elbow joint to wrist joint | 0.146 |
| `neck_head` | base of the neck to the middle of the head | 0.12, no source |
| `arm_hang_out` | degrees between the hanging upper arm and the vertical, so that the arm does not touch the body | choose: arms clear the body by 1 cm |

CHECK: each share within 0.012 of the table for a realistic adult (2 cm at 1.75 m). A stylised character may differ. Then write "stylised" on the sheet.
TRAP: "hip width" 0.191 H and "shoulder width" 0.259 H in anatomy tables are widths of the BODY, not distances of joints. Do not put joints there.
SOURCE: legs, hips, shoulders and foot: average of 28 adults [Lencioni 2019], hip joints by the formula of [X1]. Spine and arms: [S19]. Deviation of 2 cm: [S22].

### RIG-2 The rest pose has bent knees and elbows
DO: Leave a bend of at least 1 degree in the rest pose, or give the bend direction explicitly (FEET-9, UPPER-2).
CHECK: the rest angle of knee and elbow is not exactly 0, or your IK function takes a bend direction.
IF BROKEN YOU SEE: knees that bend backwards at random.
SOURCE: [S48] [F16] [O18].

### RIG-3 Bones never change their length
DO: Animate rotations. Translate only the root, the pelvis and, if the rig has them, the shoulder blades. Never scale a bone to reach a target.
CHECK: GATE-03: every bone within 1 % of its rest length in every frame.
IF BROKEN YOU SEE: rubber legs, thin wrists.
WHAT TO DO INSTEAD: FEET-7 for legs, UPPER-1 for arms.
SOURCE: limit from [A1]. One paper allows 2.6 % to hide a knee pop [F1]. This book does not, because FEET-7 solves the same problem.

### RIG-4 Know what zero means
DO: Read the rest pose of the bones. A rotation of zero is often NOT the rest pose. Compute `skin matrix = world matrix now * inverse(world matrix in the rest pose)`.
CHECK: in the rest pose every skin matrix is the identity, and the skinned mesh equals the mesh file (largest offset below 0.1 mm).
IF BROKEN YOU SEE: a crumpled or doubled movement of the mesh. In glTF ignore the transform of the node that holds the skinned mesh.
SOURCE: [S26] [S31].

### RIG-5 Joint limits
DO: Compute each angle with the functions of chapter 01, or by swing and twist around the bone. Never limit Euler angles of the rig. Warn outside "normal". Fail outside "extreme".

| Joint, motion | Normal adult, deg | Extreme person, deg |
|---|---|---|
| hip flexion, knee bent | 130 | 159 |
| hip extension (thigh behind the pelvis) | 17 | 42 |
| hip out to the side / in | 40 / 20 | |
| hip turn in / out | 40 / 45 | |
| knee flexion | 138 to 142 | 164 |
| knee beyond straight | 0 | 19 |
| ankle, toes up / toes down | 13 / 55 | 48 / 90 |
| foot rolls in / out | 35 / 15 | |
| big toe up | 65 to 110 | |
| shoulder, arm forward and up | 170 | 192 |
| shoulder, arm back | 50 | |
| shoulder, arm sideways and up | 170 | |
| shoulder, arm across the body (at the side) | 45 | |
| upper arm turn in / out, arm raised to the side | 90 / 90 | |
| elbow flexion | 145 to 150 | 166 |
| elbow beyond straight | 0 | 22 |
| forearm roll from thumb-up: palm down / palm up | 80 / 88 | 108 / 131 |
| wrist to the palm / to the back | 60 to 80 / 60 to 70 | |
| wrist to the thumb / to the little finger | 20 / 30 | |
| finger: base / middle / last joint, closing | 85 / 95 / 83 | |
| neck and head together: down / up | 40 / 60 | 69 / 83 |
| neck and head together: side / turn, each side | 35 / 70 | |
| trunk together: forward / back / side / turn | 45 to 50 / 25 / 25 / 30 | |

The hip extension of the gate is measured against the pelvis. In a fast walk or run the THIGH may go further back, because the pelvis tilts with it.
CHECK: GATE-07, GATE-08, GATE-09.
SOURCE: normal [S1] [S8] [S9] [S10] [S11] [S3] [S5]. Extreme: single persons out of 674 [S2]. For the ankle row, the sources disagree. [S9] prints it reversed.

### RIG-6 Joints that move together
| When | Then | Source |
|---|---|---|
| the arm goes up by 1 degree, above 30 degrees | shoulder blade or clavicle bone turns up by 0.23 to 0.33 degree. The rest happens at the ball joint | [S14] [S15] [S16] |
| the middle joint of a free finger closes by 1 degree | the last joint closes by 0.52 (index), 0.75 (middle), 0.52 (ring), 0.80 (little) | [S13] |
| the wrist moves without a special goal | from "back and to the thumb" to "palm and to the little finger", 43 degrees off the pure bend axis | [S12] |
| the trunk bends | spread over all spine bones. Turning happens in chest and neck, hardly in the lower back | [S50] |

CHECK: arm at 120 degrees up: the clavicle bone has turned by 20 to 30 degrees.
IF BROKEN YOU SEE: a pinched shoulder, a torn armpit.
NO SOURCE was readable for the exact angles of the collarbone.

### RIG-7 Twist is shared by several bones
DO: Split the rotation of the wrist into swing and twist around the forearm. Give the twist to the twist bones by their place along the forearm: 0 at the elbow, 1 at the wrist. For the upper arm and thigh do the reverse: the bone near the socket does not twist.
VALUE: skin that is shared half and half between two bones with a relative twist `t` keeps the share `cos(t/2)` of its radius: 30 deg 97 %, 45 deg 92 %, 60 deg 87 %, 90 deg 71 %, 180 deg 0 %. Stay at or below 60 degrees between neighbours.
CHECK: relative twist of neighbours that share skin is at most 60 degrees.
IF BROKEN YOU SEE: the wrist or shoulder looks like a wrapped candy.
SOURCE: [S23] [S26] [S36] [S37].

### RIG-8 Skin weights
DO: Weights add to 1. None is negative. At most 4 bones per vertex. Nothing on the scene root. Nothing of the left leg on the right leg. Knee: change over within the kneecap. Heel: 1.0 foot. Clothes: copy the weights of the nearest body point.
CHECK: by program over all vertices. Then look at this pose set: each hinge at 90 degrees, arm sideways, arm up, hands behind the back, wrist fully rolled, deep squat, one leg up, head turned.
SOURCE: [S24] [S31] [S40] [S42] [S45] [S47].

### RIG-9 Same motion on another body
DO: Copy angles for spine, arms and head. Scale the root path and all lengths by the ratio of `L`. Then solve the feet again (chapter 05). With the reference code you need none of this: pass the new rig sheet.
CHECK: all gates again on the new body.
IF BROKEN YOU SEE: skating, floating, hands that miss.
SOURCE: [S28] [S29] [S30].

### RIG-10 Mass of the parts
For balance and ragdolls, share of body mass: head 0.069, trunk 0.435, upper arm 0.027, forearm 0.016, hand 0.006, thigh 0.142, shank 0.043, foot 0.014 (each side). Centre of mass from the upper end of the bone: upper arm 0.58, forearm 0.46, thigh 0.41, shank 0.44.
CHECK: the shares of the whole body add to 1.
SOURCE: male column of de Leva in [S18]. Do not mix it with other tables: they cut the thigh at another place.
