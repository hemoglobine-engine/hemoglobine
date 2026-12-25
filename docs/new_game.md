# A new game

## Start

```zsh
tools/new_game.sh my_game ../my_game "My Game"
../my_game/run.sh
../my_game/app.sh
```

The first line makes the folder `../my_game` with its own Git repository, the engine in `engine/`, a font and the code. It does not touch a folder that exists. `run.sh` builds and starts the game. `app.sh` makes `out/My Game.app`.

The new game is a copy of `samples/starter`: a ball that rolls, jumps and collects coins, with a main menu, a pause menu, settings and a save slot.

| File | What it holds |
|---|---|
| `rules.blood` | The state that a save holds, and one fixed step |
| `commands.blood` | The actions and their keys |
| `menu.blood` | The texts of the menus, the settings and the page with the keys |
| `game.blood` | One frame: saves, input, menu, steps, scene |
| `main.blood` | The window, a script without a window, and the save worker |

`tools/app.sh` makes the app for any game. Its first lines list the options.

## The calls of a module

```zsh
engine/tools/reference.py interaction save   # Public structs with fields and defaults, enums, traits, functions, and lines of the samples
engine/tools/reference.py --find formation   # Which module has a name like this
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

## A camera

`camera_rig.Rig` is the camera of a game with a hero, a car or a map. `rig.update(world, target, width, height, seconds)` follows a `FollowTarget`. Its fields:

- `foot_height` is the ground under the target, and `eye_height` is counted from there. `follow_height` replaces `foot_height` for the height of the camera only.
- `move_direction` turns the camera behind the target. `steering` says how fast: `Path` for a click on the ground, `Keys` for direct control, `Vehicle` for a car.
- `surface` is `Air` during a jump, `Floor` on a bridge or in a house, and `Terrain` on the ground.
- `falling` brings the third-person camera 35 % nearer. Set it for a deep fall, not for a jump.
- `indoors` turns the check of the hills off. `carried_by_vehicle` moves the overhead camera with the vehicle, without delay.
- `size` is the length of the target in metres. The camera stays outside of a large vehicle.
- `speed` is the speed of a vehicle in metres in a second. It is negative in reverse.

Some games need another setting:

- A platformer sets `Config.vertical_window`, for example to 2 metres. During a jump the camera keeps its height, until the body is that far above it. It follows a landing and a fall below the start.
- A racing game sets `ThirdPersonConfig.chase`: `extra_distance_fraction` and `extra_fov` at `top_speed`, `turn_rate`, `follow_delay` and `stays_behind_in_reverse`. `rig.looks_back` looks behind while it is true.
- A builder or a strategy game sets `Config.is_overhead_only` and has no target:

```blood
if app.input.wheel_y != 0.0 {
    let now = app.frame_time.total_seconds.to_f32()
    if app.last_view() is .Some(view) { if view.ground_point(app.input.mouse_x.to_f32(), app.input.mouse_y.to_f32()) is .Some(point) { rig.zoom_at(app.input.wheel_notches(), point, false, now) } }
}
rig.pan_with_keys(direction, app.frame_time.seconds)
rig.turn_free(turn, app.frame_time.seconds)
let camera = rig.update_free(world, width, height, app.frame_time.seconds)
```

- `zoom_at` keeps the point under the mouse in its place. Positive notches zoom in. `apply_wheel` counts the other way.
- `go_to(place)` glides to a place, and `teleport` jumps. `ViewBounds` keeps the camera on the map. `restore(saved.position(), saved)` brings a saved view back.

`camera.Shake` turns the camera for a hit or a blast, in degrees. It looks the same at each distance and for each camera:

```blood
shake.add(0.8)
shake.update(app.frame_time.seconds)
let _ = app.begin_scene(shake.apply(camera))
```

- Shakes add up to `max_degrees`, and the rest halves in each `half_life`. `player_scale` is for a setting of the player: 0 turns the shake off.
- `Rig.shake` moves an overhead camera by points of the picture. Use `camera.Shake` for the other cameras.

## A run without a window

A script can play the game and make pictures. The game needs one more field in its config, and its loop stays the same:

```blood
let config = application.AppConfig { title, shader_dirs, font, script: application.ScriptConfig.from_arguments() }
let app = application.App.new(config)?
let runner = app.start(config)   // A window, or the script without a window
```

Now `run.sh --script "wait 1; key SPACE; wait 0.5; shot jump"` plays the game and writes `out/jump.png`.

- Each frame of a script is as long as one step, so each run gives the same result.
- `app.frame_time` holds the length of the frame and the time since the start, with and without a window.
- `shot jump` writes `jump.png` in `ScriptConfig.picture_folder`. `application.save_picture` writes any texture as PNG.
- `key` takes a label from `platform.Key.label`: a letter, a digit, or a name such as `ESC`, `ENTER`, `SPACE`, `TAB`, `UP`, `DOWN`, `LEFT` and `RIGHT`. In code the same keys are `platform.Key.Escape` and `platform.Key.Enter`. `ScriptConfig.key_aliases` adds names of the game.
- A place of the mouse is in points: the pixels of the picture, divided by `ScriptConfig.scale`.
- `pad A` presses a button of the gamepad for one frame, and `pad A 0.5` holds it. The names are `A`, `B`, `X`, `Y`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `LEFT_SHOULDER`, `RIGHT_SHOULDER`, `LEFT_STICK`, `RIGHT_STICK`, `MENU` and `OPTIONS`.
- `stick LEFT 1 0` tilts a stick until the next `stick LEFT`. Up and right are positive. `trigger RIGHT 0.7` does the same for a trigger.
- An unknown command ends the run, and `stop` fails with an error that names it.
- A script opens no audio, and `update_saves` waits for the disk.
- `samples/starter/run.sh --script "key ENTER; wait 1; shot start"` shows this. A script has its own folder for saves, so it does not touch the saves of the player.

## Models and instances

```blood
let models = app.load_models("harbor", "assets/models", ["crate", "boat"])?
let boat = app.renderer.instances.add(model_renderer.ModelInstance { model: models[1], position })
app.renderer.instances.update(boat) { mut instance => instance.position = new_position }
app.renderer.instances.remove(boat)
app.renderer.unload_models("harbor")
```

- A game loads its models in groups, for example one group for each level. `App.new` needs no model.
- `load_models` gives one handle for each name, in the same order. `app.renderer.find_model("harbor", "boat")` finds a handle later.
- `load_models` fails when the group is loaded already.
- `unload_models` frees the memory of the group. It also removes each instance that shows one of its models.
- `model_renderer.load_model` only reads and decodes a file, so it can run on another task. `app.renderer.load_models(group, meshes)` then copies the decoded models to the graphics card.
- `menus.LoadingTransition` times the change to another level: cover the screen, load, show the new level.
- `instances.add` gives a handle. It stays valid until the game removes the instance, whatever else the game adds or removes.
- The program stops when it uses the handle of a removed instance with `get`, `update` or `remove`. `contains` says whether a handle is still valid.
- An `opacity` below 1 makes an instance transparent. An opacity of 0 hides it. Its shadow stays until `casts_shadow` is false.
- The glass in a Forma model is transparent without any setting.
- The renderer sorts transparent models and glass from far to near. Two transparent things that cross each other can show in the wrong order.

## Ground and water

```blood
@derive(Copy) struct Hills {}

