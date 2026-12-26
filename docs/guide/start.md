# Start a game

## Start

A person makes a game in the editor:

```zsh
tools/editor.sh
```

`tools/editor.sh --app` makes `out/Hemoglobine Editor.app`, which opens from Finder. The app begins with the start screen: the recent projects, the samples of the engine, "Open…" (⌘O) and "New project" (⌘N). "New project" asks for a name and a location. "Choose…" opens a folder dialog. "Create" makes the game, opens it and starts it. The button with four squares beside the name of the project, or ⇧⌘O, goes back to the start screen.

Only a person makes a game. An agent has no tool for it: it works on the project that the person has open, and `open_folder` of the MCP server follows them there.

The new game has its own Git repository with the engine at its last commit as a submodule in `engine/`, the starter code, a font in `assets/fonts`, a `package.lock` that Blood makes, `.mcp.json` and the skills of the engine. Changes of the engine that are not committed are not in the game, and the editor says so. If the last commit of the engine has no editor and no agent tools yet, no game is made: commit the engine first.

Start the game in the editor, or in its folder:

```zsh
blood run my_game.main
blood run my_game.main -- --script "wait 1"      # arguments for the game follow after --
```

The editor command "Make app" (palette, ⌘K) and the MCP tool `make_app` make the macOS app.

"Make web page" and the tool `make_web` build the game for a browser, into its folder `out/web`. The game needs two things: a struct `Game` with the calls that `web/frame.blood.txt` names, which draws rectangles, and a file `web.json` with its title and the art that goes into the page:

```json
{
  "title": "snake",
  "art": {
    "models": ["assets/models/cell.body"],
    "letters": { "font": "assets/fonts/PirataOne.ttf", "sizes": [30, 60], "texts": ["paused"], "signs": "0123456789" }
  }
}
```

The new game is a copy of `samples/starter`: a ball that rolls, jumps and collects coins, with a main menu, a pause menu, settings and a save slot. The engine owns the program and its frames: `main.blood` only calls `rules_game.run`. What happens in the game stands in `rules.blood`, as plain functions that hold no service. Its numbers stand in `numbers.json`, its level in `level.json`, the kinds of things in `kinds.json`, and what must be true of the level in `rules.json`. The numbers, the kinds and the level load again while the game runs.

When upgrading a project that calls `rules_game.run`, add `asset_cache.Pages` beside `platform.Rt` in the `provide` block of `main.blood`. The terrain renderer uses it to cache levels of detail. New projects already include it.

The Terrain panel creates an optional `terrain.json` beside the level. Drag on the map to sculpt or paint, then choose **Create terrain** or **Save**. The game reloads the grid during editing. Projects without that file keep their flat field. Terrain changes the rendered ground and the positions picked in the editor. Existing rules that read the single flat `world.ground` still use the field height.

| File | What it holds |
|---|---|
| `rules.blood` | The state that a save holds, and one fixed step |
| `commands.blood` | The actions and their keys |
| `menu.blood` | The texts of the menus, the settings and the page with the keys |
| `game.blood` | One frame: saves, input, menu, steps, scene |
| `main.blood` | The window, a script without a window, and the save worker |

`tools/app.sh` of the engine packs the app, for any game. Its first lines list the options. It builds the `mac_app` tool with Blood and uses the editor’s packaging steps for the files, icon, property list and signature. Both paths include `rules.json`, `terrain.json` and the terrain presets when present. By default, if the app holds a shader in Slang, packing starts the new program once with `--pack-shaders`. It opens no window, compiles the shaders into the app and ends, so a player needs no `slangc`. The game names each shader file of its own in `AppConfig.shader_files`.

To package without starting the program, pass `--compiled-shaders DIR` to `tools/app.sh`. Give the `compiled_shaders` folder from a pack with the same shader sources, entry points and Blood headers. The tool checks for both Metal and SPIR-V files. It cannot infer whether a custom game needs additional shaders. Keep the shader source folders in the file list so the application can find the matching cache entries. Alternatively pass `--quality low`, `medium`, `high` or `highest` for the editor profile layout. It adds engine shaders and starter fonts and writes `Resources/quality.txt`. With a quality preset and no file arguments, the Mac packer selects the same project files as the editor. Supplying explicit files replaces that list. A game with its own shaders can supply them under `shaders/` in the file list.

### Package a game from the editor

Open **Build** in the bottom panel or press ⌘K and search for **Show Build panel**. Choose **macOS** or **Windows x64**. Pick a package name, quality and an optional square PNG inside the project. To use a PNG from the Assets tab, select the file there, return to Build and choose **Use selected PNG from Assets**. The Mac uses the image for the app icon. Windows uses it for the game window. The executable keeps its original icon in Explorer.

