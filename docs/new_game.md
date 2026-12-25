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

### Things that come and go

A game keeps its enemies, coins and buildings in lists that grow and shrink. An `InstanceSet` shows such a list without any handle in the game:

```blood
let enemy_models = model_renderer.InstanceSet.new()

enemy_models.begin()
for enemy in game.enemies {
    let _ = enemy_models.show(mut app.renderer.instances, model_renderer.ModelInstance { model: enemy_model, position: enemy.position.at(app.steps.fraction), is_moving: true })
}
enemy_models.end(mut app.renderer.instances)
```

- `show` puts one instance into the picture. `end` removes what this frame did not show. So a dead enemy, a sold building or a loaded save needs no code of its own.
- Each `show` gives the whole instance: nothing stays from the frame before. A hidden thing is a thing that the game does not show.
- One thing may show several instances, for example a body and a head.
- `show` returns a handle for this frame, for example to pose a figure: `app.renderer.instances.update(handle) { mut instance => skin.pose(rig, clips, mut instance.pose) }`. The next frame can give the same handle to another thing.
- The set uses its instances again. After the first frames `show` and `end` ask for no memory, and neither do `instances.add` and `instances.remove`.

The same set also holds a level that stays the same:

```blood
let level_models = model_renderer.InstanceSet.new()
let door = level_models.add(mut app.renderer.instances, model_renderer.ModelInstance { model: shapes.box, position })
level_models.clear(mut app.renderer.instances)
```

- An instance from `add` stays until `clear`, and its handle is valid that long. `begin` and `end` do not touch it.
- `clear` removes everything of the set. Use one set for each level, and the next level can use the same models.
- `samples/outpost` shows its buildings and workers this way, `samples/crates` its loose things, and `samples/starter` its coins.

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
- `load_ground` uses all cores, but the frame waits for it. For a large ground use a `ground_view.GroundLoader`, as the next part shows.
- The game gives the colour of each point. `ground_view.GroundColors` is a ready choice by height, steepness and water.
- For a ground from data, use `landscape.Terrain`. `landscape.HeightGrid.centered(width, depth, step)` lies around 0, `build_heights` fills it, and `water_level` sets the water.
- A walking body stops at deep water by itself. `static_world.Config.max_wading_depth` sets the depth.
- `samples/hills` is a small program with all of this. `docs/modules.md` lists each question about the ground.

## Trees, grass, a lake and weather

These parts work with `App`. Name their shaders in the config:

```blood
let config = application.AppConfig {
    title, shader_dirs, font, shader_files: ["grass", "lake", "falling_weather"]
    shader_headers: [plants_view.grass_shader_header(), water_view.lake_shader_header(), weather_view.fall_shader_header()]
}
```

Make them once:

```blood
let handles = app.renderer.load_models("trees", [plants_view.new_conifer("conifer"), plants_view.new_broadleaf("broadleaf")])?
let kind_models: Vec<Vec<model_renderer.ModelHandle>> = [[handles[0]], [handles[1]]]
let trees = plants_view.TreeInstances.new(mut app.renderer.instances, ground, plant_collection, kind_models)
let grass = plants_view.Grass.new(app.renderer.gpu, app.shaders)?
let lake = water_view.Lake.new(app.renderer.gpu, app.shaders, ground, water_view.LakeArea { min, max })?
let falling_weather = weather_view.FallingWeather.new(app.renderer.gpu, app.shaders)?
```

In each frame, update them and draw them in two passes. These lines replace `app.present`:

```blood
let conditions = current_weather.conditions(app.steps.fraction)
let wind = weather_view.wind_push_at(current_weather, conditions, player_position)
trees.update(mut app.renderer.instances, view_camera.eye, context.dt, { at => weather_view.wind_push_at(current_weather, conditions, at) })
grass.update(ground, view_camera.eye, wind, context.dt, { point => if point.y > 0.5 { 1.0 } else { 0.0 } })
falling_weather.update(current_weather.wind, conditions, context.dt)
let _ = app.begin_scene(view_camera)
let render_settings = weather_view.render_settings_in(flat_renderer.RenderSettings {}, conditions, ground_cover)
let scene = application.Scene { focus_point, sky: weather_view.sky_in(day, conditions), render_settings }
let surface_pass = app.begin_surface_pass(context.frame, scene)
grass.draw(surface_pass.pass, app.renderer.view)
let scene_pass = app.light_surfaces(context.frame, move surface_pass)
lake.draw(scene_pass.pass, app.renderer.view, wind, conditions.rain)
falling_weather.draw(scene_pass.pass, app.renderer.view, app.renderer.ambient_sky)
app.present_scene(mut runner, move context, move scene_pass)
```

- `current_weather` is a `weather.Weather` and `ground_cover` is a `weather.GroundCover`. The game updates both in its fixed steps. The kinds of weather are data of the game.
- The trees are instances of models, so they take and cast shadows. A game with its own tree models gives their handles in `kind_models`. `plants_view.TreeShape` changes the size, the colours and the seed of the ready ones.
- `plants.PlantCollection` holds the places of the trees. Give `static_world` a cylinder for each trunk. When a tree falls, call `fell` of the collection and `remove` of the instances with the same index.
- `Grass` keeps chunks near the camera, up to 46 m away. Call `reset` after a change of the ground.
- With a `Lake`, set `ground_view.Config.has_flat_water` to `false`.
- Rain and snow fall only where the sky is open, up to about 16 m from `focus_point`. Under a roof the ground stays dry.
- `App.begin_surface_pass` is for solid things that are no models. A pipeline for it needs `flat_renderer.SURFACE_COLOR_FORMATS` and `SCENE_DEPTH_FORMAT`, and its shader includes `flat_renderer_surface.metal`.
- `samples/forest` shows all of this.

`ground_view` makes its whole mesh at the load, which is good for a few hundred metres. A ground of several kilometres takes `landscape_view.LandscapeGround`, which loads the heights near the camera:

```blood
let cache = asset_cache.open("out/ground.cache", cache_key)?
let ground = landscape_view.LandscapeGround.new(app.renderer.gpu, app.shaders, terrain, mut cache, { point => if point.steepness > 0.8 { rock_color } else { grass_color } })?
ground.update(app.renderer.gpu, context.frame, terrain, app.renderer.view)   // After `begin_scene`, before the first pass
ground.draw(surface_pass.pass, app.renderer.view)
```

- `terrain` is a `landscape.Terrain` that starts at x 0 and z 0. `cache_key` must change with the heights.
- The config needs the shader file `landscape_ground` and the header `landscape_view.shader_header()`, and `main` provides `asset_cache.Pages` too.
- The hills cast shadows when the game draws them into the shadow map of the sun. Give the heights of the ground near the focus point in `Scene.ground_heights`:

```blood
let shadow_pass = app.begin_shadow_pass(context.frame, scene)
ground.draw_shadows(shadow_pass.pass, app.renderer.sun_view(), app.renderer.view, terrain)
let surface_pass = app.draw_surfaces(context.frame, move shadow_pass)
```

### A large ground behind a loading page

```blood
let loader = ground_view.GroundLoader.new("ground", config)?
// In each frame, until loader.is_done()
loader.load_next(mut app.renderer, Hills {}, 16, { point => colors.color_at(point) })?
menu.set_load_progress(loader.progress())
```

- One call loads up to 16 tiles. A tile has 32 cells on each side. More tiles in a call load sooner, and make the frame longer.
- Between `next_frame` and `present`, catch the error instead of passing it on. `samples/country_roads` shows it.
- `menu` is a `menus.MainMenu` on its loading page. When the game loads more than the ground, give each part a share of the bar.
- `loader.unload(mut app.renderer)` takes the ground away, also when it is only half loaded.

## Roads