impl interfaces.Terrain for Hills {
    fn height(hills: Hills, at: math.Vec2) -> f32 { 3.0 * std.f32.sin(at.x / 20.0) }
    fn water_height(hills: Hills, at: math.Vec2) -> Option<f32> { .Some(0.0) }
}

let config = ground_view.Config { min: math.Vec2.new(-96.0, -96.0), max: math.Vec2.new(96.0, 96.0) }
let colors = ground_view.GroundColors { high_height: 7.0 }
ground_view.load_ground(mut app.renderer, "ground", Hills {}, config, { point => colors.color_at(point) })?
let world = static_world.StaticWorld.new(move solids, Hills {})
let place = world.for_body(move_config)
let _ = body.step(place, move_config, input, app.steps.seconds)
```

- `ground_view` draws the ground, and `static_world` lets bodies, rays, paths and the camera meet it. Give both the same ground.
- The ground casts shadows and takes them. The water is transparent, and it takes shadows but casts none.
- `load_ground` reads the ground once. After a change of the ground, call `app.renderer.unload_models("ground")` and then `load_ground` again.
- The game gives the colour of each point. `ground_view.GroundColors` is a ready choice by height, steepness and water.
- For a ground from data, use `landscape.Terrain`. `landscape.HeightGrid.centered(width, depth, step)` lies around 0, `build_heights` fills it, and `water_level` sets the water.
- A walking body stops at deep water by itself. `static_world.Config.max_wading_depth` sets the depth.
- `samples/hills` is a small program with all of this. `docs/modules.md` lists each question about the ground.

## Crates, balls and barrels

```blood
let bodies = rigid_bodies.RigidBodies.new()
let crate = bodies.add(rigid_bodies.BodyConfig { shape: .Box { width: 1.0, height: 1.0, depth: 1.0 }, position: math.Vec3.new(0.0, 3.0, 0.0), mass: 25.0 })
let hits: Vec<rigid_bodies.Hit> = []

// In each fixed step. `world` is a static_world.StaticWorld.
hits.clear()
let pusher = rigid_bodies.Pusher { position: feet, velocity }
let free_place = bodies.push(pusher, app.steps.seconds)
bodies.step(world.ground, world, app.steps.seconds, mut hits)

