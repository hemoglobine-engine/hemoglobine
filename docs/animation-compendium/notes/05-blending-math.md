# 05 — Transitions, blending, curves, rotation math, timing

Collected 2026-12-25. Everything is paraphrased. Each fact carries the id of its source.

How each source was read:

- **TEXT** = the document text was extracted and read directly.
- **DIGEST** = the page was opened with WebFetch, which returns a small model's detailed answer about the page and not the raw page. Numbers from a DIGEST source are one step removed. Check them on the page before treating them as exact.
- **[calc]** = arithmetic done for these notes from formulas in the sources. It is not a claim of any source.

Formulas checked numerically for these notes: B13 quintic, B6 spring integral, B6 cubic feature, B10 cubic weights. All were consistent.

## 1. Sources

| Id | Title | Author | Year | URL | Read |
|---|---|---|---|---|---|
| B1 | Cubic Interpolation of Quaternions | theorangeduck (Daniel Holden; name not printed on the page) | 2023 | https://theorangeduck.com/page/cubic-interpolation-quaternions | full, DIGEST |
| B2 | Fix Your Timestep! | Glenn Fiedler | 2004 | https://gafferongames.com/post/fix_your_timestep/ | full, DIGEST |
| B3 | Understanding Slerp, Then Not Using It | Jonathan Blow | 2004 | https://number-none.com/product/Understanding%20Slerp,%20Then%20Not%20Using%20It/ | full, DIGEST |
| B4 | Animation Sync Groups (Unreal Engine docs) | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-sync-groups-in-unreal-engine | full, DIGEST |
| B5 | Motion Matching in O3DE | Benjamin Jillich | 2022 | https://docs.o3de.org/blog/posts/blog-motionmatching/ | full, DIGEST |
| B6 | Inertialization Transition Cost | theorangeduck | 2022 | https://theorangeduck.com/page/inertialization-transition-cost | full, DIGEST |
| B7 | Code vs Data Driven Displacement | theorangeduck | 2021 | https://theorangeduck.com/page/code-vs-data-driven-displacement | full, DIGEST |
| B8 | Quaternion Weighted Average | theorangeduck | 2023 | https://theorangeduck.com/page/quaternion-weighted-average | full, DIGEST |
| B9 | Exponential Map, Angle Axis, and Angular Velocity | theorangeduck | 2021 | https://theorangeduck.com/page/exponential-map-angle-axis-angular-velocity | full, DIGEST |
| B10 | Propagating Velocities through Animation Systems | theorangeduck | 2023 | https://theorangeduck.com/page/propagating-velocities-through-animation-systems | full, DIGEST |
| B11 | Half Pound Filter for Real-Time Animation Blending | Riccardo Lasagno (Sumo Digital) | 2026 | https://arxiv.org/html/2602.21702 | full, DIGEST |
| B12 | Frame Rate Independent Damping using Lerp | Rory Driscoll | 2016 | https://www.rorydriscoll.com/2016/03/07/frame-rate-independent-damping-using-lerp/ | full, DIGEST |
| B13 | Inertialization: High-Performance Animation Transitions in Gears of War (GDC slides) | David Bollo | 2018 | https://cdn.gearsofwar.com/thecoalition/publications/GDC%202018%20-%20Inertialization%20-%20High%20Performance%20Animation%20Transitions%20in%20Gears%20of%20War.pdf | full slide text, TEXT; graphs and speech not seen |
| B14 | Practical Parameterization of Rotations Using the Exponential Map | F. Sebastian Grassia | 1998 | https://www.cs.cmu.edu/~spiff/moedit99/expmap.pdf | full, TEXT |
| B15 | Common Mistakes in Game Animation | JC Delannoy | 2016 | https://www.gamedeveloper.com/programming/common-mistakes-in-game-animation | full, DIGEST |
| B16 | Flexible Automatic Motion Blending with Registration Curves | Kovar, Gleicher | 2003 | https://graphics.cs.wisc.edu/Papers/2003/KG03/regCurves.pdf | main text, TEXT; appendices not read |
| B17 | Computing the Duration of Motion Transitions: An Empirical Approach | Wang, Bodenheimer | 2004 | https://eecs.vuse.vanderbilt.edu/People/bobbyb/pubs/sca2004wb.pdf | main text, TEXT |
| B18 | The Effects of Noise on the Perception of Animated Human Running | Bodenheimer, Shleyfman, Hodgins | 1999 (from the file name) | https://eecs.vuse.vanderbilt.edu/People/bobbyb/pubs/variability99.pdf | nearly full, TEXT |
| B19 | Write-up of Simon Clavet's GDC 2016 talk on motion matching in For Honor | Game Anim site | 2016 | https://www.gameanim.com/2016/05/03/motion-matching-ubisofts-honor/ | full, DIGEST; second-hand notes of the talk, not the slides |
| B20 | Motion Matching for Unity: Guide for Animation Authoring | tool documentation (author not noted) | n/a | https://motion-matching-for-unity.readthedocs.io/en/latest/Motion%20Matching%20-%20Guide%20for%20Animation%20Authoring.pdf | nearly full, TEXT |
| B21 | Pose Warping (Unreal Engine docs) | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine | full, DIGEST |
| B22 | ozz-animation sample: blend | Guillaume Blanc | n/a | https://guillaumeblanc.github.io/ozz-animation/samples/blend/ | full, DIGEST |
| B23 | ozz-animation sample: additive | Guillaume Blanc | n/a | https://guillaumeblanc.github.io/ozz-animation/samples/additive/ | full, DIGEST |
| B24 | Compressing looping animation clips | Nicholas Frechette | 2022 | https://nfrechette.github.io/2022/04/03/anim_compression_looping/ | full, DIGEST |
| B25 | fBM article | Inigo Quilez | n/a | https://iquilezles.org/articles/fbm/ | full, DIGEST |
| B26 | Smoothstep variants article | Inigo Quilez | n/a | https://iquilezles.org/articles/smoothsteps/ | full, DIGEST |
| B27 | Aim Offset (Unreal Engine docs) | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/aim-offset-in-unreal-engine | full, DIGEST |
| B28 | Distance Matching (Unreal Engine docs) | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/distance-matching-in-unreal-engine | full, DIGEST |
| B29 | Blend Spaces (Unreal Engine docs) | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/blend-spaces-in-unreal-engine | full, DIGEST |
| B30 | Root Motion (Unity 6 manual) | Unity | current | https://docs.unity.com/en-us/engine/6000.0/manual/animation-section/animation-mecanim/avatar-creationand-setup/root-motion | full, DIGEST |
| B31 | Blend Trees (Unity 6 manual) | Unity | current | https://docs.unity.com/en-us/engine/6000.0/manual/animation-section/animation-mecanim/animation-animator-controller/animation-state-machines/animation-blend-trees/class-blend-tree | full, DIGEST |

