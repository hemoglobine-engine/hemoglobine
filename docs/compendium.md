# Hemoglobine animation work

Every animation and every frame must come from the supplied animation compendium and be checked against it. The project supplies movement requests, the body and the objects to measure. The compendium supplies the motion. A pre-existing clip is a comparison, never a source for a new pose. A missing measurement stays unresolved until measured.

## What the checker covers

The archive SHA-256 is `f791798bf952193826904cc35dcdbb6768be57262979a29b22f343f77d1a69f9`. The runner verifies it and compares the installed human table byte for byte. Both Python gates run unchanged. No playback window is needed.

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

From the engine root set `BOOK` to the original zip and `T` to the local command scheduler. Keep the build in a separate output folder. Start with a clip whose compendium source exists.

```sh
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
