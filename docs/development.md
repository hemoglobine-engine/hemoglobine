# Hemoglobine developer guide

Hemoglobine is a game engine written in Blood. On Apple silicon it draws with Metal. The Windows x64 build uses Vulkan 1.3. Most shaders are written in Slang and compiled for both backends. Character rendering and the editor’s shared game preview still require Metal and macOS respectively. See [build profiles](guide/start.md#package-a-game-from-the-editor), the [current scope review](engine-audit.md) and the [offline checkpoint record](engine-checkpoints.md) for setup and verification.

## Start

`samples/hello` opens a window with a model, a camera and a key. Its file has less than 60 lines. This is the main part:

```blood
fn run() needs { platform.Rt, std.sys.Fs, std.sys.Env, std.sys.Clock, std.sys.Stdio, std.tasks.Tasks } fails { platform.GpuError, platform.AudioError, fonts.FontError, std.sys.IoError, application.ScriptError } {
    let config = application.AppConfig { title: TITLE, shader_dirs: [SHADERS], font: "assets/fonts/IBMPlexSans.ttf", script: application.ScriptConfig.from_arguments() }
    let app = application.App.new(config)?
    let models = app.load_models("start", "assets/models", ["barrel"])?
    let barrel = app.renderer.instances.add(model_renderer.ModelInstance { model: models[0], position: math.Vec3.ZERO, is_moving: true })
    let sky = skylight.Sky.from_day(time_of_day.Day { month: 6, day_of_month: 12, hour: 9.0, latitude: 47.0 })
    let orbit = camera.Camera.orbit(math.Vec3.new(0.0, 0.5, 0.0), 30.0, 15.0, 4.0, 40.0)
    let runner = app.start(config)
    let previous_angle: f32 = 0.0
    let angle: f32 = 0.0
    while !app.input.quit_requested {
        let .Some(context) = app.next_frame(mut runner) else { continue }
        let paused = app.is_paused() != app.input.pressed.contains(.Space)
        app.set_paused(paused)
        for _ in 0..app.steps.count {
            previous_angle = angle
            angle += TURN_SPEED * app.steps.seconds
        }
        let rotation = math.Quat.from_rotation_y(std.f32.lerp(previous_angle, angle, app.steps.fraction))
        app.renderer.instances.update(barrel) { mut instance => instance.rotation = rotation }
        let top = app.begin_scene(orbit).world_to_screen(math.Vec3.new(0.0, 1.1, 0.0))
        let x = top.x / app.renderer.view.w * app.canvas.w
        let y = top.y / app.renderer.view.h * app.canvas.h
        let _ = app.canvas.draw_text(x, y, if paused { "Paused" } else { "Press Space to pause" }, game_ui.semibold(16.0), app.canvas.draw_list.theme.text, .Center)
        app.present(mut runner, move context, application.Scene { focus_point: math.Vec3.ZERO, sky })
    }
    app.stop(move runner)?
}
```

```zsh
samples/hello/run.sh                                  # shows it
tools/editor.sh                                       # "New project" starts with an empty level and a movable player
tools/new_project.sh "My Game"                        # the same from a terminal
```

[`docs/new_game.md`](new_game.md) leads to the pages of the guide. The first page explains the frame, the units and axes and the files.

## Agents and the editor

An AI agent and a person work on the same running game:

```zsh
tools/editor.sh                                       # the editor: a native window with the running game in it
tools/agent_server.sh                                 # the MCP server of the engine, which .mcp.json starts for an agent
```

The editor shows the game that runs, its objects with handles to move them, its level, its light, its log, its speed, and what agents do in it. Agents share the command interface for inspection and automation. Manual placement and approvals stay in the editor. [The harness guide](harness.md) lists the boundaries.

## Modules

Each folder `modules/GROUP/MODULE` is one module with one concern. [`docs/modules.md`](modules.md) lists the groups, and the modules in three tables: core, common and genre. It says what each one uses, and holds the rules that they follow.

## Look

A game chooses one of two ways:

- It uses `flat_renderer.Renderer`. It loads groups of models, adds instances, and gets a finished picture. It can draw particles, lines and its own things into the scene.
- It writes its own passes on `camera`, `shadows`, `lighting`, `shader_library` and `tile_streaming`. It can add its own fields to `View` with `camera.shader_header(fields)`.

## Sample options

| Sample | Options | What to inspect |
|---|---|---|
| Room | `--bounce --reflections` | A static triangle grid for diffuse light and a room capture behind screen reflections |
| Forest | `--materials --props --waves --fog --particles` | Layered soil, leaf cards, fallen trunks, boulders, lake waves, local mist and GPU pollen |
| Mountains | `--materials --trees --props --fog --waves` | Painted terrain, over 100,000 trees, rocky slopes, valley mist and a mountain lake |
| Hills | `HEMOGLOBINE_STREAM_CELLS=1` in the environment | [Streamed level cells](guide/streaming.md), upload and residency budgets |
| Outpost | Default | The stock platform changes as supplies arrive and leave |
| AI planning | Default | Navigation tiles, avoidance, squad cover, radio coordination and a behaviour tree |

For a heavier workload, Forest accepts `--dense` for 16,384 small stones and four outcrops. Crates accepts `--yard` for four conveyors with 576 independently driven rollers and 12 cargo crates. The [checkpoint guide](engine-checkpoints.md#analysing-measured-frames) explains how to compare worker settings.

The [picture guide](guide/picture.md#graphics-quality) lists graphics settings. Each example keeps its own gameplay and scene setup.

## Samples

`samples/room` is a small house with a garden. It uses `application` and `flat_renderer`. It combines simple models with [brass, parquet and glass](../samples/room/assets/MATERIALS.md). The poster is a decal. The door uses [recorded effects](../samples/room/assets/sounds/SOURCES.md). Sparks fly when the lamp goes on or off. `static_world` holds its walls, floors and door. It also opens each ready screen of the engine, all with the same calls and one `game_ui.ScreenStack`: inventory, journal, map, stats, dialogue, music, radio, turns, rest and menu.

```zsh
samples/room/run.sh
```

`samples/widget_gallery` shows each control of `widgets` on one screen: windows, a table, a graph, fields, a choice between cards and a shop.

```zsh
samples/widget_gallery/run.sh
```

`samples/hills` is a hilly ground with water and barrels. You walk over it in first person. It uses `ground_view` for the picture and `static_world` for the collision. `--areas` shows five marked areas on a slope from a fixed camera, with the options `--fill F`, `--heading D` and `--see-through`.

```zsh
samples/hills/run.sh
```

`samples/forest` is a hilly forest with grass and a lake. A figure walks through it with the camera behind it. R starts and ends rain, F does the same with snow, and N changes between day and night. It needs no model file, and it uses `plants_view`, `water_view`, `weather_view`, `ground_view` and `application`. `samples/forest/run.sh` starts it.

`samples/mountains` is a mountain range of two kilometres. You fly over it, and T passes the time, so the shadows of the ridges move. It uses `landscape`, `landscape_view` and `asset_cache`. `samples/mountains/run.sh` starts it.

`samples/country_roads` is a road network with crossings, 40 cars, a route and a round minimap. The ground loads behind the loading screen of `brand`. It uses `brand`, `roads`, `traffic`, `minimap` and `ground_view`. The roads are in `roads.json`. `samples/country_roads/run.sh` starts it.

`samples/flooded_ruin` is a ruin in a flooded wood, with a canal below vaults, torches and crystals. You walk through it in first person, and F flies along the canal. The whole place is a level of the editor: `level.json`, `kinds.json` and two prefabs. Its pieces come from `ruin_models.py`. `samples/flooded_ruin/run.sh` starts it, and `--measure` writes three pictures and the time of each pass into `out`. `--measure --fire` writes the pictures of one torch that `tools/fire_pictures.py` checks. Its torches burn with `fire_view`. With `--mirror-switch PillarRight` the key M takes that kind out of the water mirror and puts it back.

`samples/room/run.sh --help` lists the keys and the options. `--shot FILE` writes a picture and opens no window. `--shot FILE --screen map` writes a picture of one screen.

`samples/tactics` is a small turn-based tactics game on a grid: two sides, the cells that a unit can reach, a path with its length, cover, fog of war, and one shot in each turn. The active unit and the unit under the pointer have an outline. Click a blue cell to walk and an enemy to shoot. Its rules are in `game.blood`, and its window is in `main.blood`. `samples/tactics/run.sh` starts it. `--telegraphs` adds marked areas that fill up, and `--help` lists the options for them.

`samples/short_story` is a small yard with a house and a person who lost five lanterns, which give light. It opens with a cutscene, then a quest counts the lanterns, and a talk ends the quest in one of two ways. It has a tracker and a save slot (F5 and F9). It uses `cutscenes`, `quests`, `dialogue_screen` and `application`. The quest is in `quests.json` and the talk is in `talks.json`. `samples/short_story/run.sh` starts it.

`samples/crates` is a yard with stacks of crates, balls, barrels and a ramp. You push them, throw balls and set off explosions. It uses `rigid_bodies` and `static_world`. `samples/crates/run.sh` starts it. With `--script "wait 10"` it opens no window and prints how many bodies are awake and the lowest position of all. `--record FILE` keeps the input of a run, and `--play FILE` plays it again. With `--debris` it throws visual pieces at the north wall and the floor, and C throws more at the pointer.

`samples/driving` is a small hilly place with a road, a ramp and a van with six loose crates in its open back. You get in with E, drive with W A S D, slide with the handbrake on Space, and jump over the ramp. R makes the road wet and N makes it night. It uses `vehicles`, `rigid_bodies` and `static_world`. `samples/driving/run.sh` starts it. With `--script "key E; wait 2"` it opens no window and prints where the van is and how many crates it still carries.

`samples/outpost` is a small settlement on a grid. You place houses, workshops and rows of walls. The workers carry the goods and build them. Keys 1 to 4 pick a building, R turns it, a click or a drag places it, and X demolishes the building under the mouse. It uses `jobs`, `grid_placement`, `pathfinding` and `time_of_day.Calendar`. Its rules are in `outpost.blood`. `samples/outpost/run.sh` starts it. With `--surfaces batch` it stands in a yard that the program builds from `models.SurfaceBatch` when it starts, and with `--surfaces tiles` the same yard is cut into tiles. `--camera "X Z HEADING PITCH DISTANCE"` looks at another place.

`samples/animation` is one person in a small level with a ramp, steps and crates, in first and third person, with keyboard and mouse or a gamepad. It walks, runs, crouches, jumps, smokes, throws a stone, holds and reloads a rifle and gets up from the ground, in four bodies. `--creature dog --picture FILE` shows a dog. It needs the clips that `samples/studio` writes to `assets/animation/built`. `samples/animation/models.sh` makes its models, also one for each prop of `assets/props`.

```zsh
samples/animation/run.sh
```

The animation tab of the [editor](#agents-and-the-editor) plays each clip, shows its keyframes, foot contacts and issues, and changes a clip from keyframes with the mouse. The group **Animations** in the list of files chooses the human or an animal, and **Speed** in the inspector changes the speed of a four-legged gait. A clip, a prop or a style that changes on disk is loaded again at once. `samples/studio/run.sh --help` lists what the command line does with clips. [`docs/animation.md`](animation.md) explains how to add and correct an animation, and how to add a creature or a piece of clothing.

The other samples run in the terminal. This command builds and runs one of them. Put its name in the first line, and arguments at the end of the second line.

```zsh
sample=inventory_containers
mkdir -p samples/$sample/out && blood build $sample.main -o samples/$sample/out/$sample && samples/$sample/out/$sample
```

| Sample | What it shows | Modules |
|---|---|---|
| `inventory_containers` | Puts the same items into a backpack with cells, a belt with slots and an unlimited chest. Then it equips a helmet and a rifle, and shrinks the backpack | `format`, `inventory` |
| `dialogue_tree` | Plays two conversations with a guard from `dialogue.json`: conditions, a skill check, and flags that the second conversation remembers. `0,1` as argument picks the answers | `data_tables`, `dialogue` |
| `save_and_replay` | Drills through ice. A script presses the keys, saves and loads a slot. Then an input bot plays at random and looks for faults. Script commands as argument replace the script, for example `"keys D 5; status"` | `controls`, `format`, `menus`, `platform`, `replay`, `save`, `settings` |
| `turn_based_combat` | Five ships fight in turns by initiative, with two actions in each turn. It shows the turn order bar, target selection by menu actions, action points and the combat log | `controls`, `hud`, `interfaces`, `platform`, `turns`, `turns_screen`, `game_ui` |
| `journal_and_map` | A ship sails along a route. The journal gets game entries and player notes, the map reveals places and markers near the ship, and a saved game brings both back | `format`, `interfaces`, `journal`, `map` |
| `scene_objects` | Reads crates from a scene file, moves them, changes a skin and places buoys from a pool that grows. It prints which instances changed, then resets and restores them | `format`, `geometry`, `placed_objects`, `scene_files` |
| `landscape_and_weather` | Generates an island with a hill, a river, two groves and a hut, and prints it as a map. Then a day of weather passes: storms fell trees, and snow covers the ground | `data_tables`, `format`, `landscape`, `plants`, `polygons`, `rand`, `water`, `weather` |
| `town_simulation` | A small town for 90 seconds: a generated house, two people who walk to work and home, street lamps on a generator, and a grass fire that spreads with the wind and burns a barn. `--map` prints the houses as a block map instead: building fronts, open runs and variants. `--variants NUMBER` and `--seed NUMBER` change the variants | `data_tables`, `destruction`, `dropped_items`, `fire`, `fog_of_war`, `format`, `geometry`, `house_generator`, `interfaces`, `pathfinding`, `power_grid`, `street_grid` |
| `survival_systems` | Four days on a space station: loot, algae tanks that regrow, crafting, a worn air filter, needs, experience, a welding task, a crew with a schedule, a cat that follows, a climbing rope, and a night of sleep | `companions`, `crafting`, `format`, `gathering`, `interaction`, `interfaces`, `item_condition`, `loot`, `needs`, `npc_schedule`, `rand`, `rest`, `ropes`, `stats` |
| `animal_behavior` | Sheep flee from a running child, and a goose guards its goslings and charges. Then night comes, and a saved state brings the animals back | `animals`, `format`, `interfaces` |
| `ai_planning` | A rover chooses a reachable site and plans its route on a tiled mesh. The rovers avoid each other with ORCA and use a behaviour tree to coordinate a survey | `behavior_tree`, `navigation_mesh`, `pathfinding`, `squads`, `utility_ai`, `world_navigation` |
| `legged_locomotion` | A robot with six legs walks over the moon. Its rig and walk clip are built in code. It prints each footstep with dust or cracks, two portraits before and after a tank is unequipped, and a map of the footprints | `appearance`, `camera`, `effects`, `format`, `geometry`, `interfaces`, `locomotion`, `portrait`, `rand`, `skeleton` |
| `gait` | Runs one body through quick changes of direction and prints how far its legs lean, cross and slip. Look at these numbers after each change of `locomotion` or `character_controller` | `character_controller`, `interfaces`, `locomotion`, `skeleton` |
| `tunes` | A radio with three stations, a dial, a tunnel, and two tapes. A folder as argument adds the music files in it. `--decode IN OUT` turns a sound file into a plain WAV file. `--play IN FOLDER` records how the player plays, seeks and loops a file, without a device, and `samples/tunes/measure_ogg.py` measures both. With `--sound` and `HEMOGLOBINE_HARNESS=window` the command `profile` and the page **Profiler** in the drawer of the editor show what the sound takes, and `--short` then plays 44 seconds that start in silence. With `--sound` it runs in real time, and you hear the signals of the cab, the tapes, the rain and the keys, at a loudness from 0 to 1 with `--volume`. `--waves FOLDER` writes one sound of each waveform. `--record` writes the speech channel over music and rain into `samples/tunes/out/speech`, and `python3 samples/tunes/measure.py` measures the files | `music`, `radio`, `rand` |

## Models and rigs

- `tools/models.sh FROM TO` makes `.body` files from Forma texts and from `.glb` and `.gltf` files of Blender or of a model pack. Each file holds all levels of detail, and that of a `.glb` or a `.gltf` its materials too. Their textures go into `TO/textures`, compressed by `basisu` (`brew install basis_universal`). Two colours in one plane would flicker, so the tool refuses such a Forma text and warns about such a `.glb`. [`docs/model_format.md`](model_format.md) describes the files.
- `tools/rigs.sh FROM TO` makes `.bdc` files from BoneDry texts.
- [`docs/guide/picture.md`](guide/picture.md) says where to get Forma and BoneDry.

## Rules

- The engine never names a game, or an object, a place or a file of a game.
- The engine holds no look of a game. The game gives its colours, fonts, shaders and paths.
- The game owns the main loop and calls the engine. `application.App.next_frame` gives it one frame at a time.
- A module uses only modules above it in the tables.
- A name says what the thing is, in the usual words of game development.
- Nothing depends on the frame rate.

## Check

Use Blood 0.0.26. Run this in the top folder:

```zsh
blood check
tools/modules.py
```

For a clean engine checkout, `tools/check_offline.py dd4ca6c3 --check-only` also checks the sample and app entry points, shaders, scenes, models and recordings. Omit `--check-only` to link every native program. See the [checkpoint record](engine-checkpoints.md) for Windows links and log locations. Neither form launches games.

`tools/check_clock.sh` visits every state of the rule for holding the game clock and compares each action with `timing.FixedClock` and `timing.Pace`. It ends with 0 when both are proven, 1 when one is broken, 2 when it cannot check and 3 when `--limit STATES` stopped it. Only `apps/check_clock` lists Blood's package `verify`. Keep it out of the packages of the engine and the games, because exported games must not contain it.

An agent that opens a picture must review it before it works on. [`docs/picture_review.md`](picture_review.md) explains this lock.

## Use it in a game

"New project" in the editor and `tools/new_project.sh` do all of this for a new game. For a game that exists:

1. Add this repository to the game as a Git submodule in `engine/`.
2. Write `workspace.blood` in the top folder of the game:

   ```blood
   Workspace { members: [".", "engine"], toolchain: "0.0.26" }
   ```

3. Add the engine to `deps` in the `package.blood` of the game:

   ```blood
   Dep { name: "hemoglobine", source: .Path { path: "engine" }, allow_ffi: true }
   ```

   Without `allow_ffi` the check says `ok`, but the build does not link.

Do not use a `.Git` source. Blood then allows only names that start with `hemoglobine.`, and the names here do not.

A game cannot read a private field of an engine type. It cannot add a method to an engine type either.

## Build the Mac editor

On Apple silicon, install [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26) and [Slang 2026.24.2](https://github.com/shader-slang/slang/releases/tag/v2026.24.2). The packager looks for their extracted distributions in `~/.blood/toolchains/v0.0.26` and `~/.local/slang`. Set `BLOOD_SDK` and `SLANG_SDK` to use other folders.

Run `tools/editor.sh --app` from a Git checkout to build `out/Hemoglobine Editor.app`. The packager includes the tracked workspace files, both compilers and their notices. The first launch installs a writable copy under `~/Library/Application Support/Hemoglobine/SDKs/`. Each new bundle keeps earlier workspaces intact. Building games can require Apple's command line tools and internet access to fetch locked packages.

For development, `tools/editor.sh` opens the checkout directly and `tools/editor.sh --build` builds only the editor executable.

## Release the Mac editor

Use the Mac and SDKs above, Python 3.9+, Git, and signed-in copies of the GitHub CLI (`gh`) and Codex CLI (`codex`). The release target is [hemoglobine-engine/hemoglobine](https://github.com/hemoglobine-engine/hemoglobine/releases). Use the script for each preview. Creating a release by hand on GitHub bypasses these checks.

1. Commit the engine changes. Run `tools/release.py prepare` from the engine checkout. This reads GitHub and writes only local files. It chooses the next numbered preview after the highest published `editor-preview-N`. An existing tag or draft for that number stops the run.
2. Read `out/releases/editor-preview-N/release.md` and compare each claim with the changed file named in `changes.json`. Check the affected games, replacement calls, save precautions and verification steps. For corrections edit `changes.json`, then run `tools/release.py review editor-preview-N` and read the result again. Replace `N` with the number printed by the script.
3. Once the reviewed commit is on GitHub at the tip of `main`, run `tools/release.py publish editor-preview-N`. This creates the tag at that exact commit and publishes a GitHub prerelease. The release body contains this preview’s changes. The downloads include the editor ZIP, `SHA256SUMS` and a cumulative `CHANGELOG.md` with older previews below the new one.

Preparation checks the committed tree in a temporary clone. Local edits, ignored files and old builds stay out. It checks the engine, editor and Hello sample, builds the app, verifies the SDK, then extracts the ZIP and checks the files and signature. Codex reads the changes between the previous release and that same commit in a read-only session. It writes features, fixes and project-specific migration steps. The script checks source paths against the diff, formats the notes and supplies the pin and rebuild commands. A changed path alone cannot prove a claim. Check the diff before publishing.

The release opens with **New features**. Check each changed area against the previous preview. List every distinct addition with its area, feature name and a sentence of up to 35 words explaining what someone can do. For example, **Cutscene contact sheets** — The inspector of the cutscene shows six frames from a saved cutscene without advancing the game. There is no cap on the number of features.

Fixes and migration steps have their own 600-word limit, with up to 5 fixes and 16 migration items. Group related edits and keep the steps that prevent broken builds or lost data. If a draft fails validation, correct `changes.json` and run `review` again. The ZIP stays the same.

If the commit or previous release changes, move the old output folder aside and prepare again. If an upload stops halfway, inspect GitHub Releases for a draft before retrying. The script never replaces a tag or deletes a draft.

Run `python3 -B -m unittest tools.test_release` to test the release flow without a build, Codex session or GitHub access.