```blood
let network = roads.RoadNetwork.new()
let farm = network.add_node(math.Vec2.new(-80.0, 0.0))
let bridge = network.add_node(math.Vec2.new(20.0, 10.0))
let village = network.add_node(math.Vec2.new(90.0, -30.0))
let highway = roads.RoadConfig { kind: PAVED, half_width: 3.5, speed_limit: 20.0, priority: 1 }
let _ = network.add_road(farm, bridge, [math.Vec2.new(-30.0, 18.0)], highway)
let _ = network.add_road(bridge, village, [], highway)

let route = network.find_route_between(player_position, village_position, .Fastest)
if route is .Some(found) { show_distance(found.remaining_distance()) }
```

- `roads.RoadNetwork.load(path, ["dirt", "paved"])` reads the same from a JSON file with `nodes` and `roads`. The place of a name in the list is the `kind` of the road.
- `roads.RoadNetwork.from_lines(lines, join_distance)` makes a network from loose lines. It joins ends that lie close together. It cuts a line where another line ends on it. It does not cut two lines that only cross.
- `find_nearest(position, max_distance)` returns the edge, the distance along it and the offset from its middle.
- Call `route.follow(position)` as the player moves. It sets `progress`, and `offset` is the distance from the route. Find a new route when `offset` grows too large.
- `route.lane_line(network)` is the line of the lane along the route. Give it to `vehicles.Driver`.
- A road with a higher `priority` has the right of way.
- A road with `is_on_ground: false` is a bridge or a tunnel. It has routes and lanes, but it gets no surface on the ground.

### The surface of a road

```blood
ground_view.load_roads(mut app.renderer, "roads", Hills {}, config, network, { kind =>
    if kind == PAVED { ground_view.RoadLook { center_line: .Dashed, has_edge_lines: true } } else { ground_view.RoadLook { color: DIRT_COLOR } }
})?
```

- Each road is a mesh of its own on the ground, so its edge is sharp at each distance. Give it the same `config` and the same ground as `load_ground`.
- The junctions and the round ends come by themselves. The markings stop before a junction, and they go away far from the camera.
- The surface is 3 cm above the ground. It does not change the height at a point.
- `app.renderer.unload_models("roads")` takes the roads away.

### Roads in a `landscape`

```blood
let plan = landscape.LandscapePlan { width: 400.0, depth: 400.0, origin: math.Vec2.new(-200.0, -200.0), kind_cell_size: .Some(0.5), heights }
plan.add_network(network, { edge, mut road => road.verge_width = 2.0 })
let landscape.BuildResult { terrain, road_weights, holes } = plan.build()
let ground_type = terrain.kinds.at(x, z)
```

- `origin` is the corner with the lowest x and z. The rings, the roads and the shores of the plan are places in the world.
- `add_network` adds each road that lies on the ground. The function changes the `landscape.Road` of an edge before the plan takes it.
- With `kind_cell_size` the plan fills `terrain.kinds`. A cell under a road holds the `kind` of the road, and each other cell holds 0. So start the kinds of your roads at 1. The road with the higher `rank` wins.
- Without `kind_cell_size` the kinds stay empty, and the game fills its own `KindGrid`.
- `KindGrid.fill_line(line, half, keep, put, spares, hidden)` paints a line that is `2 * half` metres wide. A new cell is `(old & keep) | put`. A cell with one of the bits of `spares` stays as it is. A cell for which `hidden(x, z)` is true stays too, for example above a tunnel.
- `road_weights` has one value for each point of the height grid, from 0 beside a road to 1 on it. Use it to mix the colour of the ground.
- `holes` are the outlines of the tunnel mouths. The ground has no surface there. Give them to `landscape_view`.

## Traffic

```blood
let lanes = roads.LaneGraph.new(network)
let cars = traffic.Traffic.new(lanes, traffic.TrafficConfig { car_count: 30 }, [traffic.CarSize {}, traffic.CarSize { length: 7.5, width: 2.3 }], seed)
cars.fill(lanes, player_position)

let obstacles = [traffic.Obstacle { position: player_position, radius: 0.5 }]                        // In each fixed step
cars.step(lanes, player_position, obstacles, app.steps.seconds, { position => is_in_view(position) })
for i in 0..cars.cars.len() { if cars.cars[i].is_active { draw_car(i, cars.pose(i, app.steps.fraction)) } }   // In each frame
```

- The car at index `i` always has the size at `i % sizes.len()`. So the game can keep one model for each index.
- `variation` is a random number that a car gets when it appears. Pick the paint with it.
- A car appears only between `min_spawn_distance` and `max_spawn_distance` from the player, and only where the last argument returns false. Beyond `remove_distance` it goes away.
- `CarPose.angle` is 0 along x and grows toward z, as in `vehicles`. `travelled_distance` turns the wheels.
- For a car near the player that must drive with real physics, call `set_guided(i, true)`. Then drive it with `vehicles.Driver` along `append_path_ahead`, and report its place with `guide` in each step. The other cars keep their distance to it.
- A save does not need the cars. Call `fill` after a load.

## A minimap

```blood
let small_map = minimap.Minimap.new(minimap.MinimapView { area: ui.Rect { x: 24.0, y: 24.0, w: 180.0, h: 180.0 }, center: math.Vec2.ZERO })
let lake = minimap.MapArea.new(shore)

small_map.view.center = player_position                                    // In each frame
small_map.view.ahead = look_direction
small_map.draw_background(mut app.canvas, theme.surface)
small_map.draw_area(mut app.canvas, lake, water_color)
for edge in network.edges { small_map.draw_road(mut app.canvas, edge.line, edge.config.half_width, 2.0, theme.muted_text) }
route_line.clear()
route.append_rest(mut route_line)
small_map.draw_line(mut app.canvas, route_line, 4.0, theme.accent)
small_map.draw_dot(mut app.canvas, goal, 4.0, theme.accent, true)
small_map.draw_arrow(mut app.canvas, player_position, look_direction, 8.0, theme.text)
small_map.draw_frame(mut app.canvas, 2.0, theme.text)
small_map.draw_north(mut app.canvas, "N", 12.0, theme.text)
```

- `ahead` is the direction that points up on the map, with a length of 1. Leave it at its default for a map with north at the top.
- `shape` is `.Round` or `.Square`. `meters_across` is the zoom.
- Things are drawn in the order of the calls.
- The last argument of `draw_dot` keeps the dot at the edge when its place is outside the map.
- `view.to_world(position)` turns a click into a place in the world, and `view.contains(position)` says whether the click is on the map.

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
- `add_moving_solid` adds a solid that the game moves: a lift, a door, the bed of a truck. It carries and pushes bodies, and no body moves it. Call `move_solid` with its new pose before each `step`. Use `set_pose` for a jump to another place. It goes through the ground and through other moving solids. For a loose load in a truck, make one moving solid for each board of its bed.
- `samples/crates` shows all of this but the save and the moving solids. `samples/driving` has those.

## A car to drive

`samples/driving` shows all of this section but the water, the traffic and the rig: a van made of boxes, a load of crates, a ramp, a chase camera and headlights.

```blood
let kind = vehicles.Kind { hull, mass: 1700.0, wheels: move wheels, steering, drive, ground_types: move ground_types, seats: move seats, lamps: move lamps }
let van = vehicles.Vehicle.new(0, start, 0.0, 1.0)
van.prepare(kind, 0.0, true)          // Full health, the fuel and the key.

// `world` is a static_world.StaticWorld. `traffic` and `people` are lists that the game fills before each step.
let road = vehicles.StaticRoad { world, traffic, people, own_vehicle_id: 0, wetness: 0.0 }
van.settle(kind, road, start_height)  // Once, before the first step and after each `teleport`.

// In each fixed step.
let drive_event = van.step(kind, road, vehicles.DriveInput { throttle, steer, handbrake }, seconds, seconds)

// In each frame.
let pose = van.pose_between(app.steps.fraction)
let body = pose.body()
let position_of_part = body.to_world(center_of_part)   // Its rotation is body.rotation.
let wheel = body.wheel(kind, pose, road, van.level, 0)  // `position` and `rotation` of one wheel.
```

Axes and angles:

- A vehicle looks along +x at angle 0, and the angle grows from x to z: `atan2(direction.y, direction.x)` of a ground direction. A model that looks along +x needs `Quat.from_rotation_y(-angle)`.
- In the space of a vehicle x is ahead, y is up and z is to the right. 0 is on the ground under its middle. `Kind.wheels`, `seats` and `lamps` use this space.
- The two parts of `Seat.exit_offset` are ahead and to the left.
- A wheel turns around its z axis. The cylinder of `flat_renderer` stands along y: multiply the rotation of the wheel by `Quat.from_rotation_x(PI / 2)`.

The ground:

- `StaticRoad` drives in a `static_world.StaticWorld`. It drives on floors and ramps, over and under bridges, and all other solids stop it. What stands less than `step_height` over the ground does not stop it.
- `OpenTerrain` needs only a ground and lists of boxes. For any other world, answer `vehicles.Environment` yourself. `docs/modules.md` lists its methods.
- `Kind.ground_types` holds one `GroundType` for each number that `SurfaceKinds.kind` gives. For a floor the number is the `material` of its solid. `grip` counts on dry ground, and `wet_grip` multiplies it as far as `wetness` goes from 0 to 1.
- `DriveConfig.max_drop_height` is the highest edge that a vehicle drives down. Set it above the end of each ramp that it should jump from.
- Water that is deeper than `Kind.water.max_wading_depth` stops the engine with the fault `Drowned`. The engine does not start before the vehicle is out of the water.

Driving:

- Each axle holds the vehicle up to its grip. Beyond that it slides, and `Pose.side_speed` and `Pose.slip_angle` tell how much. `DriveEvent.front_slip_speed` and `rear_slip_speed` are for the sound of the tires, smoke and marks.
- `handbrake` locks the rear wheels. `Kind.tires` sets how a slide feels, and `counter_steer` is the help that the player gets. `tires.can_slide: false` keeps a vehicle on its line. Motorcycles and tracked vehicles never slide.
- `parking_brake` is on at the start. The game sets it to false when someone drives. Without it a vehicle rolls down a slope. `Occupant.leave` sets it again.
- A hit takes away only the speed into the obstacle. `DriveEvent.hit_speed` is that speed, and `DriveEvent.impact` also has the place, the direction and the impulse. `hits.can_glance: false` stops the vehicle at each hit.
- A vehicle that is stuck stays where it is. `drive.can_teleport_when_stuck: true` puts it beside the obstacle after a moment, for vehicles that no player watches. `DriveEvent.has_teleported` reports it.
- `Vehicle.velocity` gives the velocity in the world. `Vehicle.teleport` puts the vehicle at another place at rest.

Two vehicles share a hit by their `Kind.mass`. `Fleet.step` gives the other vehicle its part. Call `Fleet.collect_obstacles` before the step of each vehicle, or one hit counts twice. Without a `Fleet`, fill `traffic` with `Vehicle.moving_obstacle`, and give `DriveEvent.impact` to `Vehicle.receive_impact` of the vehicle with the id `impact.vehicle_id`.

Getting in and out: `vehicles.Occupant` is one person, with the states `Outside`, `Entering`, `Seated` and `Leaving`.

- `enter` and `leave` start the way, and answer false when the vehicle is too fast. `Occupant.step` runs in each fixed step and gives the state when it changes. Seat 0 is the driver: the engine starts when they sit and stops when they leave.
- `Vehicle.find_exit` finds a free place beside the vehicle.
- For several people in one vehicle take `Rider` and `Vehicle.update_riders`.

Lamps: `Vehicle.collect_lamp_beams` gives the place and the direction of each lamp that is on. Head lamps are on only while the engine runs and `is_dark` is true. Make a `lighting.Light` of each beam:

- `app.renderer.lights.add_dynamic` holds for one picture. Call it in each frame, before `app.present`.
- `cone_angle` is half of the cone, in radians. 0 gives a light without a cone. `range` is in metres. `color` is linear and can go above 1.
- Lights show only when the sky is dark. The renderer shows 12 lights, and only the 2 nearest dynamic ones throw shadows.
- `owner_id` is the `owner_id` of the model instances of the vehicle, so that its own body does not shade its lamps.

A driver without a player: `Driver.step` follows a path and gives the input and a `DriverState`. A state that starts with `Needs` waits for the game.

| State | Who acts | How it ends |
|---|---|---|
| `Driving` | The driver | At the end of the path, or when the vehicle does not get ahead |
| `StartsReversing` | The driver. It shows for one step | `Reversing` follows |
| `Reversing` | The driver | After `reverse_duration`, with `NeedsPath` |
| `NeedsPath` | The game: find a new path from here. It shows for one step | The driver follows the path that it gets, also the old one |
| `WaitsForPerson` | The driver. A person is in the way, with `yields_to_people` | When the person has gone |
| `Arrived` | The game: give a new path and set `next` to 0 | With a new path |
| `NeedsReset` | The game: move the vehicle, or leave it there. It has reversed `max_reverse_count` times | With `Driver.reset`. Until then the vehicle gets no throttle |

A rig for `vehicles_view`: `N` counts from 0.

| Part | Bone | Clip |
|---|---|---|
| Body | `p_body` | `pitch`, `roll`, and `lean` for a motorcycle |
| Wheel `N` of `Kind.wheels` | `p_wheel_N` | `spin_N`, and `susp_N` for its spring |
| Door `N` of `Seat.door_index` | `p_door_N` | `door_N` |
| Fork | `p_fork` | `steer` |
| Crank of a bicycle | `p_crank` | |
| Trailer | `p_hitch` | `hitch` |

`p_body`, `pitch`, `roll`, and the bones and clips of the wheels and doors must be there, but `susp_N` can be missing. All others can be missing too.

## A level

```blood
@derive(Copy, Eq, std.Json) enum Kind { Wall, Crate, Gem }
@derive(Copy, std.Json) struct ObjectData { pub points: u64 = 0 }
@derive(Copy, Eq, std.Json) enum PointName { PlayerStart }

let level: levels.Level<Kind, ObjectData> = levels.Level.load("level.json")?
let start = level.require_point(PointName.PlayerStart)?.position
for object in level.objects { add_instance(object.id, object.kind, object.position, object.orientation(), object.scale) }

let editor = level_editor.Editor.new(move level, move palette)       // One PaletteEntry for each kind
let screen = level_editor_view.Screen.new()
// In each frame of the editor, after app.begin_scene(screen.camera.to_camera())
if screen.update(mut editor, mut app.canvas, app.renderer.view, pointer, ground) == .Save { editor.save()? }
editor.take_changed_ids(mut changed_ids)                             // Make the instances of these ids again
screen.draw_marks(editor, mut lines, app.renderer.view, ground)      // Into a line_renderer.Renderer<level_editor_view.MarkColor>
screen.draw(editor, mut app.canvas, app.renderer.view, pointer)
```

- Start with a file that has only `{"next_id": 1, "objects": [], "points": [], "areas": [], "paths": []}`, and build the rest in the editor.
- A save of the game keeps a `levels.ItemId`, never the index of an object. The index changes when somebody deletes an object before it.
- `require_point`, `require_area` and `require_path` take an enum of the game. A name that the level lacks gives an error at the start, and not in the middle of the game.
- An id of `take_changed_ids` that `level.find_object` does not find belongs to a deleted object, or to a point, an area or a path.
- The editor changes only the level. Make the solids and the paths of the game again when the player goes back to play, and call `screen.close(mut editor)` before.
- Pause the rules with `app.set_paused(true)` while the editor is open. Open it with a key only when `AppConfig.is_development` is on, so the players never see it.
- The marks need `line_renderer` in `AppConfig.shader_files` and `line_renderer.shader_header()` in `AppConfig.shader_headers`. Take the colours from `level_editor_view.line_style()`.
- `PaletteEntry.bounds` is the size of a kind at scale 1, around its position. The mouse finds the object by it.
- The editor shows each key of the data of an object. An `Option` that is `.None` has no key in the list, so give each value a default.
- Points and paths have no scale. A group scales each object at its own place.
- Cmd+W and Cmd+Q end the game, also in the editor. Save before.
- `samples/level_editor` shows all of this. There F1 opens the editor in each build.

