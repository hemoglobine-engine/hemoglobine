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

## Sharp texels and ordered colour

For close, square texels, add `model_renderer.crisp_texture_header()` to `AppConfig.shader_headers` before creating the app. It applies to textured models, including transparent models and model pictures. The renderer measures both UV derivatives in texels per render pixel before wrapping. It reads the nearest texel when the larger footprint is at most `sqrt(0.5)` texels per pixel. It blends into the usual anisotropic mip filter over the last half mip, reaching full filtering at one texel per pixel. Colour mips still average in linear light. Omit the header for smooth magnification.

The output pass has an independent control. Keep exposure fixed to compare settings.

```blood
app.renderer.auto_exposure.is_enabled = false
let settings = flat_renderer.RenderSettings { color_levels: 32, ordered_dither: 0.85 }
let scene = application.Scene { focus_point, sky, render_settings: settings }
```

| Levels per channel | Dither strength | Result |
| --- | --- | --- |
| 0, the default | Ignored | Standard reconstruction and fine noise |
| 256 | 0 | Clean eight-bit control |
| 32 | 0 | Five-bit colour with plain rounding |
| 32 | 0.85 | Five-bit colour with a fixed 4 × 4 Bayer pattern |

Nonzero levels clamp to 2–256. The pattern uses one threshold across RGB after tone mapping and sRGB encoding. Strength ranges from 0 to 1. The renderer enlarges the resulting world pixels by nearest sampling, then draws outlines and UI. Keep the view at full scale or choose exact integer enlargement for equal blocks. Fractional enlargement repeats some columns and rows more than others. These controls leave the render size unchanged.

## Reflections on a lake

Use the usual `"lake"` shader and `water_view.lake_shader_header()`. Create one pipeline for the lakes that share a renderer.

```blood
let reflections = water_view.LakeReflections.new(app.renderer.gpu, app.shaders)?
let style = water_view.LakeStyle { clear_depth: 1.0, absorption: math.Vec3.new(1.90, 0.95, 1.20) }
let lake = water_view.Lake.new(app.renderer.gpu, app.shaders, land, area, style)?
```

Request a copy every frame after `app.begin_scene` and before `app.begin_scene_pass`. For a separate surface pass, request it before `app.begin_surface_pass` and draw the water after `app.light_surfaces`.

```blood
app.renderer.request_refraction()
let pass = app.begin_scene_pass(context.frame, scene)
lake.draw_reflected(reflections, pass.pass, app.renderer, wind, rain)
app.present_scene(mut runner, move context, move pass)
```

One copy of opaque HDR light and depth serves every lake in the pass. It includes emissive model surfaces. The lake reads the nearest submerged surface along the same camera ray. Each channel retains `exp(-absorption * path_metres / clear_depth)` of that light. An empty depth sample reaches the lit deep colour. A missing request falls back to `lake.draw`, which uses the shallow and deep tints.

The reflected ray looks for visible above-water surfaces up to `reflections.distance` metres (32 by default). It fades to the sky at screen edges and on misses. Set the distance to zero to compare sky alone with the same transmission. Hidden geometry, off-screen objects, glass and later particles are absent from the copy. Use this path with opaque banks and beds. Water can cover overlapping transparent objects drawn earlier. Draw foreground particles after it.

### A horizontal mirror

Use `app.renderer.request_planar_reflection(height)` in place of `request_refraction()` before each frame's surface pass. Draw the lake with the same `draw_reflected` call. This includes the opaque scene copy, then builds one additional HDR view of opaque models at the scene resolution. A reflected camera can see objects outside the direct view. It keeps the original time, lens, shadow maps and light list, including lights visible only in the mirror. Geometry below the plane is clipped. The sky fills uncovered pixels.

The last requested level wins. Other levels, or an eye below the mirror, use the ordinary screen trace. A frame without either request uses the basic lake and releases both sets of textures. The mirror omits characters, transparent models, decals, particles and geometry added by custom surface passes. Do not retain the borrowed textures after the scene pass.