**Save profiles** writes both targets to `build_profiles.json`. The Windows SDK and redistributable paths stay in the editor session. Clear the SDK field to use `LIB`. Leave the DLL path blank if the PC already has the Visual C++ x64 Redistributable.

**Build** uses the settings on screen and the saved game files. It makes a release build in a new `out/Name.app` or `out/Name-Windows` inside the project. Use a new name to keep an earlier build. The tab shows the current step, elapsed time and output. Choose **Stop build** to cancel.

Both targets include engine shaders, starter fonts and these project files when present.

- `assets/`, `materials/`, `levels/` and `prefabs/`
- `level.json`, `kinds.json`, `numbers.json`, `rules.json` and `terrain.json`

The engine samples also include any shared models, textures or data listed in `tools/sample_assets.tsv`. Each file keeps its path relative to the engine. An independent project with the same name gets its own files only.

The package stores `low`, `medium`, `high` or `highest` in `Resources/quality.txt`. The Mac build uses the game's `--pack-shaders` mode described above. The Windows build uses the offline shader packer below. For custom resource paths, use the command-line packers.

### Pack a Windows folder on macOS

Build a Windows x64 executable with the Windows SDK and the linker on your path. This example uses the built-in shaders and the assets of `hello`. Run it at the root of the engine.

```bash
sdk="$HOME/.local/share/hemoglobine/windows-sdk"
export LIB="$sdk/crt/lib/x86_64;$sdk/sdk/lib/ucrt/x86_64;$sdk/sdk/lib/um/x86_64"
mkdir -p out
~/.blood/bin/blood build hello.main --target x86_64-pc-windows-msvc -o out/hello.exe
tools/windows_app.py --program out/hello.exe --assets samples/hello/assets --app out/Hello-Windows
```

The destination must be new. By default, packing checks the executable, compiles the engine shaders on the Mac and validates the SPIR-V. To reuse a completed `tools/pack_shaders.sh` run, pass `--compiled-shaders PATH/TO/compiled_shaders`. The packer compares the Metal and Vulkan slots again and copies the original SPIR-V files for runtime binding rewrites. Use the same sources and Blood headers for the pack and the executable. It leaves the executable beside `Resources`. At startup that folder becomes the working directory. A game can open `assets`, and the engine reads `shaders` and `compiled_shaders`. A game with custom shader headers needs its own entries in `tools/shader_pack`.

For games with levels, rules or material folders, use `--project samples/starter` in place of `--assets samples/starter/assets` and supply the matching executable. This includes the standard project files listed under Build. Both options supply missing starter fonts. For additional game data, repeat `--data` for each JSON file. The Windows packer also looks for `terrain.json` beside the assets directory. The Mac packers look in the project root. When they find that file, they include it and fill missing presets in `assets/terrain` from the engine.

Use `--runtime PATH/TO/VCRUNTIME140.dll` with the x64 DLL from the redistributable, or install the Microsoft Visual C++ x64 Redistributable on the PC. Windows needs Vulkan 1.3. The character renderer still requires Metal. A cross-build checks linking. The packaging tool verifies the shaders. A Windows machine is needed to check display, audio and input.


### Inspect packaged samples

`tools/inspect_bundles.py` reads installed files without starting the game. Run it from the engine root with the name of a sample, the original shader pack and one or both package paths.

```sh
python3 -I tools/inspect_bundles.py outpost out/PACK/compiled_shaders \
    --mac out/Outpost.app --windows out/Outpost-Windows --quality high
```

It checks the project and shared files, fonts, shader sources, compiled entries and quality setting. On macOS it checks the arm64 architecture and signature. For Windows it checks the x64 executable format. Use a pack produced with the same sources and headers as the program. The comparison cannot determine which resources a future code path will request.

## The editor

```zsh
engine/tools/editor.sh .
```

It shows the running game with its objects, its light and its level, and builds it again with ⌘R. [`docs/harness.md`](../harness.md) lists what it has.

## The calls of a module

```zsh
engine/tools/reference.py interaction save   # Public structs with fields and defaults, enums, traits, functions, and lines of the samples
engine/tools/reference.py --find formation   # Find public names across modules
engine/tools/reference.py --find flat_renderer.Renderer.set_quality squads.Formation.choose
```

`docs/modules.md` tells what each module is for and which traits a game answers. The reference comes from the source at that moment, so it is never old.

## The frame