## A figure that jumps

```blood
let move_config = character_controller.MoveConfig {
    walk_speed: 6.0, run_speed: 6.0, turn_rate: .Some(16.0), momentum: .Some(character_controller.MomentumConfig {})
    air: character_controller.AirConfig {
        fall_gravity_scale: 3.9, release_gravity_scale: 6.3, max_fall_speed: 24.0, air_jumps: 1, late_jump_seconds: 0.1, early_jump_seconds: 0.12
    }
    slide: character_controller.SlideConfig { lies_down: false, steering: 6.0 }
}.with_jump(2.2, 0.42)
let hero = character_controller.Controller.new(start, move_config)
hero.ledge_config = .Some(character_controller.LedgeConfig {})

// In each fixed step.
world.move_solids(platform_poses)
let input = character_controller.Input { direction, jump: is_jump_pressed, jump_held: is_jump_held }
let event = hero.step(world.for_body(move_config), input, app.steps.seconds)
if hits_spring { hero.body.launch(math.Vec3.new(0.0, 14.0, 0.0)) }
```

- `with_jump(height, seconds_to_top)` sets the speed of a jump and the gravity on the way up, in metres and seconds. Each gravity scale multiplies `MoveConfig.gravity`.
- `release_gravity_scale` works while the body rises and `jump_held` is false. It makes a short press a low jump. Below `rise_gravity_scale` it does nothing.
- `jump` is true only in the step in which the player presses the key. `late_jump_seconds` lets him jump after an edge, and `early_jump_seconds` keeps a press until he lands.
- Without `momentum` the body has its full speed at once, and a jump stops in the air when the player lets go of the direction.
- `launch` adds a speed in metres each second. Use it for a spring or a blast.
- `Input.acceleration` is wind or a lift, in metres each second squared. An upward one above the gravity raises the body from the ground.
- `MoveEvent` says when the body jumps, jumps in the air, hits its head, lands or grabs a ledge.
- `foot_radius` is how far the middle of the body can stand past an edge.
- A body that falls or jumps against an edge grabs it when `ledge_config` is set and the player steers at it. The jump key or the direction takes it up, and the opposite direction lets go. `is_hanging` and `ledge_climb_progress` are for the animation.
- A body slides on a solid that is steeper than `static_world.Config.max_slope`. With `lies_down: false` it stays on its feet, can jump, and takes its speed along.
- `CharacterBody.step` does all of this but the ledges. `advance` moves only along the ground.

A body with `turn_rate` gains speed on a path, rounds the corners and slows for a sharp turn and for the end. It stays on the path where the inside of a corner is not free. `corner_radius` is how far before a corner the turn starts. `MoveEvent.distance` always counts the length of the path.

A person of the game with an own position and an own path takes the same motion from `PathMotion`, without a `CharacterBody`:

```blood
let pose = character_controller.PathPose { position: person.position, facing: person.facing, next_index: person.next_index }
let config = character_controller.PathMoveConfig { speed: 1.4, turn_rate: 12.0, corner_radius: 0.3 }
let step = person.motion.follow(corridor, path, mut pose, config, dt)
```

- The game implements `PathCorridor`. `is_corner_free` says whether the person can cut a corner, and `PathCorner.is_free` answers it from an `Environment`. `is_crossing` marks a part of the path that he jumps or climbs: `follow` ends exactly on its first point.
- `PathCenterLine` never cuts a corner.
- `PathStep.length` is the length along the path.
- `PathMotion.update` changes only the speed and the facing. Use it when the game moves the person itself.
- Call `PathMotion.stop` when the person stands still or the game moves him.
- A lower `turn_rate` makes a heavy body: it also gains and loses speed more slowly.

### Platforms, belts and volumes

```blood
let lift = world.add_solid(static_world.Solid.floor(min, max, 0.0, 0.2))
let belt = static_world.Solid { surface_velocity: math.Vec2.new(2.0, 0.0), ..static_world.Solid.floor(belt_min, belt_max, 0.0, 0.2) }

// In each fixed step, before the bodies.
world.move_solids([static_world.SolidPose { solid: lift, position: lift_position, yaw }])

let coins = static_world.TriggerVolumes.new([static_world.TriggerVolume { shape, value: Pickup.Coin }])
for event in events {
    if event.change == .Entered && coins.values[event.volume] == .Coin { coins.set_enabled(event.volume, false) }
}
```

- Call `move_solids` once in each step with all solids that move. A solid that is not in the list stands still in this step.
- `position` is the middle of the lower side of the solid, and `yaw` is as for `Solid.box`. `solid_pose` answers the present one. `place_solid` moves a solid and carries nobody, for example after a load.
- A body rides on its floor, turns with it, and takes its speed into a jump. `CharacterBody.floor_velocity` is that speed.
- Each query looks at every solid that has moved, so keep them to some dozens.
- Crates of `rigid_bodies` meet a solid where it is now, but they do not ride on it.
- A volume that is off or has moved away sends `Left`. `set_position` takes the middle of its lower side.
- `TriggerTracker.reset(who)` forgets where a body was and sends no events. Use it after a jump to a checkpoint.
- For wind, add the values of all volumes for which `tracker.is_inside(who, volume)` is true, and give the sum to `Input.acceleration`.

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

## A picture of a model for a button

`model_picture` draws one model into a picture for a build menu, an inventory or a shop:

```blood
let pixels = std.f32.round(64.0 * app.canvas.scale).to_u64()
let picture = app.renderer.model_picture(flat_renderer.ModelPicture { model: crate_model, width: pixels, height: pixels })
app.canvas.draw_image(picture, x, y, 64.0, 64.0, [0.0, 0.0, 1.0, 1.0], ui.Color { r: 1.0, g: 1.0, b: 1.0 })
```

- Ask for the picture in each frame that shows it, between `begin_scene` and `present`. The renderer draws it once and keeps it.
- `width` and `height` are window pixels. Multiply canvas units by `Canvas.scale`, and the picture is sharp on each screen.
- The model always fits into the picture, and the background is transparent. The light comes from the upper left and does not depend on the scene.
- `heading` and `pitch` are the direction of the camera in degrees, as in `Camera.orbit`. `tint` and `axis_scale` work as for an instance.
- `turn` turns the model, in degrees. A new `turn` draws the same picture again, so a model can turn all the time: `turn: app.frame_time.total_seconds.to_f32() * 40.0`. A new value of another field makes one more picture.
- Do not keep the texture: a picture that nobody asks for goes away after some time, and also when its model is unloaded.
- `samples/outpost` shows its buildings this way.

## Light, flash and outline of an instance

These fields of `ModelInstance` say "this thing here". Each one works for each model, also for a transparent one.

```blood
app.renderer.instances.update(lantern) { mut instance =>
    instance.emissive_color = model_renderer.Tint.from_hex(0xffa030)
    instance.emissive_strength = 4.0
}
app.renderer.instances.update(target) { mut instance => instance.flash_share = share }
app.renderer.instances.update(hovered) { mut instance => instance.outline = .Some(model_renderer.Outline { width: 3.0 }) }
```

- `emissive_strength` is light that the surface gives off, for a lamp, a screen or a pickup. The light around it does not change it. The exposure, the mist and the fog of war do. White paper in the sun has about 3, and a higher strength glows.
- An emissive instance does not light other things. Add a `lighting.Light` at the same place for that. Give both the same `owner_id`, so that the lamp casts no shadow in its own light.
- `flash_share` moves the surface toward `flash_color`, from 0 to 1. The game moves the share, for example from 1 to 0 in a quarter of a second after a hit. The colour looks the same by day and by night.
- `outline` draws one line around the visible shape. `width` is in window pixels, so multiply it by `Canvas.scale` for the same size on each screen.
- With `is_visible_through_walls` the line shows the whole shape, also behind a wall.
- Instances with the same `owner_id` share one line, for example the body and the head of a figure. With `owner_id` 0 each instance has its own line.
- A frame without an outline costs nothing, and a frame without a flash and without emissive light costs nothing.
- `samples/tactics` has outlines and a flash, and the lanterns of `samples/short_story` give light.

