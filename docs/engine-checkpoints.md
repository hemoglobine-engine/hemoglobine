# Engine checkpoints

Run `tools/check_offline.py dd4ca6c3 --windows-sdk "$HOME/.local/share/hemoglobine/windows-sdk"` on a clean checkout on the Mac. Keep `lld-link`, `slangc`, `spirv-val` and `spirv-dis` on the path. The Metal checks also use `xcrun metal`. The report in `out/offline-*/results.txt` identifies both commits and the separate logs. Add `--check-only` to skip native links for apps and samples other than the asset and shader tools. For a smaller build, repeat `--native-program` with the entries you want, for example `--native-program room.main --native-program forest.main`. This still type checks every app and sample. A full run builds each program in turn by default. Use `--link-jobs 3` for up to three simultaneous native builds, or choose a smaller number when other projects are compiling. Add `--windows-program outpost.main --windows-program game_editor.main` to cross-link both alongside the AI sample.

## Latest offline verification

The [scope review](engine-audit.md) traces the changes through `5f748aa1`. All **67 offline operations** passed on this clean revision. The [earlier review](#combined-branch-review) records the command and its baseline. The latest results are in `out/offline-t87peh6u/results.txt` and `complete.txt`. The local report in `out/verified-5f748aa1/index.html` links the logs, archives and scope. No links needed a retry.

An earlier batch at `bf9fbbfc` was stopped after shader validation. Review found a projection outside the viewport could reach unsigned conversion with a negative value. The new shader clamps those coordinates before choosing a mip. The next full batch at `f9232cb2` passed 67 checks in `out/offline-vl7magg1`. That build included per-slot detail changes, smaller cancellable loading batches and terrain triangle sweeps. Further changes added shader-cache limits, Windows cursor handling and indirect commands for multiple surfaces. During the focused compile, Blood rejected methods on borrowed model entries. Private helpers replaced the two methods. The latest batch repeated the complete verification. Earlier passes are excluded from the count above.

| Check | What ran |
|---|---|
| Source | Blood checked the package and program entries. Lint against `dd4ca6c3` produced 247 advisories. The module checker covered 166 modules and skipped seven animal clip sets with missing source records. Whitespace and all protected paths were checked independently against `fa7ddbbd`. |
| Links | All 32 sample and four app entries linked for macOS, including the scene checker. A separate development build of the point recorder exposed the engine audio symbols. Ten AMD64 Windows console programs linked, including the game editor and all eight packaged samples. Each imports VCRUNTIME140.dll. |
| Graphics | 26 Metal libraries, 135 shader entries for each target, 133 Vulkan rewrites, 68 stage pairs and three depth-only pipelines passed. The two Vulkan header comparisons covered 1,007 and 1,012 places. The generated Metal code and both SPIR-V forms show floating-point clipping before cell conversion. Three histogram warnings remain. |
| Assets | The inspectors read 33 models, 25 textures and ten recordings. All five level saves were stable. None contained prefab overrides. The wall import matched the shipped six-cell, nine-bond file byte for byte. A separate crate conversion produced 864 vertices, 11 levels of detail and ten texture mips. |
| Packages | The same eight sample pairs listed [below](#package-evidence) used the supplied compiled shaders. Mac profiles verified the checkout and the installed sources before signing. All 16 ZIPs were extracted, compared to their staging directories and verified by checksum. Windows PE contents and Mac UUIDs matched the linked programs. Deployment targets, signatures, assets and shader inventories were inspected. |

### Latest worker measurements

The standalone release tools ran on an Apple M5. Each size used four alternating pairs. Figures are medians of per-run medians and 95th percentiles in milliseconds. Each set of eight outputs matched byte for byte. This was a shared machine. The point pass now reads its batch origin from the worker upload arena, so its workload differs from the previous checkpoint.

**Metal point draws**

| Draws | Pool width | Active threads | One ms | Default ms | One p95 ms | Default p95 ms | One / default | Output |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 16 | 10 | 1 | 0.0386 | 0.0379 | 0.0703 | 0.0521 | 1.02 | identical |
| 256 | 10 | 1 | 0.0783 | 0.0821 | 0.1004 | 0.1262 | 0.95 | identical |
| 1024 | 10 | 1 | 0.2212 | 0.2330 | 0.3197 | 0.4731 | 0.95 | identical |
| 4096 | 10 | 4 | 0.7427 | 0.3729 | 0.7971 | 0.7059 | 1.99 | identical |
| 16384 | 10 | 4.5 | 2.8278 | 1.1608 | 2.9327 | 1.5153 | 2.44 | identical |
| 65536 | 10 | 5 | 11.1253 | 3.1173 | 12.1761 | 3.8759 | 3.57 | identical |

**Powered rollers**

| Rollers | Pool width | Contact / joint chunks | One ms | Default ms | One p95 ms | Default p95 ms | One / default | Output |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 96 | 10 | 0 / 0 | 0.8935 | 0.8957 | 0.9348 | 0.9683 | 1.00 | identical |
| 384 | 10 | 0 / 0 | 3.6104 | 3.6283 | 3.7863 | 3.9440 | 1.00 | identical |
| 512 | 10 | 160 / 120 | 4.8240 | 3.7805 | 5.0248 | 4.9922 | 1.28 | identical |
| 2048 | 10 | 160 / 120 | 19.0742 | 12.8106 | 21.7848 | 14.9305 | 1.49 | identical |

At 65,536 draws, median recording took 11.1253 ms on one thread and 3.1173 ms with the pool. At 2,048 rollers, median step time was 19.0742 ms on one thread and 12.8106 ms with the pool. At 256 and 1,024 draws the adaptive run used one active thread and took slightly longer. The 96 and 384 roller runs offered no parallel constraint chunks. The point pass checks coverage and recording overhead without scene culling, presentation or a timed GPU wait. Roller comparisons cover final states of independent bodies. They omit mixed joint chains, intermediate events and fracture order. Active threads and offered chunks do not establish simultaneous core use. The absolute roller times were higher than in the earlier run on this shared machine. The paired results show a benefit at larger sizes within this batch. They cannot establish a speedup over a previous build.

No game, sample, editor or unit test ran. The six [acceptance questions](engine-audit.md#what-still-needs-direct-observation) remain open, including Windows device behavior and full-scene performance. All images in the report are historical.

## Combined branch review

[The scope review](engine-audit.md) traces 79 plan items, the 13 known faults from the handoff and all four duplicate groups. Six acceptance questions remain open. In particular, a link or data inspection cannot establish image quality, stable frame times, live editor behavior or Windows device support. Earlier measurements appear separately below.

### Revision and coverage

The fresh batch at `2a7a19a8` used Blood 0.0.22 on Apple silicon. It passed **67 operations** at one clean revision. The batch directory is `out/offline-d90imxlr`. The log records every operation. The checker writes `complete.txt` only when the selected checks pass and the checkout stays fixed. No retries were needed for this run. The local report at `out/verified-2a7a19a8/index.html` also links to older checkpoint captures. The generated files under `out/` stay on the build machine.

| Evidence | Result and limits |
|---|---|
| Source | Package and entry points checked. Lint against `dd4ca6c3` passed with 247 advisories. The module checker counted 166 modules and skipped seven existing animal clip sets lacking source records. A separate whitespace and protected-path comparison against `fa7ddbbd` passed. |
| macOS | All 32 sample and four app entries linked, including the scene checker. The development link of `profile_recording.main` supplied the audio callback symbols through the engine package. |
| Windows x64 | AI Planning, Hello, Outpost, Game Editor, Mountains, Hills, Room, Forest, Crates and Starter cross-linked. All ten PE files report AMD64, the Windows console subsystem and a VCRUNTIME140.dll import. The shared live editor preview requires macOS. |
| Graphics | Vulkan header comparisons passed at 1,007 and 1,012 places. The shader run checked 26 Metal libraries, 135 paired entries, 133 rewritten Vulkan modules, 68 stage pairs and three depth-only pipelines. Three generated histogram warnings concern unused atomic results. No exposure E41035 appeared. |
| Levels and data | Five levels had zero reported faults and stable consecutive saves. All five lack prefab overrides. The inspectors read 33 models, 25 textures and ten recordings. Room retained 2,378,840 bytes of CPU arrays for 105,656 opaque probe triangles. Reimporting the Crates wall reproduced six cells and nine bonds byte for byte. |
| Additional glTF import | Room's crate GLB has UVs, a color texture and no tangents. An isolated offline conversion produced 864 tangent frames, one UV set, 11 detail levels and a texture with ten mips. The current inspector decoded the result. The shipped older crate asset was left in place. No wholly mapless GLB was available in these samples. |

The combined check used the following arguments with the toolchain on the path.

```sh
tools/check_offline.py dd4ca6c3 --link-jobs 3 \
  --windows-sdk "$HOME/.local/share/hemoglobine/windows-sdk" \
  --windows-program hello.main --windows-program outpost.main \
  --windows-program game_editor.main --windows-program mountains.main \
  --windows-program hills.main --windows-program room.main \
  --windows-program forest.main --windows-program crates.main \
  --windows-program starter.main
```

### Failed attempts and fixes

At `a4ea7a3c` lint flagged a clone inside the palette update loop. `bc3b6d1b` removed the clone. During the next build, two working copies of Blood sources under the ignored output directory were picked up by the compiler. Twelve native links failed with duplicate definitions. Those files were moved out of discovery. Neither attempt counts toward the combined result.

The review also found a mismatch between a macOS 14.0 manifest and binaries targeting 15.0, a terrain texture upload assertion on hardware without BC7, and the loss of useful tangent data on an imported model without a normal map. The current packer reads the minimum version of a thin Blood executable. The terrain loader reports missing device support before upload. Import and editor review now check sampler limits, texture decoding and shared material assignments.

### Package evidence

Eight High profiles produced 16 local development archives at the same revision. Forest, Mountains, Room, Outpost, Crates, Hills, Starter and Hello each have a macOS arm64 app and a Windows x64 folder. Packaging supplied the checked shader directory explicitly. No game ran to generate shaders. The Mac profiles carry generated Metal source plus SPIR-V. Windows carries SPIR-V. Runtime library compilation on Metal and binding rewrites on Vulkan remain.

The package pass compared executable UUIDs for Mac and exact binary contents for Windows, checked the Mac signatures and deployment metadata, inspected PE imports and compared the assets across platforms. It extracted every ZIP, compared it to the staged tree, verified the source files and shader inventory, and checked the ZIP hashes. All eight Mac apps declare macOS 15.0. They are ad hoc signed. Windows requires the x64 Visual C++ runtime and a Vulkan 1.3 driver with the requested features. Imported block-compressed textures require BC support.

### Worker measurements at 2a7a19a8

These release tools ran separately on a ten-core Apple M5. Each load alternated order across four paired runs. Columns show the median of each run’s median or 95th percentile in milliseconds. Ratios above 1 favor the default pool. The machine was shared. Each of the eight outputs at a given size matched byte for byte. Recording checks also confirmed the expected covered pixels.

**Metal point draws**

| Draws | Pool width | Active threads | One ms | Default ms | One p95 ms | Default p95 ms | One / default | Output |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 16 | 10 | 1 | 0.0370 | 0.0343 | 0.0636 | 0.0532 | 1.08 | identical |
| 256 | 10 | 1 | 0.0717 | 0.0719 | 0.0930 | 0.0971 | 1.00 | identical |
| 1024 | 10 | 1 | 0.1974 | 0.2081 | 0.2195 | 0.2370 | 0.95 | identical |
| 4096 | 10 | 5 | 0.7581 | 0.3175 | 0.8151 | 0.5317 | 2.39 | identical |
| 16384 | 10 | 6.75 | 1.5622 | 0.7320 | 2.2538 | 0.9003 | 2.13 | identical |
| 65536 | 10 | 9 | 5.2970 | 1.3557 | 5.8253 | 1.7579 | 3.91 | identical |

**World-hinged rollers**

| Rollers | Pool width | Contact / joint chunks | One ms | Default ms | One p95 ms | Default p95 ms | One / default | Output |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 96 | 10 | 0 / 0 | 0.6120 | 0.6167 | 0.7237 | 0.7441 | 0.99 | identical |
| 384 | 10 | 0 / 0 | 2.6399 | 2.4764 | 3.0632 | 2.7417 | 1.07 | identical |
| 512 | 10 | 160 / 120 | 3.5984 | 3.1984 | 4.4835 | 4.1718 | 1.13 | identical |
| 2048 | 10 | 160 / 120 | 11.4404 | 9.8261 | 12.9066 | 12.1527 | 1.16 | identical |

Metal recording covers planning, encoding and joining workers. It excludes GPU completion and presentation. The activity column counts threads that handled recording jobs. The solver measures a full step and reports chunks offered on the last step. Neither activity figure measures simultaneous core utilization. The state comparison concerns these independent rollers only.

The larger recording workloads first spread across several threads at 4,096 draws in this run. At 65,536 draws the median dropped from 5.30 to 1.36 ms. At 1,024 draws the adaptive run kept one active recorder and took slightly longer. At 2,048 rollers the step dropped from 11.44 to 9.83 ms. The two smaller physics workloads offered no constraint chunks. These measurements leave full-scene frame times open.

## First checkpoint

Commit `e1e8851c` passed 48 steps with Blood 0.0.22. The full run linked 32 samples and four apps on macOS, including the scene checker. Both levels checked by that tool had zero reported faults. The room reader decoded 26 models and seven textures. The Windows cross-build linked `ai_planning.main`.

The shader packer compiled 19 Metal libraries and validated 88 Slang entries for both targets. The two sets of Vulkan headers agreed at 1,006 and 1,011 checks. The module table had 163 entries. The earlier run at `feaca843` exposed a Windows callback in macOS builds, a recursive generic prefab type that could not link and two unreported cache failures. Those problems were corrected before the full rerun.

## Second checkpoint

Commit `618b2371` passed all 13 steps of the shorter run. Its tree is the same as the integration at `90ccdaf5`. This includes type checks for every app and sample, the module table with 164 entries, both asset readers, the Windows AI link, 23 Metal libraries and 123 dual-target shader entries.

Commit `b74cab49` passed all 48 steps, including the same 36 native builds. The shader check grew to 24 Metal libraries and 129 dual-target entries. The scene checker reported two levels and zero faults.

## Third checkpoint

On `4ec620f2` the expanded check found a missing kind definition for the Hills scene and absent include paths for the Windows editor. The first repair exposed a second problem in the scene checker. Its penetration threshold missed contact between zero-thickness triangles. The repaired checker clips the footprint before measuring the height difference. The Windows check now passes both the MSVC and Clang include paths to the compiler.

The packer compares Metal and SPIR-V entry points, stages and binding slots and checks the Vulkan binaries again after the engine rewrites them. Metal's UI and decal variants read the framebuffer directly. Vulkan uses their blend variants instead. The slot comparison does not verify the resources set by a command encoder.

Commit `0af00741` passed all 54 steps. This run included the three Windows x64 executables, all 36 native links, 166 modules, 26 Metal libraries, 135 paired shader entries and 133 rewritten Vulkan modules. The asset tools checked five levels with zero faults, decoded 32 models and 25 textures across four samples, and read ten recordings.

With the packers at `bea07cdd`, the same Outpost executables and shader pack produced arm64 macOS and x64 Windows packages at High quality. The Mac property list and ad hoc signature passed validation. The assets, fonts, shader sources and quality files agreed across platforms. The compiled files matched the input pack, including all 135 SPIR-V files copied into the Windows folder. Windows still needs the Microsoft Visual C++ x64 Redistributable.

## Integration review

The extended offline run on `370075df` passed 54 steps, including all 36 native programs. Subsequent source review found the model and launcher issues below. The next run on `72f0d734` passed 58 of 59 steps. Its six Windows x64 builds were AI Planning, Outpost, Game Editor, Hello, Mountains and Hills. The editor's shared live preview still needs macOS.

The native Room link failed during Blood's ownership checks. A borrowed stream remained live while the wall trace mutated its sound path. Room was the only sample to instantiate this generic call. Commit `deaf2a72` copies the two inputs before updating the path. Room then linked and the affected audio file had zero lint findings. The original batch remains recorded as a failure.

The follow-up at `deaf2a72` passed all 27 selected steps. It checked every app and sample, rebuilt the inspectors and shader pack and linked Room, Outpost, Hello, Tactics, Short Story, Country Roads, Game Editor and Agent Server on macOS. The scene checker again reported five levels and zero faults. The additional Hello barrel brings the total to 33 model reads and 25 textures. Lint returned success with 247 advisories.

At `a542f5b9` the Mac compiler launcher also checks the deadline after its pipes close. A fresh developer cache produced the same 270 compiled files and 133 rewritten Vulkan modules byte for byte as the follow-up pack. This exercised successful compiler exits. No timeout or forced termination was triggered.

The level inspector uses the engine's loader and writer twice in a new folder. The five shipped levels produced stable consecutive saves. They contain no prefab overrides. An isolated, hand-authored variant of the Level Editor sample added nested prefabs, three parent links, two layers and a position and data override. The two saves remained identical, including resolved placements and IDs. Interactive editing and changes to the prefab files themselves still need observation.

The shader checker at `96796ef1` compared 135 Metal and SPIR-V entries by stage, class and binding. It checked all 133 rewritten Vulkan modules, 68 vertex and fragment combinations and three depth-only pipelines. It checks varying locations and types on the declared engine pipelines. It cannot prove live encoder state or cover arbitrary custom shader combinations.

### Package checks

The first local High profile packages used executables from `72f0d734`, except for Room at `deaf2a72`. The complete set was repacked from `0e7b6c3a` after integrating the development shader worker. Each Mac app contained 270 compiled shader files and each Windows package contained 135. The Windows executable headers and imports were inspected with `llvm-readobj`. The Mac packages passed arm64, property-list and ad hoc signature checks. Each ZIP was extracted and compared with the original package, and signatures were verified again on the extracted Mac apps.

| Sample | macOS arm64 | Windows x64 | Source files matched per package |
|---|---|---|---:|
| Hello | Yes | Yes | 85 |
| Outpost | Yes | Yes | 98 |
| Hills | Yes | Yes | 96 |
| Mountains | Yes | Yes | 104 |
| Forest | Yes | — | 97 |
| Room | Yes | — | 129 |

The source counts include required assets, shared fonts and shader sources. Mac and Windows resources matched outside the different compiled shader folders. Separate Mac builds of Tactics, Country Roads and Short Story confirmed that their shared model files, road network and dialogue data made it into their packages. These checks establish file contents, architecture and packaging. They do not establish runtime startup or audio, input and graphics behavior.

### Previous source checks

Commit `0e7b6c3a` passed all 25 selected checks. This included the package and all app and sample entry points, lint, scene and asset inspections, the level round trips and both shader targets. It linked Room, Hello and Outpost on macOS and AI Planning, Hello and Outpost for Windows x64. The same revision also linked Forest, Hills and Mountains for macOS and Hills and Mountains for Windows. An initial simultaneous Windows build of Hills lost ownership of its compiler inputs. Retrying it separately succeeded.

At that checkpoint, only live Room development sessions opted into the background Slang worker. Its startup, replacement of failed or superseded edits, and shutdown have source and compiler checks only. The point benchmark is separate from live shader reload. The [development guide](roadmap.md#the-compiler) describes the fallback and costs that remain on the frame thread.

## What the build missed

Source review found two problems in the third checkpoint that the compiler and file comparisons could not catch.

- The model packer released the CPU arrays before Room could build diffuse probes. The revised loader keeps first-level geometry for selected groups. The offline inspector now packs the models before extracting opaque triangles. On the distinct Room meshes it extracted 105,656 triangles and counted 2,378,840 bytes of retained CPU array data. This excludes allocator overhead, repeated scene instances and the GPU tree.
- The Windows launcher used a POSIX parent-path helper for a native executable path. That could send the game to the root of the drive for its assets. It now derives `Resources` with Windows path rules. Earlier packed executables need a rebuild for this fix.

## Limits of these results

The checks do not start games, open the editor, measure frame speed or exercise Windows hardware. The point benchmark compares its own output. There is no comparison of game frames, input or sound. The Metal compiler reports unused atomic return values in generated histogram code. Seven existing animal clip sets lack source records and are skipped by the module tool. The checks include a separate comparison of the protected paths. No unit tests run.

## Additional checks

The current reader inspects the models in Hello, Room, Forest, Mountains and Outpost, plus the ten reduced PCM files and their source notes. It reads local data without opening an audio device. The compiler and shader tools run from the clean checkout named in the report.

### Analysing measured frames

`python3 -I tools/profile_pairs.py FOLDER` reads paired profiler text files. The table includes frame-time ratios and the slowest GPU row per sample. New profiles also give the wall time for `Graph.record` under `Recording elapsed`. This includes planning, recording and joining workers for all calls in one frame. It overlaps other CPU rows. The allocation column sums the worker job counts. The width in the text report is the maximum pool width observed during that reporting interval. Worker rows identify threads, so a replacement thread may add a row without increasing concurrency. Older captures have only per-worker measurements, which run concurrently and cannot be added to recover that time. A ratio above one means the default run took less time. The ratio includes the GPU and any differences between the runs. A worker row rounded to zero cannot establish that the worker was idle.

`tools/checkpoint.sh` starts games even though they have no visible window. Its separate `--showcase` option adds the Room, Forest and Mountains options from the README to both worker runs and writes `timings.md`. Pick a fresh checkpoint name. The default run clears any inherited `BLOOD_THREADS` value and the other sets it to one. Both take the same shot before measuring. Check `capture.txt` and use matched options, view size, quality and hardware for comparisons. The offline checker never invokes that script.

On macOS the optional Vulkan capture uses `HEMOGLOBINE_GRAPHICS=vulkan HEMOGLOBINE_GRAPHICS_DEBUG=1 tools/checkpoint.sh NAME hello`. This launches Hello twice. Both logs must confirm the validation layer and debug messenger are active. Either a warning or an error fails the capture. Older revisions without that confirmation cannot pass this check. The offline shader inspection does not exercise a Vulkan driver.

For a heavier capture, `tools/checkpoint.sh NAME --stress` starts Crates with `--yard` and Forest with `--dense`. With explicit sample names it only applies these flags to those two samples. Combine with `--showcase` to add the outdoor effects. Both runs must confirm the requested workload in their logs, so an older build that silently ignores an option cannot supply a passing baseline.

- Crates adds four conveyors with 576 independently driven rollers and 12 cargo crates. Each script log includes the solver batches and chunks offered on the first and last step. These counts describe submitted work. Measuring simultaneous execution requires a trace.
- Forest adds 16,384 small stones in 4,096 patches and four larger outcrops. The stones alone occupy 256 instance blocks. Visibility and use of indirect draws depend on the camera. Inspect the separate default and one-worker images before interpreting the times.

## CPU solver profile

Run `python3 -I tools/profile_workers.py solver` to build a release version of the standalone CPU workload. The script runs four pairs each at 96, 512 and 2,048 powered rollers. For a shorter run, pass `--trials 2 96 512`. There is no window, renderer, device audio or game loop.

Each invocation sets up independent hinges over flat ground and makes 24 warm-up steps. It times the next 120 fixed steps at 60 Hz, then writes the final state outside the timed interval. Each pair uses one worker and the default task pool in alternating order. The comparisons in `out/solver-*/results.md` cover the entire physics step, including collision detection. `captures.txt` includes the 95th percentile and the last step’s dispatch counts. The JSON files cover saved state. Equal files in these runs do not prove deterministic behaviour for other inputs or machines.

## Physics parity across workers

Alex runs `python3 -I tools/physics_parity.py capture FOLDER` on a Mac. `FOLDER` holds release builds of Crates and Driving. The command starts both without a window. It runs the scripted Crates yard four times each with one worker and with the default pool, in alternating order. It then records fixed steps of six scenarios with `BLOOD_THREADS=1`, `BLOOD_THREADS=2` and the default pool, each without a restore, with a restore in memory and with a restore through the JSON text. `python3 -I tools/physics_parity.py report FOLDER` starts nothing. It reads the phase report of steps 25 to 144 and compares the rows byte for byte. `FOLDER/results.md` holds the tables and the first difference of every failed comparison. Add `--baseline FOLDER` to compare the one-worker rows with an earlier capture.

The report also compares `rigid.checksum`, one number for all bodies. D8 requires the same number with one, two and the default number of workers, and D9 the same number after each restore. `FOLDER/checksums.tsv` lists the number of each step with one column for each run. D10 takes three runs of Crates over 10,000 fixed steps: two that are alike, and one with a body 100 m away that is removed at the end. All three must give the same number. `capture --jobs N` runs N captures at once after the timing pairs, which stay alone.

On Apple M5 with the default pool of 10 workers, all three runs reached step 10,000 with 44 bodies. The measurement used the same Crates executable throughout, built with `blood build crates.main --offline` at `a2fcd2e4fdbc81e8959af45782490708b9c80be9`. Its SHA-256 was `92f127808d49d0b96ccfad9ae09e8278f5fbfa73cdad38b59d95c8af2b12f14c`.

| Crates at step 10,000 | First run | Second run | Distant body removed |
|---|---:|---:|---:|
| Physics checksum | 14555798046549328471 | 14555798046549328471 | 14555798046549328471 |

Measured on `Apple M5` with a working tree based on `48ad9ae0`. Pool width 10. Both workloads were measured under load. The speed verdict for both is **under load, not an acceptance**.

| Workload | One ms | Default ms | One / default | Rows across workers | Rows after a restore |
|---|---:|---:|---:|---|---|
| Crates `--yard`, steps 25 to 144 | 2.8663 | 2.8608 | 1.00 | identical | identical |
| 2,048 rollers, `tools/profile_workers.py solver` | 10.8376 | 7.6200 | 1.42 | identical | not compared |

The six scenarios are Crates and Crates `--yard` at rest, rigid Driving at rest, three blasts beside the wall in Crates and in the yard, and a drive in the rigid van. Driving has fewer than 512 bodies, so its solver stays on the serial path with every worker count. Equal rows do not prove equal results for other inputs or machines. A save that passes through a file on disk is not compared.

## Metal command recording profile

Run `python3 -I tools/profile_workers.py recording` on a Mac with Metal. The tool measures one render pass with 16, 1,024 and 16,384 point draws. The first frame starts with no timing history. Each process warms up for 12 frames and measures 60. The wall time for `Graph.record` includes planning and joining the workers. The timer includes submission of frame parts. It excludes the final frame commit and the wait for GPU completion. Active threads have recorded a job, including the caller if it recorded one. The count alone cannot show how long they ran simultaneously.

Both profiles build a release tool and compare final outputs byte for byte. A mismatch fails the run. `out/recording-*/` holds the timing summary, individual captures and 256 × 256 RGBA files. Each draw covers a distinct pixel. The tool checks coverage and worker agreement without drawing a game scene. These timings cannot predict the cost of a complete frame.

## Worker measurements on Apple M5

These are local release builds of the two standalone tools on a ten-core machine. Other projects were running. Each cell reports the median of four run medians. Process order alternated within pairs. Compare the two modes within a row. Differences between batches include host load. This is neither a frame rate estimate nor a Windows result.

### Metal

The first run at `0d3ccc33` split a 1,024-draw pass even though one worker took 0.234 ms and the pool took 0.248 ms. Commit `72f0d734` raised the target per Metal task from 25 to 100 microseconds. Vulkan keeps its previous target. The decision uses recent cost and current work. A scene with expensive draws can still split at a lower draw count.

| Draws | One worker ms | Adaptive ms | One / adaptive | Active threads across adaptive frames |
|---:|---:|---:|---:|---:|
| 16 | 0.0353 | 0.0348 | 1.01 | 1 |
| 256 | 0.0834 | 0.0804 | 1.04 | 1 |
| 1,024 | 0.2113 | 0.2115 | 1.00 | 1 |
| 4,096 | 0.7526 | 0.3178 | 2.37 | 3–6 |
| 16,384 | 2.5339 | 0.9757 | 2.60 | 3–8 |
| 65,536 | 8.0827 | 2.2167 | 3.65 | 6–10 |

The first frame used one thread in all 48 runs. At 65,536 draws the median of per-run 95th percentiles was 11.2024 ms for one worker and 2.8072 ms with the pool. Each point writes its coordinates into the red and green channels. All 96 final images from the two batches matched that pattern, including the clear area. Timing covers one pass of simple independent points. It excludes game logic, scene culling, GPU completion and display.

### Powered rollers

At `7c3ebaff`, distributing 96 rollers took 0.966 ms against 0.771 ms on one worker. Follow-up results varied at 320 and 384 rollers. The solver now checks for 512 awake bodies and 512 independent constraints in a group before sharing it. Changing the minimum group size leaves the chunk sizes for larger groups alone.

| Rollers | One worker ms | Adaptive ms | One / adaptive | Contact / joint chunks on the last adaptive step |
|---:|---:|---:|---:|---:|
| 96 | 0.7368 | 0.7745 | 0.95 | 0 / 0 |
| 384 | 4.2331 | 4.3991 | 0.96 | 0 / 0 |
| 512 | 5.0153 | 4.8997 | 1.02 | 160 / 120 |
| 2,048 | 19.0176 | 12.6776 | 1.50 | 160 / 120 |

These runs used `e328622c`. The two smaller loads both took the serial path. The gain at 512 was marginal and varied by trial. At 2,048, the median of per-run 95th percentiles was 43.439 ms with one worker and 33.704 ms with the pool. All 32 saves matched the others of their size. The workload uses independent full-width axles with no cargo. Crates deliberately uses six shorter rollers per row and cargo. Its behavior and timings remain unmeasured.

To repeat both batches, run these from a clean checkout.

```sh
python3 -I tools/profile_workers.py recording 16 256 1024 4096 16384 65536
python3 -I tools/profile_workers.py solver 96 384 512 2048
```
