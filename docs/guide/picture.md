# Picture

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

### Inspect a level in isometric view

Open **Perspective** above the running game and choose **Isometric**. The stage enters **Edit** and looks down a cube diagonal. A small bar at the lower left shows the current heading. Its arrows turn the view by 90° about the centre. Right-drag to pan across the ground and scroll to zoom. A left click still selects a thing. Left-drag on a handle to edit it, or use the Select tool to draw a selection box. Press **F** to frame the selection without changing the angle.

Choose **Perspective** in the same menu to restore the previous perspective orbit. **Play** hands the camera and input back to the game. These controls leave level data alone.

A game can pass `camera.Camera.isometric(target, turn, half_height)` to `app.begin_scene`. Turn zero looks from positive X and Z. The heading increases by a quarter turn each step and wraps after four. A positive half height is the distance in metres from the centre to the top edge. Width follows the picture aspect ratio. The vertical pixel count divided by twice the half height gives pixels per metre at every depth. `View.screen_to_ray` moves the ray origin across the picture plane. Use that origin with the returned direction for picking.

The default lens remains perspective. In the harness, pass a positive `ortho_half_height`, a `target` and an optional `turn` to `set_camera` for isometry. Use `free` to release it. The frame event and `describe` report `ortho_half_height`. The editor actions are `isometric`, `turn_left` and `turn_right`.