## Lamps

```blood
app.renderer.lights.add_static("kitchen", lighting.Light.lamp(position))
app.renderer.lights.add_dynamic(lighting.Light.torch(hand_position))
app.renderer.lights.add_dynamic(lighting.Light { owner_id: CAR_OWNER, ..lighting.Light.headlight(position, direction) })
```

- A static light stays, and `set_enabled` turns it on and off by its id. A dynamic light lasts for one frame.
- A surface that faces the light gets `color / (distance² + 0.15)`, so half as much at 1.4 times the distance. The sun at noon has about 3, and the moon less than 0.1.
- `range` only ends the light: it takes about 12 % at the middle of the range and all at the end. A larger `range` makes a lamp reach farther, not brighter.
- The colours of the three lights, for the brightest channel:

| Light | `color` | At 1 m | At 3 m | At 10 m | `range` |
|---|---|---|---|---|---|
| `lamp`, for a room | 1.5 | 1.3 | 0.15 | | 7 m |
| `torch`, a flame in the hand | 2.6 | 2.2 | 0.28 | | 9 m |
| `headlight`, a beam | 16 | 14 | 1.7 | 0.16 | 45 m |

- `cone_angle` is the angle from the middle of a beam to its rim, in radians. The beam gets weaker toward the rim. An angle of 0 gives light to all sides.
- `is_omnidirectional` also gives shadows above the lamp. Leave it off for a lamp below a ceiling, and it needs less.
- The nearest 12 lamps count. `app.renderer.lights.dropped_count` says how many were left out.

## Posing a figure of rigid parts

`skeleton.RigidSkin` moves the parts of a model that has one part for each joint, such as a door or a wooden figure:

```blood
let skin = skeleton.RigidSkin.new(rig, app.renderer.model_draws.part_names(model))?
app.renderer.instances.update(figure) { mut instance => skin.pose(rig, [(walk_clip, seconds, 1.0)], mut instance.pose) }
```

A game that places the joints itself calls the two halves of `pose` and changes the joints between them:

```blood
let head = rig.get_bone("head")?
skin.sample(rig, [(walk_clip, seconds, 1.0)])
let neck = skin.joint(head)
skin.set_joint(head, skeleton.BoneTransform { position: neck.position, rotation: neck.rotation.mul(look_rotation) })
app.renderer.instances.update(figure) { mut instance => skin.write_pose(mut instance.pose) }
```

- A joint is a place and a rotation in the space of the model: metres from the origin of the model. So `joint` also says where a hand holds a tool.
- Without a clip, `sample(rig, [])` gives the rest pose.
- `set_joint` moves only this joint. Set the joints below it too, for example the hand after the arm.
- `ModelInstance.pose` holds something else: how far each part moved from its rest pose. `write_pose` calculates that. Do not write joints into `pose` yourself.
- A model without a rig file gets its rig from `skeleton.Rig.from_joints(joints, [])`, with one joint for each part.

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
app.renderer.decals.update(poster, flat_renderer.Decal { texture: textures[0], position: new_position, normal, width: 0.6, height: 0.8 })
app.renderer.decals.remove(poster)
app.renderer.unload_decal_textures("harbor")
```

- `position` is the middle of the picture on the surface, and `normal` points away from the surface.
- A decal lies on all solid models within `depth`, so it follows uneven ground. It does not lie on transparent models and glass. Keep `depth` small where people walk, because it also lies on what moves through it.
- It gets the light, the shadows and the shine of the surface. The transparent parts of the picture show the surface.
- On a wall the top of the picture is up, and on the ground it is north. `rotation` turns it around `normal`, in radians.
- A later decal covers an earlier one. `update` moves or changes a decal and keeps its place in this order.
- `unload_decal_textures` also removes each decal that shows a picture of the group.
- A frame draws the nearest 256 decals in view. `app.renderer.decals.dropped_count` says how many it left out, and `App` writes one warning into the log.

### A round shadow below a figure

The shadow of the sun lies to the side, so in a jump nobody sees where the figure will land. A soft round shadow straight below it shows the place:

```blood
app.renderer.decals.add_blob_shadow(flat_renderer.BlobShadow { ground_position, height: feet.y - ground_position.y, radius: 0.4 })
```

- Call it in each frame before `present`. It lasts for one frame, like `lights.add_dynamic`.
- `ground_position` is the point of the ground straight below the figure. `height` is how high the feet are above it.
- The shadow is strongest on the ground, with `opacity`. It gets weaker with the height and is gone at `fade_height`. Take a `fade_height` well above the highest jump.
- On a slope, `ground_normal` tilts it.
- It lies on what is within 15 cm above and below `ground_position`, so it does not darken the figure in the air.
- These shadows do not count for the limit of 256 decals.
- `samples/starter` has one below the ball.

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

A game with its own frame calls the steps of `flat_renderer.Renderer`: `prepare`, `draw_opaque`, `begin_scene_pass`, `draw_output`. `draw` calls all four. `begin_surface_pass` and `draw_light` are the two halves of `draw_opaque`.

## A page of levels, best scores and counters

`menus.ListPage` shows rows that the player can pick. A row with `is_enabled: false` is dim and gives no event, and shows its `disabled_reason` in place of the detail.

```blood
@derive(std.Json) struct Progress { finished_levels: u64 = 0, scores: save.ScoreTable = save.ScoreTable {} }

let progress = save.DataFile.open(platform.data_folder("My Game"), "progress.json", Progress {})
let level_page = menus.ListPage.new<u64>(menus.ListTexts { title: "Levels" })
let rows = [menus.ListRow { id: i, name: "Level ${i + 1}", is_enabled: i <= progress.value.finished_levels } for i in 0..LEVEL_COUNT]
level_page.open(move rows, now)

level_page.update(app.canvas, app.canvas.area(), frame_seconds)
match level_page.handle_input(context) {
    .Picked(level) => start_level(level)
    .Back | .Nothing => ()
}
level_page.draw(mut app.canvas, now)
```

- `Picked` leaves the page open. Call `close` when the level starts.
- `DataFile` holds one struct outside the save slots. Change `value` and call `save()?`. Keep the struct small, because `save` writes the file in the frame.
- Without a file `value` is the default value. If the file does not read, `load_error` names the file and the field, and the next `save` keeps the old file as `progress.json.damaged`.
- A field that you add later needs `@std.Json(default: true)`. Without it an old file does not read.
- `scores.add(save.ScoreRow { name, value })` returns the place in the table, from 0, or `.None` if the score is too low. For a race pass `.LowestFirst`, both to `add` and to `find_place`.

`menus.ListScreen` is a panel over the game with the same rows, for a shop or a job board. It works by mouse, keys and gamepad, and scrolls:

```blood
let shop = menus.ListScreen.new<ItemKind>(menus.ListTexts { title: "Shop", empty: "Sold out" })
let rows = [menus.ListRow { id: item.kind, name: item.name.clone(), detail: item.text.clone(), value: "${item.price} coins", is_enabled: item.price <= money, disabled_reason: "Not enough money" } for item in items]
shop.open(move rows, now)

