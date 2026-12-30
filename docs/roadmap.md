# Roadmap of the engine

The goal is a realistic engine for macOS and Windows that uses all cores. This page holds what everybody who builds it has to agree on. The person has approved the plan.

## Rules of the work

1. One iteration is one concern and one commit.
2. Nobody writes or runs a unit test. An old test file changes only so that it still compiles.
3. Nobody but the person starts a game, a sample or the editor. `tools/checkpoint.sh` is for the person.
4. An iteration compiles once before its commit: `blood check .`, and `blood check SAMPLE.main` for a sample whose calls changed. All other checks run once for everything, at a checkpoint.
5. A number in the code comes from a published source, and a comment names it. Without a source the comment says "no source".
6. Each doubt about an old fault is confirmed in the source before anybody repairs it.

## What nobody changes

Animations, and the bodies of people and animals, wait for a word of the person:

- `modules/characters/**`, `modules/physics/{character_controller,walker,vehicles_view}`, `modules/ai/animals`, `modules/rendering/character_renderer`, `shaders/character_renderer.metal`
- `assets/{animation,bodies,clothes,props,skeletons}`, `assets/gestures.json`, `docs/animation.md`, `tools/built_clips.py`
- `samples/{animation,studio,gait,legged_locomotion,warping,ragdoll,animal_behavior}`

These files must compile without an edit. So every public call that they use keeps its name and its parameters, and its `needs` and `fails` grow only where every such caller already holds them. A new field of a public struct has a default value, and a new parameter has one too.

## Threads

