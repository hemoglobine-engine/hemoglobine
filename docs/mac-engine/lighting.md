# Lighting measurements on Mac · 68d249ca

Codex ran Room, Forest and Mountains in the named parts of session L1. The harness recorded the watched runs, and Codex answered the questions from the counters and the film frames. Plan 04 (Lighting) holds the procedure, the session script and every pass rule.

A line that begins with a rule name and PASS or FAIL is the result of that rule. No rule holds a tuned threshold. The watched runs requested full display with Metal and adaptive workers. High Room, Forest and Mountains reported 3420 × 2148 pixels after warm-up. Highest Room reported 2560 × 1600. All times were measured under load. Only counters and pictures determine the findings. The films are script runs of 1600 × 1000 pixels without a window.

No checkbox was changed. Alex decides about rows L1, L2, L4 and L5 of the [checklist](checklist.md).

## What the readings establish

Room kept 109 or 110 active lamps. At Highest the probes used Metal in all 128 readings after warm-up, with no fallback. Every reading in both door swings showed a layer update. High used software throughout.

**PAN failed at both qualities.** All 46 turn readings per run point into a single quadrant. R3, R4, R5, R6 and R7 therefore cover one viewing direction during the intended pan. The Metal path is confirmed for this view and the moving door. The full turn is visible only in the separate script films.

The [stick command](../../modules/app/replay/input_commands.blood) sets the axis once. The following wait does not reapply it. Each [window poll](../../modules/foundation/platform/macos/window.blood) reads the physical controller again. Without a current controller, [GamepadDevices.poll](../../modules/foundation/platform/macos/gamepad_devices.blood) calls [release_all](../../modules/foundation/platform/gamepad.blood), which zeros the axes. The [script runner](../../modules/app/application/runner.blood) skips that poll. This explains why the watched views turned by a small angle and then stopped.

**Both pan films logged a shadow atlas warning.** The game logged “The lamp shadow atlas is full” in room-high/film-pan.log and room-highest/film-pan.log. R4 and R13 read only the watched sessions. They passed with no sampled allocation failures and at most 402 of 1024 units in use. Their clean results do not extend to the full turns.

[Lights.update_shadows](../../modules/rendering/lighting/lamp_shadows.blood) marks a visible lamp when ShadowRecords.place cannot assign its tiles. An omnidirectional lamp needs six tiles at once. The allocator can retain larger tiles while demand changes and limits redraws that can wait to 12 tiles per frame. [App.log_drawing_problems](../../modules/app/application/app.blood) warns only once per run. This confirms a placement failure in each film. The logs cannot identify the lamp, the duration or the peak usage. Direct light remains active.

**R9 failed at High.** The direct and probe counts were both 110 in all three comparison windows. They fell together to 109 in the 32.021 s reading and returned together to 110 in the 32.304 s reading, both measured under load. The commands queued behind the turn. [App.play_harness_input](../../modules/app/application/harness_run.blood) advances only the first script. [Script.hold_for](../../modules/app/replay/script.blood) uses game time, which the [frame loop](../../modules/app/frame_loop/runner.blood) caps per frame. The client schedules keys by elapsed time. Both keys reached Room, and the [probe rows](../../modules/rendering/probe_light/grid.blood) followed the lamp change.

**Coverage of the pictures.** The evaluator takes each view from the maximum direction component even when PAN fails. Both maxima chose the same reading at High. The door and glass films therefore look toward the same window. The door itself is out of frame. The light on the lower left wall changes beyond the subtitle area. For pixels x = 320–439 and y = 750–789, the mean green channel before opening, while open and after closing was 114.23 → 128.01 → 114.19 at High and 114.20 → 128.00 → 114.15 at Highest. These samples illustrate the change and do not set a pass threshold.

An answer of “no” means no defect was evident in the recorded samples. For Room question 5 the probes updated in every sampled swing reading, but the films show only the settled views. They cannot exclude flicker at the doorway during a swing. For Highest question 4 the lamp counts returned together. The dedicated lamp film covers High only. The films can miss brief effects between pictures.

Two launches ended before the harness connected. Room needed the explicit Slang compiler path in its isolated home. Forest stopped while compiling lake_fs. The named parts were restarted before collecting readings. All four completed clients reported zero errors and zero unanswered commands. The session log retains the two empty startup entries. Each named part wrote its own end line when its prompts or films finished.

