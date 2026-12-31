# Modules

A module is one folder with one concern. The folder name is its namespace. The folder lies in a group, for example `modules/rendering/camera`. The group is only for finding a module: code writes `camera.Camera`, without the group.

## Rules

1. A module uses only modules that stand above it in the tables. So a core module never uses a common one, and a common one never uses a genre one. `tools/modules.py` refuses anything else.
2. There is no engine object, no base class, no object tree and no event bus. A module gives plain values. The game owns them and calls them.
3. A module never calls the game back. It returns what happened, and the game decides what that means.
4. The game brings its own types. A module asks them only for what it needs, through a small trait.
5. Rules and rendering never share a module. The rules of a module run without a window.
6. A module that a game does not call costs nothing. A warm module allocates nothing in a frame.
7. Only `platform` talks to macOS.
8. A person is an id. Each module keeps its own record for that id. There is no common character type. `turns`, `squads`, `turns_screen`, `animals`, the riders of `vehicles` and the follow order of `companions` take the id type of the game. The other modules take the plain index.
9. Two modules of game rules know each other only through a trait of `interfaces`. For example, `combat` knows a `Damageable`, but not `health`.
10. Time comes in seconds, and random numbers come from a generator or a seed of the game. No module knows a step rate or picks a seed of its own.
11. Each state can save itself as a plain struct.
12. A switch that only one game needs shows a wrong split. Move the split, and do not add the switch.
13. A name says what the thing is, in the usual words of game development. Shorten nothing that a new reader must guess.
14. A world may lie anywhere, also at negative x and z. `interfaces.Grid.origin` is the corner with the smallest x and z. `landscape.HeightGrid.centered` lays a terrain around 0. Only the backdrop of `landscape`, `landscape_view`, `water_view.Surface`, `plants.plant_groves` and the ambient field of `game_audio` start at x 0 and z 0.
15. A question about the ground that several modules ask stands in `interfaces`. A module keeps an own trait only for what no other module asks.

## Folders

A group holds modules of one subject. It says nothing about which module may use which: the tables below do. A new module needs a place here too, and `tools/modules.py` checks it.

| Folder | Modules |
|---|---|
| `modules/foundation/` | `platform`, `checksum`, `interfaces`, `geometry`, `rand`, `easing`, `curves`, `format`, `polygons`, `spatial_index`, `copy_on_write`, `file_watch`, `saved_files`, `data_tables`, `asset_cache` |
| `modules/app/` | `application`, `frame_loop`, `timing`, `fps`, `settings`, `controls`, `save`, `localization`, `game_log`, `debug`, `replay`, `harness`, `inspection`, `agent_protocol`, `game_art`, `web_package`, `edit_history`, `code_view`, `workbench`, `game_rules`, `goals`, `rules_game`, `clip_corrections`, `rig_clips` |
| `modules/rendering/` | `camera`, `camera_rig`, `shader_library`, `resolution_scale`, `shadows`, `lighting`, `atmosphere`, `skylight`, `environment_light`, `models`, `model_renderer`, `glb`, `probe_light`, `volumetric_fog`, `character_renderer`, `halftone`, `render_graph`, `flat_renderer`, `line_renderer`, `tile_streaming`, `portrait`, `effects`, `effects_view` |
| `modules/characters/` | `body_measure`, `armature`, `skeleton`, `ik`, `grip`, `contact_sheet`, `animation`, `authoring`, `animation_check`, `clip_editor`, `compendium_run`, `compendium_animal`, `gait_editor`, `compendium_hand`, `first_person_reload`, `corpse_slide`, `ragdoll`, `character_animator`, `motion_capture`, `character_mesh`, `appearance`, `locomotion`, `retarget`, `stage_character`, `long_bodies` |
| `modules/sound/` | `mixer`, `acoustics`, `game_audio`, `music`, `radio` |
| `modules/interface/` | `game_ui`, `fonts`, `widgets`, `hud`, `world_markers`, `indicators`, `minimap`, `brand` |
| `modules/screens/` | `menus`, `dialogue_screen`, `inventory_screen`, `stats_screen`, `turns_screen`, `journal_screen`, `map_screen`, `rest_screen`, `music_screen`, `radio_screen` |
| `modules/environment/` | `time_of_day`, `landscape`, `landscape_view`, `ground_view`, `water`, `water_view`, `plants`, `plants_view`, `weather`, `weather_view`, `roads`, `fire`, `fire_view` |
| `modules/scenes/` | `scene_files`, `object_relations`, `levels`, `level_editor`, `level_editor_view`, `level_commands`, `placed_objects`, `static_world`, `world_builder`, `ground_plan`, `earthworks`, `level_builder`, `scene_checks`, `house_generator`, `interiors`, `grid_placement`, `street_grid`, `power_grid` |
| `modules/physics/` | `collision`, `rigid_bodies`, `cloth`, `character_controller`, `walker`, `destruction`, `ropes`, `vehicles`, `vehicles_view` |
| `modules/ai/` | `pathfinding`, `navigation_mesh`, `world_navigation`, `crowds`, `traffic`, `perception`, `utility_ai`, `behavior_tree`, `squads`, `npc_schedule`, `companions`, `animals`, `jobs` |
| `modules/battle/` | `combat`, `waves`, `traps`, `turns`, `command_queue`, `fog_of_war`, `fog_of_war_view`, `scope`, `scope_view` |
| `modules/survival/` | `health`, `needs`, `stats`, `rest`, `status_effects` |
| `modules/items/` | `inventory`, `item_condition`, `dropped_items`, `loot`, `crafting`, `gathering`, `interaction` |
| `modules/story/` | `dialogue`, `dialogue_editor`, `talks`, `quests`, `barks`, `journal`, `thoughts`, `thought_editor`, `map`, `cutscenes` |

## Tables

A new game needs the core modules. Take the others one by one when the game needs them. `tools/modules.py` reads the three tables in this order as one. The column Uses must name exactly what the code uses.

### Core: `application` and what each game needs beside it

