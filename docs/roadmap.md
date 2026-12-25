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

- Every core culls, sorts, writes instance rows and records commands. There is no thread for rendering, and none for the game. Only events of the window stay on the main thread, because macOS demands it.
- Parallel work goes through `std.tasks`. Only the entry of a program can provide `std.tasks.PoolTasks`, so each call that a normal frame of a game goes through asks for `std.tasks.Tasks` and hands it on. These are `App.present`, `App.present_scene`, `App.begin_scene_pass`, the calls between them, and the calls of `flat_renderer.Renderer` below them. `BLOOD_THREADS` sets the number of workers.
- `App.draw`, `App.begin_frame`, `App.begin_scene` and `flat_renderer.Renderer.draw` do not ask for it, because files that nobody changes call them without it. They provide `std.tasks.Tasks.Deterministic` inside and record on one worker. They serve pictures for files and the studio. No other path does this: a frame of a game that silently records on one core is a fault.
- The picture does not depend on the number of workers. Each chunk writes to its own place, and the order of draws comes from the data, not from who finished first.
- No worker waits for a lock in a frame. Each worker has its own upload memory.
- A warm frame allocates nothing, on any worker.

## Recording a frame

- A `platform.Frame` holds an ordered list of command buffers. They run in the order in which they were reserved, and workers may record and commit them in any order.
- `Frame.begin_pass` works as before, for games and for `character_renderer`.
- A large pass is recorded by several workers at once, into parts of the same pass. The parts run in the order in which they were made. The caller gets the last part as a plain `RenderPass`, so a game still draws into the open pass.
- `render_graph` takes passes that name what they read and write. It finds which can be recorded at the same time, and records them.
- All passes of the engine for one frame are recorded together as early as their data is known, not one stage after the other.

## The renderer

- `flat_renderer` grows. There is no second renderer. A model without maps looks as it did.
- People are drawn first into the surface targets, in a pass with the two old targets only: normal `Rgba16F` and tint `Rgba8`. Everything else follows with the new targets for material and motion. Their cleared value means "as before".
- A slot of a shader has one owner. The table of slots stands here, and a new slot is added to it in the same commit.

## Names of shared files

One worker at a time changes these, in the order of the plan: `docs/modules.md`, `package.blood`, `workspace.blood`, `modules/foundation/platform/{metal,objc_rt}.blood`, `modules/rendering/flat_renderer/renderer.blood`, `shaders/flat_renderer*.metal`, `modules/sound/game_audio/player.blood`, `apps/game_editor/{state,update}.blood`.

An iteration that adds a module or a dependency writes the needed rows for `docs/modules.md` into its commit message. The person who merges puts them into the tables.

## Checkpoints

`tools/checkpoint.sh 0 --against COMMIT` plays the samples without a window, before and after, and compares the pictures. It writes the times of each part of a frame with all workers and with one.
