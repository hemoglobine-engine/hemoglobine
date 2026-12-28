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

## Occlusion pairs

Codex runs the capture in the plan 05 worktree. Set `OCCLUSION_UNDER_LOAD=1` on a shared machine to record GPU times without judging performance.

```zsh
python3 -I tools/occlusion_pairs.py capture out/occlusion/L1
```

Results follow after the session.
