# 04 Foot placement and inverse kinematics, as built in real games and tools

How this was read. PDFs (F1 to F6) were converted with pdftotext and read as raw text. Web pages and source files were read with WebFetch, which returns a reading of the page and not the raw page. Numbers from F7, F9, F21 and F22 were asked for a second time as exact quotes. Lines marked **[own arithmetic]** are calculations made for these notes, and lines marked **[own remark]** are conclusions drawn here. Neither is in any source.

## 1. Sources

| Id | Title | Author | Year | URL | Read |
|---|---|---|---|---|---|
| F1 | Footskate Cleanup for Motion Capture Editing (SCA 2002), plus the page of its library | Kovar, Schreiner, Gleicher | 2002 | https://research.cs.wisc.edu/graphics/Papers/Gleicher/Mocap/cleanup.pdf ; https://research.cs.wisc.edu/graphics/Gallery/FootskateSolver/footskate.html | full |
| F2 | Robust on-line adaptive footplant detection and enforcement for locomotion (Visual Computer 22) | Glardon, Boulic, Thalmann | 2006 | https://doi.org/10.1007/s00371-006-0376-9 (open copy at infoscience.epfl.ch) | nearly full |
| F3 | UnderPressure: Deep Learning for Foot Contact Detection, Ground Reaction Force Estimation and Footskate Cleanup | Mourot, Hoyet, Le Clerc, Hellier | 2022 | https://arxiv.org/pdf/2208.04598 | part: labels, threshold baseline, cleanup |
| F4 | FABRIK: a fast, iterative solver for the inverse kinematics problem (Graphical Models 73) | Aristidou, Lasenby | 2011 | https://perso.liris.cnrs.fr/alexandre.meyer/teaching/master_charanim/M2_3_video_IK_Procedurale/FABRIK.pdf | most |
| F5 | Extending FABRIK with model constraints (CAVW 27) | Aristidou, Chrysanthou, Lasenby | 2016 | https://joanllobera.github.io/teaching/animation-foundations/12.03.fabrikconstraints_article.pdf | part: reachability, straight chain, deadlock, human model |
| F6 | The Right Foot in the Wrong Place: Character Locomotion in Half-Life: Alyx (SIGGRAPH Talks) | van den Heuvel, Cunliffe, Parker (Valve) | 2021 | https://history.siggraph.org/wp-content/uploads/2022/06/2021-Talks-Heuvel_The-Right-Foot-in-the-Wrong-Place.pdf | full |
| F7 | Motion-Matching, `controller.cpp` (source code) | orangeduck | not noted | https://raw.githubusercontent.com/orangeduck/Motion-Matching/main/controller.cpp | the contact and IK parts |
| F8 | Code vs Data Driven Displacement | theorangeduck.com | not noted | https://theorangeduck.com/page/code-vs-data-driven-displacement | the foot parts |
| F9 | ozz-animation: foot IK sample page, `sample_foot_ik.cc`, `ik_two_bone_job.cc` | Guillaume Blanc | not noted | https://guillaumeblanc.github.io/ozz-animation/samples/foot_ik ; https://github.com/guillaumeblanc/ozz-animation | page and both files |
| F10 | Unreal Engine API: Foot Placement node (plant, pelvis, trace, interpolation settings, pelvis height mode) and an Epic answer in the forum about it | Epic Games | 5.6 to 5.9 | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/FootPlacementPlantSettings ; .../FFootPlacementPelvisSettings ; .../FFootPlacementTraceSettings ; .../EPelvisHeightMode ; https://forums.unrealengine.com/t/2698068 | full pages; they give no default values |
| F11 | IK Rig Solvers in Unreal Engine | Epic Games | 5.x | https://dev.epicgames.com/documentation/unreal-engine/ik-rig-solvers-in-unreal-engine | full |
| F12 | Fix Foot Sliding with IK Retargeter | Epic Games | 5.x | https://dev.epicgames.com/documentation/en-us/unreal-engine/fix-foot-sliding-with-ik-retargeter-in-unreal-engine | full |
| F13 | Animation in Lyra Sample Game | Epic Games | 5.x | https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-in-lyra-sample-game-in-unreal-engine | full |
| F14 | Distance Matching in Unreal Engine | Epic Games | 5.x | https://dev.epicgames.com/documentation/en-us/unreal-engine/distance-matching-in-unreal-engine | full |
| F15 | Inverse Kinematics Returns to Godot 4.6, and the class pages IterateIK3D, TwoBoneIK3D, CCDIK3D, FABRIK3D, JacobianIK3D | Godot project | 4.6 | https://godotengine.org/article/inverse-kinematics-returns-to-godot-4-6/ ; https://docs.godotengine.org/en/4.6/classes/class_iterateik3d.html | full |
| F16 | Final IK manual: CCD, FABRIK, Full Body Biped IK, Grounder, Leg IK, Limb IK, VRIK | RootMotion | not noted | http://www.root-motion.com/finalikdox/html/pages.html (pages 5, 6, 8, 9, 11, 12, 16) | seven pages |
| F17 | Two-bone IK | Little Polygon blog | not noted | https://blog.littlepolygon.com/posts/twobone/ | full |
| F18 | Analytic Two-Bone IK in 2D; Cyclic Coordinate Descent in 2D | Ryan Juckett | not noted | https://www.ryanjuckett.com/analytic-two-bone-ik-in-2d/ ; https://www.ryanjuckett.com/cyclic-coordinate-descent-in-2d/ | full |
| F19 | Unity Animation Rigging, `AnimationRuntimeUtils.cs` (source code) | Unity | not noted | https://raw.githubusercontent.com/needle-mirror/com.unity.animation.rigging/master/Runtime/Utils/AnimationRuntimeUtils.cs | both solvers |
| F20 | softIkSolver for Maya, `tcSoftIkSolverNew.cpp` (source code) | Toolchefs | not noted | https://github.com/Toolchefs/softIkSolver | the solve function |
| F21 | softIkNode for Maya, `softIkNode.cpp` (source code) | Paul Schweizer | not noted | https://github.com/PaulSchweizer/softIkNode | the calculation |
| F22 | rpg-test: `foot_planner.gd`, `ragdoll_rig.gd`, pull requests 2 and 9 (Godot) | degoldschmidt | 2026 | https://github.com/degoldschmidt/rpg-test/pull/9 | both files and both requests |
| F23 | concerto pull request 550, foot placement on stairs and uneven ground | GuilhermeGSousa | not noted | https://github.com/GuilhermeGSousa/concerto/pull/550 | full |
| F24 | Realtime animation tips: animation stepping stones | not noted | not noted | https://sites.google.com/view/realtime-animation-tips/tutorials/animation-stepping-stones | full |
| F25 | Most Inspiring Game Animation Tech Talks of 2016: a written account of the talks about For Honor (Clavet) and Paragon (Delayen) | JC Delannoy | 2017 | https://www.gamedeveloper.com/programming/most-inspiring-game-animation-tech-talks-of-2016 | the foot parts; second hand |
| F26 | Listening notes of the Paragon animation talk (Delayen, Arnett), in Chinese | corgi (cnblogs) | not noted | https://cnblogs.com/corgi/p/5405448.html | full; second hand, and the notes call themselves unverified |
| F27 | Motion Matching for Character Animation and Virtual Reality Avatars in Unity (thesis) | not noted | 2023 | https://ar5iv.labs.arxiv.org/html/2310.05215 | contact and foot lock sections |
| F28 | Procedural animation tutorial (gecko) | WeaverDev | not noted | https://www.weaverdev.io/projects/proc-anim-tutorial | full |
| F29 | Unreal forum threads: foot placement on stairs; moving platforms in the 5.5 sample | users and staff | not noted | https://forums.unrealengine.com/t/footplacement-doesnt-work-well-on-stairs/2675526 ; https://forums.unrealengine.com/t/2164503 | full |
| F30 | Foot IK Grounder for Godot 4 (product page); toshkent-simulator pull request 62 | dangalg; Firdavs5520 | not noted | https://dangalg.itch.io/foot-ik-grounder-godot ; https://github.com/Firdavs5520/toshkent-simulator/pull/62 | full |