Total: 31 opened. 6 were read as text and 25 as digest.

## 2. Phase-synchronized blending of cycles

**Rule.** Blend cycles by matching phase, never by matching clock time.

- Without time alignment, a walk-to-jog blend mixes poses that are out of phase. The character floats with nearly straight legs. A slow and a fast punch blended the same way make the arm wobble (B16).
- The same event must fall at the same normalized time in every input. Example: left contact at 0.0 and right contact at 0.5. Clip lengths may then differ freely (B31).
- Playback speeds of walk, jog and run are changed so that their durations match. This keeps the footsteps together (B22).
- All synchronized inputs must begin and end with the same foot planted (B4).

Pseudocode, built from B16, B22 and B31:

```
# one shared phase, not one clock per gait
phase = fract(phase + rate * dt)
for each gait i:
    pose[i] = sample(gait[i], phase)      # contacts at the same phase in all gaits
out = weighted_blend(pose, w)             # weights sum to 1
```

**How fast the shared phase runs. Sources disagree.**

- B16: every input votes with its own natural rate: `du/dt = sum_i w_i * du/dS_i`. For simple cycles of duration `D_i`, this becomes `rate = sum_i w_i / D_i` [calc]. The rate is a weighted mean of frequencies and changes smoothly with the weights.
- B4: one leader sets the length and the others follow. By default the leader is the input with the highest weight, so leadership can switch in the middle of a blend. Very different lengths then give a visible jump in play rate.
- For code that owns all gaits, the B16 form avoids the leader switch.

**Sync markers (B4).**

- Named markers are aligned by relative position between markers, not by clip length.
- They suit different step counts, different stride lengths, and starts and stops that do not loop.
- Only markers that exist in every member of the group are used. A marker missing in one member is ignored in all of them.
- With no common markers, the system falls back to matching length.
- Starts and stops should be the leader.
- Events of followers are suppressed. Otherwise footstep events could fire twice.

**Contacts under blending (B16).**

- Match contacts of the same kind between inputs, for example left heel with left heel. A match needs exactly one contact from each input, and their intervals must overlap or connect in phase.
- Blend the start and the end of the interval: `start = sum w_i*start_i`, `end = sum w_i*end_i`. The foot is planted while the phase lies inside.
- If one input has no matching contact, drop that contact. Example: standing on one leg blended with standing on two legs gives one planted foot.
- Failure: copying the contacts of the input with the highest weight. When weights are almost equal, a small change of weight flips the contacts. This is acceptable for one-way transitions and bad for continuous blending.

