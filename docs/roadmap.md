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

These files must compile without an edit. So every public call that they use keeps its name, its parameters, its `needs` and its `fails`. A new field of a public struct has a default value, and a new parameter has one too.

## Threads

- Every core culls, sorts, writes instance rows and records commands. There is no thread for rendering, and none for the game. Only events of the window stay on the main thread, because macOS demands it.
- Parallel work goes through `std.tasks`. A public call of the renderer does not ask for `std.tasks.Tasks`. It provides `std.tasks.PoolTasks` inside, so old callers stay as they are. `BLOOD_THREADS` sets the number of workers.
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

## The editor

`apps/game_editor` has one file or folder for each panel, in `panels/`. It holds the state of the panel, its messages, its update and its view. `root.blood` is the only file that names all panels, and it only passes messages on. The picture of the game is in `stage/`. What several parts share is in `state.blood`, `games.blood`, `selection.blood` and `asks.blood`.

A new panel `Sound` is one new file and at most four lines in `root.blood`:

1. Write `panels/sound.blood` with `const SOUND: str = "sound"` and `fn sound_panel() -> Panel`. The struct `Panel` in `panel.blood` says what a panel can give: its edge, the words on its tab, its `draw`, and when the window calls it. All fields but the first four have a default.
2. Add `sound_panel()` to `every_panel`. A panel without state and without messages of its own is done now: it has its tab, and `show` of an agent opens it by its name. Without this line the compiler says nothing, and the tab is missing.
3. If the panel remembers something, write `struct SoundPanel` with a default for each field, and add `sound: SoundPanel = SoundPanel {}` to `Panels`. The panel finds it in `editor.panels.sound`.
4. If it has buttons or fields, write `enum SoundMsg` and `Editor.receive_sound`, and add `Sound(SoundMsg)` to `Msg` and its line to `pass_on`. The compiler names the line that is missing.

One line cannot do all of this, because Blood has no trait objects and a method of a trait reaches no service.

- A panel asks the game with `editor.ask_for_panel(SOUND, about, command, arguments)`, and its `take` gets the answer or the refusal. `editor.has_asked_for(SOUND, about)` is true until then.
- A panel does not change the state of another one. It calls a function of that panel, such as `show_problem`, or sends its message.
- Two workers can add panels at the same time. They meet only in the lists of `root.blood`, where both lines stay.
- `apps/agent_server/editor_tool.blood` tells agents the names of the panels in a text. A new name goes there too.

## Names of shared files

One worker at a time changes these, in the order of the plan: `docs/modules.md`, `package.blood`, `workspace.blood`, `modules/foundation/platform/{metal,objc_rt}.blood`, `modules/rendering/flat_renderer/renderer.blood`, `shaders/flat_renderer*.metal`, `modules/sound/game_audio/player.blood`, `apps/game_editor/{root,state,panel}.blood`.

An iteration that adds a module or a dependency writes the needed rows for `docs/modules.md` into its commit message. The person who merges puts them into the tables.

## Checkpoints

`tools/checkpoint.sh 0 --against COMMIT` plays the samples without a window, before and after, and compares the pictures. It writes the times of each part of a frame with all workers and with one.
