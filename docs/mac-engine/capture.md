# Mac validation for 3ace1438

Use the [checklist](checklist.md) for all nine decisions. No games or editors were started during the offline work.

## 1 · Record the baseline before tuning

Use the M5 display at its usual macOS setting. Let the window finish entering full screen and keep it visible and frontmost. The harness can keep rendering when covered. Record the display setting, backing dimensions and actual drawable and main scene pixels. On macOS, `render.refresh_hz` reports the display’s maximum rate with a fallback of 60. Use an independent trace to count actual presentations. The scene must stay at 100% of the acquired drawable. Any dynamic resizing, lower-resolution input or offscreen frame invalidates the interval.

The [optimized programs](evidence.html#out-offline-b20upuro-measurement-builds-log) belong to the full offline checkpoint at `3ace1438`. Run each one in its own `samples/<name>` directory for development captures. Packaged apps follow a separate launch workflow. The [harness guide](../harness.md#measuring-a-mac-window) explains the recorded fields.

| Setting | Baseline |
|---|---|
| Backend | `HEMOGLOBINE_GRAPHICS=metal` |
| Effects | `HEMOGLOBINE_QUALITY=high` |
| Resolution | `HEMOGLOBINE_FULL_DISPLAY=1` |
| Harness | `HEMOGLOBINE_HARNESS=window` |
| Worker comparison | Set `BLOOD_THREADS=1` for one worker. Unset it for adaptive scheduling. Confirm actual pool width and activity. |
| Occlusion comparison | Unset `HEMOGLOBINE_GPU_OCCLUSION` for normal drawing. Set it to `0` for the direct reference. |

| Program | Fixed options | Capture |
|---|---|---|
| Starter | Defaults | Small-scene overhead and direct drawing |
| Room | `--bounce --reflections` | Lamps, door movement, six-face refresh, glass and shadows |
| Forest | `--dense --materials --waves --fog --particles --props` | Occlusion, card movement, crossing prop cells |
| Mountains | `--trees --materials --waves --fog --props` | Distant terrain, wind, water, unloading and reload |

Room reads saved settings after the quality environment variable. Leave `ROOM` unset and confirm High in Settings → Quality before the warm-up. Confirm Highest separately for the hardware pass. Keep `--goal`, `--share`, `--shot` and `--script` off display runs. Record any effective frame limiter and quality changes.

### Starting the first capture

The example below uses the earlier full batch. For the newer build use the [updated capture guide](changes.md). Start Forest manually from the repository root with the corresponding archived build outputs in place. Wait for the full-screen transition before recording. This command starts the scene, with measurement and route input left to the capture session.

```zsh
(
  cd "samples/forest" || exit 1
  env -u BLOOD_THREADS -u HEMOGLOBINE_GPU_OCCLUSION -u HEMOGLOBINE_PICTURE \
    HEMOGLOBINE_GRAPHICS=metal HEMOGLOBINE_HARNESS=window \
    HEMOGLOBINE_QUALITY=high HEMOGLOBINE_FULL_DISPLAY=1 \
    "../../out/offline-b20upuro/measurement/forest" \
    --dense --materials --waves --fog --particles --props
)
```

For a single worker replace `-u BLOOD_THREADS` with a `BLOOD_THREADS=1` assignment after the other `-u` flags. For the direct reference, move `HEMOGLOBINE_GPU_OCCLUSION=0` to the assignments and remove its `-u` flag. Change the working directory, executable name and flags together for the other rows. Verify the [optimized binary digests](evidence.html#out-offline-b20upuro-measurement-sha256sums) before collecting evidence.

Use normal window input at real-time speed. For harness control, set `speed` separately with `{"factor":1}`, then use `run` with `{"seconds":60,"fast":false,"hold":false}`. The default fast mode can advance several steps in one displayed frame. The `run` duration uses game time. Start an independent 60-second wall-clock presentation trace after warm-up and record `real_seconds`. Keep the route running through that interval. Keep route inputs and seeds fixed. Begin outside the destination cells, before their first load. Alternate one-worker and adaptive runs in four matched pairs at normal occlusion. For a separate direct comparison keep the worker count fixed and change only the culling setting. Save the same views and ordered results. Use `profile` histories for short diagnostics and a full Metal presentation trace to count distinct displayed frames. Use `profile` with `{"seconds":1,"history":true}`. Check omitted and dropped rows and lists. The rolling 180-frame history cannot establish a one-minute result. Collect screenshots outside timed intervals. A mixed interval carries `had_look`. For upload reuse, only `since_frame == 0` marks fresh storage. Slot zero recurs normally. Compare the same slot after a full ring rotation. Histories give copy counts, including corrections. For individual row writes, arena reuse, simultaneous work and ordered Metal submission, use a CPU and GPU trace. Worker labels alone cannot show those facts. `Views elapsed` includes merge, `Shadows` includes preparation and queue wait includes pass readback.

## 2 · Check the combined scenes

[Additional optimized programs](evidence.html#out-offline-b20upuro-support-builds-log) cover Driving, Crates, Hills and the custom Level Editor sample. Use `support/<name>` in this batch with the matching `samples/<name>` working directory. Verify the [digests](evidence.html#out-offline-b20upuro-support-sha256sums). The desktop project editor is a separate [build](evidence.html#out-offline-b20upuro-game-editor-main-log).

- **Frame time.** Warm up 10 seconds. Count at least **3,600 distinct presentations in 60 seconds on each of Room, Forest and Mountains** with adaptive scheduling. Aim for p95 ≤16.7 ms, p99 ≤33.3 ms and zero cell-load stalls above 33.3 ms. Record the worst frame, missed deadlines and waits. Target a median renderer CPU reduction of at least 20% in Forest with at most 5% extra CPU time in Starter. Never average scenes or substitute a lower resolution.
- **Streaming.** Repeat each route out and back three times, reverse at a boundary and switch levels mid-load. Include Hills with `HEMOGLOBINE_STREAM_CELLS=1`. Follow [the in-flight switch](memory.md#switching-a-streamed-display-in-hills). For the [playable level switch](memory.md#switching-playable-levels), repeat with `HEMOGLOBINE_STREAM_CELLS=worlds` and require the collision world, spawn and camera to switch together only on a new ticket. Use the [per-route ceilings](memory.md) and [streaming guide](../guide/streaming.md). Read `prop_stream_budget`, `prop_stream` and `prop_stream_peaks` with `values` in Hills and both showcases. In both outdoor scenes compare [the live model bindings and image levels](memory.md#following-outdoor-detail), then read `route_stream`, `terrain_stream`, `canopy_stream` and each `_peaks` record. Record `padding_bytes` separately from payload on the same frame. Read `prop_stream_cells` and `prop_stream_retiring`. Follow the ticket through admission, mip swaps and retirement. Check `refining`, `mip_demand`, failed and awaiting cells, GPU waits and retained bytes across multiple stationary frames. No outstanding work may remain. Check collision continuity. A cancelled decode must stay charged until the old inbox drains. Confirm that it cannot publish after a reversal or a change to synchronous loading. The raw file limit covers the level, its nested prefabs, kinds and rules. Track parser memory separately.
- **Visibility.** Match direct and GPU runs. Match each valid camera, terrain and canopy result to `render.visibility_serial`. Pending and invalid results cannot establish zero rejection. Use `skipped` in observation order, since late results can arrive out of order. Read `render.direct_views` on the same row, checking `direct_views_omitted` for truncation. If using a separate `describe.visibility` snapshot, match `submitted_serial` to `render.visibility_serial` first. Record fallback reasons, both pyramid passes, compaction and drawing. `window.passes_valid` can be true from a single pass. Require every relevant pass by name and zero omitted rows, or use a complete Metal trace. Missing timing carries no cost estimate. Outdoor timing groups terrain and canopy. Use a Metal trace when a separate cost is needed. Verify zero missing visible surfaces, rejection per eligible class, and lower median GPU cost on the occluded route. Review terrain seams where the finest ring draws first, moving leaf silhouettes, transparent panes and near-plane crossings.
- **Physics.** Compare ordered state, events, contact ownership and saved state across workers. Include a descent that starts a replay slice a few millimetres above ground, a yawing box just above flat terrain, a supported slide, a shallow descent during a turn on a raised plate, a redirected impact with a thin static mesh, crossing a ridge, a spinning cylinder sliding at fixed tilt, a cylinder leaning into horizontal ground, a sensor on an inclined plane, two narrow crossings on opposite sides of a redirected path, a clear gap between compound members, repeated impacts, sensor removal and handle reuse, fracture, buoyancy, the pinned net and rigid Driving with `HEMOGLOBINE_RIGID_VAN=1`. Compare [fixed-step trace records](../guide/movement.md#comparing-fixed-steps) separately from the [Crates phase report](../guide/movement.md#capturing-the-mixed-crates-yard). Unset `HEMOGLOBINE_PHYSICS_TRACE` for timing. The separate diagnostic needs `HEMOGLOBINE_SOLVER_PHASES=1` with `--yard --script "wait 4"`. Verify the yard report covers steps 25 through 144 with 24 warm-up steps and 120 samples. Exit status alone does not prove the timing window is complete. These diagnostics do not count toward full-display evidence.
- **Lighting.** Record over 100 active Room lamps. Read the initial `reflection_refreshes` with `values`. Toggle one lamp or move the door, wait for motion to settle and the count to rise with `reflection_failed` false, then record the new count, `reflection_last_ns` and `reflection_profile`. Repeat for the door in both directions. A single frame can still show the prior capture. Record a failed refresh separately. The wall time includes all rooms, waits and filtering. Check the six face serials per room, the CPU encode and available GPU times, the visibility and direct counts, and the shared filter duration. Only use successful results. Whole-face GPU times include copies and final-face mip generation. They overlap other timing and cannot isolate the pyramid or shadow cost. Never count cube faces as presentations. [Room timing fields](../guide/picture.md) describe the limits. Inspect a camera cut, reflections, glass, water, foliage and fog. Repeat Room at Highest separately. Record the actual probe path and updated layers during motion. A compiled kernel or a capability flag alone gives no hardware result.

### Compare fixed steps in Crates and Driving

Use the matching [support executables](evidence.html#out-offline-b20upuro-support-builds-log). Run identical scripted input long enough to reach the last requested step. For the initial stationary capture, use `--script "wait 4"`. Collect four runs per workload and input sequence. Cover Crates defaults, Crates with `--yard` and Driving with `HEMOGLOBINE_RIGID_VAN=1`. Scripts disable the window harness. Keep `HEMOGLOBINE_SOLVER_PHASES` unset.

| In-memory restore | HEMOGLOBINE_PHYSICS_TRACE | Worker modes |
| --- | --- | --- |
| None | `{"first":59,"count":4}` | `BLOOD_THREADS=1`, then unset |
| Before step 61 | `{"first":59,"count":4,"restore_before":61}` | `BLOOD_THREADS=1`, then unset |

Require process success, the correct `physics_config` header, and four `physics ` rows in standard error with `rigid.step` equal to 59, 60, 61 and 62 in order. Compare the rigid state, ordered events, contact owners and scene data across worker settings. Then compare each restored run against its uninterrupted counterpart. A restore leaves the surrounding game, wall, cloth and controller state intact. Match `rigid.sweeps` and identify every limit. Retain the first differing step.

The four-step window is an example. For the same interval as the yard phase report, select steps 25–144 with `first=25` and `count=120`. Driving starts on foot. Record a seated driver, nonzero speed and wheel travel for a driving comparison. Capture the van leaving the ground after moving away from its spawn point. While `in_air` is true, compare `van.x`, `van.y`, `van.angle` and `van.wheel_distance` to the last grounded row. Check that the live chassis and the separate `wheel_distance` still follow the simulation. On landing, the saved fields must track the current pose again. Repeat with the relevant inputs around each impact, suspension movement, fracture or sensor transition. Require actual event data for any claimed case. Save a separate whole-project reload and run timing captures with the trace disabled.

## 3 · Capture authoring and delivery

In Starter and Level Editor, exercise ordered multi-selection, undo, refused edits, redo, save and reopen. In Starter also import, place, sculpt, paint, update effects and audio, move a solid by timeline, break and repair an external dependency, then play. Compare the same material values and surfaces in preview, reopened and exported views. Observe bad, corrected and dependent shader reloads and shutdown.

Export the saved profile from the editor and compare its signed resource manifest with a command-line build of that project. Extract it and the three showcase packages away from the checkout on a compatible clean Apple silicon Mac. Record first launch, level load, zero runtime source compilations, quit and relaunch. Retain digests and launch logs. The staged Arch and custom-shader layouts cover offline packaging only. The editor-authored project must come from the actual authoring session.

Before the window session, run the four commands of `tools/level_roundtrip.py` from [the round trip guide](../guide/world.md#prove-a-level-round-trip): `edit starter`, `edit level_editor`, `play starter --fixture` and `window starter`, each with `--out` naming one folder under `out/level-editing/`. After the terrain and the timeline are saved in the window, run `play starter` without `--fixture`. Keep the `.txt` files of that folder as evidence for E2 and E3.