Planar waves use world space and the view clock. Wind scrolls the pattern. Zero wind keeps the built-in current. `reflections.ripple_strength` controls distortion, `foam_light` is linear RGB, and `plane_limit` optionally clips the lake at an axial distance in metres. Lake body colours are sRGB, while `absorption / clear_depth` is linear extinction per metre. The screen trace distance does not limit a planar capture.

### Lighting opaque models

`RenderSettings.two_sided_opaque = 1` draws both sides of plain and textured opaque models, including emissive overlays. Normals face the eye independently of authored winding. The default retains one-sided culling. Sun shadows already see both sides.

Use `diffuse_lighting = 1.0` for hemispherical fill with diffuse sun and local lights. A nonnegative `diffuse_ambient[0]` supplies linear RGB at the horizon. The engine adds `diffuse_lift` times the normal's vertical component. A positive `diffuse_rise` fades fill from 71 percent at `diffuse_base` to full strength that many metres above it. Smooth surfaces below roughness 0.5 receive a directional highlight. `contact_strength` scales short-range contact darkening. `lamp_halo` adds depth-limited glows for omnidirectional lights. Use `cone_angle = 0.0` for a point source. Add dynamic lamps before preparing each frame.

In this mode emissive materials supply their own light. `emission_noise` blends in moving grain. A positive `emission_pulse` reserves the brightest packed glow code (255) for a time- and angle-dependent pulse with that peak scale. Other glow codes use `glow_strength`. Leave both controls at zero for steady emission.

For a coloured atmosphere, set `mist_color` to linear RGB and `mist_lift` to its fractional increase straight up. A half-distance of D metres needs `mist_density = ln(2) / D`. A nonnegative `cloud_tint[0]` selects layered clouds in both direct and reflected sky. `film_curve = 1` selects the Narkowicz fit after exposure and before sRGB conversion and ordered display levels. All options default to the established rendering path.

### Static scenes

Dry diffuse scenes with explicit ambient light retain the overhead sky view for weather shelter. If no pass needs shelter, set `renderer.keep_sky_shelter = false`. Zero halo and disabled auto exposure avoid building light mipmaps.

For fixed geometry with no external shadow draws, set `full_detail: true` on the model instances to keep their finest meshes independent of distance. Before each prepare, call `renderer.request_static_sun(revision, previous_submitted)`. Supply a new revision when the caster set or geometry changes. Pass false on the first frame and after any frame whose shadow pass was not submitted. Reuse requires an unchanged sun projection, revision and instance collection. Characters, posed or moving casters, distance-dependent detail and missed requests force a new shadow draw. Leave this option off when using external shadow geometry.

### Static sun and local shadows

For a fixed, detailed environment, configure the maps once before preparing the first frame.

```blood
app.renderer.set_static_shadow_size(4096)
app.renderer.lights.reserve_point_shadows(app.renderer.gpu, 6)
```

The default static sun map is 2048 square. The 4096 option costs another 48 MiB, moves in whole texels, and adjusts each filtered depth comparison to the receiving surface. Moving shadows stay at 2048. Set the static size back to 2048 to restore the default.

Reserve between one and nine static sources. Each omnidirectional light needs six 768-square depth cells. Six sources use a 3072 by 6912 atlas (81 MiB). Zero restores the original 3072 by 2304 atlas. With a reservation, the nearest static shadow sources take priority over the frustum and brightness sort. The light list still holds at most twelve lights. In mixed scenes a cone or a dynamic shadow can also consume atlas space.

For a lamp with a fixed position and flickering intensity, submit a light like this before preparing each frame.

```blood
app.renderer.lights.add_dynamic(lighting.Light {
    position, direction: math.Vec3.Y, color, range: 7.5, cone_angle: 0.0,
    is_omnidirectional: true, is_static: true, is_fire: false
})
app.renderer.request_static_sun(revision, previous_submitted)
```

The `is_fire` flag excludes a light from shadow allocation. In diffuse mode, luminous model faces are excluded from the lamp caster pass so a flame shell can surround its source. Opaque housings still block light. Use `contact_strength: 2.0` for twelve short-range depth comparisons against the receiver plane. This screen-space effect fades at image boundaries and only sees surfaces in the direct depth buffer. Values from zero through one retain the original contact filter.

