# Hemoglobine animation work

Every animation and every frame must come from the supplied animation compendium and be checked against it. The project supplies movement requests, the body and the objects to measure. The compendium supplies the motion. A pre-existing clip is a comparison, never a source for a new pose. A missing measurement stays unresolved until measured.

## What the checker covers

By default the runner checks the recorded audit manifest and all 45 listed files in `docs/animation-compendium`. Only those verified bytes enter the temporary reference directory. It also accepts the original zip. The archive SHA-256 is `f791798bf952193826904cc35dcdbb6768be57262979a29b22f343f77d1a69f9`. The runner verifies it and compares the installed human table byte for byte. Both Python gates run unchanged. No playback window is needed.

- Compare the body plan with the reference program, including both contacts and the loop seam. For running, also record the change from a hinge on the sole to the measured hinge.
- Measure the built clip after conversion to joint rotations. Check the scalar limits, combined swing cones, contact intervals, actual sole positions and capsule clearances. A solved build record describes the compiler result only.
- Capture the running animator separately. Include the startup, steady playback, transitions, mirrored use and interpolated samples. Preserve every failed gate and the full time interval. The graph and fitted skeleton can change the result.
- Apply CHECK-7 to the digit joints. For a hold, also measure the prop, grip mark and duration. Keep HAND-5 capsule results separate from GATE-34 and GATE-35 because the latter use a single pad radius. Each has limits near the web between fingers.
- Verify the family with deliberate faults on temporary copies. Record the remaining warnings, review the WORK-7 pictures and record which engine version actually plays. A green gate by itself cannot answer the picture questions.

## WORK-2 for standing, walking and running

AXES-1 through AXES-5 use one metre per unit. In engine coordinates the character's left is negative X, up is positive Y and forward is negative Z. Contact points are the measured heel, ball and toe on each sole. Read H, L and the arm clearance from the rig sheet. Keep the eyes with the head where the rig has no eye joint.

| Phase | Starts and ends | Pelvis and root | Left foot | Right foot | Trunk and head | Left arm | Right arm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stand | Both feet down until the request | Weight within the support polygon | Planted | Planted | Breathe and sway per UPPER-6 and UPPER-7 | Hang | Hang |
| Turn left | The turn request until both feet have settled | Follow the smoothed yaw and the clock of MOVE-4 | First flat-foot lift, swing, plant | Support, then follow with a step | Lead with the head by MOVE-5, lean by MOVE-7 | Follow the shoulder, hanging hand | Follow the shoulder, hanging hand |
| Start | Rest through the first walking steps | TIME-3 drives speed, MOVE-2 starts the clock | Lift from flat | Support then step | WALK-10, facing the path | Swing opposite the leg | Swing opposite the leg |
| Walk, first half | Left heel strike through right heel strike | Transfer weight across the two hips, rise over the planted leg | Heel, flat, ball | Roll off the toe then swing to the new print | Recorded trunk and gaze curves | Back to front | Front to back |
| Walk, second half | Right heel strike through left heel strike | Repeat with supports exchanged | Roll off the toe then swing to the new print | Heel, flat, ball | Recorded trunk and gaze curves | Front to back | Back to front |
| Stop | Braking request until MOVE-1 holds | TIME-3 to zero, keep the leg clock until standing | Complete any step, settle beside the body | Complete any step, settle beside the body | Return to standing at the final heading | Reduce swing with speed | Reduce swing with speed |
| Run, left support and flight | Left landing through right landing | Half-sine support then free fall by RUN-4 | Heel to toe then lift | Swing to land in front | RUN-7, head level | Back to front | Front to back |
| Run, right support and flight | Right landing through left landing | Half-sine support then free fall by RUN-4 | Swing to land in front | Heel to toe then lift | RUN-7, head level | Front to back | Back to front |

Both hands are free. Walking uses the hanging fingers of UPPER-9 and HAND-11. Running uses the HAND-11 grip on the reference bar. The target heading and travel speed are inputs. The gait tables, the actual length of the leg and gravity determine each contact time and stride. Starting toward the side or behind begins with the corresponding stepping turn. Footprints are world coordinates. At no time may a foot twist while it is planted.

For WALK-3, record the measured arm clearance across the five walks as one rig value. The compendium's `code/run.py` supplies the steady lean, arm centre and arc. It marks the latter angles as having no external measurement. The gate's default trunk, forearm and shank radii come from UPPER-3, also labelled without a separate measurement. The engine additionally checks the fitted mesh capsules.

## Repeating the measurements

From the engine root set `DWAR` to the absolute path of the game checkout. Use the checked-in book or set `BOOK` to the supplied zip. Keep the build in a separate output folder. Start with a clip whose compendium source exists.

```sh
BOOK="$PWD/docs/animation-compendium"
T="$DWAR/tools/turn.sh"
D="$PWD/out/gait-check"
mkdir -p "$D"
"$T" samples/studio/run.sh build walk_f run_f --out "$D" --trace
python3 -B tools/compendium.py --book "$BOOK" --examples
python3 -B tools/compendium_walk.py --book "$BOOK" --speed 1.4 --rig "$D/walk_f.rig.json" "$D/walk_f.plan.json"
python3 -B tools/compendium_walk.py --book "$BOOK" --run-speed 3.6 --rig "$D/run_f.rig.json" --adapted "$D/run_f.plan.json" "$D/run_f.reference.json"
python3 -B tools/compendium.py --book "$BOOK" --runner "$T" "$D/walk_f.clip" "$D/run_f.clip"
"$T" samples/animation/run.sh --capture walk --speed 1.4 --out "$D/steady.json" --start "$D/start.json"
python3 -B tools/compendium.py --book "$BOOK" "$D/steady.json" "$D/start.json"
python3 -B tools/compendium_faults.py --book "$BOOK" "$D/steady.json"
python3 -B tools/modules.py
```

For a time series use `studio walk REQUEST.json FILE.clip --trace TRACE.json`. The request contains the controller frequency in `fps` and an `inputs` array. Each entry has a frame count, speed in metres per second and turn rate in radians per second. Use `--request REQUEST.json` in the target comparison. The compiler runs the entire program at a multiple of the request frequency at or above 60 Hz under WORK-5. It keeps request boundaries intact.

For a complete scan omit the clip arguments from `tools/compendium.py`. The default scope is all stored human clips. Each run creates a new directory with the original output, the exported frames and `gates.tsv`. Exit status 1 means a check failed. Status 2 means part of the evidence could not be obtained. Use `tools/compendium_hands.py --book "$BOOK" HANDS.json` for the deliberate hand faults on a reload.

## WORK-9 observations on stored human candidates

The two turns use the normal MOVE-4 request, followed by the spring settling and any steps still in progress. The requested 180 degrees takes 133 control intervals at 60 Hz. The full clip lasts 4.35 s through the last landing. The 90 degree clip lasts 2.90 s. At each sampled step the original Walker supplies 30 reference vectors. The additional MOVE-3 clearance is the difference between the full recorded step's lowest sole point and the short step's lowest point at the same phase, floored at zero. The plan records that term separately. A height measurement never decides which leg is planted.

| Measurement | Result | What remains |
| --- | --- | --- |
| MOVE-4, FEET-3 and GATE-05 on the 90 and 180 degree clips | Largest steps 66.534 and 75 degrees. Both exports pass 12 checks without warnings and meet the 3% contact timing limit. Maximum drift 0.7 mm | Check the fitted animator, including entry and exit |
| UPPER-3 on the same turns | 349 and 523 frames. No crossings between the legs. Capsule overlaps of 2.9 and 8.4 mm occur beyond the two hip pivots | Keep both the capsule and posed triangle measurements |
| RUN-10 maximum loaded knee | 63.376 degrees at 3.6 m/s. 65.844 degrees at 6 m/s | Compare the latter with the measured 33.7 degrees at 5.8 m/s. Preserve the observation even when GATE-07 passes |
| MOVE-10 and MOVE-11 on the ascent captures | Ramp and stairs pass the hard gates and each approach passes 12 checks. Each full ascent has four warnings from the flat walking comparisons | The 14 degree course uses the last available 10 degree posture with the actual ground. Peak hip flexion reached 73 degrees against 55.39 on the ramp and 70.98 against 63.86 on stairs. Descent needs separate measurement |
| HAND-5 and RIG-8 | The additional finger capsule check still reports 4.07 to 5.25 mm near the bases. Shared pelvis folds appeared on 3 of 192 walking samples, 9 of 126 running samples and 87 of 216 sprint samples | Keep these failures in the report. Changes to mixed pelvis weights increased folds and were discarded |

The leg checker tests the same triangles at every frame. If all six corners of a crossing pair have their larger leg weight on the same side, the report records a skin fold. A tie, a mixed face or two opposite sides count as a possible crossing between legs. The original sprint had such crossings on 12 of 108 samples. The corrected sprint had none in 216 samples. Neither check measures the penetration depth of the triangles.

### WORK-7 picture observations

The reference mesh was drawn from both views with the stored clips. Times below identify individual cells of the sheets. The offline pictures show the compiled movement. They cannot establish the fitted animator's result.

| Clip, view and time | Question | Observation |
| --- | --- | --- |
| walk_f, side, 0.000 to 0.247 s | Does the rear foot move as planned? | Yes. The heel rises, the toes leave the floor and the knee bends as the foot travels forward. |
| walk_f, front, 0.378 to 0.708 s | Do the hands pass through the trunk silhouette? | No. Both hands remain outside the waist outline. The view cannot resolve the skin between fingers. |
| run_f, side, 0.132 to 0.265 s | Does the loaded knee extend and release the foot? | Yes. The deep bend opens and the rear foot rises onto the toe. The loaded knee angle needs the separate RUN-10 comparison. |
| run_f, front, 0.232 s | Are the feet independently readable? | No. The inner edges meet in projection. The side view separates the leading and trailing feet. |
| turn_180_l, front, 0.867 to 1.483 s | Does the head turn into the new facing? | Yes. The face turns ahead of the chest, followed by the feet. A timing plot is still required to compare chest and pelvis. |
| turn_180_l, front and side, 1.733 s | Can the two feet be distinguished? | The front view hides one leg. The side view separates the heels. |

To repeat the turn checks, use the same environment as above. The final command includes the supplemental skin checks and can return a failure even when both original gates pass.

```sh
"$T" samples/studio/run.sh build turn_180_l --out "$D" --trace
(cd samples/studio && "$T" ./out/studio motion "$D/turn_180_l.clip" "$D/turn_180_l.json")
python3 -B tools/compendium_walk.py --book "$BOOK" --request "$D/turn_180_l.request.json" --rig "$D/turn_180_l.rig.json" --playback "$D/turn_180_l.json" "$D/turn_180_l.plan.json"
(cd samples/studio && "$T" ./out/studio questions "$D/turn_180_l.clip" "$D/pictures")
python3 -B tools/compendium.py --book "$BOOK" --runner "$T" --legs --skin "$D/turn_180_l.clip"
```

## WORK-2 for the deer walk and trot

Use the hoofed gait from BEAST-1 through BEAST-5 and notes/03 sections 3, 4, 6 and 7. Measure standing hip height and each chain on the deer. The input supplies only travel speed and forward direction. Use the horse rows of BEAST-2 and the shortest periods of their BEAST-3 intervals for the least reach at those speeds. Here LH and RH are the hind feet and LF and RF the front feet. Time is a fraction of the stride.

| Gait | LH | RH | LF | RF | Body and head |
| --- | --- | --- | --- | --- | --- |
| Walk | Land at 0 | Land at 0.50 | Land at 0.25 | Land at 0.75 | Pelvis low at each hind landing, withers low at each fore landing. Head follows pelvis. Side bend travels toward the back. |
| Trot | Land at 0 | Land at 0.50 | Land at 0.47 | Land at 0.97 | Head, withers and pelvis fall together to mid support, then rise toward flight. Spine stays stiff. |

Every landing fixes a print in the world for 0.60 of the walk or 0.45 of the trot. The front leg carries on a straight wrist. The hind knee faces forward and the hock back. In swing fold the distal joints first, reach the proximal peak in mid swing and stretch for landing. BEAST-4 gives the vertical ranges in metres after dividing its millimetres by 1000. FEET-7 limits height before the legs are solved. Use all four contact sites of each hoof on playback. Count the supports, test the timing and travel of every plant including the seam and count the two crests on every stride. Keep the original clip as a control measurement only.

### Deer walk playback and deliberate faults

The deer request at 1.4 m/s gives Fr 0.2561 on the standing hip. The offsets and duty above produce a 1.4 m stride in 1 s. With a rigid hoof the ball of the foot cannot roll independently. The compiler removes the two roll offsets from FEET-10 progress, uses TIME-11 to match the velocity of the planted print and applies MOVE-3 clearance to the rigid sole. The first height peak of the recorded ball times the distal fold. The 24 degree excursion is the Q14 walking measurement cited by BEAST-5. The Q14 side bends come from notes/03 section 6. These are cross-species reference measurements. The locations, hinge axes, stops and the width of the prints are from the deer.

| WORK-8 round | Observed outcome |
| --- | --- |
| Existing deer clip as a control | 24 failures on the original 33 measurements. Its 0.90 s stride and vertical ranges differed from the BEAST rows. |
| Initial solve | 0.344 mm maximum hoof error. The effective reach omitted the proximal hinge stop. Mid-swing contact produced 222 mm drift. |
| Measured reach and clearance | Error below 0.001 mm. The additional TIME-4 check caught a speed change of 8.01 m/s in the foreleg. |
| Match the endpoint velocities | 3.44 m/s change at 100 Hz. The 300 Hz replay measured 5.447 mm drift during release. |
| Solve the intermediate poses | 45 checks passed on 600 samples at 200 Hz and on 1,800 at 600 Hz. Maximum drift 4.168 mm. All 4 deliberate faults detected at both rates. |

The reference contact reader counts a foot whose sole is still within the contact band at the end of a recording. FEET-3 pairs the entry and release edges cyclically, keeping every edge and the 3% limit. The new BEAST checks measure every frame, including swing direction, support plans, actual site heights and the speed changes of each named bone. Chapter 12 limits the original body script to bipeds.

```sh
D="$PWD/out/deer-review"
mkdir -p "$D"
"$T" samples/studio/run.sh build walk_f --creature deer --out "$D"
for rate in 200 600
do
    (cd samples/studio && "$T" ./out/studio animal-motion "$D/walk_f.clip" "$D/$rate.json" --creature deer --fps "$rate")
    python3 -B tools/compendium_beast.py --book "$BOOK" --speed 1.4 --gait walk --faults "$D/$rate.json"
done
```

### Human stops and skin measurements

The fast walk brake used to trigger GATE-41 at playback sample 96. The last trailing leg unloaded during a 1.1 m/s change of speed at the little finger. Using the 0.50 s upper end of the chapter 08 walking brake range, both requests now pass the 12 original body and 9 hand checks. All 30 reference vectors agree at all 184 and 174 planned poses. The measured stops have 367 and 347 playback samples. RIG-8 still sees 9 and 25 same-side leg folds.

In the same two stops and run_f, HAND-5 flags depths of 5.249, 5.249 and 4.073 mm between fitted capsules. The rest and posed surfaces bound 2,202, 2,082 and 756 such segments respectively. None of those segments intersects an intervening surface. Preserve the raw capsule reports alongside these measurements. The running fist still has skin folds with shared weights.