// In each frame.
let pose = bodies.pose(crate, app.steps.fraction)
app.renderer.instances.update(instance_of_crate) { mut instance =>
    instance.position = pose.position
    instance.rotation = pose.rotation
}
```

- `position` is the middle of the shape, as for the shapes of the renderer. The height of a cylinder and of a capsule lies along its y axis. Turn it with `rotation` to lay it down.
- `push` moves what is in the way of a character. It gives back where the character then stands. Set the position of the character to it, or the character walks into heavy bodies.
- `apply_impulse` hits a body at a point, and `explode` throws all bodies in a radius. Both take newton seconds: an impulse of 50 gives a body of 25 kg a speed of 2 m/s. A blast goes through walls.
- A `Hit` tells how fast two things met, for a sound. A body that rests or slides gives none.
- A pile that is still for half a second falls asleep and costs almost nothing. A touch wakes it. After a change of the world, such as an open door, call `wake_area`.
- A fast body does not go through a wall or the ground. Between two bodies a very fast small one can still slip through.
- Call `step` only with fixed steps. The same calls give the same result.
- `save_state` holds all bodies, and saved handles stay valid. A pile that was awake can settle a little differently after a load.
- The numbers in `rigid_bodies.Config` are in metres, kilograms and seconds. The mass of two bodies that touch should differ by less than 20 times.
- `samples/crates` shows all of this but the save.

## Shapes without a file

A first version of a game needs no models:

```blood
let shapes = app.renderer.shapes
let wall = model_renderer.ModelInstance { model: shapes.box, position: math.Vec3.new(0.0, 1.5, -4.0), axis_scale: math.Vec3.new(8.0, 3.0, 0.2), tint: model_renderer.Tint.from_hex(0xb8a88c) }
let _ = app.renderer.instances.add(wall)
```

- `shapes` holds a `box`, a `cylinder`, a `sphere` and a `plane`. Each one is 1 m long in each direction, so `axis_scale` is its size in metres.
- The position is the middle of the shape. A box of 3 m that stands on the ground has y 1.5.
- The plane is flat and shows only its upper side.
- `axis_scale` works for each model and comes on top of `scale`.

## Exposure

- `app.renderer.auto_exposure` follows the brightness of the lighter half of the picture. A black part, such as fog of war, does not count. So a dark room and a sunny yard both read well.
- `min_exposure` and `max_exposure` are its limits. A lower `max_exposure` makes the nights darker. `middle_brightness` makes the whole picture brighter or darker.
- `RenderSettings.exposure` multiplies the result. Use it for a fade or a flash.
- Set `is_enabled` to false, and only `RenderSettings.exposure` counts.
- Call `app.renderer.auto_exposure.reset()` when the camera jumps to another place. The next frame then has the right exposure at once.

## Models from Blender or from a model pack

1. In Blender, export the model as glTF Binary (`.glb`) with normals and texture coordinates, with images and without compression. A `.glb` of a model pack needs no change.
2. Put it into a folder with your model sources, for example `models/crate.glb`. The file name is the name of the model.
3. Run `engine/tools/models.sh models assets/models`. It writes `assets/models/crate.body` and the pictures in `assets/models/textures`.
4. Load it like each other model: `app.load_models("start", "assets/models", ["crate"])`.

The engine reads these parts of the file:

| In the `.glb` | In the game |
|---|---|
| Triangles with their normals, one or more meshes with their places in the scene | The surface. One unit is one metre, and y is up |
| Base colour factor and base colour texture, PNG or JPEG | The colour. The texture repeats outside of 0 to 1 |
| Roughness factor | The shine |
| Emissive factor | The glow, when the material has no emissive texture |
| The names of the top nodes | The parts, 128 at most |

- The tool names what it leaves out: normal maps, roughness and emissive textures, transparency, vertex colours, the skeleton.
- `ModelInstance.tint` multiplies the texture. `model_renderer.Tint.from_hex(0xff8000)` takes red, green and blue as on the web, and `Tint.new` takes them from 0 to 1. `opacity` works as for each other model.
- Models with the same picture share one texture file, and a group loads it once.
- A game that loads on another task calls `model_renderer.load_model`, then `model_renderer.load_model_textures`, and gives both to `app.renderer.load_models`.

## Decals

A decal is a picture on a wall or on the ground: a poster, a sign, a stain, a bullet hole. The game loads the pictures once and places each decal with one call.

```blood
let textures = app.renderer.load_decal_textures("harbor", "assets/pictures", ["poster.png"])?
let poster = app.renderer.decals.add(flat_renderer.Decal { texture: textures[0], position, normal, width: 0.6, height: 0.8 })
app.renderer.decals.remove(poster)
app.renderer.unload_decal_textures("harbor")
```

- `position` is the middle of the picture on the surface, and `normal` points away from the surface.
- A decal lies on all solid models within `depth`, so it follows uneven ground. It does not lie on transparent models and glass. Keep `depth` small where people walk, because it also lies on what moves through it.
- It gets the light, the shadows and the shine of the surface. The transparent parts of the picture show the surface.
- On a wall the top of the picture is up, and on the ground it is north. `rotation` turns it around `normal`, in radians.
- A later decal covers an earlier one.
- `unload_decal_textures` also removes each decal that shows a picture of the group.
- A frame draws the nearest 256 decals in view. `app.renderer.decals.dropped_count` says how many it left out, and `App` writes one warning into the log.

## Particles, lines and your own drawing in the scene

A game opens the scene pass itself when it draws more than models. These lines replace `app.present`:

```blood
let scene_pass = app.begin_scene_pass(context.frame, application.Scene { focus_point, sky })
particles.clear()
particles.add_particles(app.renderer.view, sparks, spark_styles, (1.0 - app.steps.fraction) * app.steps.seconds)
particles.upload()
particles.draw(scene_pass.pass, app.renderer.view)
app.present_scene(mut runner, move context, move scene_pass)
```

The game makes the particle renderer once:

```blood
let config = application.AppConfig { title, shader_dirs, font, shader_files: ["effects_view"], shader_headers: [effects_view.shader_header()] }
let particles = effects_view.ParticleRenderer.new(app.renderer.gpu, app.shaders, flat_renderer.SCENE_COLOR_FORMAT)?
let spark_styles = [effects_view.ParticleStyle { color: math.Vec3.new(14.0, 7.0, 2.0), is_additive: true }]
```

- The styles stand in the order of `Particles.kinds`. `add_drops`, `add_marks` and `add_rings` take the other lists of `effects`.
- The scene pass comes after the light and before the glow. Colours are linear, and a colour above 1 glows.
- `emit` and `emit_burst` take an `effects.Burst` as the last argument: scales for the count, speed, width and lifetime, and a velocity that is added, for example that of a car.
- A full `Particles` replaces the particle that ends next. `replaced_count` tells how often. Raise `max_count` when it grows fast.
- `effects.GroundTrail` draws tyre marks. Make it with one line for each wheel. Call `draw_to(wheel, ground_position, width, opacity)` in each step of a slide and `lift(wheel)` after it, and `step(seconds)` always. `add_ground_trail` draws it, and each mark fades with its age.
- The solid models hide what lies behind them. Nothing in this pass writes depth.
- `line_renderer.Renderer` draws in the same pass. Give it the shader file `line_renderer`, its header and `SCENE_COLOR_FORMAT`.
- A pipeline of the game needs `SCENE_COLOR_FORMAT` and `SCENE_DEPTH_FORMAT`. The sky, the settings, the sun shadows and the lamps are bound for its fragment shader.
- `samples/room` draws sparks this way when the lamp goes on or off.

A game with its own frame calls the steps of `flat_renderer.Renderer`: `prepare`, `draw_opaque`, `begin_scene_pass`, `draw_output`. `draw` calls all four.

## A tactics game on a grid

All of these use one `interfaces.Grid`. A cell is a number: its row times `grid.cols`, plus its column.

| What you need | Call |
|---|---|
| Flat ground | `interfaces.FlatGround` for the camera rig and each module that asks for a terrain |
| The cell under the mouse | `app.renderer.view.ground_cell(mouse_x, mouse_y, grid)`, after `begin_scene`. The mouse is in window pixels, as in `app.input` |
| Walls and units in cells | `pathfinding.TileGrid`: `set_blocked`, `set_occupant`, `clear_occupant` |
| The cells that a unit can reach | `pathfinding.FlatMovementRange`: `begin`, `expand` until `is_done`, then `cells` and `find_path` |
| A unit on its path | `PlannedPath.point_at(distance)` |
| Fog of war | `fog_of_war.TileVisibility.update`, then `app.renderer.fog.set(grid, level)` |
| A clear shot | `fog_of_war.has_clear_line` |
| Cover and hit chance | `combat.grid_cover`, `combat.ModifierSum`, `combat.PercentRoll` |
| Coloured cells | `indicators.AreaRenderer` and `indicators.draw_area_outline`, in the scene pass |
| Damage texts and health bars | `world_markers.FloatingTexts` and `world_markers.draw_health_bar` |
| Clicks that belong to the HUD | `is_pointer_over` of `hud.Screen` and `turns_screen.Screen` |
| Sounds with no recordings | `audio.PrototypeSound.sound_effect(.Shot)`, for `Setup.add_sound` |

- The outer cells of a `TileGrid` are always blocked. Make the grid one cell larger on each side.
- The start cell of a movement range is always allowed, also when it is blocked.
- Set `NavAgent.unit_id`, so that a unit does not block itself. Other units block the movement range, but `Pathfinder` takes units as obstacles instead.
- A fog level of 0 is clear, and 1 hides everything. The fog darkens models only. Hide the units in it with `is_visible`.
- `AreaRenderer` needs the shader file `area_fill` and `indicators.shader_header()`.
- `hud.Screen.reserve(rect)` keeps the HUD out of an area, for example out of `turns_screen.Screen.areas`. Call it in each frame before `update`.
- `samples/tactics` does all of this.

## Quests

The game has an enum for its quests, one for the stages and one for what counts. All three derive `Copy, Eq, std.Json`. The JSON file uses the same names.

```json
{ "LostCoins": { "title": "Lost Coins", "stages": {
  "Search": { "text": "Mara lost her coins.", "objectives": [{ "goal": "Coin", "text": "Find the coins", "count": 5 }], "next": "Report" },
  "Report": { "text": "Mara waits.", "objectives": [
    { "goal": "ReturnedCoins", "text": "Give the coins back", "next": "Returned" }, { "goal": "KeptCoins", "text": "Keep the coins", "next": "Kept" }] },
  "Returned": { "text": "Mara has her coins." },
  "Kept": { "text": "Mara is angry.", "failure": true } } } }