**Blending the path of the root (B16).**

- Failure: averaging world positions of roots. A left curve blended with a right curve makes the path collapse. The body can flip when the headings differ by more than 180 degrees.
- Fix: align inputs in a common ground frame (rotation about the vertical axis plus a shift in the floor plane). Blend the root *change* per step, then accumulate it.

**Finding correspondences automatically (B16).**

- Distance between two frames: compare point clouds of the joints over a window of 5 frames, after the best floor-plane alignment. The window brings in velocity and acceleration.
- Limit the time warp to at most 2 or 3 consecutive steps in one direction. A steeper warp means that the inputs do not really correspond.
- It fails when poses that match in meaning look different, such as reaching high and reaching low. Use hand-placed markers there.

**Is time warping needed? Sources disagree.** B16 treats it as essential. In the B17 study, 55.7% preferred plain blends of ideal length over a simple warped version, which was not significant. B17 suggests that its inputs differed too little in timing and that its warp was simpler. Reading for the rulebook: phase matching is needed for walk with run, and matters less for walk with walk.

## 3. Blend spaces

- Default interpolation is by triangulation of the samples. Thin triangles are flagged as a problem: move the samples (B29).
- For a symmetrical layout, orient the triangles tangentially or radially. One fixed diagonal direction gives an asymmetrical result (B29).
- Smooth the *inputs* over time. The speed axis is the one that should scale play rate (B29).
- Weight Speed limits how fast one sample's weight may change. Example: 2.0 per second means 0 to 1 in 0.5 s. Do not combine it with input smoothing (B29).
- A spring damper with damping ratio below 1 overshoots its input (B29).
- An axis that wraps, such as direction from -180 to 180, pops unless both ends hold similar poses (B29).
- Gears of War 4 filtered the inputs of its locomotion blend spaces. When the filtered value drifted too far from the real one, it snapped to the real value and inertialized the pose. The pose stayed fluid and control stayed quick (B13).
- Analog sticks: act on a windowed average of the last few frames, not on the raw value. A 180-degree flick passes through zero and can start a false stop, or pass 90 degrees and start a false turn (B15).

## 4. How long a transition should last

| Value | Context | Source |
|---|---|---|
| 0.33 s (10 frames at 30 fps) | fixed length used by two earlier systems | reported in B17 |
| 0.3 to 0.8 s | earlier study, operator chooses | reported in B17 |
| 0.2 to 0.8 s | earlier study, depends on the motion | reported in B17 |
| 1 to 2 s, and constant 2 s | earlier motion-graph systems | reported in B17 |
| 5 to 35 frames (0.17 to 1.17 s [calc]) | computed best lengths for idle, walk, run and turn pairs | B17 |
| 0.5 s | best length in one walk-to-walk example | B17 |
| 0.5 s, shortened to 0.3 s by a clamp | worked example of inertialization | B13 |
| 0.15 s half-life | decay spring used in a cost plot | B6 |

- **No fixed length suits everything.** In B17, 96.4% of answers preferred the computed length over a fixed 10 frames for cyclic motion, and 65.7% for boxing, dance and tai-chi. No tested transition was better with the fixed length.
- **Precision needed.** People notice a difference of about 7 to 8 frames at 30 fps, roughly 0.25 s. Tuning finer than that has little value (B17).
- Too short: the mismatch of velocity shows. Too long: the target motion is diluted, for example a quick punch turns slow (B17).

Two ways to compute a length (B17):

```
# cyclic motion (walk, run): choose the length with the lowest mean pose difference
for b in 1..60 frames:                       # 0.03 s .. 2 s at 30 fps
    cost[b] = mean over the window of
              sum_k weight_k * | log( inverse(q_from[k]) * q_to[k] ) |^2
length = argmin(cost)

# non-cyclic motion (punch, dance): let the worst joint set the length
p = joint with the largest rotation difference between start pose and end pose
length = difference(p) / average speed of p at the two ends
```

Caution [calc from B9]: the quaternion log returns *half* the angle. Difference and speed must use the same convention.