shop.balance = "$money coins"
match shop.update_and_draw(mut app.canvas, app.canvas.area().place(460.0, 400.0), context) {
    .Picked(kind) => buy(kind)
    .Back | .Nothing => ()
}
```

- Call `update_and_draw` once in each frame. It draws nothing after the screen has closed.
- `Picked` leaves the screen open. Set `rows` and `balance` again after a purchase. `open` starts at the first enabled row.
- `Back` closes the screen, and so does `Cancel`. While `is_open` is true, give the input to no other screen and not to the player.
- `samples/widget_gallery` has a shop.

The ready HUD takes plain values. Each part shows when its value is set:

```blood
let hud_state = hud.State {
    counters: [hud.CounterState { label: "MONEY", value: money, prefix: "$" }]
    tracker: .Some(hud.TrackerState { title: "Deliver the parcel", seconds_left: .Some(95.0), objectives: [hud.ObjectiveState { text: "Collect the boxes", progress: "2/5" }] })
    combo: .Some(hud.ComboState { text: "x4", fraction_left: 0.6 })
    boss: .Some(hud.BossState { name: "THE WARDEN", level: 60.0, max_value: 100.0, phase_fractions: [0.5] })
    dial: .Some(hud.DialState { value: speed * 3.6, max_value: 160.0, unit: "km/h", danger_from: .Some(120.0) })
}
```

- The combo meter and the boss bar fade out when the value is `.None`.
- `level` and `max_value` have one unit. `phase_fractions` are marks on the boss bar from 0 to 1.
- The dial has a tick and a number at each `tick_step`. The part from `danger_from` to the end is red, and so is the large number there. `DialState.draw` also draws it without `hud.Screen`.

The compass shows when `bearing` is set. A marker has its offset from the player in metres, an icon, a name and a colour:

```blood
bearing: .Some(camera_bearing), compass_labels: ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
compass_markers: [
    hud.CompassMarker { offset: garage.sub(position), icon: hud.CompassIcon.Square, name: "Garage" }
    hud.CompassMarker { offset: parcel.sub(position), icon: hud.CompassIcon.Diamond, name: "Parcel", color: .Some(PARCEL_COLOR) }
]
```

- The bearing is in degrees. North is -y of the offset, and 90 is +x.
- The line below the strip has the name and the distance of the marker in the middle.
- Without a colour a marker has the accent colour of the theme. `CompassIcon.Image(texture, uv)` draws a picture of the game, and the colour tints it.
- A game with its own look takes `CompassStrip` for the places on the strip, and `CompassMarker` with an icon type of its own. `CompassStrip.nearest_marker` finds the marker under the pointer.

## Many units and alerts

`interaction.BoxSelection` selects targets with the mouse. A target is known by its `kind` and its `index`, so use the kind of the unit as `kind`.

```blood
let selection = interaction.BoxSelection.new<UnitKind>()

if selection.update(context, app.renderer.view, own_units) { show_orders(selection.selected) }
selection.draw(mut app.canvas)
```

- A click selects one target, and a box selects each target that it touches. Shift adds, and Command turns a target on or off. A double click selects all targets of that kind on the screen.
- The left button belongs to the selection. The list holds only what the game passes, so pass only the units of the player.
- When a unit dies, call `selection.remove(kind, index)`.

`hud.Alerts` is a list with the most important alert on top:

```blood
let alerts = hud.Alerts.new<AlertKey>()

alerts.set(.HungryPeople, .Warning, "People are hungry", hungry_count, now)
alerts.add(.Raid, .Critical, "Raid", now, place: .Some(raid_position))
alerts.update(20.0, 120.0, 260.0, now)
if alerts.handle_input(context) is .Some(key) { if alerts.find(key) is .Some(alert) { if alert.place is .Some(place) { look_at(place) } } }
alerts.draw(mut app.canvas, now)
```

- `set` gives the count of a state, and 0 takes the alert away. Call it in each step. `add` counts one more event of the same key.
- A `Notice` goes away after `notice_duration` seconds. A `Warning` and a `Critical` stay until `resolve`.
- `is_pointer_over` tells that a click belongs to the alerts.

`save.IdList` keeps things that point at each other, such as people and beds. `add` returns an id that is never used again. `get`, `update` and `remove` take the id, and `rows` has all of them in the order of their ids. The list saves itself.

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
| The unit under the pointer and the active unit | `ModelInstance.outline` |
| Damage texts and health bars | `world_markers.FloatingTexts` and `world_markers.draw_health_bar` |
| Damage texts and health bars | `world_markers.FloatingTexts` and `world_markers.draw_health_bar`. `add_amount` adds the number to the one that still shows at that place |
| Clicks that belong to the HUD | `is_pointer_over` of `hud.Screen` and `turns_screen.Screen` |
| Sounds with no recordings | `audio.PrototypeSound.sound_effect(.Shot)`, for `Setup.add_sound` |

- The outer cells of a `TileGrid` are always blocked. Make the grid one cell larger on each side.
- The start cell of a movement range is always allowed, also when it is blocked.
- Set `NavAgent.unit_id`, so that a unit does not block itself. Other units block the movement range, but `Pathfinder` takes units as obstacles instead.
- A fog level of 0 is clear, and 1 hides everything. The fog darkens models only. Hide the units in it with `is_visible`.
- `AreaRenderer` needs the shader file `area_fill` and `indicators.shader_header()`.
- `hud.Screen.reserve(rect)` keeps the HUD out of an area, for example out of `turns_screen.Screen.areas`. Call it in each frame before `update`.
- `samples/tactics` does all of this.

## Workers and jobs

The game brings the type of a task, and a worker is a number.

```blood
@derive(Copy, Eq, std.Json) pub enum Task { Deliver { site: u64 }, Build { site: u64 } }

let board = jobs.JobBoard.new<Task>()
let reservations = jobs.Reservations.new<u64>()   // The key of a stock. Here it is the id of a building
let _ = board.offer(.Deliver { site }, 5.0, 3)    // Priority 5, at most 3 workers

// A worker with nothing to do. `score` is a function of the game, and .None means that the job cannot be done now.
if board.find_best({ job => score(job, position) }) is .Some(job) {
    if reservations.reserve_goods(worker, storehouse, 4, stored) { let _ = board.claim(job.id, worker) }
}

// The site is gone.
board.remove_where({ task => task.site() == site }, mut freed_workers)
for worker in freed_workers { reservations.release(worker) }
freed_workers.clear()
```

- `offer` with a task that is on the board already changes its priority and its limit. It adds no second job.
- `find_best` skips full jobs. Of two equal scores, the job that was offered first wins.
- `claim` answers false when the job is gone or full, or when the worker still has a job.
- `release` takes the worker off a job that stays open. Call it when the worker dies, too. `remove` ends the job for all its workers. Call it when the work is done.
- The board does not know the reservations. Release them for each worker that `release`, `remove` or `remove_where` sets free.
- `remove` and `remove_where` add to `freed_workers`. The game clears the list.
- `reserve_goods` answers false when the stock has too little that is not promised yet. `reserve_space` does the same for the space at the target.
- When the worker takes the goods, lower the stock and call `release_goods`. The space stays reserved until `release`.
- Both structs save themselves with `std.Json`.

## Buildings on a grid

```blood
let occupancy = grid_placement.Occupancy.new<u64>(grid)
let size = grid_placement.FootprintSize { cols: 2, rows: 3 }