The running and sprinting brakes stop in 1.4255 m over 0.8182 s and 4.1658 m over 1.3636 s. Each passes the 13 body gates. The seven measured braking contacts land between 0.39 and 0.44 m in front of the projected mass. The 3.5 and 3.6 m/s walk and run transitions covered 21,439 samples over 24 direct and gradual actions. Both reference and fitted rigs passed before and after ground handling. The moving turn checks cover 8,856 samples, with a maximum fitted sole rotation of 0.024689 degrees over a contact.

At 0.20 to 0.32 s in the side sheet of the walk, the advancing front hoof moves forward and reaches the ground. Between 0.32 and 0.40 s the rear hoof rises and swings under the body. At 0.40 s two lower legs overlap in projection. In the front sheet at 0.40 s the rear pair is obscured by the front pair. The sheets show the measured capsules. An intersection measurement is required before treating the projected overlap as resolved.

The new UPPER-3 measurement confirmed the crossing seen in the side sheet. There were 480 intersections in 1,800 samples, with 42.238 mm maximum penetration. An offset in mid-swing still had 1.57 mm penetration and exceeded the hoof cones. Putting a waypoint in the shared swing cleared the capsules but caused 6.17 mm drift and six speed discontinuities. The accepted iteration instead separates the two lines of prints, keeping their mean width constant. The search over the measured half-track required 35.933 mm per track. The revised front sheet separates all four hoof tips at 0.40 s. The side projection still overlaps at 0.40 s. The measured 3D gap is now positive at every sample. The minimum was 0.224 mm at 600 Hz. Maximum contact drift was 4.169 mm. All 46 checks including UPPER-3 passed at both rates.

The straight 6 m/s sprint uses a direct start, steady running and a stop requested at an available contact. The three live input rates each passed 13 checks before and after ground handling. Free changes of speed and interruption of the initial launch still require their own coverage.

### WORK-2 revision for the deer trot

Both speed requests need shorter steps on this rig. The 0.60 s trial from the horse row pushed the hind thigh to 111.7% of its cone at 3.2 m/s and 155.3% at 4.0 m/s. Both trials lost the two measured flights. Keep those failures in the comparison. For the next trial use the general trotter relationship in notes/03 section 5, Q20. At the same speed a trotter takes about half the step length of a running biped. A full trotting stride of two steps then covers the distance of one biped step. FEET-15 gives the stride period from that distance and speed. Verify against the cadence in the supplied run.py and report the horse period separately. The leg order and duty still come from BEAST-2. The two diagonal supports cover phases 0.97 through 0.45 and 0.47 through 0.95. Each interval ends with a JUMP-1 flight. BEAST-4 puts the common low point halfway through each support.

The 200 interval trotter exposed a TIME-4 discontinuity at release. Match the rigid hoof to the FEET-10 clearance curve over the BEAST-2 flight with TIME-11 endpoint slopes. Round time once at the end of the phase calculation so all subdivisions agree with the stored contact edges. Measured flight lasted only two samples with 200 intervals. GATE-06 needs four samples. Doubling the stored rate gives four measured and eight planned samples in every flight. The higher-rate replay measures 13 airborne samples per flight.

| Request | Q20 period | Lowest capsule clearance | Maximum drift | Measured acceleration at keys and at triple rate |
|---|---:|---:|---:|---:|
| trot_f | 0.356151 s | 46.647 mm | 0.253 mm | −9.795 and −9.895 m/s² |
| trot_f_4 | 0.338181 s | 0.227 mm | 0.300 mm | −9.800 and −9.900 m/s² |

For each speed, all 50 checks passed over 1,200 stored and 3,600 interpolated samples. In addition to the extrema, compare every pelvis, chest and head height to an independent solution for the support cubic and the airborne parabola. Worst residual 0.0045 mm. All five deliberate faults were detected at both rates. For WORK-7 at 3.2 m/s the fore and hind legs line up in front view. At 4 m/s the front view separates their tracks and the side view brings the hooves close at 0.135 s. UPPER-3 measured positive clearance throughout both loops.

Reproduce using the same variables as for the deer walk, with BOOK pointing to the zip. From the studio sample folder run the following for each request, using the speed in the request.

```sh
for rate in 60 3100; do
    "$T" ./out/studio animal-motion "$D/$name.clip" "$D/$name-$rate.json" --creature deer --fps "$rate"
    python3 -B ../../tools/compendium_beast.py --book "$BOOK" --speed "$speed" --gait trot --q20 --faults "$D/$name-$rate.json"
done
```

### H3 source isolation and depth

The compendium build path now opens the rig and only the props named in its dependency record. The previous USE-3 return had read the authoring style. The replacement reads the joint delay in POSE-5 and arm decay in use.py and solves TIME-3. Rebuilding without style, gestures and authoring arm poses reproduced the revised rifle clip and its source hash exactly. The walk, run and all three deer outputs also matched.

The integrated rifle example passed 12 body and 29 hand gates over 755 poses, with three GATE-39 gaze warnings. The 5.048 mm HAND-5 base capsule flag remains visible. The skin comparison recorded 4,530 continuous webs, zero separate or unresolved lines and zero distinct digit triangle crossings. Maximum prop penetration was 1.492 mm. The head-mounted eye has no independent eye rotation. This example does not replace the world rifle action.

The VIEW-6 studio depth report at a requested 120 Hz rounds up to three subdivisions, or 1,132 samples. With 0.25 m of room and 0.05 m near, 778 samples lost visible vertices to the world near plane. All needed a separate range. The posed sleeves, arms and held props cleared both the five rays and the full two degree cone in every sample. This measures the offline renderer.

### WORK-2 for the deer gallop

Test 6, 9 and 11 m/s separately. BEAST-1 gives a gallop on the measured hip. Use the rotary gallop of BEAST-2, including its 0.20 duty and offsets 0, 0.13, 0.63 and 0.49. Use the matching BEAST-3 greyhound reference period of 0.29 s (Q36, 16 m/s) as a fixed cross-species trial. FEET-15 sets total travel from each request. Retain the two observed support durations 0.33 and 0.34, separated by flights of 0.16 and 0.17. The 0.01 differences follow from the actual row arithmetic. Measure both flights independently.

Use the half-sine ground force in run.py once per support pair. Each pair has half the impulse required by the stride. Integrate to a periodic height with JUMP-1 free fall between supports. Q22 and BEAST-4 put the extended spine in the first flight and the rounded spine in the second. Q9 puts the peak farther back later in the cycle, at the trailing hind landing. Use the measured flexion range about neutral of the deer's two back hinges for the first reach trial. Check the directions, extrema, one withers peak per stride, all four hoof tracks, joint limits and self-contact on the complete played pose.

### Low posture and directional steps

The requested eye clearance is 1.15 m. UPPER-15, UPPER-16 and F22 on the measured human give 105.118 degrees of knee flexion and a 39.961 degree trunk incline in the resting pose. Minimum balance margin was 48.06 mm. Ankle movement was 0.00064 mm. The unmodified checker passed 14 gates over 21,600 samples. F22 provides the contact placements, timing and key sequences for the crouched gait. P2 limits pivot and F13 supplies lateral orientation.

| Input | Body gates | GATE-22 warnings | Opposing leg crossings |
|---|---:|---:|---:|
| Idle with low clearance | 14 | 0 | 0 / 7,201 |
| Forward 1.0 m/s | 25 | 2 | 0 / 204 |
| Backward 0.8 m/s | 23 | 2 | 0 / 210 |
| Left 0.8 m/s | 22 | 2 | 0 / 210 |
| Right 0.8 m/s | 22 | 2 | 0 / 210 |

The warning compares low knee motion to the upright walking recording. All five clips still have same-side folds. No change to the skin or checker thresholds was made. Each stored clip and its dependency record were byte-compared with the measured files before rerunning check.py.

### W5 terrain measurements

Preserve the raw GATE-19 test even on stairs. The actual course height is recorded separately to explain its result. For example, in one 10 degree descent the reference pelvis dropped 50.2 mm over frames 130–148 while the course dropped 64.8 mm. The fitted pelvis dropped 51.7 mm over the same interval. The 16 starts and eight ascents passed the hard gates, while all eight descents retained GATE-19. Keep the 17 reference and 18 fitted warnings in the measurements. Both rigs use the same replay inputs.

### World rifle reload

The third-person request uses the measured rifle, magazine and belly mark. Rebuilding both views on the integrated compiler reproduced the original measured files and their dependency records. The first-person file is a separate example. With no first-person camera attached, the world action passed 12 body gates and 26 hand gates over 1,132 poses. Retain the three GATE-39 gaze warnings. The largest box turn was 0.0008 degrees over five holds, the worst handoff midpoint error 0.056 mm and the seating distance 49.949 mm with 0.0141 degrees of box axis deviation. The head turned at most 18.720 degrees with a peak speed of 56.111 degrees/s. Peak wrist reach was 97.479% left and 54.931% right. Skin comparison found all 6,792 raw finger contacts inside continuous webs. All 1,132 poses had zero distinct digit crossings on the 42,152 hand triangles. The raw 5.048 mm capsule flag and the measured 1.492 mm maximum overlap with the prop remain in the evidence.

### WORK-8 rotary trials

At 9 m/s the initial stance-to-swing join caused 5.588 mm of slide at triple rate. Return to the FEET-10 progress curve at the first recorded ball peak. Complete the flat release within the 3% FEET-3 interval. The 6 and 9 m/s requests then cleared the checks. At 11 m/s the unmodified hind and front tracks had 42.05 mm penetration. Moving only the tracks still left the shins 20.97 mm inside each other at 55 mm offset. The Q36 284 ms, 19% duty trial also failed. Retain the original BEAST-2 and BEAST-3 row.

For the 11 m/s request the same UPPER-3 search now turns the FEET-9 knee pole during swing to separate the shins. The angle follows from the passing width and bend radius. TIME-11 gives zero slope at both ends and a peak at the midpoint of the gathered flight. The two-axis hoof uses the yaw required by the resulting hinge orientation. No planted foot gets the correction. The necessary track offset was 29.165 mm. The other two speeds required none.

| Speed (m/s) | Minimum capsule gap (mm) | Maximum slide (mm) |
|---:|---:|---:|
| 6 | 75.629 | 1.827 |
| 9 | 13.216 | 2.744 |
| 11 | 0.236 | 3.350 |

WORK-7 front and side sheets show the back extended near 0.116 s and gathered at the seam at all three speeds. At 11 m/s the fore and hind legs overlap in side view at the seam while the front view separates the tracks. WORK-5 checks 600 and 1,800 frames at each speed. Use the trot commands with `--gait gallop`, without `--q20`, at requested rates 60 and 1800. Integrate the sampled half-sine forces independently and compare the pelvis on every frame. Check both back joint angles from the measured directions against the cubic from Q9 and Q22. Test all six measured flights and all six registered flights.

### WORK-2 for the bear walk

The requested speed is 1.3 m/s and the measured rear hip is 0.69 m high. BEAST-1 gives a walk. Start from the BEAST-2 and BEAST-3 walk used for the full-size four-legged reference. Notes/03 section 7, Q16, identifies a bear as plantigrade. Use FEET-6 with separate front and rear measurements from heel through toe hinge to toe tip. FEET-10 supplies the swing from walk.py. BEAST-2 supplies the contact clock. Solve the elbow and knee with FEET-7 through FEET-9, and point the paw and toe from the recorded pitches. Check the contact intervals and every sole site against check.py. Check the actual body extrema and the elbow and knee directions over three played cycles. The bear has a toe hinge after its ankle, unlike the deer's rigid hoof.

The first rear heel moved 9.129 mm. Applying the recorded MOVE-3 share and the 0.9 phase heel lock brought it below 1.54 mm. The fore wrist was first measured against a vertical cannon even though the bear's paw extends forward along the ground. Use its measured neutral palm angle. On that basis the first wrist peak still followed the elbow by six frames at 600 Hz. Q15 and BEAST-5 move the initial wrist fold to the first ball peak, with a TIME-11 return by mid swing. That left a 2.539 m/s speed change in the elbow near extension at 200 Hz. The F22 reach target of 0.985 from the FEET-7 notes cleared that change.

The bear walk passed 46 checks at both 200 and 600 Hz. Maximum drift was 2.294 mm at 600 Hz, with 13.663 mm including toe release. Lowest point was −1.708 mm. The fore wrist peaked before the elbow at 567 and 579 on the first complete left swing. The side sheet shows the right front paw rolling off its toe at 0.36 s and folding at 0.40 s. The front view shows two separate tracks. All 2,400 ankle targets agreed with the independent walk.py evaluation within 0.00094 mm. Use the native animal-motion export for the position comparison.

```sh
python3 -B tools/compendium_paw.py --book "$BOOK" --gait walk --speed 1.3 "$D/walk_f.keys.json"
```

### WORK-2 for the bear gallop

At 4, 7 and 9.4 m/s use the BEAST-1 boundary of 2 for this animal. The slowest gallop request has Fr 2.364. The higher changeover at 3 remains appropriate for the deer. Test the rotary BEAST-2 schedule and Q36 timing with the same two measured sole and toe assemblies as in the walk. Preserve the failed trials, including any deviation from Q22 spine motion, the two supported peaks in angular flexion, the measured flights and the FEET-6 contact path.

The first Q22 trial rotated the spine from a fixed pelvis. One wrist missed by 117 mm. Sharing the small pitch between the shoulders and hips brought the legs into reach. A flat sole exceeded RIG-5, so the paw follows the three FEET-6 pivots with the BEAST-2 contact clock. The Q14 and Q15 fold comes at the first peak of the recorded ball. The front wrist bends about the toe hinge and the hind ankle folds relative to its standing angle. FEET-7 also limits shoulder height by working back along the straight wrist. The walk file still matches byte for byte.

At 4 m/s, switching the airborne pivot on the sign of the pitch gave 48 TIME-4 pops in three cycles. TIME-11 now joins the toe and heel pivots over the swing. The FEET-3 window also brings the roll to rest at contact and release. The original WORK-12 single-frame gravity fault escaped the fit to the full flight at 1,200 intervals. The verifier now repeats the GATE-06 measurement over each half that contains four or more frames.

All three speeds passed 53 checks and caught all five planted faults at both 400 and 1,200 intervals per stride. The 14,400 ankle targets from walk.py agreed within 0.0024 mm. Maximum drift was 0.906 mm, or 36.126 mm counting toe release. The lowest support reached −1.710 mm. WORK-7 front and side views show the hind pair lifting before the fore pair, the extended back near 0.116 s and the rounded back at the seam. The 0.29 s period comes from the Q36 greyhound example.

### Rifle holds

The world rifle aim and ready holds each passed 14 body and 14 hand gates with no warnings in 1,350 poses. A second build exactly matched both clips and dependency records. The aiming request measures the notch's top at 0.091 + 0.012/2 m, the post at 0.088 + 0.020/2 m and the stock side at 0.0175 m in the rifle model. The computed roll was 15 degrees. Rear and front rays remained within 0.00007 and 0.00006 degrees of the eye axis over the hold. Cheek offset was at most 0.0624 mm. Both holds had 0.0002 degrees of maximum grip turn. Peak reach was 96.392% ready and 97.885% aiming.

### Low posture transitions

Rerunning the integrated F22 and TIME-3 audit reproduced all 2,306 moving target pairs to within 0.0020 mm. The four actions were a forward start and stop and the 90 and 180 degree starts. Together with the four moving loops and idle they cover 24,458 body samples with the eight knee warnings described above. The separate leg comparison measured 0 opposing leg crossings over 10,059 samples. Same-side folds remain visible.

