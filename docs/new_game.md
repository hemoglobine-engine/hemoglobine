# A new game

## Start

```zsh
tools/new_game.sh my_game ../my_game "My Game"
../my_game/run.sh
../my_game/app.sh
```

The first line makes the folder `../my_game` with its own Git repository, the engine in `engine/`, one model, a font and `main.blood`. It does not touch a folder that exists. `run.sh` builds and starts the game. `app.sh` makes `out/My Game.app`.

`tools/app.sh` makes the app for any game. Its first lines list the options.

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
    app.present(mut runner, context, application.Scene { focus_point, sky })
}
app.stop(mut runner)
```

- `next_frame` answers `.None` while the window is hidden. Skip the frame then.
- `steps` holds the number of rule steps that are due, the length of one step in seconds, and how far the picture lies between the last two steps.
- `set_paused(true)` stops the steps. `set_time_scale(0.5)` gives slow motion. At most eight steps run in one frame.
- Time that passes while the game is paused or hidden is dropped.
- `context.dt` and `context.total_time` go on during a pause. Use them for the camera and the screens.
- `begin_scene` must come before `present` in each frame.
- For a picture without a window, call `begin_frame` with the size, then `begin_scene`, then `draw`.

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

## Particles, lines and your own drawing in the scene

A game opens the scene pass itself when it draws more than models. These lines replace `app.present`:

```blood
let scene_pass = app.begin_scene_pass(context.frame, application.Scene { focus_point, sky })
particles.clear()
particles.add_particles(app.renderer.view, sparks, spark_styles, (1.0 - app.steps.fraction) * app.steps.seconds)
particles.upload()
particles.draw(scene_pass.pass, app.renderer.view)
app.present_scene(mut runner, context, scene_pass)
```

The game makes the particle renderer once:

```blood
let config = application.AppConfig { title, shader_dirs, font, shader_files: ["effects_view"], shader_headers: [effects_view.shader_header()] }
let particles = effects_view.ParticleRenderer.new(app.renderer.gpu, app.shaders, flat_renderer.SCENE_COLOR_FORMAT)?
let spark_styles = [effects_view.ParticleStyle { color: math.Vec3.new(14.0, 7.0, 2.0), is_additive: true }]
```

- The styles stand in the order of `Particles.kinds`. `add_drops`, `add_marks` and `add_rings` take the other lists of `effects`.
- The scene pass comes after the light and before the glow. Colours are linear, and a colour above 1 glows.
- The solid models hide what lies behind them. Nothing in this pass writes depth.
- `line_renderer.Renderer` draws in the same pass. Give it the shader file `line_renderer`, its header and `SCENE_COLOR_FORMAT`.
- A pipeline of the game needs `SCENE_COLOR_FORMAT` and `SCENE_DEPTH_FORMAT`. The sky, the settings, the sun shadows and the lamps are bound for its fragment shader.
- Call `finish_scene` instead of `present_scene` for a picture without a window.
- `samples/room` draws sparks this way when the lamp goes on or off.

A game with its own frame calls the steps of `flat_renderer.Renderer`: `prepare`, `draw_opaque`, `begin_scene_pass`, `draw_output`. `draw` calls all four.

## A character with clothes

The body, the clothes and the clips of the engine lie in `engine/assets`. Add this folder to the last line of the `app.sh` of your game, so that the app bundle holds it too.

Load the character once. It needs no model group:

```blood
let assets = "engine/assets"
let skeleton = armature.Skeleton.load("$assets/skeletons/humanoid.json")?
let body_mesh = character_mesh.BodyMesh.load("$assets/bodies/human.mesh", skeleton)?
let features = character_mesh.Features.load("$assets/bodies/human.features.json", skeleton)?
let wardrobe = character_mesh.garments("$assets/clothes/clothes.json", skeleton, body_mesh)?
let outfit: Vec<u64> = []
for i in 0..wardrobe.len() { if ["field_jacket", "trousers", "boots"].any({ name => name == wardrobe[i].data.name }) { outfit.push(i) } }
let character = character_mesh.Character.new(skeleton, body_mesh, features, character_mesh.Shape {}, wardrobe, outfit)?
let model = app.renderer.character_draws.add(app.renderer.gpu, character)
app.renderer.characters.push(character_renderer.CharacterInstance { model, matrices: [] })

let animations = animation.AnimationSet.load(skeleton, "$assets/animation/built", "$assets/animation/humanoid.masks.json", "$assets/animation/humanoid.states.json")?
let animator = animation.Animator.new(skeleton, animations)
let foot_ik = animation.FootIk.new(skeleton, animation.FootIkData {})
let camera_anchor = animation.CameraAnchor.new(animation.CameraData {})
let pose = skeleton.rest_pose()
let world_pose = skeleton.rest_pose()
let foot_probes: Vec<math.Vec3> = []
let foot_grounds: Vec<animation.FootGround> = []
```

The game owns `position`, `velocity` and `yaw`. In each rule step it moves them, then it poses the body:

```blood
let (sine, cosine) = std.f32.sin_cos(yaw)
animator.parameters.set_number("velocity_x", velocity.x * cosine - velocity.y * sine)?
animator.parameters.set_number("velocity_y", -velocity.x * sine - velocity.y * cosine)?
animator.parameters.set_number("speed", velocity.length())?
animator.parameters.set_bool("grounded", true)?
animator.step(skeleton, animations, app.steps.seconds)
skeleton.apply(animator.output(), mut pose)