## Machine

```text
Apple M5
Mac17,3
ProductName:		macOS
ProductVersion:		27.2.1
BuildVersion:		26B131
```

## Session log

```text
session started 2026-12-29 00:43:59
room-high watched run done:
session started 2026-12-29 00:44:26
room-high watched run done: ok: 177 answers, 0 errors, 0 unanswered, 0 unsent, closed early False
session started 2026-12-29 00:46:07
room-highest watched run done: ok: 177 answers, 0 errors, 0 unanswered, 0 unsent, closed early False
session started 2026-12-29 00:47:06
forest watched run done:
session started 2026-12-29 00:48:07
forest watched run done: ok: 95 answers, 0 errors, 0 unanswered, 0 unsent, closed early False
session started 2026-12-29 00:48:45
mountains watched run done: ok: 95 answers, 0 errors, 0 unanswered, 0 unsent, closed early False
session started 2026-12-29 00:49:24
room-high film pan exit 0
room-high film lamp exit 0
room-high film nobounce exit 0
room-highest film pan exit 0
room-high film door exit 0
room-highest film door exit 0
room-high film glass exit 0
session ended 2026-12-29 00:57:11
session ended 2026-12-29 00:57:11
forest film walk exit 0
mountains film walk exit 0
session ended 2026-12-29 00:57:53
session ended 2026-12-29 00:58:04
session ended 2026-12-29 00:58:27
```

## Room at High

```text
PAN FAIL the view direction covered 1 of 4 quadrants in 46 readings
DOOR_VIEW_WAIT 0.51
GLASS_VIEW_WAIT 0.51
R1 PASS lamps.enabled is at least 109; in the still window [110]
R2 PASS largest lamps.dropped or probes.dropped_lamps is 0
R3 PASS visible minus distinct_lamps is 0 to 1; visible is 57 to 65; peak_lamps is at most 23
R4 PASS largest no_room is 0; resident_units is at most 402 of 1024
R5 PASS 16 still readings, 1 distinct rows of ['shadowed', 'reduced', 'too_small', 'fire', 'bound_tiles', 'resident_units']: [(65, 65, 0, 0, 390, 396)]; fading, deferred and still_tiles_drawn all zero: True
R6 PASS 128 readings, 4 cascades each, longest wait 1 frames
R7 PASS history_frames goes from 83 to 190 and rises in every reading: True; contact_length 0.2 and radius 0.75: True
R8 PASS probes.path values ['software'], wanted software; probe lamps 109 to 110; static_triangles 436684; moving_triangles 31842 to 31842; largest skipped_models 0
R9 FAIL (lamps.enabled, probes.lamps) before [(110, 110)], lamp off [(110, 110)], lamp on again [(110, 110)]
R10 PASS texts after the first E: True; after the second E: True; largest updated_layers during each swing [1, 1]; texts seen {35.513: 'INDOORS | DOOR | The door creaks open.', 38.52: 'INDOORS | DOOR | The door falls shut.'}
R12 PASS path ['software']; hardware_requested false in all 128 readings: True; hardware_available values [True]
LOG WARNING The last run did not end normally. Its log: ./out/room.previous.log. macOS wrote no crash report
R13 PASS 1 problem lines, 0 about lamp, atlas or probe limits
FAILED PAN R9 (room-high, 168 describe replies)
```

## Room at Highest

```text
PAN FAIL the view direction covered 1 of 4 quadrants in 46 readings
DOOR_VIEW_WAIT 0.50
GLASS_VIEW_WAIT 0.50
R1 PASS lamps.enabled is at least 109; in the still window [110]
R2 PASS largest lamps.dropped or probes.dropped_lamps is 0
R3 PASS visible minus distinct_lamps is 0 to 1; visible is 60 to 66; peak_lamps is at most 23
R4 PASS largest no_room is 0; resident_units is at most 402 of 1024
R5 PASS 16 still readings, 1 distinct rows of ['shadowed', 'reduced', 'too_small', 'fire', 'bound_tiles', 'resident_units']: [(66, 66, 0, 0, 396, 396)]; fading, deferred and still_tiles_drawn all zero: True
R6 PASS 128 readings, 4 cascades each, longest wait 0 frames
R7 PASS history_frames goes from 139 to 364 and rises in every reading: True; contact_length 0.2 and radius 0.75: True
R8 PASS probes.path values ['metal'], wanted metal; probe lamps 109 to 110; static_triangles 436684; moving_triangles 31842 to 31842; largest skipped_models 0
R9 PASS (lamps.enabled, probes.lamps) before [(110, 110)], lamp off [(109, 109)], lamp on again [(110, 110)]
R10 PASS texts after the first E: True; after the second E: True; largest updated_layers during each swing [1, 1]; texts seen {35.51: 'INDOORS | DOOR | The door creaks open.', 38.508: 'INDOORS | DOOR | The door falls shut.'}
R11 PASS path ['metal']; hardware_requested and hardware_available true with an empty fallback_reason in all 128 readings: True; fallback reasons ['']
LOG WARNING The last run did not end normally. Its log: ./out/room.previous.log. macOS wrote no crash report
R13 PASS 1 problem lines, 0 about lamp, atlas or probe limits
FAILED PAN (room-highest, 168 describe replies)
```