Weight of the evidence. F1 to F6 are papers or a studio's own paper. F7, F9 and F19 are widely used code. F22, F23 and F30 are small projects: their constants work there and were measured only by their own tests. F25 and F26 retell talks that could not be read directly. F6 builds on the runevision thesis, which another agent covers.

## 2. Order of operations in one frame

Sources agree on the skeleton of this order; the details in brackets name the source.

```
1  sample and blend the animation; move the character
2  forward kinematics for toe, heel, knee, hip            [F7 recomputes only these bones]
3  update the contact state and the lock of each foot     [F7, F27]
4  probe the ground: character root, then each foot       [F9]
5  compute the ankle target of each foot
6  move the pelvis so that every target is reachable      [F9, F11, F22, F25]
7  solve each leg with two bones
8  forward kinematics again for the leg
9  turn the ankle: aim the toe at its locked point, or match the ground normal   [F7, F9]
10 bend the toe up so that its tip stays above the floor  [F1, F7]
11 final forward kinematics, then draw                    [F7]
```

- The pelvis or body must move before the limbs are solved, and a pole or twist correction goes last (F11).
- Forward kinematics must be refreshed between the steps. F7 does it after the leg solve and again after the ankle turn; skipping it would aim from old positions **[own remark]**.
- Twist goes before the IK and aligning the end bone goes after it (F15).
- Rays may run asynchronously for the foot position of the next frame, but then the result must be interpolated (F24). F23 states the cost of using last frame's hit: about 2 cm at a walk and 4 cm at a run.

## 3. Contact detection

**Thresholds on height and speed.** A foot is down when both its height and its speed are low (F2 describes it as the classical method, F25 says For Honor uses it at run time on the toe).

- One threshold does not fit all motions. A slow walk and a fast run need different speed limits, and heel and toe need different ones (F2).
- Too small a limit makes the plant too short and leaves some sliding. Too large a limit makes it too long and stretches the leg to its joint limit, which gives a jump. In between, noise can split one plant into several (F2).
- Even with the best possible two thresholds the F1 score is 0.909 against 0.947 for a trained network, and it collapses when the input already slides (F3). About 90 % of labels can be right with thresholds (F3).

