# Own reading (sources read directly)
| id | title | author, year | URL | read |
|---|---|---|---|---|
| O1 | Automated Semi-Procedural Animation for Character Locomotion | R. S. Johansen, 2009 | https://runevision.com/thesis/rune_skovbo_johansen_thesis.pdf | ch. 4.2-4.4, 7.2-7.7 in full |
| O2 | High Performance Animation in Gears of War 4 | D. Bollo, 2017 | https://history.siggraph.org/wp-content/uploads/2022/09/2017-Talks-Bollo_High-Performance-Animation-in-Gears-of-War-4.pdf | full |
| O3 | Bio-Inspired Gait Transitions for Quadruped Locomotion | Humphreys et al., 2023 | https://eprints.whiterose.ac.uk/201823/1/bio_gait.pdf | gait scheduler part |
| O4 | HumanScore | Xiang et al. | https://arxiv.org/pdf/2604.20157 | metric appendix |
| O5 | Human Motion Generation: A Survey | Zhu et al. | https://arxiv.org/pdf/2307.10894 | metric section, by search |
| O6 | Spring-Roll-Call | D. Holden, 2021 | https://theorangeduck.com/page/spring-roll-call | full (reader) |
| O7 | Simple Two Joint IK | D. Holden, 2017 | https://theorangeduck.com/page/simple-two-joint | full (reader) |
| O8 | Dead Blending | D. Holden, 2023 | https://theorangeduck.com/page/dead-blending | full (reader) |
| O9 | Fitting Code Driven Displacement | D. Holden | https://theorangeduck.com/page/fitting-code-driven-displacement | full (reader) |
| O10 | Joint Limits | D. Holden, 2021 | https://theorangeduck.com/page/joint-limits | full (reader) |
| O11 | Unrolling Rotations | D. Holden, 2024 | https://theorangeduck.com/page/unrolling-rotations | full (reader) |
| O12 | Creating Looping Animations | D. Holden, 2022 | https://theorangeduck.com/page/creating-looping-animations-motion-capture | full (reader) |
| O13 | Foot Placement on Uneven Terrain | Khronos | https://docs.vulkan.org/tutorial/latest/Advanced_glTF/Procedural_Animation_IK/04_foot_placement.html | full (reader) |
| O14 | FABRIK | Khronos | https://docs.vulkan.org/tutorial/latest/Advanced_glTF/Procedural_Animation_IK/03_fabrik.html | full (reader) |
| O15 | CCD | Khronos | https://docs.vulkan.org/tutorial/latest/Advanced_glTF/Procedural_Animation_IK/02_ccd_ik.html | full (reader) |
| O16 | Pose Warping | Epic | https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine | full (reader) |
| O17 | Unexpected joint flipping | Autodesk | https://help.autodesk.com/cloudhelp/2017/ENU/Maya/files/GUID-AD60045C-67FE-4367-8AB7-C5F26485740B.htm | full (reader) |
| O18 | Avoiding bone popping in IK chains | BlenderNation, 2017 | https://www.blendernation.com/2017/11/27/avoiding-bone-poping-ik-chains/ | full (reader) |
| O19 | Common Mistakes in Game Animation | J. C. Delannoy, 2016 | https://www.gamedeveloper.com/programming/common-mistakes-in-game-animation | full (reader) |
| O20 | Tips for Animating Walk Cycles | Animost, 2025 | https://animost.com/tutorials/tips-for-animating-walk-cycles/ | full (reader) |
| O21 | Animating the Run Cycle | J. Zirpolo, 1999 | https://gamedeveloper.com/art/animating-the-run-cycle | full (reader) |
| O22 | A Walking Exercise | SIGGRAPH education | https://education.siggraph.hosting.acm.org/static/HyperGraph/animation/character_animation/walking/walking_excercise.htm | full (reader) |
| O23 | Overgrowth-style re-implementation | Texas A&M, 2016 | https://people.engr.tamu.edu/sueda/courses/CSC474/2016W/demos/ismithgr/index.html | full (reader) |
| O24 | Interpolating Multiple Animation Cycles | P. Castelein, 2022 | https://people.engr.tamu.edu/sueda/courses/CSCE450/2022F/projects/Peter_Castelein/index.html | full (reader) |
| O25 | Physics-based animation in Gibbon | E. Boxerman, 2022 | https://www.gamedeveloper.com/programming/deep-dive-physics-based-animation-in-gibbon-beyond-the-trees | full (reader) |
| O26 | Horse gait | Wikipedia | https://en.wikipedia.org/wiki/Horse_gait | part (reader) |
| O27 | Gait | Wikipedia | https://en.wikipedia.org/wiki/Gait | part (reader) |
| O28 | Froude number | Wikipedia | https://en.wikipedia.org/wiki/Froude_number | part (reader) |