let .Some(footprint) = size.centered_on(grid, hovered_cell, quarter_turns) else { return }
blocked_cells.clear()
if occupancy.can_place(footprint, { cell => tiles.is_blocked(cell) }, mut blocked_cells) {
    occupancy.place(footprint, building_id)
    for i in 0..footprint.cell_count() { tiles.set_blocked(footprint.cell(grid, i), true) }
}
let door = footprint.turned_cell(grid, 1, 3)   // Column 1, one row in front of the south side
```

- A quarter turn goes against the clock, seen from above. A door in the south then looks east. `Quat.from_rotation_y(footprint.yaw())` turns the model the same way.
- `Footprint.cols` and `rows` are those after the turn. Give a model the size from `FootprintSize`, and let its rotation turn it.
- `turned_cell` takes the column and the row before the turn. They may lie outside the footprint. It answers `.None` outside the grid.
- `centered_on` answers `.None` when the footprint does not fit into the grid.
- `can_place` adds each cell in the way to `blocked_cells`. The game clears the list. The function `is_blocked` is for water, rocks and doors.
- `place` stops the program when a cell has an owner. Ask `can_place` first.
- `Footprint.row_between(grid, from, to)` gives the straight row of a drag for walls, and `area_between` the rectangle. `centered_on` with each cell of the row makes one piece for each cell.
- Save the footprints of the buildings, and call `place` for each after a load. `Occupancy` has no save of its own.
- `samples/outpost` shows jobs, reservations and buildings together.

## A short year

```blood
let calendar = time_of_day.Calendar { days_per_season: 6 }
calendar.advance(hours, mut events)   // DayEnded(day), then SeasonChanged(season)
let sky = skylight.Sky.from_day(calendar.sky_day(47.0))
```

- `days_passed` starts at 0, and the first day is in spring. Set `days_passed` to start in another season.
- `advance` adds to `events`. The game clears the list. A long rest gives one `DayEnded` for each day.
- `sky_day` spreads the short year over the real one, so the sun is high in summer and low in winter. A latitude below 0 is south of the equator.

## Crowds, projectiles and waves

An action game with hundreds of enemies uses these parts. Make each of them once, and update them in the fixed step.

```blood
let flow = pathfinding.FlowField.new(tiles)
let crowd = crowds.Crowd.new(tiles.grid, 512)
let projectiles = combat.Projectiles.new(512)
let spawner = waves.WaveSpawner.new([waves.SpawnKind { weight: 8.0 }, waves.SpawnKind { cost: 5.0, first_wave: 3 }])
crowd.add(PLAYER_ID, player_position, crowds.AgentConfig { weight: std.f32.INFINITY, layers: PLAYER_LAYER })
crowd.add(enemy_id, position, crowds.AgentConfig { radius: 0.4, weight: 1.0, layers: ENEMY_LAYER })
```

One step of the game:

```blood
flow.update(tiles, [player_position])
crowd.set_position(PLAYER_ID, player_position)
for enemy in enemies { crowd.set_wanted_velocity(enemy.id, flow.direction_at(enemy.position).scale(enemy.speed)) }
crowd.update(seconds, { position, radius => place.push_out_of_solids(position, 0.0, radius) })
events.clear()
projectiles.update(world, crowd.index, mut targets, seconds, mut events)
```

- `FlowField` makes one search for all followers, so it is right for many units with the same target. `PathFollowers` is right for people with different goals. A flow field does not use links such as jumps.
- `FlowField.update` searches again when a target enters another cell or when a cell changes. A large map takes several steps, and the old field stays in use until then. `max_cells_per_update` limits one step.
- `NavAgent.half_width` is the clearance of a wide unit in cells. Make one field for each width.
- `FlowField.direction_at` is zero where no way leads to a target. `path_length` gives the way in metres, or `.None`.
- An agent moves towards its wanted velocity. `crowd.push(id, impulse)` knocks it back, and a heavy agent moves less. The push fades with `push_decay_rate`.
- An agent with infinite weight stands where `set_position` puts it, and the others give way.
- `crowd.index` holds the agents with their ids after each update. For pickups or other points, make a `spatial_index.PointIndex`: `clear`, `add` for each point, then `build`. A search without `build` gives the old points.
- `find_in_circle`, `find_in_box` and `find_along_segment` replace the list that you give them. The radius of a point counts. The last argument picks layers, one bit for each side.
- Fire with `projectiles.fire(start, velocity, combat.ProjectileConfig { damage: 14.0, target_layers: ENEMY_LAYER }, .Some(PLAYER_ID))`. The owner and the targets share one kind of id, and a projectile never hits its owner. When the pool is full, `fire` returns `.None`.
- The world of the projectiles is any `interfaces.RayTest`. The targets are your `interfaces.Damageable`, and the ids of the index go into it. Give a dead target no parts, because it stays in the index until the next update. The radius of a point in the index must cover all parts of the target.
- `Projectiles.update` applies the damage. The events are `HitTarget`, `HitWall` and `Expired`. With `pierce_count: 2` a projectile goes through two targets and stops at the third.
- `crowd.save_state()` and `projectiles.save_state()` go into the save. `crowd.restore(saved, { id => config_of_kind(id) })` asks the game for the config of each agent. `projectiles.restore(saved)` keeps what each projectile has struck.
- For aiming with a stick, call `aim_assist.apply(crowd.index, from, direction, { id => can_see(id) })`. It turns the direction towards the target that is nearest to the aim. Multiply the turn speed of the aim by `turn_speed_factor`. `max_angle` is in radians.

Spawn like this:

```blood
spawner.advance(seconds)
while spawner.next_spawn(alive_count, area, mut random, { position, kind => is_free(position, kind) }) is .Some(spawn) {
    add_enemy(spawn.kind, spawn.position)
    alive_count += 1
}
if spawner.is_wave_over(alive_count) { spawner.begin_wave(waves.WaveConfig { budget: 40.0 }) }
```

- Call `begin_wave` once at the start. It counts `wave` up. Each spawn takes the cost of its kind from the budget.
- `waves.SpawnArea` is a box with a distance from `center`, mostly the player. With no free place, the spawner tries again in the next step.

## People on paths

`pathfinding.PathFollowers` is the `Navigator` for people with an own goal each.

- Call `next_step` for each person, and `find_paths` once after them. `find_paths` drops each path that a new wall blocks, and tries goals again that nobody could reach before.
- With a search on a second task, use `create_request` and `accept_result`, and call `update_changes(ground)` once in each step.
- `Arrived` means that the person stands at the goal. `ArrivedNear(distance)` means that the way ends that many metres before it, for example at a wall. Then do not start the work at the goal.
- Call `remove(id)` when a person dies or leaves.
- For your own paths, `pathfinding.PathChanges` answers the same question: `update(ground)` tells whether the world changed, and `blocks_path` whether a path is cut.

## Quests

The game has an enum for its quests, one for the stages and one for what counts. All three derive `Copy, Eq, std.Json`. The JSON file uses the same names. A fourth type is a reward, for example `@derive(Copy, std.Json) struct Reward { coins: u64 }`. A game without rewards takes `quests.NoReward`.

```json
{ "LostCoins": { "title": "Lost Coins", "stages": {
  "Search": { "text": "Mara lost her coins.", "objectives": [{ "goal": "Coin", "text": "Find the coins", "count": 5 }], "next": "Report" },
  "Report": { "text": "Mara waits.", "objectives": [
    { "goal": "ReturnedCoins", "text": "Give the coins back", "next": "Returned" }, { "goal": "KeptCoins", "text": "Keep the coins", "next": "Kept" }] },
  "Returned": { "text": "Mara has her coins.", "rewards": [{ "coins": 20 }] },
  "Kept": { "text": "Mara is angry.", "failure": true } } } }
