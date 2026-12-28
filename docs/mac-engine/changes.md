# Mac engine · 5feb39ed

**The next step is one user-started Forest capture.** The three changes below passed source checks and optimized builds. S4, P1 and P2 stay open until the live evidence supports closing them. No game or editor was started.

| Area | What changed | Remaining limit |
|---|---|---|
| P1 · Ground contact | A wide descending body can strike a [ridge edge](../../modules/physics/rigid_bodies/surface_contacts.blood) even while moving away from its slope. The sweep now considers the edge on both grid types. On flat ground a [rocking cylinder](../../modules/physics/rigid_bodies/ground_way.blood) also checks the opposite rim when it drops past the contact margin. | A feature between height samples can escape detection. Fast turns and repeated impacts still need observations. |
| P2 · Sensor visits | [Sensor tracking](../../modules/physics/rigid_bodies/sensors.blood) rechecks a prior visit at the new starting pose. Teleporting clear and moving back inside should give `End → Begin`. Passing through adds a final `End`. Moving away gives only `End`. Straight motion now preserves a tiny gap between parts that rounding could erase. | Turning and redirected motion still use bounded checks. Very short gaps may escape the [sensor probes](../guide/movement.md). |
| S4 · Outdoor detail | [Each cell](../../modules/app/application/level_stream.blood) records the distance used to choose its texture level. This lets a capture explain a pending change even if the camera moved while the GPU was busy. | The loader can skip intermediate levels during rapid movement or early eviction. Models, terrain and trees retain separate pools. Actual swaps and release timing need a trace. |

## One Forest crossing

