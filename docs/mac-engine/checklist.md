# Hemoglobine · Nine pillars to finish on Mac

**Working checklist · 36 work items and 9 acceptance checks.** The historical starting point is the [combined source audit](../engine-audit.md) and [offline evidence](../engine-checkpoints.md#latest-offline-verification) for `5f748aa1`. The original three-wave plan sets the feature goals. This checklist covers the Mac follow-up. Windows is out of scope. Keep the existing character and animation exclusions and public interfaces.

A checked item needs a revision and evidence. If the existing path already meets its criterion, attach the evidence and keep the implementation. A failed check reopens the affected item. Fix the defect, repeat the affected checks and stop when the nine checks pass on the same release candidate. Items vary in effort. Counting them gives no meaningful estimate of engine quality.

[Interactive checklist](checklist.html) · [Progress and evidence](README.md) · [Capture instructions](capture.md) · [Streaming budgets](memory.md)

**Targeted follow-up · 5feb39ed.** Five release builds passed after changes to ridge and rim contacts, sensor re-entry and outdoor detail reporting. S4, P1 and P2 remain open. [One Forest crossing and build evidence](changes.md)

Full offline checkpoint **3ace1438**. Eleven checks have source and offline evidence. Twenty further items need live observations, three have known coverage gaps and two are reserved for tuning. Each pillar still needs its live acceptance check. Capture first, tune performance last.

## Order of work

| Stage | Independent work that can proceed together | Exit |
|---|---|---|
| 1 · Establish the baseline | T1, S1, G1, P1, M1, E1, H1 and B1. Check L5 hardware and compiler support here. L1 can start as soon as M1 fixes the material inputs. | Save the starting captures and lock the data formats, project list, scenes and budgets. |
| 2 · Fix correctness and integration | T2–T3, S2–S4, G2–G3, P2–P4, M2–M4, L2–L4, E2–E4 and H2–H3. Follow the dependencies below. | Every changed path has a consumer and a way to observe failure. The combined Mac build passes offline checks. |
| 3 · Finish the full workflow | L5, H4, B2–B3, E5 and T4. | One candidate contains the final shaders, project resources and performance changes. |
| 4 · Accept the candidate | Use the baseline and the two final sessions below to collect the nine checks. | Each pillar has evidence at the candidate revision. Any missing evidence stays open. |

Start with **T1, S1 and G1** on the same outdoor route. These separate time spent waiting for workers, loading data and drawing hidden objects. In parallel, address **P1** because missed collisions are a known correctness issue. Start the material, shader and project inventories immediately so the editor and packaged app agree on what to load.

Assign one owner to each shared file. Integrate shared renderer, shader binding and project format changes in order. Keep an individual change small enough to review against one criterion. Run the existing offline checks in batches. Keep unit tests, protected paths, other worktrees, merging and publishing outside this work.

## Mac performance requirement

**60 FPS at full display scale.** Use the active Mac display’s full-screen Metal drawable size in pixels, including Retina scaling. Render the main scene at 100% of that size throughout the run. Keep the display at its normal macOS setting. Disable fixed resolution overrides, dynamic resolution and upscaling from a smaller scene buffer for acceptance.

### Measurement protocol

- Use the Apple M5 reference Mac, Metal and High effects. [High currently selects 87.5% render scale](../../modules/rendering/flat_renderer/quality.blood). For this measurement, set `HEMOGLOBINE_FULL_DISPLAY=1` to lock the effective scale to 1.0 after applying quality settings. Keep the window visible and frontmost. Record the display setting, drawable dimensions and minimum and maximum main scene dimensions. Count presentations independently of the reported maximum refresh rate. A mismatch invalidates the run.
- Require at least 60 distinct presented frames per second on each of Room, Forest and Mountains with adaptive scheduling. Count at least 3,600 new frames per 60-second route after a 10-second warm-up. No averaging across scenes. Keep the route, camera, seed and effects fixed. Record OS, build, worker count and frame limiter. Time cold launch separately. Start the streaming route before its first cell boundary with destination cells unloaded.
- For frame pacing, aim for 95% of frames within 16.7 ms and 99% within 33.3 ms. Count every frame on the timed route. Record CPU, GPU, presentation waits, missed presentation deadlines and the worst frame separately. Require zero frames over 33.3 ms attributable to cell loads. Highest gets a separate quality and timing record.
- For scaling, use four alternating pairs of one worker and the adaptive pool, with the same content and visibility settings. Compare the median across runs. Aim for at least 20% lower renderer CPU time on the dense Forest route, with at most 5% extra CPU time in the small control scene. Check the actual frame times too.
- Save the build ID, settings, counters, images or clips and any failure for each acceptance check. No silent reduction in resolution, features, scene content or coverage to pass a timing target. If a required capability cannot be demonstrated, label it blocked and name the dependency.

### Fixed scene settings

| Scene | Settings | What it isolates |
|---|---|---|
| Starter | Small default level | Scheduling overhead and fallback behavior |
| Room | `--bounce --reflections` | Lamps, reflections, glass and probe updates |
| Forest | `--dense --materials --waves --fog --particles --props` | Many draws, streaming and frame pacing |
| Mountains | `--trees --materials --waves --fog --props` | Terrain, foliage, water and far views |
| Hills | `HEMOGLOBINE_STREAM_CELLS=1` and `HEMOGLOBINE_STREAM_CELLS=worlds` in separate window harness sessions | Display and playable level changes during a read |
| Crates and Driving | Crates defaults and `HEMOGLOBINE_RIGID_VAN=1` in Driving | Mixed contacts, joints and suspension |

In Room, confirm the active quality after loading saved settings. The `speed` command is separate from `run`. Select real-time input with `fast` disabled. Use wall-clock time for presentations. Record whether each feature actually ran. A scene switch alone cannot demonstrate worker activity, GPU rejection, streamed content or a hardware ray query.

## 1 · Multithreading

Large views already share culling, sorting, uploads and command recording. The open question is where a frame waits in a real game.

- [ ] **T1 · Record a real baseline.** Capture Forest, Mountains, Room and a small Starter scene with one worker and adaptive scheduling. Separate cull, sort, merge, upload, encode, submit, simulation, GPU and wait time. Save per-worker activity and reference images. [Forest worker pairs · d85d110c](render-threads.md)
- [ ] **T2 · Balance work across views.** Cover main, shadow and reflection views. Split the expensive ranges seen in T1, keep transparent order stable and verify that small views can stay serial without paying for idle jobs.
- [ ] **T3 · Close upload and recording gaps.** Trace changed rows through all in-flight frame slots, worker arenas and ordered Metal submission. Resolve overlapping writes, stale rows, premature reuse and avoidable synchronization. Verify a stationary scene stops rewriting unchanged rows.
- [ ] **T4 · Tune the adaptive policy on the integrated build.** With S4, G3, P4 and final lighting active, adjust cutoffs and work distribution from the measured costs. Show which work stays serial and why. Prevent loading from starving frame work.
- [ ] **T5 · Accept scaling.** Demonstrate 60 FPS at full display scale on each required route and meet the paired CPU and pacing targets above. Attach matching scene and drawable pixel dimensions. Show concurrent work on expensive views and matching visible objects, draw order and images across worker counts. Retain traces for both large and small scenes.

## 2 · Streaming

Hills and the two outdoor scenes share the prop loader. The [Hills switch](../guide/streaming.md#switching-authored-displays-in-hills) can supersede a read within one world. Use [playable levels](../guide/streaming.md#switching-playable-levels-in-hills) to change the active collision world on a new ticket. Compare actual model bindings and mip levels during outdoor travel. Collect display, level change and retirement evidence separately. Terrain and foliage use their own pools.

- [x] **S1 · Budget the whole load.** Set and record numeric limits per route for queued requests, decoding, CPU geometry, retained mips, staging, live and retiring GPU resources and bytes copied per frame. Track peaks without counting shared allocations twice. Record driver overhead separately. [Route limits and counters · 3ace1438](memory.md)
- [ ] **S2 · Bound work under pressure.** Reserve memory before dispatch, slow admission when full and release it on every exit. Missing, oversized, cancelled or failed loads must preserve the last usable content and allow a clean retry. Keep single-worker progress possible.
- [ ] **S3 · Make replacement safe.** Follow one request through load, mip change, cancellation, level switch and GPU retirement. Only the current request may publish. Keep old data valid until its last consumer finishes. Retire associated collision or navigation data with its cell when present.
- [ ] **S4 · Exercise real outdoor content.** Use the shared loader on Forest and Mountains routes crossing multiple cells with models, terrain detail, vegetation and texture changes. Show low detail first, refine in place and unload distant cells. Supply current bounds to G2.
- [ ] **S5 · Accept bounded travel.** Traverse each route out and back three times, turn at a boundary and switch levels mid-load. Meet S1 and the hitch limit. Show no missing ground, stale cells or lost collisions. After draining, outstanding work is zero and retained allocations return to the same resident set.

## 3 · GPU culling

The current depth pyramid covers eligible model, terrain and canopy rows. Readbacks can arrive after the frame that submitted them. Compare against direct drawing.

- [ ] **G1 · Make decisions observable.** Per view, record eligible, directly drawn, rejected and indirectly drawn counts, the reason for bypass, and GPU time including pyramid construction. Save a matched run with occlusion disabled.
- [x] **G2 · Cover outdoor draws.** Use conservative bounds for models, terrain tiles and vegetation clusters. Handle large first batches, material splits, wind and detail changes. Preserve a working direct path for small batches and unsupported depth modes. [Outdoor coverage · 3ace1438](../../modules/rendering/model_renderer/outdoor_visibility.blood)
- [x] **G3 · Make uncertainty visible.** Keep uncertain objects drawn at near-plane crossings, screen edges, camera cuts, disocclusions and cell changes. Respect masked holes and transparent ordering. Check that no stale depth is reused after a view or size change. [Conservative draws · 3ace1438](../../modules/rendering/flat_renderer/visibility_coverage.blood)
- [ ] **G4 · Accept correct rejection.** Compare matched frames with culling on and off in dense Forest and Mountains. Show actual rejection per eligible class in occluded views, zero missing visible objects and lower median total GPU time on the occluded route including culling cost. Show fallback engagement in the small control.

## 4 · Physics

Procedural terrain uses center samples in addition to grid corners. Sensor sweeps split at stops and bends. Confirmed world contacts retain their times through deduplication. Check separate passes across a thin wall, near-upright spinning cylinders and ground sensors on slopes. [Compare fixed steps](../guide/movement.md#comparing-fixed-steps) in Crates and rigid Driving. Finite sampling, transitions between contacts and mixed constraints still require live evidence.

- [ ] **P1 · Close fast-motion gaps.** Cover wide bodies crossing narrow ridges with and without the configured grid, turns beyond a half rotation, separation and re-entry, and repeated impacts. Use conservative handling when the sweep limit is reached. Record every fallback and preserve the last safe pose.
- [ ] **P2 · Complete sensor behavior.** Specify which pairs produce events for bodies, moving solids, static scenery, terrain and other sensors. Preserve existing defaults and support opt-in detection for the excluded visitor classes. Check layer masks, offset sweeps, removal and handle reuse for missing or duplicate enter and exit events.
- [x] **P3 · Preserve simulation order.** Check mixed stacks, motors, joints, sleep and wake, breaks, save and restore. Compare ordered events, contact ownership and body handles across worker counts. Fix any divergence before tuning. [Physics parity across workers · 48ad9ae0](../engine-checkpoints.md#physics-parity-across-workers)
- [x] **P4 · Scale mixed workloads.** Measure pair finding, constraint grouping, solving and writeback. Distribute expensive independent work in stable order. Keep the serial path for small islands. Show lower median step time on the heavy mixed workload without changing the simulation. Speed verdict **under load, not an acceptance**. [Physics parity across workers · 48ad9ae0](../engine-checkpoints.md#physics-parity-across-workers)
- [ ] **P5 · Accept motion and stability.** Use the fast-motion cases plus Crates and rigid Driving. Include fracture, buoyancy, a pinned net, wheel suspension and mixed constraints. Across worker counts require zero missed listed impacts, duplicate events or invalid states. Compare fixed-step state and event traces, including a save and restore.

## 5 · Materials

Specular, refraction, thickness and attenuation now have import and rendering paths. Validate surface appearance and refresh behavior in every consumer.

- [x] **M1 · Freeze the material contract.** List each supported glTF input and its import, saved level, GPU, preview and packaged representation. Cover base color, metal, roughness, normals, occlusion, emission, alpha, specular color and strength, index of refraction and transmission. Specify the glass thickness and attenuation inputs. Preserve defaults for old assets. [Material matrix · 3ace1438](../guide/picture.md#from-gltf-to-a-packaged-material)
- [x] **M2 · Preserve map data.** Carry factors, channel selection, color space, UV set, wrap mode, tangents and mip chains through import and reimport. Provide clear diagnostics for unsupported layouts and missing attributes. Show that an old asset can be reimported without losing its assignments. [Decoded assignments · 3ace1438](evidence.html#out-offline-b20upuro-material-decoded-log)
- [ ] **M3 · Finish shading.** Use the optical inputs for opaque highlights and glass reflection, refraction and absorption. Check normal orientation, grazing angles, texture seams, cutouts and transparent sorting against fixed reference views. Share the result with L1 and L3.
- [ ] **M4 · Keep edits consistent.** Follow one shared material and one per-model override through preview, save, external texture edit, retry, scene refresh and export. Keep unsaved drafts and the previous working resource through a failed reload.
- [ ] **M5 · Accept material parity.** Compare the same metal, wood, masked leaves and glass under matched lighting in the preview, reopened scene and packaged app. Verify saved values and texture bindings agree. Check the legacy untextured path and an unsupported input diagnostic. [Card method and session for metal, wood and glass · 54d2ef90](materials.md)

## 6 · Lighting

Room has clusters, cascades, dynamic probe updates and reflections. Highest can use a separate Metal ray kernel for diffuse probes. Record the path actually selected.

- [ ] **L1 · Finish direct light and shadows.** With M1 agreed, show more than 100 active Room lamps. Check cluster coverage, shadow atlas allocation, moving casters, the four cascade transitions, contact shadows and temporal stability during a camera pan. [Lighting measurements · 68d249ca](lighting.md)
- [ ] **L2 · Update bounced light.** Include local lamps and moving opaque geometry in probe updates. Change a lamp and move a door. Show the indirect contribution and occlusion update in both directions without persistent leaks or stale history. [Lighting measurements · 68d249ca](lighting.md)
- [ ] **L3 · Refresh reflections correctly.** After M3, cover screen hits, off-screen probe fallback and sky fallback. Refresh after geometry, material, lamp, sky, quality and successful shader edits. Preserve the last good capture on failure. Measure the six-face refresh cost.
- [ ] **L4 · Stabilize the combined image.** Check camera cuts, motion, depth edges, glass, foliage, water and fog with temporal antialiasing and upscaling. Reset invalid history and correct visible trails, light leaks, flicker and shadow seams. [Lighting measurements · 68d249ca](lighting.md)
- [ ] **L5 · Resolve Highest ray tracing.** Establish the Metal device and Slang support first. On supported hardware implement and capture hardware ray-traced lighting with moving geometry. Keep the software path for unsupported configurations. Record the path actually used. A software capture alone leaves hardware acceptance open. [Lighting measurements · 68d249ca](lighting.md)
- [ ] **L6 · Accept lighting.** Save a moving Room sequence with the lamp count, moving door, light toggle, reflective metal, wood and glass, plus outdoor sequences in both showcases. Meet the High timing target and the visual criteria above. Attach separate Highest evidence for L5 or mark that check blocked.

## 7 · Shaders

Mac delivery uses offline Metal libraries. Development reload has a separate worker path. Startup and recovery still require live evidence.

- [x] **H1 · Inventory all required variants.** Map built-in and project shaders, includes, generated headers, entry points, quality and feature switches to exact build inputs. Cover both Slang and the existing native Metal path while leaving protected source untouched. [Engine variants · 3ace1438](evidence.html#out-offline-b20upuro-shaders-inventory-json)
- [ ] **H2 · Finish safe reload.** Move dependency reads and compilation off the interactive frame where workers are available. Bound installation work. Exercise rapid edits, added includes, errors, recovery and shutdown. Only the newest successful revision may replace the working pipeline. [Hot reload capture · 4c21a48a](changes.md)
- [x] **H3 · Bound the developer cache.** Enforce shared file and byte limits across simultaneous compilers, including reservations. Handle damaged entries and interrupted writes. Reclaim only entries the engine owns under its managed policy. Preserve unrelated and legacy files and report their footprint. [Managed cache inventory · 3ace1438](evidence.html#out-offline-b20upuro-cache-preview-log)
- [x] **H4 · Build release libraries offline.** After M3, G3 and the L5 capability decision determine the variants, package precompiled Metal libraries and load them by verified key. A blocked hardware path can leave L5 open while other variants proceed. Fail the build on missing, stale or mismatched required entries. Keep developer reload separate from release startup. [Linked libraries · 3ace1438](evidence.html#out-offline-b20upuro-shaders-log)
- [ ] **H5 · Accept both workflows.** Show a bad edit, rapid correction and dependent include change in development without a stale install or loss of the working view. Cold-start the packaged app with no developer cache or compiler. Record zero runtime shader source compilations and verify all required variants resolve. [Hot reload capture · 4c21a48a](changes.md)

## 8 · Editor

Starter and the custom Level Editor loop register level commands. Verify each loop through save, reopen and play. Other samples have no equivalent connection.

- [x] **E1 · Make project support explicit.** Inventory every in-scope level-based game, its command adapter and supported panels. Give each a shared way to register level commands. Include Starter and an existing custom loop. Record unsupported games as open until connected. [Supported commands · 3ace1438](../guide/world.md)
- [ ] **E2 · Preserve authored structure.** Round-trip multi-selection transforms, hierarchy, layers, nested prefab overrides, undo and redo. Check stable IDs and a refused edit after undo. Reopening the project must restore the same resolved objects and selection targets.
- [ ] **E3 · Make edits affect play.** Connect sculpted heights to gameplay queries and collisions. Align timeline-driven solid movement with colliders. Validate prefab, overridden, draft and dynamic targets. Identify a broken target before play and let the author repair it.
- [ ] **E4 · Complete the asset workflow.** Import and place a model, apply M4, paint terrain and foliage, edit particles, lights and sound, then change and repair an external dependency. Refresh thumbnails and previews. Keep drafts and undo history intact through errors.
- [ ] **E5 · Connect build profiles.** Use B1–B3 from the editor. Show missing dependencies beside actionable errors, preserve the last working build and expose the same profile, quality and output as the command line.
- [ ] **E6 · Accept authoring.** From an empty Starter project, build a small level using the controls above, save, close, reopen, play and export without editing text files. Repeat placement, undo, save, reopen and play in the custom loop. Keep the exported project for B4.

## 9 · Packaging

Eight Mac sample archives and two staged project packages have offline evidence. Editor export and first launch outside the development tree remain open.

- [x] **B1 · Resolve complete project contents.** Generate one dependency manifest for editor and command line. Follow project-relative paths, prefabs, shared materials, maps, level cells, sounds, custom roots and H1 variants. Reject missing inputs, ambiguous destinations and unapproved paths outside the project. [Project resources · 3ace1438](evidence.html#out-offline-b20upuro-authoring-compare-log)
- [x] **B2 · Build a self-contained Mac app.** Stage assets and H4 libraries, apply profile settings, derive the deployment floor from the shipped executable and dependencies, and check architecture, permissions and local signature. Reject unsupported formats. No checkout paths may be required at launch. [Eight extracted apps · 3ace1438](evidence.html#out-offline-b20upuro-archive-results-txt)
- [ ] **B3 · Verify repeatable output.** Build and extract Forest, Mountains, Room, Outpost, Crates, Hills, Starter and Hello. Compare editor and command-line manifests for the same profile, excluding signing and timestamp metadata. A stale shader or missing asset must fail before replacing a good archive.
- [ ] **B4 · Accept delivery.** On a clean compatible Apple silicon Mac or equivalent isolated installation, launch the extracted E6 project and packaged Room, Forest and Mountains away from the checkout. Use no source tree, developer cache, shader compiler or build tools. Load the intended level, check its resources, quit and relaunch. Save the archive digests and launch logs.

## Collect evidence in three sessions

Only Alex starts games or the editor. Reuse the same evidence across pillars. Do offline build, asset, dependency, shader, archive and protected-path checks before asking for a live session.

1. **Baseline before tuning.** Capture T1 and G1 together in the first four scenes above. Record the initial streaming and physics limits.
2. **Integrated scene acceptance.** Use the same settings and routes for T5, S5, G4, P5 and L6. Add Hills for cancellation, Crates and rigid Driving for physics, and Highest Room for the hardware path. Capture reference surfaces for M5.
3. **Authoring and delivery.** Complete E6 and the development half of H5, then use the exported app and sample archives for B4, the cold-start half of H5 and the remaining M5 comparisons.

If a check fails, repeat only the affected captures and verify that retained evidence still applies to the final build. Stop after the nine decisions are recorded. Any blocked decision prevents a claim of 100%.

## Backlog outside these checks

- Spread reflection probe faces across frames if the measured refresh cost justifies it.
- Draw terrain into early depth so hills can also hide models submitted earlier.
- Streaming memory history: the [Memory tab](../guide/streaming.md#watch-memory-in-the-editor) of the editor. Built from de224bab. Live session L1 of `/Users/alex/Documents/projects/hemoglobine/plans/10-memory-history.md` is owed.
- Add public distribution with Developer ID and notarization if external distribution becomes a goal. The packaging check here covers local Mac delivery.