```

```blood
let quest_log: quests.QuestLog<QuestId, StageId, Goal, Reward> = quests.QuestLog.load("quests.json")?
let _ = quest_log.start(.LostCoins)
let _ = quest_log.report(.Coin)   // Counts in each active quest that waits for it
quest_log.update(app.steps.seconds)   // In each fixed step, for the time limits
for event in quest_log.take_events() {
    match event {
        .ObjectiveCounted { count, needed, .. } => show_notice("$count of $needed")
        .Completed(quest, ending) => for reward in quest_log.quest(quest).stage(ending).rewards { coins += reward.coins }
        _ => ()
    }
}
```

- An objective also takes `optional` and `hidden`, a quest takes `requires` with a list of quests. A hidden objective shows only when its stage begins.
- `QuestLog.new` takes quests from code. It cannot fail: the program stops when the code defines a wrong quest. Give it a local with its whole type, `let jobs: Vec<quests.Quest<QuestId, StageId, Goal, Reward>> = [...]`.
- `"time_limit": 90` gives a quest 90 seconds from its start. `time_left` is for the clock on the screen. Without time left, the quest gives `TimeExpired` and then `Failed`.
- `"repeatable": true` lets `start` begin a quest again after it ended. `can_start` answers for a job board, and `completion_count` says how often the player did it. One time is enough for the quests that require it.
- `rewards` belong to a stage, so each ending can have its own. The quest log only holds them, and the game gives them.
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
- `controls.StickPointer` lets a stick move the pointer. It writes the place and the click into the input like a mouse, so the code for the mouse serves both. Call it after `update_actions`:

```blood
let is_pointer_shown = game.stick_pointer.update(mut app.input, controls.StickPointerFrame {
    direction: actions.direction(.PointLeft, .PointRight, .PointUp, .PointDown), is_over_target: game.hovered_enemy.is_some()
    is_button_pressed: actions.is_pressed(.Click), is_button_held: actions.is_held(.Click), width: window_width, height: window_height, scale: window_scale, seconds: app.frame_time.seconds
})
```

- The pointer starts in the middle of the window and stays inside. It moves slower over a target. `edge_push` tells how far the stick pushes it against an edge, for example to turn the camera. It hides when the player uses the mouse, and `StickPointer.hide` hides it for a screen without a pointer.
- `width` and `height` are the size of the window in pixels, like `input.mouse_x`. `StickPointerConfig.speed` is in points for each second, and `scale` is the number of pixels in a point.
- `controls.HoldButton` gives one button two uses. `update` answers `Tapped`, or `HoldStarted` and later `HoldEnded`.
- `actions.press` and `actions.hold` press and hold an action from code, for example for a button on the screen.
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

## Buttons, lists and windows

`widgets` draws a control and answers for it in one call. A game keeps one `widgets.Widgets` in its state:

```blood
let screen = ui.ScreenContext.new(app.input, menu_actions, app.canvas.scale, now)
game.widgets.begin(mut app.canvas, screen)
if game.widgets.is_pointer_free_for_world() { game.handle_world_clicks(app.input) }

if game.widgets.begin_window(mut app.canvas, BUILD_WINDOW, mut game.build_window, "Build") is .Some(content) {
    let column = ui.Flow.column(content.area)
    let rect = column.next_across(28.0)
    if game.widgets.button(mut app.canvas, HOUSE_BUTTON, rect, "House", can_build) { game.start_building(.House) }
    game.widgets.show_tooltip(mut app.canvas, HOUSE_BUTTON, rect) { ui.Card { title: "House", stat_rows: [ui.StatRow { name: "Price", value: "40 wood" }] } }
    let _ = game.widgets.number_field(mut app.canvas, WORKERS_FIELD, column.next_across(28.0), mut game.worker_limit, 0, 20)
    game.widgets.end_window(mut app.canvas, mut game.build_window, content, column.used_height())
}
game.widgets.end(mut app.canvas)
```

- Each control and each window has a number that is unique on the screen. Keep the numbers as constants.
- A control with a value changes it and answers true when it changed. `text_field` answers with an event: `Changed`, `Confirmed` or `Cancelled`. After `Cancelled` the text is the old one again.
- Call `begin` before the world reads the mouse. `is_pointer_free_for_world` is false over a panel, over a control and while a drag that began there goes on. A drag that began in the world stays with the world. The answer comes from the panels of the frame before.
- While `is_typing` is true, a key writes text. Call `app.update_actions` with an empty list of contexts for the actions of the game.
- The arrows and the stick move the focus. `Confirm` presses, and `Cancel` closes a drop-down or the top window. `NextPage` and `PreviousPage` go to the next window. When `is_cancel_used` is true, do not open the pause menu with the same press.
- `panel` draws a background that belongs to the interface, for example a bar at the top. A control on no panel also keeps its clicks from the world.
- A window is as high as the number that `end_window` gets. The player drags it by its title, and a click brings it to the front. The order of the calls does not matter.
- `begin_list` gives the visible rows and their rectangles, and `end_list` ends the clip. `picked` is the row of a click or of `Confirm`, and `List.selected` is the chosen row.
- `begin_table` takes a function that compares two items in a column. It sorts again while values change, and equal items keep the order of their numbers. `Table.item(row)` gives the item in a row, and `Table.selected` is an item, not a row.
- `graph` shows the values of the last point in its legend, or of the point under the pointer. It takes one text for each point, or an empty list. `draw_sparkline` is a small graph for a cell.
- `CardChoice.open` shows cards over everything, and `choose_card` answers with the index of the chosen one. For `input_delay` seconds it takes no click, because the player may still hold the fire button.
- `ActionWheel` puts many actions on one button. Call `open` when the button is held, `point` with the direction of a stick in each frame, and `close` when the button is let go. `close` answers with the index of the chosen item, and `cancel` chooses nothing. The first item is at the top, and the others follow clockwise. `draw` has the colours of the theme. A game with its own look draws the items itself, with `WheelLayout.item_center` and `highlights`.
- The function of a tooltip runs in each frame while the tooltip is open, so its numbers are never old. `ui.Popover.hover` does the same for a thing in the world.
- The colours come from `AppConfig.ui_theme`. `Widgets.style` holds the sizes, and `Theme.card_style` holds the sizes of a card.
- `samples/widget_gallery` shows all of it.

## Size and layout of the interface

- A canvas is measured in units. At 1280 by 800 points one unit is one point, and on a larger window all grows with it. Set `app.canvas.grows_with_window` to false, and a larger window gives more room instead.
- `app.canvas.user_scale` is the size that the player picks. 1.25 makes all a quarter larger. The canvas never gets smaller than 900 by 600 units, so a large value has no effect in a small window.
- `ui.Flow.row` and `ui.Flow.column` place things by their size. `next(width, height)` gives the next rectangle, and goes on in the next line when the line is full. `next_from_end` places from the other end of the line, and `next_across` fills the row or the column across. `used_width` and `used_height` tell the size of all.
- `Widgets.button_width` gives the width for a label.
- `Canvas.begin_layer` draws over all lower layers, whatever the order of the calls. `begin_clip` cuts what is outside of a rectangle. End both with `restore`.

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
- `save.SlotFiles.add_autosave_slots(count)` and `save.Manager.new(slot_count, autosave_count)` add slots for autosaves after the slots of the player. `Manager.is_autosave_due(interval_seconds)` tells when to save, and `slot_list.next_autosave_slot()` gives the unused slot or the oldest one.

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
| Buttons, windows, a table, a graph | `samples/widget_gallery/gallery.blood` |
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
| Workers with jobs, and buildings that the player places | `samples/outpost` |
| Hills and water | `samples/hills` |
| A car, a loose load and a chase camera | `samples/driving` |
| Roads, traffic, a minimap, and a ground that loads behind a loading page | `samples/country_roads` |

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
- `format.duration(seconds)` gives `2:05` or `1:02:05`, and `format.duration(seconds, 2)` gives `1:05.30` for a race. Round a countdown up first, so that it shows `0:00` only at its end.
- `format.grouped(12400)` gives `12,400`, `format.short(12400.0)` gives `12.4k`, and `format.signed(3.0)` gives `+3`.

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
| `camera_rig`, `world_markers`, `hud`, `minimap`, `portrait`, each module with `_screen` in its name | yes | yes |
| `ground_view` | yes | no |
| `vehicles_view` | yes, as poses of model instances | yes |
| `line_renderer`, `indicators`, `effects_view` | yes, in the scene pass | yes |
| `landscape_view` | `LandscapeGround` | the rest |
| `plants_view` | `TreeInstances` and `Grass` | the rest |
| `water_view` | `Lake` | the rest |
| `weather_view` | `FallingWeather`, `sky_in`, `render_settings_in` | the rest |
| `scope_view` | no | yes |
| `fog_of_war_view`, `tile_streaming` | no | yes |

## Tools for models and rigs

- Forma makes the models: <https://github.com/wrong-nebula/forma>, version 0.4.6. Give its path in `FORMA`.
- BoneDry makes the rigs: <https://github.com/wrong-nebula/bonedry>. The engine reads version 2 of `.bdc`. Commit `a2cc208` of BoneDry does not write that version without changes. Give the path of a BoneDry that writes it in `BONEDRY`.
- `uv` runs the Python scripts.