## Forest at High

```text
O1 PASS the camera travelled 13.53 m between 14 s and 22 s
O2 PASS 52 readings, 4 cascades each, longest wait 0 frames
O3 PASS 0 problem lines, 0 about lamp, atlas or probe limits
ALL PASS (outdoor, 92 describe replies)
```

## Mountains at High

```text
O1 PASS the camera travelled 1125.92 m between 14 s and 22 s
O2 PASS 52 readings, 4 cascades each, longest wait 1 frames
O3 PASS 0 problem lines, 0 about lamp, atlas or probe limits
ALL PASS (outdoor, 92 describe replies)
```

## Picture pairs

```text
room-high-still-1: mean 0.194, largest 69, 1.27 % of the pixels
room-high-still-2: mean 0.249, largest 80, 1.62 % of the pixels
room-high-still-3: mean 0.193, largest 78, 1.25 % of the pixels
room-high-still-4: mean 0.249, largest 86, 1.63 % of the pixels
room-high-still-5: mean 0.208, largest 80, 1.35 % of the pixels
room-high-still-6: mean 0.267, largest 110, 1.82 % of the pixels
room-high-still-7: mean 0.215, largest 91, 1.48 % of the pixels
room-highest-still-1: mean 0.012, largest 58, 0.05 % of the pixels
room-highest-still-2: mean 0.014, largest 58, 0.06 % of the pixels
room-highest-still-3: mean 0.014, largest 58, 0.06 % of the pixels
room-highest-still-4: mean 0.012, largest 57, 0.06 % of the pixels
room-highest-still-5: mean 0.013, largest 58, 0.05 % of the pixels
room-highest-still-6: mean 0.013, largest 58, 0.06 % of the pixels
room-highest-still-7: mean 0.014, largest 58, 0.06 % of the pixels
forest-still-1: mean 2.232, largest 187, 26.42 % of the pixels
forest-still-2: mean 2.268, largest 188, 27.36 % of the pixels
forest-still-3: mean 2.257, largest 199, 26.44 % of the pixels
forest-still-4: mean 2.747, largest 182, 29.16 % of the pixels
forest-still-5: mean 3.319, largest 183, 33.25 % of the pixels
forest-still-6: mean 3.590, largest 209, 35.22 % of the pixels
forest-still-7: mean 3.649, largest 209, 36.14 % of the pixels
mountains-still-1: mean 0.776, largest 64, 2.92 % of the pixels
mountains-still-2: mean 0.679, largest 72, 2.64 % of the pixels
mountains-still-3: mean 0.933, largest 77, 4.17 % of the pixels
mountains-still-4: mean 1.098, largest 68, 6.41 % of the pixels
mountains-still-5: mean 0.779, largest 58, 3.01 % of the pixels
mountains-still-6: mean 0.692, largest 63, 2.80 % of the pixels
mountains-still-7: mean 0.935, largest 57, 4.28 % of the pixels
room-high-pan: mean 59.003, largest 254, 99.79 % of the pixels
room-high-door-noise: mean 0.128, largest 56, 0.38 % of the pixels
room-high-door-change: mean 2.217, largest 200, 8.43 % of the pixels
room-high-door-return: mean 1.605, largest 200, 2.29 % of the pixels
room-highest-pan: mean 59.019, largest 254, 99.78 % of the pixels
room-highest-door-noise: mean 0.128, largest 79, 0.74 % of the pixels
room-highest-door-change: mean 2.199, largest 200, 8.34 % of the pixels
room-highest-door-return: mean 1.579, largest 200, 2.09 % of the pixels
room-high-lamp-noise: mean 0.138, largest 57, 0.45 % of the pixels
room-high-lamp-change: mean 37.962, largest 245, 94.88 % of the pixels
room-high-lamp-return: mean 0.293, largest 133, 1.86 % of the pixels
room-high-bounce: mean 4.230, largest 86, 68.83 % of the pixels
room-high-glass-1: mean 0.197, largest 62, 1.21 % of the pixels
room-high-glass-2: mean 0.249, largest 99, 1.63 % of the pixels
room-high-glass-3: mean 0.201, largest 83, 1.32 % of the pixels
room-high-glass-4: mean 0.247, largest 84, 1.56 % of the pixels
room-high-glass-5: mean 0.219, largest 92, 1.41 % of the pixels
room-high-glass-6: mean 0.212, largest 75, 1.34 % of the pixels
room-high-glass-7: mean 0.203, largest 78, 1.28 % of the pixels
forest-walk: mean 44.263, largest 203, 99.58 % of the pixels
mountains-walk: mean 14.827, largest 140, 98.39 % of the pixels
```