| Module | Concern | Uses |
|---|---|---|
| `platform` | macOS and Windows platform layer with Metal and Vulkan, the format and white level of the window's display, buffers and textures with one owner and a `BufferRef` or `TextureRef` for each other place, array, cube, volume and multisampled textures, views of their mip levels and slices, BC formats, samplers, the smaller mip levels of a picture, uploads into private memory, a frame that many workers record, a render pass that many workers record, upload memory for each worker and frame, the queue of the frames that the GPU still draws, GPU time of each render pass and compute pass, render and compute pipelines that take a new shader, compute passes, draws and dispatches from an indirect buffer, fences, window, keyboard, mouse, all gamepads with mixed rumble, one sound output that asks for blocks on its own thread, takes the length of its buffer from the game and counts its gaps on macOS, sound files read in the background, a decoder of its own for Ogg Vorbis on macOS, the files of the app, the folder for saves, the languages that the player prefers, memory and CPU usage, a program that runs to its end, the file of the running program, a second owner of the queue of a `Gpu`, and the values of the environment | |
| `game_log` | Recent log events with source and object links, a compact log file with levels, and the previous run beside it. It tells if the last run crashed, and finds the crash report of macOS | `platform` |
| `file_watch` | Tells which files changed, so that a game can load them again while it runs | |
| `saved_files` | The record of what the engine has saved in a project: a copy of each file. It finds the files that somebody has changed, added or removed outside of the editor, and compares the recorded bytes with the current file. The Problems panel can accept or take back a file or a contiguous group of changed lines. Both versions are checked again before writing. What it replaces is kept. The editor, the server of an agent and a running game save at the same time, so a lock of the system guards the record | |
| `timing` | Fixed time steps at a rate that the game picks, a time scale, a freeze and a slow motion for a time, per-frame dropped time, the time that a frame takes from a running, stepped or held clock, frame pacing, a cooldown, the count of beats at a time, and `Stepped`, a value that lies between two steps. `RoundRobin` takes the things of a list in turn, and `PacedCount` and `PacedQueue` show things that came in a heap one after the other | |
| `frame_loop` | The frame loop of a window: two frames in flight, display sync, a pause while the window is hidden, a frame rate limit, errors of the GPU | `platform`, `timing` |
| `settings` | Player settings including accessibility options and [graphics options](guide/picture.md#graphics-options-for-the-player) that a game picks from a ready set, name, kind, default value, a file in a folder that it makes | |
| `interfaces` | Traits that let modules know each other: `Damageable`, `Actor`, `ActionSpender`, `ItemOwner`, `ValueSource`, `StimulusSource`, `Terrain` with height, slope, water height and ray distance, `SurfaceKinds`, `BlockedCells`, `RayTest`, `Navigator`, `Shape2D`, `StreamOutput`, `SphereTouches`, which answers where a sphere touches the world, and `WorldQueries`, the questions that each world answers: ray, all hits of a ray, moved shape, overlap, nearest place to a point, free space around a shape and ground below a point, with layers, and `QueryShape`, `SolidShape`, `WorldHit`, `NearestPoint` and `Clearance` for them. `StateSink`, which takes the numbers of a state one by one with all of their bits. The cell grid, and `FlatGround`, a flat terrain for a game with no hills | |
| `data_tables` | JSON data tables, with errors that name the file and the key. A table reader refuses a wrong type and a key that nothing reads, and reads the ids of a game as its own enums. `TableFile` holds one parsed file for several readers | |
| `controls` | The actions of a game and their bindings to keys, mouse and gamepad: contexts on top of each other, pressed, held and repeated actions, presses that wait for the next fixed step, axes, labels for the device in use, a file of the player's own bindings, a pointer that a stick moves, a button that tells a tap from a hold, and the menu actions that every screen of the engine takes. `scroll_with_stick` turns the wheel of the mouse | `data_tables`, `platform` |
| `rand` | Random number generators, and hashes that give each name a fixed number | |
| `geometry` | Small maths that all modules share: angles and directions, a turn with a limit, the point of the compass, cells around a centre in a spiral, the rotation of a thing that lies on a slope, ranges, interpolation, smooth steps. `RingSearch` finds the first place that fits on rings around a point. `approach_or_snap` moves a point by at most a step, and `keep_spacing` pushes it off another one | |
| `polygons` | 2D geometry: point in polygon, distance, clipping by polygons and boxes, soft lines with few points, rounded corners, circles, the outline of a line with a width, its sides as walls with round or open ends, triangulation, fast lookup, the points of an arc, a spiral, a rounded rectangle and an SVG path, places at an even distance along a line, a line that sways to its sides, and lines that hatch a polygon. `cover_strip` gives a strip that covers shapes with fewer empty pixels than their box | |
| `format` | Display names, letters for a number, lists of words, path components, numbers, distances, durations, ages and clock times | |
| `checksum` | 64-bit FNV-1a for checking file contents, and `StateHash`, which takes the numbers of a state and gives one number for all of them | `interfaces` |
| `save` | Versioned save slots with state checksums, in-memory upgrades, per-slot refusal reasons and protected autosaves. A worker reads and writes one game struct per slot. `DataFile` is one small file outside the slots, `ScoreTable` holds the best scores, and `IdList` is a list with ids that stay. A saved row carries the id of its table row. `EncodedState` holds a state of any type | `checksum` |
| `mixer` | A bus hierarchy for streaming and spatial sound, with virtual voices, distance and Doppler, headphone filters, delay and convolution reverb, ducking, a channel for raw speech and sample-accurate scheduling | |
| `acoustics` | Rooms and openings, sound absorption by walls and the path around a corner | `interfaces`, `mixer` |
| `game_audio` | Loads and synthesises sounds, controls moving voices, streams, loops, speech in pieces and layered playback, reports beat events, applies the room response, gives a stream the wavering speed of a worn machine, recovers the audio device, makes the output buffer longer after gaps and measures what each block of sound takes. `OutputDelay` measures the time from a call to the device, and `LoudnessReport.describe` puts the loudness into words | `acoustics`, `format`, `interfaces`, `mixer`, `platform`, `rand` |
| `fonts` | Font reader, fallback fonts for characters that the main font lacks, rasteriser, glyph atlas that drops the rows of glyphs which no frame has used for the longest time, and `Face.print`, which gives a text as rows of signs for the lettering of `halftone` | |
| `body_measure` | Reads the skin of a body mesh with its bone weights, and fits a capsule, or as many as it needs, to a part of that skin | `data_tables` |
| `armature` | A skeleton as data: bones, joint limits, poses from angles, mirror, proportions, joints moved to the places of a mesh, sites such as a mouth. Measures the capsules and the soles of a body from its mesh | `body_measure`, `data_tables` |
| `ik` | Goals, looks, contacts, balance and collision between capsules. A solver for one pose, a solver for a whole clip, a fast solver for one limb | `armature`, `body_measure` |
| `grip` | Props with shapes, points and grips. Fingers that touch a grip point or close until they touch, and gestures of an empty hand. `hand_ball` measures the ball around a hand from the skeleton, and `Prop.stick` the rounded stick around a prop from its shapes | `armature`, `data_tables`, `ik` |
| `contact_sheet` | Pictures without a graphics card: capsules, blocks, triangles, several views in one picture | `armature` |
| `animation` | Clips of joint angles, events, root motion, blend spaces, masks, layers, a state machine, inertialization, pose warping (stride, direction of travel, slope and the lean of a turn), clips played by distance, warp windows that end the root motion on a target, foot IK, aim, recoil, the view of the first person, a soft strap that hangs between two points of a prop, simulated as a chain that collides with limbs and the prop. `Clip.time_in_stride` gives the time of a gait clip for a stride phase and a duty factor, so that the clip lands its foot when the walker does | `armature`, `body_measure`, `data_tables`, `ik` |
| `authoring` | Goals and contacts in time become clips: key poses, timing by a style, the solver over the whole clip | `animation`, `armature`, `data_tables`, `grip`, `ik` |
| `animation_check` | Says whether a clip is solved, and names each hold that the body cannot meet. Measures the speed of the joints and plays the clip back against its holds. It also measures the moments of a character in a game: `motion_faults`, the faults of its kind of gait (`GaitKind.faults`), of a body that lies still (`lying_faults`), the carrying knee and how far the hips move | `animation`, `armature`, `body_measure`, `ik`, `rand` |
| `compendium_hand` | Measures each hand, its palm, digit axes and pad radii for the compendium | `armature`, `body_measure`, `data_tables`, `grip` |
| `compendium_run` | Solves walking and running from the measured rig, the compendium tables, the contact schedule and the full-body pose. Exports the 22 body markers for offline checks | `animation`, `armature`, `body_measure`, `compendium_hand`, `data_tables`, `grip`, `ik` |
| `clip_editor` | The work of a person on clips, without a window: the clips of a folder of assets with their state, playback, keyframes, the handles on the body, undo, approval, saves, and the solved clip for the game. It puts its work into a list of jobs that any thread can do. It also writes and checks the record that says from which sources a built clip came | `animation`, `animation_check`, `armature`, `authoring`, `compendium_run`, `data_tables`, `ik`, `saved_files` |
| `clip_corrections` | The corrections of measured clips: offsets on joint axes that a person adds to a clip of the compendium, with the digest of the sources that they were made for, the merge into a rebuilt clip, and the desk that holds the correction of the clip that a person has chosen | `animation`, `armature`, `clip_editor`, `data_tables`, `saved_files` |
| `first_person_reload` | A change of the magazine seen from the eye of the player. The rules of the animation compendium give the times, the speed and the ways. The solver of the engine puts both hands on their places inside the limits of the joints. A search finds the stance, the tilt of the gun, the hold and the way, so that no hand goes into the gun and nothing covers the point of aim | `animation`, `armature`, `body_measure`, `authoring`, `compendium_hand`, `compendium_run`, `data_tables`, `grip`, `ik` |
| `corpse_slide` | A body that dies in a recorded fall slides on from the hit and rests on the real ground. It never changes the fall: it moves, turns and tilts the body as a whole. Up to eight points of the body stay out of the walls, the body turns until it lies along the first wall, and it tilts with the ground by at most 20 degrees. After 0.25 seconds without motion it rests for good and asks the world nothing more. 48 bodies lie at once, and a new one takes the place of the oldest. A body that falls limp belongs to `ragdoll` | `animation`, `armature`, `data_tables`, `interfaces` |
| `ragdoll` | An active ragdoll: a shove, a fall and a limp body move by physics, and motors pull the body to its animated pose with a strength for balance, legs, trunk and arms. It solves the motion on the joint angles of the skeleton, so no bone changes its length and no joint passes its limit. The parts of the body meet the world and each other, and a body at rest sleeps. A step allocates nothing once its lists have grown | `armature`, `body_measure`, `interfaces` |
| `character_animator` | The finished pose of a person or an animal from one request in each step: position, facing, velocity, stance, aim, look, actions, held props and contacts. It runs the states and clips, turns in place, puts the feet on the ground, keeps hands and feet on places that move, keeps the hands and a held weapon out of the walls that `Ground.find_walls` tells, and gives back the pose in the world, the root motion, the events, the place of each prop and what each hand and the weapon have done at a wall. A push, a fall and a death run through `ragdoll`: `push`, `go_limp` and `get_up`. `ClipPlayer` plays one clip at a time without a state machine, and a body that has no clip of its fall drops with `ClipPlayer.go_limp` and `ClipPlayer.fall`, or hangs from a hand or a shoulder with `ClipPlayer.hang`. It is for the view from outside | `animation`, `armature`, `body_measure`, `compendium_run`, `data_tables`, `grip`, `ik`, `interfaces`, `ragdoll` |
| `motion_capture` | Records world joints, ground heights and active tracks after each animator step for the compendium checks | `animation`, `armature`, `character_animator`, `compendium_run`, `data_tables` |
| `models` | `.body` models, their levels of detail, and texture coordinates for a model that has textures. A subdivided model names its coarse mesh. `SurfaceBatch` collects rectangles, boxes, beams, discs, rings, cylinders, patches and worn dashed lines while a game runs, and makes one model with one part for each material, or cuts them into square tiles that the renderer can skip. `Model.find_windows` joins the glass triangles of a model to panes and windows, each with a fixed number for a light behind it. `WeldedMesh.find_creases` gives the sharp edges of a mesh as lines. `Model.from_triangles` and `Model.from_lines` make a model in code, and `Model.split_edges` cuts one finer, so that a shader can bend it. `PieceDamage` keeps which walls the instances of a level have lost and tells a shader which pieces are gone and which rubble shows | `rand` |
| `skeleton` | `.bdc` rigs, clips, and poses for jointed models, from clips or from the places of the joints. Step keys of a clip hold a position or a rotation and switch without a blend | |
| `character_mesh` | Bare bodies as skinned meshes in four levels of detail, sliders for height, build and face, clothes that follow the skin, skin hidden under clothes, imported glTF and FBX skins with named clips, named materials and shape deltas. `RigSkin` binds any rigid or skinned mesh to a skeleton, and `RigSkin.place` gives the place of one bone for gear that hangs on it. A copy can override one material by its name. `Surface.cut` takes a part of a body, such as a hand, for another body. `light_color` and `screen_color` turn the colour of a screen into linear light and back | `armature`, `body_measure`, `data_tables`, `models`, `skeleton` |
| `retarget` | Plays a clip on a body with other bones and other lengths: a table of bones and lengths, goals for the hips, chest, head, hands and feet with the root of the clip applied, a clip as a layer over another motion, a clip that takes the whole standing body with its steps, while the chest may face another way than the legs (`add_whole_body`), knees that keep to the front, hands that find the face, mirrored clips. `Retargeter.sample_gait` blends gait clips in step with feet that another system moves, and gives the hips, trunk, pelvis, chest and arms. A released prop falls and lies on its side beside the body, and a muzzle stays above the ground. Wrists and elbows stay out of the trunk (`TargetBody.trunk_half_width`, `trunk_half_depth`, `arm_radius`), a layer replaces the look of the head by its head weight, and knees, toes and palms that rest on the ground in the clip rest on it on the other body too. `PropSwap` reads the moments of a changed prop from the events of a clip, `Container.place_at` moves the prop into a pocket or a pouch and a new one out of it, hidden while the hand is inside, and `Retargeter.keep_prop_out_of_trunk` keeps a carried prop clear of the trunk and the clothes. `Retargeter.carry_to_container` joins them for the whole way from the well to the container and back. The hips of a gait keep the distance that they have in the clip to the height that the legs allow (`GaitPose.below_highest`) | `animation`, `armature`, `data_tables`, `geometry`, `ik`, `skeleton` |
| `stage_character` | An imported character on a timeline: `Stage.prepare` takes its rig and its keys, `Stage.frame` gives place and pose for any time, as a pure function. The way between the keys is smooth. With a stride length one loop of the clip covers exactly this distance. Planted feet stay, the old clip moves on during a crossfade, and a look at a point or in a direction is shared by eyes, head, chest, hips and feet. A body without two human legs plays its clips and moves, and `Stage.limits` says what it does not do. It draws nothing | `animation`, `armature`, `character_mesh`, `retarget`, `skeleton` |
| `fps` | Frame counter: frames per second and the longest frame | |
| `resolution_scale` | The sizes for a display, full screen or in a window, and the render scale, fixed or by a target frame time | `platform`, `settings` |
| `time_of_day` | Gregorian dates, repeating day clocks, the next time of a daily hour, hour and sun position. `Calendar` is a short year of four seasons, with an event at the end of each day and at each new season. `Day.sun_direction` is the way to the sun | |
| `camera` | Camera, a shake in degrees, frame constants, the matrix of the last frame and a jitter below a pixel, frustum culling, the ground point and the grid cell under the mouse. It says whether a thing or its shadow can be in the picture, and how far a flat picture must come out of the ground before it | `interfaces`, `platform` |
| `shader_library` | Loads shader sources in Metal and in Slang, or only in Metal for a game that writes its libraries in it, compiles Slang to Metal and to SPIR-V with a cache on disk, loads changed ones again, draws fullscreen passes, names the targets of solid surfaces | `file_watch`, `platform` |
| `game_ui` | Canvas with SDR and linear HDR blending, shapes, panels of frosted glass over a blurred world, text that stays sharp when it turns or grows, text with a halo, line breaks, cards, text input, scrolling, hover states, key icons, tweens, and buttons and dials that move like real ones. The shape of a screen: its input, its area, its fade, the focus for keys and gamepad, and the stack of open screens. Layers that draw over each other, a layout by content, and a size of the interface that the player sets. `ShapeMesh` builds pictures from shapes with a soft rim, lines whose width changes, and round bodies that a shade of the game lights. `MeshCache` keeps such pictures by a key. Soft shadows, inner shades, round bars and the pictures of the pointer. `WordFlow` wraps words with a separator, `TextPiece` centers pieces in styles of their own, and `ScreenSwitch` opens a screen after another one has closed. `DottedIcon` draws a small picture of dots from a text of strokes | `controls`, `fonts`, `geometry`, `platform`, `polygons`, `settings`, `shader_library` |
| `debug` | For development: a panel of live values with buttons, sliders and lines of text, and a profiler. The profiler measures the time and the memory allocations of named parts of a frame on the CPU, takes the GPU time of each render pass and compute pass and the time that each worker recorded, and draws both as a table. On request it records the last 2,048 times of each processor part and answers with their mean, P50, P95, P99 and worst time, or writes them as a CSV table. It also keeps the bounded history of streaming memory that the editor draws | `game_audio`, `game_ui`, `platform`, `timing` |
| `shadows` | Four cascades that follow the sun and moon together with separate maps for still and moving objects. The terrain height range sets the depth of each map. Metal renderers can select `FocusedSun` with `focused_shader_header()` for a single static map and one fitted to nearby moving casters, and change the side of both with `resize`. A caller with a render graph can record the passes of its maps itself. Set `TreeBounds.shadows` to `.FocusedCards` for a single list of upright cards culled against visible receivers | `camera`, `platform` |
| `weather` | Cloud types and painted coverage, a clear-to-storm front with validated presets, adjustable staged transitions and saved ground cover, weather types, a spatial wind field with saved travelling gusts, a saved forecast that picks the next weather, crack and puddle levels from wetness, and snow cover | `data_tables`, `rand` |
| `atmosphere` | Light through the air, the positions of the sun and moon, haze by distance and height, clouds moving with the wind and their shadows | `camera`, `platform`, `shader_library`, `time_of_day`, `weather` |
| `lighting` | Photometric inputs, one-sided rectangles and discs, round lamps and tubes grouped by where their light falls in the view. Two falloff curves and contact-hardening lamp shadows using the still and moving atlases. For a fixed budget of point lights and spots use `LampAtlas` with `atlas_shader_header()`, and change its budget at any time with `set_budget`. Put `shaders/metal` before `shaders` for these Metal passes. `Lights.store_lamps` keeps the light of still point lamps in a box of space, in four groups with a colour that changes at any time | `atmosphere`, `camera`, `interfaces`, `platform`, `shader_library` |
| `skylight` | Sky colours by hour, a continuous sun to moon shadow arc and light from the open sky. Clouds dim the sun and gray the sky | `atmosphere`, `camera`, `platform`, `shader_library`, `time_of_day` |
| `environment_light` | Filters the sky for matte surfaces and reflections, completing daylight changes in one frame | `platform`, `shader_library` |
| `model_renderer` | Loads groups of models, keeps their instances behind handles, each with a scale for each axis, a tint, light of its own, a flash and an outline, and draws them in few calls, for the camera and for each shadow map. It measures, culls and sorts all views of a frame on all workers, writes only the rows that have changed, and lets several workers record one list. Keeps the place of each instance and bone in the last frame, and writes how far each pixel has moved on the screen. `InstanceSet` shows a list of the game that grows and shrinks, and removes a whole level in one call. Sorts transparent models and glass. A switch of each model keeps its copies out of the water mirror. A game with a look of its own brings its pipelines, gives each instance numbers for its shaders and a rule for its level of detail, and draws lines of its own for the instances of a list. Reads the PNG and JPEG textures of the models on all cores and makes their mip levels. Finds the bumps that the smaller levels of a normal map have lost, where the roughness texture does not hold them | `camera`, `models`, `platform`, `shader_library`, `shadows`, `skeleton` |
| `glb` | Opens a GLB file while the game runs, without a converted file: lists its parts, materials, pictures and clips, and makes a still model with its textures for `model_renderer` or a character with its skeleton, clips and step keys for `character_mesh`. The numbers are those of the import. Rigid attachments follow the skeleton. It refuses outside data, sparse data outside shape key deltas, required extensions and curved keys. A failed load keeps the previous model | `character_mesh`, `data_tables`, `model_renderer`, `models`, `platform`, `skeleton` |
| `replay` | Scripts that press keys and gamepad buttons and take screenshots, an input bot with random orders for the camera and for stress, a fault log, corrupted saves, frame time statistics, `FramePattern`, which gives the frames of a run without a player their lengths, a guard that ends a program that hangs, `StateFile`, which writes the state of a game with all bits of each number, `Fingerprints`, a list with one number for each fixed step, `first_divergence`, which finds the step at which two such lists part, `Recording`, a replay file with the input number of each fixed step, and `Minimizer`, which shortens a replay as long as the same failure happens. `parse_orders` gives the words of a script to a tool of the game | `checksum`, `format`, `interfaces`, `platform`, `rand` |
| `character_renderer` | Draws skinned characters and their shadows, picks their level of detail. An imported character has base colour, glow, metal and roughness for each material, and each copy can have its own. With `import_pictured_skin` the pictures of the materials lie on it too. A game with a look of its own adds skins in its own vertex format and draws their layers with its pipelines. `OwnSkin.upload` gives such a skin without a renderer, for a picture of it alone. `SkinCache` keeps the skins that a game needs and replaces the one that nobody has drawn for the longest time | `camera`, `character_mesh`, `model_renderer`, `platform`, `shader_library`, `shadows` |
| `halftone` | Pictures in the print of the wordmark, computed without a graphics card, so they look the same in a window and on a web page: triangles, skinned bodies and boxes with light and heat for each corner, a floor with moving lines, lettering, a glint, and cells that come in and tear apart. It gives rectangles with a colour. Meshes and letterings pack into few bytes | `character_mesh`, `geometry`, `models` |
| `curves` | Lines through points in space that know their length: soft, straight, with round corners, winding, or over the faces of cubes, and a wire that hangs between two points. The place, the direction and the upper side at each way along them | |
| `long_bodies` | Bodies without legs, such as snakes, eels and worms: a spine follows a curve, a middle piece that repeats gives any length, and swellings and a stiff head. `Spine` gives the matrices of the bones for any mesh, and `LongBody` the instances for `character_renderer` | `armature`, `character_mesh`, `character_renderer`, `curves`, `data_tables`, `halftone`, `models` |
| `game_art` | Packs what a game draws with `halftone` into one small block: the spine and the parts of a long body, stiff models, and texts that a font has printed. So a web page needs no reader for skeletons, models and fonts | `armature`, `character_mesh`, `data_tables`, `fonts`, `halftone`, `long_bodies` |
| `render_graph` | The passes of a frame in their order: what they read and write, checks of that, and the recording of all passes on all workers, large passes in several parts. Several passes can stay open for the caller. It says how long each worker recorded | `platform` |
| `effects` | Effects that change no rule: particles, droplets, surface marks, trails that fade, footprints with their spacing and the newest one that somebody can see, ripples, tracers, throws, ropes, visual debris boxes that bounce on fixed scenery, [marked areas on the ground](guide/picture.md#marked-areas-on-the-ground) | `geometry`, `interfaces`, `rand` |
| `effects_view` | Draws CPU particles, soft streaks, rings, ribbon trails and marked areas that fill up on the ground. GPU pools simulate, sort and light billboards using screen depth and clustered lamps. Shows debris boxes as models | `camera`, `effects`, `model_renderer`, `platform`, `shader_library`, `weather` |
| `probe_light` | Trace one or two diffuse bounces in fixed or scrolling grids, relocate probes near walls and refresh the whole field when sky lighting changes | `lighting`, `model_renderer`, `models`, `platform`, `shader_library`, `skylight` |
| `volumetric_fog` | Integrates sun, lamps and indirect light in a camera-aligned fog volume with history, wind-driven wisps, low ground pooling and up to 64 oriented fog boxes or ellipsoids | `camera`, `platform`, `shader_library` |
| `flat_renderer` | Renders plain and textured models, metals, glass, decals, edge bands, fog of war, [wet surfaces and rippling puddles](guide/picture.md#puddles-and-wet-materials). Lays a [glow at the horizon](guide/picture.md#horizon-glow) and a [night city with light cards](guide/picture.md#night-city-in-reflections) into reflections. Characters draw into their own pass, and imported characters with materials into one more. Workers cull and record large passes in parallel. Games can extend shadow, surface and scene passes. [The simple path](guide/picture.md#the-simple-path) draws solid models and characters in one pass for weak hardware. The renderer combines motion vectors with previous frames, adjusts exposure and supports bloom, lens blur, colour grading and HDR highlights. [Debug views](guide/picture.md#debug-views) show one ingredient of the picture alone | `atmosphere`, `camera`, `character_mesh`, `character_renderer`, `effects_view`, `environment_light`, `interfaces`, `lighting`, `model_renderer`, `models`, `platform`, `probe_light`, `render_graph`, `resolution_scale`, `shader_library`, `shadows`, `skylight`, `volumetric_fog`, `weather` |
| `harness` | Commands from other programs to a running game: a socket for any number of clients, answers in any order, events, the list of running games, and a client | `platform` |
| `inspection` | Finds things in a running game by name, says where they are, aims a camera at them, checks conditions with measured facts, finds texts that overlap or are cut, compares pictures, and joins the pictures of six moments into one contact sheet | `camera`, `character_renderer`, `flat_renderer`, `format`, `game_ui`, `model_renderer` |
| `agent_protocol` | The Model Context Protocol for one client: requests, answers in any order, progress, tools with checked arguments, resources and prompts. It speaks the version without a handshake and the older ones | `data_tables`, `harness` |
| `game_rules` | What the engine and the rules of a game say to each other: the level, the input, the named numbers and the time step go in, and the new state, weather requests and what the player sees come out. The rules can sample sculpted terrain and hold no service, so they reach no file, no clock and no graphics card | `interfaces`, `save`, `stage_character`, `weather` |
| `goals` | What a person wants from a game, in a file: a sentence, a measure, a bound and the round that is played for it. The engine plays the rules without a picture, measures from what the player sees, and solves one number so that all goals hold, or names the goals that conflict. `OwnRound` measures a game that moves in steps of its own | `game_rules` |
| `web_package` | The web page of a game: a program for the browser with the files of the game in it, and one page that draws its rectangles | `data_tables`, `game_art` |
| `object_relations` | Computes where a thing stands from what somebody says about it: on, against, beside, between, in an area, at an edge, facing something, or as one of a row, a ring, a grid or a scatter. Distances have names, and the walker gives their length. The same level always gives the same places, and a relation that nothing can keep is named with what is in its way | `data_tables` |
| `levels` | Reads and saves day cycle, measured light, haze, [light cards](guide/world.md#light-cards-in-a-level), initial weather, level objects, fixtures, points, areas and paths with stable IDs. Each can have a kind and data of the game. Resolves parent transforms, layers, prefab overrides and object relations. KindTable describes shapes, models, characters and shared materials in `kinds.json`, and holds the tables `thing` and `styles` for what a game builds from a level. `Level.items` gives all objects and paths in the order of their numbers, each with its owner and typed values. `repeat_level` lays mirrored copies of a level side by side, for a test in a large world. `ChangePlan` lists what is different between two texts of a level, for a dry run and for the report of a change | `character_mesh`, `data_tables`, `effects`, `format`, `lighting`, `models`, `object_relations`, `saved_files`, `time_of_day`, `weather` |
| `tile_streaming` | Sparse textures, masks and buffers that follow the camera | `platform` |
| `weather_view` | Wind for clouds, fog and precipitation from one reading, rain streaks, distant sheets and splashes using shared roof and ground depth, snow, gusts as lines, dry areas and roofs that catch snow. Supplies sky, flood levels and rain for ripples to `flat_renderer` | `atmosphere`, `camera`, `flat_renderer`, `interfaces`, `models`, `platform`, `rand`, `shader_library`, `skylight`, `time_of_day`, `volumetric_fog`, `weather` |
| `widgets` | Ready controls for mouse, keys and gamepad: buttons, toggles, tabs, sliders, number and text fields, drop-downs, progress bars, lists, sortable tables, graphs, tooltips, a choice between cards, a wheel of actions for a stick, a menu of actions that follows a target and says why an action is blocked, and windows that lie over each other. It knows whether the pointer belongs to the interface or to the world | `controls`, `format`, `game_ui`, `geometry`, `platform` |
| `menus` | Menus around a game: main menu, pause menu, a page to save and to load, a page of rows that can be locked, a list screen for a shop or a job board, options with ready rows for the graphics, a page that changes the keys, loading screen, confirm dialog, end screen, and transitions. `Screen` is a ready main menu and pause menu | `controls`, `game_ui`, `geometry`, `platform`, `resolution_scale`, `save`, `settings`, `widgets` |
| `application` | A new game in one call: window with [automatic HDR output](guide/picture.md#hdr-display-output), `flat_renderer`, a 2D overlay with player accessibility options and captions, one call that gives the graphics options of the player to the window and the renderer, level fog, weather from the game or an editor preview, sound calls that work with and without audio, a song that stays on a clock of the game, saves with their events, autosaves, rumble, cursor, full screen, a script that plays without a window and makes pictures, with words that the game plays itself, `SelfPlay`, a run in which a bot plays with frames of changing length and size and the goals say what broke, fixed steps with pause, freeze and time scale, actions for the frame and for the steps, frame counter, log, profiler, reload of changed files, single pictures of other moments between two frames, and the harness: agents and the editor of the engine find, check, look, play and change things in the running game (see `docs/harness.md`) | `acoustics`, `atmosphere`, `camera`, `character_renderer`, `controls`, `data_tables`, `debug`, `file_watch`, `flat_renderer`, `fonts`, `format`, `fps`, `frame_loop`, `game_audio`, `game_log`, `game_ui`, `goals`, `harness`, `inspection`, `interfaces`, `levels`, `lighting`, `menus`, `mixer`, `model_renderer`, `models`, `platform`, `rand`, `replay`, `resolution_scale`, `save`, `settings`, `shader_library`, `shadows`, `skylight`, `tile_streaming`, `time_of_day`, `timing`, `volumetric_fog`, `weather`, `weather_view` |

### Common: worlds, bodies, cameras and tools for many kinds of games

| Module | Concern | Uses |
|---|---|---|
| `brand` | The Hemoglobine wordmark, and a splash screen of 2.6 seconds for the start of a game that a key, a click or a gamepad button skips. A loading screen with the wordmark and the progress | `game_ui`, `geometry`, `platform` |
| `localization` | The texts of the game from one JSON file for each language: plural forms, values in a text, the language that fits the player, and a list of the keys that a translation lacks | `data_tables` |
| `copy_on_write` | Arrays over a mapped file, with changes in blocks on top: one writer, many readers | |
| `scene_files` | Readers for scene files and config files, node transforms, and a cache that reads each file once. A wrong value gives an error with the file, the node and the key | `data_tables` |
| `asset_cache` | A mapped cache file for generated data: a key from its sources and from the code that bakes it, groups that are built once, tables, words. A read of a missing entry or of another type stops the program | `platform` |
| `rig_clips` | Project skeleton discovery, playback and joint keys for bodies of any shape. Fits the shapes of a skeleton file to the skin and the gear that a project draws. `DrawnMesh` takes the mesh and the bone buffer of the project's own renderer for it | `animation`, `animation_check`, `armature`, `asset_cache`, `authoring`, `body_measure`, `clip_editor`, `data_tables`, `ik`, `saved_files` |
| `placed_objects` | The instances in a level: lookup near a point, moved, hidden or changed instances, pools that grow when the game places more, and which instance belongs to which object | `polygons` |
| `level_editor` | The rules of a level editor without a picture: select by a ray, by a box or by a list, move, rotate and scale with snapping, add from a palette, duplicate, delete, properties as text, undo and redo | `data_tables`, `interfaces`, `levels`, `lighting`, `weather` |
| `level_commands` | Commands of the harness for `level_editor`: list, place by relations, repair by the changes that a check has planned, run operations in numbers as one change, add, change, select, delete, undo, redo and save. The selection of the person at the editor stays as it is. `find_running_level` finds the running game that holds a level file, for programs that change the level, and `file_editor` edits one that no game holds | `data_tables`, `harness`, `interfaces`, `level_editor`, `levels`, `lighting`, `object_relations`, `platform`, `weather` |
| `appearance` | The looks of a person: features from a name, equipment slots and what lies under them, clothes fitted to the body, one skinned mesh. `Loft` makes trunks, limbs, tubes, straps and rounded boxes from cross-sections, with lines and bands on their skin, `LoftJoin` joins the skin of a trunk and its limbs, `plate` makes a flat part with bevelled edges, and `blend_chain` weighs a point along a chain of bones. `LookGenerator.parse` reads the pools, the sets and a named look from a table | `data_tables`, `models`, `polygons`, `rand` |
| `pathfinding` | Path search on foot and on wheels, links such as jumps and ladders, a test if a short detour makes a link needless, search on a second task, cached paths, the trail that a leader walked, and all cells within a movement cost, on a flat map or on the ground and on floors. Units that stand in cells. `WalkBot` crosses a level with one input for each fixed step and says when it is stuck. `PathFollowers` walks many people, each to an own goal, and `FlowField` leads many to the same targets. Both notice a changed cell. `Pursuit` says when a walker who follows a moving target needs a new path and when to give up. `PlannedPath.with_drift` bends a path by the flow of the water, `PlannedPath.cost_to_reach` gives the cost up to the reach of a target, and `MovementRange.find_on_ring` the cheapest place around one. `find_nearest_open_cell` and `enters_avoided_cell` ask the grid without a search. `PlannedPath.points_within` gives the part of a way that a budget reaches | `asset_cache`, `interfaces` |
| `navigation_mesh` | Convex polygons on multiple storeys built from terrain, solids and triangles. Rebuilds changed tiles on workers, finds and follows routes with costs and off-mesh links, and supports floor and wall queries | `geometry`, `interfaces`, `pathfinding`, `polygons`, `rand` |
| `spatial_index` | An index of points that move: who is in a circle, in a box, along a line, or nearest. Layers tell sides apart | `interfaces` |
| `crowds` | Index nearby bodies and resolve overlap. Optional reciprocal collision avoidance accounts for walls, vehicles, priorities and floor height and can run on workers | `geometry`, `interfaces`, `navigation_mesh`, `spatial_index` |
| `roads` | A road network of nodes and edges, from a file, from lines or from calls: the nearest road, the route between two places and the length that is left, trimmed ends at a junction, and a graph of lanes and turns with speeds and right of way. `RoadsideSpots` lists the places beside the roads, the nearest one first | `data_tables`, `geometry`, `pathfinding`, `polygons` |
| `traffic` | Cars on the lanes of `roads`: they keep their lane, their distance and the order at a junction, stop for obstacles, and appear and go away out of sight | `geometry`, `polygons`, `rand`, `roads` |
| `locomotion` | Procedural movement of any rig on legs, on wings or on wheels: gaits, foot planting (`BipedAnimator.plant_feet` takes over the feet of a clip with their turns), IK, joint limits, a low crawl by joint angles (`CrawlingBody`), springs, additive layers. `SupportHand` puts the free hand under a long prop: it slides back along the grip until the arm reaches, and gives the pull that brings the prop closer when the grip is too far. In the aim this pull moves the prop only along the barrel. `solve_leg` keeps a foot within 30 degrees out and 20 degrees in of its shin and turns the knee of a straight leg with it. `limit_knee_out` keeps the thigh within its turn in the hip joint, and `CrawlingLegs.hips_shift` rolls the hips of a crawling person for it. `solve_arm` keeps the elbow of a hand near the head below the wrist or the shoulder. A weapon on the body: the butt in the pocket of the shoulder (`Trunk.shoulder_stock`), the elbows of both hands outside the body (`GunElbow`), the sights at the eye (`Trunk.bring_sight_to_eye`), the cheek on the stock (`Trunk.lay_cheek_on_stock`), a long gun on the back (`rest_on_back`, `lay_between`), and a palm that stays on its grip when the wrist is at its limit (`solve_gripping_limb`). `LocomotionState.carried_hip_height` sets the hips of a walk by the knee of the leg that carries the body: 8 degrees as the heel lands, 15 more right after, and 8 again as the legs pass. `CarryingKnee` holds these angles. `LocomotionState.place_hips` joins that height with the hips of a gait clip, the highest place that the legs allow, a slope and a low foot, and `LocomotionState.drop_to_reach` lowers the hips when a leg cannot reach its foot. `BipedAnimator.is_foot_down` says whether a foot is on the ground. `LimbRanges.solve` places an arm or a leg and keeps each of its joints inside its limits: a hand or a foot that is out of reach stays short of its target, or the hand turns less | `armature`, `interfaces`, `skeleton` |
| `compendium_animal` | Plans hoof prints and body waves from chapter 12 and solves each three-segment leg on the measured skeleton | `animation`, `armature`, `compendium_hand`, `compendium_run`, `data_tables`, `ik`, `locomotion` |
| `gait_editor` | The work of a person on the gait request of a four-legged animal, without a window: reads the request, gives the speeds that chapter 12 allows on the rig, changes the speed with undo, saves the request, and puts the solve into a job that any thread can do | `animation`, `armature`, `clip_editor`, `compendium_animal`, `data_tables`, `saved_files` |
| `destruction` | Hit points of objects, their damage stages, falling trees and bridges, a pool of destructible objects | `copy_on_write`, `interfaces` |
| `collision` | Colliders, a compact store for thousands of upright cylinders with foliage, structures made of floors, walls, openings and a centre line, line of sight past them, moving a point out of a collider, the nearest point of a collider on the floor plan, how far a point or an upright sphere, capsule or box is from a collider, where it first touches one on its way, and the true distance between two convex things at any rotation. `SoundWalls` gives the houses as walls and rooms to `acoustics` and follows their doors and damage. `CenterLine.place_at` gives the place and the direction at a distance along a tunnel, and `ConvexHull.triangles` the surface of a hull. It finds the windows of a structure through which a person can climb, its nearest exit, what blocks the view along a line, and the grid cells near a collider. A blast gives each solid that it removes, snaps or cracks and each window that it breaks, and an aim snaps to a near solid | `acoustics`, `asset_cache`, `copy_on_write`, `destruction`, `geometry`, `interfaces` |
| `world_builder` | Builds the things of a world from the kinds of a level: an object with its footprint, health, cover and material, its models with parts that hang, fly or wait hidden, walls and posts, a place on sloping ground or on the floor of a building, variants that differ from their neighbours, models stretched between two points, line models, fence pieces that break, and pools of models for later. `ThingKinds` reads the `thing` of each kind in `kinds.json`. `StructureKinds` reads the structures of a game, and `add_structure` puts one on the ground by its plan, with its looks, posts and broken walls, as a fence in sections that close the gap to the next one, or as a tower with a deck. `add_train` sets cars along a rail, also derailed or tipped over, and `add_power_line` hangs wires between poles. `Object.solid`, `bay_solids` and `TowerDeck` give what things, fences and decks stop. | `collision`, `curves`, `data_tables`, `geometry`, `interfaces`, `levels`, `models`, `placed_objects`, `polygons`, `rand`, `scene_files` |
| `character_controller` | One body that walks, runs, follows a path with round corners, slides, falls, jumps, vaults and climbs over any ground that the game describes. Momentum, jump height by key, air jumps, launches, ledges, and floors that move. `WalkBounds` is the rectangle that a body does not leave. `PathMotion` gives the smooth motion on a path to people without a body. A fingerprint of 64 bits tells if two characters are in exactly the same state | `checksum`, `interfaces` |
| `walker` | The movement that the rules of a game call: a body that walks, jumps, falls, stands on the solid things of a `game_rules.World` and stops at them, from named numbers and without a picture. It is plain data for a save | `character_controller`, `collision`, `game_rules`, `interfaces` |
| `easing` | Values that follow a target smoothly, and curves from 0 to 1. `FadingSwitch` fades between two looks of a thing without flicker at the limit | |
| `interaction` | Things to use: ray test, distance, mouse hover, and `find_best_target` for the key. The game gives each thing a rank: 0 wins over 1, up to 15, and the nearest one wins in a rank. `None` as the rank means that the thing cannot be used now. The answer is the index in the list of targets, or `None`. Timed tasks with progress, a pause and a result. `BoxSelection` selects targets with a click or a box. `PartialTasks` keeps the progress of interrupted tasks by their subject. `Target.find_stand_position` gives the free place beside a thing from which a person uses it | `camera`, `game_ui` |
| `camera_rig` | Overhead, third-person and first-person camera: zoom levels, rotation, panning, group framing, walls in the way, a free camera without a target, a zoom to a point, a chase camera with speed | `camera`, `easing`, `geometry`, `interfaces` |
| `cutscenes` | A timed sequence over the game: camera shots with cuts and blends, fades, black bars, events of the game at a time, subtitles, a song with its volume, a wait for a confirm, pause and skip. The keys of a timeline can also move a character with its clips and its gaze. It gives values and draws nothing | `camera`, `easing`, `geometry`, `stage_character`, `timing` |
| `static_world` | A level of boxes, cylinders, walls, floors and ramps on any ground. It answers `character_controller`, `camera_rig` and the shared ground traits: floor under a foot, push out, how deep a body sticks, deep water, overlap, ray test, and `WorldQueries`. Solids that move and turn carry the bodies on them. Solids come and go at any time, each with an id that stays and with layers. An optional rectangle keeps walking bodies inside of the level. It makes the tiles for paths. Trigger volumes with a value of the game and enter and leave events | `camera_rig`, `character_controller`, `collision`, `interfaces`, `pathfinding` |
| `world_navigation` | Projects static worlds and collision structures onto a navigation mesh, including moved or disabled solids, ramps and fallen walls. Also finds the way on the grid of `pathfinding` through the doors, breaches and windows of collision structures and through tunnels | `collision`, `interfaces`, `navigation_mesh`, `pathfinding`, `static_world` |
| `rigid_bodies` | Rigid spheres, capsules, boxes, cylinders, hulls and compound shapes. Contacts with terrain, meshes, solids and other bodies, layer filtering, sensors, queries and contact events. Fixed, ball, hinge, slider, suspension and driven joints with force limits and break events. Disjoint bodies can run on workers. Submerged hulls receive lift, buoyancy and drag from moving water. One checksum stands for all bodies | `checksum`, `collision`, `destruction`, `geometry`, `interfaces`, `static_world` |
| `cloth` | Pinned sheets for flags and curtains, with wind and collision against rigid bodies. `swing_shader_header` gives washing and flags that swing by waves in the wind without a simulation, for a game with Metal shaders of its own | `interfaces`, `platform`, `rigid_bodies`, `weather` |
| `line_renderer` | Lines and dashes in the scene with a width in pixels: in front of objects, faint behind them, or on top of all | `camera`, `platform`, `shader_library` |
| `indicators` | Marks that show what a click does: paths, paths with a cost, areas of grid cells, rings, throw arcs, view cones, arrows, label placement, and a cursor that says why not. `draw_wire_over_ground` lays a wire over the ground, and `draw_screen_circle` faces the screen | `camera`, `game_ui`, `interfaces`, `line_renderer`, `platform`, `shader_library` |
| `portrait` | Pictures of a person for a screen: framing, light, size, and when to redraw. `DefaultPainter` is a ready look for a mesh of `appearance` | `appearance`, `camera`, `platform`, `shader_library` |
| `hud` | HUD parts: a layout with no overlap, gauges, badges, slots, actions, prompts, a compass with markers, toasts, animated lists, a log, a focus panel, segmented bars, banners also in a style of the game, counters, a combo meter, a boss bar, a dial with a needle and a large number, a tracker with objectives and time left. Rows of gauges, a picker of pictures, slots in one closed tray in the colours of the game, a compass on a band of paper, and the way of the sun through the day. `Alerts` is a list of alerts with a weight and a place. `Screen` is a ready HUD, and says when the pointer is over it. `PanelScreen` is a whole HUD in the style of a game: a person with gauges and choices, their group, slots with actions, the day, a compass, prompts, messages and cards, with the pictures that the game draws | `format`, `game_ui`, `geometry`, `platform`, `time_of_day` |
| `world_markers` | Markers that follow objects of the world: over a head, or at the edge of the screen when the object is outside. Markers merge when they crowd. `EdgeGaps` opens a band at the edge of the screen where such a group stands. Floating texts that add up amounts at one place, and health bars | `camera`, `game_ui` |
| `ground_view` | A simple ground for `flat_renderer`: tiles with levels of detail from any `Terrain`, colours from the game, and a flat water surface. It loads the ground in one call or in steps with a progress value. Road surfaces with sharp edges, markings and junctions | `flat_renderer`, `geometry`, `interfaces`, `model_renderer`, `models`, `platform`, `polygons`, `roads` |
| `minimap` | A small map, round or square, that turns with the player or has north at the top: areas, roads, a route, markers that stay at the edge, arrows, a frame. It cuts all of that at its own edge | `game_ui`, `geometry`, `polygons` |
| `level_editor_view` | The picture of `level_editor` with mouse and keys: palette, tools, properties, handles, grid, names and the camera of the editor | `camera`, `game_ui`, `indicators`, `interfaces`, `level_editor`, `levels`, `line_renderer`, `platform`, `polygons`, `world_markers` |
| `water` | Rivers, lakes and streams from their shores: the water at a point, its depth, its flow, the course of a river, the end of a creek at the mouth of a culvert. Holds the foam of a shore, the look that all water shares and its styles. Makes repeating pictures of waves, a loop of them and a picture of the current from a seed. Computes one large wave and says where each of its points is at a time. `spread_to_shores` lets a body of water cover the low cells at its shore | `asset_cache`, `interfaces`, `polygons`, `rand` |
| `landscape` | Terrain from heights or from terraces: height, slope and ground type at a point, a water level, cliffs, roads, tunnels, trenches, pits, backdrop hills. It takes the roads of `roads` and fills the ground types under them. It builds all that on all cores and caches it. Stores and composes non-destructive height and paint layers with up to 16 ground materials and editable road curves with joined beds and blended verges. Generates seeded mountains and erodes a painted mask on the GPU. Carves editable rivers and fills connected lake basins. Stores scatter density and biome masks. Evaluates Alpine forest materials, grass and conifers. Reads and saves local windows of 4 km painted worlds. For a paper map it gives the shade of the hills, the peaks and pits and the points of a contour. Smooths small bumps out of a height, goes on beyond the edge, and finds steep banks with their foot | `asset_cache`, `copy_on_write`, `curves`, `data_tables`, `geometry`, `interfaces`, `platform`, `polygons`, `rand`, `roads`, `shader_library`, `water` |
| `earthworks` | What a world has in and over its ground: culverts with a pipe or with cells for a wide creek, bridges with abutments, trenches with floor, walls, fire step, parapet and stairs, dugouts with a roof and what stands inside, barbed wire in sections that break, ladders, ropes and holds up a cliff, and tunnels with portals, cutting walls and tubes. `Works` makes them from the paths, areas and objects of a level into `world_builder`, and names the ways up for the rules. The table `styles` in `kinds.json` says which items become what, with which models and sizes | `curves`, `data_tables`, `geometry`, `interfaces`, `landscape`, `levels`, `models`, `polygons`, `water`, `world_builder` |
| `level_builder` | One call that puts all items of a level on its ground, in their order: structures, trains, power lines, the works of `earthworks`, things such as crates and vehicles, and what lies at markers, such as blankets where guards sleep. The styles in `kinds.json` say which item becomes what. The game adds the models that only it can make | `data_tables`, `earthworks`, `interfaces`, `levels`, `scene_files`, `world_builder` |
| `scene_checks` | Checks the level files of a project by plain computation, without a game, a window or a graphics card. `kinds.json` beside a level gives the shapes, models and the field, and `rules.json` says what must be reached, how many of a kind there are and how many triangles and lamps a level can hold. A character can name a clip that its file does not have, and that is a fault too. `terrain.json` and its landscape blocks give the composed ground for float and sink. A `Checker` reads a file again only when it has changed, and each finding names the object, the measured and the allowed number. A simple fault carries the change that mends it: a move, a scale of 1 or a clip that goes. `Checker.plan_repair` puts these changes together, checks again after each round, and lists what a person must decide. It saves nothing | `character_controller`, `character_mesh`, `data_tables`, `format`, `game_rules`, `interfaces`, `landscape`, `levels`, `models`, `object_relations`, `pathfinding`, `polygons`, `static_world` |
| `edit_history` | `edit_history.History` groups successive changes to a value, retains named document steps and exchanges snapshots for undo, redo and jumps | |
| `code_view` | `code_view.Source` owns a UTF-8 document with selection and undo. It keeps the exact saved text apart from tab-expanded rows, updating token colours until the lexer state matches again. `Workbench.save_source` checks project membership and the saved text before writing. The Code and Problems panels share saved locations from the project check, JSON reader and live reload log | |
| `workbench` | Finds, builds and runs games, manages live swaps, watches linked models and reviews project asset changes. Filters ignored additions and checks the outside changes a person saw before applying a decision. Streams restricted agent replies, queues orders and stores project conversations for the Agents panel. Chooses the interactive shell and project directory for the editor’s Blood Terminal pane. Background jobs check saved Blood source with all diagnostics, create projects, package Mac apps with linked level and material dependencies, package Windows x64 builds and export to the web | `cutscenes`, `data_tables`, `file_watch`, `format`, `game_rules`, `goals`, `harness`, `landscape`, `levels`, `model_renderer`, `models`, `platform`, `saved_files`, `web_package` |
| `landscape_view` | Terrain rendering: height tiles that follow the camera, patches with a level of detail, sun and lamps, holes. Blends the strongest four materials and their puddle corrections at each fragment. Also a ready ground for `flat_renderer`, whose hills cast shadows. `PatchList.shows_area` and `PatchList.shows_backdrop` say what kind of ground the picture shows, so that a game can leave out a costly shader | `asset_cache`, `camera`, `copy_on_write`, `flat_renderer`, `landscape`, `model_renderer`, `platform`, `polygons`, `shader_library`, `shadows`, `tile_streaming` |
| `water_view` | The water surface as triangles, and marks that drift with the flow. Draws painted rivers and lakes, with a mirror and a view through the water if the look asks for them. Has the commands of the harness for that look. Also a ready lake with waves for `flat_renderer`, from any `Terrain`, whose small waves can come from generated pictures and travel along a flow map, and through which one large wave can roll | `camera`, `data_tables`, `flat_renderer`, `harness`, `interfaces`, `landscape`, `platform`, `polygons`, `rand`, `shader_library`, `water` |
| `plants` | Plants from areas: density, clearings, sizes and species from a seed, turf with soft edges, scatter grid and density packing, row patterns, trunks as colliders | `asset_cache`, `interfaces`, `polygons`, `rand` |
| `ground_plan` | The whole ground of a world from what a person draws in a level: areas of land with levels, waters, creeks, crossings, soils, roads, trenches, tunnels, woods, single trees, walls and houses. `GroundPlan.from_items` reads the items and the scenes of the structures by the table `styles` in `kinds.json`. `prepare` cuts the ways to the tunnels and joins creeks that were drawn in pieces. `build` gives the terrain, the waters whose creeks end at springs, lakes and culverts, the roads that reach the decks of the bridges, a map of the soils, the small marks and strokes that each soil is drawn with, the tracks of animals, the trees outside of everything that needs room, and the land around the plan with its rivers, roads and thinning woods. `BuiltGround` saves, loads and repeats all of that | `asset_cache`, `data_tables`, `geometry`, `landscape`, `levels`, `plants`, `polygons`, `rand`, `scene_files`, `water`, `world_builder` |
| `plants_view` | Plant rendering: chunks near the camera, fewer plants far away, trees sorted from front to back for the camera and for the sun. For `flat_renderer` also ready tree models, trees that sway, grass around the camera and GPU placement of painted grass, flowers and rocks | `asset_cache`, `camera`, `flat_renderer`, `geometry`, `interfaces`, `landscape`, `model_renderer`, `models`, `plants`, `platform`, `polygons`, `rand`, `shader_library`, `shadows`, `tile_streaming`, `weather` |
| `fire_view` | A flame in the picture from its diameter and height: a wind-bent volume of luminous gas, curling wisps, smoke, embers, a heat shimmer column, and the strength and place of its light. For `flat_renderer` | `camera`, `effects`, `effects_view`, `flat_renderer`, `platform`, `shader_library`, `weather` |

### Genre: the rules and screens of role-playing, survival, tactics and building games

| Module | Concern | Uses |
|---|---|---|
| `turns` | Turn order by initiative or by side: who joins and leaves, rounds, and the action budget of a turn. `start` begins the first round, after the start time if there is one. The game brings the type of the id | `interfaces` |
| `command_queue` | Queued commands that run, fail or expire, and the one command that the player plans while the game is paused | `interfaces` |
| `health` | Armour layers, body parts, wounds and treatment, bleeding, the downed state, morale as a bar with stages | `interfaces`, `save` |
| `combat` | Hit chance from a list of modifiers, a roll in percent, weighted choice of a body part, queued actions, throw arcs, shots, near misses, explosions and cover, also from the cells of a grid. `Shot.place` puts a bullet whose outcome the game has rolled before: on its target, into the cover or past it, up to the first wall that stops it. Such a shot can land later: `FlyingShot.land` gives the hit, the miss or the wall to the `ShotTargets` of the game, and then each near miss, measured from the place of impact. `ThrowArc.roll_end` gives the place where a thrown thing stops rolling, before it is thrown, `ThrowArc.find_stop` what stops it in the air, and `ThrowArc.find_body` whom it strikes. Projectiles that fly, drop, pierce and hit walls, and aim assist for a stick | `geometry`, `interfaces`, `rand`, `spatial_index` |
| `waves` | Waves of enemies: a budget, weighted kinds with a cost, a pause between two spawns, a limit of the living, and a free place that the game confirms | `rand` |
| `traps` | Triggers, fuses, chain reactions, who is safe from a trap, and who detects it | |
| `perception` | What an observer knows about a target, from unsure to certain to lost: sight, peripheral movement, hearing, smell, and the direction of a sound. `ContactTracker.step` has a rule of sight and hearing of its own. A game with its own rule gives a `Perceived` to `ContactTracker.perceive`, and names its own sources of a contact. The tracker can smell at intervals, keep a lost target suspected, and list the targets in the order in which they were noticed. `line_clearness` says how clear a line is over a grid with cover. `SpotWatch` asks in turn whether many places are seen. `Signal.find_reached` says whom a noise, a shout, a flash, a scent on the wind or a thing in sight reaches, and `find_first_noticed` which of many one observer notices. `due_observers` shares a search out over the steps | `geometry`, `interfaces`, `rand`, `timing` |
| `utility_ai` | Utility scoring of actions and positions over several frames, plans of several actions, think time, cover positions | `interfaces` |
| `behavior_tree` | Behavior trees from JSON or indexed nodes in code. Typed actions and conditions, a blackboard with watched keys, timers, priorities, saved runs and a trace of results | `data_tables`, `rand`, `save`, `utility_ai` |
| `squads` | Assigns cover and flanks, releases lookouts on radio acknowledgement, and runs group alerts, missions, patrols and search | `behavior_tree`, `data_tables`, `geometry`, `utility_ai` |
| `vehicles` | Vehicle kinds, driving on any ground or in a `static_world`, grip and slides, a handbrake, suspension, jumps, hits that two vehicles share, water, the pose of the body and the wheels, getting in and out, doors, fuel, damage, keys, lamps, and a driver AI that follows a path | `character_controller`, `geometry`, `interfaces`, `rigid_bodies`, `static_world` |
| `vehicles_view` | The rig of a moving vehicle: wheels, doors, steering, lamps, and the hands and feet of each rider | `locomotion`, `skeleton`, `vehicles` |
| `animals` | Kinds with their own pace and turn rates. Herds that graze and flee, animals that guard a den, young that follow, steering around obstacles, bird flocks, and poultry with a leader | `easing`, `geometry`, `interfaces`, `rand`, `save` |
| `inventory` | Items in a grid, in slots or in a pile: free space, stacks, splitting, moves inside a container and between containers, taking a number of pieces, weight | |
| `house_generator` | A house from a type and a seed: rooms, inner walls, doorways and furniture, with a free path to each | `data_tables`, `rand` |
| `interiors` | The rooms in the buildings of `world_builder`: it asks `house_generator` for a plan for each building from the measured openings of its model, and places the doors with their swing, inner walls from pieces of a few lengths, the furniture and the beds of the residents. Each placed model says whether it belongs to the outside, to the cutaway or to the rooms. `Interiors.build_rooms` makes the rooms, towers and tunnels of `collision` with their floors, doors and openings, and each solid says which part it is, so that the game gives it an owner, a material and hit points | `collision`, `data_tables`, `geometry`, `house_generator`, `levels`, `rand`, `skeleton`, `world_builder` |
| `power_grid` | Power sources, consumers and switches: who supplies whom, damage, and timed repairs | |
| `fire` | Burning ground and objects: spread by wind and wetness, char, heat at a point | `interfaces` |
| `dropped_items` | Items on the ground: a bounded list, a free spot, a thrown item that lands and rolls, a dragged load | `interfaces` |
| `stats` | Skill ranks, points, costs, levels, experience, perks, and modifiers with a source and an end | `interfaces`, `save` |
| `needs` | Meters that drain and fill, with stages: hunger, stamina, warmth, oxygen | `interfaces`, `save` |
| `item_condition` | Item wear, faults, repair, spoiling, cooking | |
| `crafting` | Recipes: ingredients, tools, stations, time, quality, what is missing, and a crafting queue | `interfaces` |
| `loot` | Loot tables, rolled from a seed or a generator, and what is left in each opened container | `interfaces`, `rand` |
| `gathering` | Resource spots that regrow: scattering, seasons, the spots near a person. `Stocks` holds what is left in each region, such as the fish of a pond, and refills it with time | `interfaces` |
| `rest` | Time that passes fast, for sleep, for waiting and for long work, and what interrupts it | |
| `ropes` | Ropes that a person ties and climbs: how a rope lies on the ground, where it can be anchored, why not, and the climbable part | `interfaces` |
| `npc_schedule` | People with a daily schedule: the stop for each hour, free spots, patrols, crowd avoidance with an index of the neighbours that also finds who is near a place, and the way out of the path of a moving box such as a car. `Npcs` updates them all with a `Navigator` and keeps them out of walls. It leaves alone whom the game moves itself (`is_controlled`). `step_people` runs the same loop with phases of the game (`PeoplePhases`) for rooms, doors, beds, alarms, jumps and climbs. `smooth_walk` gives soft turns | `character_controller`, `collision`, `crowds`, `geometry`, `interfaces`, `pathfinding`, `rand`, `save`, `spatial_index` |
| `jobs` | A board of open work for many workers: a limit of workers for each job, the best job by a score of the game, and who is free again when a job goes. `Reservations` promises goods and space to a worker before the worker arrives | |
| `grid_placement` | Buildings on a grid: a footprint that turns by quarters, its cells, its middle and the cell of its door, rows and areas from a drag, who owns a cell, and a test that names the cells in the way | `interfaces` |
| `street_grid` | A block map of square cells that a game opens into streets and courts: the sides of a cell that touch a built cell, the length of the straight open run along x and z, and a variant for each cell from a seed. With five or more variants, cells that touch at a side or a corner never share one | `interfaces`, `rand` |
| `companions` | Companions that follow the trail of a leader: formation, short cuts, pace, orders, opinion. `Party` updates them all with a `Navigator`. It leaves alone whom the game moves itself (`is_controlled`), and it stops the others in front of a climb, a jump or a slide of the leader (`add_move`, `finish_move`). `step_party` runs the same loop with phases of the game (`PartyPhases`) for bodies that belong to another module | `character_controller`, `geometry`, `interfaces`, `npc_schedule`, `pathfinding`, `polygons`, `utility_ai` |
| `dialogue` | Dialogue graphs: lines, choices, conditions, actions, skill checks, memory. `Story` asks the game for its values, reports each changed value, tells where a line stands and can stop after each line. It knows the standard actions and facts, and checks their items, people and other ids against the lists that the file names. `Record` is the talk as the player reads it: rows with their kind, speaker, dice line and mark | `data_tables`, `interfaces`, `rand`, `save`, `scene_files` |
| `dialogue_editor` | The work of a person on a dialogue file, without a window: the file cut into its talks and asides so that an entry that nobody changed keeps its bytes, edits with undo, the checks of the parser for each entry, of the ids that the file names, the lines of a talk in reading order, and a preview that steps through a talk with values that the person sets | `data_tables`, `dialogue` |
| `talks` | Carries out what a talk causes: items given and taken, people who join and leave, opinions, messages, thoughts, the next talk and a queue of talks. `Values` answers the standard facts from the items, the party, the opinions, the ranks and the traits. The game gets back what it shows and the actions that are its own | `companions`, `dialogue`, `interfaces`, `inventory` |
| `quests` | Quests with stages and objectives: counts, optional and hidden objectives, choices, several endings with rewards of the game, failure, time limits, quests that can be done again, quests that need other quests, and the events since the last look. It reads them from a JSON file and refuses wrong data | `data_tables` |
| `status_effects` | Gameplay tables, periodic damage, item costs and cooldowns | `interfaces`, `timing` |
| `rules_game` | Runs a game from rules, levels and numbers. Development sessions load project shader overrides before engine defaults. Owns the level day clock, initial level weather, rule transitions, menus, saves, drawing, sound, terrain, foliage, timeline playback and the live editor connection. Streams painted ground, scatter and collision heights around the camera. Refreshes linked assets and validates structural edits before accepting them. Applies optional player effects and collection rewards. Draws a contact sheet of the saved cutscene without touching the round or its save | `acoustics`, `application`, `asset_cache`, `atmosphere`, `brand`, `camera`, `character_mesh`, `character_renderer`, `controls`, `cutscenes`, `data_tables`, `effects_view`, `effects`, `flat_renderer`, `fonts`, `game_audio`, `game_log`, `game_rules`, `game_ui`, `goals`, `harness`, `health`, `inspection`, `interfaces`, `inventory`, `landscape_view`, `landscape`, `level_commands`, `level_editor`, `levels`, `lighting`, `menus`, `mixer`, `model_renderer`, `models`, `needs`, `plants_view`, `platform`, `quests`, `rand`, `save`, `settings`, `skeleton`, `skylight`, `stage_character`, `stats`, `status_effects`, `time_of_day`, `timing`, `volumetric_fog`, `water_view`, `weather_view`, `weather` |
| `barks` | Short comments that a place, a surface, an hour, an event or a condition of the game triggers, once or repeatedly, and that wait for a quiet moment | |
| `music` | Playlists from folders and from the game, a library that scans a little in each step, and a player: order, load time, seek, broken files. `Player.update_stream` plays it through a stream of `game_audio` | `interfaces`, `rand` |
| `radio` | Channels with random lines and hourly news, a dial that tunes and scans with signal strength, and a voice that lowers the music | `rand`, `save` |
| `journal` | Journal entries that the game adds or the player writes, edits and crosses out, changes since a version, and offers that wait for an answer | |
| `thoughts` | Thoughts of the player's character from a file: a tag, a text and the words for the journal, and what brings each one, a ground, an hour, an event with a count, a thing in sight or a condition, with a skill check and a time until it comes again. They wait for a quiet moment as offers of `journal`, and a thought can start a talk. A name that the game does not know is an error | `barks`, `data_tables`, `dialogue`, `journal` |
| `thought_editor` | The work of a person on a file of `thoughts`, without a window: the file cut into its entries so that an entry that nobody changed keeps its bytes, the fields that each kind of trigger uses, edits with undo, the checks of the parser for each entry, and a preview that says which thought comes when the hour, the ground, an event or a thing in sight changes, and why another one stays away | `barks`, `data_tables`, `dialogue`, `dialogue_editor`, `journal`, `thoughts` |
| `map` | Marker layers, named places, routes, and picking a marker or a place at a point | `save` |
| `scope` | Aiming through a scope or binoculars: raise and lower, zoom, sway, recoil. `Scope.skyline_pitch` gives the pitch that shows the skyline | `camera`, `camera_rig`, `geometry` |
| `scope_view` | The picture of the scope around the view, with a reticle and glare | `platform`, `scope`, `shader_library` |
| `dialogue_screen` | A dialogue panel: history, choices, scrolling, keys and mouse, the position of each row. `Screen` is a ready screen. With a `Style` it draws a whole talk: rows for each kind of entry, voices with a colour and an effect on the panel, the dice line, a mark, a card for each check, a header with a ruler, fades and an edge. A game can paint the edge and a picture for each voice itself through `Artwork`. `DialoguePanel` is the panel without a look | `dialogue`, `easing`, `game_ui`, `geometry`, `interfaces`, `platform` |
| `inventory_screen` | Items on the screen that move, lift, shake and follow the pointer over grids and slots. `Screen` is a ready bag screen for one or more containers of `inventory`. `Board` is for a game with its own items and its own look. `PackScreen` is a whole screen for a pack in the style of a game that gives its pictures: worn slots around a figure, the load, what was found, a page of recipes and a page of parts | `game_ui`, `geometry`, `inventory`, `platform` |
| `stats_screen` | Stats and perks on the screen: hover, a second press to buy, a perk tree that opens and fills. `Screen` is a ready screen, `StatList` and `PerkTree` are the same without a look. `Sheet` draws a whole character sheet from a `SheetStyle`: a profile with remarks, a card for each stat, a panel with the details, and a tree page with ranks, forks, limits and combined perks. The game answers for the content through `SheetSource` and paints the pictures through `Artwork` | `game_ui`, `hud`, `menus`, `stats` |
| `turns_screen` | The screen of a turn-based fight: turn order bar, action points, the end turn button, target selection. `Screen` is a ready screen, and says when the pointer is over it | `game_ui`, `hud`, `platform`, `turns` |
| `journal_screen` | Journal pages that turn, a page that bends in the air with its shadow, text input, crossed out entries and a pile of offers. It reports what the player did. `Screen` is a ready screen, `Book` and `OfferList` are the same without a look. With a `Style`, `Book.draw` paints a bound book: it opens its cover, turns pages with `PageCurl`, writes in ink, strikes lines out and folds corners. `CoverArtwork` paints the boards. `OfferList.draw_cards` paints the pile with a `CardStyle`, and `CardPicture` paints the picture of a card. `BookCover` is a ready cover: leather, the block of the pages, a ribbon, an elastic band and a pen from a `BookLook`. `BoundBook` joins the book, the pile, the cover and the cards with details, and asks a `BookKeeper` for what the game keeps | `controls`, `game_ui`, `journal`, `platform`, `polygons`, `rand` |
| `map_screen` | A map view that pans and zooms, hover, labels that do not overlap, a legend, the lines of a survey grid and a scale bar. `Screen` is a ready screen, `MapView` is the same without a look. With a `Style` the parts draw a printed map: `draw_border` with numbered ticks, `draw_scale_bar`, `TextLabels` with names, path names and heights, `Legend.draw`, `IconButtons`, `draw_route`, lines of facts and cards beside what is hovered. `PrintedMap` puts these parts together to a page with signs to choose, a legend, cards and the order of the layers, and `MapArtwork` paints what only the game knows. `LegendSymbol` holds the usual drawings of a legend | `easing`, `game_ui`, `geometry`, `map`, `platform` |
| `rest_screen` | A dialog that picks the hours, with the daylight of each hour, and an overlay while time passes | `game_ui` |
| `music_screen` | A music player: songs and playlists as rows, buttons, a volume wheel, a disc tray, the reels of a cassette, a toast with the new song. `Screen` is a ready screen, `ScreenState` is the same without a look. `PlayerPage` draws a whole page from a `PageStyle`: a header, the songs, the playlists, key hints and tooltips. The game paints the player itself through `Artwork`, and `DiscFlight` moves a disc between the player and its row | `format`, `game_ui`, `geometry`, `menus`, `music`, `platform` |
| `radio_screen` | A radio: power switch, knob, tuning scale, a needle, and a message feed. `Screen` is a ready screen, `ScreenState` is the same without a look. `Widget` is a small radio in a corner of the view, with a strip of messages and a tooltip. The game paints the radio through `DeviceArtwork` | `game_ui`, `geometry`, `platform`, `radio`, `rand` |
| `fog_of_war` | Unexplored, explored and visible ground, the view cone of each observer, light pools, and how many cells a load has forgotten. `TileVisibility` does the same for a game on a grid | `geometry`, `interfaces` |
| `fog_of_war_view` | The fog texture, and the view cones as draw lists | `fog_of_war`, `interfaces`, `platform`, `tile_streaming` |

## A level

`static_world` holds what blocks a body: what stands still, and platforms and doors that the game moves. The game lists solids and gives a ground, and a tree of boxes finds the solids. The ground is any `interfaces.Terrain`, for example `interfaces.FlatGround` or `landscape.Terrain`.

```blood
let solids = [
    static_world.Solid.floor(math.Vec2.new(-5.0, -5.0), math.Vec2.new(5.0, 5.0), 0.0, 0.2),
    static_world.Solid.wall(math.Vec2.new(-5.0, -5.0), math.Vec2.new(5.0, -5.0), 0.2, 0.0, 3.0),
    static_world.Solid.ramp(math.Vec3.new(5.0, 0.0, 0.0), math.Vec3.new(9.0, 2.0, 0.0), 2.0)
]
let world = static_world.StaticWorld.new(move solids, interfaces.FlatGround { height: -0.2 })
let place = world.for_body(move_config)
let exits = static_world.TriggerVolumes.new([static_world.TriggerVolume { shape: static_world.box_shape(math.Vec3.new(9.0, 2.0, 0.0), math.Vec3.new(1.0, 2.0, 2.0), 0.0), value: "cellar" }])
let tracker = static_world.TriggerTracker.new()
let events: Vec<static_world.TriggerEvent> = []
```

One step of the game:

```blood
let _ = body.step(place, move_config, input, dt)
events.clear()
tracker.update(exits, 0, static_world.Body { position: math.Vec3.new(body.position.x, body.foot_height, body.position.y) }, mut events)
```

- `for_body` gives the world as one body meets it. The radius and the step height come from the `MoveConfig` of the body, and its height is the second argument.
- The camera asks for one storey: `rig.update(place.at_height(body.foot_height), target, width, height, dt)`.
- `world.cast_ray` hits the ground and the solids. A hit on the ground has no `solid`.
- `set_enabled` takes a solid out of the world, for example an open door.
- `add_solid` and `remove_solid` work at any time. An id stays the same, and no later solid gets it. After a solid has gone, give its `bounds` to `RigidBodies.wake_area`, because loose bodies that sleep do not see it.
- `place.build_tiles(grid)` makes a `pathfinding.TileGrid`. Deep water, steep ground and solids block a tile. After a change such as a closed door, `place.update_tiles(tiles, min, max)` looks at one area again. `Pathfinder`, `PathFollowers` and `FlowField` see the change by themselves.
- The tiles hold one layer: the ground and what a body can step on from it. They do not lead to an upper storey.
- A body walks into water up to `Config.max_wading_depth` and stops there. A floor or a ramp over the water carries it.
- `move_solids` moves platforms, lifts and sliding doors. `docs/guide/movement.md` has an example.
- A body slides down ground and solids that are steeper than `Config.max_slope`, in metres of rise for each metre of way.
- Each solid takes a material as its last argument. `SurfaceKinds.kind` answers it for steps on that solid.
- `samples/room` builds its level on flat ground, and `samples/hills` on hills with water.

## A level from a file

Three modules read or hold what stands in a level:

| You have | Take |
|---|---|
| A level that you build in the level editor of the engine | `levels` |
| A scene file of another editor, or a config file | `scene_files` |
| Thousands of instances to find near a point, to hide or to move while the game runs | `placed_objects`. It has no file of its own |

- `levels` keeps the data. `static_world`, `placed_objects` and the renderer keep what the game makes of it.
- An id belongs to one item for ever. A deleted id never comes back, because the file keeps `next_id`.
- `level_editor` has no window. A game with another look of the editor writes its own view on it.
- `docs/guide/world.md` shows how a game loads a level and turns the editor on.

## Loose things

`rigid_bodies` moves crates, balls and barrels. Its method is sequential impulses with warm starting, in short substeps with soft contacts. A stack stands still, and a pile at rest falls asleep. 500 moving crates take about 1.3 ms of a step on an Apple M5, and bodies that sleep take nothing.

Several modules move things. Take the smallest one that does the job.

| What moves | Module |
|---|---|
| Things that push each other, stack, roll or tip over | `rigid_bodies` |
| Items that the player drops or throws and picks up again. They do not touch each other | `dropped_items` |
| Sparks, drops and throws that change no rule | `effects` |
| A person who falls limp | `ragdoll` |
| A person who dies in a recorded fall, slides on from the hit and stays | `corpse_slide` |
| A tree or a bridge that breaks and falls in a fixed way | `destruction` |
| A person who walks, jumps and climbs | `character_controller` |
| A car, a motorcycle or a tracked vehicle | `vehicles` |

- `rigid_bodies.Solids` asks the game for what stands still. `static_world.StaticWorld` and `collision.Colliders` answer it. `NoSolids` is for a world with only a ground.
- A body meets the ground at its corners or its ends. A ridge that is narrower than the body can go through its side.
- `rigid_bodies` has no joints and no soft bodies. Water does not carry a body. `vehicles` moves cars, and moving solids let a car carry and push loose things.
- `samples/ragdoll/run.sh limp` prints how a limp body falls and comes to rest.
- `samples/crates` shows it, and `samples/driving` shows a load in a van.

## The ground

These traits ask a game about its ground. `static_world` answers all of them but `vehicles.Environment`, which `vehicles.StaticRoad` answers for a `static_world`. A game that answers them itself writes only the methods without a ready answer.

| Method | Who asks | What a simple game answers |
|---|---|---|
| `interfaces.Terrain.height` | Each module that stands on the ground | The height in metres |
| `interfaces.Terrain.slope` | `static_world`, `rigid_bodies`, `ground_view`, `plants_view`, `vehicles`, `dropped_items` | Ready: it compares four heights around the point |
| `interfaces.Terrain.water_height` | `static_world`, `ground_view`, `plants_view`, `water_view` | Ready: no water. Else the height of the water surface, also where the ground is above it |
| `interfaces.Terrain.ray_distance` | `static_world`, `rigid_bodies` | Ready: it walks along the ray. Ground that is thinner than 0.25 m can slip through |
| `interfaces.Terrain.shape_distance` | `static_world` | Ready: the shape meets the slope ahead of its lowest point, or below the end of its way. Ground that bends within the size of the shape can touch it earlier |
| `interfaces.WorldQueries` | The game, for shots, sight, sweeps and overlaps | `static_world` answers it when its ground answers `SurfaceKinds` |
| `interfaces.SurfaceKinds.kind` | `vehicles` for the grip of the wheels, and the game for footsteps | Ready: 0 |
| `interfaces.RayTest.free_distance` | `camera_rig` | Ready: nothing is in the way |
| `camera_rig.ViewBounds.bounds` | `camera_rig` | Ready: no bounds |
| `camera_rig.CollisionQuery.floor_height` | `camera_rig` | The floor under the camera. `soft` is true when the camera asks for the shape of the hill, and false when it must not go through the floor. A simple game ignores it |
| `camera_rig.CollisionQuery.free_distance_outside` | `camera_rig`, after `free_distance` | Ready: `far`. A game with separate indoor walls answers the distance to its outer walls |
| `character_controller.Environment.floor_at` | Each step of a body | The highest floor that the foot can reach. In the first step `foot` is NaN: answer the ground |
| `character_controller.Environment.push_out` | Each step of a body | The nearest free position. Deep water belongs here, because this stops a walking body |
| `character_controller.Environment.speed_factor` | Each step of a body | 1.0 |
| `character_controller.Environment.ground_height` | Sliding | The height of the ground without floors |
| `character_controller.Environment.slope_excess` | Sliding | `.None` where a body can stand. Else how much too steep the ground is |
| `character_controller.Environment.is_deep_water` | Sliding, the target of a jump, the next points of a path | True where a body cannot stand |
| `character_controller.Environment.air_floor_at` | Each step in the air, ledges | Ready: `floor_at`. Better with a small step height, or a falling body snaps up to an edge |
| `character_controller.Environment.push_out_in_air` | Each step in the air | Ready: `push_out`. It needs the same small step height |
| `character_controller.Environment.headroom_at` | Each step of a rise, ledges | Ready: no ceiling. Else how far the body can rise |
| `character_controller.Environment.floor_motion` | Each step on a floor, ledges | Ready: the floor stands still. Else how far it carried this point in this step, its turn, and the speed of a belt |
| `character_controller.Environment.max_floor_slope` | Sliding | Ready: a body never slides on a floor with a `structure`. Else the steepest slope on which it stands |
| `vehicles.Environment.gravity` | Each step of a vehicle | 9.81 |
| `vehicles.Environment.is_inside` | Each step of a vehicle | False beyond the edge of the world |
| `vehicles.Environment.level` | Each step of a vehicle | The number of the storey at this height, for example of a bridge. A world with one storey answers 0 |
| `vehicles.Environment.ground_height` | Each step of a vehicle, for each wheel | The height of the ground or the floor of this level |
| `vehicles.Environment.ground_type` | Each step of a vehicle | The index into `Kind.ground_types` |
| `vehicles.Environment.ground_change` | Each step of a vehicle | `.Slope` with the rise for each metre of the way. `.Ledge` with the height of a step, which is below 0 on the way down |
| `vehicles.Environment.find_obstacle` | Each step of a vehicle | What the circle of the probe touches. `obstacle_from_box` makes the answer |
| `vehicles.Environment.find_person` | Each step of a vehicle | The person in the circle of the probe, or `.None` |
| `vehicles.Environment.wetness` | Each step of a vehicle | Ready: 0, dry. 1 is wet |
| `vehicles.Environment.water_depth` | Each step of a vehicle | Ready: 0 |
| `character_controller.PathCorridor.is_corner_free` | Before a corner of a path | True where the person can cut the corner |
| `character_controller.PathCorridor.is_crossing` | At each point of a path | True where the person must jump or climb |

## Screens

Every ready screen of the engine has the name `Screen` in its module and the same shape. So a game that knows one of them knows all.

| Function | What it does |
|---|---|
| `Screen.new(...)` | Takes the words and the look. It takes no position |
| `open(..., now)` | Shows the screen |
| `handle_input(context, ...) -> Event` | Reads one frame of input. `context` is a `game_ui.ScreenContext`, and the model of the screen follows it. The answer says what the player wants. `Event.Closed` says that the player closed the screen |
| `update(canvas, area, ..., now)` | Runs once in each frame, before `draw`. A screen that measures no text takes no `canvas`. `area` is where the screen lies in this frame, so the screen follows the window |
| `draw(canvas, ..., now)` | Draws the screen, also while it fades out. It changes nothing |
| `close(now)` | Closes the screen from outside |
| `is_open()`, `is_visible(now)` | An open screen takes input. A visible screen is open or still fades out |

- `game_ui.ScreenContext.new(input, actions, canvas.scale, now)` holds the input of the frame, the menu actions, and the pointer in points of the canvas. If a part of the game above the screen has the pointer, pass `false` for `is_pointer_free`.
- Every screen works with the direction keys, `Confirm` and `Cancel` of `controls.MenuAction`, so also with a gamepad. `game_ui.RectFocus` moves a selection between rectangles by direction. `game_ui.Cursor` is a pointer that the mouse moves freely and the direction keys move from one rectangle to the next. `Confirm` is its button, so a held `Confirm` drags.
- `game_ui.Rect` gives the areas: `canvas.area()` is the whole window, `place` puts a size at an anchor with a margin, and `row`, `column` and `grid_cell` divide an area.
- When two screens are open, only the one on top gets input. `game_ui.ScreenStack` holds the open screens of a game, and `top` tells which one it is. The others still get `update` and `draw`.
- The HUD is always open and fills the window. So `hud.Screen` has no `open` and no `close`, and its `update` takes no `area`.
- A game with its own art takes the part without a look, for example `radio_screen.ScreenState`, and draws it.

```blood
if screens.top() == .Some(.Radio) && radio_view.handle_input(context, mut radio, hour) is .Closed { screens.close(.Radio) }
radio_view.update(mut canvas, canvas.area().place(460.0, 300.0), radio, radio_events, now, dt)
radio_view.draw(mut canvas, radio, hour, now)
```

`samples/room` opens every screen this way.

## Menus

`menus.Screen` is the main menu and the pause menu. The game gives the rows of both in `menus.Texts`, and the sizes in `menus.Style`. The colours come from the `game_ui.Theme` of the canvas.

```blood
let texts = menus.Texts {
    title: "MY GAME", rows: [(.Continue, "Continue"), (.NewGame, "New Game"), (.Load, "Load"), (.Settings, "Settings"), (.Quit, "Quit")]
    pause_title: "PAUSED", pause_rows: [(.Resume, "Resume"), (.Save, "Save"), (.Load, "Load"), (.Settings, "Settings"), (.MainMenu, "Main Menu"), (.Quit, "Quit")]
    slot_names: ["Slot 1", "Slot 2", "Slot 3"]
}
```

These texts have a default value. A game in another language sets all of them:

- `slot_names`, with no default: the rows of the save page and the load page, one for each slot of the player.
- `autosave`, "Autosave": the rows of the autosave slots on the load page. With more than one slot a number follows.
- `new_game`, "New Game", and `loading`, "Loading": the loading page.
- `load_failed`, "This save does not load": the main page after `show_load_failure`.
- `overwrite`, "Overwrite this save?", with `yes` and `no`: the question before a save goes over an old save.
- `back`, "Back": the last row of each page.
- `empty`, "Empty", `broken`, "Damaged", and `outdated`, "Old version": fallback labels for slots without a readable save. A specific reason from the reader takes precedence.

A game without saves leaves `slot_names` out, has no `Save` and `Load` row, and passes `save.SlotList.new(0)`.

- `open` shows the main menu. `open_paused` shows the pause menu over the game. There `Resume` and `Cancel` close the menu and return `Closed`.
- `Save` and `Load` open a page with the slots. `MenuEvent.Save(slot)` and `MenuEvent.Load(slot)` name the slot. The save page stays open and shows the new save as soon as the `save.SlotList` holds it. The menu asks before it saves over an old save.
- The load page includes autosaves and opens even when every occupied slot is unreadable. Continue selects only a readable slot. The save page shows only manual slots.
- `set_row_enabled(item, false)` turns a row off, and `set_row_text(item, text)` changes its text.
- `menus.ListPage` is a page of your own rows, for example levels. A row has a name, a detail, a value on the right, `is_enabled`, and `disabled_reason`.
- `menus.ListScreen` shows the same rows in a panel over the game, for a shop or a job board. Its controls come from `widgets`, so one call, `update_and_draw`, reads the input and draws.
- `main_menu.saving_locked` turns `Save` off, for example during a fight.
- After `NewGame` and `Load` the menu shows a loading page. The game calls `main_menu.set_load_progress`, and then `close`. If `main_menu.has_loading_page` is false, the menu closes at once, for a game that loads in one frame.
- If a save does not load, call `main_menu.show_load_failure`. It reopens the main page with the optional reason passed after the time, falling back to `load_failed`.
- After `MenuEvent.MainMenu` the game ends its session and calls `open`.

## Talks

A name in a condition or an action of a talk belongs to the game or to the talk. `dialogue.Story` asks the game first, through `interfaces.ValueSource<str>`. If the game answers `.None`, the talk keeps the value in its own memory.

```blood
impl interfaces.ValueSource<str> for Bag {
    fn find_value(bag: Bag, who: u64, what: str) -> Option<f64> { if what == "batteries" { .Some(bag.batteries.to_f64()) } else { .None } }
}
```

- `StoryEvent.ValueChanged` reports each changed value with its old and its new number. For a value of the game, the game must set it before it calls `next_event` again. `dialogue_screen.Event.ValueChanged` is the same for the ready screen.
- `Story.player` is the `who` of each question.
- A game without own values passes `dialogue.NoGameValues {}`.
- `dialogue_screen.Screen` takes its whole layout from the area of each `update`. Without a `Style` it is a plain panel in the colours of the theme. `Style` holds the fonts, the sizes, the colours of each kind of row, the colour and the effect of each voice, the ruler and the edge.
- A game that runs its talks with `talks.Talks` calls `open_panel`, then `show` with the entries of the record and the offers of `Cast.offers` after each step, and reads the answers with `handle_panel`. A game may add the reasons of a rank to `OfferedCheck.modifiers`, and the card of the check lists them.

### What a talk causes

`talks.Talks` runs the open talk and carries out the standard actions. The game gives it `People` and a `dialogue.Cast`, and with each call its `Values` and its `Pack`. `talks.Bag` is a `Pack` of `inventory.Container`s and an `ItemTable`. A game with a pack of its own implements `Pack` itself.

| Arguments | Action | What it does |
|---|---|---|
| An item and a count | `give`, `take` | Moves items through `Pack`. `Outcome.ItemsRefused` says why something did not fit |
| A person | `join`, `leave` | Changes the party within `companions.Approval.max_party_size` |
| A person and a number | `opinion` | Changes the opinion. At `leave_threshold` the person leaves |
| A text | `message` | `Outcome.Message` |
| A thought | `think` | `Outcome.Thought` with its id |
| A talk | `talk` | Opens it when this one ends |

An empty person is the one who is spoken to. The memory of the story keeps the party as `party_ID` and the opinions as `opinion_ID`, so they save with the talks.

`Values` answers these facts in a condition: `item.ID` as a count, `skill.ID` as a rank, `passive.ID` as the rank with `passive_bonus`, `trait.ID` and `party.ID` as 0 or 1, `opinion.ID`, `hour` and `day`. `own` holds the facts of the game. Everything else is a flag of the memory.

After `start` and `answer` the game takes `outcomes`: it shows what is to be shown, and carries out `Own` and `ValueChanged`. `record` holds the rows of the open talk and its choices, and is `.None` when the talk is over.

The file can name the ids of the game in `names`, so that a wrong item or person is an error in `Story.load`, in the editor and in `tools/check_dialogue.sh`:

```json
"names": {
  "item": [{ "file": "items.json", "at": "tools" }, { "file": "items.json", "at": "food" }],
  "person": [{ "file": "levels/town.tscn", "with": "Talk" }],
  "thought": [{ "file": "thoughts.json", "at": "thoughts" }],
  "skill": ["courage", "perception"]
}
```

A source with `at` takes the keys of an object or the `id` of each entry of a list, and `*` means each member. A source with `with` takes the nodes of a scene that have this property, or the names of the objects of a level (`.json`) whose `data` has this key. A text is an id. Files count from the folder of the dialogue file. The standard kinds are `item`, `person`, `thought`, `skill` and `trait`. A kind without a list is not checked.

### Edit talks in the editor

A dialogue file of the project opens from the list **Files** at the left of the editor as a tab in the middle: a JSON file with an object `talks`, in the folder of the project or in its folder `assets`. The list **Talks** below the files holds the talks and the asides. **Edit** shows the lines of the chosen talk in reading order, with the answers below their line, and the inspector at the right has the fields of what is chosen. **Play** plays the talk with the session of the engine and with the values that you set in the inspector.

- A field takes its text over with Enter. A condition is written as in the file, `coins >= 5`, and several stand with `;` between them.
- An effect is `set NAME NUMBER` or `add NAME NUMBER`.
- A standard action is its name and its arguments, for example `give rope 2`. The file stores `{"action": "give", "args": ["rope", "2"]}`. The section "What a talk causes" lists them.
- Declare an action of the game in the file's `actions` object, with the kind of each argument: `{"ring": ["text", "count"], "door": [["open", "close"]]}`. A kind is `text`, `number`, `count`, `talk`, `any`, the name of a list in `names`, or a list of allowed words. A whole number means that many arguments of any kind. Type `call ring ["bell", "2"]` in **Then set**. The editor checks the name and each argument. **Play** shows the call and the game carries it out. A declared action with the name of a standard one takes its place. A game using `next_event` collects calls with `take_actions` after each event.
- `facts` declares groups of facts of the game in the same way: `{"door": ["open", "locked"]}` allows `door.open` and `door.locked` in a condition.
- The `speakers` object maps each name to a list of tags. Those tags and the line's own `tags` can trigger asides. Use `if` to check a named value. Select a talk to edit the file's `speakers`, `actions`, `facts` and `names` as JSON objects. All default to empty.
- A way is the id of a line. Several branches are `ID if CONDITION and CONDITION; ID`. The last branch has no condition. An empty way ends the talk.
- Save refuses while the parser finds an error. An entry that nobody changed keeps its bytes. A changed entry is written in the layout of `samples/dialogue_tree/dialogue.json`.
- `tools/check_dialogue.sh [FOLDER or FILE]` prints the same problems in a shell. Its exit code is 0 without an error, 1 with one and 2 when it cannot check.

The tab reads the keys of `dialogue.Story`. A game that reads its talks with a parser of its own has other keys, and the tab does not open its file.

## Thoughts

A thought is a short text that comes to the character of the player: a tag, a text, and the words that go into the journal when the player keeps it. `thoughts.Thoughts.load` reads them from a file:

```json
{
  "noticeMeters": 15,
  "names": { "surfaces": ["grass", "snow"], "events": ["catch"], "skills": ["keen"], "maxText": 140 },
  "thoughts": [
    { "id": "snow", "tag": "snow", "text": "Snow slows me down.", "journal": "Every step is loud.", "when": "ground", "what": "snow" },
    { "id": "third", "tag": "fish", "text": "Three already.", "journal": "Good water.", "when": "event", "what": "catch", "count": 3 },
    { "id": "sign", "tag": "sign", "text": "An old sign.", "journal": "Somebody kept this road.", "when": "notice", "prop": "Sign3", "skill": "keen", "rank": 2 }
  ]
}
```

| It comes | `when` | Fields |
|---|---|---|
| When the person steps on this ground | `ground` | `what`, `count`, `again` |
| When this part of the day begins. It can go over midnight | `hour` | `from`, `to`, `count`, `again` |
| When the game sends this event, or at the `count`th time | `event` | `what`, `count`, `again` |
| Once, within `noticeMeters` of a thing, or of a place `[x, z]` in metres | `notice` | `page`, and `prop` or `at` |
| When `if` and the skill turn true | `condition` | `again` |
| When the game or a talk calls it | none | `again` |

Each thought can have `if` with conditions as in a talk, a `skill` with a `rank` or a `difficulty`, and a `talk` that starts with it. `again` is the time until it may come once more, in the unit of `barks.Context.time`. Without it a thought comes once.

- The game gives `thoughts.Names`: its surfaces, events, skills, pages, things, talks and difficulties, the bonus that stands in for the dice, and the most letters of each text. The file can hold the same in `names`, for the editor and the check. A wrong name is an error, and so is a difference between the two. A list that neither gives is not checked.
- `update` takes a `barks.Context`, the ranks in the order of `Names.skills` and a function that gives the value behind a name. `send_event` and `call` take the same. A new thought waits for a quiet moment (`can_show`) and then goes into `journal.Offers` by its index.
- `place_things` says where the things of a page stand, and gives back the names that are not there. `move_thing` follows a thing that moves.
- `pending_talks` holds the talks that the thoughts have started. The game takes them out.
- `keep` turns an offer into an entry of the journal. `open_ids` and `restore_offers` save the offers by their ids, and `save_state` and `restore` do the rest.
- `hud.Banner.draw_styled` shows the tag of a new thought in the look that the game gives with `hud.BannerStyle`.

### Edit thoughts in the editor

A JSON file with a list `thoughts`, in the folder of the project or in its folder `assets`, opens from the list **Files** as a tab in the middle. The list **Thoughts** at the left and the table in the middle show every thought with what brings it. The filter looks through all fields. The inspector shows the texts, the trigger with only the fields that this kind uses, the condition and the talk. **File** holds `noticeMeters` and `names`.

- Where the file names what a field can hold, the field is a menu. The menu of **Starts talk** has the talks of the project.
- Another kind of trigger drops the fields that it does not use. Undo brings them back.
- **Play** sets the hour, the ground, what is in sight and whether the moment is quiet, and sends events. Each step names the thoughts that come, and why another one stays away. The ranks and the values stand at the right.
- Save refuses while the parser finds an error or the file has changed on disk. An entry that nobody changed keeps its bytes.
- `tools/check_thoughts.sh [FOLDER or FILE]` prints the same problems in a shell. Its exit code is 0 without an error, 1 with one and 2 when it cannot check. With a folder it also checks the talks.

## Quests

`quests` holds the rules of the quests, `journal` holds the texts that the player reads, and `dialogue` holds the talks. None of them knows another one. The game connects them.

- `quests` to `journal`: the game loops over `take_events`. On `StageReached`, `Completed` and `Failed` it adds the text of the stage with `Journal.add`. The journal keeps its texts when a quest goes on, so it is the history. `quests` always tells the present state.
- `quests` to `dialogue`: a condition of a talk names a value, for example `"if": "has_all_coins == 1"`. The `interfaces.ValueSource<str>` of the game answers it with `quest_log.is_at(.LostCoins, .Report)` or `quest_log.status(.LostCoins)`.
- `dialogue` to `quests`: an answer in a talk sets a value, for example `"do": [{ "set": "returned_coins", "value": 1 }]`. The game gets `ValueChanged` and calls `quest_log.report(.ReturnedCoins)`.

A quest starts with its first stage. When all required objectives of a stage are done, the quest goes on to `next` of the stage. An objective with its own `next` is a choice: it leads there at once, whatever else is open. A stage without objectives is an ending.

## A bag

`inventory_screen.Screen` shows a `Vec` of `inventory.Container`. The id of an item must be unique in all of them. The rules of the game implement `inventory.ItemRules` and `inventory_screen.ItemInfo`.

```blood
match bag_screen.handle_input(context, mut containers, rules) {
    .Used { id, container } => eat(mut containers[container], id)
    .Split { id, container, count } => { let _ = containers[container].split(rules, id, count, new_id()) }
    .Dropped { item, from } => put_on_ground(move item)
    .Closed => screens.close(.Bag)
    .Moved { .. } | .Nothing => ()
}
bag_screen.update(canvas.area(), containers, rules, now, dt)
bag_screen.draw(mut canvas, now)
```

- The screen moves the items itself, and then reports `Moved`. It takes a dropped item out of its container and gives it to the game. `Used` and `Split` are wishes, and the game does them.
- The player drags an item, or opens its menu with the right mouse button or `Secondary`. A double click moves the item to the next container. With only one container it uses the item.
- A held `Confirm` drags with the keyboard and the gamepad.
- The screen sees each change of the containers, so the game may change them at any time.
- `inventory_screen.Style` holds the sizes and how many containers stand in a row. The screen lies in the middle of its area, and gets smaller if the area is too small. `Screen.size` tells how much room it wants without its margin.

## Items with their own look

`inventory_screen.Board` holds panels and items. It knows no rule of the game.

1. Add each panel once with `set_panel`: a grid or a slot. If two panels overlap, the first one counts. A panel with an `outer_margin` keeps a near miss from being a drop outside.
2. After each change call `begin_update`, then `update_item` for each item, then `end_update`. The board moves each item from its old position to its new one. After `reset_layout` the items appear in place at once.
3. Update a `game_ui.Cursor` with the input and give it to `handle_input`. It returns a `BoardEvent`: `DragStarted`, `Clicked`, `RightClicked`, `Dropped`.
4. In each frame call `update_drag` with the aim. If it answers yes, try the move without keeping it, and tell the board with `set_can_drop` if it fits. Then call `update`.
5. On `Dropped` move the item in your own state, show all items again, and call `end_drag` last.

A game paints the items from `ItemView.pose` and the panels from `SlotPanel.highlight`. `Board.draw` is a ready painter for items with an `ItemLabel`. `inventory_screen.Screen` does all five steps for the containers of `inventory`. `ContextMenu` is a short list beside an item. `RecipeList` lists what the player can make.

`game_ui.CachedMesh` and `game_ui.CachedImage` keep shapes that do not change, but no text. Draw the text again in each frame.

`stats_screen.Screen` takes its words from the game in `stats_screen.Texts`. `menus` has English default values for its common words, and a game can set each of them.

## Buffers of a frame

`platform.RingBuffer` holds three buffers, one for each frame that the graphics card can still read. `RingBuffer.next_buffer` takes the size that the frame needs and makes the buffer larger if it is too small. So no draw list needs a fixed limit.

Call `next_buffer` once a frame and write the data at once: the buffer is only lent. `current_buffer` gives a `platform.BufferRef` to bind in the same frame. A frame that bound a buffer keeps it until the GPU is done, also when the ring frees it to grow.

## Owners of GPU and sound memory

`platform.Buffer`, `PrivateBuffer`, `RingBuffer`, `Texture`, `SparseHeap`, `ShaderLibrary`, `Fence`, `UploadMemory` and `AudioFile` have one owner, and `free` takes them. Another place that needs the same buffer or texture keeps a `BufferRef` or a `TextureRef` from `as_ref`. `replace` frees the old resource and stores the new one. `Shaders.library` only lends a library. `game_ui.CachedMesh` and `game_ui.CachedImage` work in the same way.

## Shaders

An engine shader belongs to its module. The character renderer uses `camera.metal`. The other shaders use Slang and name their dependencies with `#include "name.slang"`.

`Shaders.precompile` compiles the named files on all cores. `Shaders.library` gives a compiled file, and it fails with the name of the file if `precompile` did not get that name. `App` compiles its own files and the files in `AppConfig.shader_files`, and keeps them in `App.shaders`.

A file of the game wins over a file of the engine. So a game adds its own icons to `game_ui` with its own `ui_icons.slang`, and sets the depth of `line_renderer` with its own `line_renderer_style.slang`.

`Shaders.enable_reload` is for development. After it, `Shaders.reload_changed` compiles the files that changed and gives their pipelines the new functions. A `platform.Pipeline` that a module keeps draws with the new shader, so no module does anything for it. If a shader has an error, its old form stays and the report holds the text of the error. Structs that Blood shares with a shader come from the program, so a change there needs a build.

A module supplies shared structs and bindings in the `slang` field of `platform.ShaderHeader`. Build the Metal and SPIR-V sources with `tools/pack_shaders.sh`. This also checks the headers for the game helpers in `tools/shader_pack/game_headers.slang`. See `docs/roadmap.md` for resource slots and shader packaging.