### Directional walking

All six backward and lateral walk variants reproduced the 11,160 vector comparisons from F22 within 8.8e−15. Ankles agreed to 0.003 mm. There were zero opposing leg crossings in 1,422 mesh samples. The original checker recorded 134 gates without failures and six GATE-21 advisories. Vertical travel measured 55 and 119 mm backward, 54 and 70 mm sideways.

### Pistol holds

Each of the two holds passed 12 hand and 14 body checks in 2,025 poses and reproduced its clip and source record byte for byte. The prop supplies one sight. The muzzle axis is an additional measurement. The mesh check found the thumb surfaces crossing throughout the first aim build. The compiler now checks the actual skin before selecting a grip. The new aim grip required HAND-6's 2 mm allowance less the 1 mm UPPER-1 solver tolerance. Ready kept the same angles. Both clips and the source records reproduced byte for byte. The records now include the weighted hand mesh. The full skin pass found no distinct digit crossings, no separated webs and no unresolved pairs. The raw capsule checker still counted 12,150 continuous web contacts in each held action.

### Directional running and limp

The integrated audit reproduced 7,650 target vectors for the backward and two lateral runs within 1.26e−15. Maximum ankle error was 0.0012 mm. The 52 motion checks passed without warnings. Of 756 skin samples none crossed the opposite leg. Same-side folds remain visible in 105 of 252 backward samples and 21 of 252 in each lateral direction.

C22 changes the load on the left leg. The two F22 duty endpoints set the asymmetry with equal double support. The 4,110 vector comparisons agreed, ankles were within 0.0025 mm and 408 mesh samples had no opposing crossings or same-side folds. The comparison with ordinary walking retained three advisories for asymmetric duty, 65 mm pelvic travel and reduced knee bend.

### Live pace changes

The offline replay at 30, 60 and 120 Hz input covered 38 command sequences on the reference rig and the fitted rig. The 33,852 reference and 33,763 fitted frames passed the 152 before/after ground checks, planned FEET-3 intervals and RIG-5 limits. For each rig 86 MOVE-8 pressure points placed the ankle 0.396 to 0.416 m ahead of the drawn centre of mass. At 7.35 m/s peak stance knee bend was 71.83° and 73.66° respectively. These remain below the hardest-stop band.

### Standing on the injured leg and the jump sequence

The integrated C22 stance reproduced 108,030 vectors across 21,600 samples. Its worst ankle error was 0.002 mm. The injured leg stays turned and straighter while the other leg takes the load.

For the jump sequence, the three stored clips match the measured exports byte for byte. The 9,030 comparisons in compendium_jump.py agreed within 7.8e−16 with ankle errors below 0.001 mm. The game inputs are 3.2 m/s vertical launch and 9.8 m/s² gravity. The TIME-11 curve ends at the requested speed. The last recorded interval averaged 2.885 m/s. The first sampled speeds after soft and hard contact were 3.315 and 5.937 m/s. The two JUMP-1 passages matched the arc to within 0.0007 mm. The original jump start skin measurement included 27 same-side folds.

### Weapon controls

USE-10 gives the finger contact sequence. The named prop guides span 60 mm on the pistol and 70 mm on the rifle. Both actions passed the 12 body and 12 hand gates in 313 measured poses. The pistol supplies a slide point without a separate moving surface. Its maximum finger gap was 0.112 mm. The rifle bolt is a separate group of 56 triangles. The contact ray reaches its skin 13 mm beyond the landmark. The studio eye and film paths move the group with the control. Across 313 poses, all 32 bolt vertices and all 959 stationary vertices matched, and the finger gap stayed below 0.141 mm. This evidence covers the contact and studio model only. The full support release and game playback remain unverified.

### Dog walk and trot

Use the animal's measured three moving segments above a toe pad (Q16). BEAST-1 chooses the gait at the requested 0.74 and 2 m/s. Q14 supplies a 0.8 s shepherd walk and Q20 a 0.44 s running dog stride. FEET-15 applies those reference periods to the requested speeds. BEAST-2 gives the four clocks. Q2 supplies the body travels, Q9 and Q14 the lateral spine wave. Use the first and last of the four vertebrae for the two specified bends.

Starting with a fixed shoulder put the elbow through the ribs. The shoulder blade now swings as a segment of the leg (Q16) and the pole search uses the rig's swing and twist stops. UPPER-3 checks the actual fitted tapered capsules. A search stopping at the first feasible angle caused 72 TIME-4 pops. Continuing to the feasible angle nearest the FEET-9 direction removed them. The single-axis toe hinge stays level by counter-rotating the lower leg. FEET-10 and MOVE-3 use the recorded ball progress and sole clearance. In the trot the clearance is measured on the mid-swing arch in walk.py. A full clearance requirement on the descending part raised the elbow into the torso.

BEAST-12 follows the four tail segments, with gravity, 0.99 inertia, four length and collision projections, and P14's rest pull with the rig stiffness. A hit behind the joint turns the tip in the opposite direction. The ten-second stationary check rejected the first walk step size at 35.83 mm/s. TIME-13 substeps now use the faster gait's time interval as the upper bound. Both checks measured zero endpoint speed at rest. The solver reads the original parent poses through the full integration, including the loop seam.

| Gait | Stored intervals | Playback frames over three cycles | Checks per rate | Worst target error | Smallest gap |
|---|---:|---:|---:|---:|---:|
| Walk | 200 | 600 and 2,400 | 50 | 0.00058 mm | 0.098 mm |
| Trot | 800 | 2,400 and 7,200 | 54 | 0.00082 mm | 0.006 mm |

Each rate caught all planted WORK-12 faults. The separate archive comparison used 12,000 toe-joint targets. The WORK-7 views show fore and hind support alternating in the walk, the diagonal pairs in the trot and a clear passage of the elbows beside the chest. The minimum trot clearance is small enough to warrant repeating the check after any change in skin fit.

Run studio with animal-motion, the candidate clip, an output JSON path and --creature dog. Use --fps 60 for the stored clock, 749 for the dense walk and 5400 for the dense trot. The optional --geometry exports fitted capsule endpoints and all local joint angles.

```sh
python3 -B tools/compendium_beast.py --book "$BOOK" --speed 2 --gait trot --faults "$D/trot_f.keys.json"
python3 -B tools/compendium_pad.py --book "$BOOK" --request assets/animation/dog/compendium/trot_f.json --width-mm 62 "$D/trot_f.keys.json"
```

For the walk, substitute the walk request and keys, the walk gait, 0.74 m/s and the 47.04492 mm passing width printed by studio.

## Four planted feet

For the deer, bear, dog and hare idle, start with four measured prints and keep them in place. Use the 60 second UPPER-6 and UPPER-7 standing clock above. Apply ventral motion down and cranial motion toward the head. The measured belly, rib joint and chest follow the 5, 3 and 2 mm excursions with POSE-5 delays of 40 ms. Counter at the neck. Solve the FEET-7 standing height once over all keys. Size the U12 transfer from the wider support track and the fraction of mass carried by the trunk. Check the result at the actual centre of mass. The dog tail also uses the BEAST-12 chain above.

Run Studio animal-motion with --creature and --fps 60 for each idle and give the exports to tools/compendium_quiet.py with --book pointing to the supplied archive. This run took 21,600 samples per animal including the midpoints over three loops. The first hare solve swung the hind feet outside their cones. Its shin has a twist axis along the lower leg. Using it to keep the sole level preserved both the knee direction and the foot contact. The first dog solution fixed the pads but its front ankles moved up to 15.158 mm. Holding the metacarpals at their measured neutral inclination brought the ankle error below 0.001 mm.

| Rig | Minimum weight transfer held 7.5 s | Smallest support margin | Maximum joint, tip or site speed |
| --- | ---: | ---: | ---: |
| Bear | 11.0655% | 206.410 mm | 0.048914 m/s |
| Deer | 11.7916% | 117.025 mm | 0.044725 m/s |
| Dog | 11.4588% | 76.807 mm | 0.042323 m/s |
| Hare | 12.5226% | 44.209 mm | 0.045255 m/s |

All 56 comparisons passed. The front and side WORK-7 sheets show the same stance with the feet superimposed in side view. Use the separate measured tracks to distinguish the two sides. The exports cover individual loops. Independent starting phases and rate changes between states require a separate TIME-14 playback check.

## Wingbeats and glides on the two bird rigs

BEAST-11, Q37 and P16 define one beat. Start at the upper extreme, pass through level at a quarter cycle, reach the lower extreme halfway, fold at three quarters and return fully extended. The glide holds the level spread pose. The 14 Hz clock is the songbird reference used to measure both retargets. It does not establish a goose frequency. The driver in wildlife/bird_body.blood sets wing_rate from its own requested frequency multiplied by clip duration. The current driver range in bird_flight.blood is 5.2 through 9.2 Hz. This separate runtime rate, blend and mesh scaling are still open.

The wing spans at opposite midpoints measured 0.40000002 and 0.39999979 of full reach. The first goose solve missed the tip elevation by 2.016 degrees because the flex axis had been projected perpendicular to the swept upper arm. Using the measured projected axis gave a maximum error of 0.001519 degrees on bird and 0.001159 degrees on goose. The trunk rose by 9.775 and 22.886 mm as the wings went down. RIG-10 vertical centre drift stayed below 0.001 mm. The rig collision lists concern the legs. An additional check using check_hands.segments on nonadjacent wing pairs and the larger capsule radius found minimum gaps of 10.018 and 33.484 mm.

Export each clip with Studio animal-motion --geometry --fps 8400. Pass the JSON paths and --book to tools/compendium_wings.py. All 56 comparisons passed over 9,600 poses. WORK-12 rejected a frozen left tip, a locked right elbow, shifted mass and a wing capsule inside the pelvis. A separate challenge to the four-foot reader rejected a reversed clock, 10 mm pad slip, an omitted support and a displaced centre of mass.

WORK-7 front, 0.018 s and 0.054 s on both rigs. The spread wing passes level on the way down and the tips come in on the way up. The side sheets hide the straight wings at 0.018 s but show the folds at 0.054 s. The glide sheets show no change at those two times. The original frame cropped the wingtips. Each view now fits the entire set of capsule endpoints and preserves its scale between poses.

## Food pinch and three bites

HAND-10 uses the measured 52 mm food grip, UPPER-8 the two endpoints of each carry, and the food bite marker targets the mouth. The first pose passed the original hand gates but the index and middle finger surfaces crossed. A constrained spread search now checks the skinned surface when building the grip. The integrated build matched the hand solver output byte for byte. Run Studio motion with --hands --skin --fps 120 and again with --kind action --fps 120. Run the two archive readers and tools/compendium_view.py on the clip and the hands export.

All 24 original checks passed. Across 1,279 played samples the distinct digits had zero surface crossings, the largest pad gap error was 1.968 mm and the largest food penetration was 1.980 mm. Maximum bite miss was 0.00019 mm. All six reaches had one wrist speed maximum. The supplementary HAND-5 finger capsule report still reaches 5.235 mm. All 7,674 such segments ran through the continuous finger web. Keep the raw failure visible.

Studio hand-rig --bounds finds lower bounds of 2.13862 and 2.13876 mm on the left and right index and middle base sphere overlaps across the legal swing cones and palm cupping range. Rotating these joints alone cannot meet the 2 mm test on that geometry. The hand mesh and the capsule reader remain unchanged.

## BEAST-10 lateral wave

Start the ordinary fish at the snout zero crossing. Q32 gives both the amplitude and phase at each of the six stations. Solve world yaw between consecutive stations and subtract the preceding yaw. Only the lateral translation of the trunk, its heading and the relative headings of the head, two spine joints and tail are needed. Use the P15 clock from notes/07 section 9, with t in seconds and the faster 1.5 multiplier on thrash. This gives reference periods of 6.283185 and 4.188790 seconds. The game asks for thrash while airborne. Its external launch, roll, state changes and timing are outside this comparison.

Run animal-motion --geometry --fps 120 and tools/compendium_fish.py --book with the two exports. Across 2,262 and 1,512 samples respectively, maximum six-station errors were 0.003914 and 0.008738 mm. Both head half widths measured 25 mm and both tail half widths 100 mm. The successive crests reached the tail after one beat in both. All fourteen checks passed. The --faults pass reversed time, froze the tail and put the last capsule into the first. All three were detected.

WORK-7 front and side, 1.250 and 4.700 s on swim. The tail is mostly hidden behind the body from the front. Its elevation stays level in side view. The extra top sheet shows the tail tip on opposite sides of the trunk at those times. On thrash the same reversal occurs between 0.831 and 3.140 s.

## Two-handed pour and downed support

Both hands share the measured can. The right hand holds its handle and the left holds its base. The scene provides the bowl.above position and normal. It provides no bowl surface for a clearance test. The first pose violated GATE-14. The revised grip solver checks the whole forearm against the body before comparing USE-3 strain. The integrated build matched the measured output. On motion --kind stand and motion --hands --skin at requested 120 Hz, all 28 original checks passed over 2,025 samples. The spout was within 0.00048 mm and 0.0235 degrees of the target. No separate digits crossed. The 12,150 raw HAND-5 reports were all within the continuous web.

Three R35 downed candidates use the measured support mesh. Over 1,350 samples per clip, the minimum support margins for down_hurt, down_hand_up and down_pistol were 243.36, 70.71 and 60.50 mm. Minimum skin heights were −0.55, −0.55 and −4.85 mm. The additional HAND-5 maxima were 5.249 mm on the two free poses and 5.521 mm with the pistol. The rifle stand-in and live ragdoll override require separate checks.

## Perch and goose standing

The bird rigs have one rigid body carrying both the belly and chest sites. Match their U11 heights with a pitch and translation. UPPER-7 and FEET-7 keep both feet over the rest prints while the head stays level. P16 couples the upper arm sweep to the folded wing. Use the Q37 mid-upstroke elbow and wrist solve and sweep toward the tail within the measured shoulder range. Include wing pairs outside the stock foot collision list.

The standing checker now reads two supports for birds and four for the quadrupeds. All 82 checks passed after rerunning all six rigs. Across the two new 21,600-sample exports, maximum foot error was 0.001416 mm. Minimum UPPER-16 margins increased from 8.988 to 11.767 mm on the bird and 36.504 to 43.353 mm on the goose after the sweep. Minimum capsule gaps were 11.438 and 2.173 mm. WORK-7 side, 0 and 12 s. The folded tips point back and the feet stay planted. Front, both times, the tips are inboard but both elbows still stand out from the body. The wildlife renderer selects separate folded geometry at rest. These sheets show the rig and leave that mesh check open.

## Goose wing slot

The wings slot selects the upperarm_l and upperarm_r subtrees. Keep the base clip in charge of body movement and foot contacts. Apply the same P16 and BEAST-11 signals as the full-body beat and level glide, respectively. The two full-body outputs rebuilt byte for byte. In 4,800 samples the largest change to any channel outside those subtrees was zero. All 28 comparisons passed. WORK-7 front at 0.036 s shows the low tips and stationary trunk. Side at 0.054 s shows the folded ends pointing back in wings_beat and no change in wings_held. The 14 Hz songbird reference clock remains a retarget on this rig. The goose action slot plays its own rate and does not itself supply a species measurement.

## Bear additive reactions

The three directional hits take the UPPER-14 reaction clock of the upright solver. The chest hit is at the brisket. Follow with both forelimbs after one POSE-5 frame, the head after two, and keep all four prints. The hit event is at time zero. The paw surface supplies an upper bound on displacement. Fit the actual lever and amplitude inside the skeleton constraints.