```

```blood
let quest_log: quests.QuestLog<QuestId, StageId, Goal> = quests.QuestLog.load("quests.json")?
let _ = quest_log.start(.LostCoins)
let _ = quest_log.report(.Coin)   // Counts in each active quest that waits for it
for event in quest_log.take_events() {
    match event {
        .ObjectiveCounted { count, needed, .. } => show_notice("$count of $needed")
        .Completed(_, ending) => give_reward(ending)
        _ => ()
    }
}
```

- An objective also takes `optional` and `hidden`, a quest takes `requires` with a list of quests. A hidden objective shows only when its stage begins.
- `QuestLog.new` takes quests from code and checks them in the same way.
- Loading fails for an unknown name, a missing text, a stage that nothing leads to and a stage without a way to an ending.
- Only the present stage counts. If the player can have the things before, call `set_count` with the number that they have when the event `StageReached` comes. `set_count` can also lower a count.
- The last stage gives `Completed` or `Failed`, and no `StageReached`.
- `for_each_objective` gives the objectives that the player may see, for a tracker.
- The program stops when it asks for a quest that is not in the file.
- `save_state` and `restore` hold the progress. `restore` gives no events.

## Cutscenes

```blood
let harbor = cutscenes.Viewpoint { eye: math.Vec3.new(20.0, 9.0, 20.0), target: math.Vec3.ZERO }
let mara = cutscenes.Viewpoint { eye: math.Vec3.new(3.0, 1.8, 4.0), target: math.Vec3.new(0.0, 1.4, 0.0), fov: 30.0 }
let cutscene = cutscenes.Cutscene {
    duration: 9.0, return_duration: 1.5, bar_height: 0.1
    shots: [cutscenes.Shot { start: 0.0, duration: 5.0, from: harbor, to: mara }, cutscenes.Shot.still(5.0, mara)]
    fades: [cutscenes.Fade { start: 0.0, duration: 0.0, darkness: 1.0 }, cutscenes.Fade { start: 0.0, duration: 1.5, darkness: 0.0 }]
    events: [cutscenes.TimedEvent { time: 5.0, event: SceneEvent.Subtitle("My coins!") }, cutscenes.TimedEvent { time: 9.0, event: SceneEvent.StartQuest }]
}
player.play(move cutscene)
player.step(app.steps.seconds)                                       // In each fixed step
for played in player.take_events() { apply(played.event, played.is_skipped) }
let scene_view = player.view(game_camera, app.steps.fraction)        // In each frame, also when nothing plays
let _ = app.begin_scene(scene_view.camera)
```

- A shot moves from `from` to `to` within `duration` and then stays there. It lasts until the next shot starts. With `blend_duration` it blends from the picture before it, and without it is a cut. The first shot can blend from the camera of the game.
- `return_duration` blends back to the camera of the game at the end. With 0 it is a cut.
- The game draws the darkness and the bars. `bar_height` is a part of the height of the picture.
- `skip` gives all events that are left, in their order, with `is_skipped`. Change the world for each event, but show texts and play sounds only when it is not skipped.
- At each of `confirm_times` the time stands still until `confirm`. A camera that moves at that moment stops too, so end the shot before it.
- Shots, fades, events and confirm times stand in the order of time and within `duration`. The program stops in `play` when they do not.
- A blend keeps the horizon level.
- `samples/short_story` shows quests, a cutscene and a talk together.

## Tools for development

- Set `AppConfig.log_folder`, and `App.log` writes a file there with the name of the program. The log of the run before lies beside it as `.previous.log`. In an app bundle take `platform.data_folder("My Game")`, because the folder must be writable.
- In an app bundle the log also gets each line that the program prints as an error, and the message of a trap.
- `App.log.last_run` says if the last run crashed, and where the crash report of macOS lies.
- End the game with `app.stop(move runner)?`. The compiler demands it, because it waits for the last frames. It also writes the normal end into the log.
- `app.show_profiler(mut runner, true)` shows the time and the memory allocations of each part of a frame on the CPU, and the time of each render pass on the GPU. A part that allocates in each frame costs time: keep its buffers. `app.profiler.report()` gives the table as text, also in a script. Put `app.profiler.begin("Rules")` and `app.profiler.end()` around a part of your own.
- With `AppConfig.is_development` the game loads each shader again when its file changes. `App.changed_files` then names the files of `AppConfig.watched_files` that changed since the last frame. The game loads those itself.
- `samples/room/run.sh --develop` shows all of this.

## Input

- `app.input` holds the raw keys, mouse and gamepad of the frame. A small program can read them there: `app.input.pressed.contains(.Space)`.
- A game makes an enum of its actions and an enum of its contexts, and binds them in a `controls.ActionMap`.
- Call `app.update_actions(mut actions, map, contexts)` once in each frame, before the steps. The last context in the list lies on top: it takes its bindings away from the ones below. Two actions may have the same key when they have no context in common.
- `is_pressed`, `is_held`, `is_released`, `value`, `axis` and `direction` answer for the keyboard and the gamepad alike.
- A frame can have no step, one step or several steps. So read a press for the rules with `actions.is_pressed_in_step(.Jump)`, and call `actions.begin_step()` at the start of each step. A press waits until a step takes it, and only one step gets it.
- Read a press for a screen or the camera with `is_pressed`, once in the frame. The frame and the step both see the same press.
- A press does not wait while the game is paused. `consume` takes a press away from the frame and from the steps.
- A game without `App` calls `Actions.update` with `keeps_for_steps: true` when its steps read presses.
- `ActionMap.key_label(action, app.input.last_device)` gives the name of the key for a hint on the screen. `last_device` is the keyboard or the gamepad, whichever the player used last.
- The screens of the engine take `controls.Actions<controls.MenuAction>`. Give the game one action `Menu(controls.MenuAction)`, bind it with `controls.default_menu_bindings`, and read it with `Actions.select`. `samples/room/commands.blood` shows this.
- `menus.BindingsPage` is a ready page where the player changes the keys. A game with its own look gives rectangles to `menus.BindingEditor` and draws them itself. When the new key belongs to another action, the two actions swap their keys.
- `ActionMap.save` writes only the bindings that the player changed, and `ActionMap.load` reads them at the start. `ActionMap.reset` gives the default ones back. `samples/starter` shows the page and the file.
- `app.rumble(strength, seconds)` shakes the gamepad, when the player used it last. The strongest rumble is felt, and a weak one does not end it. A game without `App` calls `Window.rumble`.
- `app.input.gamepad` is the gamepad in use. `app.input.gamepads` has all of them, each with an `id`. For a second player, `Actions.update_from_gamepad` reads one gamepad, and `app.rumble` takes its `gamepad_id`.
- A stick has a round dead zone, so a slow walk keeps its direction.
- `input.wheel_notches()` counts the wheel in notches for a zoom, with a mouse and with a trackpad. `input.scroll_points()` gives points for a list.

## Things to use

Give each thing that the player can use an `interaction.Target`: a `kind` of your own, a place, a size and a height. This is a door, an item and a person from `samples/room`:

```blood
@derive(Copy, Eq) enum Interactable { Door, Barrel, Ida }