Near and far enclose the centre symmetrically. Eye clearance is the greater of 32 metres and twice the half height (no source for this margin). Geometry beyond that depth range clips. The preview keeps directional shadows and GPU occlusion culling. It omits perspective screen reflections, the planar water mirror, ambient occlusion and contact shadows, lens and motion blur, distance mist, volume fog and lamp glow. [Fog along the ground](#fog-in-an-isometric-view) takes the place of mist and volume fog. The game keeps its settings when you switch back. Content streamed around a player still depends on what the game has loaded.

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
- For large scenes, [stream level cells](streaming.md) on a worker and set limits for GPU memory and bytes copied per frame.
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
- `samples/outpost` shows its buildings and workers this way. `samples/crates` uses it for loose objects.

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

## Many surfaces in one model

A game that builds thousands of simple surfaces while it runs collects them in a `models.SurfaceBatch` and loads one model:

```blood
let batch = models.SurfaceBatch.new()
let stone = batch.add_material("stone", math.Vec3.new(0.42, 0.40, 0.36), 0.9)
let paint = batch.add_material("road paint", math.Vec3.new(0.72, 0.70, 0.62), 0.7)
batch.add_box(stone, math.Vec3.new(0.0, 0.5, -4.0), math.Vec3.new(8.0, 1.0, 0.4))
batch.add_dashes(paint, math.Vec3.new(-20.0, 0.02, 3.0), math.Vec3.new(20.0, 0.02, 3.0), 0.12, 2.0, 1.5, 0.6, 7)
if batch.to_model("yard") is .Some(model) {
    let handles = app.renderer.load_models("yard", [model])?
    let _ = app.renderer.instances.add(model_renderer.ModelInstance { model: handles[0], position: math.Vec3.ZERO })
}
```

- `add_material` takes a name, a linear colour, the roughness, the share of metal and the glow, and gives the number for the shapes. All shapes of one material become one part of the model.
- The shapes are `add_rectangle`, `add_box`, `add_beam`, `add_disc`, `add_ring`, `add_cylinder`, `add_patch` for a puddle or a stain, and `add_dashes` for road paint. A rectangle, a disc, a ring, a patch and a dash show only their upper side.
- A shape without an area or with an unknown material adds nothing.
- `corner_count` and `triangle_count` say how large the model will be, before it is loaded. The same calls give the same model, byte for byte.
- The model is like one from a file: it takes light, casts a shadow and shows in reflections. It has one level of detail.
- Give each kind of flat surface a height of its own. Two of them at the same height flicker.
- Many copies of one ready shape need no batch, because the renderer draws all instances of a model together. A batch helps when the pieces differ.
- `camera_draw_steps` of `describe.visibility` counts the draw steps of the camera: one for each material of each visible model and level of detail.
- `samples/outpost/run.sh --surfaces batch` shows a yard that is built this way.

A large area costs less as tiles, because the renderer skips each model outside of the view:

```blood
let cut = batch.to_tiles("yard", math.Vec2.new(-32.0, -32.0), 16.0, 4)
let tiles: Vec<models.Model> = []
for tile in move cut {
    let models.SurfaceTile { model, .. } = move tile
    tiles.push(move model)
}
for handle in app.renderer.load_models("yard", move tiles)? { let _ = app.renderer.instances.add(model_renderer.ModelInstance { model: handle, position: math.Vec3.ZERO }) }
```

- `to_tiles` takes the corner with the smallest x and z, the side of a tile in metres and the number of tiles along each side. Load all models of the tiles as one group and give each an instance at 0.
- The middle of a triangle chooses its tile. A triangle outside of the area goes to the nearest tile, so nothing gets lost. A tile without triangles is left out.
- Each `SurfaceTile` has its `column`, `row`, `triangle_count` and `model`.
- The materials draw by their average height in the whole batch, the highest first, in the model of `to_model` and in each tile. So the picture is the same with and without tiles.
- `camera_triangles` of `describe.visibility` counts the triangles that the camera draws. It falls when the camera looks away from tiles.
- `samples/outpost/run.sh --surfaces tiles` shows the yard in tiles.

## A picture of a model for a button

`model_picture` draws one model into a picture for a build menu, an inventory or a shop:

```blood
let pixels = std.f32.round(64.0 * app.canvas.scale).to_u64()
let picture = app.renderer.model_picture(flat_renderer.ModelPicture { model: crate_model, width: pixels, height: pixels })
app.canvas.draw_image(picture, game_ui.Rect { x, y, w: 64.0, h: 64.0 })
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
- Diffuse probes can pick up an instance’s emission when they trace its geometry. Add a `lighting.Light` at the same place for direct light. Give both the same `owner_id`, so that the lamp casts no shadow in its own light.
- `flash_share` moves the surface toward `flash_color`, from 0 to 1. The game moves the share, for example from 1 to 0 in a quarter of a second after a hit. The colour looks the same by day and by night.
- `outline` draws one line around the visible shape. `width` is in window pixels, so multiply it by `Canvas.scale` for the same size on each screen.
- With `is_visible_through_walls` the line shows the whole shape, also behind a wall.
- Instances with the same `owner_id` share one line, for example the body and the head of a figure. With `owner_id` 0 each instance has its own line.
- A frame without an outline costs nothing, and a frame without a flash and without emissive light costs nothing.
- `samples/tactics` has outlines and a flash, and the lanterns of `samples/short_story` give light.

### See the player behind a house

A model that a game marks can open around a point and along a way. Everything else stays whole. Call `load_cutout` once, mark the models, and set `cutout` before `begin_scene_pass` in each frame.

```blood
app.renderer.load_cutout(app.shaders)?
app.renderer.instances.update(house) { mut instance => instance.opens = .Building }
app.renderer.instances.update(table) { mut instance => instance.opens = .Prop }
let _ = app.renderer.model_draws.set_material_opens(house_model, "floor", false)

app.renderer.cutout = .Some(model_renderer.Cutout { focus: middle_of_body, ground_height: feet.y, radius: 180.0, edge_width: 60.0 })
```

- `radius` and `edge_width` are pixels of the window. `radius` lies at the middle of the edge. Take them from `View.pixels_per_meter` if the opening must grow with the body.
- Only what stands between the camera and `focus` opens. What lies on the ground at `ground_height` stays, and so does everything lower.
- The surface gets darker toward the edge, down to half of its brightness. The edge has no grain, and it needs no temporal smoothing.
- An opened model keeps its whole shadow. Still water, room captures and probes also show it whole.
- A character, a model with a pose and a model with `is_moving` never open, whatever `opens` says.
- `set_material_opens` works by the name of a material in the model. A model without materials opens as one surface.

A parallel view can also keep a way free. `CutoutPath.along` paints it from points on the ground.

```blood
let way = model_renderer.CutoutPath.along(points, half_width, edge_width, ground_height, height, prop_height)
app.renderer.set_cutout_path(.Some(move way))
```

- The way opens what hides it from the ground up to `height` metres. It needs a `cutout` in the frame. With a `radius` of 0 only the way opens.
- A `.Prop` stays whole below `prop_height`, so a table on the way keeps its legs. The round opening treats a prop like a building.
- The way and the round opening add up, so both have one outline.
- In a perspective view the way opens nothing. A game with its own shapes fills `CutoutPath.field` itself.

For scenery that must not open, set `app.renderer.hidden_ring` to a `flat_renderer.HiddenRing` around the middle of the body. The thin oval appears only while something hides that point, and only in front of what hides it. Where the wall has opened, there is no ring.

`model_draws.opened_count()` says how many models opened in the last frame. Only these take the longer shader. A frame without `cutout` costs nothing.

In Room, start `--third --at 0.7,-3.6 --yaw 0 --pitch -12 --far 9 --shot house.png` with and without `--cutout`, `--ring` and `--whole-material NAME`. `--isometric 5 --cutout-path` shows the way around the house. In the editor, press ⌘K, search for the command **Cutout** of the running game, choose what opens, press **Run**, and then choose **Isometric** under **Perspective**.

## Scan of hidden characters

A scan shows the parts of a character that something else hides, as a grid with a bright rim and one line that sweeps down the picture. What is visible keeps its look. Turn the scan on for the whole picture and for each character:

```blood
app.renderer.instances.update(guard) { mut instance => instance.scan = .Some(model_renderer.Scan { opacity: 0.8, density: 2.0 }) }
app.renderer.characters[player].scan = .Some(model_renderer.Scan {})
let settings = flat_renderer.RenderSettings { scan: .Some(flat_renderer.ScanFill { color: math.Vec3.new(0.2, 0.9, 1.0) }) }
```

- `Scan` belongs to one character: `opacity` from 0 to 1, and `density` for its grid. A density of 2 has lines twice as close.
- `ScanFill` holds for all scanned characters: `color`, `grid_spacing` in window pixels, `speed` in sweeps per second, and `rim` for the brightness of the edge of the body.
- The grid stands still on the screen while the character moves. The line follows the time of the scene, so it stops when the game stops.
- A character does not count as hidden by itself, for example an arm behind the own chest. Everything with the same `owner_id` is one character, so give a held weapon the same `owner_id` and a scan too. Another character in front does count.
- Without `RenderSettings.scan`, or without a scanned character in the view, the scan runs no pass and makes no texture.
- An object thinner than about three pixels of the scene hides nothing for the scan.
- Try `samples/room` with `--scan`, and `samples/animation` with `--scan` for `character_renderer`.

### A building that appears from the ground up

`ModelInstance.rebuild` cuts one instance at a height in the world. Below the cut the model looks finished. On the cut lies a glowing band, and above the band the model is a dark body with a glowing grid. Nothing becomes transparent.

```blood
let share = build_seconds / BUILD_TIME
app.renderer.instances.set_rebuild(house, .Some(model_renderer.Rebuild { height: ground + (house_height + 0.1) * share }))
```

- `height` is the only number that a game must give. Move it from the foot of the model to a little above its top. Above the top the effect ends, and the picture is the same as without it.
- `band_width` and `band_color` are for the band, which is brightest at the cut. `grid_spacing` and `grid_color` are for the lines. The light of the grid swings between 50 and 100 percent.
- `darkness` from 0 to 1 says how dark the surface above the cut is, also under the band, so the band keeps its colour. It also dims what the instance and its materials give off there.
- `strength` is the light of the band and the grid, on the scale of `emissive_strength`.
- The effect works for each model of `model_renderer`, with textures, materials, masks and glass. Glass above the cut stays glass and gets the grid. Other instances of the same model stay as they are.
- `Instances.set_rebuild` is for a cut that moves in each frame. `Instances.update` works too, but it counts as a change of the still world, which makes diffuse probes start again.
- The shadow is that of the whole model.
- In the editor, choose an object and drag **Cut height** under **Build effect** on its page. An agent gives `set_object` a `rebuild_height`.
- `samples/outpost/run.sh --rebuild` builds its houses in this way.

### A material that glows by itself

One material of a model can breathe, flow or flicker without further calls, for example a rune, a screen or a power core.

```blood
let refused = app.renderer.set_material_glow(gate, "rune", models.MaterialGlow { color: math.Vec3.new(0.1, 0.6, 1.0), mode: .Breathe, phase: 1.5 })
```

| Mode | Brightness of the set colour |
|---|---|
| `Steady` | Always 100 percent |
| `Breathe` | Between 40 and 100 percent, once in 2.6 seconds |
| `Flow` | A bright band moves through the model, between 18 and 100 percent |
| `Overdrive` | A quick flicker between 68 and 132 percent |

- The material is named as in the source file of the model. All instances of the model show the glow, and the other materials stay as they are.
- `color` is linear and takes the place of the emission in the file. `RenderSettings.glow_strength` multiplies it, and an emission texture still does too.
- `phase` shifts the rhythm by an angle in radians, so two materials with one mode need not move together. The clock is that of the view.
- The answer is `.None`, or the reason of a refusal. An unknown material, a negative colour and a number that is not finite are refused and change nothing. `models.GlowMode.from_name` gives `.None` for an unknown name.
- Call it when the glow changes, not in each frame.
- A [shared material](#from-gltf-to-a-packaged-material) has the same mode and phase as `glow_mode` and `glow_phase`. The page of the material sets both under **Glow** as **Motion** and **Phase**, and its sphere shows the movement. To preview a saved material through the editor session, use `do` with action `show`, name `material` and the project-relative path in `text`. Opening the preview preserves unsaved edits and never writes the file.
- Diffuse probes take the full colour without the movement when they are built. A change to the emission colour refreshes the automatic grid on its next active frame. Changing only the mode or phase leaves it alone.
- `samples/flooded_ruin/run.sh --measure --glow` shows each mode on its flame model.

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
- Set `lighting.Light.characters_only` to true for a rim light. Skinned characters receive it automatically. For a model, set `model_renderer.ModelInstance.is_character` to true. Rules games mark actors and leave level objects on the default channel. A custom level renderer can use `lamp.characters_only ?? false` for the light.
- Ordinary lamps still light both characters and scenery. A restricted lamp skips shared probe bounce, fog and lamp glow. Objects can still cast shadows. Bloom or a reflection of the lit character can remain visible.
- `is_omnidirectional` also gives shadows above the lamp. Leave it off for a lamp below a ceiling, and it needs less.
- A scene can hold any number of lamps. A frame lights with the 1024 most important ones in view, and `app.renderer.lights.dropped_count` says how many it left out. A pixel only pays for the lamps whose range reaches its part of the view, so keep `range` short.
- `falloff: .InverseSquare` gives `color / distance²`, as a real lamp does. It is much brighter close to the lamp than the ready lights, which have `.Soft`.
- `radius` is the emitting radius in metres. A positive value widens the highlight and softens cast shadows. The `tube` vector runs from one end of a long lamp to the other. Its length affects the highlight. Shadow filtering uses the radius alone.

```blood
let ceiling_light = lighting.Light { radius: 0.02, tube: math.Vec3.X.scale(1.2), falloff: .InverseSquare, ..lighting.Light.lamp(position) }
```

### Rectangle and disc lights

Choose a [lamp face](world.md#edit-lamps-in-light) for a window or a luminous panel. A nearby floor picks up its shape. On polished boards the reflection follows the eye. Increasing roughness spreads the reflection. The light supplies no visible mesh.

For a custom lamp set `lighting.Light.area` to a `lighting.Area` and aim the unit vector `direction` out of the front. Use `.Rectangle` with a unit `right` perpendicular to the front and full `width` and `height` in metres. Give `.Disc` its **radius** in metres. Use positive, finite sizes. A face takes precedence over cone, tube and radius. Each face occupies one lamp in the clusters. Reach still fades to zero at `range` from the centre, even for a very wide panel.

The face emits uniformly on one side. For `lighting.Photometry`, pass zero for the half-angle and true for the last argument (`is_area`) to `problem`, `in_unit` and `color`. Integrating cosine over the front hemisphere gives π lumens per axial candela. Radiance is proportional to axial intensity divided by area. Enlarging the face spreads the same output. Direct light uses the solid angle of the face in place of point falloff and near-source softening.

The renderer clips the face at the receiver horizon and integrates its edges using [linearly transformed cosines](https://eheitzresearch.wordpress.com/415-2/). The glossy response uses an approximate analytic transform based on roughness and view angle (interpolation has no source). The disc has 32 edges, matching the editor outline in `level_commands`. Probes use the diffuse integral. Fog integrates solid angle and evaluates scattering phase towards the centre. Shadows use the existing six maps from the centre with a circular filter of equal source area. A long panel can therefore cast a rounder penumbra than its reflection suggests.

### Soft lamp shadows

Give a point or spot light a positive `radius` to keep a chair leg’s shadow sharp at the floor and soften it farther away. Increasing the radius widens the transition without changing the lamp’s output, reach or cone. Zero keeps the original fixed filter. Level lamps default to zero. [Set the radius in the editor](world.md#edit-lamps-in-light).

The renderer follows [Fernando’s percentage-closer soft shadows](https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf). It searches the still and moving maps for nearer surfaces. If a receiver is distance `d` from the lamp and the blockers average `b`, the estimated filter radius on the receiver is `radius × (d − b) / b`. The search and comparisons stay in one tile. Radius edits reuse its depth data.

This is an approximation. The search and filter stop at 32 texels (an implementation limit with no source). A very large radius can reach that limit. Very thin casters may be missed between taps, and a wide filter near a cube edge is clipped to that face.

- Every lamp but one with `is_fire` can cast shadows. It gets room in the shadow map by its size on the screen, and none when its shadow would be too small to see. A lamp that gets or loses its room fades its shadow in or out.
- When a lamp moves or a still object in its light changes, the renderer redraws the affected shadows. It reserves 12 tiles per frame for ordinary updates, enough for two lamps that shine to all sides or 12 beams. Others keep their old shadows until their turn. Lamps entering the view and lamps near a change to `is_moving` get extra draws immediately. When space is tight, the renderer tries smaller tiles and can keep lighting without shadows until room opens up.
- Characters and instances with `is_moving` get a new shadow in each frame, from every lamp that they come near. An instance that moves without `is_moving` counts as a changed still thing, so it can meet its own late shadow.
- An instance that belongs to a lamp takes the `owner_id` of the lamp. With `is_moving` its moves do not count as a change either.

Use `app.renderer.lighting_coverage()` or the `lighting` field of the harness `describe` reply to inspect the last view.

- Compare `lamps.enabled` across the world with `lamps.visible` after camera and light limits and `lamps.clusters.distinct_lamps` in the actual cluster lists. A lamp can appear in many lists. `peak_lamps` is the largest single list.
- `lamps.bound_tiles` counts the shadow tiles in the view. `resident_units` and `capacity_units` count 128 × 128 blocks across the atlas, including cached shadows outside the view. `reduced` counts lamps using smaller tiles. Check `no_room` for failed allocations, `deferred` for pending updates, and `too_small` and `fire` for lamps that skip shadows by design.
- During a pan, compare the four `cascades` by blend start, far distance and frames waiting for refresh. `nearby.contact_length` gives the requested length of contact shadows and `nearby.history_frames` counts frames since the last reset. These values describe the work sent to the GPU. Check the picture itself for flicker or seams.

### Physical inputs

A level lamp may add `"output":{"unit":"Lumen","value":800,"kelvin":2700}`. The [US DOE](https://www.energy.gov/cmei/femp/purchasing-energy-efficient-light-bulbs) gives the bulb reference. The candle uses `{"unit":"Candela","value":1,"kelvin":1800}` from [NIST](https://www.nist.gov/si-redefinition/candela) and [Unity](https://docs.unity3d.com/es/2017.4/ScriptReference/Light-colorTemperature.html). Without output, point and spot lamps retain their strength, colour and soft falloff. With it, both old fields remain available for restoring the lamp.

For custom lights use `lighting.Photometry`, `lighting.BULB_60W` or `lighting.CANDLE`. Pass the same half-angle in radians to `problem`, `in_unit` and `color` as to the light, zero for a point. Check for problems first, then use the returned colour with `.InverseSquare`. The beam integrates the renderer's soft edge. A point emits 4π lumens per candela. For points and spots the reach fade and near-source softening still apply. Unresolved cones and peak colours beyond half-float range at the softening distance are refused. The [Kang approximation](https://colour.readthedocs.io/en/develop/_modules/colour/temperature/kang2002.html) covers 1667–25000 K. The engine clips negative linear sRGB channels and normalizes luminance.

Set optional `sun_lux` and `ev100` on `levels.LevelLight` or `flat_renderer.RenderSettings`. The first calibrates the clear noon beam on a perpendicular surface while preserving changes with time and cloud cover. The second replaces the exposure multiplier and auto gain for that frame. Raising EV by one halves the light before the film curve. [Filament](https://google.github.io/filament/main/filament.html) supplies the noon measurement and saturation exposure formula. The engine uses its existing atmospheric scale of 3.53 scene units per 127500 lux. Legacy emissive materials retain their existing scale.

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
- `metering` says how it measures. `.Samples` is the usual way and looks at 144 places. `.Histogram` counts every pixel, so a small bright thing that moves does not change the exposure by jumps. Then `low_percentile` and `high_percentile` say which pixels count: 50 and 95 take the lighter half without the brightest 5 %.

## Ambient occlusion and contact shadows

`samples/room` enables both. Set `ambient_occlusion` on `flat_renderer.RenderSettings` to `.Some(flat_renderer.AmbientOcclusion {})`. Its `radius` limits the distance in metres at which nearby surfaces darken indirect diffuse light. Its `contact_length` limits a short ray towards the sun. Zero disables that part. Other games keep their existing light until they enable the setting.

Both estimates use only surfaces visible in the depth image. Shadows near the edge of the screen can disappear as their caster leaves the picture. The half-resolution pass uses the horizon integral from [Jimenez et al., Practical Real-Time Strategies for Accurate Indirect Occlusion](https://www.activision.com/cdn/research/Practical_Real_Time_Strategies_for_Accurate_Indirect_Occlusion_NEW%20VERSION_COLOR.pdf). It reprojects earlier results with motion vectors or the last view of a still surface. A camera jump, a changed depth or a new image size discards old samples.

## The lens and the film

`RenderSettings` also holds what a camera does with the light. Everything here is off until a game asks for it, but for the halo, and what is off costs nothing.

```blood
let render_settings = flat_renderer.RenderSettings {
    depth_of_field: .Some(flat_renderer.DepthOfField { focus_distance: 4.0, f_stop: 2.8 })
    motion_blur: .Some(flat_renderer.MotionBlur { shutter_angle: 180.0 })
    film: flat_renderer.Film { temperature: 15.0, contrast: 1.1, tone_curve: .Agx, vignette: 0.3 }
}
```

- `halo_strength` is the share of the light that spreads around bright places. 0 turns it off.
- `bloom` takes the place of the halo. It spreads the light of bright places over a larger part of the picture, and a small light that moves does not flicker. `strength` is the share of the light: `bloom: .Some(flat_renderer.Bloom {})` gives the usual 0.04. It works in half of the size of the light, so a game that draws fewer pixels than the window has pays less for it.
- `depth_of_field` blurs what does not lie at `focus_distance`, in meters from the eye along the view. It computes the blur as a lens does: a smaller `f_stop`, a longer `focal_length` and a nearer focus blur more. Without a `focal_length` the lens fits the angle of the camera. A game that follows a person sets the distance to that person in each frame.
- `motion_blur` blurs what moves over the picture, and everything while the camera turns. `shutter_angle` is the part of a frame in which the shutter is open: 360 is the whole frame. Only the frames of a window have it. People stay sharp, because the engine does not know how they move.
- What `App.begin_scene_pass` draws, such as glass, water and smoke, has no depth and no motion of its own. It gets the blur of what stands behind it.
- `fxaa` smooths the edges of the finished picture. It needs no earlier frame, so it also works in a single picture, and in a window while `app.renderer.antialiasing.is_enabled` is false. Set `fxaa.is_enabled` to true. `fxaa.set_edge_threshold(value)` says how strong an edge must be and starts at 0.05. `fxaa.set_softening(value)` says how much fine detail is softened and starts at 0.25. Both accept 0 to 1 and return false without a change otherwise. Grain, noise, outlines and the interface come after it and stay sharp. The **Profiler** lists its passes as `film colors` and `fxaa`. Compare both looks in a running game with `set_picture` and `{"fxaa":true}`.
- `film` changes the colours: `temperature` and `tint`, `contrast`, then `gain`, `lift` and `gamma` for red, green and blue, and `saturation`. `tone_curve` is `.Neutral`, `.Agx`, `.Aces` or `.SoftToe`. Use `.SoftToe` to reveal colour in deep shadows while keeping bright surfaces close to their original brightness.
- `vignette` makes the corners darker, and `grain` adds the noise of a film. Both go from 0 to 1.
- `dither` adds fixed triangular noise to hide bands in smooth skies on SDR and HDR screens. It starts on at one display step. `film.set_dither_strength(value)` accepts 0 to 4 and returns false without changing the strength otherwise. Switch `film.dither` off to keep the strength for later. Try `set_picture` with `{"dither":true,"dither_strength":1}` in a running game. Each call replaces the session overrides, and `{}` restores the game settings.
- `color_levels` replaces that noise with the ordered pattern. It gives red, green and blue that many steps each, from 2 to 256, for a picture with few colours. `ordered_dither` from 0 to 1 mixes neighbours in a fixed pattern, so that the steps do not show as bands. `samples/flooded_ruin` has 32 levels.

A person can also grade the colours in another program, on a picture of the game, and save a table. `load_color_table` reads a .cube file with a 3D table:

```blood
let table = app.renderer.load_color_table("assets/evening.cube")?
let film = flat_renderer.Film { color_table: .Some(table) }
app.renderer.unload_color_table(table)
```

The table takes and gives sRGB colours as the screen shows them, after all other changes of `film`.

## HDR display output

The game window starts in **Auto**. On an HDR screen, bright light such as the sun, a flame or a bulb can exceed paper white. Paper white is the brightness of ordinary white text. The film keeps the colour of the graded picture and uses the exposed light to decide how much brighter to make each highlight. The interface and outlines stay within paper white. On an SDR screen the game uses its usual BGRA8 picture.

Open **HDR display** on the page **Sun and sky** of the editor while a game runs. **Output** reports the peak available to the window as a multiple of paper white. This can change with the screen, brightness and power settings. **Standard** forces BGRA8. **Auto** follows the screen again. The choice lasts for this session and stays out of the level. The editor's shared preview is always SDR. Use a game window to see the effect.

- Set `HEMOGLOBINE_HDR=0` before launch to start in Standard. In the application loop, `app.display_output.automatic` selects the mode. A low-level `platform.Window` uses BGRA8 unless its owner sets `allows_hdr` and handles both target formats.
- In the harness, send `set_display_output` with `{"automatic":false}` or `{"automatic":true}`. Read `display_output` after the next frame. It reports the preference, whether there is a `window`, whether the drawable is `linear`, the value of `paper` and the current `headroom`. A linear drawable with headroom 1 has no extra range yet.
- Metal uses [Apple's extended linear layer](https://developer.apple.com/documentation/metal/displaying-hdr-content-in-a-metal-layer) and the [current screen limit](https://developer.apple.com/documentation/metal/performing-your-own-tone-mapping). Windows needs active HDR and a Vulkan surface offering [extended linear sRGB](https://docs.vulkan.org/refpages/latest/refpages/source/VkColorSpaceKHR.html) with RGBA16F. There the game uses [system SDR white](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/ns-wingdi-displayconfig_sdr_white_level) in [scRGB units](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range). MoltenVK on Mac keeps standard output.

### Inspecting highlights

PNG files, scripts and ordinary `look` pictures stay SDR. To inspect the film on Mac with Metal, set `HEMOGLOBINE_HDR_CAPTURE` to an absolute output file before starting the game with a harness. Send `look` with `{"hdr_headroom":4,"with_interface":true}` to simulate four times paper white. The returned shared picture is an SDR preview. Release its surface as usual.

Each such request replaces the file with the full frame before cropping, in rows from the top. Use the returned width and height. Each pixel holds four little-endian half floats in red, green, blue, alpha order. RGB is linear with paper white at 1. This measures the rendered picture at the requested peak. Only a live window can show what the screen accepts.

## Smooth edges

The frames of a window are joined with the ones before them (temporal antialiasing). So edges are smooth, and a picture that `dynamic_resolution` draws with fewer pixels gets sharp again after some frames.

- It is on. `app.renderer.antialiasing.is_enabled = false` turns it off.
- `upscale_filter` in the `RenderSettings` chooses how a picture with fewer pixels grows to the full size without this joining. `.SmoothCurve` is the default and weighs the 12 nearest pixels with a sharp curve. `.Soft` blends the 4 nearest ones. `.Sharpened` strengthens the soft picture against its 4 neighbours. The choice shows in single pictures, such as those of `look` and `shot`, and in a window while the joining is off. The joining already gives a picture in full size, so the filter has nothing to do there. At full size all three give the same picture. The interface always has the full size of the window. Try `set_picture` with `{"upscale_filter":"Soft"}` while the game runs. It needs no restart.
- The renderer checks for cuts before updating motion, ambient occlusion and fog, including when antialiasing is off. A change of output size, near plane, time moving backwards, a gap of at least a quarter second, a large turn or a jump of at least five metres starts fresh history. A normal scene scale adjustment keeps the joined picture. Call `app.renderer.reset_history()` for smaller teleports and scene switches. Quality changes and successful shader reloads do this automatically.
- `App.draw`, `Renderer.draw`, the pictures of `look` and the order `shot` of a script draw one complete picture without it. The order `film` shows it as a window does.
- A thing that `App.begin_surface_pass` draws needs `surface_output` or `moving_surface_output`. Without them it counts as a person: its edges flicker a little, because nobody knows how it moves.
- What `App.begin_scene_pass` draws has no motion either. The alpha that it writes says how much it covers, and light that is only added shows by itself. There the picture takes up to nine tenths of the new frame. So a spark keeps its light, and an edge that somebody sees through smoke or water flickers a little.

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

## Edge bands

Two thin bands make edges read as worn, with no change of a model. The edge band lies along each hard convex edge: it makes the colour lighter and turns the normal to the mean of the two faces, as a rounded edge does. The joint band lies in each concave joint, such as where a floor meets a wall: it makes the colour darker and takes the gloss away. The renderer finds the edges in the picture. A band is no geometry, so it casts no shadow and no model file holds it.

```blood
let wall = app.renderer.instances.add(model_renderer.ModelInstance { model, position, edge_bands: true })
let render_settings = flat_renderer.RenderSettings { edge_wear: 1.0, joint_grime: 1.0 }
```

- `edge_bands` of an instance says that its solid surfaces take the bands. It is false unless the game sets it. Give it to props, walls and floors. Leave it away from the bodies of people and animals and from plants.
- `edge_wear` and `joint_grime` are the strengths of the two bands for the whole picture, from 0 to 1. Both are 0 unless the game sets them, and then the bands cost nothing.
- A game with levels needs no code. Each kind of `kinds.json` takes the bands unless its row says `"edge_bands": false`. The `light` table of a level file holds `"edge_wear"` and `"joint_grime"`. The flat ground takes the bands, and actors do not.
- In the editor, **Edge wear** and **Joint grime** stand under **Surface wear** on the page **Sun and sky**. **Keep in level** writes them into the level.
- `HEMOGLOBINE_EDGE_BANDS` in the environment replaces the strengths of the game: `0` hides both bands, `1` shows both, `wear` and `grime` show one, and `all` shows both on every model, also on grass and tree crowns. `app.renderer.edge_band_override` does the same from code, with a `flat_renderer.EdgeBandOverride`.
- The edge band is 3.175 mm wide on each face, the radius of an eased edge on lumber of 2 inches (NELMA, "Standard Grading Rules for Northeastern Lumber", 2021, paragraph 710.0). The joint band is 20 mm wide on each face. That width has no source.
- At strength 1 the edge band doubles the colour on the edge, and the joint band keeps 0.29 of the colour in the joint and makes the surface matt. The two colour factors are the usual ridge and valley of the curvature in the Workbench of Blender 3.6. From there each band falls off evenly to its far side.
- Two faces form a hard edge when they turn by more than 35 degrees from each other, as in `tools/levels.py`.
- A band that is narrower than half a pixel is not drawn. At a picture height of 1000 pixels and a lens of 60 degrees the edge band ends about 5.5 m from the eye and the joint band about 35 m.
- The preset Low turns both bands off.

## Wear on open faces

Plain walls, floors and metal parts can look used without a texture and without texture coordinates. The renderer makes three patterns and one large pattern of dirt on the graphics card, once, before its first frame. It lays them over still models by their place in the world. Walls show pores, uneven tone and a few cracks. A material with more than 0.35 of metal shows grain, dents and tarnish. An upward face shows the grit and the cracks of a ground. Walls also get vertical streaks of rain, and dirt at their foot up to about 1.6 m above the ground.

```blood
let wall = app.renderer.instances.add(model_renderer.ModelInstance { model, position, wear: true })
let render_settings = flat_renderer.RenderSettings { wear_color: 1.0, wear_roughness: 1.0, wear_relief: 1.0 }
```

- `wear` of an instance says that its solid surfaces take the wear. It is false unless the game sets it. The pattern stands still in the world, so an instance with `is_moving`, with a pose or with `is_character` takes none. Leave `wear` away from a model that the game moves in another way, such as a door, or the pattern slides over it.
- `wear_color`, `wear_roughness` and `wear_relief` are the strengths for the whole picture. Colour and roughness go from 0 to 1 and relief from 0 to 2. At 0 a part is off. All are 0 unless the game sets them, and then the picture is the same as without the wear.
- `wear_size` is the size of a pattern in metres, 1.5 without another number. A pore is a hundredth of it, 15 mm, which air voids of concrete usually do not exceed (ACI 309.2R-98). The dirt is six times as large, and it shifts the pattern from place to place so that no crack comes back after each repeat.
- The pattern knows metal, upward faces and everything else, and no wood. Leave `wear` away from wooden things and from lawns, or they get the pores and cracks of concrete.
- Each face takes the pattern from the side that it looks to most. On a curved body with few polygons the pattern ends at a seam between two faces, so leave `wear` away from small round things.
- `ground_height` says where the walls stand. A rules game takes the height of its field.
- A game with levels needs no code. Each kind of `kinds.json` takes the wear unless its row says `"wear": false`. The `light` table of a level file holds `"wear_size"`, `"wear_color"`, `"wear_roughness"` and `"wear_relief"`.
- In the editor, the four sliders stand below **Joint grime** under **Surface wear** on the page **Sun and sky**. **Keep in level** writes them into the level.
- Formulas and numbers are those of [SANG](https://github.com/96Ems/SANG/blob/5d13ed9b1c3b3acdb5fed8f4c5ce674d9e986767/sang/gpu_wgsl_env.blood#L602).

What the bands do not do:

- An edge band shows where both faces are in the picture, and where a face ends against something farther away. In the second case it has half its strength and no turned normal.
- Relief of a normal map that turns by more than 35 degrees counts as a hard edge.
- The picture that flat water mirrors shows no bands. Blended surfaces, glass, terrain, grass and the instances of streamed level cells take none.
- `samples/room` shows both bands on its walls, floor and wooden props.

## A renderer of your own

A game that draws its whole picture itself still starts and runs through `application.App`:

- Give your renderer `app.renderer.gpu.with_same_queue()`, so that the graphics card keeps the order of the work of both.
- Set `app.display_output.automatic = false` if your last pass writes `Bgra8`. Otherwise the picture can be `Rgba16F` on an HDR screen.
- Send your camera through `app.begin_scene(camera).cam` in each frame, and draw with the answer. Then `look` and `set_camera` of the harness work.
- Draw into `context.frame` and `context.target`, then call `app.end_frame` in place of `present`.

The frame has no overlay of the engine then: no accessibility page, no captions, no frame counter and no profiler table. Draw `app.fps_counter` and `app.profiler` on a canvas of your own. `Runner.set_rate_reduction` lowers the refresh rate of the window.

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

A game with its own frame calls the steps of `flat_renderer.Renderer`: `prepare`, `draw_opaque`, `begin_scene_pass`, `draw_output`. `draw` calls all four on one thread. `begin_surface_pass` and `draw_light` are the two halves of `draw_opaque`. `prepare` takes the frame, because the workers record all passes of the engine there, up to the scene. So call each step once, and end the passes before you commit the frame.

### Procedural sprites

Select one unlocked emitter and choose **Edit curves** beside **Curves** on its page. The seven buttons show halo, spark, ring, smoke, flame, lightning and glint. Choose one and click **Use on selected emitter**. To restore the drawing supplied by the motion preset, clear **Sprite** on the page of the emitter. On the same page, set `orientation` to `camera`, `ground` or `direction` (the emitter's local +Y axis). Set `blend` to `add` or `cover`. The `seed` controls the pattern inside smoke, flame and lightning.

For direct drawing, use the same particle renderer and request the opaque depth copy before opening the scene pass.

```blood
particles.clear()
let sprite = effects.Sprite { center, radius: 0.3, shape: .Flame, facing: .Camera, seed: 17, color: math.Vec3.new(5.0, 1.0, 0.1) }
let accepted = particles.sprites.add(app.renderer.view, [sprite], .Add)
app.renderer.request_soft_depth()
let scene_pass = app.begin_scene_pass(context.frame, application.Scene { focus_point, sky })
particles.upload()
particles.draw(scene_pass.pass, app.renderer.view, app.renderer.soft_depth())
app.present_scene(mut runner, move context, move scene_pass)
```

Set `.Direction(axis)` for a world direction, or `.Ground` for a horizontal quad. Radius and `soft_distance` are positive metres. An invalid sprite or more than 4096 sprites in either mode rejects the entire batch. `particles.sprites.counts.refused` counts rejected batches across frames. In Room, try `--shot sprites.png --at -0.6,1.9 --yaw 0 --pitch -50 --sprites` to see the three orientations and seed comparisons.

### Ribbon trails

`effects_view.ParticleRenderer` also draws one smooth band of light through a list of points, for a blade, a projectile or an electric arc.

```blood
let points = [effects.RibbonPoint { position: hilt, width: 0.0, opacity: 0.0 }, effects.RibbonPoint { position: middle, width: 0.08, opacity: 0.6 }, effects.RibbonPoint { position: tip, width: 0.16 }]
let accepted = particles.ribbons.add(app.renderer.view, points, effects.RibbonLook { color: math.Vec3.new(0.4, 1.6, 3.0) }, .Add)
app.renderer.request_soft_depth()
```

Upload and draw as for sprites, with `app.renderer.soft_depth()`. Between two points the width in metres and the opacity change evenly. The band faces the camera and has a brighter core and soft edges. It takes `.Add` or `.Cover`, fades over `soft_distance` metres in front of a surface, and lies behind solid things in front of it. A band thinner than two pixels keeps two pixels and loses opacity.

One frame takes 4096 points for each blend mode. A trail with fewer than two points, an invalid number or more points than the mode has left is refused whole. `particles.ribbons.counts.refused` counts the refusals. Publish it to see it in the editor, as Room does with `ribbon_trails_refused`. In Room, try `--shot trails.png --at -0.6,1.9 --yaw 0 --pitch -50 --trails`.

### Marked areas on the ground

`effects_view.GroundAreas` shows where and when an attack will land. An area is a disc, a ring, a cone, a line or a burn mark that fills up.

```blood
let config = application.AppConfig { title, shader_dirs, font, shader_files: ["ground_areas"], shader_headers: [effects_view.area_shader_header()] }
let areas = effects_view.GroundAreas.new(app.renderer.gpu, app.shaders, flat_renderer.SCENE_COLOR_FORMAT)?
```

In each frame, after `begin_scene_pass`:

```blood
areas.clear()
let area = effects.GroundArea { shape: .Cone, center, half_size: math.Vec2.new(2.0, 1.2), turn, color: math.Vec3.new(1.0, 0.2, 0.04), opacity: 0.7, fill, slope: ground.slope(at) }
let accepted = areas.add([area], .Cover)
areas.upload()
areas.draw(scene_pass.pass, app.renderer.view, app.renderer.normal_texture())
```

- `half_size` is half the length and half the width. The length runs along +X, and `turn` is in radians around +Y. The tip of a cone and the start of a line are at the low end of the length.
- `fill` goes from 0 to 1. A disc and a burn mark fill from the centre, a ring fills around, and a cone and a line fill from their start.
- `slope` is how far the ground rises for each metre along world X and world Z, as `interfaces.Terrain.slope` gives it. For a normal `n` it is `math.Vec2.new(-n.x / n.y, -n.z / n.y)`.
- An area is one flat piece, and it lies 0.2 percent of the distance to the camera in front of the ground. On uneven ground, place `center` a few centimetres higher.
- Solid things in front hide an area. Set `shows_hidden` of the `GroundAreas` to show each area with `see_through` at half strength through fixed scenery, but not through a character. For a figure made of models, set `ModelInstance.is_character`.
- One frame takes 1024 areas in each blend mode. A larger batch or an invalid area refuses the whole batch. `areas.counts.refused` counts these batches across frames.
- `samples/tactics/run.sh --telegraphs` shows the five shapes on a board, and `samples/hills/run.sh --areas` shows them on a slope.

### Debris boxes

`effects.Debris` holds chips, splinters and other small boxes that a hit throws. They tumble, bounce and slide on the ground and on fixed scenery, come to rest and fade. They never hit each other, a character or a physical body.

```blood
let debris = effects.Debris.new()
let debris_models = effects_view.DebrisModels.new()
let looks = [effects_view.DebrisLook { model: shapes.box, tint: model_renderer.Tint.from_hex(0xb2604f) }]

debris.throw(effects.DebrisThrow { size: math.Vec3.new(0.1, 0.08, 0.07), position, rotation, velocity, seed: 17 })
debris.step(world, app.steps.seconds)
debris_models.update(debris, looks, mut app.renderer.instances, app.steps.fraction)
```

- Call `step` in each fixed step and `update` in each frame. Pass a `world` that answers `interfaces.WorldQueries` for the ground and fixed scenery only, such as `static_world.StaticWorld`. The last argument of `step` picks the layers that stop a piece. Moving bodies can share those layers, so keep them out of this query.
- `seed` gives the first spin. The same throws and seeds before the same steps give the same motion in every run.
- `kind` picks an entry of `looks`: a model with its material, and a tint. The model fills a cube of 1 m around its origin, and `size` stretches it.
- A piece lives for 6 seconds, or for its `lifetime`. It fades in the last 1.5 seconds and casts no shadow then.
- One `Debris` holds 128 pieces. When all places are taken, a new piece takes that of the oldest.
- A piece at rest has `is_resting`. It costs no question to the world and no motion until its end.
- The world must not lose the floor below a piece at rest: the piece would stay where it is.
- `samples/crates/run.sh --debris` throws pieces at a wall, at the floor and through a stack of crates.

### Volumetric fog

The page [Fog](world.md#set-fog-in-light) of the editor stores a complete choice in the level. Rules games use it automatically, including games with `uses_own_light`. A custom frame loop passes `fog: level.light.fog` in `application.Scene` on each draw. This keeps loading, edits and undo on the same path. Omitting the choice leaves the game's volume and mist alone. An explicit choice replaces both, with weather still free to add mist.

Level fog uses the renderer defaults for base height (0 m), anisotropy and history. Its height is the scale height. Low estimates scattered light from the sky and sun, tinted by the level fog colour. For distance d and density ρ it retains a fraction exp(−ρd − (2ρd)²) of the surface light. The first term matches the near-field slope of the volume. The second term suppresses distant silhouettes without tracing a grid. The factor of two is an artistic choice with no source. Weather adds its usual exponential attenuation. Rays into the sky use the scale height to keep the sky overhead clear while the horizon fades.

Medium uses 32-pixel tiles up to 80 × 45 with 48 layers. Scene and High use 16-pixel tiles up to 160 × 90 with 48 layers for uniform fog. Wisps or pooling refine this to 12-pixel tiles up to 192 × 108 with 72 layers. Highest uses 8-pixel tiles up to 256 × 144 with 96 layers. A Highest preset keeps the legacy grid for uniform volumes unless you set **Fog** under **Quality** explicitly. Extreme uses 4-pixel tiles up to 320 × 180 with 128 layers. These are design budgets with no source. Tiles count internal scene pixels. At the Extreme cap, two lighting volumes and the integration volume together use about 169 MiB of RGBA16F storage, including the extra integration slice. A near plane beyond the fog range leaves the grid empty. With zero density and no placed fog the renderer also releases the grid and skips both volume passes.

`RenderSettings.mist_density` is the thin mist of the whole scene. It takes the colour of the sky behind it. Below trees, in a cave or in a deep valley the mist gets less light than that: `mist_color` sets its light then.

`RenderSettings.lamp_glow` lets the air around a lamp shine, as around a torch in a damp vault. 0, the ready value, turns it off, and 1 is a strong glow. The mist dims it with the distance, and what stands in front of the lamp hides it. A lamp with a cone has no glow. Each lamp costs only the pixels around it.

Use `--fog` in `mountains` for low valley mist, or in `forest` for height fog and a thicker layer by the lake. Both samples can combine fog with `--materials` and `--waves`. Add `--trees` in Mountains or `--particles` in Forest.

Set `render_settings.volume_fog = .Some(volumetric_fog.Settings {})` to enable the two profiler passes `fog lighting` and `fog integration`. The light grid follows the camera. Each cell takes the sun through the cascades and cloud shadows, the lamps of its cluster, the sky and any diffuse probe grid. The integrated light and transmittance apply to solids, the sky and translucent materials. A standalone picture uses the centre of each cell. Continuous frames reproject the previous field and restart on camera cuts, changes to fog settings and grid resize.

- `density` is extinction per metre at and below `base_height`. At one `scale_height` above that it falls to about 37%. `distance` must exceed the camera’s near plane.
- `albedo` gives the fraction scattered per color channel, from zero to one. `anisotropy` ranges from −0.95 to 0.95. Positive values brighten the glow when looking towards a light.
- `history` sets the maximum share of the last frame, from zero up to but excluding one. Set it to zero to disable accumulation.
- `app.renderer.volume_fog.set_regions(regions)` replaces up to 64 [placed fog volumes](world.md#place-a-fog-volume). Invalid input returns false and preserves the previous set. Pass an empty list to clear it. Resubmitting the same values keeps history.

For moving fog, use the same fields on `levels.LevelFog` or `volumetric_fog.Settings`. Set `wisps` from 0 to 1 and `wisp_size` in metres (default 6). The renderer bends a world-space noise field and samples it at three scales, fading detail as depth slices grow. Set `pooling` from 0 to 1 and `pool_level` to a world Y elevation (default 1 m). Full pooling increases density smoothly to four times the original over the metre below that elevation. Terrain above the surface stays clear of the increase. This is a horizontal layer with no flow or drainage simulation.

Both strengths default to zero. The grid applies both effects to the combined scattering and extinction before lighting. A placed shape keeps its boundary as the pattern passes through it. Low's distance mist omits these effects.

`weather_view.apply_weather` provides integrated XZ travel from the weather front, plus a local displacement during a gust. Without weather, the application uses the default calm wind at scene clock time, falling back to view time. A custom renderer can supply `RenderSettings.fog_motion` as a `volumetric_fog.Motion` with `travel` in metres. An explicit zero motion holds still in the absence of weather. Direct renderer calls default to still air. Advancing the wind preserves temporal history.

Rules games gather visible fog groups automatically. In a custom loop, submit the visible set before preparing each scene. For each `volumetric_fog.Region`, set `low` and `high` to the resolved group position minus and plus half its scale. Set `turn` to `levels.turn_of(group.rotation)` for rotation about that midpoint. The defaults keep an axis-aligned box. Set `ellipsoid` for the inscribed ellipsoid. Supply extinction as `density`, RGB scattering fractions as `albedo` and inward fade in metres as `feather`.

With no global volume, a nonempty set requests a grid with zero background extinction and the default 120 m range. With global fog, placements share its depth range, lights and phase function. Local density is independent of the height profile. Low keeps only the existing distance mist fallback for global fog.

### Fog in an isometric view

An isometric picture has no perspective, so the distance from the camera says nothing about what is far away. When the level or the game has a fog, this view measures it along the ground from one point. The air is clear up to `start` metres around that point and thickens to its full strength at `end` metres. Density, colour and scale height are those of the volume fog. The other settings of the volume, placed fog volumes and weather mist do nothing here. The fog looks the same on every preset.

```blood
render_settings.volume_fog = .Some(volumetric_fog.Settings { density: 0.05 })
render_settings.ground_fog = flat_renderer.GroundFog { start: 6.0, end: 20.0, focus: .Some(marker) }
```

- Without `focus` the point is the `focus_point` of the scene. Rules games pass the feet of the player, or the middle of the level when it has no player. The clear circle moves with that point in the same frame. Zooming, panning and turning the camera change no fog.
- At and below `base_height` the fog is half as strong again. That part falls to about 37% at one scale height above, so high places stand clearer than low ground.
- For density ρ and a distance d along the ground, a surface keeps the share exp(−ρ · min(max(d − start, 0), end − start) · (1 + h/2)) of its light. h is 1 up to the base height and exp(−(y − base) / scale height) above it. The formula follows [SANG](https://github.com/96Ems/SANG/blob/5d13ed9b1c3b3acdb5fed8f4c5ce674d9e986767/sang/gpu_wgsl_env.blood#L97), with the density per metre that the other fog of the engine has.
- Where nothing stands, the fog lies at the height of the point, so the clear circle goes on behind the end of a floor without an edge. Give the ground below a player as `focus`, not the middle of the body.
- The perspective view ignores `ground_fog` and keeps its volume.

### Reflections

Set `render_settings.reflections = .Some(flat_renderer.Reflections {})` for rays against visible opaque depth. Their hits read the mip levels of this frame’s light. The profiler separates `reflection levels` and `reflections`. A hit fades at the screen boundary, distance limit and roughness limit. The remaining reflection comes from the room containing the receiver, then from the sky. Without a room capture the sky is still available.

A captured room retains its original light. As the beam and ambient sky depart from that lighting, the renderer fades the stale part of the reflection toward the current filtered sky. A fresh capture restores local detail with the exposure meter’s response time during playback. This is an approximation between captures. Only a new set of complete faces can show changed local geometry and its shadows. Screen hits still read this frame directly. External cubes supplied without a capture time keep their normal weight.

Use `--reflections` in Room at Scene, High or Highest. The sample takes its first snapshot after positioning the models and lights. It refreshes after a door settles or the geometry, surface appearance, texture detail, lamps, clock, quality or installed shaders change. Rewriting the same transform and playing the idle pose do not restart a capture. It waits for two matching lighting observations and skips pending harness views, sleep transitions and shader reloads. It leaves the player and the player’s shadow out of the cubes. If the initial capture fails, the error propagates to the caller. A failed refresh keeps the last successful maps and logs a warning. Another observed state change permits a retry. It also refreshes after a light change from the harness command `set_rendering`, which the pages **Sun and sky** and **Fog** of the editor send. A game reads that change with `app.shown_sky`, `app.shown_settings` and `app.rendering_revision`. In a window Room draws at most one face between game frames and filters after the last face. The first face fixes the model poses for the whole set, including the bones and material overrides of an imported character. Replacing or releasing its skin discards the unfinished set. Changing texture detail or turning a rectangular lamp also refreshes the capture. A moving object can change every frame. The next refresh picks up its latest pose, so the reflection follows one refresh behind. A change of lighting or loss of the captured resources discards the unfinished set. `--reflection-burst` draws the whole set in one frame gap, as a single picture does.

Use `--reflection-budget P` in a Room window to trade refresh frequency for game work. The default target is 4 percent, adjustable from 1 to 100. After one face the next submission waits until that share of the regular frames covers the capture work so far. Each side uses the larger of accumulated CPU time and GPU time. Idle frames earn no credit. The target is approximate because a face and the final filter each run as a whole, and the filter publishes as soon as it completes. Lower values take longer to follow movement but preserve all six faces, their resolution and their filtering. Room normally shades reflections on the visible mesh of the brass vase. A depth test keeps the existing light on the background and on objects that cover the vase. The default uses local probes and the sky, with no screen rays or screen mip generation. Faces reuse the current sky and bounced light, keeping independent sun shadows at the Low preset’s shadow resolution. For screen-space hits, `--reflection-steps N` adds 1 to 128 steps per ray within the rectangle. Zero skips tracing. Use `--reflection-full` for the full window and independently lit captures. This selects 48 steps unless overridden.

When the harness reads Room values, `reflection_refreshes` counts successful captures starting with the initial set. `reflection_faces` gives the number of faces in a full set. `reflection_last_ns` sums CPU time in the submission calls for the latest spread attempt. For a burst it includes waiting for the GPU. Check `reflection_failed` before using a duration. The displayed value follows the attempt by one frame. `reflection_steps` counts the submissions, `reflection_step_max_ns` measures the longest submission call and `reflection_interval_max_ns` covers the longest frame interval during a refresh. `reflection_deferred_frames` counts game frames that continued while a submission was pending. `reflection_restarts` counts discarded sets. Compare `reflection_models`, `reflection_running_models` and `reflection_installed_models` at `reflection_frame` to follow the observed, captured and displayed revisions. `tools/reflection_refresh.py OUT` measures both ways in a window and writes `result.txt` into the folder. Only a person starts it. On macOS with `cjpeg` installed, set `REFLECTION_PICTURES=1` to repeat the changes for pictures after measurement. Append `--material` to the command for a separate run that disables screen tracing, switches the table to blue and back with B, then moves it with L. Look in `OUT/material` for the brass vase pictures and `counters.json`. Use `--cost` instead to compare the default with a lower refresh budget and 48 screen steps. `reflection_pixels` gives the number of pixels in the resolve rectangle. Compare `reflection_last_ns` and `reflection_gpu_ns` against `reflection_game_cpu_ns` and `reflection_game_gpu_ns` during the same refresh. The GPU counter uses completed window frames and stays zero without GPU timestamps. `reflection_budget_frames` counts the gaps left for regular game work.

With the harness attached, `reflection_profile` describes the most recent successful attempt and clears on failure. Each entry in `faces` identifies the room and cube face, both numbered from zero. `encode_ns` measures CPU time from camera setup through submission. `gpu_ns` covers that face's GPU work including the copy and, on face five, mip generation. `filter_gpu_ns` covers the final shared filtering pass. A missing time means no usable timestamp. CPU and GPU work can overlap.

Each face has its own visibility submission `serial`. Only compare a valid `visibility` record with that serial. `direct_views` holds up to 192 lists. `direct_views_omitted` counts additional lists. These captures are separate from the displayed frame. Never count their submissions as presentations.

In a custom scene call `renderer.capture_room_probes(rooms, sky)?` between frames. Each `environment_light.RoomBox` has world-space corners `low` and `high`, a capture `eye` strictly inside and a `blend` distance in metres. The helper renders six 128-pixel-square faces per room. All faces use the same dynamic lamps. The next game frame keeps any pending lamps. The first face finishes before the remaining faces use the two-frame queue. Filtering and publication finish before the call returns, so a refresh can stall the caller. To spread the work, make a `flat_renderer.RoomCaptureRun` with `RoomCaptureRun.new(rooms)?` and call `renderer.step_room_capture(mut run, sky)?` once between two frames until it returns true. A call polls the previous submission and may draw a face, submit the filter or publish the finished set. The optional last argument `budget_ns` is a cumulative allowance from the start of the run. Without it each free gap can submit work. Set `renderer.reflection_receiver` to an opaque instance handle to restrict the resolve to its visible triangles. The projected box limits the draw and gives an upper bound on shaded pixels. An invisible or offscreen receiver skips the pass. Leave the handle empty for full-screen reflections. Pass true as the third argument to `RoomCaptureRun.new` only when each step follows a normal frame with the same sky and bounce field. Each face renews shadows and resets view history while preserving the game camera’s exposure. Keep lighting, sky and settings fixed and retain the models and their images. Call `run.free()` on success, failure or cancellation. Early cancellation can wait for outstanding work. Keep at most two other renderer submissions in flight. With the harness, call `app.defer_looks(run.busy())` before the next frame and skip capture while `runner.has_pending_look()` or `app.look_waiting()` is true. The helper copies model poses on the first face and excludes custom draws in open passes. The game decides when a changed scene needs a new snapshot.

A game with existing maps can call `renderer.set_room_probes(frame, probes)?` before preparing the frame. Supply up to eight `environment_light.RoomProbe` values, each with a box and a linear RGBA16F cube with a full mip chain. The engine filters all levels once. An empty list releases the room maps.

- `distance` sets the maximum ray length in metres. Zero keeps only local and sky probes.
- `steps` bounds screen samples from 1 to 128, plus five refinements at a crossing. `thickness` must be positive and rejects hits too far behind the opaque surface.
- `max_roughness` sets the upper limit for screen rays, above zero and at most one. Rough surfaces can still use the filtered cube.

### Horizon glow

One coloured band just above the horizon gives metal, glass and wet ground a neon glow from one side. Only reflections and the light on real materials get it. The sky behind the scene stays as it is, and a surface without a real material does not change.

```blood
render_settings.horizon_band = .Some(flat_renderer.HorizonBand {
    color: math.Vec3.new(1.0, 0.1, 0.6), direction: flat_renderer.HorizonBand.toward(90.0), strength: 2.0, sharpness: 6.0
})
```

- `color` is linear, and `strength` is the brightness. Both can change while the game runs. The light follows over five frames.
- `direction` is any way on the map, x to the east and y to the south. `HorizonBand.toward` takes degrees from north over east.
- A higher `sharpness` makes the band narrower from left to right. A rougher metal shows it wider and dimmer, and a matt surface that faces it takes a faint tint.
- `.None` turns it off.

A negative colour, strength or sharpness, or a band without a direction, is refused. The last valid band stays, and `app.renderer.surroundings_refusal()` says why. `HorizonBand.problem` asks the same before.

In the editor, turn on **Glow** under **Horizon glow** on the page **Sun and sky** and move **Direction** to see the glow walk over the metal. **Keep in level** stores it with the other light choices as `light.horizon_band`. A rules game uses it at once. A custom game passes its settings through `application.with_surroundings(settings, level.light)`. The harness takes the same record as `horizon_band` of `set_rendering`.

The formula comes from [SANG](https://github.com/96Ems/SANG/blob/5d13ed9b1c3b3acdb5fed8f4c5ce674d9e986767/sang/gpu_wgsl_env.blood#L61). SANG widens the band for each roughness with numbers of its own. Here the filter that already blurs the sky for each roughness does it.

### Night city in reflections

A generated skyline with lit windows stands around the horizon in reflections and in the light on real materials, so metal, glass and wet streets reflect a city that nobody has to build. The sky behind the scene never shows it, and a surface without a real material does not change.

```blood
let city = flat_renderer.City { seed: 7, windows: 1.0 }
let refusal = city.cards.add(flat_renderer.LightCard { direction: math.Vec3.new(0.4, 0.5, -1.0), half_width: 0.3, half_height: 0.08, color: math.Vec3.new(4.0, 0.6, 2.4) })
render_settings.city = .Some(city)
```

- `skyline` is the height of the tallest blocks in radians, 0.18 as the ready value. 0 gives an open horizon.
- `windows` is the brightness of a lit window. `window_color` is the common colour and `rare_window_color` the other one, both linear.
- `seed` picks the city. The same seed gives the same city, byte for byte.
- `cards.add` adds a light card: a glowing rectangle with a direction, half a width and half a height in radians, and a linear colour. It returns the reason when it refuses a card. A city holds up to 24, and card 25 is refused.
- `reflection_height` matters in an isometric view alone. There all rays are parallel, so a flat floor would mirror one point. The reflections lie on a ceiling at this height, 14 m as the ready value, and slide over the floor as it moves. A lower ceiling makes them slide faster. The place repeats after 80 m.
- `.None` turns the city off.

Polished metal shows single windows. The filter that blurs the sky for each roughness blurs the city too, so rough metal and matt surfaces take a soft glow. The engine draws the city again only when its description or the colours of the sky change. Clouds, wind and the camera leave it alone. `app.renderer.surroundings_status().city_count` counts how often. A wrong city is refused as a wrong [glow](#horizon-glow) is.

In the editor, turn on **City** under **Night city** on the page **Sun and sky** and move **Seed** to see another skyline in the running game. **Keep in level** stores it as `light.city`, and the harness takes the same record as `city` of `set_rendering`. There the skyline is in degrees.

A level can hold the light cards itself, see [Light cards in a level](world.md#light-cards-in-a-level).

The skyline, the windows and the cards follow [SANG](https://github.com/96Ems/SANG/blob/5d13ed9b1c3b3acdb5fed8f4c5ce674d9e986767/sang/gpu_wgsl_env.blood#L492).

### GPU particles

The `forest` sample accepts `--particles` for windblown pollen. Combine it with `--waves` to share the opaque depth copy.

For bursts of lit billboards, include `gpu_particles` and `effects_view.gpu_particle_header()` in the app’s shader files and headers. Make one pool per scene with `effects_view.GpuParticles.new(app.renderer.gpu, app.shaders, 4096)?`. The capacity must be a power of two between 256 and 16384.

```blood
let burst = effects.GpuBurst {
    origin: position, velocity: math.Vec3.new(0.0, 2.0, 0.0)
    velocity_jitter: math.Vec3.new(1.0, 1.0, 1.0)
    acceleration: math.Vec3.new(0.0, -9.81, 0.0), bounce: 0.3
    curves: effects.ParticleCurves { opacity: effects.LifeCurve { end: 0.0 } }
}
let accepted = particles.emit(burst, 64)
app.renderer.simulate_particles(mut particles, context.dt)
let scene_pass = app.begin_scene_pass(context.frame, scene)
app.draw_particles(scene_pass)
```

Emit as many bursts as needed, then call `simulate_particles` once before preparing shadows or surfaces. Keep the pool alive until the frame is submitted. Draw once in the open scene pass, after water if it should show through the particles. The simulation and sort have separate profiler rows. A custom frame calls `renderer.draw_particles(pass, prepared)`. The shortcut `renderer.draw` draws the scheduled pool automatically.

- The GPU simulates position, velocity and lifetime. A circular pool replaces the oldest slots first. The return value of `emit` counts the births accepted this frame. Invalid inputs accept none.
- `spread` is the half-width of a birth box. `velocity_jitter` is the range on either side of the base velocity per axis. The three life curves multiply radius, opacity and glow. Color is linear.
- A negative `bounce` disables collision. Values from zero to one set restitution against this frame’s visible opaque surface. A single depth layer cannot see off-screen obstacles, hidden walls or other particles.
- `soft_distance` fades the billboard where it meets an opaque surface. Particles share the depth copy with refractive water. Without water they need no extra color copy.
- The GPU orders all visible particles in the pool from back to front, then draws them indirectly. They take light from the sun, clustered lamps, the environment and any active diffuse probe grid. Other transparent draws retain their position in the scene pass.
- Call `particles.clear()` to reset the pool on its next update and `particles.free()` on level replacement. The CPU particle renderer remains available for streaks, rings and trails.
- `turbulence` is the speed in metres per second of a curl-noise air flow, and `eddy_size` the size of one swirl in metres. `particles.set_wind(wind)` sets the air velocity for the whole pool. A mote follows the air only through its `drag`.
- A burst with `turbulence` 0 in a pool without wind moves as before.
- Set `ribbon` on a burst for tapered, glowing strips that follow the velocity. `particles.restart(seed)` clears the pool and restarts its random sequence.

### Light patterns for a character or a place

`effects` has ready patterns of [sprites](#procedural-sprites) for wings, a crown, sparks around a head or a light that runs along a line. A pattern keeps no state. The same seconds, seed and settings give the same sprites on every run.

```blood
let budget = effects.SpriteBudget { left: 256 }
let head = character_skeleton.site_at(visible_pose, crown).p
let orbit = effects.Orbit { count: 12, radius: 0.3, speed: 1.6, sprite_radius: 0.05, look: effects.AuraLook { shape: .Halo, color: math.Vec3.new(1.0, 2.5, 6.0) } }
let sprites: Vec<effects.Sprite> = []
let got = orbit.emit(head, seconds, mut budget, mut sprites)
let accepted = particles.sprites.add(app.renderer.view, sprites, .Add)
```

| Pattern | What it shows |
|---|---|
| `PathPulse` | A light that runs along a list of points, brighter at its head than at its tail |
| `Orbit` | Sprites on a level circle around a point |
| `FallingShards` | Shards that break off a point, drift to the side, fall faster and fade out, again and again |
| `RayFan` | Thin rays from one point between two angles, which beat gently |

- Make one `SpriteBudget` for each frame and give it to all patterns. Each sprite, ring or line costs one. The first caller is served first. `emit` returns how many the pattern got, including zero when the budget is empty.
- An orbit that gets fewer sprites spreads them over the whole circle, and a fan spreads its rays over the whole angle.
- For a point on a character, `character_skeleton` is the character’s `armature.Skeleton` and `crown` is `character_skeleton.site("crown")?`. Take the point from the pose that this frame draws, and the pattern follows the character.
- Two seeds start at different places of the same movement.
- Upload and draw as for sprites, with `app.renderer.soft_depth()`. The renderer refuses the whole batch if one sprite is invalid, for example one with a radius of 0.
- `effects.ground_ring` and `effects.ground_line` each return an `effects.GroundArea`. Call `area.emit(mut budget, mut areas)` to draw from the same budget, then submit the areas to `effects_view.GroundAreas`. Its own batch limit still applies.
- `samples/animation` shows all of them on the person with `--aura orbit,fan,pulse,shards,ring,line`. With `--aura ring,line,orbit --aura-budget 1`, only the ring gets a place. The sample publishes the requested and granted counts for every part as `aura_sprites`. Fixed picture views pull back to show the wing tips and the ground line. Use `--aura-budget 0` for the same framing with no effects.

### Fire

`fire_view` draws a flame from its diameter and height in metres. `samples/flooded_ruin` uses it for its torches.

```blood
// Add these entries to the app's shader lists alongside those for water.
shader_files: ["gpu_particles", "fire_view"]
shader_headers: [effects_view.gpu_particle_header(), fire_view.shader_header()]

// Once, with the particle pool.
let fires = fire_view.Fires.new(app.renderer.gpu, app.shaders)?

// Each frame, after setting the view. Keep the flames in the same order.
let seconds = app.renderer.view.time
fires.begin(wind, seconds)
let index = fires.add(fire_view.Flame { base, diameter, height, seed }, style)
let state = fires.light(index)
lamp.position = lamp_base.add(state.offset)
lamp.color = lamp_color.scale(state.factor)
app.renderer.lights.add_dynamic(lamp)
fires.emit(mut particles, dt)
app.renderer.simulate_particles(mut particles, dt)
lake_waves.update(frame, mut app.renderer, wave_wind)
lake.request_mirror(mut app.renderer)
fires.request(mut app.renderer)
let surfaces = app.begin_surface_pass(frame, scene)
let scene_pass = app.light_surfaces(frame, move surfaces)
fires.draw_shimmer(scene_pass.pass, app.renderer)
lake.draw_waves(lake_waves, scene_pass.pass, app.renderer, wave_wind, 0.0)
fires.draw_flames(scene_pass.pass, app.renderer)
app.draw_particles(scene_pass)
```

- Diameter and height in still air give the heat release rate in kilowatts through Heskestad’s flame height equation.
- McCaffrey’s gas speeds give the rise speed and drag. The lifetime is the time a mote takes to rise the height of the flame.
- The puff rate is 1.5 / √D in hertz for diameter D in metres (Cetegen and Ahmed).
- The tilt is `wind / rise speed`, the sideways travel per metre of rise.
- `Fires.light` gives the strength factor and position offset for the game’s lamp.
- Call `draw_shimmer` first in the scene pass. Its opaque image hides transparent objects behind the column.
- `GpuBurst.shape` defaults to `.Round`. Fire uses `.Ribbon` for tapered, luminous wisps and `.Smoke` for clouds lit by the sky. Both use the same motion and depth tests as round motes.
- `draw_flames` integrates light through the moving gas up to the first opaque surface. Call it before drawing the GPU pool so smoke, glowing wisps and sparks can pass over the flame.
- The lake mirror and room probes show no flame volumes or motes.
- `Flame.intensity` scales the flame, smoke, embers and shimmer together. A game can use `fire.Fires.intensity` for this value.
- Run `samples/flooded_ruin` with `--measure --fire` to save the pictures that `tools/fire_pictures.py` checks.

## Models from Blender or from a model pack

1. In Blender, export the model as glTF Binary (`.glb`) with normals and texture coordinates, with images and without compression. For a model pack, keep the files that a `.gltf` refers to inside its folder.
   To look at the file and its clips before you import it, press ⌘K in the editor, choose **Viewer** and then **Choose…**, see [the editor](../harness.md#the-editor).
2. Put it into a folder with your model sources, for example `models/crate.glb`. The file name is the name of the model.
3. Run `engine/tools/models.sh models assets/models`. It writes `assets/models/crate.body`, and the textures as `.dds` files into `assets/models/textures`. Install `basisu` with `brew install basis_universal`. To keep only mip levels that fit in 1024 by 1024 pixels, run `engine/tools/models.sh --max-texture-size 1024 models assets/models`. This applies to glTF imports.
4. Load it like each other model: `app.load_models("start", "assets/models", ["crate"])`.

The model file takes over these parts of the glTF file:

| In the file | In the model |
|---|---|
| Triangles with their normals, one or more meshes with their places in the scene | The surface, in up to 12 levels of detail. One unit is one metre, and y is up. Without normals each triangle is flat |
| Normals and tangents | One tangent frame per vertex. With UVs, the importer keeps usable tangents or generates them using [a variant of MikkTSpace](../../tools/tangents.py). Without UVs it stores a fallback tangent |
| Base colour, metal and roughness, normal map with its scale, occlusion with its strength, emission, each with its factor and its texture, PNG or JPEG | `Model.materials` |
| `alphaMode` with its cutoff, `doubleSided` | `Material.alpha_mode`, `alpha_cutoff` and `is_double_sided` |
| `KHR_materials_emissive_strength`, `KHR_materials_transmission`, `KHR_materials_ior`, `KHR_materials_specular`, `KHR_materials_volume` and `KHR_materials_diffuse_transmission` | Emission, transmission, index of refraction, specular strength and colour, thickness, attenuation and diffuse transmission |
| `KHR_texture_transform`, texture coordinates and wrapping | Each material can use up to two UV sets and two distinct pairs of `wrapS` and `wrapT` across all its maps. The importer rejects a third set or pair |
| The names of the top nodes | The parts, 128 at most |

- `flat_renderer` draws the materials after "Physically Based Rendering in Filament". A cut out surface is cut out in its shadow and its outline too. With diffuse probes enabled, the emission factor on an opaque model can also light nearby surfaces through one or two bounces. The probe trace ignores the emission texture.
- Metal and smooth materials mirror the sky with its clouds and the ground, and all materials get their light from there. How much of the sky a place sees dims it. With reflections enabled, smooth surfaces can also reflect visible opaque geometry. A local room capture can fill gaps where a screen ray misses.
- A blended material and glass throw no shadow. Glass gives what is behind it its colour, and rough glass blurs it. Behind a rough glass no other glass shows in what it blurs.
- The editor draws thumbnails of imported materials in the same lit scene as prefab previews. The standalone `model_picture` API draws only the base colour and skips cutouts.
- The importer names the material and map when a required UV set is missing or a sampler is invalid. The renderer uses linear magnification and trilinear minification. If a file requests another valid filter, the importer reports the substitution.
- For a skinned mesh the rig and clips go into a separate [character file](start.md#play-a-character-from-another-program). Omitted vertex colours and unsupported material extensions appear in the conversion log. A cutout or blended texture with no transparency produces a warning.
- glTF says that a material without a word about metal is metal. A model pack that forgets it looks dark.
- [The model file](../model_format.md) says what each number means.
- `ModelInstance.tint` multiplies the texture. `model_renderer.Tint.from_hex(0xff8000)` takes red, green and blue as on the web, and `Tint.new` takes them from 0 to 1. `opacity` works as for each other model.
- Models with the same picture share one texture file, and a group loads it once. The files are compressed for the graphics card, with mip levels that keep the leaves of a tree dense and a rough surface dull in the distance.
- A game that loads on another task calls `model_renderer.load_model`, then `model_renderer.load_material_textures`, and gives both to `app.renderer.load_models`.

### A GLB in a running game

A game can open a `.glb` by its path while it runs. It needs no converted file and no other program.

```blood
let file = glb.File.open("mods/crate.glb")?
let glb.StillModel { mesh, textures } = file.load_model()?
let handles = app.renderer.load_models("crate from disk", [move mesh], textures, true)?
```

| Call | What it gives |
|---|---|
| `glb.File.open(path)`, `glb.File.decode(name, bytes)` | The file, read and checked. The error is one sentence with its name and what is wrong |
| `file.contents()` | The parts, materials, pictures and clips with their lengths, and the count of triangles and bones. It decodes no picture |
| `file.has_skeleton()` | Whether `load_character` is the right call |
| `file.load_model()` | A `glb.StillModel`: `mesh` and `textures` for `load_models` |
| `file.load_character()` | A `glb.SkinnedModel`: `skin` and `textures`. Give both to `renderer.character_draws.import_pictured_skin`. Play the clips by name as in [the runtime format and calls](../model_format.md#imported-characters) |

- The numbers are those of `tools/models.sh`: places, normals, tangents, materials, bones, the clips at 60 poses each second and the step keys. Without normals a still model is flat, and a character gets the mean of the triangles at each point.
- PNG and JPEG pictures become textures with mip levels in the plain formats of the graphics card. They need about four times the memory of the compressed textures of the import. A still model has one level of detail. For a model that a game always has, use the import.
- The reader refuses what it cannot show whole: a second file with data (outside data), sparse accessors (outside of the deltas of a shape, which Blender always writes like this), any required extension, curved animation keys (CUBICSPLINE), and lines or strips. A file that is cut off or damaged is an error too. Until the call returns nothing is on the graphics card, so no half model shows.
- `load_model` and `load_character` do their work before they return. Call them where the game may wait a moment, or on another task, and give the result to the renderer.
- A character shows the pictures of its materials: base colour with cut out parts, metal and roughness, normal, occlusion, emission and the specular maps. The base colour, glow, metal and roughness of [a copy](../model_format.md#imported-characters) multiply them, so an override by name recolours a material and keeps its pictures. A blended material is drawn as an opaque one, and the shadow of a cut out part is that of the whole triangle.
- A converted `.character` holds no pictures. Its import puts them on the still model beside it.

The room shows it. `samples/room/run.sh --model FILE` opens a file at the start. With the harness the game has these commands:

| Command | Arguments | What it does |
|---|---|---|
| `glb_contents` | `path` | Lists the parts, materials, pictures and clips |
| `open_model` | `path`, and optionally `position`, `turn`, `clip`, `seconds` | Shows a `.glb`, or a converted `.body` or `.character` to compare. `seconds` holds the clip at a moment |
| `play_clip` | `clip`, and optionally `seconds` | Plays a clip of the open character by its name |
| `set_material` | `name`, `base_color`, `emission`, `metallic`, `roughness` | Sets the four values on the open character and returns the count of matching parts in `changed`. Both colours are linear RGB triples. Reopening the model restores its original materials |
| `close_model` | | Takes the model out of the scene |

After an error the scene stays as it was, the answer has the sentence, and the log and the lower edge of the picture show it.

### Smooth surfaces from coarse models

A coarse `.forma`, `.glb` or `.gltf` becomes a smooth model when `NAME.subdivision.json` lies beside it, for example `{"levels": 2, "crease_angle": 35, "crease": 10}`. Build it with `tools/models.sh`. In the editor, right-click `NAME.glb` under **Models** in the list of files, choose **File details** and then **Smooth surface…**.

Each level makes about four times the triangles. The model then gets its levels of detail as each other model does, so a distant one draws few triangles. A crease of 10 stays sharp. A smaller number rounds the edge, and 0 smooths it. The vertex attribute `_CREASE` marks single edges. [The model file](../model_format.md#subdivision-surfaces) names each number and each limit. For Forma, edges above the chosen angle get the specified sharpness. By default the limit is 35 degrees and the sharpness is 10.

For a human, dog or snake, put the same settings beside `assets/bodies/NAME.mesh` and run `assets/bodies/source/make.sh WORK NAME`. The last step needs uv. To keep the original mesh, put the settings beside a separate output and run `uv run --script assets/bodies/source/refine.py SOURCE.mesh OUTPUT.mesh`. Always start with the original mesh. Each triangle becomes six triangles in the first round. Each later round multiplies the count by four.

Clothes use the Forma path. For example, put `knit_cap.subdivision.json` beside `assets/clothes/knit_cap.forma` and run `tools/models.sh assets/clothes assets/clothes knit_cap`. The engine binds the finished garment to the selected body. The body and each garment can use different settings.

### From glTF to a packaged material

The imported model stores its own surfaces in [BOD3](../model_format.md#materials). A level places a kind from `kinds.json`. The kind may point to a [shared material](../../modules/scenes/levels/materials.blood) which replaces the embedded surfaces. The sphere on the page of the material and the game both apply that file to a mesh before drawing. The sphere uses its own UVs and fixed sky.

| glTF input | Shared file fields | Stored data and renderer behavior |
|---|---|---|
| Base colour factor and texture | `color`, `opacity`, `base_color_map` | Linear factor times sRGB BC7 colour. Masked and blended maps retain alpha. Shared colours use sRGB hex |
| Metal and roughness | `metallic`, `roughness`, `metallic_roughness_map` | Linear BC7 blue and green respectively. Roughness can be baked into the mip chain with normal variance. A shared file with a normal map and no `metallic_roughness_map` gets that variance [from the normal map](../model_format.md#textures) |
| Tangent-space normal | `normal_scale`, `normal_map` | Linear BC5 red and green. The shader reconstructs Z and scales X and Y |
| Occlusion | `occlusion_strength`, `occlusion_map` | Linear red in BC4 or the matching packed BC7 surface map |
| Emission and emissive strength | `emission`, `emission_strength`, `emission_map` | The linear factor includes the strength. The texture uses sRGB BC7 |
| None | `glow_mode`, `glow_phase` | [How the emission moves](#a-material-that-glows-by-itself): `steady`, `breathe`, `flow` or `overdrive`, and a shift in radians |
| Alpha and face visibility | `alpha_mode`, `alpha_cutoff`, `double_sided` | Opaque, mask or blend. A positive transmission switches to the glass pass |
| Transmission | `transmission`, `transmission_map` | Factor times linear BC4 red. Default zero |
| Index of refraction and specular factors | `ior`, `specular`, `specular_color` | Defaults 1.5, 1 and white. Shared colours use sRGB hex |
| `specularTexture`, `specularColorTexture` | `specular_map`, `specular_color_map` | Source alpha becomes linear BC4 red. The colour map uses sRGB BC7 |
| `thicknessFactor`, `thicknessTexture` | `thickness`, `thickness_map` | Thickness in metres times a linear BC4 red map extracted from source green. Zero keeps glass thin |
| `attenuationDistance`, `attenuationColor` | `attenuation_distance`, `attenuation_color` | The distance in metres at which white light reaches the attenuation colour. Omit the distance in glTF or use zero in a shared material to disable absorption |

Imported maps resolve beside the model under `textures/`. Shared maps resolve from the project root. Keep the model and its textures together under `assets/` and the shared file under `materials/` for [automatic packaging](start.md#package-a-game-from-the-editor). A shared material reads the first UV set with repeat wrapping. Its map paths do not carry the source sampler or separate transforms.

### Light through skin and wax

A model material with `KHR_materials_volume` (`thicknessFactor` above zero) and `KHR_materials_diffuse_transmission` (`diffuseTransmissionFactor` above zero) lets the sun and the lamps shine through its body. The share that arrives after a path of `x` metres is `attenuationColor ^ (x / attenuationDistance)`. The shadow map of the light gives the path. Where no shadow map holds the body, the path is the thickness times the mean scale of the instance. The light is multiplied by the base colour, by one minus the metal factor and by the transmission factor. It ignores the normal map, the metal map and the colours of the vertices. With a thickness of zero the material stays a thin leaf and takes sunlight alone.

The skin of a person takes the same light with the measured coefficients of skin (Jensen and others 2001, "Skin1"). A person has no thickness of its own, so only a light with a shadow map shines through, and only where the map is fine enough for the part. An ear lights up near the camera first.

The light from behind is added to the reflected light, which keeps its full strength. Blended materials and glass take no such light. The sky, bounced light and reflections do not shine through a body.

`RenderSettings.subsurface` scales this light from 0 to 1. `app.renderer.subsurface = false` and `HEMOGLOBINE_SUBSURFACE=0` in the environment turn it off.

### Preparing a model for a shared material

Export UVs on every mesh primitive, even if you plan to add the textures later. When the model has no maps, the importer keeps `TEXCOORD_0` if every primitive supplies it. If only some have UVs, the importer reports the incomplete set and omits it. On a model with both textured and untextured parts, a part without UVs gets zeroes and samples a single point of any replacement texture.

A [shared material](start.md#add-a-model-or-change-its-material) covers the whole model and uses the first stored UV set on each surface. The importer applies the first map’s texture transform to that set. If the original material has no normal map, the importer prepares tangents for the first set. Otherwise it keeps the tangent frame for the original normal map. If that map uses a different UV set or orientation, align it with the first set in the source model before assigning a shared normal map.

To update an older `.body`, reimport the source `.glb` or `.gltf` with `tools/models.sh` or the editor’s **Import…** command. Changing the material alone cannot recover missing UVs or rebuild the tangents.

## Pixels

| Space | What it is | Who uses it |
|---|---|---|
| Window pixels | Real pixels of the window. A Retina screen has two for each point | `Input.mouse_x`, `Input.mouse_y`, `Window.w`, `Window.h` |
| Points | The same size on each screen | `Input.mouse_delta_x`, `Input.mouse_delta_y`, `AppConfig.width`, `AppConfig.height` |
| Render pixels | Window pixels times `View.render_scale` | `View.w`, `View.h`, `View.world_to_screen`, `View.screen_to_ray` |
| Canvas units | Window pixels divided by `Canvas.scale` | `Canvas.w`, `Canvas.h`, all of `game_ui` and the screens |

To drag a thing with the mouse in window pixels, multiply the movement by `Canvas.window_scale`. To pick with the mouse, multiply its position by `View.render_scale`.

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

## Compile the engine shaders offline

Run `tools/pack_shaders.sh` at the root of the engine. It builds the shader packer, reads the same headers as the renderer, and writes both Metal and SPIR-V to a new folder under `out/`. Give the script a new directory name to choose where the files go. It does not open a GPU or start a sample.

The `compiled_shaders` folder holds the generated entries and linked `.metallib` binaries. The `libraries` folder keeps the exact Metal inputs, including layout checks. Each linked filename binds that input to a digest of the binary. Profile builds verify both digests and load the matching library directly. The script also validates each SPIR-V file. For a Mac game with extra Slang files, [declare the sources and headers in the project](start.md#prepare-a-reusable-engine-shader-pack). When a module adds a library, include it in `tools/shader_pack/main.blood` as well.

### Developer shader cache on Mac

Compilers share `~/Library/Caches/hemoglobine/shaders/managed-v1`. The limits are 4,096 files including the lock, 256 MiB of file contents and 512 KiB per entry. Each writer reserves space under the same lock, removes the oldest generated files when necessary and publishes its completed file by renaming it. A later writer can recover interrupted `.part` files. Reads check the payload digest. A damaged entry requires another copy or a working compiler. Cache write errors leave the compiled shader usable for the current invocation.

Run `python3 -I tools/shader_cache.py` with compilers and games closed for a read-only inventory by filename. It reports managed files, the older flat cache and unrelated regular files separately. The Mac compiler can still read the flat cache. Automatic eviction only removes single-link files in `managed-v1` with a matching engine name checksum. To preview manual cleanup of old flat outputs, pass `--keep out/PACK/compiled_shaders` for each current pack. Only an explicit `--apply` removes eligible flat outputs. The tool leaves the managed folder and supplied packs alone.

## Sun, air, stars and moon

Forest, Mountains and new rules games get a physical sky automatically. `skylight.Sky.from_day(day)` uses the sun, moon, stars and haze for that day. It starts with 0.25 cloud cover, the clear weather setting in Forest. `weather_view.sky_in(day, conditions)` takes the weather's cover instead, including zero.

On **Sun and sky**, set **Style** to **Physical** or **Painted**. **Cover** under **Clouds** sets the cover for either style. In a rules game, choose **Keep in level** and save. The style and sliders share one undo step. **Use game values** in the head of the page clears the overrides. A level can set `"sky_style": "Painted"` or `"sky_style": "Physical"` in `light`. Omitting it leaves the default in control.

For a custom atmosphere pass `.Some(air)` as the air argument. The atmosphere uses kilometers internally. Give `Air.height_above_sea` in meters and set `Air.haze` to 1 for a clear day or 0 for clean air. For the keyframe colors and flat clouds use `skylight.Sky.painted(day, cover)`. Passing `.None` for air also selects the painted sky.

`App.new` looks for the [star catalogue and moon texture](../../assets/sky/SOURCES.md) in `assets/sky`, then beside the engine shader directory during development. `AppConfig.night_sky_folder` takes precedence. A custom package without these files still gets moonlight but lacks the disc and stars. To replace both at runtime, call `app.renderer.load_night_sky(folder)?`.

The date, hour and latitude come from `time_of_day.Day`. The year defaults to 2026. The time is local solar time at the prime meridian. The existing calendar still has 365 days.

### Day cycle in a level

Start a rules game and open **Sun and sky**. Write the **Date** as `2026-06-21`, press Enter and set **Latitude**. Positive latitudes are north. A date that does not exist is refused. Set **Hour** and the number of simulation minutes in **Day length**. Drag the length to zero for **Fixed**. Physical **Haze** multiplies airborne particles independently of fog. Zero gives clean air, 1 a clear day and 4 the maximum. Painted keeps the date and clock and ignores haze.

Drag **Scrub** to check a time without changing the start or advancing play. Both endpoints show midnight. **Return to game clock** follows elapsed play again. Choose **Keep in level**, then save. Only the authored settings enter the file, even if you keep them while scrubbing.

For example, this `light` entry starts at 06:30 and reaches 12:30 after five minutes of play.

```json
{"light":{"year":2028,"month":2,"day":29,"latitude":47,"hour":6.5,"day_minutes":20,"haze":1}}
```

Each turn repeats the chosen date. Pausing stops the clock and loading a round restores its elapsed seconds. With no choices the rules game starts on June 12, 2026 at 47° north, using its configured start and speed (normally 09:00 and 20 minutes per day). An older level with an hour and no length stays fixed. A length alone uses the game's start. Games that set `uses_own_light` keep their own day. A custom sky with a date but no round clock can preview an hour without a length control.

### Smooth sunrise and sunset

Try a three-minute day on **Sun and sky**. **Light** under **Sky** names the light casting shadows. At sunset the shadow direction begins to turn toward the moon. It finishes when the sun reaches 5° below the horizon. Sunrise runs the same path in reverse. Scrub in either direction to see the transition. The percentage measures progress along the arc. **Night** or **no light** means neither disc supplies a beam. The sky still lights the scene.

The renderer uses one set of directional shadows. It moves the beam through the upper hemisphere as the sun fades. The eye adapts across the width of each disc as it crosses the horizon. The physical discs keep their separate directions, and changing **Sun** under **Exposure** leaves moonlight alone. Painted keeps its own night direction. Repeating level days fix the orbital positions and phase at the date’s noon and turn the sky once in 24 hours so midnight joins smoothly. For a calendar that advances through dates, leave `Day.repeats` false.

All shadow cascades follow each change of direction together. A change in daylight finishes the sky filter and updates the enabled diffuse probe field in the current frame. This costs more work per moving frame. Under steady light the renderer can reuse the maps and spread wind or camera updates over several frames.

### Clouds

Use `Sky.with_clouds(cover)` to replace the cover from 0 to 1. A higher `RenderSettings.cloud_cover` raises it. Set both to zero for a clear view. `Air.cloud_wind` gives the velocity along x and z in meters per second.

### Cloud types and cloud map

Open **Sun and sky** while the game runs. Use a physical sky. Under **Quality**, set **Clouds** to Medium or higher for spatial coverage and ground shadows. Under **Clouds**, choose **Fair** for scattered small clouds, **Broken** for larger banks with gaps, **Overcast** for a low blanket or **Storm** for tall, dense clouds. Each choice sets an initial **Cover**. Moving that slider keeps the type. A running weather front controls the amount while active. The type alone starts no rain.

To place a bank, set **Map** to **Painted** and **Brush** to **Paint**, choose a **Radius** and drag across the map. Release to see the result. The first stroke replaces the automatic distribution with the painted area. With no prior type it uses Broken. Lighter cells have more cloud. **Erase** cuts holes, **Clear map** removes all lower clouds and **Automatic** restores the procedural distribution for the selected type. Switching type keeps the mask. High streaks have a separate control, **High**.

The map spans 8192 meters and repeats from the world origin at its center. North is up, east increases X and south increases Z. Wind moves detail through each bank. The renderer looks up the same coverage and height profile along camera and light rays. At noon with an overhead sun, shade falls under the bank. As the sun drops, shadows extend away from it. The local shadow map fades to average shade at its perimeter. Low and Painted keep their flat clouds and use only the amount.

For a rules game, choose **Keep in level**, then save. Undo or redo changes all the kept light values together. A game can pass `weather.CloudField` in `RenderSettings.cloud_field` and use `CloudType.cover()` for the sky and settings. An absent field uses procedural weather and the game's cover. Existing levels use the revised volume without a data migration. [Schneider, Nubis 2017, slide 29](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=29) supplies the height remapping method and stratus profile. The other height ranges and the map resolution are artistic choices with no source.

### Cloud lighting

On **Sun and sky**, use the physical style, set some cloud cover and scrub past sunset. Watch **Base** and **Tops** under **Clouds** as the ground loses direct light. The sun can still reach the underside of the layer through a long path of air that filters out most of the blue. As it sinks lower, the base goes dark before the tops. Try a moonlit night, then raise **Haze** and look at the distant banks near the horizon.

The two rows show which discs reach the air above you at 1500 and 4000 meters above sea level. The dots show the hue of their combined direct light, normalized to the brightest channel. **Sky only** means both direct contributions are zero. These readings describe incoming light before cloud shadows. They appear only when the volume is active.

The volume uses atmospheric transmission and diffuse sky light from the [Frostbite cloud lighting model](https://media.contentapi.ea.com/content/dam/eacom/frostbite/files/s2016-pbs-frostbite-sky-clouds-new.pdf). At each occupied point both discs have their own local horizon, atmospheric transmission and shadow through the cloud. The ground keeps its single shadow direction. Diffuse fill uses the clear hemisphere measured at the camera, with ground reflection at the bottom of the layer. This approximates the sky seen by the particles.

The renderer intersects the cloud shell at the planet radius used by the [atmosphere](https://sebh.github.io/publications/egsr2020.pdf). Within the shell, each region has its own cloud base and vertical extent. Foreground air is integrated to the first sample reaching half opacity. Thin edges use the opacity-weighted mean depth and the two estimates blend near the threshold. Separate banks along a ray share that haze estimate. The 30 km limit and the distance fade have no source. At the horizon, coverage fades where even the broad cloud shapes fall below the map’s angular resolution. Changes of haze, large changes of either light direction and motion near the horizon refresh the cloud map.

### High clouds

Look up through gaps in the main clouds just before sunrise or after sunset. The thin streaks catch sunlight first in the morning and last in the evening. Under **Clouds**, watch **Cirrus**, the layer at 9 km, while scrubbing the hour. Its dot shows the direct light overhead. Streaks closer to the horizon can catch the sun at a different time.

Move **High** from 1 (default) to 0 to fade the streaks away. **Cover** controls overall cover, so setting it to zero clears both layers. Low keeps its still layer and Painted keeps its own sky. In a rules game, use **Keep in level** and save. Games can set `RenderSettings.high_clouds` or the optional `LevelLight.high_clouds` from 0 to 1.

The renderer samples a thin sheet behind the lower clouds, following [Schneider and Vos, slides 73 and 86–88](https://www.advances.realtimerendering.com/s2015/The%20Real-time%20Volumetric%20Cloudscapes%20of%20Horizon%20-%20Zero%20Dawn%20-%20ARTR.pdf). Its height is midway through the [WMO range for temperate cirrus](https://cloudatlas.wmo.int/en/observation-of-clouds-from-aircraft-descriptions-cirrus.html). It moves with the same wind. Each sample uses the local horizon and air transmission for the sun and moon. Scattering uses an isotropic approximation with zenith fill and a Rayleigh estimate of the foreground sky. The sheet filters the discs and stars, casts no ground shadows and is intended for views from below.

### Cloud detail

Under **Clouds** on **Sun and sky**, **Highlights** controls the forward peak of sunlight in the lower clouds. Try 0 for the softest highlights, 0.65 for the default or 1 for the full scattering peak. It leaves the ground light, sky exposure, haze, moon and cirrus alone. Use **Keep in level** and save to retain it. The engine field is `RenderSettings.cloud_highlights`. The default and the shape of the rolloff have no source.

Under **Clouds** on **Sun and sky**, move **Detail** to adjust the smaller rounded folds of the cloud surface without changing the weather or ground shadows. Its field shows the strength, and **Steps** under **Quality** shows the current ray step count. **Off** beside **Volume** means the game has no cloud volume. In a rules game, use **Keep in level** and save to retain the choice. The equivalent fields are `RenderSettings.cloud_detail` and the optional `LevelLight.cloud_detail`. At 0 you see the large forms alone. At 1 (the default) high-frequency 3D noise carves smaller folds into the sides and tops. Remapping keeps the densest parts solid.

**Quality** on **Sun and sky** reports the cloud view, ray steps and ground shadow size as **Clouds**, **Steps** and **Shade map**. The authored map stays at 16 × 16 across tiers.

Medium, High, Highest and Extreme cloud settings march up to 16, 32, 64 and 96 steps per ray respectively. Scene follows `Air.cloud_quality` with 16 for Low, 32 for Medium (the default), 64 for High and 96 for Highest. The Low graphics preset uses a stationary layer and skips the volume and its shadows. The sun, moon and stars still shine through gaps.

The density field follows the [Nubis density model, slides 29–40](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=29). The renderer remaps Perlin noise against a Worley distance field, shapes the result with a height profile and coverage, then uses finer Worley noise to erode the surface. The view, lighting and ground-shadow rays share the same large forms. Local density before fine erosion and height control the light scattered into each sample, following [Nubis slides 90–92](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=90). Changing surface relief discards the old cloud history.

A weather tile supplies Perlin coverage and cloud type. A separate slice of the 3D Perlin–Worley field gives isolated formations. The type mixes these signals, adjusts the thickness and sets the height ramps. Wind moves the internal volume and skews it up to 500 m with height. The mask and regional coverage stay in world coordinates. The storm profile expands towards the top. The [authoring examples and wind model](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=45) describe these controls. The editor paints coverage only. Type applies to the whole map.

The [lighting model](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=80) combines the broader scattering lobe with a narrower forward peak. A second, weaker attenuation term lets light penetrate thick clouds. The camera still sees the atmosphere's HDR sunlight, moon and diffuse sky together. Surface relief and the highlight control affect the volume lighting. Ground shadows use bulk density and mean erosion.

The [adaptive march](https://www.advances.realtimerendering.com/s2017/Nubis%20-%20Authoring%20Realtime%20Volumetric%20Cloudscapes%20with%20the%20Decima%20Engine%20-%20Final%20.pdf#page=96) budgets 54 intervals at the zenith through 96 at the horizon on Extreme. It searches without fine erosion, takes smaller steps inside banks, resumes searching after ten empty samples and stops at low transmission. Only occupied intervals need the five widening light-cone samples. At Medium and High two half-interval density samples share one lighting calculation. Highest and Extreme use this pair out to 5.4 km to resolve thin edges. Beyond that distance they use one density sample per short interval. At shallow angles these tiers increase spacing gradually to reach the next bank, even when a wisp requires several short steps. The step readout gives a maximum number of view intervals. Each interval can have extra noise and light reads. Thin distant lobes can lose contrast as the step size grows.

The artistic weights, noise scales, spacing, cutoffs and lower tier budgets have no source.

| Cloud quality in Air | Direction map | Ground shadow side | Maximum steps |
|---|---:|---:|---:|
| Low | 768 × 192 | 192 | 16 |
| Medium | 1536 × 384 | 384 | 32 |
| High | 2048 × 512 | 512 | 64 |
| Highest | 4096 × 1024 | 1024 | 96 |

The map covers all azimuths, including behind the camera. From below it covers the upper hemisphere. From above it covers the lower hemisphere. Inside the layer it covers both. Crossing a boundary or changing the map size invalidates history. Changing quality replaces the resolution-dependent targets and keeps the noise volume and weather tile.

Following [Schneider and Vos](https://www.advances.realtimerendering.com/s2015/The%20Real-time%20Volumetric%20Cloudscapes%20of%20Horizon%20-%20Zero%20Dawn%20-%20ARTR.pdf), a continuous frame updates one ray in each 4 × 4 tile. Camera turns reuse world directions, so a newly visible gap between trees already has sky behind it. Reprojection approximates wind and eye translation using the middle of the ray segment. The weather map stores fine turbulence for the separate high cloud layer. The same atlas supplies the camera, reflections and sky lighting, so a screen-depth mask would leave invalid directions when the camera turns. The atlas omits the hidden hemisphere and skips rays missing the shell instead.

Look for **cloud noise** and **cloud weather** at initialization, then **cloud shadows** and **cloud view**. A stationary camera can turn without recomputing the ground shadows if the wind, field and casting light stay fixed. **Cloud resolve** combines fresh rays and history. Standalone pictures trace the complete map directly. The first frame and invalid history trace half the map width and height. Those samples fill the first four offsets of each 4 × 4 tile. The next frame resumes the normal budget at the first missing offset. A change in cover starts fresh to prevent a grid of mixed weather values. During a gradual cover change High spends 16 steps per ray on this denser update and returns to 32 when cover settles. Sum the cloud rows within each completed GPU frame to compare with the 2 ms High target. Shared lighting also samples the cloud map and fine noise. The harness reports active `clouds` in `rendering`, including width, height, shadow_size, detail, steps, stride and phase. `describe.lighting` reports `physical_sky`, `volumetric_clouds` and the loaded star count `catalog_stars`.

### From clear weather to a storm

With the game running, open **Weather**, choose **Storm** and drag **Change in**. Watch the sky, rain and wet ground in the viewport. At the default six seconds, wind and clouds build over four seconds. Rain and fog build from second two to second six. Water keeps accumulating after the sky settles. **Clear** eases the rain first and lets the ground dry.

The slider sets the time for the whole transition, from instant to 60 seconds. Moving it partway through keeps the current percentage and changes the remaining speed. **Pause** (⌘P) freezes the preview. A game menu can stay open while you preview. **Use game values** in the head of the page discards the preview.

In a rules game choose **Keep in level** to keep the preset and time as one undo step. Save the level to keep them on disk. Each new round starts at that preset. **Remove level weather** in the "…" menu restores the game's own sky and surface settings. The values of **Sun and sky** and **Fog** stay in the file. While weather is active it controls clouds, wetness and snow and adds fog to the light settings.

For a custom loop, include `"falling_weather"` in `AppConfig.shader_files`. Application supplies the header. Create a `weather.Front.new()` once. Call `front.change_to("storm")` or `front.change_to("clear")` on the event and `front.update(app.steps.seconds)` once per fixed step. Pass the reading at the camera's world XZ position to `app.set_weather(.Some(front.at(position)))?` before drawing the scene. Application handles the sky, mist, ground and rain draw. Avoid a second manual draw of the precipitation. Pass `.None` to release the reading. The editor preview leaves that game reading alone.

`Front.new(seconds)` sets the transition duration. The leading and trailing windows each span two thirds of it. Changing target starts from the current blend. Save `front.save_state()` and load with `front.restore(saved)` to retain the transition, duration, wind travel and ground. Existing saves with no gust load with no pulse in flight. The simpler `Weather` keeps its linear transitions.

Wind is in metres per second, rain in millimetres per hour and fog density in inverse metres. The renderer uses shares for cloud cover, precipitation and wetness. The preview uses an artistic full rain rate of 25 mm/h and a storm fog distance of 100 metres. These and the window split have no source. At full rain the ground takes 12 seconds to go from dry to wet and 40 seconds to dry without rain, following Forest's accelerated climate. The fog uses the sky's horizon colour unless the game supplies a mist colour. Physical cloud volumes follow the wind. Painted skies and Low retain their own cloud motion. One wetness value tracks the storm. The surface shader masks its effect under roofs.

### Puddles and wet materials

Aim low across exposed, gently sloping landscape. Start **Storm** and set **Show** under **Rain** to **Hidden** to see the surface through the downpour. Watch **Cracks** under **Details** rise first. Low parts of the material height map turn glossy. As **Puddles** under **Now** rises, pools spread out from hollows and ripple in the rain. Choose **Clear**. When the rain stops, the rings stop and the reflections remain until the water recedes. **Pause** stops both the rings and the filling.

The percentages show how full each stage is. Ground shape, material relief, shelter and paint determine the area you see. A rough stone also darkens as it absorbs water. Metal keeps its colour. Models get this thin film response. Standing water belongs to landscape ground.

To change where water collects, click a terrain material with a `height_map` under **Materials** in the list of files.

1. Under **Puddles**, set **Water** to **Auto** for the terrain's own hollows, **Collect** to favour a pool or **Drain** to keep pools away. **Amount** accepts intermediate values from −1 to 1. Existing materials default to zero.
2. Save the material with ⌘S. For a local correction that preserves the dry picture, keep the maps, tint and tile size and choose **Save as copy** in the "…" menu.
3. On **Terrain**, choose **Paint**, add the material with **Add** under **Materials**, brush the correction and save. Reopen the level and check it in **Weather**. Use the level for this check. The material sphere shows the model maps.

The renderer estimates hollows from the difference between the smoothed and interpolated terrain heights. World-space detail breaks up the shoreline. The brush blends the signed corrections of the strongest four layers before the surface floods. Even **Collect** respects steep slopes and [shelter](#rain-and-shelter). **Drain** still allows wet stone and filled cracks. Plain landscape without a height map can form pools but has no mapped cracks. Water changes the shading only. It does not move between cells or displace geometry.

`GroundCover.crack_fill()` and `puddle_fill()` derive both levels from saved wetness. The first third fills cracks and the rest raises pools. This split, the height and grade thresholds and the fine relief have no source. The two stages, soft blend and water reflectance follow [Lagarde, Water drop 2b](https://seblagarde.wordpress.com/2013/01/03/water-drop-2b-dynamic-rain-and-its-effects/). Roughness estimates porosity following [Water drop 3b](https://seblagarde.wordpress.com/2013/04/14/water-drop-3b-physically-based-wet-surfaces/).

`App.set_weather` uses the weather clock for the lake-style rings. Custom loops using `weather_view.render_settings_in` get the view clock unless they set `ripple_seconds`. Pass the game's base settings each frame. With `custom_materials` enabled, pools request screen reflections if the game hasn't supplied its own. Low, Medium and orthographic views skip screen traces. The sky supplies reflections where a trace is unavailable. Landscape fragments marked `SURFACE_GROUND` store height, flatness, curvature and paint in the optics target. Lighting and reflections read the same water normal.

### Puddles, lanes and slabs on a flat floor

A flat floor holds water where the entry `ground` of its level says so. The entry also names one lane where people walk, and the size of the paving slabs. When the level opens, the engine makes one map of the ground from it, seen from above. The same entry with the same seed gives the same map.

```json
"ground": {"min": [-12, -12], "max": [12, 12], "height": 0, "slab": 1.3, "seed": 7,
  "puddles": [{"at": [-3.5, 4], "radius": [2.6, 2.6], "depth": 0.68, "falloff": 0.77}],
  "lane": {"from": [-12, 1], "to": [12, 1], "width": 4}}
```

- All lengths are in metres, and a place is `[x, z]`. `height` says where the floor lies. The map covers level faces up to 0.3 m above it, so walls, tables and roofs stay as they are. Only an instance with `wear` takes it, see [Wear on open faces](#wear-on-open-faces). The strengths of the wear can be 0.
- The wetness of the level fills the puddles. At 0 there is no water, and puddles begin to stand between 0.15 and 0.3. At 1 a puddle reaches its whole size, and a few hollows between the puddles shine too. Rain draws rings, and the scene shows in the water, as on [landscape](#puddles-and-wet-materials). What a roof covers stays dry.
- The lane is lighter and smoother than the ground beside it. Its wear is strongest in the middle and ends at half of `width`.
- `slab` is the side of a slab. Dirt lies along the joints, and a joint has the grime of the [joint band](#edge-bands), whatever its strength. Each slab has a tone of its own. 0 leaves the floor whole.
- In the editor, choose **Puddles** in the group **World**. The page shows the map as a flat picture. Drag a puddle on it, or change the numbers below, and the running game follows. **Keep in level** makes one undo step of it, and ⌘S writes the file.
- A game keeps places dry with `app.renderer.set_dry_zones([flat_renderer.DryZone { center, radius: 2.0 }])`. With an `inner_radius` a zone is a ring, and water stays in its middle. Up to 32 zones count. They stay until the next call, and a game can move them in every frame.
- A rules game needs no code. A game with a loop of its own calls `app.show_ground(level.ground)` in each frame, and `app.renderer.set_ground_map` takes a map from any other source.
- Formulas and numbers are those of [SANG](https://github.com/96Ems/SANG/blob/5d13ed9b1c3b3acdb5fed8f4c5ce674d9e986767/sang/gpu_wgsl_env.blood#L631).

### Rain and shelter

On **Weather**, start **Storm**, then **Pause** the game. Under **Rain**, set **Show** to **Streaks** to see the nearby drops, **Sheets** for the distant grey curtains or **Splashes** for incoming drops and the spray at contact. Compare **All** with **Hidden** to check an interior. The sky, wind, fog and surface wetness stay the same when you switch views. Counts show submitted streaks, sheet planes and burst sites before clipping. **Use game values** clears the selection. The level never stores this view.

Rain uses a vertical depth map centred on the camera's detail area. The highest shadow-casting model or participating landscape surface catches the drops. Under a roof the floor stays dry and you can still see rain through an opening. A dry, clear frame skips the pass. Wet ground keeps using it as the weather clears.

The map spans 128 metres on each axis with 5 cm horizontal cells. The sheet stacks fade within that span. Bursts occupy a 20 metre square near the viewer. Thin edges, surfaces outside the map and geometry absent from the depth pass cannot reliably shelter the scene. This is a vertical footprint even in wind. Custom loops using `weather_view.render_settings_in` get model shelter automatically. For landscape ground, include the [terrain draw](world.md#terrain-in-the-rain-pass) in the rain pass. Rules games do this automatically.

### One wind field

Open **Weather** and choose **Send gust**. In Storm, watch the rain tilt as the gust arrives. **Gust** shows the extra speed here, and **Wind X** and **Wind Z** under **Details** show the total signed speeds. A gust crosses the point ahead of the camera, or the centre of an isometric view. **Pause** stops it. **Use game values** ends the preview. **Keep in level** stores only the starting preset and transition time. Planted trees in rules games follow the active weather automatically.

For a custom scene, use one front for all six responses. The default direction is +X. Supply a horizontal unit direction in `weather.Wind` as the second argument to `Front.new` to change it. Call `front.send_gust(aim)` once with a world XZ point. It returns false for a nonfinite aim or an overlapping launch. The centre moves at 16.25 m/s. The radius of 16.25 m and the four-second path are art choices with no source. At the centre the gust adds up to the configured full wind speed. Wind samples are velocities in metres per second.

```blood
// Each fixed step, including any catch-up steps in this frame.
for i in 0..app.steps.count {
    front.update(app.steps.seconds)
    let air = app.wind_field(.Some(i), .Some(front.field()))
    flag.step(bodies, wind, app.steps.seconds, air)
}

// Once per frame, before scene preparation.
app.set_weather(.Some(front.at(math.Vec2.new(eye.x, eye.z))))?
let _ = app.begin_scene(cam)
let air = app.wind_field()
grass.update(ground, eye, fallback, dt, density_at, air)
canopy.update(mut trees, app.renderer.gpu, app.renderer.view, fallback, hidden, air)
fires.begin(math.Vec3.ZERO, seconds, air)
```

Set the view with `app.begin_scene` before updating the canopy. Supply the usual horizontal fallback for plants. For flags, area, shelter and air density still come from `rigid_bodies.Wind`. A field replaces its velocity at each triangle. The same final argument works for `Sheet.step_in`. With no field the original constant-wind calls work as before.

Add flames and call `fires.emit(mut particles, dt)` before simulation as in the fire instructions. This also sets the particle pool's field. For a separate smoke pool use `particles.set_wind(math.Vec3.ZERO, air)`. The application supplies the weather shader header. When loading these shaders directly include `weather_view.shader_header()`. Flame lean and smoke emission sample the burner, airborne particles sample their current position, and cloth and particles keep their inertia. Cached canopy shadows retain the rest pose. No new objects are created by a gust.

Outside the application, `front.field()` or `current.field()` on a `weather.Weather` gives the same snapshot. Use `field.at(xz)` for horizontal velocity or `field.velocity(point)` for a 3D vector. The application selects the editor preview first, so pass its resolved field to all consumers together. Rain keeps the integrated prevailing travel and approximates local drift over each drop's flight. Its streak uses the field at the drop. Physical clouds use the reading velocity.

## Inspect model files offline

Build the inspector with `~/.blood/bin/blood build inspect_models.main --release -o out/inspect_models`. Pass the folder of model files and the model names without endings, for example `out/inspect_models samples/room/assets/models parquet windows`. For a scene that names models by instance or `metadata/model`, use `out/inspect_models samples/room/assets/models --scene samples/room/assets/room.tscn`.

The inspector loads the models and decodes each distinct texture with the same readers as `App.load_models`. It reports the mesh sizes, material counts, texture dimensions and mip counts. It also packs the models, releases their original CPU arrays and extracts the opaque triangles for diffuse probes. The triangle and retained byte totals count each distinct mesh once. They exclude scene placements, acceleration structures and allocation overhead. The inspector opens no window or graphics device.

## Graphics quality

A game can choose a preset with `app.renderer.set_quality(.High)` between frames. At startup the engine reads `HEMOGLOBINE_QUALITY` if set. The names are `low`, `medium`, `high`, `highest` and `extreme`. Without a preset it uses `Scene`.

In the editor, open **Perspective** above a running game and pick the preset in **Quality**. Override single steps under **Quality** on **Sun and sky**. **Automatic** follows the preset. Changing the preset leaves explicit overrides in place. The readouts below the steps show the last prepared frame. These preferences last for the session and stay separate from **Keep in level**.

For a game, call `app.renderer.set_graphics_quality(flat_renderer.GraphicsQuality { preset: .High, fog: .Extreme, depth: .Highest })` before setting the view. Read it with `graphics_quality()`. The existing `set_quality` API resets overrides and `quality()` reports Extreme as Highest to older menus. A game that reapplies its menu at startup may replace the launch profile.

Set `HEMOGLOBINE_GRAPHICS_QUALITY` to a JSON object such as `{"preset":"High","fog":"Extreme","depth":"Highest"}` to supply the entire profile after the startup preset. Omitted fields take `Scene`. `shadows` sets the side of the sun shadow maps alone and follows `lighting` while it is `Scene`. `antialiasing` is `Scene`, `Off`, `Edges` (FXAA), `Shapes` (SMAA) or `Temporal`. `Scene` keeps `app.renderer.antialiasing.is_enabled` and `render_settings.fxaa` of the game. On an individual setting that means follow the preset. On the preset it means use the game defaults.

- **Lighting** controls sun maps, shadow filtering, sky updates and diffuse probes. **Clouds** controls the sky volume independently.
- **Scene** sizes the material and depth buffers together so their pixels line up. Extreme adds up to 1.25× per axis below 3840 × 2160. The full-display lock keeps native size. Dynamic resolution can still lower the scale.
- **Textures** adds +2, +1, 0, −0.25 or −0.5 levels of mip bias from Low to Extreme to the usual view bias for terrain, mapped materials, model tint and water. This changes sampling detail within the available images. It does not increase source resolution or release resident mip levels.
- **Fog** controls the volume separately from the scene resolution. See the grid sizes above. Low preserves distance mist only.
- **Effects** controls post effects. High uses authored reflection steps. Highest and Extreme raise enabled screen reflection rays to at least 72 and 96 steps. The new budgets are choices with no source.

Interactive Room then loads its saved settings, including the quality choice when present. Scripts and `--shot` skip saved settings. Room starts at the smaller of the preset scale and the menu’s resolution limit.

- `--share P` overrides both limits with P percent for this launch. Changing quality or resolution in the menu or cycling resolution with R replaces that override.
- `--goal MS` lets the game lower the scale and recover up to the chosen limit. The frame time goal remains active across menu changes.
- `--fps` turns on the counter for this launch. Editing other settings leaves the saved counter preference alone. Changing the counter in the menu or with P saves that choice.

| Preset | Sun cascade side | Sky directions refreshed per frame | Initial render scale | Cloud volume | Diffuse probes | Volume fog |
|---|---:|---:|---:|---|---|---|
| Low | 512 px | 1 | 62.5% | Off | Off | Level mist |
| Medium | 1024 px | 2 | 75% | Available | Off | Coarse |
| High | 1536 px | 3 | 87.5% | Available | Available | Full |
| Highest | 2048 px | 6 | 100% | Available | Available | Fine for shaped fog |
| Extreme | 3072 px | 8 | Up to 125% | Available | Available | Extreme |

Low and Medium use a fixed sun shadow edge and four comparisons for zero-radius lamps. For positive radii they search fewer directions and scale the comparison count with the filter diameter. All presets soften these shadows with distance from the caster.

Without real materials in the frame, each preset takes a light shader that leaves them out. The picture stays the same, and the renderer chooses it by itself.

These budgets are starting values with no measured performance guarantee. A new scene, moving casters or invalidated shadows can require more directions. Low and Medium use one filtered comparison per sky sample and disable reflection tracing, lens blur and motion blur. Low also skips bloom and nearby occlusion. `Scene` keeps the original defaults. A preset permits effects requested by the scene. It does not create a grid, a local fog region or a reflection capture.

### Graphics options for the player

`settings` has a ready set of graphics options beside the accessibility options. A game names the options that its picture really follows, and only those get a key, a row and a value. `first_id` is the first free id in the settings of the game, so one file keeps both.

```blood
let graphics = settings.GraphicsOptions { first_id: own.len(), offered: [.FullScreen, .FullScreenHeight, .WindowHeight, .RenderScale, .Quality, .Shadows, .Antialiasing] }
graphics.add_definitions(mut own, settings.Graphics { full_screen: true })
let player = settings.Settings.new(move own)
```

Call `app.apply_graphics(mut runner, player.graphics(graphics), runner.display(width, height))` in each frame before the view is set. It changes only what has changed: the mode and the size of the window, the frame rate limit, the render scale and `GraphicsQuality`. Pass `changes_window: false` to leave the window alone, or call `app.keep_window` once when a launch option sets its size. It replaces a profile from `HEMOGLOBINE_QUALITY` or `HEMOGLOBINE_GRAPHICS_QUALITY`.

| Option | Key | Effect |
|---|---|---|
| `FullScreen` | `full_screen` | Window or full screen |
| `FullScreenHeight`, `WindowHeight` | `full_screen_height`, `window_height` | Height in pixels from `DisplayMode.available_sizes`. Full screen keeps the mode of the display and lowers the render scale |
| `RenderScale` | `resolution_scale` | 1 to 100 percent of the pixels on each axis |
| `TargetRate` | `target_rate` | Lowers the render scale while the GPU needs longer than 1/30, 1/60, 1/90 or 1/120 s, and raises it again up to the chosen scale |
| `FrameLimit` | `frame_limit` | At most 30, 60, 90 or 120 frames per second. A limit at or above the rate of the display does nothing |
| `VariableRefresh` | `variable_refresh` | Stays 3 frames per second below the display, for a display that changes its rate |
| `Quality` | `graphics_quality` | The preset. The options below follow it while they are automatic |
| `Textures`, `Lighting`, `SceneDetail`, `Fog`, `Clouds`, `Effects` | `texture_quality`, `lighting_quality`, `scene_detail`, `fog_quality`, `cloud_quality`, `effect_quality` | The channels `textures`, `lighting`, `depth`, `fog`, `clouds` and `effects` |
| `Shadows` | `shadow_quality` | The side of the sun shadow maps. Automatic follows `Lighting` |
| `Antialiasing` | `antialiasing` | Off, FXAA (`fxaa`), SMAA (`fxaa.by_shape`) or temporal |

The render scale is the smaller one of the player's scale and the scale in the budget of `SceneDetail`. `application.largest_render_scale` gives it for the options page. On the simple path only the window, the frame rate and `Textures` have an effect. The rates and the 3 frames have no source.

`menus.graphics_rows` makes the rows for an `OptionsMenu`. The game draws them and names them. Give a `.Stepped` event to `menus.step_graphics`, and show `menus.graphics_words` in a stepper.

A game with a renderer of its own calls `app.apply_graphics` too, and reads the values: `app.render_scale()` for its view, and from `let quality = app.renderer.graphics_quality()` the step of a channel with `quality.resolve(quality.fog)` and `quality.shadow_step()`, its numbers with `.budget()`, and `quality.texture_bias()`. `FocusedSun.resize` takes the new side of the sun maps, and `LampAtlas.set_budget` that of the lamps, how many of them cast shadows and the comparisons for the edge. A budget also holds `particle_share`, `lamp_share` and `lamp_samples` for the weather and the lamps of such a game. They have no source.

Its picture gets every kind of antialiasing from `flat_renderer.PictureSmoothing`. Make it with `PictureSmoothing.new(gpu, app.shaders.library("flat_renderer"), .Bgra8)`, call `begin_frame` with `quality.antialiasing` before the view goes into a pass, and `end_frame` after the last pass.

- FXAA and SMAA: draw the finished colours into `colors()` and call `smooth(frame, to)`. Draw rain and the interface after it, so they stay as they are.
- Temporal: call `keep_light` before the things that may move, and `join` after them. Take `joined_light()` for the last steps of the picture. Without motion vectors, everything before `keep_light` counts as still, and everything after it takes nine tenths of the new frame, so it leaves no trail and gets no smoothing.

Multisampling is not among them. The light, the materials and the outlines of this renderer come from one surface per pixel, which a full-screen pass reads.

Set `has_standard: false` in `GraphicsOptions` when the picture of the game is one of the steps, and name that step in the defaults. Then **Standard** is no choice.

### Stored lamp light

A level with many still lamps can store their light once and then show it at one small, steady cost per pixel, however many lamps there are. The box holds direct lamp light with blocked paths. Bounced light comes from the probes below, which still count the stored lamps.

Select a point lamp, turn on **Store light** under **Mixing** and choose a **Group** from **0** to **3**. Save the level. `rules_game` stores the light of all marked lamps when the level loads and after each finished edit, and writes the count and the milliseconds into the log. **Stored** under **Stored lamps** on **Sun and sky** switches the picture between stored and live light, and **Keep in level** saves the choice as `light.stored_lamps`. A lamp in the level file carries `"stored_group": 0`. Spots, rectangles, discs, lamps for characters only, lamps that flicker and lamps with a **Light** track on the timeline stay live.

In a game of your own, mark the lamps and make one call after the level is built. Add dynamic lamps of the next frame before the call, and call `lights.clear_stored()` when the game changes to another level, so that its groups begin with their own colours:

```blood
renderer.lights.add_static("garland", lighting.Light { position, direction, range: 4.0, cone_angle: 0.0, color, stored_group: .Some(0) })
let area = math.Aabb { min: math.Vec3.new(-5.0, -0.2, -4.0), max: math.Vec3.new(5.0, 3.0, 4.0) }
let report = renderer.lights.store_lamps(renderer.gpu, area, world.boxes_in(area, .Some(WALL_LAYER)))?
```

- `area` is the box of space. It has 128 by 128 cells on the ground and 12 layers in its height, so keep it as low as the rooms are. A place outside gets no light from the stored lamps.
- The boxes block the light. `StaticWorld.boxes_in` takes them from the solids of a level. Give the walls and floors a layer of their own and pass it: the box of a table would throw the shadow of a block. `rules_game` takes plain boxes and models with a flat box, such as walls, floors and doors. A wall must be thicker than half a cell to keep its two sides apart. Furniture and people throw no shadow in the stored light, so leave a lamp live that hangs over a table. A box around a lamp counts as its shade and does not block it.
- Up to 256 lamps and 512 boxes take part. Further lamps stay live, and the widest boxes come first. `report` holds the counts and the milliseconds on the graphics card.
- All lamps of a group share one colour, the mean of their own. It follows the enabled lamps even when a group first lights up after storage or the picture switches to live lamps. `lights.set_lamp_group(0, .Some(color), brightness)` changes it in the next frame without storing again, so a game can pulse a group. `.None` in place of the colour gives the lamps their own back.
- People and other moving things take the light of the place where they are.
- Metal shows one soft highlight at each point, from the direction of most of the light. Another smooth surface, such as varnish, keeps only a part of it, because one wide highlight would look like fog. The highlights of the four groups share this one direction, so a group that is dark still turns them.
- `RenderSettings.stored_lamps = false` shows the same lamps live. When a stored lamp moves, changes or goes off alone, the box no longer fits and all lamps are live until the next `store_lamps`. To switch stored lamps, change the brightness of their group.
- Fog, `lamp_glow` and panes of glass take only live lamps.

Room with `--stored-lamps` stores its 110 lamps. O switches to live lamps, and K changes the colour of the garlands. The harness `rendering` response holds the report as `stored_lamps`, and `set_lamp_group` changes a group of the running game.

### The simple path

A small or plain game can draw its whole scene in one step, for a weak graphics card. The full renderer first stores all surfaces and then lights them. The simple path colours each surface while it draws it, straight into the picture.

Call `app.renderer.set_render_path(.Simple)` between two frames, before setting the view, and `.Full` to go back. Read it with `render_path()`. It is also the field `path` of `GraphicsQuality`, so `HEMOGLOBINE_GRAPHICS_QUALITY='{"path":"Simple"}'` starts any game with it. A change of the preset with `set_quality` keeps the path. In the editor, open **Perspective** while the game runs and set **Renderer** to **Simple**.

The simple path draws all solid models and the characters in one pass. It has these parts:

- One light from the direction of the sun or the moon, and an even base light of 30 percent. Both are white and have the same strength at each hour.
- The colours, tints and colour textures of the models, vertex colours, masks with holes, and poses. Imported characters keep their colour and emission maps, alpha masks and material overrides.
- Glowing parts, the `emissive` light of an instance and its flash. A glow does not light other things.
- A plain highlight on metal, for a model with materials.
- The colour of the sky overhead, at this time of day, behind everything.

It leaves out:

- All shadows: of the sun, of lamps, of the sky, near contacts, and round shadows below figures.
- Lamps, area lights, bounced light and the light of the surroundings.
- The sky with its clouds, stars, sun and moon. Mist, volume fog and fog of war.
- The halo, bloom, the glow of lamps, reflections and mirrors.
- The exposure, the film with its tone curve and colour table, depth of field and motion blur.
- Antialiasing. Edges stay hard.
- Glass and other transparent surfaces, decals, worn edges, surface wear, grime and the ground map.
- Outlines, scans, cutaways, the ring around a hidden player and the rebuilding grid. Solid models stay whole.
- Normal maps, occlusion maps and light through skin or wax.
- All that is no model: terrain, grass, trees, water, particles, rain and snow, lines, and what a game draws itself into the shadow, surface or scene pass. Such a game still runs, but nobody sees these draws.

The picture always has the size of the window. The render scale changes only the level of detail: a lower scale, as from the preset Low, picks coarser models, the same ones as on the full renderer. **Textures** sets the mip bias on both paths. The other quality settings change nothing here.

Text, menus and pictures of single models look the same on both paths. The full renderer keeps its history while the simple path draws. So while the clock of the game stands, the picture after a switch back is the one from before, byte for byte. If something still has moved in the meantime, the next full frame draws all shadow maps again. The check `visible` and the pixel count of a look need the full renderer.

A [debug view](#debug-views) temporarily uses the surfaces of the full renderer. Choose **Finished picture** to see the simple path again.

### Debug views

A debug view shows one ingredient of the picture alone, so that a surface with a wrong value stands out. In the editor, open **Perspective** with a game running and choose from **Show**. A game sets `app.renderer.debug_view = .Roughness`, and `.Finished` brings the normal picture back. The choice lasts for the session and never enters a level. No view has bloom, film, grain, outlines or edge smoothing. The interface stays on top.

| View | What it shows |
|---|---|
| Surface direction | The direction in the world as red, green and blue for x, y and z. A byte of 0 is −1 and 255 is 1. |
| Base colour | The colour of the surface before any light, with its decals. |
| Depth | The distance from the camera. Near is dark. White is the end of the last shadow cascade, the `far_distance` of the fourth entry in `cascades` that `describe` answers under `lighting`: a camera with a perspective has no far end. No source for that choice. |
| Isometric depth | Distance along the view, with white at the far plane of the isometric camera. A perspective camera uses the minimum isometric range (63.95 m with the default near plane). |
| Glow | The light that materials, instances and vertices give themselves, at a quarter of its strength and without the air before them. It includes character emission and leaves wall openings clear. |
| Metal, Roughness | Black for 0 and white for 1. A byte divided by 255 is the value. |
| Shadow map | The four maps of the sun side by side, from the nearest cascade on the left. What stands nearer to the sun is darker, and white throws no shadow. The greys of each map cover as many meters towards the sun as the map is wide. |
| Sun shadow | White where the sun reaches a surface and black where another thing or the surface itself is in the way. Clouds do not count. The sky is white. |
| Stored lamp light | The diffuse light from the [stored lamps](#stored-lamp-light) multiplied by the surface colour. The sky and places without stored light are black. |

Depth, isometric depth, shadow map, base colour, stored lamp light and glow go through the sRGB curve, so convert a byte to linear before you measure. The views read what solid surfaces have stored: glass, water, smoke and other things that the scene pass draws are not in them. Roughness is what the light uses: a model with materials of its own, with or without maps, gets a higher value where it bends a lot within one pixel, which steadies its small bright spots. Compare a flat part with the number of the material.

### Bounced light

Under **Bounced light** on **Sun and sky**, set **Bounces** to **Off**, **One** or **Two**. One lets a lit red wall tint a nearby floor. Two also picks up light from a second surface, useful under a roof or around a corner. Preview the result, then choose **Keep in level** and save. The level's `light.bounces` is an integer from 0 to 2. Games using `rules_game` default to Two unless they own their lighting. Low and Medium suspend the field.

For a custom scene set `RenderSettings.bounces` to `.Some(2)` and pass the player's position as the focus. The automatic grid covers 13 × 5 × 13 points at 1 m spacing. It follows the focus in whole cells. Only newly exposed points need tracing for a step under fixed light with static geometry. The overlapping points stay at their world positions. Large jumps refill the field. At the edge, the last half cell is reserved for overlap. The light fades over one spacing with the continuous movement of the focus. Changes to static placements or visibility, including cell arrivals and departures, rebuild the automatic scene. An empty or invalid replacement clears the old light and reports the reason.

Leaving `bounces` unset in a custom renderer preserves explicit grid control. `Grid.follow_focus` defaults to false. With it on, `origin` anchors the lattice instead of fixing its lower corner. The grid's own `bounces` defaults to 2. A render setting of 0 disables either kind of field.

Room enables ray-traced diffuse light at Highest, including when selected from the menu. `--bounce` also enables it at Scene or High. The first request builds the grid with `renderer.build_probes` after placing the building. Changing to a lower preset can pause updates while keeping the grid allocated. Set a `probe_light.Grid` with the first point in world coordinates, spacing in metres, and 2 to 32 columns, rows and layers. Call `renderer.diffuse.clear()` at teardown.

Highest and Extreme request Metal ray queries for this grid. On a compatible GPU the renderer builds the static triangles once and updates the moving triangles when placements or poses change. Both paths use the same opaque surfaces, shadow flags and lamp owners. Scene and High use software traversal. If the device, optional shader pipeline or acceleration structure is unavailable, both also use software. Switching paths refreshes every layer.

In `renderer.diffuse.update_stats()` or the harness `describe` reply under `lighting` → `probes`, check `path` for `metal`, `software` or `disabled`. Compare `hardware_requested` with `hardware_available`, which reports device and pipeline readiness. A failed scene build can still require software. Read `fallback_reason` and check `updated_layers` to see whether this frame scheduled a trace.

The `diffuse bounce` pass traces sun, approximate sky, emission and local lamps. For Two it also samples a cosine-weighted direction at each first hit and shades a second hit through the first material's reflectance. Both are available in the first picture. Short axis rays can shift probes out of thin walls. Deep solids, inverted faces, small openings and sharp lighting changes can still cause leaks or loss of detail. It uses the finest opaque model geometry, vertex tints and material factors. Glass, alpha masks, texture detail and custom geometry stay out of the trace. Load participating meshes with `keep_probe_geometry` enabled and set `is_moving` before building the grid for models such as Room’s door. A moving model can use a different rigid transform for each part. Rebuild an explicit grid after a change to static geometry, static materials or the assignment of a model to the static scene.

The first frame, re-enabling the grid, a change in lamp count or a change in sky lighting refreshes all layers. Motion or a lamp adjustment under steady daylight refreshes one layer per continuous frame. The cursor keeps advancing so Room’s six layers reflect a settled door within six frames. Standalone pictures refresh the whole grid. Lamp shadow rays stop at the lamp and exclude its own holder. The wall-light approximation fades out inside the grid.

The harness `rendering` response includes `probes`. Read `bounces` for the active count, `following` and `origin_x/y/z` for placement, `traced_points` for this frame and `scrolls` and `reused_on_scroll` for cumulative shifts and skipped point updates since the build. During scrolling, `updated_layers` counts dispatched layers, including partially updated ones.

Use `renderer.diffuse.update_stats()` to read the lamp count, moving triangle count, skipped models, dropped lamps and layers updated or pending. Each grid accepts up to 1,024 lamps, 1,048,576 static triangles and 131,072 moving triangles. The triangle limits count first-level input before transparent surfaces are omitted. A moving model without retained geometry, a complete pose or enough space is skipped and counted.

For every group with static models in the trace, set the final `keep_probe_geometry` argument when loading, for example `app.load_models("house", "assets/models", names, true)?`. The renderer overloads take the flag after the textures. Room retains this data at load time so its menu can enable probes later. The default is off. A selected model without CPU geometry, including a streamed group, causes a build error naming the model. A failed explicit build preserves the old grid. Level games retain their kind meshes automatically. For streamed groups enable `application.StreamBudget.keep_probe_geometry` before loading. The geometry allowance must cover the remapping scratch space and retained payload. Read `retained_geometry_bytes` for the resident CPU arrays.

Groups that opt in keep one array of positions for vertices referenced by the first level, one 32-bit index per corner and, for models without materials, any packed vertex colours. Instances share these arrays. Unloading the group releases them. `renderer.build_probes` regenerates the geometry of built-in shapes on first use. An explicit grid has its own copy of the static scene and must be cleared or rebuilt after unloading. Moving and posed models use a separate set of triangles that follows their current placement.

For opt-in outdoor effects see [the world guide](world.md). For the memory used by incoming models see [streaming](streaming.md).