The first side hit slipped 22.35 mm after angle conversion. Solving the scapula before reaching for the print fixed that at the keys, but additive playback over the idle still slipped as much as 36.91 mm. Check each interior key against every base pose using animation.additive_layer. FEET-1 alone then missed a sole speed of 0.10648 m/s. Adding the UPPER-14 speed test reduced the side displacement to 22.801 mm. Forward and back use 26.203 and 21.277 mm.

Use Studio animal-motion --creature bear --fps 240 on each reaction file alone and with --over pointing to the built bear idle. Use --start at 0, 2.5, 10 and 12.5 seconds to cover each end of a weight transfer. Pass those 15 exports to tools/compendium_reaction.py --book with the recorded archive. This checks a full additive layer on a moving standing base. It leaves walking, mirroring, the gameplay blend ramp and terrain for the animator pass.

All 171 checks passed across 2,175 samples. Maximum drift was 4.68915 mm, peak sole speed 0.08481 m/s and minimum support margin 194.8042 mm. The isolated chest curve was within 0.163 mm of the independent TIME-11 evaluation. The --faults option caught a frozen head, displaced paw and shifted brisket. WORK-7 front at 0.125 s shows the left hit moving the muzzle to the viewer's right. Side at 0.125 and 0.317 s shows the two opposite reactions returning without a step. The two sets of forefeet coincide in side view. Use their separate world tracks.

## Wrench

The right hand follows the wrench as it turns between the two nut normals. Keep the opposite hand on the measured pipe. The standing solution lost its reach and the first braced pose intersected the jaw. Evaluate both grips through the entire sweep on the UPPER-15 low stance, including the interpolated poses. A first version missed the jaw by 21.7 mm between otherwise exact keys. The revised solve rejected that branch change.

The integrated output matched the separate build. Across 2,592 played samples the jaw miss was at most 0.3853 mm and 0.0448 degrees. Peak USE-3 strain was 0.7224. Actual initial wrist reach was 81.821% with the fingers 19.67 degrees across. Each of the twelve strokes had one wrist speed peak. All 28 original checks passed and there were no separate finger crossings. The 15,552 raw supplemental finger capsule reports all fall within the continuous web.

## Standing alert

Treat alert as a high eye line looking straight ahead. UPPER-4 and UPPER-7 constrain the view, breathing, supports and peak speed. Keep the previously checked standing motion below the neck. Find the highest continuous eye line reachable throughout the loop from the measured chain. The fixed eye stays with the head. Check both the head tip and the eye offset against the starting view.

All 45 comparisons in tools/compendium_quiet.py passed across 64,800 samples. Maximum view change was 0.000055 degrees. Relative to the rest skeleton at the solved support height, the measured eye elevations were 42.043 mm on the deer, 14.673 mm on the hare and 1.576 mm on the goose. WORK-7 side, 0 and 12 s, the deer and hare necks are upright with level gaze. The goose starts close to full extension. Its front view at 12 s still shows both elbows. The folded geometry observation above applies here too.

## Binoculars

Both hands carry the instrument through the two sight lines. Check the optics on the actual prop, separately from the fixed eye joint. The two builds match. Over 2,025 samples at 120 Hz, worst eyepiece miss was 0.0759 mm and neither optical endpoint missed by 0.0001 degrees. Both wrists have one speed peak per scan, from 31 to 40.5 percent. All 28 reference checks passed. The 12,150 supplementary capsule reports lie in the continuous web, up to 5.156 mm. No separate digits crossed. This rig cannot report eye rotation independently.

## Grazing work plan

WORK-2, WORK-3. One sustained feeding loop on level ground for each animal. Start already feeding. Throughout the standing period the pelvis transfers between the feet, both rear prints and both front prints stay fixed on the quadrupeds, both feet stay fixed on the goose and both wings stay folded. The trunk breathes. Reach the feeding surface with the measured muzzle or bill, keeping the face clear of the floor. The eyes travel with the head. No flight or root travel. Return to the same feeding pose at the end of the standing period. Check contact, balance, breathing, ground clearance and loop closure on playback.

The first graze pass used the gait prints, which displaced the feet from their original standing sites. Restoring the standing sites removed the rear ankle rotation violations on the hare and reduced maximum miss from 11.309 to 7.984 mm. Rotating the pelvis about the lumbar joint by the angle needed to fit the hind knee stops, and sharing foreleg twist between elbow placement and forearm, resolved the remaining misses without changing breath or face.

The 42 measured checks passed across 75,600 samples in tools/compendium_quiet.py --faults. Maximum ankle or sole error was 0.001942 mm, with minimum balance margins of 116.785, 44.750 and 43.637 mm on deer, goose and hare respectively. The deer and goose mouth landmarks contact the floor. The hare skin touches, with its mouth site 0.280 mm inside the surface. Reconstructed muzzle contact error stayed below 0.00034 mm. Each displaced mouth and head tip failed the check. WORK-7 side at 0 and 12 s shows continuous contact, the hare folded deepest, with feet superposed in side view. The front views separate the supports and show the muzzle between them. As for stand, goose elbows remain visible beyond the folded tips. These are sustained poses without a separate bite event.

## Fish state plan

WORK-2. No root travel or supports on the floor in these local clips. The game chooses heading, contact, mirror and how long a state lasts. Still holds the measured straight rest pose. Hang fixes the mouth and settles each centreline link directly below it in gravity, without twist, the stationary BEAST-12 solution. Check both for the full ten seconds. Coil holds the BEAST-10 phase with the snout and tail at their common extreme and the middle on the opposite side. The existing animator supplies the transition into and out of that gathered pose. Gasp keeps the head and spine still and moves the jaw from rest to its measured open stop during inhalation and back during exhalation. Use the UPPER-6 hard effort clock and TIME-11 for both arcs. This assigns the book's effort phase to the available jaw hinge. It is a retargeting choice. The game also scales playback with its breath parameter. Check the independent local clock first.

Across 17,436 samples of the six states, all 35 comparisons passed. Maximum jaw error on the 600 sampled gasp poses was 0.037195 mm. All 19 coordinates were compared on still, hang and gasp. The suspended chain remained within 0.0002 mm of vertical. The stationary extreme held both ends to one side of the centre. Minimum clearance between nonadjacent capsules was 54.246 mm. WORK-12 caught the changed joint in every hold, a displaced tail, a backward wave, a frozen tail and overlapping capsules. Swim and thrash rebuilt byte for byte.

WORK-7. Side view of still at 0 and 9 s has the same horizontal line. Hang is vertical with tail under mouth. Top view of coil shows the tail and nose left of the middle. The five body capsules omitted the jaw. The question sheet now marks the played hinge and tip in blue. Side at 0, 0.789 and 1.263 s shows the marker opening below the head then starting back, with the trunk fixed. The contact sheet does not assess the jaw mesh.

## Bird action plan

WORK-2. Start the peck on the moving perch. Raise the bill with the neck, keeping the eye level, then lower the body and swing the head to reach the ground. Hold the bill surface at contact and return to the moving perch. Both prints stay planted, both wings stay closed, breath and sway continue, and the tail follows the body. For the separate masked tail actions, nod in pitch on the small bird and wag sideways on the goose. Load the opposite direction first, turn through neutral to the measured stop, then return. All other joints belong to the underlying motion. Use the light clock of UPPER-13 and TIME-11, with POSE-5 delay from body to neck. Only the peck makes contact.

The wind-up takes 0.2 s, the stroke 0.4 s and the return 0.4 s. The neck follows the trunk by 0.04 s. At 600 Hz the bill rises 9.049 mm, contacts from frame 384 through 404 inclusive and returns to the height of the moving perch. Minimum bill height was −0.000014 mm. The bill landmark is inset 0.838 mm. Maximum estimated error along its pitch arc was 0.00634 mm. Maximum slip during the peck was 0.000177 mm.

Run tools/compendium_bill.py --faults with the three --geometry exports and each tail again --over the corresponding perch or stand. The tail is at rest on those bases, so the full additive delta equals the isolated tail rotation. This excludes slot fades. Across 3,049 samples all 35 checks passed. Maximum tail error was 0.01873 mm. Every planted freeze was detected. WORK-7 side at 0.213, 0.643 and 1.073 s shows the raised bill, contact in front of both feet and return. The nod turns down and then up. A front view hid the flick, so the sheet now includes its top view. At 0.2 and 0.6 s the tip is on opposite sides of the centre and it returns at 1 s.

## Hop plan

WORK-2. The bird flight controller supplies the two endpoints of lateral movement along the perch. Use its HOP_PUSH_TIME and HOP_TIME as world contact events. Both feet hold, bend, roll on the toes, leave together, then land together on the toes. Wings remain closed. The trunk, head and tail travel together through the jump. Extend both legs before landing, absorb the landing and return to perch. No local horizontal root travel. Verify gravity against the measured centre of mass. Keep the recovery after landing in the source, even though the game currently stops requesting the hop at first contact.

Use JUMP-1 to obtain height from the time between the external events. Use POSE-4 to scale R24 quick-jump depth and time by the height ratio and its square root. JUMP-2 allows shortening the down phase for the earlier push. The two-link bird leg takes the R27 included angles at the hock. Apply R28 toe roll about the measured tips and R29 soft landing. Use the controlled R24 descent duration to rise from the landing, as in the human recovery.

All 15 tools/compendium_hop.py comparisons passed across 741 played samples at 2,000 Hz. Use --faults to repeat with the apex and first toe displaced. Both faults were detected. Worst COM deviation from JUMP-1 was 0.00124 mm. The bird lowered 10.483 mm first and rose 25.076 mm above the launch height. Both legs reached 6.001 degrees before landing, 16.000 at touchdown and 76.006 in absorption. The two vertical arrival speeds were −0.697 and −0.694 m/s. Worst toe drift was 0.02786 mm. WORK-7 front at 0.148 s shows both feet airborne, side at 0.220 and 0.296 s shows toe contact then load and 0.370 s returns to perch. The controller requests the action for the first 0.220 s only. Check the end of the active action, fade, along-perch travel and landing on the animator separately.

## Knife thrusts

Check the standing and low thrusts with motion --hands --skin and --kind action at --fps 240. These 240 Hz clips produced 1,057 sampled poses each at 480 Hz on this build. Native playback passed but the first interpolated pass found turns of 155.370 and 112.762 degrees at frame 545. The end of travel changed by less than a micrometre per half interval. Replacing the fifth-order ease at the stops with TIME-11 smoothstep reduced the maximum changes to 12.057 and 3.293 degrees on the same checker.

The two outputs matched the independent builds. Both give a 0.200 s preparation, 0.400 s swing, 0.033 s pause and 0.567 s return. Arm peak precedes pelvis by 66.7 and 72.9 ms. Peak speed occurs at 64.18 percent of the arc with 31 degrees of follow-through. Worst tip miss on contact was 0.00076 mm. All 48 original checks passed. No separate fingers crossed. All 12,684 supplemental web contacts were continuous, with raw overlaps up to 5.235 mm.

WORK-7. The old side frame cut off the hand. Include all held shapes when sizing and drawing the sheet. The new standing side view shows the handle and blade past the wrist at 0.992 s. The low view places the hand and knee together in projection. Use the separate --trace tip plot with the played grip and blade data. Only the target point and normal are available in this fixture.

## Goose ground plan

WORK-2. Advance in the requested forward direction at each controller speed. Alternate a planted left foot with swinging right, then a planted right foot with swinging left. No flight (BEAST-8, Q28). Each step lasts half a stride. The pelvis pitches back by Q29 and follows the supported hock, the folded wings ride the body, the tail follows the pelvis. Keep the view level. At walking speed thrust the head forward then hold it stationary twice in a stride. At higher speeds stretch the neck without a bob. End on the next left contact.

Use Q29 ankle measurements on the visible hock. There is no separate anatomical knee or toe joint in the goose asset. Test the 125, 112 and 112 degree hock angles at contact, 15 percent and release. Use the recorded ball progress and arch of MOVE-3 for the rigid foot. WALK-3 bounds the look-up, FEET-15 gives the period from the measured stride and requested speed. Test the views and the actual world contacts, including the frame between samples.

The original flat-foot calculation kept the entire required clearance until near landing. That lifted a foot 117 mm and exceeded the ankle stop by 18 degrees. Normalizing the measured swing by its MOVE-3 arch and matching the entire sole to FEET-10 removed the violation. The 20.141 mm value in WALK-5 is capped by FEET-10 at 20 mm. Doubling the stored resolution brought a 0.116 mm miss at the change of lowest site down to at most 0.02155 mm in a repeat including the new intermediate samples.

All 68 checks passed across 19,200 poses of the four speeds. Maximum drift was 0.000555 mm, walk mid-swing height 14.829 mm, run 20 mm. Q26 hold deviation reached 0.000613 mm and the stretched neck differed from full length by at most 0.000079 mm. WORK-12 first caught an omission in the verifier. The initial right swing straddles the loop seam. It now tests that swing and the last support across the wrap. All twelve injected faults failed their required checks.

WORK-7. Side at 0.111 and 0.223 s in the walk shows a forward reach of the neck with level bill while the torso moves. At 0.019 and 0.045 s in the fastest run the neck is extended. The foot nearer the camera hides part of the other during passing. In front view both prints are separate. As with the other grounded birds the visible wing elbows remain wide.

## Goose launch run plan

WORK-2. Flee requests a loop on the ground at the controller's reference speed until the switch to flight. The two prints alternate exactly as in the run. Use the nearest whole number of Q37 beats per stride at that speed. Let the feet determine stride length using FEET-15. The body rises from the support minimum on the downstroke. The bill stays level, the neck stays stretched and the tail follows the pelvis. Both wings spread on the downstroke, folding together on the upstroke. Use P16's upper and lower endpoints to retain the Q37 excursion with enough clearance for the measured wing, even at the lowest support height.

At 3.4 m/s the two-beat stride is 0.485714 m. The common stroke centre is 7.29667 degrees above horizontal. Across 4,800 samples of the played run all 29 comparisons passed. The stroke error was at most 0.002418 degrees, minimum ground clearance of the wing capsules 49.312 mm and minimum nonadjacent wing gap 33.484 mm. Both wings folded to 40 percent. WORK-12 caught the displaced wing tip, print, head and frozen swing. WORK-7 front at 0.029 s shows the descending tips separate from the ground. At 0.057 s both wings fold and the side view separates the two feet. This loop ends before the controller switches to flight.

### Four knife contacts on the measured sole

UPPER-16. Repeating the low thrust with only the sites touching the floor exposed a 145 mm excursion when the heels lifted. The revised support keeps both heels planted. At 480 Hz the minimum mass margins were 51.271 mm standing, 9.646 mm low, 51.990 mm behind and 13.291 mm behind and low. Both rear approaches and withdrawals take 1.100 seconds per reach, with one UPPER-8 peak each. The second palm stays within 0.055 mm and 0.043 degrees of its site during the 577 poses of each contact. The revised low arm peak leads the pelvis by 62.5 ms. The two rear leads are 45.8 and 47.9 ms. Across 6,340 poses all four pairs of original checkers passed, with no distinct digit crossings. The supplemental web overlaps remain.

### WORK-7 for the three revised thrusts and radio