- All workers can cull, sort, write instance rows and record commands. Each stage divides its work when there is enough to share. A small job stays on the calling thread. Only events of the window stay on the main thread, because macOS demands it.
- Parallel work goes through `std.tasks`. Only the entry of a program can provide `std.tasks.PoolTasks`, so each call that a normal frame of a game goes through asks for `std.tasks.Tasks` and hands it on. These are `App.present`, `App.present_scene`, `App.begin_scene_pass`, the calls between them, and the calls of `flat_renderer.Renderer` below them. `BLOOD_THREADS` sets the number of workers.
- `App.draw`, `App.begin_frame`, `App.begin_scene` and `flat_renderer.Renderer.draw` do not ask for it, because files that nobody changes call them without it. They provide `std.tasks.Tasks.Deterministic` inside and record on one worker. They serve pictures for files and the studio. A normal game frame keeps access to the pool even when a stage chooses to run on one worker.
- The graph measures scene and output recording separately. The first recording supplies the timing for the next one. Fewer than 30 draws or less than three tasks of estimated work stay on the caller. Otherwise the graph uses the current draw count and the lowest cost per draw of the last five recordings to divide the work. Metal targets 100 microseconds of estimated recording per task. Vulkan retains the initial 25 microseconds. See the [paired measurements](engine-checkpoints.md#metal-command-recording-profile) and `render_graph/jobs.blood`.
- Large views can split into block ranges when one view would otherwise occupy several workers’ shares of the batch. Workers cull and sort each range. A merge in block order reconstructs the opaque detail buckets. A heap merges sorted transparent runs and keeps ties in the same order as a single view.
- Instance rows track changes since each ring slot was written. A camera move marks only rows whose detail changed, with separate masks for the three slots. Adjacent changed rows share one copy. A new or resized buffer needs all occupied rows.
- Each recording job borrows an upload arena and returns it to the frame after recording. The backing storage survives until the frame retires. Scene and output callbacks use it for lighting, reflection, fog and film constants. Some other bindings still use direct calls.
- A warm frame allocates nothing, on any worker. Blood 0.0.22 breaks this itself, and the engine cannot avoid it: each job that `std.tasks.par_for_chunks_mut` hands to a worker holds more than the 40 bytes of `std.rt.JOB_INLINE`, so `std.rt.pool_fork` takes memory for it with `malloc` and frees it after the job. The repair belongs into Blood. This is a known fault and no permission for other allocations. `std.perf.heap_allocs` does not count this memory, so a 0 in the profiler does not prove that a frame allocates nothing.

## Recording a frame

- A `platform.Frame` holds an ordered list of command buffers. They run in the order in which they were reserved, and workers may record and commit them in any order.
- `Frame.begin_pass` works as before, for games and for `character_renderer`.
- A large pass is recorded by several workers at once, into parts of the same pass. The parts run in the order in which they were made. The caller gets the last part as a plain `RenderPass`, so a game still draws into the open pass.
- `render_graph` takes passes that name what they read and write. It finds which can be recorded at the same time, and records them.
- All passes of the engine for one frame are recorded together as early as their data is known, not one stage after the other.

## The renderer

- `flat_renderer` grows. There is no second renderer. A model without maps looks as it did.
- People keep their separate two-target pass with normal `Rgba16F` and tint `Rgba8`. Other surfaces add material, motion and optics. Cleared material flags select the original two-target shading.
- `flat_renderer_antialiasing.slang` joins the finished light with that of the frames before it, and brings it to the size of the window. It stands behind the scene pass, so glass, water and effects go through it too, and before the exposure, the lens and the film. The material target has a flag for what moves (`SURFACE_HAS_MOTION`) and one for what stands still (`SURFACE_STANDS_STILL`). Without both a pixel shows a person. There the shader looks at two places of the last picture, one for a person who stands still and one for a camera that follows, and takes more of the new frame. The light pass leaves the alpha of the light at 0, and what is drawn over it adds its cover. Light that is only added leaves no alpha, so the shader also compares the light with a copy from before the scene pass. Where something was drawn over the light, a pixel takes up to nine tenths of the new frame. Nothing else may write this alpha. Shining models have a pass of their own before the copy, because their motion is known.
- What comes after the scene is one chain of pictures, in `finishing.blood`: the antialiasing, the exposure, the depth of field, the motion blur, the halo or the bloom, the table of the film and the output. Each pass takes the picture that the last one gave, and a part that is off has no pass and no textures. The exposure and the halo read the picture before the lens. The halo is on unless a game turns it off, and it keeps its look. A bloom takes its place when a game asks for one.
- A slot of a shader has one owner. The table of slots stands here, and a new slot is added to it in the same commit.
- The light has one file for each concern, so that several people can change it side by side. A new input is declared once, in its own file or in the header of its module, and no shader that lights a surface has to change.
- The renderer is written in Slang. The app packs compiled Slang.

| Concern | File in `shaders/` | What it gives |
|---|---|---|
| What a surface is | `flat_renderer_surface.slang` | `SurfaceOutput` for the targets, `SurfacePoint` for the light, `read_surface`, `surface_point` |
| How it answers to light | `flat_renderer_reflection.slang` | `ArrivingLight`, `ReflectedLight`, `add_light`, `gloss`, `fresnel`. For a real material `diffuse_color`, `material_gloss`, `mirrored_share`, `all_bounces`, `mirrored_opening` |
| The sun and its shadow | `flat_renderer_sun.slang`, `shadows.slang` | `add_sun`, `sunlight` |
| Lamps and their shadows | `flat_renderer_lamps.slang`, `area_lights.slang`, `lighting.slang` | `add_lamps`, `add_panel`, `panel_cosine`, `lamps_in_glass`, `lamp_open`, `lamp_reflection` |
| Light of the sky, and what the ground and the walls throw back | `flat_renderer_ambient.slang`, `skylight.slang` | `open_sky_at`, `open_sky_over`, `ambient_light`, `lamp_light_from_walls`, `mirrored_sky`. For a real material `light_from_surroundings` |
| What a point in the open sees around it, for real materials | `surroundings.slang`, `environment_light.slang`, `flat_renderer_surroundings.slang` | `light_from`, `light_onto`, `reflectance_parts`, and the entry points that make what they read |
| The haze of the air | `flat_renderer_mist.slang` | `mist_kept`, `misted` |
| The picture of the sky and the clouds | `flat_renderer_sky.slang`, `sky.slang` | `sky_behind`, `sky_with_sun`, `sky_without_sun` |
| Rain and snow on a surface | `flat_renderer_weather.slang` | `weathered` |
| Worn edges and grime in joints | `flat_renderer_edges.slang` | `edged`. A model instance asks for them with `SURFACE_TAKES_EDGE_BANDS` in the alpha of the material target |
| Wear on open faces | `flat_renderer_wear.slang`, `wear_patterns.slang` | `worn`. A model instance asks for it with `SURFACE_TAKES_WEAR` in the alpha of the material target |
| Water, worn lanes and slabs on flat ground | `flat_renderer_ground.slang` | `walked_on`, for ground that `on_ground_map` finds |
| Fog of war | `flat_renderer_fog.slang` | `fogged` |
| The light and the flash of an instance | `flat_renderer_instance_light.slang` | `instance_light`, `with_instance_light` |
| The sum | `flat_renderer_lighting.slang` | `reflected_light`, `lit_color` |
| Light through a body | `flat_renderer_scatter.slang` | `scattered_light`, `sun_path`, `lamp_path`, `skin_extinction`, `is_person_skin` |
| What the maps of a material say | `materials.slang` | `placed_corner`, `base_color`, `bumped_normal`, `occlusion_roughness_metal`, `emission_of`, `transmission_of`, `steadied_roughness` |
| What a material draws over the lit picture | `flat_renderer_materials.slang` | The entry points for its light, for what is blended, for glass and for the mask of its outline |
| How far a pixel has moved | `flat_renderer_motion.slang` | `place_in_last_view`, `distance_of` |
| The lens and the shutter | `flat_renderer_depth_of_field.slang`, `flat_renderer_motion_blur.slang`, `flat_renderer_halo.slang`, `flat_renderer_bloom.slang` | the passes of `DepthOfFieldPasses`, `MotionBlurPasses`, `HaloPass` and `BloomPasses` |
| The film | `flat_renderer_film.slang`, `flat_renderer_tone_curves.slang` | `FilmPasses`, `fits`, `agx`, `aces`, BGRA8 and linear RGBA16F output with [display headroom](guide/picture.md#hdr-display-output) |
| The exposure | `flat_renderer_exposure.slang`, `flat_renderer_histogram.slang` | the passes of `AutoExposure`, `exposure_for` |

### Materials

A model of version 3 of `docs/model_format.md` has real materials. Its surface goes into the same targets as the others, with the flag `SURFACE_HAS_MATERIAL` in the alpha of the material target. With the flag a surface follows "Physically Based Rendering in Filament", and without it nothing has changed. The calls are in `modules/rendering/model_renderer/materials.blood` and `material_draws.blood`.

- Each draw binds its material directly, and there is no argument buffer. A worker binds only the textures of what it draws, no encoder has to name the textures of a whole group with `useResource`, and Vulkan can do the same.
- A material draw binds up to six maps for solid surfaces, one for masked shadows or outlines, three for emission and for light through a body, seven for blending and nine for glass. Each draw uses at most two material samplers. Consecutive ranges reuse unchanged bindings.
- The light of a material needs no target. The ranges that have some are drawn a second time in the scene pass, where the light of the instances is added too. It counts as a share of `glow_strength`, like the glow of a model without materials.
- Alpha mode `Mask` cuts out in the surface, in all shadow maps and in the outline. `Blend` and glass throw no shadow, like the panes of the older models.
- What is blended goes from back to front by model, and not by range. A surface with two sides draws its back first.
- Glass is drawn over what is behind it: one draw gives that the colour of the glass, and one adds what the glass reflects. Glass without a colour needs only the second. Slang cannot give Metal a blend with one factor for each colour, so it takes two.
- Rough glass reads the mip levels of the light, which `RenderTargets.blurred_light` shows without the largest one. Only a frame with such glass makes them before the scene pass, and it draws the lights of the models in the pass `lights` before that. Glass behind rough glass is missing in what the front one blurs.
- The fifth target stores square-root encoded dielectric reflectance in RGB and grazing strength in alpha. Direct lighting, ambient lighting and reflections use these values. The default index of refraction of 1.5 gives 4% reflectance at normal incidence. Metals take their reflectance from base colour.
- An authored thickness enables screen-space refraction. The shader projects the ray exit into the opaque light copy, mixes in rough mip levels and applies absorption over the ray length. At screen edges it fades back to the thin path. Off-screen objects and other panes are absent from that copy.

### Light from the surroundings

A surface with a real material mirrors the sky and the ground. `modules/rendering/environment_light` filters a cube map and knows no sky, and `flat_renderer/surroundings.blood` draws the sky into it.

- `sky_without_sun` in `flat_renderer_sky.slang` is the only place where the light from the surroundings gets the sky from. Who gives the sky a new input also adds it to the inputs in `Renderer.plan_surroundings`. Without that the light stays as it was when the sky changes.
- One sky takes five frames: the six faces of 256 texels with the light on matt surfaces, then the rougher levels. The last result is on the screen until the next one is complete. The first result comes in one frame, and so does that of `Renderer.draw`. With clouds the sky changes in each frame, so one result follows the other. A sky that stands still costs nothing, and neither does a game without a real material.
- The 24 directions of `skylight` still say how much of the sky a place sees. That share darkens the light on matt surfaces and, after Lagarde and de Rousiers, what is mirrored. A mirror in a room shows the sky dimmed, but not the walls.
- The alpha of the normal target is the fraction of sunlight transmitted by a leaf. Opaque surfaces and the character renderer write zero. A material with a thickness writes zero too, and its second draw adds the light through its body. Decals only change the tint.
- The sky keeps each still depth tile with the projection that produced it. A stationary view reuses all tiles. A moving focus recenters up to three per frame. A jump or a change in a still caster refreshes all directions. Moving models and characters draw over a fresh copy of the cached atlas, so their old shadows disappear on the next frame. Both the sky light and precipitation read that combined depth.
- The sun and the lamps are not in the cube map. They light each surface by themselves, and `all_bounces` gives them the light that a single bounce loses.

### Opaque visibility

The first surface pass draws an ordered prefix of at least 64 instances and up to 64 more rows with the largest apparent size. A draw that crosses the prefix boundary can split only when it has one nonempty surface range. This keeps all instances of the first material ahead of the next material on equal-depth pixels. The depth also includes earlier draws. The GPU builds a pyramid of minimum depth because a smaller depth lies farther from the eye. It keeps boxes crossing the near plane and clamps projected bounds to the viewport before indexing. A parallel prefix sum preserves row order within a batch. The second pass draws the remaining rows in order, using indirect commands for compacted ranges and ordinary draws for everything else. This preserves equal-depth ties. With outdoor lists the surface pass stays open for the nearest terrain ring, the outdoor pass follows, and the models are tested after it. So drawn terrain and tree cards can hide models.

Workers select the camera frustum and levels of detail and cull shadow views. Plain, textured, opaque and masked ranges compact for a draw of any size. Each group compacts a single row list. A template per surface describes the first index, index count and command run. Workers issue indirect draws in surface order using that same row list. Transparent ranges retain their own sorting pass. The pyramid requires single-sampled depth, at least one tested row and at most 65,535 indirect commands across all groups and ranges. Set `renderer.gpu_occlusion = false` to keep one surface pass. The cutoffs are estimates. Scene timings and image equivalence remain open.

### Slots of the shaders

These tables hold every slot of `shaders/`. On Metal only the samplers of the materials have a slot. Each other one stands in its shader as a `constexpr sampler`.

One function can have 31 buffers, 128 textures and 16 samplers, and a `constexpr sampler` counts too (Apple, Metal Feature Set Tables, October 2026, page 6). The light pass has 4 of them, the textured transparent models have 5, and glass has 6.

A number below 10 belongs to the shader file, so two files use it for different things. From 10 on a number means the same in each file, but for vertex buffer 10. A slot stays bound until the pass ends. So `line_renderer`, which takes the fragment buffers 1 to 3, hides the sky from a lake or rain that is drawn after it in the same pass. Draw lines last. Who holds the `PreparedFrame` can also call `flat_renderer.Renderer.bind_lighting` after them.

Vertex buffers:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | The view | `camera` | all that take one |
| 0, 1 | Corners, placement including paper white for linear output and the frost of a panel | `game_ui` | `ui` |
| 1 | Decals | `flat_renderer` | `flat_renderer` |
| 2, 3 | Simulated particles and sorted indices | `effects_view` | `gpu_particles` |
| 1 | Streaks or rings | `effects_view` | `effects_view` |
| 1 | Marked areas on the ground | `effects_view` | `ground_areas` |
| 1 | Shimmer columns | `fire_view` | `fire_view` |
| 2 | Flame volumes | `fire_view` | `fire_view` |
| 1 | Cells of an area | `indicators` | `area_fill` |
| 1 | Lines | `line_renderer` | `line_renderer` |
| 5 | Wave tiling | `water_view` | `lake` |
| 4 | Corners of the lake | `water_view` | `lake` |
| 4 | Rain or snow | `weather_view` | `falling_weather` |
| 2 | Views of the sky light | `skylight` | `falling_weather` |
| 1, 2, 3, 4 | Tree indices, streamed trees, card style and heights | `plants_view` | `canopy` |
| 3 | Accepted grass, flower or rock roots | `plants_view` | `scatter` |
| 1, 2 | Tufts, style | `plants_view` | `grass` |
| 1, 2, 3 | Corners, bones, light and colours | `portrait` | `portrait` |
| 2 | Patches of the ground | `landscape_view` | `landscape_ground` |
| 2 to 8 | Corners, instances, visible instances, tints, bones, panes, texture coordinates | `model_renderer` | `model_renderer`, `model_pictures`, `simple_path`, `flat_renderer`, `flat_renderer_outlines` |
| 2 to 6 | Corners, characters, visible characters, colours, bones | `character_renderer` | `character_renderer`, `character_pictures` |
| 8 | Texture coordinates of the materials of a character | `model_renderer` | `character_pictures` |
| 9, 10 | Outlines, the outline of each instance | `model_renderer` | `flat_renderer_outlines` |
| 10 | The ground | `landscape_view` | `landscape_ground` |
| 17 | Normals, tangents and second texture coordinates of the materials | `model_renderer` | `materials`, for `model_renderer`, `simple_path`, `flat_renderer_materials` and `character_pictures` |
| 29 | Size of the output | `flat_renderer` | `flat_renderer_outlines` |

Vertex textures:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | Depth maps of the sky | `skylight` | `falling_weather` |
| 4 | Wave displacement | `water_view` | `lake` |
| 10, 11, 12, 18 | Heights, cliffs, floors, backdrop | `landscape_view` | `landscape_ground` |

Fragment buffers:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | The view | `camera` | all that take one |
| 0 | The scope | `scope_view` | `scope_view` |
| 3 | Ground tints and repeat scales | `landscape_view` | `landscape_ground` |
| 0, 1 | Holes and their count | `landscape_view` | none, only for a shader of a game |
| 1 | Colours of the sky | `skylight` | `flat_renderer`, `skylight`, `lake`, `falling_weather` |
| 1 | Decals | `flat_renderer` | `flat_renderer` |
| 1, 2, 3 | Lines, style, colours | `line_renderer` | `line_renderer` |
| 2 | Views of the sky light | `skylight` | `skylight` |
| 5 | Water absorption, foam and caustics | `water_view` | `lake` |
| 3 | The lake | `water_view` | `lake` |
| 3 | Colour of rain or snow | `weather_view` | `falling_weather` |
| 3 | Light and colours | `portrait` | `portrait` |
| 4 | Exposure | `flat_renderer` | `flat_renderer_exposure`, `flat_renderer_histogram` |
| 4 | The share of the smaller picture | `flat_renderer` | `flat_renderer_bloom` |
| 5 | The way of the eye since the last frame, the share of the new one | `flat_renderer` | `flat_renderer_antialiasing` |
| 0 to 4 | Camera, world bounds, batches, visible rows and indexed draw commands | `model_renderer` | `model_visibility` |
| 5 | Counts of the histogram | `flat_renderer` | `flat_renderer_histogram` |
| 6 | The shutter | `flat_renderer` | `flat_renderer_motion_blur` |
| 7 | The lens | `flat_renderer` | `flat_renderer_depth_of_field` |
| 6, 7 | What the film does with the colours, the table of a game | `flat_renderer` | `flat_renderer_film`, for its table |
| 8 | Vignette, grain, colour levels, dither, paper white and headroom | `flat_renderer` | `flat_renderer_film` and `flat_renderer_outlines` |
| 9 | Outlines | `model_renderer` | `flat_renderer_outlines` |
| 10 | The ground | `landscape_view` | `landscape_ground` |
| 11 | Settings of the picture | `flat_renderer` | `flat_renderer`, `flat_renderer_film`, `lake`, `falling_weather` |
| 11 | Light of the simple path | `flat_renderer` | `simple_path`, `character_renderer` in Metal |
| 13 | The clusters of the lamps, the box of the stored light and the colours of its groups | `lighting` | `flat_renderer` |
| 14, 15 | Fog of war, its levels | `flat_renderer` | `flat_renderer`, `lake`, `falling_weather` |
| 16 | Numbers of a material | `model_renderer` | `materials`, for `model_renderer`, `simple_path`, `flat_renderer_materials` and `character_pictures` |
| 18 | Cascades of the sun | `shadows` | `flat_renderer`, `lake` |
| 20, 21, 22 | Lamps, the list of each cluster, the shadow tiles of the lamps | `lighting` | `flat_renderer` |
| 23 | Light from the surroundings on a matt surface | `environment_light` | `surroundings`, for `flat_renderer` |
| 24 | Screen trace and room boxes | `flat_renderer` | `flat_renderer_reflections` |
| 24 | The face of the cube map that is drawn | `flat_renderer` | `flat_renderer_surroundings` |
| 27 | Place of the ground map, size of a slab, dry zones | `flat_renderer` | `flat_renderer_ground` |
| 27 | `surrounding_lights`: the light cards and the generated city, in passes that read nothing else from this slot | `flat_renderer` | `flat_renderer_surrounding_lights` |
| 29 | Size of the output | `flat_renderer` | `flat_renderer`, `flat_renderer_outlines`, `flat_renderer_antialiasing`, `flat_renderer_depth_of_field`, `flat_renderer_motion_blur`, `flat_renderer_bloom`, `flat_renderer_film` |

Fragment textures:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | Opaque depth copy for soft particles | `effects_view` | `gpu_particles` |
| 0 | Normals, to find the characters | `effects_view` | `ground_areas` |
| 0, 1 | Opaque light and depth behind shimmer, depth for flame volumes | `fire_view` | `fire_view` |
| 0, 1, 2, 4, 5 | Depth, normal, tint, material and optics | `flat_renderer` | `flat_renderer_surface`, for lighting and reflections |
| 3 | Light of the sky | `flat_renderer` | `flat_renderer_ambient`, for the light pass |
| 0, 1, 2 | Depth, normal, picture of a decal | `flat_renderer` | `flat_renderer`, for decals |
| 0, 1, 2 | Depth, normal, depth maps of the sky | `skylight` | `skylight` |
| 0 to 3 | Light, halo or bloom, exposure, table of the film | `flat_renderer` | `flat_renderer_film` |
| 0 | Light with its mip levels | `flat_renderer` | `flat_renderer_halo` |
| 0, 1 | Light or the size itself, the next smaller size | `flat_renderer` | `flat_renderer_bloom` |
| 0 to 3 | Depth, picture, far and near blur | `flat_renderer` | `flat_renderer_depth_of_field`, for the first and the last pass |
| 0, 1 | Half picture or tiles, tiles around the pixel | `flat_renderer` | `flat_renderer_depth_of_field`, for the passes between them |
| 0, 1 | Gathered far and near light | `flat_renderer` | `flat_renderer_depth_of_field`, for the median |
| 0, 2, 4 | Depth, motion, material | `flat_renderer` | `flat_renderer_motion_blur`, for the ways |
| 0, 1, 2 | Ways, longest ways of the tiles, picture | `flat_renderer` | `flat_renderer_motion_blur` |
| 0, 1 | Light, last exposure | `flat_renderer` | `flat_renderer_exposure`, `flat_renderer_histogram` |
| 0 to 5 | Depth, light, motion, last picture, material, light before the effects | `flat_renderer` | `flat_renderer_antialiasing` |
| 0, 1, 2 | Mask, depth of the mask, depth of the scene | `flat_renderer` | `flat_renderer_outlines` |
| 0 | Colour texture of a model | `model_renderer` | `model_renderer`, `model_pictures`, `simple_path`, `flat_renderer` |
| 0 | Large picture of a model | `flat_renderer` | `model_pictures` |
| 1 to 4, 19 to 34, 35 to 50 | Ground weights in RGBA groups, color and height, normal and roughness | `landscape_view` | `landscape_ground` |
| 4, 5, 6 | Wave field and opaque color and depth copies | `water_view` | `lake` |
| 0 | Colours of the ground | `landscape_view` | `landscape_ground` |
| 0 to 4 | Glyphs, grain, picture, glyphs as distances, the blurred world | `game_ui` | `ui` |
| 0 | The world or the last step of its blur | `game_ui` | `ui_backdrop` |
| 10, 11, 12, 18 | Heights, cliffs, floors, backdrop | `landscape_view` | `landscape_ground` |
| 19, 36 | Still and moving shadows of the lamps, with a layer for each page of tiles | `lighting` | `flat_renderer` |
| 38, 39 | Stored light of the lamp groups on the six faces of a cell, and the mean direction to the lamps | `lighting` | `flat_renderer_stored_light`, for `flat_renderer` |
| 20 | Exposure of the last frame | `flat_renderer` | `flat_renderer` |
| 21, 22, 31 | Specular colour, thickness and specular strength | `model_renderer` | `materials` |
| 23 | Full-resolution opaque light behind refractive glass | `flat_renderer` | `flat_renderer_materials` |
| 24 to 29 | Maps of a material: base colour, normal, surface, occlusion, emission, transmission | `model_renderer` | `materials`, for `model_renderer`, `simple_path` and `flat_renderer_materials` |
| 64 | Lost bumps of the normal map of a material | `model_renderer` | `materials`, for `model_renderer`, `simple_path` and `flat_renderer_materials` |
| 30 | Smaller mip levels of the light, behind rough glass | `model_renderer`, bound by `flat_renderer` | `flat_renderer_materials` |
| 32, 33 | Still and moving shadows of the sun, with a layer for each cascade | `shadows` | `flat_renderer`, `lake` |
| 44 | Patterns of wear, a layer each for concrete, metal, ground and dirt | `flat_renderer` | `flat_renderer_wear` |
| 45 | Map of flat ground: water, wear and slabs | `flat_renderer` | `flat_renderer_ground` |
| 46, 47 | Prefiltered room cube array and opaque light | `flat_renderer` | `flat_renderer_reflections` |
| 40, 41 | What a surface mirrors of its surroundings, the table of its reflectance | `environment_light` | `surroundings`, for `flat_renderer` |

Compute buffers:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0, 1, 2, 3, 4 | Grid dimensions, spacing and steps remaining, terrain and water, outgoing flux, net soil transfer, resolved change | `landscape` | `erosion` |
| 1, 2, 3, 4 | Placement window, ground heights and density bytes, roots, indirect draws | `plants_view` | `scatter` |
| 0, 2, 3, 4, 5, 6 | View, particles, sorted indices, dispatch settings, bursts, indirect draw arguments | `effects_view` | `gpu_particles` |
| 0 | Wave spectrum and time | `water_view` | `water_waves` |
| 0 | What one dispatch computes | `environment_light` | `environment_light` |
| 1 | Light on a matt surface, written | `environment_light` | `environment_light` |
| 0 to 4 | Camera, world bounds, batches, visible rows and indexed draw commands | `model_renderer` | `model_visibility` |
| 5 | Counts of the histogram | `flat_renderer` | `flat_renderer_histogram` |
| 0, 1, 20 | The layer that is stored, the boxes that block, the lamps | `lighting` | `stored_light` |

Compute textures:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | Light | `flat_renderer` | `flat_renderer_histogram` |
| 0 to 2 | Written level, source pyramid and camera depth | `model_renderer` | `model_visibility` |
| 0, 1 | Opaque depth and normals, for particle collisions | `effects_view` | `gpu_particles` |
| 0, 1 | Wave transform output and input | `water_view` | `water_waves` |
| 0 | One mip level of what is mirrored, or the table, written | `environment_light` | `environment_light` |
| 1 | The sky in a cube map | `environment_light` | `environment_light` |
| 0, 1 | Stored light of the lamp groups on six faces, and the mean direction, written | `lighting` | `stored_light` |

Targets that a Metal fragment shader reads during its pass. The number is that of the target. Vulkan uses fixed blending instead. See "What works on one target only".

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | Tint of the surfaces | `flat_renderer` | `flat_renderer`, for decals |
| 0 | The picture behind the interface | `game_ui` | `ui` |

Samplers of `samplers.slang`. They have a slot on Vulkan only, where the pipeline holds each as an immutable sampler. The last two repeat. The others clamp to the edge.

| Slot | What | Filter |
|---|---|---|
| 8 | Shadow maps | Linear, compares with greater or equal |
| 9 | Depths without a filter | Nearest |
| 10 | Pictures without mip levels | Linear |
| 11 | Pictures and cube maps with mip levels | Linear, also between the levels |
| 12 | Decals | As 11, with an anisotropy of 8 |
| 13 | Colour textures of models | As 12, and repeats |
| 14 | Tiled interface pictures and grain | As 11, and repeats |

Samplers with a slot on both targets, which a draw binds:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0, 1 | The two ways in which the maps of a material end at their edges. Linear, with an anisotropy of 8 | `model_renderer` | `materials`, for `model_renderer`, `simple_path` and `flat_renderer_materials` |

The game picks the numbers for `fog_of_war_view.FanRenderer`, `water_view.Surface`, `water_view.FlowMarks`, `plants_view.TreeRenderer` and `plants_view.InstanceStreamer`.

The sky uses these slots when a game supplies an atmosphere.

| Stage | Buffers | Textures |
|---|---|---|
| Atmosphere compute | View 0, sky colors 1, air 25 | Output 0, volume output 1, multiple scattering 2, sky 48, transmittance 50 |
| Stars and moon | View 0, stars 2, night 3, air 25 | Transmittance 50, moon 51, cloud view 59 |
| Cloud compute | View 0, wind, motion and sampling 2, air 25 | Noise output 0, map output 1, noise 2, weather 3, previous clouds 4, sky 48 |
| Fog lighting and integration | View 0, sky 1, lamps 13 and 20–22, sun 18, surroundings 23, air 25, fog 26–27, diffuse probes 30 | Sun and lamp maps, probes 42–43, previous and current light 52–53, volume output 54 on Vulkan or 0 on Metal, cloud shadows 58 |
| Fog in the picture | Fog 26 | Integrated scattering and transmittance 55 |
| Lighting and scene | Air 25 | Sky 48, haze 49, transmittance 50, cloud shadows 58, cloud view 59 |

These ranges reserve the same numbers for vertex, fragment and compute. The light from the surroundings uses buffers 23 and 24 and textures 40 and 41. Existing slots stay with their owners until moved.

| For | Buffers | Textures | Samplers |
|---|---|---|---|
| Materials | 16, 17 | 21 to 31 | 0, 1 |
| Cascades, beside the slots above | 19 | 34, 35 | 2 |
| Clustered lamps, beside the slots above | | 37. 38 and 39 hold the stored light | 3 |
| Probes | 23, 24, diffuse grid 30 | 40, 41, diffuse colour 42, distance moments 43, reserved 44 to 47 | 4 |
| Atmosphere | 25 | 48 to 51, 58, 59 | 5 |
| Fog volumes | 26, 27 | 52 to 55 | 6 |
| Ambient occlusion and contact shadows | NearLight 28 | Previous visibility 56, current visibility 57 | 7 reserved |

Textures from 60 on are free. Samplers 8 to 15 stay without a slot on Metal, as room for the `constexpr` ones. On Vulkan the samplers of `samplers.slang` take them, from 8 up.

## The editor

`apps/game_editor` has one file or folder for each panel, in `panels/`. It holds the state of the panel, its messages, its update and its view. `root.blood` is the only file that names all panels, and it only passes messages on. The picture of the game is in `stage/`. What several parts share is in `state.blood`, `games.blood`, `selection.blood` and `asks.blood`. The frame around the panels is in `editor.blood` (the bar on top and the three columns), `sidebar.blood`, `open_files.blood` (the tabs of the files), `panel.blood` (the inspector and the drawer), `menus.blood`, `sheets.blood` and `palette.blood`. The controls are in `controls.blood` and `look.blood`.

A new panel `Sound` is one new file and at most four lines in `root.blood`:

1. Write `panels/sound.blood` with `const SOUND: str = "sound"` and `fn sound_panel() -> Panel`. The struct `Panel` in `panel.blood` says what a panel can give: its place, its name for the search, its `draw`, and when the window calls it. `.Right` is a page of the inspector, `.Left` a kind of file in the middle, and `.Bottom` a page of the drawer, which needs a line in `PAGES` too. All fields but the first four have a default.
2. Add `sound_panel()` to `every_panel`. A panel without state and without messages of its own is done now: the search and `show` of an agent open it by its name. Without this line the compiler says nothing, and the page is missing. A part of the world also needs its line in `Editor.world_parts`, so that the sidebar lists it.
3. If the panel remembers something, write `struct SoundPanel` with a default for each field, and add `sound: SoundPanel = SoundPanel {}` to `Panels`. The panel finds it in `editor.panels.sound`.
4. If it has buttons or fields, write `enum SoundMsg` and `Editor.receive_sound`, and add `Sound(SoundMsg)` to `Msg` and its line to `pass_on`. The compiler names the line that is missing.

One line cannot do all of this, because Blood has no trait objects and a method of a trait reaches no service.

- A panel asks the game with `editor.ask_for_panel(SOUND, about, command, arguments)`, and its `take` gets the answer or the refusal. `editor.has_asked_for(SOUND, about)` is true until then.
- A panel does not change the state of another one. It calls a function of that panel, such as `show_problem`, or sends its message.
- Two workers can add panels at the same time. They meet only in the lists of `root.blood`, where both lines stay.
- `apps/agent_server/editor_tool.blood` tells agents the names of the panels in a text. A new name goes there too.

## Platforms

The engine runs on macOS on Apple silicon with Metal. The Mac also builds Windows x86-64 programs for Vulkan. That path has been cross-linked. It still needs a run with a Windows driver.

### The folders of `platform`

All files have the namespace `platform`, so a file can move without a change for anybody who calls it.

| Folder | What is in it |
|---|---|
| `platform` itself | Types that both systems share, and code that calls no system: `graphics` (formats, descriptors, handles), `shader_data`, `ring_buffer`, `upload_memory`, `frame_queue`, `input`, `keys`, `gamepad`, `rumble`, `cursor_shapes`, `display`, `audio_format`, `memory_profiler`, `data_folder`. Also the system services `Rt` in `system_calls`, `Probe` in `resource_usage`, and `CachePages` in `cache_files` |
| `metal` | The graphics of macOS |
| `macos` | The window, cursors, gamepads, haptics, sound, processes, local sockets, languages, and what reads Objective-C objects |
| `windows` | What Windows does in another way. A function that a public call hands over to begins with `win_` |
| `vulkan` | The graphics of Windows. It has no code for one system but the place of the library, the surface of a window and the locks, so it also runs on a Mac |

### What each platform gives

The Mac has linked `hello`, `mountains`, `room`, `agent_server` and `game_editor` for Windows. This verifies the target selection, declarations and imports. The driver, rendering, device input and sound still need runtime checks.

| Part | macOS | Windows |
|---|---|---|
| Process identity and liveness | Foundation, `kill` | Process API |
| Working folder, environment, saves and languages | Foundation | Win32, saves in `%APPDATA%` |
| Clock and thread time | Foundation, `clock_gettime_nsec_np` | `QueryPerformanceCounter` and `GetThreadTimes` |
| Device, queue, memory, uploads, readback and presentation | Metal or Vulkan through MoltenVK | Vulkan 1.3, a Win32 surface and swapchain |
| Shaders, pipelines and frames | Metal or Vulkan | SPIR-V, on-disk pipeline cache and secondary command buffers recorded by workers. Timestamps measure the whole pass |
| Window, screen, events and clipboard | AppKit | User32, DPI changes, raw mouse input and keyboard translation to the existing saved bindings |
| Cursors | `NSCursor` | System shapes only. Custom colours still need bitmap cursors |
| Gamepads and rumble | GameController, Core Haptics | XInput |
| Sound output and files | Audio Unit, AVFAudio and Dispatch | WASAPI on a dedicated thread and Media Foundation with a serial file worker |
| Local sockets | POSIX | Winsock `AF_UNIX` and `WSAPoll` |
| Running a program and redirecting errors | `NSTask` and `dup2` | `CreateProcessW` and `SetStdHandle` |
| Resources, folders and the text editor | AppKit | Sibling Resources folder, `ShellExecuteW` and the plain text file association |
| Crash reports | `~/Library/Logs/DiagnosticReports` | `%LOCALAPPDATA%/CrashDumps` |
| Memory, open files, page reads and slow frames | `proc_pidinfo`, `proc_pid_rusage` | Process counters still missing |
| A picture that two processes share | IOSurface | Editor preview sharing still missing |
| Terrain tile uploads | Sparse Metal textures with 16 KiB tiles | The same uploads use fully allocated images. Cleared tiles read zero. Memory use follows image dimensions instead of the tile budget |
| Asset cache | File mapping and positional I/O | File-range locks and positional I/O. Reading into existing vectors takes a copy |

The `asset_cache.Pages` bundle supplies `platform.CachePages`. Existing games keep the same provider. The harness, workbench and shader library use `%LOCALAPPDATA%` for Windows caches. Tooling that invokes macOS programs such as `codesign`, `open` and `/usr/bin/env` still needs macOS.

### How one adds a call

A name of a namespace exists only once, also when it is for one system. So a public call has one definition, and that branches:

```blood
pub fn working_folder() -> str needs { Rt } {
    if std.os.target() is .Windows { return win_working_folder() }
    ...
}
```

1. The public call stays where it is, with the same name, parameters, `needs` and `fails`. Its first line asks for Windows, and the rest is the code of macOS. For a program the compiler keeps only the branch of its system, also with `--dev`. Write the question into the function itself. Behind a helper, such as `on_windows()`, both branches stay and the build for Windows stops.
2. The code for Windows is a function `win_...` in `windows/`. It is not `pub`.
3. The function of the system is a line in `Rt`, or in `Probe` if the caller holds only that, with `@target(os: "windows")` in front and a name that begins with `win_`. A normal function cannot provide a service, so a service of its own would change the `needs` of every caller.
4. The C name goes into `symbols` of `package.blood`. Everything of kernel32 links by itself. Another library goes into `windows: Link { libs: ["user32"] }`.
5. A type that both systems use has no field of one system, or it has an `Id`, which only the code that made it reads.

If a program for Windows reaches a call that is missing, the build stops and names the function that lacks the first line: `foreign symbol 'sel_registerName' is @target(os = "macos") and reachable on x86_64-pc-windows-msvc (hemoglobine_platform.Gpu.open)`. This is the list of the work that is left. It names one function each time. A call of C without `@target` stops the linker instead, as an undefined symbol. Two kinds need `@target`, because nothing stops them: calls into Objective-C, which Blood replaces by a trap on Windows, and names that Windows has too, such as `open` and `send`. `blood check` looks at none of this. Only a build for Windows does.

### Building for Windows

`blood` 0.0.22 builds for Windows on a Mac. `lld-link` must be in the `PATH`, and the libraries of Microsoft, as `xwin` unpacks them, in the variable `LIB`:

```sh
SDK=~/.local/share/hemoglobine/windows-sdk
export PATH="/opt/homebrew/bin:/opt/homebrew/opt/llvm/bin:$PATH"
# The UI package of game_editor also compiles C code against the SDK.
export INCLUDE="$SDK/crt/include;$SDK/sdk/include/ucrt;$SDK/sdk/include/shared;$SDK/sdk/include/um;$SDK/sdk/include/winrt"
export C_INCLUDE_PATH="$SDK/crt/include:$SDK/sdk/include/ucrt:$SDK/sdk/include/shared:$SDK/sdk/include/um:$SDK/sdk/include/winrt"
export LIB="$SDK/crt/lib/x86_64;$SDK/sdk/lib/ucrt/x86_64;$SDK/sdk/lib/um/x86_64"
blood build GAME.main --target x86_64-pc-windows-msvc -o GAME.exe
```

- Without `LIB` the linker says `could not open 'kernel32.lib'`.
- A program opens a console. With `LINK="/SUBSYSTEM:WINDOWS /ENTRY:mainCRTStartup"` in front of `blood build` it opens none. The flag in `ld_flags` is refused in 0.0.22.
- `llvm-readobj --file-headers --coff-imports GAME.exe` shows the form of the program and each function that it takes from Windows.
- A program needs `VCRUNTIME140.dll`, which comes with the Visual C++ Redistributable. Windows does not have it by itself.

### Vulkan, also on a Mac

Windows uses Vulkan. The same backend runs through MoltenVK on a Mac when selected. The code in `platform/vulkan/` covers device resources, SPIR-V processing, graphics and compute pipelines, command pools, frame submission and presentation. The [offline checkpoint](engine-checkpoints.md) checks the binary layouts and compiled shaders. Window presentation and driver behavior still need runtime checks.

- **The choice is made at the start.** Windows always takes Vulkan. On macOS `Gpu.open` takes Metal, and Vulkan if `HEMOGLOBINE_GRAPHICS` is `vulkan`. If no Vulkan is found, that is a `GpuError` and not a silent Metal. `Gpu.open` is the only place that asks: everything else comes from the `Gpu`.
- **`HEMOGLOBINE_GRAPHICS_DEBUG=1` turns on the validation layers.** Their warnings and errors go to the errors of the program. Without the layers the game does not start and says how to install them.
- **`Id` minus 1 is an address.** There lies a `VulkanDevice`, `VulkanBuffer`, `VulkanTexture` or `VulkanSwapchain`, and `load_struct` reads it. For a sampler it is one word, the `VkSampler`.
- **`tools/vulkan_layouts.py` compares the declarations with the headers of Khronos.** Run it after each change of `structs`, `constants` or the features in `device`. The compiler itself compares only the sizes.
- **The handle says which it is.** The `Id` of a Metal object is an address and therefore even, and that of a Vulkan object is odd. So a call of the graphics begins with `if std.os.target() is .Windows || pass.encoder.is_vulkan() { return ... }`. A program for Windows has no code for Metal. A program for macOS has both, and pays one test of a bit for each call.
- **Nobody links Vulkan.** `VulkanLibrary.open` loads `vulkan-1.dll` on Windows, and on a Mac the loader of Khronos or MoltenVK from Homebrew. So a game also starts where no Vulkan is and can say what is missing, and a game for macOS ships no MoltenVK. MoltenVK calls itself a portability driver, so the loader of Khronos shows it only to an instance with `VK_KHR_portability_enumeration`.
- **A pass writes its calls down.** Blood calls an address that it finds at run time only through an `@indirect` function, and `Rt` can have none, because the callbacks of the sound need `Rt`. So `call_vulkan` hands a list of calls to one function for C, which makes them all. Each entry into that function costs three lookups of values of the thread and a few checks, too much for each draw. So a draw of a `RenderPass` only writes ten words into memory that the frame keeps, and `RenderPass.end` hands them over at once. The compiled code of a trial makes three small copies for each draw. Its time has not been measured.
- **The list lies behind the `Id` of the pass.** A `RenderPass` is borrowed and not `mut` when it draws, and one worker owns it. What a call takes by address, such as a viewport, must lie in the same memory until the pass ends.
- **Each function of Vulkan takes at most eight words**, or a command buffer and three `f32`. Only `vkCmdPipelineBarrier` and `vkCmdWaitEvents` of the Khronos functions take more, and `vkCmdPipelineBarrier2` and `vkCmdWaitEvents2` do their work.
- **Metal orders the passes by itself, and Vulkan does not.** `render_graph` knows what each pass reads and writes. A pass outside of it needs a barrier for everything in front of it. A barrier names no texture, because every texture stays in the layout `GENERAL`.
- **A frame tells the device when it begins and ends.** `VulkanDevice.begin_work` gives it a number, `submit` hands its command buffers to the queue and gives the number to wait for, and `end_work` comes after that. What anybody frees in between lives on until the graphics card is done, as with Metal. An upload of `Texture.write_level` or a new private buffer goes in front of the next `submit`.
- **`submit` takes the drawables too.** It waits until the picture of the window is free, changes its layout, and shows it. A `Drawable` must be drawn into by the same `submit` that gets it.
- **The Y axis of the screen points the other way in Vulkan.** A viewport with a negative height turns it, so no shader changes. Depth goes from 0 to 1 in both.

The Mac cannot prove everything. MoltenVK 1.4.2 gives Vulkan 1.4, but names no extension for ray queries or for mesh shaders, and a graphics card in a PC has memory of its own. Both need a computer with Windows.

## Shaders

New shaders are written in Slang, in `shaders/NAME.slang`. `shader_library` gives Metal its text and Vulkan its SPIR-V. A `.metal` file loads by the same calls as before, and `character_renderer.metal` stays one. `area_fill.slang` is the smallest example, and `flat_renderer.slang` the largest.

In live sessions using a reload worker, a superseded Slang request can stop its compiler during input, output or exit waits. The frame thread checks for stale sources before installing a result. Only successful installations advance `Shaders.revision()`. A GPU installation already in progress can finish, and some callers still compile synchronously.

Mac compilers share a [managed developer cache](guide/picture.md#compile-the-engine-shaders-offline). Each writer checks the current inventory under a lock and reserves space before publishing. The limits are 4,096 files including the lock and pending writes, 256 MiB in total and 512 KiB per entry. Writers can recover interrupted writes and evict the oldest verified engine entries while leaving unrelated files and the legacy cache alone. Packaging writes a separate inventory.

### A file

- `Shaders.precompile` takes a list of names without extensions. `library` takes a single name. `enable_reload()` watches the registered folders. The first folder that has a file of this name decides, so a file of the game wins. If one folder has both, the `.slang` file wins. `Shaders.spirv(name, entry_point)` gives the bytes for Vulkan.
- A file names each engine file that it uses with `#include "camera.slang"`, at the start of a row. The library puts the text there, and only once. `slangc` itself finds no file: it runs in an empty folder, because the cache and the reload would not see a change of what it reads. So an `import` of a file, or an `#include` with a blank in front of it, is an error. The shared files of `Shaders.open` go only before `.metal` files.
- An entry point has `[shader("vertex")]`, `[shader("fragment")]` or `[shader("compute")]` in front of it. The library compiles each one alone. A pipeline finds it by its plain name, also when two of them have helpers of the same name.
- `samplers.slang` has a function for each way to read a texture with a filter. A new sampler goes there. `fullscreen.slang` has `full_vs`, the triangle over the whole picture. It stands alone, because each file that includes an entry point compiles it.
- The character renderer uses `camera.metal`. Keep the camera transforms, fullscreen triangle and color conversion there in sync with `camera.slang`, `fullscreen.slang` and `color_space.slang`.
- The structs of Blood come through `platform.ShaderHeader`. Its field `slang` stands before the `.slang` file, and `text` before the `.metal` file. Both take `platform.shader_struct<T>()`. The library checks the size of each struct again in the Metal text. No struct of `ShaderData` has a gap, so an equal size means equal places.
- Write helpers as `[ForceInline]`. Without it Slang puts all slots into a struct in the memory of the thread.
- Use `SV_VulkanVertexID` and `SV_VulkanInstanceID`. They count as `[[vertex_id]]` and `[[instance_id]]` do. `SV_InstanceID` leaves out the first instance of the draw.

### Slots

A slot is declared at the level of the file, never on a parameter of an entry point. The number for Metal and the binding for Vulkan are the same. Buffers and textures use the same numbers on Metal, so each kind has its own set on Vulkan.

| What | Declaration | Metal | Vulkan |
|---|---|---|---|
| Constants | `platform.slang_constants("View", "view", 0)` writes `[[vk::binding(0, 0)]] ConstantBuffer<View> view : register(b0);` | `buffer(0)` | set 0 |
| Rows | `platform.slang_buffer("Line", "lines", 1)` writes `[[vk::binding(1, 0)]] StructuredBuffer<Line> lines : register(t1);` | `buffer(1)` | set 0 |
| Texture | `platform.slang_texture("Texture2D<float4>", "tints", 2)` writes `[[vk::binding(2, 1)]] Texture2D<float4> tints : register(t2);` | `texture(2)` | set 1 |
| Depth map | `platform.slang_texture("DepthTexture2D", "sun_map", 3)` writes `[[vk::binding(3, 1)]] DepthTexture2D sun_map : register(t3);` | `texture(3)`, as `depth2d` | set 1 |
| Sampler | `platform.slang_sampler("SamplerState", "smooth", 0)` writes `[[vk::binding(0, 2)]] SamplerState smooth : register(s0);` | `sampler(0)`, with `RenderPass.set_fragment_sampler` | set 2 |
| Target of the pass | `[[vk::input_attachment_index(0)]] [[vk::binding(0, 3)]] SubpassInput<float4> tint_below;` | `color(0)` | set 3 |

- The header writes a slot whose number is a constant of the module. A texture that `shader_library.begin_fullscreen_pass` binds by its order has no such constant, so its slot stands in the `.slang` file itself.
- Without `register` Metal takes any free number and nothing says so. Without `vk::binding` the compiler stops with an error.
- A storage texture (`RWTexture2D`, `WTexture2D`) ignores every number on Metal. It takes the first free texture number in the order of the declarations. Every texture of the whole file counts, also those that the entry point does not use, so a new texture anywhere changes the number. In a file with many of them write into a buffer, or use a fullscreen pass. Look at the Metal text in the cache before you bind one.
- The shader pack compares the resource class and slot number of each Metal entry point with its SPIR-V counterpart. It rejects duplicate slots inside one entry. The check does not inspect what the application binds at draw time.
- Metal gives the vertex and fragment functions separate slots. Slang initially assigns Vulkan descriptor sets by resource class as in the table. Before pipeline creation, the Vulkan backend remaps the resources of each function into consecutive bindings in its own set. The vertex function uses set 0 and the fragment function uses set 1. Compute uses set 0 by itself.
- A vertex buffer and a fragment buffer can therefore use the same original number for different data. The engine also reserves separate push constant ranges for the two stages when a storage buffer needs an offset.
- The lake corners and the rain or snow use vertex buffer 4. Both pipelines use fragment buffer 1 for the sky colors.

### Layouts

- Structs of Blood lie equally on both targets, because SPIR-V is made with `-fvk-use-scalar-layout`. The Vulkan device needs `scalarBlockLayout`, and `spirv-val` needs `--scalar-block-layout`.
- Never put a `float3` into a constant buffer: the next field lies at 16 on Metal and at 12 on Vulkan. `ShaderData` refuses it.
- Write a matrix as `float4 name[4]`, as the headers do.
- Give a row of several words a struct, such as `VertexWords` in `models.slang`. With a buffer of `uint` and an index `first + 3` the graphics card adds in 32 bits for each read, and the code of a vertex shader grows by a sixth.

### What works on one target only

These come from trials with Slang 2026.24.2 on an M5. SPIR-V was checked with `spirv-val` and never ran.

| What | Metal | Instead |
|---|---|---|
| `AppendStructuredBuffer` | Binds the wrong buffers without a word | `RWStructuredBuffer` and an `Atomic<uint>` in the arguments of the draw |
| Size of a compute group | The Metal text does not hold it, and `ComputePipeline.threads_per_group` gives another one | The caller passes the numbers of `[numthreads]` |
| Samplers in the shader | `SamplerState { Filter = ... }` is refused | `__target_switch` with `__requirePrelude("constexpr sampler ...;")` and `__intrinsic_asm "$0.sample_compare(name, $1, $2)"` for Metal, as `samplers.slang` does |
| `Gather` on a `DepthTexture2D` or a `DepthTexture2DArray` | Does not compile | `__intrinsic_asm "$0.gather(name, $1)"` for Metal. On an array the layer follows as `uint($2)`, in `sample_compare` too |
| `Texture2D all[]`, `ResourceDescriptorHeap` | Does not compile | `DescriptorHandle<Texture2D<float4>>` in the rows of a buffer, 8 bytes on both targets |
| `RayDesc` beside a `DescriptorHandle` | Does not compile | Declare the struct with `__requirePrelude` |
| `RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH` | Ignored without a word | `accept_any_intersection(true)` in a function for Metal |
| `InterlockedMax` on `uint64_t` | Does not compile | `atomic_max_explicit` through `__intrinsic_asm`. The M1 has no such call |
| `WaveMatch`, `WaveMultiPrefixSum`, `WaveActiveAllEqual`, `WaveClusteredSum`, `[WaveSize]` | Missing | Other wave calls work |
| `AllMemoryBarrier`, `DeviceMemoryBarrier` | Each thread of the group must reach it | Never inside of a branch |
| `SubpassInput<uint>` | Works, but its SPIR-V is not valid | `SubpassInput<uint4>`, at the level of the file |
| Reading a target where fragments overlap | Each fragment sees what the one before it wrote, also inside of one draw | On Vulkan one of the three ways below |
| `[SpecializationConstant]` | `platform` cannot load such a function yet | |

The engine uses dynamic rendering on Vulkan. It rejects `SubpassInput` at pipeline creation. Metal selects `decal_fs` and `ui_fs`, which read color attachment 0. Vulkan selects two entries with no input attachment.

- `decal_blend_fs` writes premultiplied linear RGB and coverage. Its sRGB target is another view of the RGBA8 tint bytes. The fixed blend reads the destination in linear light, blends in draw order, and encodes the result as sRGB. `PremultipliedRgb` preserves the shine or glow stored in destination alpha. The graph tracks both views as the same tint resource.
- `ui_blend_fs` uses the same alpha blend as Metal. The luminance dim and custom icons that read the background receive mid grey on Vulkan. All other built-in UI kinds are independent of the background color.

A storage texture that a shader only writes is a `WTexture2D` with `.Store` and a `[format("rgba16f")]`. An `RWTexture2D` costs a fence at each write on Metal.

### The compiler

- The engine is checked with Slang 2026.24.2. `shader_library` takes `slangc` from `SLANGC`, then from the `PATH`, then from `~/.local/slang/bin`.
- What it writes lies in `~/Library/Caches/hemoglobine/shaders`, under a hash of the options, the entry point and the whole source, the version of `slangc`, and a hash of the content. A damaged file does not fit its name, so it is compiled again. Any number of programs can use the folder at once. If it cannot be written, each start compiles again. The Windows equivalent is `%LOCALAPPDATA%/hemoglobine/shaders`. Without a working compiler, the cache may hold the only available copy of a shader.
- Preview disk usage with `python3 -I tools/shader_cache.py --keep out/PACK/compiled_shaders`. Repeat `--keep` for each active project. The default target is 256 MiB and the tool retains at least 30 days of recent files. It ignores links and unknown filenames. Only `--apply` removes old entries from the legacy folder. Mac compilers share the [managed cache](guide/picture.md) and can reclaim their own entries during writes. The supplied packs are read-only.
- Without `slangc` the cache answers for each source that it knows. For another one `Shaders.library` fails and says what to install.
- An error names the `.slang` file and its row, also when the compiler of Metal finds it. A running game keeps its last good shader.
- In a development build or an editor connection, `App.new` starts watching before compilation. Every half second the watcher checks modification and metadata change times, file identity and size, including while the editor holds an offscreen game. It scans changed shader directories for added sources and includes. A missing file triggers one change and a later replacement triggers another.
- Room with `--develop` and live editor sessions for Room, `rules_game`, Level Editor, Forest, Mountains, Hills, Hello, Outpost, Crates, Country Roads, Driving, Tactics, Short Story and Widget Gallery can use a reload worker. It reads sources and includes, compiles Slang, and on Metal prepares the library and all existing pipeline states in private storage. After compilation it reads the dependencies again to catch intervening changes.
- The frame loop watches file metadata and installs at most one library between frames. It discards obsolete answers and checks the file metadata again before publication. A new pipeline registration during compilation causes a retry. A compile failure keeps the last good library and slots. Each library swaps as a group. An edit to a shared include can reach several libraries on different frames.
- A newer edit cancels the old generation. The launcher checks cancellation while waiting on compiler pipes and process exit. Slang calls retain a ten-second deadline and up to one second of grace after forced exit. A file read, cache access or driver call already in progress can delay shutdown. The device and installed pipeline lists must outlive the worker.
- For a simple loop, use `App.run_frames` as in Level Editor. Use `App.run_frames_with_workers` when you need to reserve threads for saving or streaming. Its shutdown callback must finish pending saves and stop the other workers before any joins. See Short Story and Hills for examples. Without a spare worker, the loop checks one library per turn synchronously and rechecks its input before installation.
- For a custom loop, call `Shaders.reload_worker()` after enabling file watching. Run `worker.run()` inside a fork scoped to the live loop, call `poll_reloads` before each frame and keep the regular `reload_changed` call. Stop all workers before joining the fork and call `finish_reloads` afterward. See `samples/room/main.blood` for the order with the save worker.
- The ways around in the table use calls that are internal to Slang. Check them again before you take another version.

### In an app

Another Mac has neither `slangc` nor the cache, so an app holds the compiled text of its Slang shaders. No `.slang` file needs a `.metal` file beside it.

- `tools/app.sh` builds `mac_app.main` and uses the same packaging steps as `make_app`. When given `--compiled-shaders DIR`, the command line copies the matching precompiled Metal and SPIR-V files without running the program. With a quality profile it verifies the installed pack against both the engine and the installed sources before signing. Without a supplied pack, both paths start the program once inside the new app with `--pack-shaders` if the app holds a `.slang` file. Only the program knows the whole source, because the structs come from its Blood code. `App.new` then starts no game: it opens no window, no GPU and no sound, writes both targets into the folder `compiled_shaders` beside the other files of the app, and ends the program with 0. If a shader does not compile, the program says why and ends with 1, and there is no app. There is none either if the folder is missing after the run, because a program that does not know the word can end with 0 too. Packing needs `slangc` or its cache. Outside of an app `--pack-shaders` is an error.
- `Shaders.pack(names, folder, target)` writes, and `Shaders.use_packed(folder)` reads. An app looks into its own folder first, then for `slangc`.
- A file is called `KEY-HASH.metal`. `KEY` is the hash of the options, the entry point and the whole source, as in the cache, and `HASH` is the hash of the content. So a text that does not fit the program or the `.slang` file, or that is damaged, is never used. The app keeps its `.slang` files, because the library needs them to find the key.
- `KEY-HASH.spv` is SPIR-V in the same folder. `Shaders.pack` writes it for the target `.SpirV`, and `Shaders.spirv` reads it. `--pack-shaders` and the offline compiler call `Shaders.pack_for_app`. Both read back every entry point for both targets using the keys and file checks of the player.
- Packing knows the shaders of `App.new` and those in `AppConfig.shader_files`. A game that gives another `.slang` file to `Shaders.precompile` later names it in `shader_files` too.
- `--pack-shaders` does not run the compiler of Metal. A fault that only that compiler finds shows at the first start, as before.

## Names of shared files

One worker at a time changes these, in the order of the plan: `docs/modules.md`, `package.blood`, `workspace.blood`, `modules/foundation/platform/{graphics,system_calls,metal/metal}.blood`, `modules/rendering/flat_renderer/renderer.blood`, `shaders/flat_renderer*.{slang,metal}`, `modules/sound/game_audio/player.blood`, `apps/game_editor/{root,state,panel}.blood`.

An iteration that adds a module or a dependency writes the needed rows for `docs/modules.md` into its commit message. The person who merges puts them into the tables.

## Checkpoints

`tools/check_offline.py dd4ca6c3` checks a clean checkout against the end of wave 0. It checks the protected paths, compiles the workspace and the shaders, runs the scene and room asset readers and builds every app and sample in turn. It never starts a sample, an editor or a server. Each run leaves its commit, its results and the individual logs in a fresh folder under `out/offline-*`.

Pass `--windows-sdk "$HOME/.local/share/hemoglobine/windows-sdk"` to link the AI sample for Windows too. The linker must be on the path. Pass `--check-only` to skip the native app and sample links. These checks leave picture quality, frame times, audio and input unmeasured.

`tools/checkpoint.sh 0 --against COMMIT` plays the samples without a window, before and after, and compares the pictures. It writes the times of each part of a frame with all workers and with one.

## Bounced light in levels

Level games request a player-centred field at Scene, High and Highest. The Light panel previews and stores zero, one or two diffuse bounces. An explicit `Renderer.build_probes` grid can stay fixed, as in Room with `--bounce`, or follow the focus. See [Bounced light](guide/picture.md#bounced-light) for settings and limits.

[Majercik et al.](https://research.nvidia.com/publication/2019-05_dynamic-diffuse-global-illumination-ray-traced-irradiance-fields) describe the visibility weights. [RTXGI 1.1](https://developer.nvidia.com/blog/nvidia-rtxgi-1-1-with-unreal-engine-4-support/) describes scrolling and relocation. The engine traces 64 deterministic directions per point and optionally a second cosine-weighted ray at each hit. The six signed lobes keep two distance moments. Unused colour and depth channels carry the relocation offset. Buffer 30 includes the wrapped storage origin, shared by compute and all readers. The pass writes textures 0 and 1, sampled at 42 and 43.

Newly exposed slabs and a pending slice of moving geometry or lamps update together. A sky change, mode switch or standalone picture fills the field. The grid budget, clearance and relocation range have no source. Both software traversal and Metal queries shade the same retained opaque geometry. Texture maps, glass, masks and custom draws stay outside the trace.
