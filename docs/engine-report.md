# Hemoglobine engine update

For the Mac follow-up, see the [current report](mac-engine/README.md), [45-task checklist](mac-engine/checklist.html) and [offline evidence](mac-engine/evidence.html). The earlier results below cover `5f748aa1`.

Large scenes can use more CPU cores. When files change or the camera moves, the editor and level loader discard outdated results before they reach the scene.

## What changed and why

- **Rendering** — Large camera views split culling and sorting across workers. Each job gets its own upload space. The renderer copies neighboring changed rows together. Small jobs can stay on one thread.
- **Visibility & reflections** — Masked and multi-material draws can share a GPU visibility list while preserving draw order. Room refreshes reflections after lighting or doors settle and leaves the moving player out of the snapshot.
- **Streaming** — Hills limits retained texture data and per-frame uploads. Each request has its own reply channel, so an obsolete load cannot replace a newer cell.
- **Editor & reloads** — Material previews track external edits. Asset rescans retire outdated thumbnails. Failed reloads keep the working scene and watch for repairs. The editor preserves drafts and warns about stale timeline targets in saved rules projects.
- **Physics** — Offset sensors check crossings even at low body speeds. On configured grids, fast bodies also sweep terrain triangles to catch ridges between footprint samples.
- **Desktop builds** — Windows scales custom cursors with the display and falls back to system cursors if needed. Mac profiles check staged shader sources before signing, so a mismatched override can be caught before launch.

## Measured offline

| Workload | One worker | Adaptive pool | Speedup |
|---|---:|---:|---:|
| 65,536 Metal point draws | 11.13 ms | 3.12 ms | 3.57× |
| 2,048 powered rollers | 19.07 ms | 12.81 ms | 1.49× |

Apple M5 medians from four alternating pairs per size. Outputs matched byte for byte at each size. The pool was slightly slower at 256 and 1,024 draws. These measurements cover recording and solver work only.

All 67 offline operations passed. All 16 development archives were extracted and checked. Animation and character paths stayed unchanged. No games, editors or unit tests ran. Scene quality, frame pacing, live editing and Windows device behavior remain unverified.

Room still captures six faces per probe synchronously. Large terrain sweeps can fall back to sampling. The compiler limits new shader-cache writes. Old files still need manual cleanup.

## Backlog

These ideas are outside this delivery.

- **Spread reflection capture across frames** — Reduce the chance of a pause when lighting changes.
- **Include terrain in the early depth pass** — Let hills hide more objects before they are drawn.
- **Show streaming memory over time** — Make transient decode and GPU retirement costs easier to diagnose.

[Scope and limitations](engine-audit.md) · [Verification record](engine-checkpoints.md#latest-offline-verification)