The front view of the low strike at 0.992 s places the blade beside the shin. In the rear pair at 1.758 s the open left hand extends above the blade in the standing version. The crouch puts that hand just ahead of the face. These sheets do not include a second body. Check the tip plot and palm errors separately. In the radio front view at 0 and 2.25 s the right hand holds the handset on the chest and the left stays against the pocket site. Side view occludes the handset. In 2,025 samples the microphone missed its chest and handset sites by at most 0.00042 and 0.00015 mm, its mouth direction by 0.00006 degrees. Left palm error 0.00033 mm, peak strain 0.15387. All 26 original checks passed. The pocket is a point. The raw 5.023 mm HAND-5 flag remains, with no distinct digit crossings.

## Supports, release and recovery

R35. In 957 samples of get_up, minimum de Leva and rig balance margins were 1.556 and 5.875 mm. Minimum support height was -2.245 mm. No separate legs crossed. The same-side fold count of 334 and a 3.3 mm thigh capsule overlap remain visible. Side view starts supine, shows the hand brace at 1.578 s, tuck at 4.749 s and knee support at 6.344 s, ending upright at 7.938 s.

Death forward has 76 planned samples and 134 after release. Both passes cleared 12 body and 9 hand gates. Hand and pelvis arrive at 0.70 and 0.74 s. Side at 0.75 s shows the prone landing. The 59 energy samples after release decreased from 89.29681 to 72.58081 J before sleep at 1.33 s. Lowest skin -1.14 mm, passive floor penetration 3.2065 mm. Sole probes affect passive poses on measured rigs. In four independent limp falls before and after, all reached sleep within five seconds with no hinge exceedance or subsequent movement. Keep the capsule and skin diagnostics separate from the original gates.

Sleep and prone_idle each produced 1,350 poses with no leg crossings, same-side folds or distinct digit crossings. Sleep supports the head and heels through the breath, including the side view at 2.25 s. The minimum margin was 243.451 mm with minimum support height -0.468 mm. The prone side at 0 and 2.25 s shows the head above the hands and toes against the floor. Elbow spreads 50.906 and 50.921 degrees, palm drift at most 0.00191 mm, minimum skin -0.078 mm and margin 246.775 mm. The supplemental web depths on these actions still exceed HAND-5.

Ladder idle. The two hand heights and two prints follow the rung spacing. In 2,025 samples the maximum ball error was 0.0002 mm, wrist drift 0.0006 mm and arm reach 97.99971 percent. Chest motion 0.8560 mm. Both sets of 14 checks passed. No separate legs or digits crossed. Keep all 12,150 continuous web flags. Side view shows the offset grips and raised foot. The first sheet lacks the rungs.

## Charge and feeding look-up plan

WORK-2. The goose controller asks for Charge on the whole bird or just the neck over travel. Keep Q26 full reach straight ahead, with the bill level. Use the middle of the measured neck-base height range for a steady eye line. This minimizes the worst loss of horizontal reach across the breath. For the Chew request the controller asks for a look up from the feeding contact. The eye and bill are fixed on the head. Use the small UPPER-4 eye excursion at that site from the ordinary standing position. The measured skeleton has no separate jaw. Keep the repeated UPPER-6 and UPPER-7 phases, both supports and folded wings. Check gaze, head height, reach, waveform, clearance and balance independently.

Standalone playback passed 28 comparisons across 64,800 poses. Minimum balance margins were 31.206 mm on charge and 43.639 mm on look-up. Worst direction-site or end-point errors were 0.000137 and 0.000045 mm. Both displaced markers triggered the checker in each clip. The side views at 0 and 24 s show the forward charge reaching past the breast and the feeding look-up returning above the breast. The head and bill move as one piece.

## Played slots and shield

WORK-5. Export animal-motion with the travel clip first, --slot neck and --slot-clip followed by the full path to a second loop. Compare to the unlayered travel export, both with --geometry, with tools/compendium_slot.py. The two clocks advance independently over three strides. The script reads the original channel samples from the secondary clip, resolves the actual mask and compares every joint on either side of it. The eight combinations of walk_f and run_f with charge, chew, graze and alert gave 19,200 poses, maximum difference 0.00000070 and minimum capsule separation 2.17261 mm. This comparison only establishes channel placement. The moving graze has the mouth 91.615 to 114.116 mm above the ground on walk and 81.175 to 112.197 mm on run. Its standing solution lowers the torso. The neck mask excludes that correction. The moving floor task remains open.

In the shield front view at 0 and 2.25 s the raised hand and pistol sit above the open palm. The 2,025 poses passed the 14 and 12 original checks at a peak strain of 0.18739, worst muzzle deviation 0.00043 mm and palm deviation 0.00041 mm. The muzzle landmark is 15 mm beyond the slide. The second body is represented by scene sites. The continuous finger web still flags HAND-5.

## Ladder motion in the travelling frame

WORK-7. All three ladder sheets now show the actual rung cylinders. In ascent side at 0.248 s the hands pass on the same rung, at 0.397 s the new high grip and raised foot separate. In descent at 0.347 s the feet pass, and at 0.595 s the reaching foot has dropped below the support. The two idle grips stay one rung apart.

The three clips and records reproduced exactly. Replay the two moving clips using motion with --legs and separately --hands --skin, first with --fps 120, then --fps 240. Run the supplied check.py and check_hands.py plus tools/compendium_climb.py on both. Each of the four passes cleared 13 body and 34 hand checks. Each recorded seven holds.

| At 241.94 Hz, 720 samples each | Up | Down |
|---|---:|---:|
| Maximum ball error in mm | 0.4457 | 0.5730 |
| Maximum wrist drift in mm | 0.0767 | 0.0667 |
| Arm reach in percent | 91.17312 | 87.76317 |
| Peak wrist speed in m/s | 6.422 | 6.372 |
| Frames with same-side folds | 438 | 429 |
| Ambiguous hand lines | 36 | 18 |

The denser pass found errors between the stored keys. The original 360 samples per clip showed 0.0007 and 0.0006 mm at the ball. Retain the larger errors and all fold flags. Neither the legs nor separate digits crossed. The ambiguous lines had no interior hit. Motion rate comes from the graph under POSE-11.
## Hare walk plan

WORK-2. At the requested 0.5 m/s and the hip height of this rig, use the BEAST-1 walk. Test the Q19 walking estimate against the rig and the small quadruped measurement in Q12. Take the contact schedule from BEAST-2. Fit the FEET-6 roll and MOVE-3 swing to both measured soles independently. Retain two BEAST-4 waves, quarter-cycle separation and the sideways spine motion. Check reach at every print, including the seam, against the rig stops and capsules.

Q19 needs kilograms. The rig has normalized shares, which sum to one. Treating them as a mass gave a 0.617 s stride, a 30.8 mm miss and an overextended neck. Use the Q12 small quadruped 2.6 Hz walk and FEET-15 at the requested speed. For RIG-9 the reference length follows from BEAST-1's 2 m/s equine transition at Fr 0.5. Use the standing hind hip at 0.17 m. On the short front paw all four markers are on the final ray. Use a level ray with the actual wrist above it. On the hind paw keep the heel and toes together. Correct the release at the FEET-3 boundary to clear the contact reader's 1 mm band plus the FEET-7 precision. Reach mid-swing at the recorded clearance bounded by FEET-10. Keep the original recorded progress.

Reproduce with tools/compendium_paw.py and tools/compendium_beast.py using --speed 0.5 --gait walk, and the latter with --faults on a second animal-motion export at --fps 600. The 600 stored poses and 1,200 samples including midpoints each passed 46 comparisons. Maximum print drift 1.761 mm, minimum capsule separation 3.359 mm. Against walk.py the worst ankle or forefoot target miss over 2,400 site samples was 0.00017 mm. All four injected errors were detected. In side view the hind paws pass near 0.119 s and separate again by 0.215 s. The chest and pelvis each have two peaks.

## Four-legged passive loss of support plan

WORK-2 and BEAST-13. A neutral release inherits the last two standing samples on the actual rig. A directional hit inherits the displacement and angular velocity of the UPPER-14 contact at the fastest part of the TIME-11 strike. Keep the existing four prints until release. Transfer all body velocities once. Integrate contacts with the ground under gravity until sleep and store each physical pose. Measure energy per unit total mass using the rig's own shares, height, limits, first contacts and direction. Check the entire recorded clip again at its stored rate and at intervals between frames.

## Prone travel, second fall, rope and two-palm contact

The crawl graph gives 0.378788 m/s at normal playback. A 0.202249 m stride took 0.533938 s. Across 702 samples the minimum balance margin was 22.064 mm, lowest support -1.509 mm, tip drift 1.963 mm and wrist drift 0.466 mm. The thigh capsules overlapped by 34.8 mm above the pivots. A separate pass through 468 poses showed no leg or distinct digit crossings or same-side folds and passed 13 body and 9 hand gates. In side view the nearer forearm loads as the opposite toe advances between 0 and 0.315 s.

The backward release includes 76 planned poses and 139 through passive sleep. The side view shows heel support through 0.60 s, the arms reaching the floor at 0.70 s and the pelvis following at 0.74 s. The rear and forward releases still flag 5.249 mm HAND-5. The supplemental full skin replay found floor penetration outside the capsules at the forearm in the forward release and lower torso in the backward release. Both remain open for mesh contact.

Rope grab holds the lower grip first and brings up the second during 1.5 to 2.3 s. With UPPER-6 breathing throughout both grips the new build matched the source pair. The 835-pose pass measured 0.0004 mm wrist drift and 96.52984 percent maximum reach, clearing 12 body and 18 hand gates.

The shove holds from 1.100 s until 1.200 s and returns by 2.300 s. Both palms turned out in side view at 1.100 s. The original game clock ended at first contact. The consumer now retains the push through recovery. In 1,105 poses the minimum support margin was 38.718 mm and peak strain 0.81655. The two palms missed by at most 0.00033 mm and 0.00012 degrees over 49 poses. All 12 body and 9 applicable hand gates passed. Retain the raw trace including the trunk, 5.252 mm web overlap and 202 ambiguous lines. Only the separate check_hands.py input excludes the trunk via tools/compendium_hands.py --check-input for this solid-free case. GATE-42 would otherwise take the minimum of an empty list. GATE-34 also has no solids to check. Only point contacts were verified.

All first trials are retained under out/quadruped-release-1 through -7. The initial contacts missed sole edges, and the default inertia term held energy outside the measured links. Use the actual foot sites, recompute contacts at every substep, set motor inertia to zero, retain the solver's contact error budget on both sides of each capsule pair and project passive post-contact velocity onto the available mechanical energy. The projection changes velocities only. It does not erase a gain in potential energy. The trace rejects any individual increase. The new options apply to these captures only.

Check with tools/compendium_release.py --book ARCHIVE followed by the animal-motion --geometry exports named CLIP.clip.json beside the --trace build. Inspect the side and front sheets in addition to this test. The bear's backward and left releases and the hare's release passed all ten comparisons each. Both bear actions transfer from the matching UPPER-14 hit. The hare transfers from the exact idle channels. Independent recompilation matched the hare's idle, alert, graze and walk after limiting the paw correction to moving steps.

| Release | Sleep after release | Lowest sole in mm | Smallest capsule gap in mm |
|---|---:|---:|---:|
| Bear back | 1.142 s | -0.684 | 3.987 |
| Bear left | 2.342 s | -1.146 | 1.547 |
| Hare | 1.300 s | -0.222 | 3.994 |

The bear back side view shows the hind limbs folding before the nose reaches ground. In front view of the left release the shoulder rolls to the side by 0.95 s. The hare folds onto the belly and the ear comes to rest along the ground. The original forward attempt lost 95 mm backward and showed 17 TIME-4 pops. The deer still exceeded FEET-4 at the heel in the sixth trial.

### Climbing and resisting the hold

In `out/merge-grips-1` the rope ascent passed 13 body and 34 hand checks over 720 poses. Seven holds gave a peak contact error of 0.6844 mm, wrist drift of 0.0553 mm, extension of 95.02045% and maximum wrist speed of 6.013 m/s. The extra probes still report 180 same-side folds and 4,320 web contacts. WORK-7 sheets show the rising grip followed by the trailing hand. Draw the same cylinder used in the contact solve.

The held partner reproduced both the clip and dependency record of `held-3`. In 2,025 poses 14 body and 14 hand checks passed. Wrist drift reached 0.00041 mm, angle error 0.00014 degrees and strain 0.91975. Each forearm contact is a measured 80 mm cylinder. The sheet shows the arms raised across the chest and face. A full captor mesh has yet to be checked here. No distinct digit crossings were found. The extra HAND-5 probes still show 12,150 web contacts up to 5.086 mm.

### Paired shove and hands on hips

In `out/pair-1`, contact and release are taken from the shoving actor. At 25 simultaneous samples the worst palm to chest site distance was 0.01199 mm. The first hand reached the ground 0.70 s after contact, the pelvis at 0.74 s. Across 231 poses the original 12 body and 9 hand checks passed. The 1,386 additional finger web probes found zero separated or unresolved contacts. The raw HAND-5 overlap reached 5.249 mm. This compares the supplied partner sites and the fitted chest surface. It does not certify two complete meshes or the game clock.

The akimbo file matched `hips-2` byte for byte, including its source record. The motion holds both palms on the moving hip sites, peak drift 0.00046 mm and peak turn error 0.00005 degrees. In 32,400 poses the original 14 body and 9 applicable hand checks passed. GATE-34 and GATE-42 have no solid pair here. The complete trace retains 194,400 web chords and shows no distinct digit crossing.

### Both bodies of a pair on one timeline

`assets/animation_pairs.json` names six pairs. The animation tab of the editor draws both bodies from the stored clips, with no correction of either pose. In `out/pair-timeline-01` the running editor reported these values.

| Selected clip | Partner clip | Partner x and z in m, yaw in degrees | Own length in s | Partner length in s |
|---|---|---|---:|---:|
| `carry` | `carried` | 0.0, 0.0, 0.0 | 1.9355 | 0.0167 |
| `carried` | `carry` | 0.0, 0.0, 0.0 | 0.0167 | 1.9355 |
| `drag` | `dragged` | 0.0, -1.13, 0.0 | 1.9355 | 0.0167 |
| `dragged` | `drag` | 0.0, 1.13, 0.0 | 0.0167 | 1.9355 |
| `hide_body` | `dragged` | 0.0, -1.13, 0.0 | 1.9355 | 0.0167 |
| `choke` | `choked` | 0.0, -0.45, 0.0 | 3.0 | 3.0 |
| `choked` | `choke` | 0.0, 0.45, 0.0 | 3.0 | 3.0 |
| `disarm` | `disarmed` | 0.0, -0.72, 180.0 | 1.0 | 1.0 |
| `disarmed` | `disarm` | 0.0, -0.72, -180.0 | 1.0 | 1.0 |
| `shove` | `shoved` | 0.0952, -0.9816, 180.0 | 2.3 | 2.93 |
| `shoved` | `shove` | 0.0952, -0.9816, -180.0 | 2.93 | 2.3 |

The shove pair has two lengths. With `shoved` selected at 2.9 s, the shoving body held its last frame of 2.3 s. With `shove` selected, the timeline ends at 2.3 s, and the last 0.63 s of `shoved` show only when `shoved` is selected. The place of the shoved body comes from the line `USE-7` of a rebuild of `shoved` that matched the stored clip byte for byte. Hiding the partner changed 299221 bytes of the window picture. Two pictures of one moment differed by 0 bytes. The session left 36 pictures of the stage from the front and from the side.