**Adaptive height (F2).** Use only a height limit, computed for each gait cycle and joint, inside a window of the cycle where the contact is known to be:

```
h     = mean(height at window start, height at window end)
limit = lowest + delta * (h - lowest)        delta = 0.4
start = first frame from the window start going forward with height < limit
end   = first frame from the window end going backward with height < limit
```

It can never split a plant. Windows as a share of a 25 frame cycle that starts near the right heel strike (F2, table 1, divided by 25 here):

| Joint | Walk | Run |
|---|---|---|
| right ankle | 0.04 to 0.48 | 0.04 to 0.28 |
| right ball | 0.12 to 0.60 | 0.04 to 0.36 |
| left ankle | 0.52 to 1.04 | 0.48 to 0.76 |
| left ball | 0.60 to 1.16 | 0.52 to 0.88 |

So the ball lands after the ankle and leaves after it.

**Cleaning the labels.** Smooth before the threshold so that labels do not flicker, and drop contacts shorter than 0.1 s (F3). F27 runs a median filter of radius 6 frames over the flags.

**From a speed curve.** Take the speed of the ball of the foot, and put the limit slightly above the flat part of the curve; raise it if the foot still lets go too early (F12, example value 30; the unit is not stated there).

**In procedural animation** the planner already knows the phase, so nothing needs to be detected (F22). Known plant intervals are also why F1 beats a commercial tool that had to work without them.

**Two contact points per foot.** Heel and ball are locked separately (F1, F2, F3). A contact point belongs under the joint at ground level, not at the joint itself, because the ankle must be free to turn around the heel (F3).

## 4. Locking and unlocking

State machine used by F7 and F8, and in the same form by F27:

```
offset is an inertialized offset with a halflife (F7: 0.1 s)

each frame, for each toe:
    velocity = (animated - previous animated) / dt
    advance the offset toward (locked ? lockPoint with zero velocity : animated foot and its velocity)
    tooFar = locked and distance(lockPoint, animated foot) > unlockRadius        (F7: 0.2 m)
    if contact begins:
        locked = true
        lockPoint = the foot as it is drawn now, projected to the ground, plus foot height   (F7: 0.02 m)
        start a transition to the lock point
    else if (contact ends or tooFar) and locked:
        locked = false
        start a transition back to the animated foot
```

Rules:

- Lock the point where the foot is **drawn**, not where the clip has it; otherwise the foot jumps at touchdown (F7).
- Release on either of two conditions: the contact flag ends, or the distance grows too large (F7, F8, F27). Unreal adds an angle: it releases by distance (`UnplantRadius`) or by twist in degrees (`UnplantAngle`), and plants again only when both have fallen to a smaller share of those limits (`ReplantRadiusRatio`, `ReplantAngleRatio`), which is a hysteresis (F10).
- When a lock is out of range, let the foot slide. A foot far from its animated place breaks the pose and the outline, and a little sliding looks better (F8, F25 on For Honor).
- When a foot cannot hold its lock, let it roll first and slide only after that (F10, `MaxOffsetHorizontal`).
- After switching IK off and on, reset both contacts from the current pose, or old locks come back (F7).
- What the lock pins (F10): nothing, the ball as pivot, the ankle as pivot, or position and rotation.

**Blending into and out of a plant (F1, F2).** Use a cubic with zero slope at both ends:

```
a(t) = 2 t^3 - 3 t^2 + 1        a(0) = 1, a(1) = 0

before the plant:  E(t) = E0(t) + (1 - a((t - t1 + s) / s)) * (C - E0(t1))
during the plant:  E(t) = C
after the plant:   E(t) = E0(t) + a((t - t2) / s) * (C - E0(t2))
```

E0 is the original path of the foot, C the plant point, t1 and t2 the start and end, s the blend time. The blend before the plant needs the future position E0(t1). A procedural gait can compute it; a system that only reacts cannot. F1 uses windows of 5 to 10 frames at 30 frames per second (a sixth to a third of a second), and takes the plant point as the average of the foot over the next 10 frames, projected to the ground.

If the plan changes in the middle of the blend, start a new blend from the current corrected position over the time that is left (F2).

## 5. The path of the swinging foot

**Relative to the stride (F6, shipped in Half-Life: Alyx).** Define a footbase: a shadow of the foot that stays horizontal, with the lowest part of the foot always touching it. For each stride of a clip store, per frame, a progression (0 to 1 between the two footsteps) and an offset of position and rotation from the interpolated value.

```
foot(t) = lerp(previousStep, nextStep, progression(t)) + offset(t)       and the same for rotation
```

- The stationary footbase lets the foot roll on and off without sliding.
- Direction, length and height of the step can change and the character of the motion stays.
- When the stride is shortened, scale the vertical offset by the same factor, so that the lift matches the length.

**Predicting the landing (F6).**

