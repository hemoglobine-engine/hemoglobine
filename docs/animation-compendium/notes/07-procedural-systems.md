# 07. Systems that make motion from code

Scope: walking models, balance controllers, stepping rules for many legs, chains, swimming, wings, active ragdolls, rig tools.

How to read this file:

- Every fact carries a source id (P1 to P23).
- "Computed here" marks arithmetic done while writing these notes. It is not a claim of a source.
- "Raw text" in the table means that the text of the paper was read directly. "Through extraction" means that the page was read through a fetch tool that answers questions about the page. Numbers from those pages should be checked once more before they become a hard rule.

## 1. Sources

| Id | Title | Author | Year | URL | Read |
|---|---|---|---|---|---|
| P1 | Overgrowth source code, `Data/Scripts/aschar.as` | Wolfire Games (David Rosen's studio) | year not checked | https://raw.githubusercontent.com/WolfireGames/overgrowth/main/Data/Scripts/aschar.as | All of the file fetched in 6 windows, through extraction. The key functions were asked for twice and agreed |
| P2 | Goal-Directed, Dynamic Animation of Human Walking | A. Bruderlin, T. Calvert | 1989 | https://www.cs.princeton.edu/courses/archive/spr01/cs598b/papers/bruderlin89.pdf | Full, raw text (scan, some symbols damaged) |
| P3 | Interactive Animation of Personalized Human Locomotion | A. Bruderlin, T. Calvert | 1993 | https://graphicsinterface.org/wp-content/uploads/gi1993-3.pdf | Full, raw text; formulas checked on the page image |
| P4 | Integrating Age Attributes to Virtual Human Locomotion (describes the walk engine built on Boulic 1990) | D. D. Le, R. Boulic, D. Thalmann | not printed in the text; ISPRS vol. XXXIV-5/W10 | https://www.isprs.org/proceedings/XXXIV/5-W10/papers/le.pdf | Nearly full, raw text; formula 1 checked on the page image |
| P5 | Improv: A System for Scripting Interactive Actors in Virtual Worlds | K. Perlin, A. Goldberg | 1996 | https://mrl.cs.nyu.edu/publications/sig96-improv/sig96-improv.pdf | Part, raw text: the whole animation engine, not the scripting half |
| P6 | SIMBICON: Simple Biped Locomotion Control | K. Yin, K. Loken, M. van de Panne | 2007 | https://www.cs.ubc.ca/~van/papers/2007-siggraph-simbicon.pdf | Nearly full, raw text, with Table 1 |
| P7 | Biped Controller for Character Animation (SIMBICON and GENBICON) | K. Yin, S. Coros, M. van de Panne | year not printed in the text read | https://www2.cs.sfu.ca/~kkyin/papers/BipedController.pdf | Full, raw text |
| P8 | Real-time Motion Retargeting to Highly Varied User-Created Morphologies (Spore) | C. Hecker and others | 2008 | https://www.cse.chalmers.se/edu/year/2011/course/TDA361/Advanced%20Computer%20Graphics/027-hecker%20copy.pdf | Nearly full, raw text |
| P9 | Unity Procedural IK Wall Walking Spider: README, `IKStepper.cs`, `IKStepManager.cs`, `Spider.cs` | PhilS94 | year not checked | https://github.com/PhilS94/Unity-Procedural-IK-Wall-Walking-Spider | Four files, through extraction |
| P10 | Procedural Animation, student project (spider, worm, tentacle) | P. T. Raal, A. Geimanen, J. O. Hennoste, University of Tartu | 2025 | https://courses.cs.ut.ee/2025/cg/fall/Main/Project-ProceduralAnimation | Full page, through extraction |
| P11 | Unreal Engine API reference, Locomotor node of Control Rig: StepSettings, FMovementSettings, FPelvisSettings, FFootSet | Epic Games | current | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/StepSettings and https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/Locomotor/FPelvisSettings | Four pages, through extraction |
| P12 | Advanced Character Physics | T. Jakobsen | talk 2001, web copy later | https://gamedeveloper.com/programming/advanced-character-physics | Full page, through extraction; some formulas are images there |
| P13 | The Motion Dynamics of Snakes and Worms, teaching summary of G. Miller 1988 | SIGGRAPH education site | paper 1988 | https://education.siggraph.org/static/HyperGraph/animation/art_life/snakes.htm | Full page, through extraction. Second-hand: the paper itself refused the fetch |
| P14 | VRMC_springBone 1.0 specification | VRM Consortium | current | https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_springBone-1.0/README.md | Full page, through extraction |
| P15 | Animating thousands of fish with MultiMeshInstance | Godot documentation | version 3.6 | https://docs.godotengine.org/en/3.6/tutorials/performance/vertex_animation/animating_thousands_of_fish.html | Full page, through extraction |
| P16 | Realistic Modeling of Bird Flight Animations | J. Wu, Z. Popovic | 2003 | https://grail.cs.washington.edu/projects/flight/wu2003realistic.pdf | Nearly full, raw text |
| P17 | Forum post on an always-simulated active ragdoll in Unreal Engine 5 | user RDR201 | 2026 | https://forums.unrealengine.com/t/how-i-spent-weeks-fighting-ue5-physics-to-create-a-gta-4-rdr2-style-active-ragdoll-and-the-exact-blueprint-to-do-it/2851065.md | Full, through extraction. One user's claims, not verified |
| P18 | Unity manual: joint and ragdoll stability | Unity | current | https://docs.unity.com/en-us/engine/current/manual/physics-section/physics-overview/ragdoll/ragdoll-stability | Full page, through extraction |
| P19 | Procedural animation (chains, angle limits, FABRIK legs) | battesonb | 2024 | https://battesonb-github-io.pages.dev/2024/11/16/procedural-animation | Full page, through extraction |
| P20 | Exploring procedural design in Rain World: The Watcher | F. Baird, Unity | 2025 | https://unity.com/en/blog/exploring-procedural-design-rain-world | Full page, through extraction |
| P21 | Crafting the complex, chaotic ecosystem of Rain World | C. Priestman, Game Developer | 2017 | https://gamedeveloper.com/design/crafting-the-complex-chaotic-ecosystem-of-i-rain-world-i- | Full page, through extraction |
| P22 | Surrendering control without letting go: procedural character movement (Grow Home) | Game Developer | 2016 | https://gamedeveloper.com/design/surrendering-control-without-letting-go-procedural-character-movement | Full page, through extraction |
| P23 | active-ragdolls, README | sergioabreu-g | year not checked | https://github.com/sergioabreu-g/active-ragdolls | README, through extraction |

Strongest sources: P2, P3, P6, P7, P8, P16 (papers, raw text) and P1, P9 (shipped or public code).
Weakest: P13 (summary of a paper), P17 (one forum user), P20 to P22 (little technical detail).

## 2. Human walking from a few numbers

### 2.1 From speed to step length, step rate and phase times (P2)

Units: step length `sl` and body height `h` in metres, step frequency `sf` in steps per minute, speed `v = sl * sf` in metres per minute.

```
natural pairing:  sl / (sf * h) = 0.004
given only v:     sf = sqrt( v / (0.004 * h) )
                  sl = v / sf
limit:            sf <= 182 steps/min

t_cycle = 2 * t_step                       t_step = 60 / sf   (seconds)
t_ds    = (-0.16 * sf + 29.08) / 100 * t_cycle      double support, one per step
t_swing  = t_step - t_ds
t_stance = t_step + t_ds
```

- Example in the paper at 5 km/h: the system chose sl 0.77 m and sf 107.5 steps/min. With sl forced to 0.50 m, sf became 166.7. With sl forced to 1.05 m, sf became 79.4 (P2).
- Computed here: the formula with h = 1.8 m gives 107.6 steps/min and 0.77 m, so it reproduces the example. Double support is then about 12 % of the cycle, and it reaches zero at about 182 steps/min, the same number as the limit.
- When double support reaches zero, the walk has become a run. In a run the swing phases overlap (P2, P3).
- A step length far from the natural one for that speed gives a more angular motion (P2).

Second formula for the same thing (P4, quoted there from Inman):

```
f = 0.743 * sqrt(V)      f = cycles per second (one cycle = two steps)
                         V = speed divided by leg length
```

- Computed here: with the leg proportions of P2 (0.52 of body height) and h = 1.8 m, 5 km/h gives about 108 steps/min. The two formulas agree.
- The leg duty factor (share of the cycle on the ground) is above 0.5 in a walk and below 0.5 in a run. A normal walk has about 0.6. Support gets longer when the walk slows down (P4).

### 2.2 Order of work for one step (P2, P3)

1. Fill in the missing ones of speed, step length and step rate. Clamp to body limits.
2. Compute the phase times.
3. Compute the leg angles at heel strike. Both legs have the same angle from the vertical at heel strike. This stays true while the body speeds up or slows down (P2).
4. Move the hip of the stance leg.
5. Fit the whole stance leg (thigh, shank, foot, toe) between the hip and the fixed toe.
6. Add the pelvis: rotation, list, sideways shift. This gives the hip of the swing leg.
7. Move the swing leg from that new hip.
8. Derive the upper body from the lower body.

Changes of speed or style take effect at the next step, never inside a step (P2, P3).
The swing leg must come after the pelvis, because the pelvis can lower the swing hip and make the toe hit the ground (P2).

### 2.3 Hip path of the stance leg, purely kinematic (P3)

Four control points per step, one spline for x and one for y. The first and last come from the leg angles at the two heel strikes.

```
x_mid_ds    = 0.5 * t_ds * sl * x_factor / t_step
x_mid_swing = (t_ds + 0.5 * t_swing) * sl / (t_step * x_factor)
y_mid_swing = height given by the stance knee bend      (default bend 8 degrees)
y_mid_ds    = y_impact - bounce_factor * (y_mid_swing - y_impact) / 5
x_factor = 1.1        bounce_factor = 1 by default
```

Meaning: the body is lowest in the middle of double support and highest in the middle of swing. Forward it runs ahead of its average place in the middle of double support and behind it in the middle of swing.

### 2.4 Pelvis (P2, P3)

| Motion | Smallest | Largest | Between |
|---|---|---|---|
| Rotation about the vertical | mid stance | heel strike | linear |
| List (swing side drops) | heel strike | end of double support | linear |
| Sideways shift over the stance leg | heel strike | halfway through stance (P3); shortly after toe-off (P2) | linear |

- Wider stride: more sideways shift. Faster walk: less sideways shift (P3).
- Linear interpolation is enough because these movements are small (P2).

### 2.5 Foot of the stance leg (P2)

Three periods: the foot turns about the heel until it is flat; then it stays flat until the ankle angle reaches a limit; then the heel rises about the ball of the foot; when the toe joint reaches its limit, the whole foot turns about the toe tip until toe-off. Once ankle and toe angles are known, knee and hip follow by trigonometry.

### 2.6 Swing leg (P2)

| Part of swing | Share of swing time | What happens |
|---|---|---|
| 1 | 0 to about 50 % | Ankle follows a 4th order curve. The thigh reaches its heel strike angle at the end. The toe ends right below the knee |
| 2 | about 50 to 85 % | The knee stretches fast, the thigh hardly moves |
| 3 | 85 to 100 % | Leg straight, a small hip moment brings the heel down |

- The ankle is highest at about 30 % of the distance of part 1. The faster the walk, the lower this peak.
- In the kinematic version the three parts use linear interpolation of the leg angles (P3).

### 2.7 Style without breaking the walk

- P3 keeps 15 style numbers: arms (shoulder rotation, swing, out, smallest and largest elbow bend), torso (tilt, sway), pelvis (rotation, list), legs (bounce, stance knee bend, knee bend at impact, toe clearance, foot angle, stride width). The first system had 28. Many were dropped because their effect could hardly be seen, and too many controls confuse the author.
- Tired walk: speed down to 3 km/h, arm swing nearly at its smallest, a little more torso tilt, sway and bounce. Proud walk: 4 km/h with step length raised from 0.65 to 0.75 m, and foot angle, arm swing, arm out and shoulder rotation near their largest values (P3).
- P4 changes each joint curve with `new = scale * original + offset`, with settings stored for several key speeds and interpolated between them. The hip curve is special: its size sets the step length. So after scaling the hip, the system searches for the step rate that gives back the wanted speed.
- P4 on old age: slower, shorter and wider steps, longer double support. When older people speed up, they raise the step rate; younger adults lengthen the stride.

### 2.8 What went wrong in walking models, and the fix

| Problem | Fix | Source |
|---|---|---|
| Physics legs move with right timing but do not look human | Put a full kinematic leg, foot and pelvis on top of the simple model | P2 |
| Hip sinks too low or the leg gets too long too early | Watch the hip, correct leg push, lock the leg when it reaches its full length | P2 |
| Foot cuts into the ground while the knee stretches (short steps, strong pelvis list) | Repeat that part with a little more hip lift until the foot clears | P2 |
| Bouncy walks made the spring leg unstable | Replace physics by splines through the step constraints. Quality loss was small | P3 |
| Feet slide on bodies with unusual leg lengths | Correct the step length for the body | P4 |
| Locking feet hard with IK kills the natural swing of the walk ("magnetic shoes") | Prefer step length correction, use IK only as a last correction | P4 |

## 3. Gestures and layers: Improv (P5)

- An action is a list of joints, each with an angle range and a signal between 0 and 1 (sine, cosine or smooth noise). Angle = low + signal * (high - low).
- Frequencies along an arm: upper arm about 1 swing per second, forearm about 2, hand faster still. Each part gets noise one octave higher than its parent. The authors tried other ratios and they did not look natural. Their explanation: the lighter the part, the faster it swings.
- Smooth noise is also used for balance shifts, blinking and wandering gaze. The viewer judges the statistics of the motion, not its cause.

```
for each group, from back to front:
    weights in the group: the chosen action goes smoothly to 1, all others to 0
    group value per joint = weighted sum of its actions
    lay the group value over the result so far
apply one value per joint
```

- Back groups: whole body and long (stand, walk). Front groups: local and short (scratch, cough).
- Actions that cannot exist together belong in the same group. Actions that can belong in different groups.
- Blending two actions of different tempo: change the speed of one shared clock from the first tempo to the second, so that the phases stay aligned.
- Failure: hands go from behind the back to a clap straight through the body, because joints blend in a straight line. Fix: declare a pose in between (arms at the sides) through which every change into or out of that pose must pass.

## 4. Few key poses with physics-like layers: Overgrowth (P1)

The source of the game shows the layers that sit on top of the poses. The content of the GDC talk itself could not be read; see "Not found".
Units are those of the game. `frames` is a count of simulation steps. Inference, not stated in the code: 120 steps per second, because the tilt formula multiplies the change of speed per step by 120. Lengths look like metres.

### 4.1 Lean

```
on ground and moving:
    target_tilt = velocity * 0.5 / scale
    accel_tilt  = mix( (velocity - old_velocity) * 120 / frames,  accel_tilt,  0.95^frames )
on ground and standing:
    target_tilt = 0
    accel_tilt *= 0.8^frames
on ground, always:
    target_tilt += accel_tilt / scale ;  target_tilt.y = 0
in air:
    target_tilt = horizontal velocity * 2, sign turned over when falling,
                  scaled by sqrt(|vy| / 8) while |vy| < 8
tilt = mix(target_tilt, tilt, k^frames)     k = 0.9 on ground, 0.95 in air
turn the body about cross(up, tilt) by length(tilt) degrees
```

So the lean has a part from speed and a filtered part from acceleration. Computed here: running at 8 units/s gives 4 degrees from speed; an acceleration of 35 units/s² (the walk acceleration in the code) tends towards 35 degrees while it lasts.

### 4.2 Feet of a standing or shuffling body

```
step_speed = max(2, |v| * 1.5 + 1)            steps finish faster when moving faster
target     = body position + lead along v     lead contains v * dt * 60 / step_speed
start a step only when both feet are planted
      and a target is more than 0.1 away from its foot (0.01 squared)
which foot: the one that is behind along the direction of motion
while in the air:
    progress += dt * step_speed
    height = min(0.1, sin(progress * pi) * |v|^2 * 0.005)
    position = mix(old, target, progress)
progress >= 1: plant, play the footstep sound, let the other foot go if its target is far enough
```

### 4.3 Foot on uneven ground

- Sweep a sphere of radius 0.05 from 0.2 above to 0.6 below the foot.
- Limit the change of the foot height to 0.1 per update, then smooth with 0.8^frames.
- Turn the foot to the ground normal, but fade this out with height: `weight = max(0, 1 - (foot_height - 0.05) * 4)`. So a foot in the air does not follow the slope.
- The hips, chest, head and arms get a share of the foot correction when balancing: 0.7, 0.5, 0.4 and 1.0.

### 4.4 Crouch and landing as a spring

```
duck_vel += (target - duck) * dt * 120
duck_vel *= 0.89^frames
duck     += duck_vel * dt
landing: duck = 1, target = 1, then the target goes back
```

A body cannot rise into a ceiling: the crouch value is raised again while the head hits something.

### 4.5 Idle life

- A new weight shift every 0.7 to 4 s, sideways up to 0.05, vertical 0.005, forward 0.01, followed by a soft spring.
- Random look target every 0.8 to 2 s.
- Head range about 1.3 rad, chest range 1.0 rad. The chest follows the head more softly than the head follows the target.
- After look and lean, the centre of mass is moved back over its old place on the ground. In the air the same is done for all limbs.
- Tail and ears: point chain with damping 0.95, several correction passes, and a pause of 5 frames after a jump in position of more than 10 units.

## 5. Balance controllers for simulated bodies

### 5.1 SIMBICON (P6, repeated in P7)

```
state machine, 4 states for a walk:
    0, 2: lift the swing leg, for a fixed time
    1, 3: drive the swing foot down, until it touches the ground
every joint:      torque = kp * (target - angle) - kd * speed
torso, swing hip: angles measured against the world, not against the parent
stance hip:       torque = - torque_torso - torque_swing_hip
balance:          swing_hip_target = default + cd * d + cv * v
                  d = horizontal distance from stance ankle to centre of mass
                  v = speed of the centre of mass
                  the middle of the hips is good enough as centre of mass
3D: the same rule once forward and once sideways
```

| Gait (P6 Table 1) | states | time s | cd | cv | torso | swing hip | swing knee | swing ankle | stance knee | stance ankle |
|---|---|---|---|---|---|---|---|---|---|---|
| walk 2D | 0,2 | 0.30 | 0 | 0.20 | 0 | 0.40 | -1.10 | 0.20 | -0.05 | 0.20 |
| | 1,3 | contact | 2.20 | 0 | 0 | -0.70 | -0.05 | 0.20 | -0.10 | 0.20 |
| run 2D | 0,2 | 0.21 | 0 | 0.20 | 0 | 0.80 | -1.84 | 0.20 | -0.05 | 0.27 |
| | 1,3 | 0.00 | 0 | 0.20 | -0.2 | 1.08 | -2.18 | 0.20 | -0.05 | 0.27 |
| walk 3D | 0,2 | 0.30 | 0.5 | 0.2 | 0 | 0.5 | -1.1 | 0.6 | -0.05 | 0 |
| | 1,3 | contact | 0.5 | 0.2 | 0 | -0.1 | -0.05 | 0.15 | -0.1 | 0 |

Angles in radians. The target pose is not a pose that the body reaches: it is where the joint is pulled to.

- Joint springs: kp 300 Nm/rad and kd 30 in 2D; in 3D kp up to 1000 at the waist, 300 or less elsewhere, kd = 0.1 kp. Time step 0.0001 s in 2D and 0.005 s in 3D.
- Style depends mostly on three numbers per state: duration, swing hip angle and swing knee angle.
- Change of gait: jump from state n of one controller to state n+1 of the next. A run gets two states of zero length so that it also has four.
- Turning: rotate the wanted facing slowly and let the stance hip follow it.

| Failure (P6) | Fix |
|---|---|
| cv too low: speed builds up until a fall | keep cv above 0.03 (3D walk, forward) |
| cv too high: rocking that grows until a fall | keep cv below 0.59 forward, 0.48 sideways |
| Torso bobs, because it reacts to the hip too late | learn the usual torque per phase and add it in advance: swing went from 5 to 0.5 degrees |
| Stiff, robot-like motion from strong springs | the same learned torque allows weaker springs |
| Swing foot does not leave the ground | constant offset on the swing hip |
| Toe hits a stair, because the controller cannot see it | raise the hip angle with the slope; steeper slopes also need the ankle |
| Direct change between very different gaits falls | go through an in-place walk |
| Weak ankle and toe-off look | not solved in the paper |

### 5.2 GENBICON: no tuning per body (P7)

```
step target:   d = v * sqrt( h/g + v^2 / (4 g^2) )
               v speed, h height of the centre of mass, g gravity
               this step would stop the body
wanted speed:  d' = d - 0.05 * V_wanted       (a shorter step keeps the body moving)
               0.2 instead of 0.05 when it pushes or pulls a crate
limit:         d' <= 0.6 * leg length, then recover over several steps
swing ankle:   x and z in a straight line from start to target over the phase
               y from a small spline of the phase
               two-bone IK gives hip and knee
update the target in every time step
```

The minus sign in the second line was lost in the text of the PDF. It follows from the sentence next to it, which says that a shorter step gives forward speed.

- Gravity compensation: every link outside the stance leg gets joint torques that carry its weight. This allows weak joint springs.
- Fine speed control: a virtual force on the centre of mass, `F = k * (V_wanted - V)`, applied through the stance leg.
- Failure: this force can lift the toe or turn the foot. Fix: set the ankle part to zero as soon as the foot is not flat.
- Step width 0 gives a catwalk.
- A new step starts at foot contact or when the step time is over, whichever is first.
- Stepping over things: slow down, plant one foot close to the obstacle, fly the ankle over it on its own curve, then give control back to the balance rule after the heel has passed.

## 6. Unknown bodies: Spore (P8)

Order in every frame: pose goals from animation, then gait goals on top, then IK, then secondary motion.

**Gait**

1. Leg = path from a foot to the spine. Group legs of about equal length.
2. Bring the length ratios of the groups to small whole-number ratios. They set how often each group steps.
3. Per foot: duty factor (share of the cycle on the ground) and step trigger (its offset in the cycle).
4. Animators set these numbers against speed for 1 to 6 feet. For 7 or more the system makes them.
5. The path of the foot in the air is authored once in normalised space and scaled with leg length.
6. The hips move and turn with the feet.
7. No feet: float or crawl. A crawler uses some spine parts as feet, like an inchworm.

Groups may run different gaits at the same time.

**IK by points**

- One point per joint, one length constraint per bone, corrected again and again in the manner of P12.
- First the spine with simplified limbs, then the limbs with the spine fixed. Five outer passes. Limbs may shrink to 10 % in the spine pass. Allowed bone stretch at the end: 10 % to 120 %.
- Before solving a limb, turn and stretch the rest pose so that its end is already at the goal. Without this step, limbs bend in unnatural places.

| Failure | Fix |
|---|---|
| Kinks in the spine | points only where limbs branch off; the rest of the spine follows a quintic Hermite spline (cubic was not enough) |
| Spine folds over itself | detect it and blend back to the rest pose |
| Limbs tie themselves in knots over time | make each frame independent of the last one |
| Mouth moves apart from the neck | give its goal to the spine part that carries it |
| Secondary motion spoiled the authored poses when it fed the IK | secondary motion runs last, strongly damped, only on parts without a goal, and gives nothing back |
| Hugs, touching the own chin, body parts through each other | not solved |
| Poses near a singular direction still twist | moved to unlikely poses, not solved |

About 90 % of the test combinations passed. They checked every animation on a table of many bodies.

## 7. Many legs: when to step

### 7.1 The rule sets side by side

| | P9 queue | P9 tetrapod | P10 | P11 Locomotor | P1 |
|---|---|---|---|---|---|
| Trigger | IK error above a limit, or foot closer to the hip than 0.2 of leg length, or foot has no ground | clock swaps two groups; the leg also needs the trigger unless forced | a found spot is much better than the present one | phase of a cycle, 0 to 1 | target more than 0.1 away |
| Neighbours | no step while a listed neighbour is in the air | groups never overlap | another leg must be on the ground | feet of a set alternate; each set has a phase offset | both feet planted |
| Force | a foot without ground may step at once | optional: one leg starts the whole group | a foot too far away is moved at once | none | none |
| Aim | overshoot and prediction | the same | ray search with scores | speed and phase | speed |

### 7.2 Order of one step (P9)

```
1. rest = default place of the foot, on the plane of the body
2. foot = present place, dropped onto the same plane
3. aim  = foot + (rest - foot) * 1.5             overshoot, allowed 1 to 2
4. aim += velocity of the foot * step time        prediction
5. search ground around aim: ahead, outward, down, inward (three depths)
   then the same six casts around the rest place
   skip a cast whose start lies behind a wall as seen from the body
6. nothing found: use a fixed last-resort place
7. fly: position = mix(old, new, t) + up * step_height * curve(t)
        ground normal = mix(old, new, t)
step time = clamp(k * scale / |foot velocity|, 0, max)
```

- A leg stops stepping after the body has stood still for a set time. Without that rule, legs keep twitching (the reason is an inference; the rule is in the code).
- In the queue mode, a waiting leg keeps its last pose: its IK is paused.
- `QueueWait` lets the first waiting leg block the others. `QueueNoWait` lets later legs go first.

### 7.3 Body height and tilt (P9)

```
height:  c = average of all foot places, plus the normal body height
         target = default + wn * (part along up) + wt * (part sideways)
         body = lerp(body, target, dt * speed)
tilt:    start with n = up
         for each leg: n = rotation(flat direction to foot -> real direction to foot), weighted, applied to n
         turn the body towards n, first about its right axis, then about its forward axis
         each with lerp(0, angle, dt * speed)
breathing: + amplitude * (sin t + 1), so the body only rises
```

- Turning about two axes instead of one free rotation keeps unwanted yaw out.
- The large turn onto a wall uses a separate, own speed for a surface ahead and for a surface below. "Gravity" pulls along the ground normal.
- P10 casts a ray along the movement direction to change the body height before the step comes.
- P10 lets the body stay up for a moment when contact is lost. This also removes jitter.
- P10: if no left and right pair touches the ground, the body falls. A leg without any place becomes a ragdoll.
- P10: physics at 20 steps per second looked good with interpolation between steps.

### 7.4 Locomotor values (P11)

| Setting | Default | Meaning |
|---|---|---|
| percent of stride in air | 0.35 | share of the cycle in the air |
| air extension at max speed | 0.2 | added to it at top speed; total limited to 95 % |
| step height | 6 cm | at the largest stride |
| ease in / ease out | 0.5 / 0.2 | soft lift-off, firmer landing |
| max collision height | 30 cm | how far a foot may move up or down |
| foot to ground pitch, roll | 0.8 / 0.8 | not the full slope |
| feet as circles that may not overlap | on | stops crossing feet |
| pelvis bob: offset, stiffness, damping | 10 / 40 / 0.9 | lowers the pelvis at the low point |
| pelvis lead | 2.0, usual 1 to 3 | pelvis ahead of the feet |
| pelvis position half-life | 0.1 s | |
| pelvis to ground pitch, roll | -0.3 | negative for two legs, positive for four |

Reported by users: the default bob makes a biped bounce like a kangaroo; one user took offset -3, stiffness 150, damping 0.9, lead 3, step height 8 (P17). This disagrees with the documentation, where the lower limit of the offset slider is 0 (P11).

## 8. Chains: tails, ropes, hair, tentacles, snakes

### 8.1 Points and lengths (P12)

```
each fixed time step:
    x_new = x + (x - x_old) * drag + a * dt^2          drag 1, or about 0.99 for light damping
    repeat 1 to 10 times:
        for each bone: move both ends along the bone, half the error each
                       (weighted by inverse mass; inverse mass 0 = fixed point)
        push points out of the ground
        put guided points back on their goals
```

The article writes the damped version as a factor of 1.99 in place of 2 in front of x, which is the drag of 0.99 above (computed here).

- Passes: 1 for cloth, 3 to 4 for a stiff block, 1 to 10 in the game that used it.
- Softness: correct only part of the error per frame.
- Knees and elbows: a smallest distance between two points of the chain, active only when they get closer than that. It stops legs from crossing.
- Friction: shorten the sideways motion in proportion to the depth of the hit; never let it turn around.
- Failures and fixes: stiff springs explode, so use length correction instead; points at the same place divide by zero, so move them a little; fast bodies pass through walls, so sweep from the last place; limbs of a body lie across a wall, so push them to the side of the torso; bodies at rest cost time, so stop them.

### 8.2 Follow the leader (P19, P10)

```
point[0] = head on its path
for i = 1..n: point[i] = point[i-1] + length * direction(point[i-1] -> point[i])
              if the bend at i-1 is above the limit: set it to the limit, on the same side
```

- The side comes from the sign of the 2D cross product, the angle from the dot product.
- The bend limit keeps the body from crumpling in sharp turns (P19). P10 also uses it to stop overlap.
- FABRIK for a leg or a fixed tentacle: end to the target, lengths backwards, root back to its place, lengths forwards; repeat (P19).
- Tentacle life: a sine wave across the direction of each segment, with set amplitude, frequency and speed (P10).

### 8.3 Spring bones (P14)

```
per joint, parents before children:
    inertia   = (tail - previous_tail) * (1 - drag)
    stiffness = rest direction in the frame of the parent * stiffness * dt
    gravity   = gravity_dir * gravity_power * dt
    next = tail + inertia + stiffness + gravity
    put next back at bone length from the joint
    for each collider: push out by the depth, then bone length again
    turn the joint from its rest direction to next
```

- Drag from 0 to 1. The last joint only marks the end and has no motion of its own.
- "Center": inertia is measured inside a chosen node, for example the hips. Gravity stays in the world.
- A joint may belong to one chain only. The order between branches is not defined.
- Two frame-time facts to watch: inertia has no `dt`, stiffness and gravity have it. So the result changes with the frame rate (an inference from the formula, not a statement of the specification).

### 8.4 Snakes and worms (P13, second-hand)

- Each segment is a cube of masses with springs on edges and diagonals. Muscles are springs whose rest length changes over time: `force = k (L - l) - D * dl/dt`.
- Friction in one direction: a mass on the floor may slide forwards, not backwards. `if S·V < 0: V = V - S (S·V)`, with S the heading of the segment from its two neighbours.
- Worm: a wave of shortening from head to tail. Use a sine, because a square wave deforms the body. Thicken the body as it shortens (volume stays the same).
- Snake: left and right springs in opposite phase. Sidewinding adds a vertical wave a quarter of a cycle later that lifts most of the body. Wavelength = body length / 1.4.
- Values for k and D: worm 1.5 and 0.9; snake 0.5 and 3.5; caterpillar 0.3 and 0.6. The snake needs the strong damping, otherwise standing waves appear in the tail.

## 9. Swimming (P15)

Order of the layers, for a body of length 2 along z, with its middle at the origin:

```
body = (z + 1) / 2                    0 at the tail, 1 at the head
mask = smoothstep(a, b, 1 - body)     0 at the head, 1 at the tail
1. x += cos(t) * side
2. turn about the vertical by cos(t) * 0.1 * pivot
3. x += cos(t + body) * mask * wave
4. roll about the spine by cos(t + body) * 0.3 * twist, blended by mask
```

- The mask is there because fish swim mostly with the back half.
- Do not multiply the rolled position by the mask: the fish shrinks. Blend between the plain and the rolled position.
- A group: give each fish its own phase (0 to one full cycle) and its own speed (0.5 to 1.5 times). Otherwise all move in step.

## 10. Wings (P16)

Two signals drive the whole wingbeat. phi runs from 0 to 2 pi and starts with the downstroke. `ud` and `uu` are the values at the two ends of the stroke.

```
g1 = (uu - ud) * (1 + cos phi) / 2 + ud          whole beat
g2 = ud                                          downstroke
g2 = (uu - ud) * (1 - cos 2phi) / 2 + ud         upstroke: goes to uu and back
```

| Joint | Signal |
|---|---|
| wing up and down, tail bend | g1 |
| sweep, arm twist, forearm twist, spread of the wing | g2 |
| tail twist, tail spread | constant per beat |
| elbow and wrist | both follow the one spread value, because they fold together |

- Downstroke: the forearm stays fixed to the arm, the wing is spread. Upstroke: the wing folds fast and the forearm turns, which lowers the drag. Near the end of the upstroke it spreads again.
- As the wing folds, the hand turns downwards.
- Down and up need not take the same time. A warp of the phase sets the share of the downstroke. The signals of g2 are shifted so that the middles of the strokes match those of g1.
- Join two different beats in the middle of the upstroke, because the wings are then near neutral. Blend across that moment. A hard change makes the joints jump.
- Quality measures: little body rotation, little forearm effort in the upstroke, and feathers never move backwards through the air.
- Turn: tilt the body and beat the wings unequally. Landing: beat against the direction of flight.
- Body orientation: the up axis points along `centripetal acceleration + braking - gravity`. Fails on nearly vertical paths.
- Failure: a turn that is too sharp or a climb that is too steep makes the beat look unnatural, because path following outweighs grace.
- Missing in the paper: gliding and bounding flight. Hours of computing per flight, so it is a source of rules and not a runtime method.

## 11. Active ragdolls

Common structure (P23, P17): one hidden body plays the pose, a second body made of rigid parts and joints is pulled towards it. Each joint gets the rotation of the matching joint as its target.

Order in P17: move the capsule, compute steps and full body IK, store the pose, give it to the joint motors, let physics run.

| Failure | Fix | Source |
|---|---|---|
| Body shoots into the air | do not push the pelvis by hand each frame; stop capsule and mesh from colliding | P17 |
| Bones spin or twist | no collision between neighbouring bones, hinge limits on knees and elbows, twist locked | P17 |
| Jitter | targets in the local frame, orientation strength about 1500 to 2000 | P17 |
| Joints tremble | limits of 0 or at least 5 to 15 degrees, never a tiny range | P18 |
| Joints tremble | mass ratio of connected parts near 2, not 10 | P18 |
| Joints tremble | 10 to 20 solver passes | P18 |
| Body stretches when spawned in a wall | joint projection on, preprocessing off | P18 |
| Odd forces | scale 1 on all parts; do not set transforms of kinematic parts directly | P18 |

P6 and P7 are the sources for balance with real physics. P17 lets a normal movement capsule carry the character, so balance is not solved there (an inference from its order of steps).

## 12. Rain World and Grow Home

- Rain World: the body of the player creature is two round masses at a fixed distance. Limbs and tail are drawn on top and have no effect on the body. Input drives the body, limbs follow (P20).
- Creatures are points held at set distances, and drawn parts are placed on these points. A set of about 10 points takes the place of a drawn frame (P21).
- Every creature kind has its own movement code; collision, health and holding are shared (P20).
- The maker started with a mix of drawn and coded animation and moved to coded (P20).
- Grow Home: foot strikes and limb motion are computed from the input, physics and rules; one number changes step length or jump height (P22). The article gives no values and no failures of the animation.

## 13. Rules that several sources share

1. **Feet first, body second.** Step target, then body or pelvis, then swing leg from the new hip, then upper body (P2, P3, P8, P9).
2. **Aim ahead.** The foot target contains velocity times step time (P1, P9), or a balance term with speed (P6, P7).
3. **Faster body, shorter step time** (P1, P2, P9).
4. **Never two neighbours in the air**, unless a foot has no ground (P9, P10; both feet planted in P1).
5. **Overshoot the rest place**, so that the next step comes later (P9: 1.5 times).
6. **Bodies lag.** Height and tilt follow the feet through a filter, never at once (P1, P9, P11).
7. **Secondary motion last, with no way back** into the main pose (P8, P20).
8. **Fixed time step, and a reset after a jump in position** (P1, P12).
9. **Change style between steps**, not inside a step (P2, P3), and between states (P6).
10. **Test one motion on many bodies side by side** (P8).

## 14. Where the sources disagree

| Question | Views |
|---|---|
| Time against distance | Clock and phase set the steps (P2, P3, P8, P11, P9 tetrapod) or need sets them (P1, P9 queue, P10). P6 and P7 mix both: time for lifting, contact for landing |
| Hard foot lock | P4 warns that strict IK kills the walk. P8 puts "feet must not slip" first |
| Physics or curves | P2 calls dynamics the heart of the walk. Four years later the same authors replaced it by splines with little loss (P3). P6 and P7 need physics, because they must react to pushes |
| Sideways shift is largest | shortly after toe-off (P2) or in the middle of stance (P3) |
| Swing foot path | a 4th order curve with its peak at 30 % of the way (P2), a half sine (P1), a straight line with a separate height spline (P7), a free curve (P8, P9) |
| Pelvis bob of the Locomotor | default 10 / 40 / 0.9 (P11), or -3 / 150 / 0.9 (P17) |
| Foot follows the slope | 0.8 of it (P11); fully on the ground, fading with height (P1) |
| IK depending on the last frame | must not (P8); smoothing with the last frame is used everywhere in P1 and P9 |

## 15. Not found

- **David Rosen's GDC 2014 talk itself.** Only a video was found, which could not be read; the pages about it hold no method. Section 4 comes from the source code. Not confirmed from a source: the stride wheel, the two run poses, the bounce curve. The run cycle phase (`run_phase`) is used in the script, but its definition was not found there.
- Several functions of P1 return early into engine code. The formulas for foot, head and chest in sections 4.3 and 4.5 come from the older script version that is still in the file.
- **Boulic, Magnenat-Thalmann, Thalmann 1990.** Both hosts refused the fetch. P4 describes the method, not its curves. Missing: the curves of the pelvis, thigh, knee and ankle.
- **The Miller 1988 paper.** The host refused. Only the summary P13 was read.
- **Epic's Locomotor tutorial and the Control Rig spider tutorial.** The pages load without their text or are videos. No node order for a Control Rig spider.
- **Sumo Digital on Spyder** (Unreal tech blog). The host refused.
- **Rain World GDC 2016 talk.** No readable transcript. No limb grip rule and no numbers.
- **Grow Home.** No technical source found.
- Phase offsets for 6 and 8 legs as numbers. P8 and P11 have the settings, not the values.
- Default values for step height, casts and body speeds in P9: they live in the scene files, not in the code.
- Gliding, hovering, wing folding times in seconds. Swimming of long bodies and of four-legged animals.
- Ropes with bending stiffness, tentacles that grip.
- Balance controllers after 2010 other than what P7 mentions by name.