- Q1 (answered by Codex) — Yes. The first click on Partner hid the dragged body and the second brought it back.
- Q2 (answered by Codex) — Yes. With the stage focused, P hid the partner and a second press restored it.
- Q3 (answered by Codex) — Yes. Pose showed “Plays together with shoved. shoved goes on for 0.63 s after this clip. Choose shoved to see its end.”
- Q4 (answered by Codex) — Yes. Both complete bodies with skin and clothes fit in all 36 pictures. In some front views, especially `choke` and `disarm`, one body obscures part of the other.
- Q5 (answered by Codex) — No. Comparing front and side views, I saw no overlap between body parts the action keeps apart.

## Closing verification

The [feature report and backlog](compendium-report.md) distinguish current source records, independent comparisons and open issues. These results supersede the earlier passive fall trials.

### Passive falls

The forward bear fall starts one recorded interval before the first left front step of the BEAST-2 walk. JUMP-8 supplies the trip. World root travel goes into the two incoming poses and BEAST-13 transfers their velocity at contact. The other bears inherit their matching reactions. The hare and deer inherit standing. No repeated pushes or hand-positioned landing poses are used.

A 200 Hz incoming trip uses two fixed integration steps per interval. The standing deer uses 64 steps per 60 Hz source interval. Recording the physical midpoint kept the shin clear of the spine. TIME-11 supplies the intervening Hermite samples, then RIG-5 constrains the swing pair. The independent check recovered 180 unchanged physical keys and a maximum channel error of 0.000000288 between keys. The contact clock evaluates source keys as the exact product of index and step. Rounding the duration first could sample just beyond an inclusive end.

| Input | Time from release to sleep | Smallest separation between measured capsules |
|---|---:|---:|
| Bear forward | 1.700 s | 1.712 mm |
| Bear back | 1.142 s | 3.987 mm |
| Bear left | 2.333 s | 1.556 mm |
| Deer | 1.475 s | 1.325 mm |
| Hare | 1.300 s | 3.993 mm |

The forward bear gained 427.6 mm in the requested direction. In the side sheets the forelegs folded under the chest at 0.28 s and the muzzle reached the ground by 0.68 s. The deer folded its legs before lowering its head at 0.596 s. The left bear rolled onto its shoulder. The hare's ears settled beside the head. All energy traces were non-increasing. The integrated build reproduced all five clips, records and energy traces exactly.

To repeat a release comparison, build with `--trace`, export `animal-motion` with `--geometry` into the same folder and preserve the compiler output in `build.log`. Supply the exported JSON paths to `tools/compendium_release.py --book "$BOOK"`. The runs in `out/release-final3` requested 60, 240 and 600 Hz. Studio rounds up to a whole number of samples per stored interval. Some requested rates give the same samples, including the first two on the 480 Hz deer. The 147 comparisons across 15 exports passed.

For passive falls, measured human rigs now include sole sites in their physical ground probes. The quadruped compiler requests these probes explicitly. The studio's optional `--surface` pass for human front and back falls adds posed skin contacts. The largest residual skin depths on those two passes were 3.86 and 2.69 mm. The game has no such skin pass.

### Vaults, held hands and kneeling

Independent checks replayed the two vaults against their measured edge and the JUMP-1 arc. The low vault crossed the wall with 0.111 mm arc error and 0.194 mm wrist drift over 49 contact samples. The high vault had 0.080 mm error and 1.272 mm drift over 48 samples. Lowest measured edge clearances were −0.011 and −0.006 mm. The open palm used VIEW-11. Each clip passed 13 body checks and 10 hand checks. The side sheets show the weight transfer to the palm before the tuck and the feet returning under the body for landing. No opposing legs or distinct digits crossed. RIG-8 still reported same-side folds on 274 of 1,129 low vault frames and 176 of 1,237 high vault frames.

The question sheets of `vault_low` and `vault_high` draw the wall of the request. Both views show its section through the given top point, from the ground to the top. The front view also shows the top edge. Beside the two pictures, `wall.json` gives the clearance at each of the ten moments. Clearance is the least height above the top of the wall at which the drawn mesh meets the wall plane. At hand contact the clearance was 0.32 mm on the low vault and 0.28 mm on the high vault. The least clearance among the ten moments was 0.22 mm at 0.936 s on the low vault and 0.22 mm at 0.961 s on the high vault. The camera of the sheet looks down by 0.05 rad. A point 0.1 m to the left of the drawn section therefore appears 5 mm higher against the section in the side view. Read each amount from the numbers.

For kneeling work, fitting the stance around the knee and planted foot removed the same-side fold from all 1,350 poses. The fitted pelvic rotation was 9 degrees. Worst palm error was 0.02843 mm with 41.19 mm of balance margin. The scene target came from the existing preview. For the bound pose, the measured palm surfaces initially overlapped by 8.214 mm. Seating the right palm 10.333 mm along the measured normal left 1.980 mm between hands without penetration. Retain that displacement from the original mark in comparisons. The supplementary finger probes still report overlaps at the web. For the solid-free bound pose the archive checker receives the applicable hand rows, with the original trunk and both palm traces retained separately.

The integrated checks in `out/checked-01` repeated the 14 body and 9 applicable hand checks for the restrained pose over 2,025 samples, and 13 body and 9 hand checks for the kneel over 1,350 samples. Both passed without warnings. The same-side fold count was zero on both clips. The hand clock recheck in `out/closing-clock` passed 34 hand checks for the rope and 14 for the held partner. Rifle reload retained the three GATE-39 warnings over 26 checks.

The studio and animation sample each passed the Blood check and all 161 modules passed the module check. At this checkpoint the legacy inventory reported 39 clips missing holds and 17 older than their sources. The two standalone examples have no stored production builds. To compare the 160 candidate pairs, `out/checked-01/matched.tsv` records 107 identical pairs from `rebuild-03`, 44 from the isolated `rebuild-04` and nine from `checked-01`. Both the clip and source record had to match. The incomplete third run was interrupted by a registry update. The isolated run rechecked the missing outputs. The three old passive artifacts that changed with the energy correction were rebuilt and checked again in the final nine.

## WORK-2 for the resting supports

For deer, hare and goose keep the measured prints and fold the supporting chains as far as their true hinge stops, swing cones, self-contact and floor permit. RIG-5, FEET-1, FEET-7, BEAST-5 and BEAST-8 constrain this position over the whole breath. Use UPPER-6 at rest for one full period, with no standing weight transfer. Keep the original torso, neck compensation and closed wing measurements. Verify every interpolated support site and the floor, the loop endpoints, body excursion and head motion against the measured standing baseline.

## WORK-2 for the goose call

The game requests a non-looping additive call when the goose spots a stranger. The eye and bill are fixed to the same head bone. UPPER-4 gives a small look of 20 degrees, already used by the feeding look-up. UPPER-5 gives the quick head speed as three degrees per second per degree of excursion. TIME-11 smoothstep has a 1.5 peak derivative, giving a half-second each way. Check every head channel and every unaffected bone through the animator's additive operation. The gesture uses no invented jaw joint or sound.

In `low-rest-4`, three 3.75 s cycles per rig gave 2,025 poses each. The lowest supported deer stance dropped 345.49 mm with a 3.637 mm shin clearance, following a first trial at 289.75 mm. The hare lowered 59.87 mm and the goose 109.21 mm. Print drift stayed under 0.015 mm. All three are supported crouches with the head up. Each stayed planted and repeated exactly. For the call, a full 20 degree pitch reached the stop during grazing. Use the available RIG-5 excursion at the grazing posture, 17.80524 degrees. Check that independently from the stored feeding clip.

In `call-02` the stored call and its replays at two starting phases over stand, alert, graze, chew, walk and run stayed within 0.000011 radians of the independently sampled channel targets. Feeding no longer cuts off the movement.

## WORK-2 preening on the left

Use the dorsal surface of the measured folded left wing as the cleaning target. FEET-8 and O14 give the FABRIK solve for the neck chain. RIG-5 bounds each swing and twist. Apply the UPPER-8 reach clock to the actual length and width of the covered area, with TIME-11 minimum jerk on the two strokes. Synchronize whole strokes with one UPPER-6 breath. Check contact with the physical wing at all keys, intervals and loop boundaries.

In `groom-02`, the measured wing allows five 41.1553 mm passes per breath. In 8,100 interpolated poses at 720 Hz over three cycles the bill followed the wing within 0.00317 mm, with minimum capsule clearance 0.20072 mm. The original untrimmed stroke clipped the wing by 3.57 mm. Plant drift stayed under 0.0001 mm, the loop repeated exactly and both wings remained folded.

## WORK-2 for surface swimming

Use the goose rig sheet and a straight path at the requested 0.6 m/s. Q8 separates left and right by half a cycle in water. Use the measured webbed-foot sweep from BEAST-8 and Q29, and MOVE-3 for sweep length and recovery. The left foot sweeps back while the right recovers, then reverse for the other half. Half the stride divided by speed gives each interval. Keep the measured pelvis at the initial height, so the change of leg extension acts on the foot. Keep the trunk pitch and head direction fixed, and both wings folded. No ground plants. Return to the same relative pose after one stride. This combines the compendium's aquatic phase rule with its bird leg model, with no claim that Q8 measured geese.

The 2,400 samples in `paddle-01` matched the independent stroke reconstruction within 0.00018 mm at the foot and 0.00003 degrees at the hock. Minimum clearance was 2.1725 mm. The front view holds the wings level, and in the side view the leading leg swaps between 0.000 s and 0.305 s without a head nod. Moving a returning foot 10 mm in a temporary copy failed both the path and pop checks. Walk, run and takeoff retained the same clip and source bytes, and passed their playback comparisons.

## WORK-2 for bathing

Keep the webbed prints, the low supporting posture and the breathing trunk of the bill contact solve. The head and eyes start level. Dip the neck chain down to the measured bill contact in 0.75 s, then reverse through 0.75 s. TIME-11 smoothstep and the calm UPPER-5 peak of twice the angle per second determine that clock. Five dips return to the start after two UPPER-6 breaths. Neither foot lifts. The wings stay closed in the base pass. Verify the separate BEAST-11 wing layer on the actual lowered body, including the ground under the fully open tips.

In `bath-01` the body alone passed all 16,200 poses. Maximum bill error was 0.000045 mm with pitch error 0.00205 degrees. In the side view the head is upright at 0 s, down at the surface at 0.763 s and upright at 1.5 s. The front view shows the feet under the body through the reach. The old wing layer went 88.124 mm through the ground. The original mask audit also missed the automatically mirrored right wing. Expand the mirrored skeleton and round the absolute clock at the same point as the engine before checking the layer.

In `bath-02`, RIG-5 and the lowest shoulder in the breathing body set the centre of the grounded beat to 10.651526 degrees. The full 74 degree excursion, phase and span are unchanged. All 1,200 independent beat samples passed and the two layered replays each passed 16,200 poses. The lowest beating tip cleared the floor by 16.506 mm, with 17.317 mm at the nearest wing capsule. No channel outside the wings changed. The held layer rebuilt byte for byte.

## WORK-2 for the bear alert stance

The game selects stance in the alert state after a walk. Stand on the measured four prints throughout the 60 s UPPER-6 and UPPER-7 cycle. Alternate weight through the chest and hips. Keep both sides of the shoulder girdle over the forepaws and solve both hind chains to their contacts. Raise the eye line to the highest level that the neck limits and the UPPER-7 head speed permit. The eyes remain with the level head. No travel or flight. Both breathing and load transfer return to their starting phase.

In `ursid-01`, the first unrestricted eye height exceeded the neck stop by 0.606 radians. In `ursid-02`, fitting the entire breathing cycle with the joint limits raised the eyes 170.188 mm and kept at least 31.746 mm capsule clearance. In 32,400 poses the head moved under 0.049 m/s and turned under 0.00006 degrees. Minimum balance margin was 206.57 mm with print drift under 0.0004 mm. Side view at 0 and 12 s showed the muzzle level above the shoulders. Front at 11.65 s and 41.65 s showed the lateral weight transfer without either paw lifting.

## WORK-2 for the bear rear

Stand on the four measured prints, facing forward. Transfer weight toward the ball of the hind paws in the UPPER-15 0.76 s preparation. FEET-7 lowers the hips to keep all four plants. The centre of mass must enter the rear support polygon before the forepaws leave. Lift over 0.84 s with the hind soles held, moving the hands from their support pose toward neutral in the new chest frame. Use TIME-11 smoothstep between the events. Finish with the chest upright, the eyes level and the centre of mass over the middle of the rear prints. Hold that last pose until the warning ends. Use the actual spine, chest and neck ranges from RIG-5. Verify at every sample including the transition from four paws to two.

The compiled action has 480 intervals. The 900 Hz replay covers 1,441 poses including the release at sample 684. All 12 checks in tools/compendium_bear.py pass. Four prints, then two, stay within 0.00262 mm of their original marks. Minimum support margin is 16.216 mm, body clearance 7.262 mm and the largest gaze error 0.00005°. The front and side WORK-7 sheets show both hind soles down, both arms free after release and a level head above the upright chest. Capsule floor error reaches 0.00255 mm inside the numerical allowance.

## WORK-2 for the hare speed ladder

Use the hare's measured hip height and the BEAST-1 speed transitions. At 1.6 m/s, alternate diagonal pairs according to BEAST-2. For the quicker requests use its rotary gallop order, with a stretched and a gathered flight. Use Q12 small-animal frequencies (4.8 Hz trot, 8.5 Hz rotary) and compute each distance from speed times stride time. Scale the two vertical waves for trot to the measured animal, hold the spine stiff and keep the head level. During gallop, round the spine under the gathered legs and extend during the other flight. All four feet use the same measured terminal rays as walking. Solve the stance prints, opposed shoulders and elbow poles under BEAST-4 and BEAST-5. Return to the initial frame after one stride.

FEET-15 limits the distance to the measured MOVE-3 recording on the shorter chain. At 6 and 12 m/s this shortens the period. The fastest 0.4577 m stride takes only 0.038144 s. The trot eases the arch over the landing half of diagonal flight. All six measured flights have four samples at −9.732 m/s². The 48 trot checks and the 55 checks at each rotary speed pass. The two independent sole reconstructions compare 9,600 points at trot and 4,800 at each faster speed. The walk remains byte-identical and passes all 46 checks. The front and side WORK-7 sheets show the diagonal exchanges, two separate forepaws and the tuck between the two rotary flights. The lowest capsule clearance between body parts across the four faster requests is 0.282 mm.

## WORK-2 for the bear swipe

Start on four level soles. Hold both hind legs and the opposite foreleg in the same stance for balance. Take the acting paw out and back in the 0.20 s UPPER-13 wind-up. Use the bear's own shoulder abduction, backward arm and folded elbow limits for the open silhouette. Over 0.20 s drive the shoulder forward and open the elbow. Hit at the rig's brisket height at 0.40 s, the Dwar damage instant. Use the UPPER-1 reach of 98% and check the UPPER-11 elbow and wrist timing. Keep the paw pointing forward. Freeze for one 30 Hz frame. Settle back over 0.40 s to the initial print. Use TIME-11 and offset the moving chain by one 25 Hz frame per link under POSE-5. Check both sides, support, floor and capsule separation throughout.