# Facts read from the pages above (added 2026-12-25)
## O1 Johansen thesis, foot placement for any gait
Leg cycle starts at stance time (foot flattest). Footbase = segment of foot length, parallel to the ground; balance = atan((heelH-toeH)/footLen*20)/pi+0.5. Keytimes lift, off, strike, land; foot roll at least 0.2 of the cycle. Next print time = t + cycle*(1-legCycle). Predicted print = charPos + vel*dt + rot*stancePos, updated until strike; the previous print never moves. Two raycasts, heel and toe. Swing: lerp of the prints by flight progression + offset*sin(pi p); lift arc 2*hmax/pi*sin. Support weight (cos(2 pi legCycle)+1)/2+eps. Hip offset = hDesMin+(a*b)/(a+b), a=hDesAvg-hDesMin, b=hMaxMin-hDesMin. Foot aligned to the ground in stance, to the ankle's local rotation in flight. IK from scratch every frame. Stop: park each leg at its stance time.
## O2 Bollo: quintic from pose difference and velocity to zero, clamp initial velocity and acceleration. Phase match by (left foot - right foot) projected on the velocity.
## O3 robot quadrupeds, order LF RF LH RH: static walk T 1.00 s, duty .80, offsets 0 .75 .50 .25. Walking trot .50 / .60, 0 .5 .5 0. Trot .40 / .50. Flying trot .30 / .40. Froude: static .0009-.0024, walking trot .0024-.1517, trot to .74, flying trot .74-1.0. Blend over (D1+D2)/2*C, C=(1-Fr)*2 cycles at most. Shift offsets gradually.
## O4 HumanScore: joint range tolerance 15 deg; self collision share of faces mild .01, severe .03.
## O6 springs: exact damper x=lerp(x,g,1-exp(-ln2*dt/(halflife+1e-5))). Critical spring y=(4 ln2/(hl+eps))/2; j0=x-g; j1=v+j0*y; e=exp(-y dt); x=e*(j0+j1*dt)+g; v=e*(v-j1*y*dt). Character: spring on the velocity, position by its integral. Double spring: two in series, each hl/2. Quaternion: offset = scaled angle axis (x*inv(goal)). Inertialization: off=(src+off_old)-dst at the switch, decay to 0, output dst+off. Semi-implicit Euler unstable at large dt.
## O7 two-bone IK: clamp the target distance to [eps, l1+l2-eps], eps .01; clamp before acos; near straight the plane from cross(c-a,b-a) is unstable, use the knee-forward axis.
## O8 dead blending: extrapolate the source with decaying velocity, smoothstep to the target, keep the quaternion hemisphere. 1 s of extrapolation unusable, 0.2 s still jitters.
## O9: largest acceleration of the critical spring; 0 to 5 m/s with at most 2 m/s^2 gives halflife 1.27 s. 180 deg turn at at most 154.68 deg/s takes 0.60 s. Clip of a turn while running 0.63 s.
## O10 limits relative to a reference pose; unroll quaternions (w>=0 first, flip if dot<0); soft clamp tanh; swing-twist; projection flips sides beyond 180 deg. O11 exponential map jumps past 360 deg.
## O12 loop seam: match place AND velocity. t=clamp(dt/blend); d=x; c=v*blend; b=-3d-2c; a=2d+c; off=a t^3+b t^2+c t+d. Loop the root in character space.
## O13 foot placement order: ray per foot (length 2*height), smooth hit and normal clamp(10 dt,0,1) (8 to 12), pelvis down only, IK, rotate foot to the normal (skip if dot>=.9999). Weight 1 planted, 0 swing. No hit: keep the animation.
## O14/O15 CCD from tip to root, 2-5 iterations, biases the ankle. FABRIK 2-4 iterations, arms and spines. Tolerance about 1 mm.
## O16 Epic: StrideScale = locomotion speed / root motion speed, clamp .5 to 2. Orientation warp up to 90 deg with the spine turned back. Pelvis spring.
## O17 IK flips when a joint is over 90 deg from zero, worst at 180. Pole vector plus preferred angle. O18 keep limbs slightly bent.
## O19: a 180 deg stick turn passes zero, average the input over a window. Start a blend while the outgoing clip still has the blend length left. Long crossfades hide anticipation. Scale the speed curve by percent so zero stays zero.
## O20 cycle 24 frames per two steps, fast 12-16, slow 32-40+ (fps not stated). O21 run 20-30 frames, export 1..N-1, hip drops on the landing side, spine opposite to the hips. O22 16 frames per step at about 30 fps, arms lag 2-5 frames, bend toes for clearance.
## O23/O24: 2 poses (pass, reach) per side, interpolate local rotations, rate from speed. O25 Gibbon: phase from distance and centre of mass; no velocity jump at the grab; 5-10 iterations.
## O26-28 animals: horse walk LH LF RH RF about 7 km/h, trot diagonal about 13, canter 3 beats 16-27, gallop 40-48. Fr=v^2/(gL): walk to run about .5, amble to trot about 1.0, asymmetric gaits 2-3. Drosophila tripod, stick insect wave / tetrapod.
## Perception (abstracts and snippets): slide under 21 mm still visible in most conditions, corrected always preferred (Prazak 2011). Horizontal errors easier to see than vertical, added acceleration easier than deceleration (Reitsma & Pollard 2003). Kimodo: contact toe <.05 m, skate >.2 m/s. OmniControl / GMD: skate >2.5 cm at height <5 cm. PhysDiff tolerance 5 mm. UnderPressure: contact >5 % body weight. Vision language judges correlate about .57-.59 with people.
## Walking extras: arm swing 16/23/36 deg at 2/3/4 km/h (snippet). Arms 2:1 below .8 m/s.