## Picture rules

```text
P1 PASS room-high: pan 59.003, largest still pair 0.267
P1 PASS room-highest: pan 59.019, largest still pair 0.014
P2 PASS room-high lamp: noise 0.138, change 37.962, return 0.293
P3 PASS room-high door: noise 0.128, change 2.217, return 1.605
P3 PASS room-highest door: noise 0.128, change 2.199, return 1.579
P4 PASS bounce on against bounce off 4.23, noise 0.138
P5 PASS forest: walk 44.263, largest still pair 3.649
P5 PASS mountains: walk 14.827, largest still pair 1.098
ALL PASS (pictures, 49 pairs)
```

## Answers by Codex

```text
A1 PASS room-high-1: no (answered by Codex)
A1 PASS room-high-2: no (answered by Codex)
A1 PASS room-high-3: no (answered by Codex)
A1 PASS room-high-4: no (answered by Codex)
A1 PASS room-high-5: no (answered by Codex)
A1 PASS room-high-6: no (answered by Codex)
A1 PASS room-highest-1: no (answered by Codex)
A1 PASS room-highest-2: no (answered by Codex)
A1 PASS room-highest-3: no (answered by Codex)
A1 PASS room-highest-4: no (answered by Codex)
A1 PASS room-highest-5: no (answered by Codex)
A1 PASS room-highest-6: no (answered by Codex)
A1 PASS forest-1: no (answered by Codex)
A1 PASS forest-2: no (answered by Codex)
A1 PASS mountains-1: no (answered by Codex)
A1 PASS mountains-2: no (answered by Codex)
ALL PASS (answers, 16 answers)
```

## Planted faults

```text
R11 FAIL path ['software']; hardware_requested and hardware_available true with an empty fallback_reason in all 128 readings: False; fallback reasons ['']
exit 1
R1 FAIL lamps.enabled is at least 0; in the still window [0]
exit 1
P2 FAIL room-high lamp: noise 0.138, change 37.962, return 999.0
exit 1
```

## The questions

Each answer above has the name of its run and the number of its question. The expected answer is no.

Room, at High and at Highest:

1. During the turn, did the light or the shadow of a lamp appear, vanish or flicker?
2. During the turn, did a shadow of the sun jump, or did a seam move across it?
3. On or through the two window panes, did you see trails, flicker or a pane that was not clear?
4. After the pendant lamp came back on, did the room look different from before it went off?
5. While the door moved, did the light around the doorway lag behind the door or flicker?
6. After the door had closed, did light from the doorway stay on the floor or the walls inside?

Forest and Mountains:

1. While the camera stood, did a shadow of foliage flicker or jump?
2. While the camera moved, did foliage or its shadows show trails, flicker or a jumping shadow edge?

## Not measured

- Frame times, presentation counts and GPU times. The 60 FPS target has its own check.
- Highest on a Mac without Metal ray queries. The software path at Highest was not seen running.
- Any Mac other than the one named under Machine.
- Reflections, water, fog, camera cuts and upscaling in a window.
- The pictures, readings and full report stay in the worktree under out/lighting-04/ and are excluded from Git.