The two simultaneous upper-arm limits are radii of one swing cone. Use equal normalized components and fold to the anatomical 102° of UPPER-10. FEET-6 brings the wrist level on release and return, with BEAST-5 recovery before the print takes weight. Both left and mirrored right swipes pass 16 checks on 751 played poses per side in tools/compendium_bear.py. Elbow bend is 22.988° at contact. The bear wrist peaks at 6.801 m/s before contact. The loaded prints stay fixed, the smallest support margin is 50.716 mm, and the largest toe floor error is 0.00192 mm. In the WORK-7 front and side views the winding paw clears the trunk outline, extends ahead of the muzzle and returns to the same print. This checks the whole action in isolation.

## Bear attack over a gait

The shared front mask displaced the loaded opposite paw, putting it 108.46 mm under the walk floor in the raw layer. Use only the striking scapula and its descendants. In Dwar allow the 0.20 s wind-up to blend into the override, leaving the hit at 0.40 s. Export the base, then both overrides with animal-motion --slot strike_l or strike_r --slot-clip swipe_l.clip and --mirror-slot for the right. At 300 Hz minimum, tools/compendium_swipe.py compares 3,482 samples from the full-weight interval on the walk and all three gallops. The unmasked joints and soles reproduce the base exactly. The largest floor error is 0.01282 mm. These dumps exclude the animator's inertial entry and exit.

## Standing at the water

WORK-2. Use the rod handle from Dwar’s mesh and measure the rotating knob between the two end sections of the crank. The launch, hook and end of the flight use Dwar’s existing clock. The movement rules and curves come from the supplied book.

The right hand wraps the 31 mm shaft under HAND-4 to HAND-6. The left thumb and index finger meet on the short rotating knob under HAND-10. The unused fingers stay relaxed. Dwar’s crank travels on an 80 mm radius. Check the complete revolution before accepting the grip. USE-3 selects the least strained pair at the first feasible VIEW-10 elevation, with USE-5 placing the working wrist. Keep the solved elbow plane and prime its spring across the wrap. An extra independent swivel produced a sudden change of elbow direction. The full-hand alternative crossed the finger mesh and was rejected.

UPPER-6 and HAND-7 allow four complete turns during a 3.75 s breath. The crank angle in Dwar comes from the played left wrist around the axis in the played right wrist’s rod frame. For the cast use the UPPER-10 order and relative speeds, with both contacts checked on every key. Transfer the butt with the shoulders, preserve both hip sockets and use RIG-6 for the relative chest rotation. The biggest feasible stroke is the one that retains the measured grips and joint limits. Use UPPER-13 for the strike and its pause. The fight pose holds the reachable raised rod against the line. Run `tools/compendium_fishing.py --book ARCHIVE NAME.hands.json` as well as the original body and hand checkers.

The reel played 2,700 samples at 240 Hz through the original 13 body and 14 hand checks. The independent maximum grip separation was 0.00063 mm. The posed skin showed no distinct digit crossings. HAND-5 still reports 5.22 mm between neighbouring capsules. The mesh test classifies 16,200 of those pairs as continuous webbing and leaves zero unresolved.

Waiting, reeling and holding against the pull each passed the original 13 body and 14 hand checks. The strike and cast each passed 12 body and 14 hand checks. Over their 8,616 played frames the maximum independent grip error was 0.02687 mm. The cast failed USE-5 at first with the lower rod 16 mm inside the trunk. Fitting the reach to the same measured torso section brought the final cast inside all three joint, contact and trunk limits. Peak forward speeds for pelvis, chest and rod occur at 0.2883, 0.3483 and 0.3817 s before the release at 0.4000 s.

WORK-7. The side sheet for the strike showed the prop disappearing at 0.8333 s. Each grip and support now ends at the exact final key, including f32 rounding. All five motion payloads remained byte-identical. HAND-8 in the fishing check now verifies the final sample explicitly. In the revised sheet the rod rises through the strike, stays up for the pause, and remains visible when the actor settles. The standing fight uses the raised grip and is separate from the four original fishing sources.

### WORK-2 and WORK-7. Climbing a slope

Use the route frame and 0.625 m per cycle from Dwar. Retain alternating lower support. Replace the cylinder hold with HAND-1 open palms on the plane at the measured stand-off. Opposite points stay fixed through the handover under VIEW-11 and HAND-8. Follow UPPER-8 between them, with POSE-7 lateral curvature and USE-1 gaze. Check the wrist, toe and moving skin against that same plane.

In the first solve the calf crossed the surface by 47.64 mm despite passing the wrist and toe tests. Setting the hips back by the measured knee radius cleared the shin. The shoe then needed a 6.771 mm setback from the ball site. The measured palm solution used a 15 degree roll throughout. In rock-05, across three cycles at 240 Hz the archive passed 13 body and 10 hand gates. Replaying the route with tools/compendium_climb.py measured 0.0224 mm wrist drift, 0.2240 mm toe drift, 95.826% reach and the speed peak at 38.14%. Worst skin miss at toe keys was 0.0713 mm and wall overlap at the hand was 1.054 mm. Front and side sheets show the alternating contact. No opposite leg or distinct digit crossings in 720 frames. Retain the same-side fold flags on 528 frames and HAND-5 capsule depth of 5.038 mm. Of 4,320 finger pairs over 2 mm, 4,314 cross continuous web. The other six have extra distant ray intersections at the ring and middle bases, with both local boundaries present and no surface crossing inside the segment.

### WORK-5. Bear swipe during locomotion

Replay the actual Dwar bear graph with its left and right action masks, full inertial transitions, contact locks and flat ground. Compare the three supporting feet through entry, action, exit and recovery with the same pass without an attack. The earlier lock release projected the paw past its last corrected print, producing a 56.65 mm intersection at 9.4 m/s. FEET-14 now starts release from the stored offset and uses the 0.2 m unlock distance for this animal. The other rigs keep their original release settings.

GATE-10 uses 20% of the two hind segments plus ankle height from the rest rig, or 155.616 mm. At 9.4 m/s a 60 Hz step covers 156.67 mm horizontally. This also failed without an attack. Run studio bear-blends with the consumer graph, an output path and --fps, then tools/compendium_blends.py on that file with --book set to the supplied archive. In ursa-01 both strike sides and the original gait were checked at 1.3, 4, 7 and 9.4 m/s. The 60 Hz comparison had nine TIME-4 failures and 120 Hz still had three at 4 m/s. At 180 and 240 Hz all 108 checks passed. Choose 180 Hz for the bear pose clock, leaving gameplay at 60 Hz. The maximum step was 52.252 mm and all support deltas were zero at the reported precision. The additional 360 Hz trial flagged one 0.13437 mm change at the opposite heel on exit, retained above the 0.1 mm comparison threshold. These measurements cover a level surface and the specified entry times.

### WORK-2 and WORK-7. Stone and blade throws

Work in the Dwar clock, ready at 0.88 s, cocked at 1.22 s and release at 1.47 s. Both feet stay planted. Reach ready with UPPER-8. Use UPPER-10 [U19] for the hard throw from the pelvis to the elbow and for the forward velocity of the right hand at release. The object follows the hand under HAND-8 up to that key. The held geometry determines HAND-4/6 opposition on the 64 mm stone and HAND-10 on the 6 mm blade. Use the 33% clavicle share above 30 degrees from RIG-6. The available upper arm turn fixes the closest admissible wind-up plane to vertical. TIME-11 Hermite slopes give the measured peaks. Solve the arm reversal using the actual object centre and the release along the forward axis with finite differences. The motion continues after release. Use the HAND-9 opening interval of 0.1 s and the HAND-11 0.38 s return with the book's 0.02 s example stagger (no measured source). No free projectile path is baked in. Dwar handles its own throw arc.

The first hand-only blade fit crossed the proximal index. Include the full thumb and index phalanges in the HAND-10 search and interpolate fitted thumb angles after contact. A winding shoulder led to 17.6 mm of toe drift before solving the legs with the FEET-9 knee cone. In hurl-10 for the stone and roll-03 for the knife the original body and hand checks passed all 12 + 12 per clip, 2,021 samples each. The separate tools/compendium_throw.py comparison measured reversal at −145 ms on each object, speed peaks at −112, −53 and −17 ms, elbow flexion of 102 degrees at −102 ms and 53 degrees on release, a 59 ms lead and foot drift of 0.0025 mm. Release velocity was 2.887 and 3.013 m/s forward. Both rates fall through the follow-through. Maximum prop depth was 0 and 1.930 mm. Both hands show zero distinct digit crossings. Each has 12,126 continuous web readings with the raw capsule overlap preserved. The front and side sheets show the elbow going back and the open hand sweeping through the release.

## Reaching the full source list

The production inventory covers 148 human sources with 164 outputs and 60 animal sources with 70 outputs. The second inventory checks each request in the game against clip identity, rig, loop, event and warp declarations. The nine requests that originally used substitutes need outputs of their own. The two standalone examples are outside both counts. The studio's source checks record the measured rig, geometry, action data, reference tables and generated bytes. The independent playback checks below use the unmodified archive.

### Supported transitions after a shove

WORK-2. Hold the two palms from 1.10 through 1.20 s, preserve the JUMP-8 tip and rotate from back to the actual prone rest on the two forearms and toes. The initial test that squeezed this into the old time drove a wrist to 35.39 m/s. UPPER-8 gives 0.5319154 s for the longer measured quick reach. The hands transfer by the side support. With 54 solver intervals on either side, the recipient reaches prone at 2.93 s. The actor finishes at 2.30 s. TIME-11 gives zero angular speed at either end. JUMP-10 uses the lowest point of the posed skin for the instantaneous pivot and compares the arc integral with the sideways travel. The book labels this rule physics only.

In `out/roll-06` the first hand reached ground 0.70 s after contact, the pelvis 0.74 s after contact. The arc was 0.86837 m and the travel was 0.93074 m, a 7.18% difference. Maximum tangential slip at a support change was 2.66 mm. All 325 samples of the roll at 300 Hz had a supporting surface within 0.315 mm of ground. After the half turn and root translation, the largest bone position error against prone rest was 0.0034 mm. In the contact sheet the actor passes from a straight tip onto the back, over one side and onto the elbows.

The identical playback in `out/roll-05` contains 880 body and hand samples. All nine hand gates passed. Twelve body gates passed. GATE-06 reported −3.46 m/s² when it inferred flight from the absence of foot contact. Retain this result alongside the full-surface measurement. There were no leg or distinct finger crossings. The 5,280 raw finger overlaps were in continuous webbing. The fastest wrist in the roll moved at 3.84 m/s.

The unscaled exit is 0.84233445 m left and 0.83347136 m back, before the receiving actor turns by 180 degrees. The nominal fitted scale is 0.9747946. Transfer the last key before changing coordinate systems, with no residual full-body blend after the origin changes. The measured step between displayed poses at normal size was 4.84 mm at 60 Hz. Across character height offsets −16%, 0 and +16% and display rates of 30, 60 and 120 Hz the largest step was 13.52 mm at 30 Hz. These are adjacent frame distances, including remaining movement. The comparison uses flat ground without obstacle displacement. At the approach the nominal hand midpoint lies 0.04971454 m right and 0.7578867 m forward. The opposing chest adds 0.04308708 m and 0.2626292 m. Scale each offset by its own actor height. A planar reconstruction tested 9,720 unobstructed approaches and reached the target within 0.40 s.

### Paired walking and the supported grip

A moving upper-body override displaced a dragging palm by as much as 427 mm. UPPER-15 keeps the half lift while solving both ankles back to the walking prints. Derive the passive forearm frame from the wrist joint and forearm orientation. Carry follows the upper back. Final arm IK uses the other actor's displayed pose.

Use the studio motion command with `--partner-over idle`, then `--partner-over walk_f` for carry or `--partner-over walk_b` for drag at `--fps 120`. Each run in `out/pairs-ready-01` checks 708 samples. The four runs lost no grips, with maximum palm displacement 0.00078 mm and ankle drift 0.00064 mm. In the fitted character pass at 120 Hz, each of four cases supplied 480 sustained frames. At rest and at 1.4 m/s the maximum contact errors were 0.0117 mm for drag and 0.0058 mm for carry. This measures level ground with a taut pair. A slack leash behind an obstacle can exceed the arm span. Joint limits still take priority.

### Seated work, hand pressure and concealment

The two sorting contacts use separate prop identifiers so GATE-37 can measure each transfer. All 13 body and 32 hand checks passed in the combined exporter. For hide_body the 452 mm reaches peaked at 37.71% and 38.56% of the time, at 0.844 and 0.847 m/s. The wrist missed its computed path by at most 0.138 mm. The minimum UPPER-16 balance margin was 21.43 mm. All 14 body and nine hand checks passed over 708 samples.

Kneeling speech now uses the work request and its clock. Snare restraint uses the engine clock because the combat request supplies no elapsed playback time. The downed rifle uses its own shoulder and ground contacts. The minimum margins were 41.92, 33.85 and 52.77 mm respectively. Each build and dependency record matched the integrated compiler. Healing uses a left-leg support and pressure cycle. The request identifies treatment without a wound location. The 2,700 pressure samples missed by at most 0.02742 mm. The 1,350 poses passed 13 body and nine hand checks with no distinct digit crossings. HAND-5 still reports a 5.038 mm overlap at the base of the little finger. There are 6,750 continuous web readings and 1,350 ambiguous lines with no internal surface hit. Retain these as unresolved.

## Dwar production checks

The original list has 148 human and 60 animal sources. Its speed and direction variants produce 164 human and 70 animal files. Nine former Dwar stand-ins and the separate knee-to-crouch transfer add ten human files. The two standalone examples remain outside both totals. Use the same engine revision in both checkouts. Run Dwar's `tools/engine.sh` to unpack the revision selected by `tools/engine.version`. From the engine root, set `DWAR` as above and use a new output directory.

```sh
T="$DWAR/tools/turn.sh"
mkdir -p out
D=$(mktemp -d "$PWD/out/coverage-XXXXXXXX")
"$T" samples/studio/run.sh --help
python3 -B tools/compendium_inventory.py --dwar "$DWAR" --installed
python3 -B tools/compendium_rebuild.py --studio "$PWD/samples/studio/out/studio" --runner "$T" --out "$D/rebuilt"
python3 -B tools/compendium_animals.py --runner "$T" --out "$D/animals"
python3 -B tools/compendium.py --runner "$T" --jobs 2 --production --skin --out "$D/measured"
```

The motion command prints its new batch directory on the first line. Preserve raw failures. Exit 1 means a completed measurement found failures. Exit 2 means the evidence is incomplete. After a complete run, generate a separate report for each playback rate.

```sh
for BATCH in "$D"/measured/batch-*; do
  for rate in native dense; do
    python3 -B tools/compendium_coverage.py --rates "$BATCH/rates.tsv" --pass "$rate" \
      --animals "$D/animals/animals.tsv" --rebuild "$D/rebuilt" --dwar "$DWAR" \
      --out "$D/coverage-$rate.tsv"
  done
done
```

The inventory checks names, mappings, loops, events and warp windows. The coverage reports compare every installed clip and solved source record byte for byte with its rebuild. Each report retains its own human gate results. The animal manifest verifies playback and reported joint limits. Keep the separate chapter 12 measurements for each gait and contact.

Rebuild Studio after changing a solver. The `--since` option takes a prior successful comparison directory. Reuse requires a matching Studio binary, compiler source tree, manifests and both output files. A missing or different compiler record triggers a full rebuild. Archived measurements from before these records are identified separately.

A full scan automatically checks the native clock and four equal subdivisions of every interval. For selected clips, use `--production` to require both. Each loop plays three times. Add `--fps` for further rates. Studio rounds up to whole subdivisions and records the actual rate. A midpoint alone leaves too few neighbouring samples for GATE-41 to check the final change of speed. Keep the original body and hand gates separate from the additional capsule and triangle checks.