```
tLand = time until the next contact in this animation
d     = distance the character travels until then
p     = position on its path after d, with the predicted body yaw
land  = p + the foot offset stored for the end of the stride; the height comes from a ray
```

**Predicting the landing without clips (F22).**

```
turn = clamp(turnRate * tRemaining * 0.5, -0.45, 0.45)            rad
body = root + 0.5 * (v + rotate(v, turn)) * tRemaining
land = body + rotate(v, turn) * stanceTime * ahead + side * halfWidth
ahead     = 0.45 walk, 0.40 run, up to 0.62 while braking
halfWidth = 0.10 m standing or walking, 0.08 m running
toe-out   = 0.08 rad
```

`ahead` near one half puts the hip over the foot in the middle of stance.

**Shape without clips (F22).** Five equally spaced keys through a Catmull-Rom curve, u from 0 to 1 over the swing:

| | u = 0 | 0.25 | 0.5 | 0.75 | 1 |
|---|---|---|---|---|---|
| walk, forward | 0 | 0.20 | 0.50 | 0.82 | 1 |
| walk, up | 0 | 0.75 | 1 | 0.60 | 0 |
| run, forward | 0 | 0.10 | 0.42 | 0.85 | 1 |
| run, up | 0 | 0.85 | 1 | 0.62 | 0 |

- Interpolate the horizontal part **relative to the body**, from the lift-off offset to the landing offset, not in the world.
- Height: smoothstep from the old to the new ground height, plus the lift, plus `0.5 * sin(pi u) * max(rise, 0)` when stepping up.
- Lift: walk `0.08 + 0.02 v` m, run 0.20 m, sprint 0.42 m, times 0.6 when crouched (v in m/s).
- Yaw turns between u = 0.1 and 0.8, so it is settled before contact.
- Steps per second: walk `max(1.45 + 0.35 v, v / 0.72)`, run `2.6 + 0.12 v`.
- Share of the cycle on the ground: walk 0.53 to 0.62, run 0.20 to 0.48.
- Walk becomes run above 2.2 m/s and goes back below 1.9 m/s, so that the gait does not flicker.
- Measured slip of the standing foot: from 1.54 m/s with sine-driven legs to 0.000 m/s at 1.5 m/s; 0.022 m/s at 3.4 m/s; 0.028 m/s at 7.5 m/s.

**A simple step for creatures (F28).** Step when the foot is farther than a chosen distance from its home. Overshoot past home by a fraction of that distance. The path is a quadratic Bezier curve whose middle point is raised by half the step length, with cubic ease in and out. Diagonal legs move as pairs, and a pair must finish before the other starts. Limit: when the body is too fast, one pair keeps the turn for itself.