- Use one length for all joints. Different lengths per joint broke the coordination of the body and gave visible artifacts (B17). B29 does offer weight speeds per bone, so engines allow it. Sources disagree on whether it is wise.
- A linear and a sigmoidal weight looked almost the same (B17).
- The outgoing motion must keep moving through the whole blend. If it runs out, it becomes a frozen pose with zero speed, and body speed drops suddenly (B15).
- Do not hide anticipation under a long blend. Start the key pose of the new action only after its weight is high enough (B15).
- A fixed window on every change smooths too much and causes foot skating. B11 instead smooths only when velocity, acceleration or jerk leaves the range seen in the clips.

## 5. Inertialization

**Idea (B13).** Switch to the target at once. Record the offset between old and new pose, with its velocity, and let the offset decay to zero. Only the target is evaluated, so cost stays constant and there is one set of state.

Quintic version (B13), for one scalar channel:

```
x0 = old_output - new_target                  # offset at the switch
v0 = (x0 - x_prev) / dt                       # offset velocity from the last two outputs
if v0 points away from zero: v0 = 0           # reason given by B11; the slide shows only "or 0"
if v0 != 0: t1 = min(t1, -5 * x0 / v0)        # shortens the time and prevents overshoot
a0 = max(0, (-8*v0*t1 - 20*x0) / t1^2)        # for x0 >= 0; the slide shows "or 0"
A = -(a0*t1^2 +  6*v0*t1 + 12*x0) / (2*t1^5)
B =  (3*a0*t1^2 + 16*v0*t1 + 30*x0) / (2*t1^4)
C = -(3*a0*t1^2 + 12*v0*t1 + 20*x0) / (2*t1^3)
x(t) = A t^5 + B t^4 + C t^3 + (a0/2) t^2 + v0 t + x0      for t < t1, else 0
```

- At `t1`, offset, velocity and acceleration are zero. The choice of `a0` also makes jerk zero (B13; confirmed [calc]).
- Reading of the two "or 0" notes: work with a positive `x0`, so `v0` must be <= 0 and `a0` >= 0. The sign handling is an interpretation; the slides do not spell it out.
- Why the clamp matters: with `x0 = 1.2`, `v0 = -20`, the slides cut `t1` from 0.5 to 0.3 s (B13). Without the cut, the offset passes zero by about 0.11, or 10% of `x0` [calc].

Vectors and rotations (B13):

- Do not inertialize x, y and z separately. The clamp gives each its own duration, which is visible.
- Vector: keep the direction of `x0` fixed and inertialize the length. The previous offset is projected on that direction.
- Rotation: `q0 = old * inverse(new)`. Keep its axis fixed and inertialize the angle. The previous angle is the twist of the previous offset about that axis: `2 * atan( dot(q_prev.xyz, axis) / q_prev.w )`.
- Always store the **output** pose as history, not the raw target. Then a new transition can interrupt a running one.

Cubic version, simpler (B6, B10):

```
t  = clamp(time / T, 0, 1)
w0 = 2t^3 - 3t^2 + 1          w1 = (t^3 - 2t^2 + t) * T
offset   = w0 * x0 + w1 * v0
velocity = (6t^2 - 6t)/T * x0 + (3t^2 - 4t + 1) * v0
```

Interrupted transition (B6): add the current decayed offset to the new difference, for position and velocity, then restart the timer.

Critically damped version (B6): `offset(t) = exp(-y t) * (x + (v + x y) t)`, where `y` is half of the damping.

Limits and disagreement:

- B13 states the goals of no overshoot and staying on-model. B11 reports that inertialization still overshoots on fast-changing motion and over-smooths valid fast detail.
- B11 results on **one** joined run-to-fall example, mean squared error against the target: crossfade 0.0259, dead-man blending 0.0054, inertialization 0.0017, and inertialization with automatic trigger 0.0005. Error against the target is not the same as visual quality.
- B7 and B10 treat the offset as an additive layer that decays. It can therefore show every trap of additives (section 8).
- Other uses: snap the heading when a sprint starts and inertialize the snap (B13).

## 6. Motion matching: what its cost shows about quality

- **What must match for a jump between poses to be invisible.** Recommended starting features are the root trajectory and the positions and velocities of both feet (B5). For Honor used about 10 factors, among them a few bones, local velocity, feet positions and velocities, and weapon position (B19). A procedural system can use the same list as its own transition test.
- All features are expressed relative to the character root, so place and heading do not matter (B5).
- Trajectory window: 4 past samples over 0.7 s and 6 future samples over 1.2 s (B5). B20 uses 1 s ahead and up to 1 s back.
- Searches run a few times per second, with 5 as the example. If the best frame is close to the current one, nothing switches (B5).
- A visible glitch goes together with a high cost: no good pose was available (B5). More blending does not repair a missing motion. The fix is to add a start, stop, plant or turn, for both feet (B5, B20).
- A gap from idle to run without a start motion is hard to hide (B20).
- Turns in place: For Honor skipped foot matching for turns on the spot, because the feet shuffle there (B19).
- Play rate stayed between +10% and -20%. Beyond that the character was allowed to slide instead (B19).