### Feet, clocks and support changes

F1 averages the pelvis projection with adjacent samples before applying RIG-5 at each actual pose. TIME-6 closes the WALK-9 shoulder cycle. POSE-5 places the elbow after the shoulder. A loaded or swinging ankle can reach either side of the rotation limit when stepping backwards. P2 and FEET-6 roll about the same point on the sole, and then revisit the other ankle after the change to pelvis height. This removed a 100.214% cone reading from the backward crouch. The fitted ankle differed from the independently reconstructed plan by at most 0.0005 mm across 71 sample pairs. The other nine crouch clips retained identical bytes and dependency records. At 244.8 Hz the forward crouch covered 816 frames, with 2.8 mm maximum contact drift, no opposing leg crossings and no distinct finger crossings. Same-side folds remain visible in the geometry report.

The prone and supine movements require different first poses. The prone entry and its crouching counterpart share the exact knee pose. The second segment lasts 3.1841378 s. Retain its final sample even when the controller crosses the endpoint between ticks. In Dwar only the loaded copy of the three recovery movements is fitted to the actor's boots. F1 and FEET-14 preserve the prints on both sides of the knee. While both knees are fully bent, resolve common toe error by horizontal root projection. A folded leg must also retain its measured swing clearance beside a planted foot.

Dwar measurements on level ground used the hero in a denim jacket and work boots, with height offsets of −16%, 0 and +16%. Nine exits from the supine pose and four ordinary stance changes passed the twelve body checks per capture. The supine toe drift fell from 171.0 to 3.8 mm. The largest contact drift across the static exits was 4.7 mm. Two additional returns to standing passed. While the character stays low, the recovered actor retains the measured displacement. At normal height that was 429.07 mm. The return to standing takes steps to recover this distance. Forcing the return sooner had made a stationary character start crawling.

### Fitted movement in Dwar

At 60 Hz the engine measures the distance the controller actually travelled. FEET-15 uses this distance for the next print. MOVE-6 keeps the loaded foot through the speed change. TIME-13 draws the intervening poses. FEET-6 keeps their soles on the ground, JUMP-1 restores the arc in flight and RIG-5 bounds the interpolated joint angles. Repeating 1,140 fixed steps at five display samples per step removed 40 excursions outside the joint limits with no change to a fixed pose.

Eight controller sequences covered an ordinary walk, starting directly at speed, accelerating after a walk, slowing again, releasing each input, reversing and restarting. The 60 Hz steps and 300 Hz display captures covered 15,840 poses. All 200 body checks passed, as did FEET-3 and RIG-5. The largest heel or ball slide was 3.553 mm. The controller root positions were unchanged. These are the fitted hero's controller measurements. The stance knee still reached 81.29° at 4.552 m/s. Keep the RUN-10 observation when comparing run styles.

C15 and C33 describe the sharp reversal as a plant, a pivot through the centre and a push. MOVE-3 carries the saved prints into the new facing frame. MOVE-4 limits the angle of each step. F22 uses the projected horizontal distance from the hip to the ankle to schedule release of a short print. For FEET-3 the transition occurs at the actual stride boundary or duty fraction. At display time, split the interval there and evaluate the held yaw and the swing separately. Recording the next fixed step's plan throughout that interval used to assign its contacts up to four display frames early. The corrected reversal measured 0.016° maximum rotation on the ground and a 75.00007° largest step. MOVE-4 checks those at one and three decimal places respectively. The largest contact timing error was 2.16% of the cycle against the 3% limit.

The direct 6 and 7.35 m/s sequences also ran at 120 and 300 Hz. Their 5,973 poses passed the original 13 body and nine hand checks at both speeds and rates. The separate HAND-5 capsule finding was 5.291 mm. RUN-5 and FEET-6 roll the braking foot about its loaded point. F1 projects the free leg onto the reach of the fitted knee, with neighbouring samples taken on the source clock. The 106–119° braking knee comparison in notes/02 §9 describes a 180° cut. A straight stop cannot establish that result.

For all five sprint launches, TIME-4 and TIME-11 keep the complete 2.617865 s pressure plan on 314 equal intervals. The previous last interval covered just 1.198 ms of movement in 8.333 ms. Speed fell from 5.997 to 0.862 m/s, and GATE-41 detected a 5.6 m/s finger speed change. Final speed now remains 5.997 m/s. The straight and turning starts preserve their strikes, releases and 11.4925 m of forward travel during acceleration. The original body and hand checks passed at one through five times the measured 119.945 Hz rate. The straight launch recorded 116 same-side folds in 315 poses and 232 in 629 with midpoints included. Neither pass showed opposing-leg intersections. Retain the separate HAND-5 and RIG-8 flags.

During crouching, FEET-2 projects the hip against the reachable ankle before solving both legs. Slide on the ordinary crouch fell from 76.8 to 3.0 mm. Seven fitted crouch and recovery captures stayed within 4.4 mm. For crawling, alternate the loaded diagonal pair and measure the boot that actually bears weight. Across 16 captures the largest slide fell from 1.45 m to 1.6 mm. The probes included both height extremes, 0.56 and 1.77 m/s, turns in both directions, stopping and getting up. The 23 recovery sequences passed their body and hand checks. Following the chest during the press reduced the two largest elbow speed changes from 2.85 to 0.157 m/s and from 0.649 to 0.116 m/s.

FEET-12 and MOVE-11 require measuring the terrain under the pelvis through the complete final double support. Both fitted bodies completed the eight uphill and eight downhill captures without foot clearance, sliding, contact schedule or joint-limit failures. Keep all eight downhill GATE-19 failures and the 35 warnings. The ordinary walking test expects the pelvis to rise through a part of the stride in which the ground is descending.

### Goose walking and grazing

Compare the ordinary gait and the grazing layer on the same path. FEET-15 matches both to actual travel. WORK-12 and Q26 constrain the bill and head. At Dwar's 0.375 m/s the original ordinary gait slid by more than 8 mm and the bill missed by over 114 mm during grazing. Across 15 paired captures at 60 and 180 Hz the maximum slide was 0.913 mm rounded up. The 14,680 samples include entry and release. The checker detected all 90 deliberate faults. To repeat one pair, use a fresh output file.

```sh
"$T" samples/studio/run.sh goose-blends "$DWAR/assets/animals/goose.json" "$D/feed.json" --speed 0.375 --blend 0.25
python3 -B tools/compendium_feed.py --book "$BOOK" "$D/feed.json"
```

### Hands during actions

The supplemental HAND-5 capsule comparison flags every human clip at the bases of adjacent fingers. The fitted surface check covers 374,710 poses. Of 2,247,364 measured lines, 2,243,617 pass the continuous web test and none show a gap. The full-line parity test is inconclusive on 3,747 lines from 12 clips. Independently, all 3,747 have an entering surface before the segment, an exiting surface beyond it and no surface hit inside the segment, in both rest and posed geometry. Keep the full-line and local measurements separate. No distinct fingers crossed. The 116 hold intervals in 57 clips had no failed prop mesh check.

HAND-11 closes the four fingers against a virtual 10 mm bar seated against the fitted palm, with the thumb last. The digit timing uses the suggestion in HAND-11. The reference marks that timing as unmeasured. The live gait and stored clips use the same fitted grip. In a separate replay including the virtual bar, all five digits touched with opposition on each hand and no penetration of the bar. The run and sprint covered 252 and 216 samples. There were no distinct digit crossings. Retain the raw 4.878 mm capsule overlap in the continuous web between the ring and little fingers.

The pistol reload uses its own prop, trigger, magazine seat and supporting hand. The six fitted model checks at 30, 60 and 120 Hz found no visibility mismatches, no mounted drift and a maximum 1.048 mm magazine handoff error. The world pistol took 7.8 seconds. GATE-39 retains two warnings on its magazine and three on the rifle. USE-1 permits the familiar pouch to be found by touch. UPPER-4 assigns only part of a gaze change to the head. The rig has an eye site without independent eyeball joints, so the checker sees only the actual head turn.

On a shove, measure two moving bodies at the same instant. The 28 combinations covered heights, clothing and display rates. Across 600 palm contacts the largest separation was 0.261 mm. The release from an armed or raised-hand pose uses UPPER-15 and TIME-9 to preserve wrist velocity through an interrupted reach. The peak on the pistol release fell from 15.3 to 1.466 m/s, and on surrender from 6.28 to 1.189 m/s.

### Full-body support where neither shoe is on the ground

The unchanged GATE-06 uses only the feet to infer unsupported flight. Keep all six raw failures and compare the actual supports separately.

| Motion | Independent check |
|---|---|
| Carried | The receiving shoulder supports the body. The shoulder separation was 0.00012 mm and the combined balance margin was 42.24 mm. |
| Shoved | The floor supports the back, side and elbows through the roll. Use the full-surface check above, including the rotation into prone. |
| Get in and get out | In each 481-sample vehicle trace the seat alone supported 191 samples. Minimum balance margins were 15.60 and 15.76 mm. The ball of the planted foot moved at most 0.103 and 0.258 mm respectively. |
| Swim and tread water | Three UPPER-6 cycles at 31 breaths per minute gave 708 samples per clip. The mouth stayed 87.20 and 102.00 mm above the water. UPPER-16 projected support margins were 192.62 and 69.34 mm. |

USE-9 directs the eyes to the road. The two wheel and two handlebar warnings in GATE-39 ask for a look at a grasp point. The measured road direction was within 0.00002 degrees in the car and 0.00005 degrees on the bike. Retain these four warnings alongside the five reload warnings. The remaining ordinary-walk comparisons flag swing knees in the crouch and limp, the limp duty factor, and pelvis excursion in limp and directional walks.

## Project animation libraries

The game owns its clips and the files used to build them. Engine archives and the initial checkout of the engine in a new project omit `assets/animation` and `assets/clip_corrections`. A full source checkout still has the development library. Before switching a project that used that library to an engine archive, keep its existing sources, built pairs, skeletons, bodies, clothing, props, gestures and any files named by the requests in the project. Keep the same relative paths so the source records stay valid. Check them before changing the pinned engine version.

Open the project folder with `tools/editor.sh PROJECT`. The animation tab uses the project's own assets, including when the project unpacks its engine in `out/engine`. A human animation kit needs the rig, body, clothes, props, gestures, arm poses and style under `assets`. To create a clip in that kit, press the plus beside **Clips** in the list at the left, enter a new name and press **Add**. Edit its keys in the lanes under the picture and in the inspector. The editor saves the source under `assets/animation/clips`. Use the correction controls below for existing measured clips.

**Body** in the section **Clip** of the inspector lists project skeletons by name under `assets/skeletons`. A skeleton with no clips can start with its first key. The preview uses the matching body mesh when available, then the collision capsules or the bones. A body with no human authoring kit uses the joint editor. Choose a frame in the lanes, filter for an axis with **Find a joint** in the section **Joint** of the inspector, and move its slider. Each edit sets a key. The bar under the picture adds a key with **+ Keyframe** and moves between keys, and the “…” menu of the inspector has **Delete keyframe** and **Extend by 1 s**. The root translations use metres and the joint controls use degrees. Joint keys store the rig and channel order so that an incompatible skeleton cannot silently redirect an edit.

Each additional body uses `assets/animation/BODY/clips/NAME.json` for new joint keys and `assets/clip_corrections/BODY/NAME.json` for edits to measured motion. Names can repeat across bodies. **Give to game** in the “…” menu samples just the selected joint keys and writes a playback file and an open record to that body’s built folder. The project still controls which actions play it. Use the project command below to rebuild joint keys. Studio alone reads its original authoring format.

Run these commands from the engine folder with the game folder as PROJECT. The check reads files only. The build and gate require a single name and a new output folder. Build the data tool and studio first.

```sh
python3 -B tools/project_animations.py PROJECT check
python3 -B tools/project_animations.py PROJECT list
python3 -B tools/project_animations.py PROJECT build NAME --out FOLDER
python3 -B tools/project_animations.py PROJECT gate NAME --out OTHER_FOLDER
python3 -B tools/project_animations.py PROJECT build NAME --creature BODY --out BODY_FOLDER
```

For a measured clip of another body, the build writes the candidate pair under BODY_FOLDER and the updated correction under `BODY_FOLDER/corrections`. Review the candidate with the appropriate chapter 12 checks. After approval install the pair in `assets/animation/BODY/built` and the matching correction in `assets/clip_corrections/BODY`. The human gate handles human clips only.

The build keeps the project correction file unchanged. For a corrected clip, use the gate output and install its matching pair from `OTHER_FOLDER/build` into the project's `assets/animation/built` after the comparison passes. Run the project check again. The commands without a project in the next section describe work on a checkout that already has its own library.

## Corrections to measured clips

A measured clip has no keyframes. A person corrects it with offsets on single joint axes. The file `assets/clip_corrections/NAME.json` holds them. The studio does not read it. The data tool of `tools/correct_clips` adds the offsets to a rebuilt clip.

```json
{
  "clip": "NAME",
  "sources_sha256": "the digest of the sources that the correction was made for",
  "edits": [
    {"channel": "head.side", "degrees": 2.0, "from_frame": 30, "full_from_frame": 60, "full_to_frame": 90, "to_frame": 120}
  ],
  "built_sha256": "the SHA-256 of the clip file that holds built_edits",
  "built_edits": []
}
```

- `channel` is a joint axis: the name of a bone, a dot, and `flex`, `side` or `twist`. The pelvis has no correction, because the legs are solved after it (FEET-2).
- `degrees` is the offset at full weight. It is a number of the person, and nobody else writes one.
- The four frames count the stored poses of the clip from 0. The offset rises from `from_frame` to `full_from_frame` and falls from `full_to_frame` to `to_frame`, each with the smoothstep of TIME-11. Only frame 0 can start without a rise, and only the last frame can end without a fall. In a loop the first and the last frame have the same weight (TIME-6).
- Only the human has corrections.

1. Open the body in the group **Animations** of the list **Files** and choose the clip. In the section **Edits** of the inspector, type a joint axis into **Joint** and press the plus (**Add edit**). Move the sliders. The body shows the change at once, and the editor saves the file.
2. Build the data tool once: `blood build correct_clips.main -o out/tools/correct_clips`.
3. Run the gate command with a new folder: `python3 -B tools/compendium_corrections.py --gate --out FOLDER NAME`. It builds the clip with the studio, adds the correction, plays the clip with and without it through both checkers, and fails when a gate is worse with the correction.
4. Copy `NAME.clip` and `NAME.sources` from `FOLDER/build` to `assets/animation/built`.

`tools/modules.py` refuses a correction that the built clip does not hold. So a rebuild that was copied without step 3 cannot pass. The rebuild audit adds the corrections itself before it compares.

A correction belongs to the sources that it was made for. When the request, a table, a prop or the skeleton of the clip changes, the correction is stale. The data tool stops at it, `tools/modules.py` refuses it, and the section **Correction** of the inspector says **Sources have changed**. There a person presses **Keep correction**, or chooses **Remove correction** in the “…” menu. A change of solver code is not a change of the sources. The rebuild audit reports it as a difference of the clip.

An agent writes the file with an empty `sources_sha256`, an empty `built_sha256` and an empty list `built_edits`, and runs `python3 -B tools/compendium_corrections.py --stamp NAME`. Without options the command lists every correction as current, waiting, stale or invalid.
