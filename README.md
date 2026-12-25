# Hemoglobine

Hemoglobine is a game engine in the Blood language. It runs on macOS on Apple silicon and draws with Metal. It has no C, C++ or Objective-C source.

## Start

`samples/hello` opens a window with a model, a camera and a key. Its file has less than 60 lines. This is the main part:

```blood
fn run() needs { platform.Rt, std.sys.Fs, std.sys.Clock, std.tasks.Tasks } fails { platform.GpuError, platform.AudioError, fonts.FontError, std.sys.IoError } {
    let config = application.AppConfig { title: TITLE, shader_dirs: [SHADERS], font: "assets/fonts/IBMPlexSans.ttf", model_folder: "assets/models", models: ["barrel"] }
    let app = application.App.new(config)?
    app.renderer.instances.push(model_renderer.ModelInstance { model: 0, position: math.Vec3.ZERO, is_moving: true })
    let sky = skylight.Sky.from_day(time_of_day.Day { month: 6, day_of_month: 12, hour: 9.0, latitude: 47.0 })
    let orbit = camera.Camera.orbit(math.Vec3.new(0.0, 0.5, 0.0), 30.0, 15.0, 4.0, 40.0)
    let runner = app.open_window(config)
    let previous_angle: f32 = 0.0
    let angle: f32 = 0.0
    while !app.input.quit_requested {
        let .Some(context) = app.next_frame(mut runner) else { continue }
        let paused = app.is_paused() != app.input.pressed.contains(SPACE)
        app.set_paused(paused)
        for _ in 0..app.steps.count {
            previous_angle = angle
            angle += TURN_SPEED * app.steps.seconds
        }
        app.renderer.instances[0].rotation = math.Quat.from_rotation_y(std.f32.lerp(previous_angle, angle, app.steps.fraction))
        let top = app.begin_scene(orbit).world_to_screen(math.Vec3.new(0.0, 1.1, 0.0))
        let x = top.x / app.renderer.view.w * app.canvas.w
        let y = top.y / app.renderer.view.h * app.canvas.h
        let _ = app.canvas.draw_text(x, y, if paused { "Paused" } else { "Press Space to pause" }, 16.0, 600, 0.0, app.canvas.draw_list.theme.text, .Center)
        app.present(mut runner, context, application.Scene { focus_point: math.Vec3.ZERO, sky })
    }
    runner.stop()
}
```

```zsh
samples/hello/run.sh                                  # shows it
tools/new_game.sh my_game ../my_game "My Game"        # starts a game of your own from it
```

[`docs/new_game.md`](docs/new_game.md) explains the frame, the units and axes, the pixels, the files, and which renderer each module needs.

## Modules

Each folder is one module with one concern. [`docs/modules.md`](docs/modules.md) lists them in three tables: core, common and genre. It says what each one uses, and holds the rules that they follow.

## Look

A game chooses one of two ways:

- It uses `flat_renderer.Renderer`. It gives models and a list of instances, and gets a finished picture. `application.App` does this. The modules that draw terrain, plants, water, weather or lines need the other way.
- It writes its own passes on `camera`, `shadows`, `lighting`, `shader_library` and `tile_streaming`. It can add its own numbers to `View` in the macro `VIEW_OF_GAME`.

## Samples

`samples/room` is a small house with a garden. It uses `application` and `flat_renderer`. Its models are placeholders. `static_world` holds its walls, floors and door. It also opens each screen of the engine in the ready look `DefaultPainter`: inventory, journal, map, stats, dialogue, music, radio, turns, rest and menu.

```zsh
samples/room/run.sh
```

`run.sh --help` lists the keys and the options. `--shot FILE` writes a picture and opens no window. `--shot FILE --screen map` writes a picture of one screen.

`samples/bags` shows four kinds of inventory in the terminal: a case with cells, a belt with slots, a heap, and places on a body.

```zsh
mkdir -p samples/bags/out && blood build bags.main -o samples/bags/out/bags && samples/bags/out/bags
```

`samples/talk` plays a talk of `samples/talk/talk.json` in the terminal. The game writes only the talk file. The numbers after the name pick the answers.

```zsh
mkdir -p samples/talk/out && blood build talk.main -o samples/talk/out/talk && samples/talk/out/talk 0,1
```

`samples/drill` drills through ice in the terminal. A script presses the keys, saves and loads. Then a hand plays by chance and looks for faults.

```zsh
mkdir -p samples/drill/out && blood build drill.main -o samples/drill/out/drill && samples/drill/out/drill "keys D 5; tell"
```

`samples/island` prints an island with a river, two woods and a hut in the terminal. Then a day of weather passes. Storms fell trees, and snow may stay on the ground.