**Obstacles on the way.** A foot that only reacts drags. Look ahead along its velocity (F16, `prediction`), or sweep a shape along the path of the foot and keep the foot above the convex hull of what was hit (F24 on Assassin's Creed). For moving obstacles a plain ray straight down works better (F24).

## 6. Foot roll and toe bend

**Roll (F22).** st runs from 0 to 1 over stance; positive is toe up:

```
strike  =  lerp(0.22, -0.05, run) * (1 - smoothstep(0, 0.18, st))               rad
heelOff = -lerp(0.50,  0.75, run) * smoothstep(lerp(0.55, 0.40, run), 1, st)    rad
pitch   = (strike + heelOff) * moving
pivot   = heel contact point if pitch > 0, else toe contact point
foot    = rotate around the pivot, which stays fixed on the ground
```

A walk lands on the heel (about 13 degrees **[own arithmetic]**), is flat by 18 % of stance, and lifts the heel from 55 %. A run lands almost flat, slightly toe first, and lifts the heel from 40 %.

- Rotating around the ankle instead of the contact point makes the contact slide or sink. F1, F3 and F22 all put the pivot at the contact.
- With heel and ball both planted the foot has one freedom left, the turn around the line from heel to ball. With only one planted, keep the animated rotation, move the ankle so that the planted point is right, and fade the rotation correction from the neighbouring flat phase with the cubic of section 4 (F1).
- After that, if the free end is below the floor, apply the smallest rotation around the planted end that lifts it out (F1).

**Toe (F1, F7).** Apply the smallest upward toe rotation that puts the tip above the floor. F7: tip = toe + 0.15 m along the toe; clamp its height to at least 0.02 m; aim the toe bone at the clamped tip.

**Heel lift as a way to gain reach.** Before lowering the hips, let the heel rise; Unreal has a weight for which of the two is preferred (`HeelLiftRatio`, F10).

## 7. Ankle target on a slope

Raising the ankle straight up by the foot height is wrong on a slope (F9). With A the ray start above the ankle, I the hit, n the unit normal and h the height of the ankle above the sole:

```
AB = dot(A - I, n)
B  = A - n * AB
H  = I + (B - I) * (h / AB)
target = H + n * h
```

Then aim the ankle: up toward `target + n`, forward kept near the animated direction (F9).

**Two rays, ankle and toe (F23).**

```
pitch  = clamp(atan2(toeGround - ankleGround, distance), -max, max)
roll   = from the ankle normal, clamped
offset = max(ankleGround, toeGround - rise)     rise = how much the limited tilt lifts the toe
only the ankle hits: tilt from its normal;  only the toe hits: offset without tilt;  none: no offset
```

Bug fixed there: `rise` was computed with the unlimited pitch, which left the toe under the ground. Compute it after the clamp.

Limits seen: tilt 30 degrees (F23), about 29 degrees (F30). Ray from 0.5 m above to 0.5 m below (F23), or from 0.6 m above to 0.5 m below (F22). Hits whose normal has an up part of 0.6 or less are ignored (F22), which is steeper than about 53 degrees **[own arithmetic]**.

## 8. Pelvis height

**Lowest foot (F9, F23).** Move the pelvis by the largest downward distance between an animated ankle and its target, then let the IK bend the other leg.

```
pelvis = clamp(min(0, lowest foot offset), -maxDrop, 0)      maxDrop = 0.40 m (F23), 0.38 m (F30), 0.35 m (F22)
```

**Only as much as the reach demands (F22).** For each foot:

```
reach = 0.985 * (thigh + shin)
h     = horizontal distance from hip to ankle target
drop  = max(0, hip.y - ankle.y - sqrt(reach^2 - h^2)) * weight
pelvis -= min(max over the feet of drop, 0.35 m)
```

**[own remark]** This also covers a long stride on flat ground, which the first form does not see.

**Smallest move of the root (F1).** Each planted ankle allows the hip to be inside a sphere with the radius of the full leg. Project the root to the sphere, or to the intersection of the two spheres. Then average the result over neighbouring frames, because the projection jumps when a constraint switches on or off. Even a small jump of the root is distracting, since it moves the whole body.

**Which feet count (F10).** All legs: good on flat or gently sloped ground. Only planted feet: the pelvis follows the leg that carries the weight. Uphill: the front foot, as long as it is planted.

**Smoothing.**
- Springs on the pelvis (F10, F23, F25). Halflives in F23: pelvis 0.10 s, foot offset 0.05 s, foot rotation 0.05 s, whole effect 0.20 s. The pelvis is slower than the feet.
- Set springs to their target in the first frame (F23).
- When the capsule itself moves up or down, compensate in the pelvis spring, or it counts the movement twice (F10, `ActorMovementCompensationMode`).
- Limit how far the pelvis may leave the animated pose (F10 `MaxOffset`).
- Limit the horizontal foot distance that is allowed to lower the hips, or locked feet drag the hips down (F10).

## 9. Slopes, stairs, ledges, moving ground

**Slopes.** Paragon rotates the animated foot positions by the ground normal under the character and then solves the legs; the hips go down, smoothed by springs, because a leg can shorten but not lengthen (F25). Some floating on slopes was accepted (F26). Valve slows the root motion on steep slopes, which with the stride system causes no sliding (F6). IK of the legs alone does not give the posture that people take on hills and stairs; blend poses made for slope angles as well (F24).

**Stairs.**
- The body follows a hidden ramp over the edges of the steps. The rays of the feet see the real steps (F22, F29).
- With only real steps, the capsule jumps and the foot node pulls the whole body down (F29). Lower stiffness and more damping of the springs hid the drop for one user (F29).
- Never let the ray hit the character's own collider (F16, F30).
- A foot can stand half over an edge when the stride does not fit the step depth. A system that moves feet only vertically cannot repair this (F30). Choosing the landing point could **[own remark]**.
- Running down a flight may count as airborne for a moment and fade the IK out (F23, open).
- A ray that starts inside a collider can report a hit at its start and lift the foot by the full step height (F23, open).

**Ledges.** When the ray of a foot finds nothing, cast a larger shape, pull the foot to what it hits, and move the pelvis toward the middle between the feet (F24 on Horizon Zero Dawn).

**Moving ground.** Lock from the movement that the animation itself causes, not from world position; Unreal offers this for moving platforms, at the price of ignoring slopes (`ReconstructWorldPlantFromVelocity`, F10). Observed without it: the character floats when the platform sinks, sinks when it rises, and drags when it moves sideways (F29). No source read here gives a full method; see "Not found".

**In the air.** Fade the IK out: weight falls by 10 per second and rises by 6 per second (F22). IK is partly on in a slide and off in a roll (F22).

## 10. Stride and orientation

- **Stride (F25, F26).** Do not change the playback rate alone. Multiply the distance of each foot from the root along the movement by `wantedSpeed / clipSpeed`, then solve the legs. Paragon used up to 60 % by stride and another 15 % by playback rate.
- **Hips.** Longer strides put the target out of reach, so the hips go down with a spring (F25).
- **Slower without sliding.** Scale root motion and stride together, and the lift with them (F6).
- **Orientation (F13).** Turn the legs to the movement direction and turn the upper body back. Used where clips exist for four directions but movement is free. The farther the direction is from the clip, the worse it looks; Valve picks another clip instead of forcing it (F6).
- **When to change (F6).** Pick a new clip only while a foot is on the ground, or the character seems to change direction in mid-air.

## 11. Turning in place

- **Root offset (F13).** While idle, turn the root bone against the rotation of the actor, so that the feet stay. The upper body takes the difference by aiming. A turn clip starts depending on angle and waiting time, and its own rotation is taken off the offset. While starting to move, hold the offset; when moving, blend it to zero.
- **Pivot on the toe (F22).** Begin when the foot is more than 0.5 rad off, end below 0.15 rad, turn at up to 8 rad/s around the toe contact point, which stays still.
- **Corrective steps (F22).** While standing, step again until each foot is within 0.14 m of its home and 0.45 rad of the facing direction.
- **Forced step (F22).** Step at once when a planted foot is more than 0.5 m (walk) or 0.6 m (run) from its hip horizontally, is twisted by more than 1.0 rad, or has crossed the middle line by 0.03 m. The worse foot goes first.
- **Relaxing (F16).** Turn a standing foot slowly once the ideal rotation is past a small angle.
- **Faster turns, faster steps.** Up to 60 % higher cadence at 6 rad/s (F22).

## 12. Stopping and starting on the right foot

- **Match by distance, not by time (F14, F25, F26).** Predict where the character will stop and place a marker there. The clip stores its remaining distance per frame. Each frame, show the pose whose distance equals the real one. Starts use a marker at the starting point, and pivots use the point of zero speed, first as distance to it and then as distance from it.
- **End exactly (F6).** Scale the root motion of the run-to-stop clip so that it ends at the end of the path, with the feet planned to the same scale.
- **Search by distance (F6).** Samples of the future path at fixed distances work better than at fixed times when accelerations differ between clips. Reject clips that would not reach the end of the path.
- **Sync marks (F26).** Mark where the feet pass each other and which foot carries, and start a transition where the foot is closest.
- **Without clips (F22).** While braking, land farther forward (0.62 of the stance travel instead of 0.45), then make corrective steps until the stance is settled.
- **Curve details (F14).** 30 samples per second is enough for most cases. For pivots raise the limit under which the clip counts as stopped, since the character may never reach zero speed.

## 13. Two-bone IK

```
l1, l2 = thigh, shin
d      = clamp(|target - hip|, |l1 - l2|, l1 + l2 - margin)
cos(hip angle)  = (d^2 + l1^2 - l2^2) / (2 d l1)          clamp to -1 .. 1
cos(knee angle) = (l1^2 + l2^2 - d^2) / (2 l1 l2)         clamp to -1 .. 1
knee = hip + l1 * cos(hip angle) * toTarget + l1 * sin(hip angle) * pole
```

`pole` is the bend direction made perpendicular to `toTarget` (F9, F17, F18).

- Reachable distances lie between `|l1 - l2|` and `l1 + l2` (F9, F18). Clamp the cosine, and report whether the target was reached.
- Near-zero distance or bone length: skip the angle (F17 sets the cosine to 0; F18 keeps the last angle and tests against 0.0001).
- The margin keeps the leg from being straight, where the bend plane is undefined: 0.015 m (F7), 1 cm (F17), clamp to 0.999 of the length in the solver after the pelvis has aimed at 0.985 (F22).
- The mid joint is a hinge: change only its angle on its own axis (F1, F9). Pass the sign of the starting angle, so that a leg that is bent the wrong way is corrected and not kept (F9).
- Keep the animated rotation of the foot after the solve; the tip rotation is set back at the end (F16, F19).
- Mixing local and model space is a common error (F17, F23: a tilt used as if it were an absolute rotation).

## 14. Knee pop near full extension

**Why (F1).** With leg length l and knee angle q (180 degrees is straight), `dl/dq = l1 l2 sin(q) / l`, which goes to zero as the leg gets straight. A small change in distance then needs a large change in angle.

**[own arithmetic]**, equal bones, extending the leg by 1 % of its length:

| Leg length, share of maximum | Knee angle | Change of the knee |
|---|---|---|
| 0.80 | 106 deg | 1.9 deg |
| 0.90 | 128 deg | 2.7 deg |
| 0.95 | 144 deg | 3.9 deg |
| 0.98 | 157 deg | 6.7 deg |
| 0.99 | 164 deg | 16.2 deg |

**Fix A: soften the distance.** L is the chain length, s the soft distance, a = L - s, x the real distance. For x > a:

```
exponential (F20):    x' = a + s * (1 - exp(-(x - a) / s))
rational (F9, ozz):   x' = a + s * (1 - (3 / ((x - a)/s + 3))^4)
```

Both never reach L. In ozz `soften` is a ratio, a = L * soften, and 1 means off.

**[own arithmetic]** The exponential form starts with slope 1 and so joins without a kink. The rational form starts with slope 4/3, although the comment in its code asks for 1, so it has a slight kink. **[own remark]** Prefer the exponential.

**Do not copy F21.** It computes `x' = a + 1 - exp(-(x - a)/s)` without the factor s. That is right only when s = 1 in the units used; in metres with s = 0.05 the leg would be asked to grow by up to 1 m.

The price: the foot stops short of its target. F16 therefore stretches the leg slightly before full length, along a smoothed curve. F20 can multiply the bone lengths by `1 + (x / x' - 1) * stretch`.

**Fix B: damp the knee and stretch the bones (F1).** Let the knee follow its change fully below r = 2.8 rad (about 160 degrees), and fade the change to zero at 180 degrees with the cubic of section 4. Cover the remaining distance by scaling thigh and shin by `needed / actual`. Largest stretch seen: 2.6 % of the leg.

**[own arithmetic]** With equal bones 160 degrees is a leg length of 0.985 of the maximum, which is exactly the reach that F22 uses for the pelvis. Two unrelated sources agree: keep planted legs under about 98.5 %.

**Fix C: lower the pelvis** so that the case does not occur (section 8). **[own remark]** This one keeps both the foot and the bone lengths exact.

## 15. Knee direction

- Take the bend plane from the animated knee (F7, F9, F17, F19, F23, F30). It keeps the look of the clip.
- If the pose has a straight leg, that plane does not exist. Fallbacks in order (F19): cross of the animated bones; hint; target direction with the lower bone; a fixed axis. Test squared length below 1e-8. A hint counts only when the knee is off the hip-ankle line by a minimum: squared, 0.001 of the squared reach.
- The pole must not be parallel to the line from hip to target (F9 does not guard it, F15 warns).
- For a procedural leg (F22): `pole = normalize(bodyForward + footForward without its height, or bodyForward alone if that is short) + 0.12 * outward`. It never points backward, and a turned foot cannot twist the knee.
- How much the knee follows the foot is a choice between pelvis (0) and foot (1) (F16, `bendToTargetWeight`).
- Turning the foot target also turns the bend plane in some solvers, which makes knees swing; set the rotation weight to zero, turn the foot after the solve, or use a bend goal (F16).
- A limb can roll over when the target is near 180 degrees from its animated direction (F16). Use a bend goal.
- A pole target must move with the body. Parent it to the root of the chain, not to the world (F28).
- Rigs with straight or backward calves need a small bend in the rest pose (F16).
- In solvers for the full body, set preferred angles. Epic's example: thigh 0, 0, -45 and calf 0, 0, 45 degrees (F12).

## 16. Which solver, and when it fails

| Solver | Use | Fails when | Fix |
|---|---|---|---|
| Two-bone | legs and arms. One step, always the same result (F15) | straight leg, pole parallel to the target, target out of reach | sections 13 to 15 |
| CCD | chains with joint limits (F15, F16). Bone lengths are not needed | over-bends the bones near the target, long chains curl (F4, F16); flips and oscillates when the target is close to the root (F15); sticks in local minima, for example when the last bone already points at the target (F18); needs many iterations to extend fully (F16) | lower weights toward the tip (F16), limit the angle per iteration (F15: 2 deg, 4 iterations, stop at 0.001), not for a leg |
| FABRIK | long chains without limits: spine, tail, rope; more than one end (F4, F15) | straight chain with the target on its line: no sideways bend is ever found (F5); joint limits lead to deadlock (F5); zig-zag near the root (F15) | bend the chain by 2 deg in the first backward pass (F5); on deadlock, bend by 2 to 5 deg away from the target while the distance stops shrinking (F5) |
| Jacobian | smooth motion of all joints together (F15) | slow, singular with an inverse (F4) | transpose or damped form (F4) |
| Full body | hands and feet pull the body together (F11, F16) | twitches on large characters (F11); pelvis turns too much (F11); wrong knees; cost | more mass and iterations; rotation stiffness on the pelvis; preferred angles; limit the root to the mean of the goals (F11) |

FABRIK, one iteration (F4). If the target is farther than the sum of the lengths, place all joints on the line to it and stop.

```
forward:   p[n] = target;  for i = n-1 .. 1:  p[i]   = p[i+1] + dir(p[i+1] to p[i]) * len[i]
backward:  p[1] = root;    for i = 1 .. n-1:  p[i+1] = p[i]   + dir(p[i] to p[i+1]) * len[i]
stop when the end is close enough, when it no longer moves, or after a fixed number of iterations
```

- Also unreachable: one bone longer than all the others together, with the target too close (F5).
- FABRIK gives positions. Twist must be set separately; Godot keeps it from the pose before (F15).
- Apply joint limits inside each iteration, not at the end (F4).
- **Same result or smooth result (F15).** An iterative solver that starts from its last result moves smoothly, but the result depends on the past. One that starts from the pose each frame repeats exactly, but may turn fast, or not reach the target with few iterations. Two-bone IK has no such choice to make.
- Measured in F4 on a chain of ten joints: about 15 iterations against 26 for CCD.

## 17. Failure modes and fixes

| What is seen | Cause | Fix | Source |
|---|---|---|---|
| Planted foot slides | leg angles driven by sine waves, or body speed and stride disagree | plan plant points in the world and solve the leg to them; warp the stride | F22, F25 |
| Foot slides after blending | blended clips do not keep contacts | lock on contact, blend in and out | F3, F8 |
| Foot stuck, leg stretched behind | contact label too long, no release distance | release by distance and angle; force a step | F2, F7, F10, F22 |
| Lock switches on and off | one threshold | plant again only at a smaller limit; drop contacts under 0.1 s; smooth the flag | F3, F10, F27 |
| Foot jumps at touchdown | lock point taken from the clip | lock the drawn position; blend before the contact | F2, F7 |
| Foot jumps at release | correction dropped at once | blend out with zero slope, or inertialize | F1, F7 |
| Knee snaps straight | leg near full length | reach under 98.5 %, soft distance, lower pelvis | F1, F9, F20, F22 |
| Knee flips or swings | bend plane undefined or tied to the foot | fallback axis; forward pole from the body | F16, F19, F22 |
| Body hops | pelvis solution jumps when a foot locks or releases | smooth the pelvis; count only planted feet | F1, F10 |
| Body sinks on stairs | capsule steps, pelvis follows a foot that hangs | ramp for the body, real steps for the feet; limit the drop | F10, F22, F29 |
| One foot floats on a slope | pelvis stays, or is pushed up by the capsule | lower the pelvis to the lowest foot | F9, F24 |
| Heel or toe in the slope | vertical ankle offset | target formula of section 7 | F9 |
| Toe through the floor | toe not solved | bend the toe up by the least amount; recompute after clamping the tilt | F1, F7, F23 |
| Contact point moves while the foot rolls | rotated around the ankle | rotate around heel or ball | F3, F22 |
| Foot drags over a step edge | IK reacts under the foot only | predict the landing, clear the hull of the path | F16, F24 |
| Swinging foot tilts with the ground | alignment also active in swing | fade the tilt in swing, keep the animated ankle | F10, F30 |
| Feet float, sink or drag on a platform | lock in world space | lock relative to the ground's movement | F10, F29 |
| Sliding while turning in place | body yaw turns the feet | root offset, toe pivot, corrective steps | F13, F22 |
| Walk and run flicker | one speed limit | two limits, 1.9 and 2.2 m/s | F22 |
| Turn in mid-air | clip changed without contact | change only with a foot down | F6 |
| Steps too high at low speed | lift not scaled with the stride | scale both | F6 |
| Chain does not bend | straight chain, target on its line | disturb by 2 deg | F5 |
| Old lock returns | state kept while IK was off | reset on enabling | F7 |

Checks that sources used: slip speed of the standing foot in m/s (F3, F22); height of the ball over time against the floor (F1); largest penetration, with a limit of 1 cm and 4 mm measured (F30); the same test with IK switched off must fail (F22, F30).

## 18. Where the sources disagree

1. **Lock hard or let it slide.** F1, F2 and F6 want exact plants. F8 advises trying everything else before foot locking, and F25 (For Honor) prefers sliding to a broken pose. **[own remark]** Both fit in one rule: exact while within reach, slide beyond it.
2. **Bone stretch.** F1 and F16 allow it, up to 2.6 % in F1. F2 rejects it for rigid bodies. F9, F17 and F22 clamp and keep the lengths.
3. **Pelvis upward.** F23 and F25 only lower it. F16 has a weight for lifting it, meant for stepping up while crouched.
4. **Pelvis source.** Lowest foot (F9, F23), only planted feet (one mode of F10), or only what the reach demands (F22).
5. **Foot tilt in swing.** F9 always aligns. F30 fades it out. Epic removed its own speed-based fade, says keeping the animated ankle angle would be better, and a user reported good results after restoring the fade (F10).
6. **Contact by speed.** F12 and F25 rely on speed. F2 dropped it as impossible to tune. F3 shows that both thresholds fail on motion that already slides.
7. **FABRIK with joint limits.** F4 says that limits do not harm convergence. F5, by the same first author, describes the deadlock. F16 reports less stability with every limit.
8. **FABRIK or CCD.** F4 calls CCD unnatural. F15 and F16 find CCD steadier when joints have limits.
9. **Soft curve.** Exponential (F20), rational (F9), and one version with a missing factor (F21).
10. **Slope method.** Rotate all foot targets by the one normal under the body (F25), or probe under each foot (F9, F16, F23).

## 19. Not found or not readable

- "Fitting the World: A Biomechanical Approach to Foot IK" (Ubisoft, GDC 2016): only the abstract. It confirms the change from reacting to predicting, without method or numbers. F24 retells one part.
- "IK Rig" (Bereznyak, GDC 2016), the DOOM talk (GDC 2017) and Tom Forsyth's "How To Walk": no readable slides. **No GDC slide deck was read directly**; the talks about For Honor and Paragon come from F25 and F26.
- Andy Nicholas's original soft IK article: its addresses no longer lead to it. The formula comes from code that names him as the origin (F20) or follows him (F21).
- Epic's page on full-body IK in Control Rig loaded empty; F11 covers the same solver in IK Rig.
- Sumo Digital on predictive IK for a spider robot, and Epic's article on adapting Lyra: refused by the site (403).
- Default values of Unreal's Foot Placement node: not in the public pages.
- A complete method for feet on moving or rotating platforms: only the Unreal option and forum reports.
- A numeric unlock radius from a shipped game: only F7 gives one, 0.2 m, in a demonstration.
- Typical soft distances for legs: no source gives one.
- Foot placement for animals beyond the grounder options and the simple step of F28.