Transition cost as visible displacement (B6):

```
# total offset area caused by the transition; smaller is less visible
spring:  cost ~ | (2*x*y + v) / y^2 |            feature = 2*pos/y + vel/y^2
cubic:   cost ~ | T*x/2 + T^2*v/12 |             feature = T*pos/2 + T^2*vel/12
```

- Position and velocity combine into one number without hand-set weights. A position error is cheap when the velocity already corrects it.
- The approximation is too low when the offset crosses zero, mainly with a large velocity offset and a small position offset.

## 7. Root motion, code-driven motion, and feet that match the speed

**Two objects (B7).** The simulation body collides and follows input. The visible character follows the motion of its animation. The question is how they are tied together.

| Tie | Result (B7) |
|---|---|
| character snaps to simulation | direct control, floaty body, heavy foot sliding, sudden spins |
| simulation snaps to character | little sliding, sluggish control |
| gentle pull plus a hard limit | recommended family |

```
# pull, limited by how much the body already moves
adj = (sim_pos - char_pos) * (1 - exp(-ln2 * dt / halflife))
adj = clamp_length(adj, ratio * |char_velocity| * dt)      # ratio = 0.5 in the demo
char_pos += adj
# hard limit
if |char_pos - sim_pos| > max_distance: move char_pos back onto that radius
```

- The limit by speed hides the correction inside motion. Sliding in starts, stops and plant-and-turns becomes much less visible (B7).
- Apply the same idea to heading, with angular speed. Correct heading more slowly than position (B7).
- A frequent mistake is a heading response that is too quick, which spins the body on the spot (B7).
- For Honor kept the body within 15 cm of the simulated point (B19).
- Speeds measured in one mocap set: run forward slightly above 4 m/s, strafe slightly below 3 m/s, backward about 2 m/s. Walk forward about 1.75, sideways 1.5, backward 1.25 m/s (B7). One forward speed for all directions therefore causes sliding or odd steps.

**Matching feet to speed.**

- Stride warp: `stride_scale = actual_speed / animation_speed`. It widens or narrows the foot spacing and adjusts the pelvis by a limited distance. Clamp the scale and smooth it, and do not apply it below a minimum speed (B21).
- Or set the play rate to match the speed. This assumes constant speed (B28).
- For starts, stops, pivots and landings, drive the pose by *distance* and not by time. Store distance per frame, then look up the pose for the distance left to the target. Sampling at 30 per second covers most cases (B28).
- Keep the leg extension of the warped foot within the limits of the original leg pose (B21).
- Turning the direction of the legs: rotate the legs to the direction of travel and spread the opposite twist over several spine bones. A threshold on the angle, 90 degrees by default, guards against over-rotation (B21).
- **Scale movement, never add it.** Extra distance spread evenly over time makes an idle body slide. Multiply the speed curve instead, so zero speed stays zero (B15).
- Idles: remove horizontal root drift completely. Small differences add up over many loops (B30).
- Height changes: measure root height from the lowest foot. Otherwise the body floats during blends (B30).

**Foot lock as the last step (B7).**

```
on contact start:  lock = foot position at floor height; start inertializing to it
while locked:      foot target = lock, velocity 0; solve the leg with two-joint IK
unlock when:       contact ends, or |lock - animated foot| > unlock_radius
on unlock:         inertialize back to the animated foot
```

B7 calls foot locking a last resort that is hard to make look good. Fix speed and phase first. B17 held the support foot with IK after its blends, because linear blending causes foot slide.

## 8. Additive layers and their traps

```
delta    = pose_source relative to pose_reference     # subtract the reference
position = base_pos + a * delta_pos                                    (B10)
rotation = exp(a * log(delta_rot)) * base_rot                          (B10)
scale    = exp(a * log(delta_scl)) * base_scl                          (B10)
```

Order: blend normal layers first, then add the additive layers, then convert to model space (B23). Masks are per-joint weights (B23).

