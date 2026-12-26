# Engine checkpoints

Run `tools/check_offline.py dd4ca6c3 --windows-sdk "$HOME/.local/share/hemoglobine/windows-sdk"` on a clean checkout on the Mac. Keep `lld-link`, `slangc`, `spirv-val` and `spirv-dis` on the path. The Metal checks also use `xcrun metal`. The report in `out/offline-*/results.txt` identifies both commits and the separate logs. Add `--check-only` to skip native links for apps and samples other than the asset and shader tools. For a smaller build, repeat `--native-program` with the entries you want, for example `--native-program room.main --native-program forest.main`. This still type checks every app and sample. A full run builds each program in turn by default. Use `--link-jobs 3` for up to three simultaneous native builds, or choose a smaller number when other projects are compiling. Add `--windows-program outpost.main --windows-program game_editor.main` to cross-link both alongside the AI sample.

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

### Final source checks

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