let root = armature.Transform { p: position, q: math.Quat.from_rotation_y(yaw) }
foot_ik.probes(pose, root, mut foot_probes)
foot_grounds.clear()
for probe in foot_probes { foot_grounds.push(animation.FootGround { height: level.ground_height(probe.x, probe.z), normal: math.Vec3.Y }) }
foot_ik.step(skeleton, mut pose, root, foot_grounds, animator.planted, 1.0, app.steps.seconds)
camera_anchor.step(skeleton, pose, app.steps.seconds)
for i in 0..pose.global.len() { world_pose.global[i] = root.mul(pose.global[i]) }
```

In each frame it gives the pose to the renderer. `rig` is a `camera_rig.Rig.new_third_person(camera_rig.Config {}, ground_position, heading)`, and `rig.rotate` turns it with the mouse or the stick:

```blood
character.matrices(world_pose, mut app.renderer.characters[0].matrices)
let target = camera_rig.FollowTarget { position: math.Vec2.new(position.x, position.z), foot_height: position.y, move_direction: velocity, steering: .Keys }
let view = rig.update(level, target, app.canvas.w, app.canvas.h, context.dt)
let _ = app.begin_scene(view)
```

For first person, the camera sits at the eyes and the head is hidden:

```blood
let back = camera_rig.backward_direction(rig.yaw, rig.third_person.pitch)
let view = camera_rig.camera_from_yaw(root.point(camera_anchor.at), back, rig.yaw, 0.62, 0.03)
app.renderer.characters[0].hidden_parts = character.head
```

- `level` is a struct of your game. `level.ground_height` is your own function. For the camera, `level` implements `interfaces.Terrain`, `interfaces.RayTest`, `camera_rig.ViewBounds` and `camera_rig.CollisionQuery`. `samples/animation/level.blood` shows all of them.
- `velocity` lies on the ground: its `x` is east and its `y` is south. The parameters `velocity_x` and `velocity_y` are the speed to the right and forward, as the body sees it.
- The names of the parameters come from `humanoid.states.json`. `crouch`, `fall_speed` and the trigger `jump` are there too. `animator.parameters.fire("jump")?` fires a trigger.
- `animator.play(animations, "upper_body", "smoke", animation.PlayOptions {})?` plays a clip over the walk.
- Keep the poses of the last two steps and show the pose between them with `app.steps.fraction`. Otherwise the body stutters on a fast screen.
- In third person, set `hidden_parts` back to 0. `animation.fit_view` turns the trunk and the arms with the camera, so that the hands show in first person.
- `samples/animation` does all of this, with jumps, stairs, props and four bodies.

## Tools for development

- Set `AppConfig.log_folder`, and `App.log` writes a file there with the name of the program. The log of the run before lies beside it as `.previous.log`. In an app bundle take `platform.data_folder("My Game")`, because the folder must be writable.
- In an app bundle the log also gets each line that the program prints as an error, and the message of a trap.
- `App.log.last_run` says if the last run crashed, and where the crash report of macOS lies.
- End the game with `app.stop(mut runner)`. Without it the next start takes the run for a crash.
- `app.show_profiler(mut runner, true)` shows the time of each part of a frame on the CPU, and of each render pass on the GPU. Put `app.profiler.begin("Rules")` and `app.profiler.end()` around a part of your own.
- With `AppConfig.is_development` the game loads each shader again when its file changes. `App.changed_files` then names the files of `AppConfig.watched_files` that changed since the last frame. The game loads those itself.
- `samples/room/run.sh --develop` shows all of this.

## Input

- `app.input` holds the raw keys, mouse and gamepad of the frame. A small program can read them there: `app.input.pressed.contains(.Space)`.
- A game makes an enum of its actions and an enum of its contexts, and binds them in a `controls.ActionMap`.
- Call `Actions.update` once in each frame, before the steps. The last context in the list lies on top: it takes its bindings away from the ones below. Two actions may have the same key when they have no context in common.
- `is_pressed`, `is_held`, `is_released`, `value`, `axis` and `direction` answer for the keyboard and the gamepad alike.
- The screens of the engine take `controls.Actions<controls.MenuAction>`. Give the game one action `Menu(controls.MenuAction)`, bind it with `controls.default_menu_bindings`, and read it with `Actions.select`. `samples/room/keys.blood` shows this.
- `Window.rumble` shakes the gamepad.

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
- `platform.data_folder("My Game")` gives the folder for saves and settings. Make it with `make_dir_all` before you write.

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
| `vehicles_view` | yes, as poses of model instances | yes |
| `line_renderer`, the lines of `indicators`, `effects_view` | yes, in the scene pass | yes |
| `scope_view` | no | yes |
| `landscape_view`, `water_view`, `plants_view`, `weather_view`, `fog_of_war_view`, `tile_streaming` | no | yes |

## Tools for models and rigs

- Forma makes the models: <https://github.com/wrong-nebula/forma>, version 0.4.6. Give its path in `FORMA`.
- BoneDry makes the rigs: <https://github.com/wrong-nebula/bonedry>. The engine reads version 2 of `.bdc`. Commit `a2cc208` of BoneDry does not write that version without changes. Give the path of a BoneDry that writes it in `BONEDRY`.
- `uv` runs the Python scripts.