| Trap | Symptom | Fix | Source |
|---|---|---|---|
| wrong reference pose | constant offset, no clean return to base | same reference in the delta, the preview and the base of the graph | B27 |
| local-space delta over a leaning body | aim goes sideways and not up | apply the delta in the space of the whole body (mesh space) | B27 |
| left and right multiplication mixed | rotation about the wrong axis; velocity wrong | choose one side; local (right) deltas also need their angular velocity rotated | B10 |
| side aim during walk or run | strange twist | use yaw offset only when standing and turn the body when moving | B27 |
| weight changed too fast | extra speed equal to `delta * d(weight)/dt` | ease the weight; include this term in velocities | B10 |
| additive that is not a delta | huge distortion | subtract the reference first | B23, B27 |

The reference is the first frame in B23 and a chosen frame in B27. Both are valid if used consistently.

## 9. Rotation math

**Double cover.**

- `q` and `-q` are the same rotation. Before interpolating, make the dot product positive by negating one of them (B14).
- For differences, negate when `w < 0`, so the short way is taken and angular velocity does not wrap (B9).

**Slerp (B3).**

```
d = clamp(dot(q0, q1), -1, 1)            # inputs must be unit length
if d > 0.9995: return normalize(q0 + t*(q1 - q0))
a = acos(d) * t
return q0*cos(a) + normalize(q1 - q0*d)*sin(a)
```

This listing does not contain the sign flip. Add it (B14).

**Slerp or nlerp.**

| | commutative | constant speed | shortest path |
|---|---|---|---|
| slerp | no | yes | yes |
| nlerp | yes | no | yes |
| log-space lerp | yes | yes | no |

(B3)

- B3 recommends nlerp for playback, for IK steps and for blending several poses. B2, B10 and B17 use slerp. The difference is small for close keys. Largest angle error of nlerp against slerp: 0.03 degrees for a 30-degree step, 0.9 for 90, 2.2 for 120 and 6.8 for 170 [calc].
- Conclusion for the rulebook: dense keys can use nlerp. Large single swings should use slerp.

**Averaging more than two rotations (B8).**

- Failure of the simple way (flip against a running sum, add, normalize): the result depends on order, and it can jump when one input changes slowly.
- With a meaningful reference pose, which joints normally have:
  `avg = ref * exp( sum_i w_i * log( abs( inverse(ref) * q_i ) ) )`.
  Use the rest pose as the reference and not identity. Identity gives jumps, because it is not a natural pose for a joint.
- Without a reference: build the 4x4 matrix `sum w_i * q_i q_i^T` and take the eigenvector of the largest eigenvalue. Power iteration works: start at identity, at most 64 rounds, tolerance 1e-8. The result does not depend on order.
- The two differ near 180 degrees. Inputs of +170 and -170 degrees average to the reference (0) with the first method and to 180 with the second. For joints, the first is the natural answer.

**Exponential map and log (B9, B14).**

```
exp(v):  h = |v|;  if h < 1e-8 return normalize(1, v)
         return (cos h, sin(h)/h * v)
log(q):  L = |q.xyz|;  if L < 1e-8 return q.xyz
         return atan2(L, q.w) / L * q.xyz
to rotation vector:    2 * log(q)          from rotation vector: exp(v / 2)
angular velocity:      2 * log( abs(q_next * inverse(q_now)) ) / dt
integrate:             q = exp(w * dt / 2) * q
```

- The factor 2 is a common trap: log gives the half-angle (B9). B14 folds the 1/2 into its exp, so its vector has the full angle. Never mix the two conventions.
- `acos(w)` gives NaN when rounding pushes `w` above 1. Clamp it or use `atan2` (B9).
- Rotation vectors are free of gimbal lock inside a ball of radius 2*pi. When `|v|` gets close to pi, replace `v` with `(1 - 2*pi/|v|) * v`, which is the same rotation (B14).
- Interpolating rotation vectors between keys: for each key choose the equivalent vector closest to the previous key's vector. Limiting to `|v| <= pi` alone is not enough (B14).
- The straight line between two rotation vectors is not the shortest rotation. The error grows as the two axes diverge (B14).

**Euler traps (B14).**

- Gimbal lock: when the second rotation of the chain is near 0 or near 90 degrees (depends on the order), two axes align and one degree of freedom is lost. A shoulder passes this range in normal use.
- Interpolating three angles separately ignores how the axes interact and gives poor paths.
- Euler angles are fine for joints with one or two degrees of freedom: knee as one hinge, wrist as two.
- For shoulder or hip, split swing and twist. Swing is a rotation vector in the plane perpendicular to the limb: `v = a*s + b*t`. Limit it with an ellipse: `(a/a_max)^2 + (b/b_max)^2 <= 1`. Limit twist separately.

**Normalization.** Renormalize a quaternion after every integration step; rotation vectors need none (B14).

## 10. Curves, easing, overshoot