```zsh
mkdir -p samples/island/out && blood build island.main -o samples/island/out/island && samples/island/out/island
```

`samples/gait` runs one body through quick changes of direction and prints how far its legs lean, cross and slip. Look at these numbers after each change of `locomotion` or `character_controller`.

```sh
mkdir -p samples/gait/out && blood build gait.main -o samples/gait/out/gait && samples/gait/out/gait
```

`samples/strider` walks a machine with six legs over a moon. The terminal shows each footfall, the prints and two portraits.

```zsh
mkdir -p samples/strider/out && blood build strider.main -o samples/strider/out/strider && samples/strider/out/strider
```

`samples/station` runs a space station for four days in the terminal: needs, trays that grow again, recipes, wear, levels, a valve to weld, a night of sleep, a crew with a day of its own, a cat that follows, and a cable in a shaft.

```zsh
mkdir -p samples/station/out && blood build station.main -o samples/station/out/station && samples/station/out/station
```

`samples/town` is a small town in the terminal. People walk to work and home, lamps hang on a generator, and a grass fire spreads with the wind.

```zsh
mkdir -p samples/town/out && blood build town.main -o samples/town/out/town && samples/town/out/town
```

`samples/tunes` is a night in a taxi, in the terminal: a radio with three stations, a dial, a tunnel, and two tapes. A folder after the name adds the music files in it. With `--sound` the night runs in real time, and you hear the tapes, the rain and the keys.

```zsh
mkdir -p samples/tunes/out && blood build tunes.main -o samples/tunes/out/tunes && samples/tunes/out/tunes
```

`samples/duel` plays a fight of five space ships in turns in the terminal. It shows the strip of the turns, the log and the choice of a target. The keys come from a list in the code.

```zsh
mkdir -p samples/duel/out && blood build duel.main -o samples/duel/out/duel && samples/duel/out/duel
```

`samples/rover` sends a rover over a crater in the terminal. It finds the places that its power can pay, weighs three sites, and plans what it does at the best one.

```zsh
mkdir -p samples/rover/out && blood build rover.main -o samples/rover/out/rover && samples/rover/out/rover
```

`samples/pasture` is a farm in the terminal: sheep that run from a child, a goose that guards her goslings, a night, and a step back to a kept state.

```zsh
mkdir -p samples/pasture/out && blood build pasture.main -o samples/pasture/out/pasture && samples/pasture/out/pasture
```

`samples/papers` keeps the papers of a ship in the terminal: a log with entries, corrections and lines crossed out, and a sea chart with a route, places, dangers and marks in pencil. A wave takes the papers, and the kept copy brings them back.

```zsh
mkdir -p samples/papers/out && blood build papers.main -o samples/papers/out/papers && samples/papers/out/papers
```

`samples/harbour` is a harbour in the terminal. A crane moves a box, a boat lays its three buoys, and the game hears what changed. Then it keeps the state and brings it back.

```zsh
mkdir -p samples/harbour/out && blood build harbour.main -o samples/harbour/out/harbour && samples/harbour/out/harbour
```

## Models and rigs

- `tools/models.sh FROM TO` makes `.body` files from Forma texts. Each file holds all levels of detail. Two colours in one plane would flicker, so the tool refuses such a model.
- `tools/rigs.sh FROM TO` makes `.bdc` files from BoneDry texts.
- [`docs/new_game.md`](docs/new_game.md) says where to get Forma and BoneDry.

## Rules

- The engine never names a game, or an object, a place or a file of a game.
- The engine holds no look of a game. The game gives its colours, fonts, shaders and paths.
- The game owns the main loop and calls the engine. `application.App.next_frame` gives it one frame at a time.
- A module uses only modules above it in the tables.
- A name says what the thing is, in the usual words of game development.
- Nothing depends on the frame rate.

## Check

Use Blood 0.0.22. Run this in the top folder:

```zsh
blood check
tools/modules.py
```

## Use it in a game

`tools/new_game.sh` does all of this for a new game. For a game that exists:

1. Add this repository to the game as a Git submodule in `engine/`.
2. Write `workspace.blood` in the top folder of the game:

   ```blood
   Workspace { members: [".", "engine"], toolchain: "0.0.22" }
   ```

3. Add the engine to `deps` in the `package.blood` of the game:

   ```blood
   Dep { name: "hemoglobine", source: .Path { path: "engine" }, allow_ffi: true }
   ```

   Without `allow_ffi` the check says `ok`, but the build does not link.

Do not use a `.Git` source. Blood then allows only names that start with `hemoglobine.`, and the names here do not.

A game cannot read a private field of an engine type. It cannot add a method to an engine type either.