Start the program manually from the repository root after restoring the archived build outputs. Use the [verified release binary](evidence.html#out-targeted-5feb39ed-sha256sums) with adaptive workers, Metal, High and full display scale. This command opens the scene. Collect the route and harness data separately.

```zsh
(
  cd "samples/forest" || exit 1
  env -u BLOOD_THREADS -u HEMOGLOBINE_GPU_OCCLUSION -u HEMOGLOBINE_PICTURE \
    HEMOGLOBINE_GRAPHICS=metal HEMOGLOBINE_HARNESS=window \
    HEMOGLOBINE_QUALITY=high HEMOGLOBINE_FULL_DISPLAY=1 \
    "../../out/targeted-5feb39ed/forest" \
    --dense --materials --waves --fog --particles --props
)
```

1. Wait for full screen. Confirm the scene and drawable have identical pixel dimensions. Choose a populated cell outside the 70 m keep radius and start recording before entry.
2. Walk slowly toward it through 60 m to inside 40 m. Pause for detail, reverse and move past 70 m. Stay until the old resources drain. Keep a visual record of the props throughout.
3. Save repeated harness `values` replies. Follow one `slot` and `ticket` in `prop_stream_cells`. Compare `distance` and `mip_demand.requested_level` with `published_mips`, `pending_mip` and `prop_stream.waiting_for_gpu`. For 512 px maps the [distance limits](../guide/streaming.md#stream-the-outdoor-routes) are 40, 47.5, 55, 62.5 and 70 m.
4. Match `prop_stream_bindings` by slot. Look for base bindings before loading, detail on the same instances while ready, then base again on eviction. Require zero missing or foreign links. Follow the old ticket in `prop_stream_retiring` until its charges clear. Keep [profile history](../harness.md#measuring-a-mac-window) around transitions and match valid visibility results to `render.visibility_serial`. Mark missing data as unobserved.

This capture checks streaming correctness. It cannot certify physics or frame rate. Performance comes last. The M5 target is at least **3,600 distinct frames displayed in 60 seconds** after ten seconds of warm-up in each of Room, Forest and Mountains at High and 100% of the full-screen Metal drawable.

## Offline evidence

[Revision](evidence.html#out-targeted-5feb39ed-revision-txt) · [Changed files](evidence.html#out-targeted-5feb39ed-files-txt) · [Results](evidence.html#out-targeted-5feb39ed-results-txt) · [Build hashes](evidence.html#out-targeted-5feb39ed-sha256sums) · [Lint findings](evidence.html#out-targeted-5feb39ed-lint-log) · [Protected paths](evidence.html#out-targeted-5feb39ed-protected-log)

The workspace and five sample checks passed. Forest, Mountains, Hills, Driving and Crates built in release mode for arm64. Three existing lint advisories remain. No unit tests, game runs, editor runs or performance measurements were made. Packaging evidence belongs to the [earlier full batch](README.md#what-passed-offline) at `3ace1438`.

[Interactive checklist](checklist.html) · [All 45 criteria](checklist.md)

## Sweep course in Crates

Starting revision `7144ee935cb8e9ffb0c8b1f5a6926a8c64a6cb8b`. Codex ran `samples/crates` for Alex with `--course --script "wait 5"` in one scripted release build without a window. Two runs at `62eeeab0` produced the same 19 report lines.

```text
Crates course pass events=0B,0E stray=0 moved_mm=500 limits=0,0,0,0
Crates course shuttle events=0B,0E,1B,1E,2B,2E,3B,3E,4B,4E,5B,5E stray=0 limits=0,0,0,0
Crates course dwell events=0B,4E stray=0 limits=0,0,0,0
Crates course gap_wide events=0B,0E,0B,0E stray=0 limits=0,0,0,0
Crates course gap_brief events=0B,0E,0B,0E stray=0 limits=0,0,0,0
Crates course turn events=0B,0E,2B,2E stray=0 limits=0,0,0,0
Crates course turn_gap events=0B,0E,0B,0E,2B,2E,2B,2E stray=0 limits=0,0,0,1
Crates course carried events=0B,0E,0B,0E stray=0 end_mm=-255 limits=0,0,0,0
Crates course teleport events=0B,2E,2B,4E stray=0 limits=0,0,0,0
Crates course ridge_wide_drop_sampled deepest_mm=5 ground_hits=3 limits=0,0,0,0
Crates course ridge_wide_lee_sampled deepest_mm=0 ground_hits=4 limits=0,0,0,0
Crates course ridge_narrow_drop_sampled deepest_mm=198 ground_hits=1 limits=0,0,0,0
Crates course ridge_narrow_lee_sampled deepest_mm=197 ground_hits=2 limits=0,0,0,0
Crates course ground_twice events=0B,0E,0B,0E stray=0 limits=0,0,0,0
Crates course ridge_wide_drop_grid deepest_mm=0 ground_hits=3 limits=0,0,0,15
Crates course ridge_wide_lee_grid deepest_mm=0 ground_hits=4 limits=0,0,0,0
Crates course ridge_narrow_drop_grid deepest_mm=0 ground_hits=4 limits=0,0,0,12
Crates course ridge_narrow_lee_grid deepest_mm=0 ground_hits=4 limits=0,0,0,0
Crates course steps=300 cases=18 complete=true
```

The ground sensor reported `Crates course ground_twice events=0B,0E stray=0 limits=0,0,0,0` before the repair of `world_reentries`.

S11 changed `RigidBodies.stop_at_world`. Before the repair the report read `Crates course ridge_wide_drop_grid deepest_mm=42 ground_hits=4 limits=0,0,0,0`. After the repair it read `Crates course ridge_wide_drop_grid deepest_mm=0 ground_hits=3 limits=0,0,0,15`.

The narrow grid drop stayed at 0 mm. Its ground hits rose from 3 to 4 and its search limit count rose from 0 to 12. The wide grid drop reached a search limit 15 times and `turn_gap` once. The last field combines five search counters.

P1 and P2 stay open: turns beyond a half rotation, repeated body impacts, layer masks, removal and reuse of a `BodyHandle` have no capture.

## Occlusion pairs

**Plan 05 stopped at S11 on 2026-12-28. Six of eight views differed from direct drawing.** Exact picture equality (D10) failed. GPU savings remain unverified. Keep the backlog item and G1 and G4 open.

The branch `plan-05-occlusion-culling` started at `4120176d`. The comparison used `70ed8628` for the instrumented baseline and `f115f3c7` for both the changed renderer and its direct reference. Direct runs set `HEMOGLOBINE_GPU_OCCLUSION=0`. The changed renderer tests smaller draws, selects up to 64 additional occluders by apparent size and tests models after the outdoor pass. The minimum remains one eligible row. No timing-based adjustment or L2 session took place.

### Scripted evidence

All 52 L1 runs completed on an Apple M5 with macOS 27.2.1, Metal, High, a 2560 × 1664 picture at scale 2 and a 2240 × 1456 scene. All offline checks passed (D1–D7, D15–D16). Room and both outdoor scenes rejected models (D8–D9). Ordered shadow reasons and counts matched in every view (D11). D12–D14 remain unjudged because all GPU times were measured under load.

Trial 0 camera counts and largest absolute RGB channel differences on a 0–255 scale follow. The control compares two direct captures.

| Scene and view | Rejected before | Rejected after | Direct vs after | Before vs after | Direct controls |
|---|---:|---:|---:|---:|---|
| Starter start | 0 | 0 | 0 | 0 | Unneeded |
| Room start | 0 | 102 | 0 | 0 | Unneeded |
| Room walk | 0 | 71 | 1 | 1 | Equal |
| Forest start | 1 | 1,269 | 10 | 3 | Different |
| Forest walk | 0 | 1,012 | 12 | 3 | Equal |
| Mountains start | 0 | 0 | 2 | 0 | Equal |
| Mountains ridge | 0 | 0 | 2 | 0 | Equal |
| Mountains wide | 0 | 3 | 1 | 1 | Equal |

Mountains start and ridge matched the old build byte for byte across all trials. Neither had eligible camera rows. Room walk matched direct drawing in two of four trials. Forest showed the largest differences from direct drawing in both builds. These results do not establish a missing model. Check repeatability in Room, isolate terrain and canopy drawing in Mountains, then compare Forest surface buffers before post-processing and inspect equal-depth draw order. Keep the exact image check intact.

### Full-screen spot check and character decision

The short full-screen check used a 3420 × 2148 scene and drawable. Room rejected 107 of 268 rows and Forest rejected 1,181–1,201 of 3,822. The first Mountains pair submitted different row counts. A zoom-only repeat matched camera position, direction and field of view and rejected 2–3 of 214 rows. Direct runs rejected zero. The brief histories lack an independent presentation trace, and one later Room lamp-shadow sample lacked a corresponding direct frame. All windows closed.

Skinned figures submitted as model instances participate in culling. The separate character renderer still draws directly. Alex's follow-up decision is to keep AI, movement, weapons, collisions and gameplay animation running behind cover. A game may opt decorative characters into skipping cosmetic updates only when no gameplay, shadow or other view depends on them. Restore the correct pose before reappearance. A future character draw path needs conservative current-frame bounds and indirect camera draws in the protected character renderer and shader. Neither file changed here.

### Resuming the comparison

The local worktree holds the full command record in `out/occlusion/report.md`, the window investigation in `out/occlusion/follow-up.md`, the profiles in `out/occlusion/window/` and the L1 pictures, metadata and table in `out/occlusion/L1/`. These are ignored build outputs. Preserve the original `before/` and `after/` binaries and the L1 directory. The [capture tool](../../tools/occlusion_pairs.py) expects a fresh destination for each new session.

At handoff, `main` was at `7144ee93`, which removed Starter. Reproduce the 52-run schedule on the recorded branch revisions. Before running against a newer sample set, choose a replacement small-scene control and establish a new baseline. Keep the old results separate. Resolve D10 before drawing performance conclusions. Set `OCCLUSION_UNDER_LOAD=1` on shared machines. Use an idle machine for timing decisions.

To read the completed session again from the plan worktree, run the following command. It rewrites the generated table and returns exit status 1 for this capture.

```zsh
python3 -I tools/occlusion_pairs.py report out/occlusion/L1
```

## Hot reload capture · 4c21a48a

In live session L1, action 6 ran `python3 -I tools/hot_reload_check.py run --out out/hot-reload-21/run` on a project from `templates/new_game` with the former Starter coin layout staged for the capture, with all waits measured under load.

```text
4c21a48a
PASS R01 Rejected Slang, scene intact R=0 ERROR skylight.slang #2 wait=4.291
PASS R02 Corrected Slang R=1 wait=3.685
PASS R03 Repeated Slang R=1 wait=3.186
PASS R04 Rapid bad and good Slang, then identical bytes R=2 R=2 wait=7.470
PASS R05 New include, then changed include R=3 R=4 wait=7.526
PASS R06 Shared include in clouds and atmosphere tables, then identical bytes R=10 R=10 wait=7.930
PASS R07 Rejected Metal, scene intact R=10 ERROR character_renderer.metal #11 wait=3.156
PASS R08 Corrected Metal R=11 wait=3.758
PASS R09 Restored shaders, then identical bytes R=18 R=18 wait=7.414
PASS R10 Delete Coin 8 without saving LV=(8, True, True) wait=0.034
PASS R11 Invalid kind F=0 NOTE=kinds.json SC=unchanged LV=(8, True, True) wait=0.597
PASS R12 Corrected kind and restored color F=1 LV=(8, True, True) F=2 LV=(8, True, True) wait=1.149
PASS R13 Invalid number F=2 NOTE=numbers.json SC=unchanged LV=(8, True, True) wait=0.675
PASS R14 Corrected number and restored speed F=3 LV=(8, True, True) F=4 LV=(8, True, True) wait=1.157
PASS R15 Truncated model F=4 NOTE=barrel_03_2k.body SC=unchanged LV=(8, True, True) wait=0.672
PASS R16 Restored model F=5 LV=(8, True, True) wait=0.221
PASS R17 Truncated texture F=5 NOTE=barrel_03_diff_2k_e6cd11f1.dds SC=unchanged LV=(8, True, True) wait=0.657
PASS R18 Restored texture F=6 LV=(8, True, True) wait=0.573
PASS R19 Conflicting level edit LV=(8, True, True) wait=0.697
PASS R20 Restore level, undo delete LV=(8, True, True) after=(9, False, False) wait=0.899
PASS R21 Invalid level without a draft F=8 NOTE=level.json SC=unchanged wait=0.905
PASS R22 Corrected level F=9 X=-4.0 wait=0.652
PASS R23 Restored level F=10 X=-4.243 wait=0.786
PASS R24 Panel drafts after shaders and data wait=0.000
PASS R25 Material notice and unchanged fields wait=1.047
PASS R26 Material restored, notice cleared, fields unchanged wait=1.013
SKIP R27 no word of the person for assets/animation
SKIP R28 no word of the person for assets/animation
SKIP R29 no word of the person for assets/animation
PASS R30 Normal shutdown during shader edits wait=8.016
PASS R31 Restored all files wait=0.041
RESULT pass=28 fail=0 skip=3
```

Q1 — Yes (answered by Codex). In the recorded pictures the ball, coins and ground stayed visible, shadows moved, and I saw no black or frozen frame. Coin 8 disappeared with the deliberate deletion and returned on undo.