let targets = [
    interaction.Target { kind: Interactable.Door, position: math.Vec3.new(-1.4, 0.0, 2.41), half_size: math.Vec2.new(0.49, 0.03), height: 2.1 }
    interaction.Target { kind: Interactable.Barrel, position: math.Vec3.new(3.55, -0.15, 2.35), half_size: math.Vec2.new(0.3, 0.3), height: 0.84 }
    interaction.Target { kind: Interactable.Ida, position: math.Vec3.new(-1.0, -0.15, -4.4), half_size: math.Vec2.new(0.22, 0.22), height: 1.75 }
]
let interactor = interaction.Interactor { position, foot_height, look_direction }
let best_index = interaction.find_best_target(interactor, targets, .None, 1.6, { i => match targets[i].kind {
    .Door | .Ida => .Some(0)
    .Barrel => if apples_in_barrel > 0 { .Some(1) } else { .None }
} })
if best_index is .Some(i) { use_thing(targets[i].kind) }
```

- The last argument gives the rank of the thing at index `i`. Rank 0 wins over rank 1, also when the thing of rank 1 is nearer. The highest rank is 15.
- Between things of the same rank the nearest one wins. A thing in the look direction counts as half a metre nearer. `Interactor.facing_bonus` changes that.
- The rank `.None` means that the player cannot use the thing now. Here the barrel is empty.
- `find_best_target` returns the index in `targets`, or `.None` when nothing is in reach. The number 1.6 is the reach in metres.
- `position` is the middle of the bottom of the thing. `axis` is the direction of `half_size.x` on the ground.
- A target with a `building_id` can be used only when the third argument is the same id. So nobody uses the sofa through the wall.
- `raycast_targets(targets, ray, max_distance, building_id)` returns the index and the distance of the first target on a ray. Make the ray with `View.screen_to_ray`. It does not know the reach, so check `interactor.distance_to(target, reach)`.
- `samples/room/interactions.blood` asks the ray first and then the nearest thing. The targets come from `metadata/interaction` in `room.tscn`.

## Saves

A game derives `std.Json` for a struct with its state, and names its slots in `AppConfig.saves`:

```blood
let saves = application.SaveConfig { folder_name: "My Game", slot_names: ["slot_1", "slot_2"] }
let save_files = saves.files()
let save_worker = application.new_save_worker()
scope {
    let save_task = fork { save_worker.run(save_files) }
    play(mut app, save_worker)   // At its end it calls app.finish_saves(save_worker), and then app.stop.
    save_worker.stop()
    let _ = std.tasks.Task.join(move save_task)
}
save.Worker.release(move save_worker)
```

- The game starts the worker, because a task in Blood cannot outlive the `scope` that starts it.
- Call `app.update_saves(save_worker)` once in each frame. The worker reads and writes the files, so the frame never waits for the disk.
- To know the slots before the first menu, call `update_saves` and then `finish_saves` once.
- `app.save(slot, title, state)` saves the state as it is at that moment. `app.load(slot)` asks for a saved state.
- `app.finish_saves(save_worker)` waits until the last save is on the disk. Call it before `app.stop`.
- `app.take_save_events()` tells what is done: `Saved`, `Loaded` with the state, or `SaveFailed` and `LoadFailed` with the reason. Read the state with `state.decode<GameState>()`. The log also gets each error.
- A number of the state must be below 100 million, because a larger one is mostly a fault of the game. Save a full u64, such as a seed or a time in milliseconds, as `save.JsonU64`. `rand.Pcg` and `rand.GameRandom` save themselves.
- `app.saves.slot_list` is the list of slots for `menus.Screen`. `app.saves.has_unsaved_progress()` tells whether steps ran since the last save.
- `SaveConfig.autosave` adds slots after the slots of the player. Call `app.autosave(title, state)` once in each frame. It saves when `interval_seconds` of play are over since the last save, first into an unused slot and then over the oldest one. It is off without that field.
- `samples/starter` shows all of it with a small state. `samples/room` shows it with the save states of the journal, the map, the stats, the dialogue, the music, the radio and the camera.
- `app.save` makes the text of the state in the frame. A game with a state of many megabytes uses `save.Manager` with its own type, as `samples/save_and_replay` does. Then the worker makes the text.

## Sound

- `AppConfig.audio_setup` lists the sounds. `audio.Setup` gives a handle for each group, sound, loop and playlist.
- `app.play_sound(cue)` plays a sound, and `app.play_sound_at(cue, position)` plays it at a place in the world.
- `app.set_sound_loop`, `app.set_engine_sounds` and `app.set_music` set what goes on. `app.set_volume` and `app.set_group_volume` take a volume from 0 to 1.
- `Cue.priority` protects a sound. When many sounds play, one of a higher priority keeps its loudness, and the others go down. It also keeps its voice.
- `Cue.min_interval` and `Cue.max_voices` limit one sound, for example the hits of a shotgun or the steps of a crowd. Without them a sound has no limit of its own.
- `audio.PrototypeSound` has made sounds for a first version: click, step, shot, hit, alarm, jump, bounce, pickup, success and fail. `audio.ToneSynth` makes others from a list of notes.
- `audio.PrototypeLoop` has loops for an engine, a skid and rain. Give the engine to `Setup.add_engine_sound` with `PrototypeLoop.engine_sound()`, and the others to `Setup.add_loop` as `audio.LoopedSound { source: audio.PrototypeLoop.source(.Rain) }`.
- `audio.Gearbox` makes an engine sound like a car. Call `gearbox.step(speed, throttle, seconds)` in each step, and pass `gearbox.engine_state(vehicle, sound, position)` to `app.set_engine_sounds`.
- The player hears from the camera of `begin_scene`. `app.set_listener` sets another place, for example the head of the hero.
- Without an audio setup these calls do nothing. So the rules can call them in a run without sound.

## Where to look

| You want | File |
|---|---|
| The smallest whole game: menu, settings, one save slot, fixed steps | `samples/starter/game.blood` |
| A loop that runs in a window and in a script | `samples/starter/main.blood` |
| Things to use, their ranks and the ray of the mouse | `samples/room/interactions.blood` |
| A level from a Godot scene, with walls and things to use | `samples/room/level.blood` |
| A person who walks, runs and has a camera | `samples/room/game.blood`, `samples/room/rules.blood` |
| Keys, mouse and gamepad with contexts | `samples/room/commands.blood` |
| One state for a save, and how to restore it | `samples/room/rules.blood`, `samples/room/session.blood` |
| Settings in a file, and what each setting does | `samples/room/menu.blood` |
| Sounds | `samples/room/sounds.blood`, `Session.play_sounds` in `samples/room/session.blood` |
| Each ready screen of the engine with one `ui.ScreenStack` | `samples/room/screens.blood` |
| An inventory with a pack and a belt | `samples/room/backpack.blood` |
| A picture of a character in a screen | `samples/room/player_portrait.blood` |
| Particles and decals | `samples/room/sparks.blood`, `samples/room/decals.blood` |
| A fight with turns, without a grid | `samples/room/water_fight.blood` |
| A fight on a grid, with cover and fog of war | `samples/tactics/game.blood` |
| Hills and water | `samples/hills` |

## Units and axes

- One unit is one metre. Time is in seconds.
- x points east, y up and z south. The axes are right-handed.
- A camera looks against its `back`. With heading 0, `Camera.orbit` looks north.
- `Camera.orbit` and the field of view take degrees. `Quat.from_rotation_y` and the yaw of a `camera_rig.Rig` take radians.

## Pixels

| Space | What it is | Who uses it |
|---|---|---|
| Window pixels | Real pixels of the window. A Retina screen has two for each point | `Input.mouse_x`, `Input.mouse_y`, `Window.w`, `Window.h` |
| Points | The same size on each screen | `Input.mouse_delta_x`, `Input.mouse_delta_y`, `AppConfig.width`, `AppConfig.height` |
| Render pixels | Window pixels times `View.render_scale` | `View.w`, `View.h`, `View.world_to_screen`, `View.screen_to_ray` |
| Canvas units | Window pixels divided by `Canvas.scale` | `Canvas.w`, `Canvas.h`, all of `ui` and the screens |

To drag a thing with the mouse in window pixels, multiply the movement by `Canvas.window_scale`. To pick with the mouse, multiply its position by `View.render_scale`.

## Files

- `App.new` goes into the resources of the app bundle, if the program runs from one. So a path such as `assets/models` works from the shell and from Finder.
- A game that reads files before `App.new` calls `platform.enter_bundle_resources` first.
- `platform.data_folder("My Game")` gives the folder for saves and settings.
- `Settings.save` makes the folder of its file. `Settings.load` fails with `NotFound` on the first start, and the default values stay.
- `format.clock(day.hour)` gives the time as `07:05`.

## Fonts and languages

- `AppConfig.font` is the main font. `AppConfig.fallback_fonts` lists the fonts that give the characters which the main font lacks. The first font with the character wins. Each font is a TrueType file with a `glyf` table.
- `ui` measures and breaks text with the same fonts. Chinese and Japanese text also breaks between two characters.
- `localization.load<Texts>(folder, code, "en")` reads `en.json` into a struct of your game. For another language it puts the texts of that file over the English ones. `Texts` derives `std.Json`.
- A plural is a table of forms, for example `{ "one": "{count} save", "other": "{count} saves" }`. Its field in the struct is a `localization.PluralText`. `Localization.count_text` picks the form.
- An unknown key, a wrong type or an unknown value in braces stops the load with the file and the key. `Localization.missing_keys` lists the keys that the translation lacks. The game shows the English text for them.
- `localization.find_language(folder, platform.preferred_languages(), "en")` picks the first language of the player that has a file.

## Which renderer a module needs

`flat_renderer` draws models, lamps, the sun and the sky. A game adds its own drawing in the scene pass.

| Module | With `App` and `flat_renderer` | With your own passes |
|---|---|---|
| `camera_rig`, `world_markers`, `hud`, `portrait`, each module with `_screen` in its name | yes | yes |
| `ground_view` | yes | no |
| `vehicles_view` | yes, as poses of model instances | yes |
| `line_renderer`, `indicators`, `effects_view` | yes, in the scene pass | yes |
| `scope_view` | no | yes |
| `landscape_view`, `water_view`, `plants_view`, `weather_view`, `fog_of_war_view`, `tile_streaming` | no | yes |

## Tools for models and rigs

- Forma makes the models: <https://github.com/wrong-nebula/forma>, version 0.4.6. Give its path in `FORMA`.
- BoneDry makes the rigs: <https://github.com/wrong-nebula/bonedry>. The engine reads version 2 of `.bdc`. Commit `a2cc208` of BoneDry does not write that version without changes. Give the path of a BoneDry that writes it in `BONEDRY`.
- `uv` runs the Python scripts.