**Hermite (B1).** `x` in 0..1, end values `p0`, `p1`, end velocities `v0`, `v1` per unit of `x`:

```
p(x) = (2x^3-3x^2+1) p0 + (3x^2-2x^3) p1 + (x^3-2x^2+x) v0 + (x^3-x^2) v1
v(x) = (6x-6x^2)(p1-p0) + (3x^2-4x+1) v0 + (3x^2-2x) v1
```

If the segment lasts `T` seconds, multiply real velocities by `T` first; divide `v(x)` by `T` after [calc; the same factor appears in B10].

**Rotations (B1).** `d = 2*log(abs(r1 * inverse(r0)))`, then `r(x) = exp( (w1*d + w2*v0 + w3*v1) / 2 ) * r0` with the weights above. Scale works the same way with `log(s1/s0)`.

**Catmull-Rom (B1).** Velocity at a key is the mean of the difference before and the difference after. It assumes equal spacing of keys.

**Overshoot at a sudden stop (B1).** Cubic curves run past the key and come back. A planted foot goes through the floor or a hand through a wall. Monotone fix, for every component:

```
d0, d1 = difference before and after the key
if d0 * d1 <= 0: v = 0
else:            v = clamp((d0 + d1)/2, -3*min(|d0|,|d1|), +3*min(|d0|,|d1|))
```

**Linear interpolation of keys** keeps velocity constant and then jumps at each key. It shows in slow motion and spoils anything that uses velocity (B1).

**Easing choices (B26).** Remap and clamp to 0..1 first.

| Curve | Formula | Continuity |
|---|---|---|
| cubic smoothstep | `x^2 (3-2x)` | velocity zero at the ends (C1) |
| quintic | `x^3 (x(6x-15)+10)` | velocity and acceleration zero at the ends (C2) |
| cosine | `0.5 - 0.5 cos(pi x)` | C1 |
| rational, order n | `x^n / (x^n + (1-x)^n)` | C(n-1) |
| sharpness control | `x<0.5: 0.5(2x)^n`, else `1-0.5(2(1-x))^n` | C(n-1) |

- B13 builds on a quintic taken from research on human arm movement (minimum jerk; Flash and Hogan 1985, cited by B13).
- An ease that starts and stops at zero speed is wrong in the middle of a moving chain. Use Hermite with the real velocities there [conclusion from B1 and B13].
- A changing blend weight itself creates speed: `extra velocity = (pose_b - pose_a) * dw/dt` (B10). Peak `dw/dt` of the cubic smoothstep is `1.5 / T` and of the quintic `1.875 / T` [calc]. A short blend between distant poses is therefore a fast movement.

## 11. Looping without a visible seam

- A clip whose last sample repeats the first lasts `(N-1) * interval`. A clip without the repeated sample lasts `N * interval`, and the last sample interpolates to sample 0 (B24).
- Mixing the two conventions gives a repeated pose or a missing interval at the seam [conclusion from B24].
- Match pose **and** velocity at the seam. For a cyclic key list, compute the velocities with wrapped neighbours: the key before the first is the last distinct key [conclusion from B1 and B24].
- If the ends differ, measure the pose difference between start and end relative to the root and spread it over the whole clip (B30).
- The root does not loop: it stores distance travelled. Movement across the seam is `(last - previous) + (current - first)`. Add whole-clip distance for every extra loop skipped in one update (B24).
- Do not guess the missing last root sample. Two characters of the same average speed slowly drift apart (B24).
- For consistent loops, take 3 to 4 cycles in one loop and not one (B20). This also makes repetition less obvious [conclusion from B18, which reports that repeated identical cycles look unnatural].

## 12. Time step and frame-rate independence

**Fixed step with interpolation (B2).**

```
frame = min(now - last, 0.25)            # seconds; limits catch-up after a stall
accumulator += frame
while accumulator >= dt:
    previous = current
    current  = step(current, dt)         # dt = 0.01 s in the article
    accumulator -= dt
alpha = accumulator / dt
draw( lerp(previous, current, alpha) )   # quaternions: slerp
```

- Without the last interpolation, the leftover time shows as stutter (B2).
- The drawn state is up to one `dt` behind the newest step [calc].
- Springs explode at a large `dt`. Give `dt` an upper bound and take several sub-steps (B2).
- Spiral of death: when a step costs more real time than it simulates, the backlog grows. Limit the steps per frame and accept slow motion (B2).
- Interpolating across a teleport or reset draws a streak, and velocities by finite difference are wrong on that frame. Reset the history or carry velocities explicitly (B10; the streak is a [conclusion]).

**Smoothing (B12).**