For reserved lights, count a previous frame as submitted only if it included the surface pass with its lamp shadows. A change of colour alone allows reuse. Changing a face projection, owner, range, caster, diffuse mode or atlas allocation forces a redraw. The same static geometry and submission conditions as the sun cache apply. An unsubmitted frame must pass `false` on the next request.

For point-only diffuse lighting, the renderer groups the active light spheres into 64 intervals along their longest world axis. Both cameras use these intervals to skip lights outside a surface's range. The remaining lights keep their original order and exact distance and normal checks. Halo intensity follows the same depth test, drawn inside a projected rectangle in the lighting pass. The shader limits the omitted Gaussian tail to less than 0.000001 linear intensity per source. Half-float blending can change a pixel by one display step.

The renderer selects a shorter lighting shader for dry diffuse surfaces with explicit ambient, cloud and mist colours, near-field contact shadows, no visibility grid and no moving sun casters. All shadowed point lights must use six faces. The renderer checks these conditions each frame. Changing a light to five faces or adding a moving caster restores the regular shader automatically. Both paths keep the same contact samples, receiver-plane filtering and point shadow comparisons.

On the first reuse of a static sun map with this shorter shader, the renderer stores the minimum and maximum depth around each 4 by 4 block. This adds a one-time pass per reused map and a texture of 2 MiB at 2048 or 8 MiB at 4096. The direct view skips filtering only when the entire receiver footprint is fully lit or fully shaded. At uncertain depths and shadow edges it evaluates the original filter. Redrawing the sun map invalidates the stored ranges. Resizing the map frees the texture. Near-field contact still reads all twelve depths and skips weighting only when no sample can darken the surface.

Planar water evaluates each lamp’s glow once along the viewing ray and applies separate depth limits for the bed and surface. A glow behind the surface can still illuminate the bed without appearing in front of the water.

When one horizontal lake is the only consumer of the mirror, request it through the lake optics before the surface pass.

```blood
reflections.request_planar_reflection(mut app.renderer, height, rain)
```

Keep the height, rain, plane limit and ripple strength unchanged until `draw_reflected`. The renderer checks opaque depth in 16 by 16 pixel blocks and skips shading mirror tiles that no visible water sample can reach. It expands the bounds for waves and bilinear filtering. Both views retain the original pixel scale. Rain and a camera within two centimetres of the plane fall back to the full mirror when above water. Keep `app.renderer.request_planar_reflection(height)` for other consumers and for a full comparison view.

When a single horizontal lake is the only draw after lighting, the lake can read the lit colour in place and compare the original opaque depth. This avoids copying two whole textures. Use this request instead of the ordinary planar request, before the surface pass.

```blood
lake.request_final_reflection(reflections, mut app.renderer, height, rain)
let surfaces = app.begin_surface_pass(frame, scene)
let pass = app.light_surfaces(frame, move surfaces, .Some(target))
lake.draw_reflected(reflections, pass.pass, app.renderer, wind, rain)
app.finish_scene(frame, target, move pass)
```

Use the same lake, height and optical settings throughout. Finish or present immediately after drawing the lake. The direct pass has no depth attachment. It reads the original depth as a texture and tests it in the lake shader. In this mode `renderer.uses_direct_planar_pass()` returns true and `renderer.refraction_view()` returns `.None`.

The optional final argument to `light_surfaces` identifies the output texture. Pass the same `platform.TextureRef` to `finish_scene`, or use `context.target` with `present_scene`. This lets Metal apply the display curve and dithering immediately after the lake blend. Both draws run in one pass. The renderer discards the intermediate HDR attachment after reading its final value. The reflected camera and the depth reads in lighting are unchanged.

This shortcut requires direct planar water, a BGRA8 destination matching the render dimensions, disabled automatic exposure and zero `halo_strength`. Local lamp halos still work. If a condition fails or you omit the destination, the display conversion runs in its usual separate pass.

The renderer uses the usual copies if another consumer requests refraction, the lake has mixed heights, rain is active, the requested plane is unavailable, or the frame has transparent models, glass or a separate emission draw. For multiple water draws or extra scene geometry, keep the ordinary request and its depth attachment.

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
