# Engine scope review

This review covers the combined `engine` implementation through `2a7a19a8`. It follows the approved plan, the numbered briefs and known faults in the handoff, and the four duplicate groups in the first audit. The starting point for this review was `e91f0823`. Independent reviewers traced the picture, simulation, audio, authoring and platform paths. Follow-up reviews covered integration, streaming, packaging and the accuracy of this report. The user approved adaptive scheduling after the handoff. People and animals remain protected, the live editor preview requires macOS and multiplayer was outside the assignment.

**Source** means a producer and consumer are present. **Partial** identifies a narrower path or a specific limitation. **Open** means the expected evidence is missing. An offline link proves that a program builds for its target. The [checkpoint record](engine-checkpoints.md) identifies the revisions, measurements and exclusions.

Of 79 implementation rows, 58 have source paths through to use, 20 have specific limitations and one requires a live Vulkan capture. The six acceptance questions below remain separate. The [combined build and measurements](engine-checkpoints.md#combined-branch-review) cover one clean revision.

## What still needs direct observation

| Checkpoint | Evidence on this branch | Status |
|---|---|---|
| Ground | Recording and worker counters exist. The original pictures predate the combined tree. The approved adaptive policy can keep a small frame on one thread. | **Open** for image parity and actual scheduling in a game |
| Room | `hang_lights` places 108 decorative lamps plus the pendant and lantern. Room has brass, parquet and glass. | **Open** for simultaneous visibility, edge stability and cascade borders |
| Outdoors | Both showcase paths now include terrain, leaf cards, water and fog. Forest uses its original planting and Mountains carves a lake in the height field. | **Open** for appearance, clipping, shadows, streaming and frame time |
| Editing | Starter accepts level edits, palette changes and linked assets. Saved level files can be inspected offline. | **Open** for creating, saving, reopening and playing a complete project using only editor controls |
| Windows | Native source, cross-links and packaged files can be checked from macOS. | **Open** for a clean Vulkan capture, startup on Windows, device input, audio, driver behavior and runtime dependencies |
| Finish | Separate worker measurements cover a point pass and powered rollers. | **Open** for full-scene speedup, frame pacing and the proposed 60 Hz target. No overall quality score follows from these results. |

## Ground and architecture

| Plan | Status | Implementation and limits |
|---|---|---|
| 0.1 isolation and contracts | Source | Separate `engine` checkout, [roadmap](roadmap.md), offline checker and separate `tools/checkpoint.sh` for human-initiated captures. The capture script starts programs. |
| 0.2 compute and indirect draws | Source | `platform/metal/metal.blood` and `platform/vulkan` implement compute pipelines, writable textures, indirect draws and indexed indirect draws. Visibility and particles use these paths. |
| 0.3 resources | Source | `platform/graphics.blood`, texture creation, samplers and staged uploads support array, cube, 3D and BC textures. Compressed formats require device support. |
| 0.4 recording, design 1 | Partial | Metal enqueues ordered frame parts and opens parallel encoders. Vulkan uses recorder-owned pools and secondary buffers. The graph offers per-job upload arenas. The flat renderer's pass callbacks ignore those arenas. Only render passes split internally. Vulkan joins workers before ordered submission. The main thread retains window events. |
| 0.5 graph | Source | `render_graph/graph.blood` and `order_checks.blood` plan passes, reads, writes and barriers. The renderer records scene and output in two synchronous graph calls. Callers can continue open passes. Thumbnail requests are separate. |
| 0.6 worker use and changed rows | Partial | `Renderer.prepare` fans out views and uploads. A single worker culls and sorts a given view. `instance_blocks.write_rows` compares each row’s change frame to the ring slot’s last use. A changed camera can copy the occupied block prefix. The least of five recent costs and the draw count govern recording tasks. Cold or small passes can stay serial. |
| 0.7 Slang, design 2 | Source | `shader_library` expands includes and generated headers, compiles Metal and SPIR-V and checks disk cache keys and payloads. The existing native Metal library remains separate. |
| 0.8 renderer seams, designs 3 and 4 | Source | `flat_renderer/frame_passes.blood` keeps the original renderer, the two-target people pass and neutral extra targets. Camera data includes previous clip and jitter. Slang lighting uses separate includes. The [slot tables](roadmap.md) describe binding conventions. Protected models lack motion vectors. Legacy assets without material records keep the flat path. |
| 0.9 panel split | Source | `game_editor/root.blood` routes messages with `Editor.pass_on`. Panels own their state and updates. Stage interaction is separate. |
| 0.10 game editing | Partial | `rules_game` and new Starter projects expose the level palette, commands, undo and live reload. An arbitrary custom loop needs a level command implementation. New projects use a Starter template, a local Git clone with an origin and a Blood package lock. |
| 0.11 common queries and removable solids | Source | `interfaces.WorldQueries` returns hits with normals and masks. Static world supports add, remove, enable and layers through generation IDs. Static and rigid worlds answer separately. A caller editing a world must wake affected sleepers. |
| 0.12 mixer, design 6 | Partial | `game_audio.Player` uses the shared Blood mixer with buses, sends, effects and limiting on Audio Unit and WASAPI. The DSP is local. `mixer/convolution.blood` supports bounded mono impulses and zones use feedback delay. Device parity is open. |
| 0.13 paths, senses and tunnels | Source | `pathfinder.measure_reach` checks a disc. `active_paths` rotates requests. Full searches have a separate, initially unlimited cell cap. `Contact.update_sight` distinguishes lost visibility from walls. `Structures.raycast_floor` respects nearer floors. `979c5a73` extends push and top queries across buckets and uses damage-adjusted heights. |

## Picture

| Plan | Status | Implementation and limits |
|---|---|---|
| 1 import and glass | Partial | `tools/gltf_model.py` and `tangents.py` handle base color, metallic and roughness, normals, occlusion, emissive, alpha modes and transmission. Specular extension textures are skipped. Opaque targets lack separate IOR and specular channels. Glass is a thin surface. `20674dbd` keeps the first UV set on mapless models when all primitives supply it and generates tangents for later overrides. Older files require reimport. Each material has at most two UV sets, two sampler wrap pairs and one tangent frame per vertex. Mixed models can have zero UVs on some parts. |
| 1 texture compression | Source | `tools/textures.py` writes BC7, BC5 and BC4 with mip levels. `model_renderer/dds.blood` reads and validates the chains. |
| 1 GGX and image lighting | Source | Reflection and lamp shaders use material flags and GGX. `environment_light` supplies a filtered sky, irradiance and a lookup table. A glTF material with factors and no maps can still use this shading path. |
| 1 cascades and clusters | Source | `flat_renderer/cascades.blood` caches still geometry across four cascades. `lighting/clusters.blood` bins up to 1,024 visible lights in 16 × 8 × 24 cells. Lamp shadows separate static and moving maps. |
| 1 motion, temporal AA and upscaling | Source | `antialiasing.blood` applies jitter, motion, depth and window-sized history across consecutive frames. Single shots cannot establish temporal quality. |
| 1 sky and cloud shadows | Source | `atmosphere`, `night_sky`, CloudShadows and CloudView handle air, star data, moon and clouds. Room sets cloud cover using its day model. |
| 1 bloom, focus, blur and grading | Source | `finishing.blood` schedules bloom, depth of field, motion blur, film table and output. Each needs its settings. Room enables bloom. |
| 2.0 remaining shaders | Partial | Terrain, vegetation, weather, water, effects, UI, icons, lines, scope, portrait and fog of war have Slang paths. Vulkan uses blend variants and substitutes grey for some background-dependent UI. The protected Metal renderer has no Vulkan implementation. |
| 2.1 sky refresh | Source | `plan_sky_shadows` invalidates changed static projections, budgets directions and draws moving geometry separately. Flicker and GPU cost need observation. |
| 2.2 depth pyramid | Partial | `model_renderer/visibility.blood` performs compute depth reduction, compaction and indirect draws after CPU filtering. It needs plain untextured batches of at least 64, at least 1,024 candidate rows, another occluder and single-sample depth. Forest’s `--dense` path offers 16,384 potential stones. Its optional painted ground and canopy are submitted after this pyramid and cannot occlude those stones here. Actual activation is unobserved. |
| 2.3 occlusion and contact shadows | Source | `near_shadows.blood` and `flat_renderer_near.slang` combine half-size temporal horizon sampling and screen-space contacts. Room opts in. |
| 2.4 diffuse bounce | Partial | `probe_light` builds a static opaque triangle BVH. `probe_grid.slang` traces 64 rays per probe on the GPU, updates slices and stores depth moments. It traces one bounce from sky, sun and emission. Moving objects, local lamp bounce and glass are excluded. |
| 2.5 reflections | Partial | Screen-space hits fall back to box-projected room cubes and the sky. Room's `--reflections` captures six faces per probe synchronously and keeps that snapshot after scene edits. |
| 2.6 fog | Source | `fog_volume.slang` lights a 3D grid with cascades, lamps and optional probes, then integrates it with history. Both outdoor samples expose `--fog`. |
| 2.7 particles | Source | `simulate_particles`, `ParticleSort` and `gpu_particles.slang` provide compute simulation, depth collision, sorting, soft intersections and lighting. Forest's pollen uses this path. A CPU renderer remains available. |
| 2.8 terrain | Source | `ground_materials.slang` combines four height-weighted layers, triplanar detail and distant color. Weather contributes wetness and snow. Both outdoor samples load CC0 maps with `--materials`. `da290a0c` reports unsupported BC7 textures before upload. |
| 2.9 vegetation | Source | `canopy.slang` uses masked and distant cards and current and previous wind. Grass writes motion too. Mountains generates 122,880 candidate sites and filters submerged ones when `--waves` is active. `18530146` and `c9559e92` correct centered shadow coordinates and reuse Forest planting. Caster geometry uses its resting pose. Visible counts are unmeasured. |
| 2.10 water | Source | `water_waves.slang` computes a spectrum, row and column inversion and slopes. `lake.slang` samples opaque depth and color for absorption, refraction, foam and approximate caustics. River flow marks are separate. `56fe7be4` adds the Mountains lake. |

## Physics, AI and sound

| Plan | Status | Implementation and limits |
|---|---|---|
| 1 mesh and height contacts | Source | `rigid_bodies/surface_contacts.blood` handles still triangles. `Config.ground_cells` enables ground-cell triangles. The default samples terrain. Crates does not demonstrate a still mesh. |
| 1 hulls and compounds | Source | `shape_store` combines transformed mass properties. Forms and collision steps test convex parts. Crates uses a compound gate and hull fragments. |
| 1 layers and sensors | Partial | `Filter.meets` handles masks and group overrides. `sensors.blood` deduplicates visits and crossings for bodies and moving solids. Ground, static scenery and other sensors are excluded. |
| 1 broad phase and queries | Source | `find_pairs` uses tree candidates and stable keys. `body_queries.blood` implements world queries over post-step bodies with generation handles. Sensors stay outside the result. |
| 1 fast body pairs | Source | `continuous.blood` sweeps rotating parts, resolves ordered meetings and leaves impulses to the solver. Successive impacts are bounded. World contact limits appear below. |
| 1 motors and limits | Source | `joints.blood` and the joint solver cover springs, rope, cone and twist, hinges, sliders, welds, suspension and force-limited targets. Save data retains handles and impulses. |
| 1 navigation | Source | `navigation_mesh` builds layered polygons, links, costs and bounded funnel paths. `world_navigation` adapts the world geometry. |
| 1 ORCA | Source | `crowds/velocity_obstacles.blood`, `linear_program.blood` and `walls.blood` solve velocities with priorities and floors. Earlier steering remains available. |
| 1 behavior and blackboard | Source | `behavior_tree` supports code and JSON definitions, keys, orders, trace and state restoration. AI Planning builds trees in code. |
| 1 live 3D voices | Source | `game_audio` and `mixer` place shots, loops and streams using listener orientation. Doppler requires velocities. KEMAR needs headphone mode and the filter asset. Loudspeakers are the default. |
| 1 zones and walls | Source | `room_zones.blood`, `acoustics` and `mixer/reverb.blood` process volumes and wall paths. Room calls the trace explicitly for door sounds. Rules games reserve two room slots and up to 16 simultaneous source streams. |
| 1 beat clock and layers | Source | `beat_clock`, `score_file`, `score` and `playlist_player` handle timing, transitions, layers, stingers and beat events. `duck_under` controls ducking. Full queues and late reads can delay changes. No playback or seamless-loop result was measured. |
| 2.20 solver | Partial | `step_parallel` and `constraint_colors` distribute disjoint constraint groups when at least 512 bodies are awake and one color contains at least 512 contacts or 512 joints. Small groups, pair finding and some writes remain serial. Final state comparisons on independent rollers leave mixed chains, intermediate events and break order unverified. |
| 2.21 buoyancy | Source | `immersion.blood` clips hulls and integrates spheres. `float_in` applies displacement, drag and lift. Round cylinders and capsules use approximations. Crates samples the water wave field. |
| 2.22 cloth | Source | `cloth` implements pinned XPBD grids, wind and swept particle contacts with rigid bodies and hulls. Crates draws a net. The coupling is one-way. |
| 2.23 vehicles | Source | `vehicles/rigid_vehicle.blood` and `rigid_drive.blood` use wheel joints, suspension and pure-slip tire forces. Driving selects this with `HEMOGLOBINE_RIGID_VAN=1`. |
| 2.24 fracture | Source | `193b0864` adds an [offline box importer](guide/movement.md#baking-a-breakable-wall) for two to 64 sites. It reopens the encoded hulls and checks their attachments. `8d51afa7` makes Crates load six cells with nine bonds. The general bake API takes convex hulls. There is no general-purpose mesh importer for breakage. |
| 2.25 streamed navigation | Source | `navigation_mesh/mesh.blood` invalidates unloaded tile handles. `world_navigation` exposes damage updates and jump links. Tile slots remain reserved. Callers refresh affected geometry and execute jump arcs. |
| 2.26 tactics | Source | `squads` selects anchor and flank positions, scores cover and shares reports through the blackboard and orders. AI Planning exercises the decisions in a survey. |
| 2.27 first use | Source | AI Planning calls survey, route and run_plan. Crates connects gate, joints, hulls, fracture, cloth and water. Linking these programs exercises their generic types. The samples were not run. |

## Authoring, loading and platforms

| Plan | Status | Implementation and limits |
|---|---|---|
| 1 selection and handles | Source | `selection.blood`, `stage`, `object.blood` and `level_editor` implement multiple selection, local and world transforms, preview, snapping and typed numbers. |
| 1 hierarchy, prefabs and layers, design 7 | Source | `structure.blood` edits plain level data. `levels` retains IDs, parent frames, overrides and layer flags. `GameFiles.follow` consumes resolved placements. The five inspected levels have no prefab overrides. In editor sessions `linked_files.blood` polls timestamps twice a second. A failed change keeps the earlier watch list, so repairing a new dependency can require another edit to a watched file. |
| 1 asset browser | Source | `panels/assets` covers folders, search, previews, imports and drag placement. New model kinds and shared materials now have a [reviewed path](guide/start.md#add-a-model-or-change-its-material) for rules games. Texture edits check binary model references. `2493d1bb` keeps the three implicit rules-game files at the project root. Decoding during review is synchronous. |
| 1 items and light | Source | The level and light panels save lamps, emitters, sound sources, zones, triggers, paths, cameras and level light. `rules_game` reads these through fixtures and scene sources. Editor-authored emitters use CPU particles with a per-emitter cap. |
| 1 platform split, design 5 | Source | The shared `platform.Rt` dispatches to macOS and Windows implementations. Metal remains the Mac default. Windows uses Vulkan. |
| 1 Vulkan resources and recording | Source | `platform/vulkan` implements device creation, memory, resources, dynamic rendering, compute, command pools, secondary recording, barriers and presentation. Driver correctness and concurrent execution remain open. |
| 2.30 material editing | Partial | The panel edits maps, masks, factors and transmission. The sphere uses a fixed sky and excludes terrain blending. An external texture edit alone can leave the sphere stale until another panel change. `ModelKindDraft` connects saved material files to a root palette. A shared material replaces the model's surfaces and requires tangents. `e4da68de` checks linear maps at save and renderer constraints at assignment. `dbbbf219` checks paired terrain textures when saving and assigning layers. |
| 2.31 terrain | Source | Terrain brush jobs raise, lower, smooth, flatten, add noise and paint with tile undo. Rules games load the saved grid. Logic reading the flat field height still sees the flat height. |
| 2.32 foliage | Source | The terrain plants panel edits layers with density, slope, elevation and erase controls. Rules games draw two variants through `plant_cover`. |
| 2.33 particle editing | Source | Three-key size, opacity and glow curves have a seeded preview and saved data. `emitters.blood` reads curves in rules games. |
| 2.34 timeline | Partial | Camera, visual movement, sound gain, light intensity and named events connect the timeline to `story/cutscenes`. Movement affects displayed placement. Colliders stay in place. Saving checks the target number, but a stale ID or a target of the wrong type can have no effect. Protected animation work remains excluded. |
| 2.35 profile history | Source | Speed and frame-history panels retain a bounded set of frame, worker, pass, allocation and GPU rows with worst-frame search. Live captures are needed for game timings. |
| 2.36 build profiles | Partial | Mac and Windows x64 profiles include quality, icons, logs and shader packs. Standard roots are assets, materials, levels, prefabs and selected top-level tables. Review identifies dependencies outside those roots. Custom packaging is still needed for other paths. Windows uses a window icon. `b7306b3d` raises the Mac deployment floor to match a thin Blood executable. Unrecognized and universal binary formats retain the existing 14.0 default. |
| 2.40 streaming | Partial | [Hills](guide/streaming.md) uses `HEMOGLOBINE_STREAM_CELLS=1` to stream three decorative cells through two 8 MiB slots and a shared 256 KiB copy allowance per update. `0147d453` handles inline forks. Replacement mips count toward the slot. CPU mip chains, driver overhead and in-flight retirement do not. Only live multi-worker runs use background decoding. Script captures use synchronous reads. Stale work can finish decoding. Other samples still have synchronous loads. Hitch-free presentation is open. |
| 2.41 compiled shaders | Partial | `pack_for_app` emits both targets. `cb5058ee` validates reused universal packs against current source, generated headers, entry keys and payload digests in Windows packaging and Mac profiles. Mac profiles ship generated Metal source and SPIR-V. Metal library compilation still occurs at runtime. Windows profiles ship SPIR-V for runtime rewriting. The protected Metal source ships separately. Game-specific shaders require their own inventory. Raw Mac file lists without a profile check only for both file types. |
| 2.50 Windows desktop | Partial | Window, DPI, fullscreen, raw mouse, key translation, text, clipboard and system cursors are wired. Custom bitmap cursor colors are unsupported. |
| 2.51 gamepads | Source | `windows/gamepads.blood` uses four XInput slots and vibration calls. Hardware remains unverified. |
| 2.52 sound | Source | The Windows worker uses WASAPI, Media Foundation and PCM decoding. A physical output and recovery have not been checked. |
| 2.53 files and processes | Partial | `CachePages` uses positional I/O and locks on Windows. The launcher resolves Windows resource paths and uses CreateProcessW. Process counters and shared live editor preview remain platform-limited. |
| 2.54 Vulkan picture | Open | `6ff31a8f` requires a live validation messenger and clean logs for both worker modes when Vulkan debug capture is requested. No sample was launched. |
| 2.55 Windows package | Source | `tools/windows_app.py` stages the x64 program, resources and SPIR-V. Packages without a supplied runtime DLL require the Microsoft Visual C++ x64 Redistributable. The Vulkan 1.3 driver must supply the requested descriptor features and support BC compression for Room, Outpost and the outdoor material options. Cross-linking does not check the driver. |

## Finish

| Plan | Status | Implementation and limits |
|---|---|---|
| 3.1 four existing samples | Source | Room uses brass, parquet, glass and recorded door sounds. Forest has logs, rocks and three ambience tracks. Mountains has cliff and boulder scans and wind. Outpost uses crates, barrels and recorded construction and break sounds. Outdoor model placement uses `--props`. Each sample has local material and sound records. Some effects are still synthesized. |
| 3.2 quality | Source | `flat_renderer/quality.blood` provides Low, Medium, High and Highest budgets, with a separate scene default. Application reads the profile or environment and Room also has a menu. A budget permits effects the scene has configured. High alone leaves optional sample switches off. Low and Medium disable volume fog, probe bounce, screen reflections, motion blur and depth of field. |
| 3.3 performance | Partial | Recording thresholds and solver batch sizes were adjusted using [standalone workloads](engine-checkpoints.md#worker-measurements-on-apple-m5). The point pass bypasses scene culling, instance uploads, scene shaders and presentation. Full-scene profiling remains open. |
| 3.4 ray-traced light | Partial | Room builds diffuse probes at Highest and can request them at compatible settings with `--bounce`. The compute shader traverses a software BVH. Hardware ray queries, dynamic scene traversal and hardware-traced reflections are unsupported. |
| 3.5 documentation | Source | [Starter](guide/start.md), [world](guide/world.md), [picture](guide/picture.md), [movement](guide/movement.md), [streaming](guide/streaming.md), README, the module catalogue and editor skill descriptions track the new paths. `tools/reference.py` reads public source signatures. |
| 3.6 duplicates | Source | All four groups in the original list are accounted for below. Each front end retains its input and presentation code. |
| 3.7 review | Source | Review covered the combined branch, including changes since the original baseline `fa7ddbbd`. It leaves visual, hardware, interactive, temporal and full-scene performance acceptance open. |

## Known faults in handoff section 13

| # | Finding | Evidence on the combined branch |
|---|---|---|
| 1 | Old contact reused | `Solver.take_previous` unlinks the selected match before another point can take its impulse. |
| 2 | Fast wide or turning bodies | **Partial.** `stop_at_world`, `world_turn.blood` and `ground_way.blood` sweep individual parts, rotations and footprint samples. The shorter arc between outer step endpoints and up to eight chords per footprint point can miss a narrow ridge, a longer turn or a return to an initial overlap. Smaller outer steps reduce turning risk. Solver substeps alone do not add world sweeps. Use explicit collision geometry for critical ridges. |
| 3 | Moving solids in sleep group zero | `wake_slot` redirects them to `wake_attached`. The ordinary group walk excludes moving solids. |
| 4 | Refused command left redo steps | `begin_edit` and `end_edit` preserve redo, the saved step, selection, point and next ID. `f5b937c0` extends the transaction through the game's missing-kind check for `level_structure` and drops newly opened prefab records on refusal. |
| 5 | Posed bounds | `instance_blocks.posed_reach` unions transformed extents over the pose. No protected source was changed. |
| 6 | Hidden caster repeatedly treated as new | `InstanceBlock.read_changes` checks previous use, appearance, generation and model identity. Remaining hidden alone no longer marks a new instance. |
| 7 | Exposure read before initialization | `flat_renderer_exposure.slang` seeds the first sorted value before insertion. The shader batch reports no E41035 diagnostic. Separate histogram warnings remain. |
| 8 | Development link without an audio caller | **Not reproduced in this workspace.** A `--dev` build of `profile_recording.main` with no direct game-audio calls has defined render and file-reader symbols. Its dependency is the engine package, which includes the audio implementations. Removing that package was not evaluated. |
| 9 | Direct asset-cache system calls | `asset_cache/cache_file.blood` uses platform cache operations through the page service. Native file mapping and positional I/O live under platform. |
| 10 | Direct audio autorelease pools | `game_audio/player.blood` and `file_reader.blood` use platform services. Windows file workers bypass the Mac pools. |
| 11 | Halo reset | `panels/light.blood` uses `DEFAULT_LIGHT.halo_strength` for the reset value. |
| 12 | Blocking reload, disk growth, new files | **Partial.** `e37ad8ab` uses a scoped worker for watched Slang edits in Room development and live editor sessions for Room and rules games. `483c354e` prepares optional editor shaders at startup. Single-worker and other loops can compile synchronously. GPU installation and some I/O still run on the frame thread. Directory watches find additions. `tools/shader_cache.py` previews cleanup and requires explicit removal. Eviction is manual. |
| 13 | Descriptor leaked when a function is missing | Metal `Gpu.create_pipeline` puts the autoreleased descriptor in a deferred pool before function lookup. Both missing-function exits release the pool. |

## Duplicates in the first audit

| Original group | Shared implementation | Remaining differences |
|---|---|---|
| Two gizmos | `level_editor.HandleRing`, `ring_offset`, transform math and `polygons.segment_distance` serve both editors. `ca65aaf1` shares projection, segment clipping and nearest picking. | Each front end projects into its coordinates and draws its own style. The stage can suppress rear segments and show local axes. |
| Three titles | `foundation/format/format.blood` owns `format.title`. Editor labels and agent tool names call it. | A local editor wrapper keeps the existing call sites. |
| Three last components | `format.last_part` handles both path separators in the start screen, packaging and scene checks. | The start screen retains a forwarding function. |
| Shell and editor Mac packing | `tools/app.sh` builds `mac_app.main`, which calls `workbench.pack_program`. The editor uses the same `AppPlan` for staging, resources, icon, signing and placement. | The command line parses arguments and can reuse a compiled pack. Editor jobs can also build the target. |