- Wrong: `a = lerp(a, b, 0.1)` every frame. It depends on the frame rate.
- Wrong: `a = lerp(a, b, r * dt)`. The factor can exceed 1.
- Right: `a = lerp(a, b, 1 - exp(-lambda * dt))`.
- With a half-life: `a = lerp(a, b, 1 - exp(-0.6931 * dt / halflife))` (B7).
- Use it also inside a fixed step, so that changing the step does not force new tuning (B12).

**Adaptive low-pass (B11).** `alpha = 1 / (1 + 1/(2*pi*fc*dt))`, `out = lerp(out, in, alpha)`. The cutoff `fc` rises with speed. Untuned range: 1 to 5 Hz, opening to 15 Hz during the blend, for 30 fps clips. It never overshoots, but every filter adds lag, and B13 rejected plain filtering for lag, hard tuning and changes outside transitions.

## 13. Variation and noise that does not look like jitter

- Most power of human movement lies below 5 Hz (B11). Keep added motion well below that [conclusion].
- White noise, and Perlin-like modulated sine noise that ignores the body's movement, looked odd at visible sizes. Healthy people do not twitch while moving (B18).
- What worked: a smooth perturbation **in phase with the movement**. Its peak falls at the extremes of each joint's swing. A new random amplitude is drawn for each swing (B18).
- Scale the noise of each joint axis by that axis' own range of motion. Ratios used on the male runner: shoulder forward swing 1.00, shoulder sideways 0.23, elbow 0.11, third shoulder axis (z) 0.07 (B18).
- Amount: people preferred about 15 to 17% of the peak-to-peak range of the largest swing, about 0.25 rad on a 1.5 rad arm swing. None or little looked stiff and a lot looked unnatural (B18).
- Limits: running only, arms only. The female runner gave two separate preferred levels, so the figure is a starting point and not a law (B18).
- Do not add noise to the legs of a planted runner. It causes foot slip (B18).
- Add noise to the *target* of a spring or controller and not to its output force. Noise on the force looked jerky (B18).

```
at each extreme of the joint swing:  A = random(-1, 1) * 0.16 * range_of_this_axis
between extremes:  offset = smooth wave through the A values, zero slope at the extremes
```

(The pseudocode is a reading of B18, with the preferred share applied per axis.)

**Layered noise for idle drift (B25).**

- Each octave doubles frequency and multiplies amplitude by `G = 2^-H`. `G = 0.5` is the smooth end and `G` near 1 is rough. The digest of B25 listed `G` for `H = 1/2` as the square root of 2; the formula gives 0.71, so that value was discarded.
- Use 2.01 or 1.99 in place of 2.0, so peaks of the octaves do not line up.
- B25 is about terrain and signals and not about characters. No source read here gives tested octave settings for idle motion.

## 14. Where sources disagree

| Question | Positions |
|---|---|
| slerp or nlerp | B3: nlerp nearly always. B2, B10, B17: slerp. |
| time warping | B16: needed. B17: no significant preference in its study. |
| shared cycle length | B4: one leader sets it. B16: weighted vote of rates. |
| transition length | B17: compute it per pair. Earlier systems: fixed 0.33 s to 2 s. B11: trigger by limits, not by a window. |
| different length per joint | B17: artifacts. B29: offered as a setting. |
| overshoot of inertialization | B13: handled by limits. B11: still present. |
| filtering the pose | B13: rejected. B11: proposed in an adaptive form. |
| offset axes | B13: one direction with a scalar length. B10: weights on the full vector (same duration for all axes, no clamp). |
| foot locking | B7: last resort. B17, B19: used routinely after blending. |

## 15. Not found

- **Blend times of shipped games**, as a table per action (start, stop, attack, hit). The pages opened give study values and worked examples only.
- **Clavet's own slides** (GDC 2016). The vault page has no file; B19 is a second-hand write-up. Exact cost weights and blend time are missing.
- **Learned Motion Matching paper**: the file exceeded the fetch limit and was not read.
- **Eiserloh's GDC talks** on easing and on camera shake: the PDF server failed with a TLS error, and no copy was found.
- **Anticipation, overshoot and settle as designed easing** (amounts, times): not covered by any source read here.
- **Noise settings for idle motion** (Hz, degrees per joint, octaves): not found with evidence.
- **Correlated noise between joints**: B18 treats joints as independent and mentions the question only.
- **Stride length and cadence against speed**: not in these sources; it belongs to the gait notes.
- **Default clamps of stride warping**: the docs page states none.
- **Perceptual limits for foot sliding** in cm or cm/s: not found here.
