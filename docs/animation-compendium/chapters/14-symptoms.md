# 14. What you see and where it comes from

Find the line, read the rule, repair the CAUSE. Go through it from top to bottom: an upper line often explains a lower one.

| You see | Usual cause | Rule |
|---|---|---|
| **Whole body** | | |
| nothing drawn, body gone | NaN | TIME-1 |
| lies on its side, looks backwards | axes of the file and the engine differ | AXES-1, AXES-3 |
| left and right swapped, limbs mirrored | left of the viewer instead of the character, or a mirrored axis | AXES-2 |
| arms stand out like a T while walking | the zero of the angles is the rest pose, not the hanging arm | RIG-4 |
| moonwalk | the walk runs backwards, or speed has the wrong sign | WALK-1 |
| glides, legs do not fit the way | speed and stride are two numbers | FEET-15, WALK-3 |
| floats | sole not used, ankle put on the ground | FEET-4, AXES-5 |
| sinks | the same, or the pelvis follows a hanging foot | FEET-4, FEET-12 |
| jumps back once per cycle | the loop has its first frame twice, or the root is in the loop | TIME-6 |
| trembles | spring with large steps, two systems write the same bone, IK before the pelvis | TIME-3, FEET-2 |
| behaves differently on another machine | `lerp` with a fixed share per frame | TIME-2 |
| robot | all parts start and stop together | POSE-5 |
| hovers, no weight | even spacing, no up and down, knees do not bend after the landing | POSE-4, WALK-6, JUMP-5 |
| falls over, but does not fall | centre of mass is not over the feet | UPPER-16 |
| dead when it stands | no breath, no sway | UPPER-6, UPPER-7 |
| **Feet and legs** | | |
| planted foot slides | joint angles from sine waves, or no footprint | FEET-1 |
| foot slides after a change of the movement | mean of a standing and a flying foot | MOVE-6, TIME-9 |
| foot lands, then slides to its place | the print still moves after the landing | FEET-11 |
| foot is stuck behind | the plan never lets it go | FEET-3, FEET-7 |
| the foot turns while it stands | body turns without steps | MOVE-4 |
| toes go through the floor | the toes do not bend when the heel rises | FEET-6 |
| foot drags in the swing | no clearance, or a small step without its own arch | FEET-10, MOVE-3 |
| feet lifted like in mud | arch by feeling | FEET-10 |
| knee snaps straight | hard limit of the leg length, or the foot runs ahead of the body | FEET-7, MOVE-3 |
| knee bends backwards or to the side | bend direction | FEET-9 |
| crouched walk | leg limited to 98.5 % | FEET-7, WALK-6 |
| crouched run | known difference of the reference | RUN-10 |
| legs go through each other | step width 0, no lean in the curve | UPPER-3, MOVE-7, FEET-10 |
| body bounces upside down (high at the contact) | sine with the wrong phase | WALK-6 |
| run without flight, fast walk | time on the ground above 0.5 | RUN-2 |
| run on wheels | constant height | RUN-4 |
| **Arms, trunk, head** | | |
| camel walk | arm and leg of one side go together | WALK-9 |
| arms like wood | elbow does not bend, no delay | WALK-9, POSE-5 |
| elbow flips | bend direction parallel to the arm | UPPER-2 |
| hand does not reach, or the arm gets longer | target too far | UPPER-1 |
| hand in the belly | straight way through the body | UPPER-3 |
| object swims in the hand | both are animated | UPPER-9 |
| arm twists like a towel | one bone takes all the twist | RIG-7 |
| head like an owl | the head does the whole look | UPPER-4 |
| turns like a block | all parts turn at once | MOVE-5 |
| **Changes and actions** | | |
| pop for one frame | switch without fading, shortest way of a rotation not taken | TIME-4, TIME-5, TIME-9 |
| arm goes the long way around | the same | TIME-5 |
| blend of two walks limps or crosses the legs | mixed by clock, not by phase | TIME-7 |
| hit without force | no wind-up, stops at the target | POSE-3, UPPER-12 |
| punch looks like pushing | arm only, straight at the hit | UPPER-11 |
| jump like a rocket or a balloon | no way down before, height by an ease curve | JUMP-2, JUMP-1 |
| lands like a statue | knees do not bend | JUMP-5 |
| button feels slow | wind-up before the answer | POSE-11 |
| **Mesh** | | |
| shoulder or wrist collapses | weights, or no twist bone | RIG-7, RIG-8 |
| limbs get longer or thinner | scale or position keys on bones | RIG-3 |
| pieces fly away | weights do not add to 1, wrong bind pose | RIG-8, RIG-4 |
| **Animals** | | |
| two people in a horse costume | pace instead of walk | BEAST-2 |
| rocking horse | front pair and hind pair together | BEAST-2 |
| table on legs | stiff spine, no movement of the body | BEAST-4 |
| snake like a flag | the points do not follow the way of the head | BEAST-9 |

| **Hands and things** | | |
| fingers bend through the back of the hand | palm axis of one hand has the wrong sign | HAND-1 |
| fingers float round the thing, all by the same amount | thickness of finger or palm not from the mesh | HAND-2, HAND-5 |
| fingers inside the handle | fixed fist, or joints that turn until the TIP touches | HAND-5 |
| fingers go through the handle on the way | straight way to the grip, hand not open | HAND-7 |
| fingers go into the door when it lets go | leaf not passed on the way out | HAND-9 |
| thing sticks to an open hand | touch on one side only | HAND-6 |
| thing hops when it is taken or given | parent changed at different speeds, or saved frame of the wrong moment | HAND-9 |
| second hand beside the rifle | both hands animated | HAND-8, VIEW-7 |
| fork fingers, glove on a stand | bind pose as rest pose | HAND-11 |
| hand screwed on backwards, elbow through the ribs | hold chosen without the wrist | USE-3 |
| elbow jumps from one side to the other | best place searched anew each frame without a spring | USE-3 |
| door opens for a ghost | door and hand have two clocks | USE-2, USE-4 |
| person is pushed through by the door | body stands still while the leaf comes | USE-5, USE-6 |
| arms knotted at the wheel | hands never change their grip | USE-8 |
| finger through the button | cap and finger have two clocks | USE-10 |
| stares at the hand, or never looks | no plan for the eyes | USE-1, USE-9 |
| **First person** | | |
| arms tremble or lag by one frame | camera read before the body is animated | VIEW-1 |
| player feels sick | head movement in the camera | VIEW-2 |
| hand presses beside the button, flash beside the barrel | two fov | VIEW-6 |
| barrel in the wall | not scaled toward the camera | VIEW-6 |
| hole in the wrist or in the weapon | near plane | VIEW-6 |
| cut arm in the picture | shoulder too near, fov larger than tested | VIEW-5 |
| weapon glued to the glass | no lag, no bob | VIEW-7 |
| steps and weapon out of time | bob has its own clock | VIEW-7 |
| weapon jumps when the player stops | offset switched off instead of going with the speed | VIEW-7 |
| shot lands beside the sight | aiming place by eye | VIEW-8 |

### FIX-1 One cause at a time
DO: Change one thing, run the gate, compare the numbers. Keep a table: change, gate before, gate after.
If two changes did not repair it, the cause is somewhere else: print the positions of the frame in which the gate fails, and of 3 frames before and after it. Read the NUMBERS (WORK-11).
NEVER: try values until it looks better.
CHECK: the table of changes is in the report.