A game on `application.App` calls these in each frame, in this order:

```blood
while !app.input.quit_requested {
    let .Some(context) = app.next_frame(mut runner) else { continue }
    // 1. Read app.input.
    for _ in 0..app.steps.count { game.step(app.steps.seconds) }
    // 2. Place the model instances between the last two steps with app.steps.fraction.
    let _ = app.begin_scene(camera)
    // 3. Draw the HUD on app.canvas and pick with the mouse. app.renderer.view is the view of this frame.
    app.present(mut runner, move context, application.Scene { focus_point, sky })
}
app.stop(move runner)?
```

- `next_frame` answers `.None` while the window is hidden. Skip the frame then.
- Each `context` must go to `present`. The compiler refuses a loop that leaves with `break` before that. Set `app.input.quit_requested` to end the game.
- `steps` holds the number of rule steps that are due, the length of one step in seconds, and how far the picture lies between the last two steps.
- `set_paused(true)` stops the steps. `set_time_scale(0.5)` gives slow motion, and `slow_down(0.3, 0.5)` gives it for half a second.
- At most `AppConfig.max_steps_per_frame` steps run in one frame, eight without a change. `is_running_slow` is true when the frame dropped time.
- `freeze(0.05)` stops the steps for a moment, for example at a hit. The camera and the screens go on.
- No step runs between `load` and the event that `take_save_events` gives for it. `is_loading` is true in that time.
- Time that passes while the game is paused or hidden is dropped.
- `context.dt` and `context.total_time` go on during a pause. Use them for the camera and the screens.
- `begin_scene` must come before `present` in each frame. Before it, `last_view` gives the view of the last frame, for example to find the ground under the mouse. It is `.None` before the first frame.
- `has_lost_input` is true in one frame when the window lost the focus or the gamepad in use went away. Open the pause menu then.
- `set_fullscreen(true)` or `AppConfig.is_fullscreen` fills the screen. `set_cursor(.Hand)` changes the cursor until the next call, and `.Hidden` hides it. `AppConfig.cursor_styles` gives the cursors your own colours.

A value that changes in a step needs its last two states. `timing.Stepped` keeps them:

```blood
let position = timing.Stepped.new(start)
for _ in 0..app.steps.count { position.step(new_position) }
let drawn = position.at(app.steps.fraction)
```

- `teleport` sets both states, so that nothing slides across the level. `timing.Angle` takes the short way around the circle.
- `timing.Cooldown` counts the time between two shots. `try_use(0.13)` answers true when the time is over. It keeps the rest of the step, so a gun with any interval keeps its rate.

## Starting again

A jump back to a checkpoint and the start of a level reset these parts:

1. The body and its last state: `Stepped.teleport`, or both positions of the `character_controller` body.
2. The camera: `rig.teleport(position, .Some(heading))`. The heading is in degrees. The height comes with the next `FollowTarget`.
3. The trigger volumes that the player stood in, so that they send no leave event.
4. The springs of the animation.
5. The light: `app.renderer.auto_exposure.reset()`.

## A run without a window

A script can play the game and make pictures. The game needs one more field in its config, and its loop stays the same:

```blood
let config = application.AppConfig { title, shader_dirs, font, script: application.ScriptConfig.from_arguments() }
let app = application.App.new(config)?
let runner = app.start(config)   // A window, or the script without a window
```

Now `blood run my_game.main -- --script "wait 1; key SPACE; wait 0.5; shot jump"` plays the game and writes `out/jump.png`.

- Each frame of a script is as long as one step, so each run gives the same result.
- `app.frame_time` holds the length of the frame and the time since the start, with and without a window.
- `shot jump` writes `jump.png` in `ScriptConfig.picture_folder`. `application.save_picture` writes any texture as PNG.
- `profile on` starts to measure, and a later `profile walk` writes `walk.txt` into the same folder: the time of each part of a frame and of each pass on the graphics card, over the last half second.
- `key` takes a label from `platform.Key.label`: a letter, a digit, or a name such as `ESC`, `ENTER`, `SPACE`, `TAB`, `UP`, `DOWN`, `LEFT` and `RIGHT`. In code the same keys are `platform.Key.Escape` and `platform.Key.Enter`. `ScriptConfig.key_aliases` adds names of the game.
- A place of the mouse is in points: the pixels of the picture, divided by `ScriptConfig.scale`.
- `pad A` presses a button of the gamepad for one frame, and `pad A 0.5` holds it. The names are `A`, `B`, `X`, `Y`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `LEFT_SHOULDER`, `RIGHT_SHOULDER`, `LEFT_STICK`, `RIGHT_STICK`, `MENU` and `OPTIONS`.
- `stick LEFT 1 0` tilts a stick until the next `stick LEFT`. Up and right are positive. `trigger RIGHT 0.7` does the same for a trigger.
- An unknown command ends the run, and `stop` fails with an error that names it.
- A script opens no audio, and `update_saves` waits for the disk.
- `samples/starter/run.sh --script "key ENTER; wait 1; shot start"` shows this. A script has its own folder for saves, so it does not touch the saves of the player.

## Tools for development

- Set `AppConfig.log_folder`, and `App.log` writes a file there with the name of the program. The log of the run before lies beside it as `.previous.log`. In an app bundle take `platform.data_folder("My Game")`, because the folder must be writable.
- In an app bundle the log also gets each line that the program prints as an error, and the message of a trap.
- `App.log.last_run` says if the last run crashed, and where the crash report of macOS lies.
- End the game with `app.stop(move runner)?`. The compiler demands it, because it waits for the last frames. It also writes the normal end into the log.
- `app.show_profiler(mut runner, true)` shows the time and the memory allocations of each part of a frame on the CPU, and the time of each render pass on the GPU. A part that allocates in each frame costs time: keep its buffers. `app.profiler.report()` gives the table as text, also in a script. Put `app.profiler.begin("Rules")` and `app.profiler.end()` around a part of your own.
- With `AppConfig.is_development` the game loads each shader again when its file changes. `App.changed_files` then names the files of `AppConfig.watched_files` that changed since the last frame. The game loads those itself.
- `samples/room/run.sh --develop` shows all of this.

## Where to look

| You want | File |
|---|---|
| The smallest whole game: menu, settings, one save slot, fixed steps | `samples/starter/game.blood` |
| A loop that runs in a window and in a script | `samples/starter/main.blood` |
| Things to use, their ranks and the ray of the mouse | `samples/room/interactions.blood` |
| A level from a Godot scene, with walls and things to use | `samples/room/level.blood` |
| A person who walks, runs and has a camera | `samples/room/game.blood`, `samples/room/rules.blood` |
| Buttons, windows, a table, a graph | `samples/widget_gallery/gallery.blood` |
| Keys, mouse and gamepad with contexts | `samples/room/commands.blood` |
| One state for a save, and how to restore it | `samples/room/rules.blood`, `samples/room/session.blood` |
| Settings in a file, and what each setting does | `samples/room/menu.blood` |
| Sounds | `samples/room/sounds.blood`, `Session.play_sounds` in `samples/room/session.blood` |
| Each ready screen of the engine with one `game_ui.ScreenStack` | `samples/room/screens.blood` |
| An inventory with a pack and a belt | `samples/room/backpack.blood` |
| A picture of a character in a screen | `samples/room/player_portrait.blood` |
| Particles and decals | `samples/room/sparks.blood`, `samples/room/decals.blood` |
| A fight with turns, without a grid | `samples/room/water_fight.blood` |
| A fight on a grid, with cover and fog of war | `samples/tactics/game.blood` |
| Workers with jobs, and buildings that the player places | `samples/outpost` |
| Hills and water | `samples/hills` |
| A car, a loose load and a chase camera | `samples/driving` |
| Roads, traffic, a minimap, and a ground that loads behind a loading page | `samples/country_roads` |

## Units and axes

- One unit is one metre. Time is in seconds.
- x points east, y up and z south. The axes are right-handed.
- A camera looks against its `back`. With heading 0, `Camera.orbit` looks north.
- `Camera.orbit` and the field of view take degrees. `Quat.from_rotation_y` and the yaw of a `camera_rig.Rig` take radians.

## Files

- `App.new` goes into the resources of the app bundle, if the program runs from one. So a path such as `assets/models` works from the shell and from Finder.
- A game that reads files before `App.new` calls `platform.enter_bundle_resources` first. `rules_game.run` does it itself.
- `platform.data_folder("My Game")` gives the folder for saves and settings.
- `Settings.save` makes the folder of its file. `Settings.load` fails with `NotFound` on the first start, and the default values stay.
- `format.clock(day.hour)` gives the time as `07:05`.
- `format.duration(seconds)` gives `2:05` or `1:02:05`, and `format.duration(seconds, 2)` gives `1:05.30` for a race. Round a countdown up first, so that it shows `0:00` only at its end.
- `format.grouped(12400)` gives `12,400`, `format.short(12400.0)` gives `12.4k`, and `format.signed(3.0)` gives `+3`.
