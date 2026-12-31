# World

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

Level and prefab files allow remarks. Outside a quoted string, `#` starts a remark through the end of the line. Put a row's remark above it or after its comma. Removing that row removes those remarks. File remarks go outside the braces. Inside a string, a hash is part of the value, as in a lamp colour.

```text
# The quay
{
  "next_id": 2,
  "objects": [
    # Keep this crate beside the ramp.
    {"id": 1, "kind": "Crate", "position": [1, 0, 2]} # landing
  ]
}
```

- `kinds.json` beside the level gives the shape or model, the size and the field, so that `tools/check_scenes.sh` and the hook can find objects that float, sink or overlap without a game. See [the project palette](../../templates/new_game/kinds.json). With a `terrain.json` in the same folder, float and sink count from the sculpted height under the object.
- `"Guard": {"character": "assets/models/guard"}` in `kinds.json` makes a kind of an imported character. `{"id": 4, "kind": "Guard", "clip": "Walk", "position": [2, 0, 1]}` places one that plays the clip `Walk` of its file again and again, and without `clip` it stands in its rest pose. The part after the last bar is enough for a name such as `Armature|Walk`. An instance of a prefab can give a character in it another clip in `changes`. The checks take a character as the box around its rest pose and name each clip that its file does not have.
- `rules.json` beside the level says what must be true in it. `{"rules": [{"rule": "reach", "from": "PlayerStart", "to": "Gem", "within": 0.8}, {"rule": "count", "of": "Gem", "at_least": 1}]}` means that a player walks from the point to each gem, and that there is a gem. `from` and `to` are a kind, a point or an area. `walker` gives the `radius`, `height` and `step_height` of the player, and `"levels": ["level.json"]` in a rule names the levels that it is for.
- `{"rule": "budget", "triangles": 400000, "lamps": 60, "levels": ["level.json"]}` in `rules.json` gives one level its own budget, and without `levels` it is for each level of the folder. A budget that names the level counts first. The standard budget is 1,048,576 triangles and 1,024 lamps. `check_scenes.sh` adds up the triangles of the placed models at full detail and the lamps, also those of each prefab instance, and prints both counts. Plain shapes and layers that are not loaded do not count.
- An object has a `position`, which means that a person put it there, or relations, never both. `{"id": 25, "kind": "Crate", "against": "wall 8", "at": "south edge"}` stands at the wall and follows it when the wall moves. The keys are `on`, `against`, `beside`, `between`, `in`, `at`, `gap` and `facing`, and `row`, `ring`, `grid` or `scatter` as `"2 of 5"`. A thing is named by its kind and its number. Beside, between or against something the front takes the quarter turn that is nearest to `facing`. An area that is called `floor` or `north` is meant before the ground or the compass. North is -z, and the front of a thing is +z.
- `gap` has a name and no length: `touching`, `a walker fits through` or `out of reach`. The `walker` of `rules.json` and the sizes in `kinds.json` give the meters. It goes with `beside`, `between`, a row, a ring, a grid or a scatter. What stands `against` something touches it, so there `gap` is only between the members of a row. A ring around `beside` keeps it from the thing in the middle, and a ring in an area between its members. A `gap` that nothing can keep is refused.
- `Level.load` computes each place, always with the same result, and the file never holds it. When a person drags or turns the object, its relations make room for a `position`, and undo brings them back. The tool `place` and `Level.place` write relations. If one cannot be kept, nothing changes, and the answer names it and what is in the way.
- `Editor.save` fails when the file is no longer what the game has read or saved last, so two games with one level never write over each other. `Editor.save_by_hand` is for the click of a person: the first call says what happened, the next one saves, and what stood in the file goes to `level.json.replaced-1` beside it.
- `reach` walks on flat ground over cells of 0.25 m. A gap that is less than a cell wider than the player can count as closed.
- Start with a file that has only `{"next_id": 1, "objects": [], "points": [], "areas": [], "paths": []}`, and build the rest in the editor.
- A save of the game keeps a `levels.ItemId`, never the index of an object. The index changes when somebody deletes an object before it.
- `require_point`, `require_area` and `require_path` take an enum of the game. A name that the level lacks gives an error at the start, and not in the middle of the game.
- An id of `take_changed_ids` that `level.find_object` does not find belongs to a deleted object, or to a point, an area or a path.
- A point, an area and a path can carry a `kind` and `data` too. `{"id": 9, "kind": "road", "name": "MillRoad", "points": [[0, 0, 0], [40, 0, 6]], "data": {"width": 6}}` is a road of the game, 6 m wide. The kind is a word of the game and needs no row in `kinds.json`. The editor shows each key of the data beside the name, and `point.kind`, `area.data` and `path.data` give them to the game, the data as the text of a JSON table. Without the two keys a row stays as it was.
- The editor changes only the level. Make the solids and the paths of the game again when the player goes back to play, and call `screen.close(mut editor)` before.
- Pause the rules with `app.set_paused(true)` while the editor is open. Open it with a key only when `AppConfig.is_development` is on, so the players never see it.
- The marks need `line_renderer` in `AppConfig.shader_files` and `line_renderer.shader_header()` in `AppConfig.shader_headers`. Take the colours from `level_editor_view.line_style()`.
- `PaletteEntry.bounds` is the size of a kind at scale 1, around its position. The mouse finds the object by it.
- The editor shows each key of the data of an object. An `Option` that is `.None` has no key in the list, so give each value a default.
- Points and paths have no scale. A group scales each object at its own place.
- Cmd+W and Cmd+Q end the game, also in the editor. Save before.

## Which games can edit a level?

The outline at the left shows the level after the running game answers `level` with its items. The page at the right then reads the properties of the chosen items with `level_item`. Games using `level_commands` share placement, transforms, hierarchy, layers, prefabs, undo, redo, recovery and save commands. Each game decides how a changed level affects play.

| Project | Level commands | What works during play |
|---|---|---|
| [New projects](start.md#new-project-files) | [Rules game](../../modules/app/rules_game/rules_game.blood) registers 18 commands with `.Workbench`. The desktop editor owns selection. | Edits of the level refresh the rules and picture. The game reads models and materials, terrain and foliage, particles, sound, timeline and saved light settings. A game can opt into its own light. |
| [Flooded Ruin](../../samples/flooded_ruin/main.blood) | Its custom frame loop registers the `.Workbench` commands. | Level edits refresh the scene and collision data. The game can refuse changes it cannot display. |
| [Hills](../../samples/hills/cells.blood) | Open. No level commands. | The optional stream loads three display cells. The editor cannot change or save their contents. |
| [Room](../../samples/room/main.blood) and [Country Roads](../../samples/country_roads/main.blood) | Open. No level commands. | Room reads a scene file and Country Roads reads a road network. The editor cannot change either source. |
| Forest, Mountains, Outpost, Crates, Driving, Tactics, Short Story, Hello and Widget Gallery | Open. No level commands. | These samples construct their scenes in code or use game-specific data. The pages of project files such as models, materials, terrain, particles and the timeline can open independently of support for those files in play. |

The table covers the unprotected windowed samples. [Scene Objects](../../samples/scene_objects/main.blood) is a console example that parses an embedded scene. It has no editor connection.

### Edit lamps in Light

Start the game and find the lamp in the outline at the left, under its layer or with **Filter**. Lamps that share a name have their group ID behind it. **Lamps not loaded** on **Sun and sky** names the lamps of unloaded layers. Turn on **Load** on the page of such a layer before editing its lamps.

Click a row to select the lamp and press **F** to frame it. Drag the amber ring for reach or the blue ring for the full angle of a spot. Reach is in metres before group scale. A locked lamp needs unlocking before a drag. Press Escape to cancel or release to keep one undo step. Save the level to keep the dimensions.

Under **Shape**, choose **Rectangle** for a window or strip light and enter **Width** and **Height**. Choose **Disc** for a round panel and enter **Diameter**. Press Enter to apply the dimensions together. Changing kind remembers the previous dimensions. Undo reverses one change at a time.

Turn the group to aim the face. The line from its centre points along local −Y towards the illuminated side. Width follows X and height follows Z. The largest group scale multiplies all dimensions and reach. For a clear [reflection](picture.md#rectangle-and-disc-lights), use a glossy floor and look towards the light from an angle.

In the saved group’s `lamp`, set `kind` to `"rectangle"` with `width` and `height` or `"disc"` with `diameter`. These lengths must be positive and finite. The initial rectangle measures 2 × 1 m and the initial disc measures 1 m across (editor defaults, no source).

For **Point** or **Spot**, enter the emitting radius in **Radius** and press **Enter**. With shadows enabled, a chair leg casts a sharp shadow at its foot that softens across the floor. Increase the radius for a softer edge or enter zero for the original fixed softness. The radius also widens highlights. Like reach, it uses local metres before scaling. Undo reverses one edit. Save the level to keep it.

To put a rim on a character, place a lamp behind and slightly to one side of the character. Select the lamp and set **Lights** under **Mixing** to **Characters**. The character catches the light while the wall stays dark. Choose **Everything** to light the room again. Each change takes one undo step. Save the level to keep the choice.

**Solo** under **Mixing** isolates a single lamp. Turn on Solo of another lamp to switch, or turn it off to return to the mix. **Mute** switches off just that lamp, including when soloed. Hidden lamps stay hidden. Undo and Redo include the mix, but the level file keeps the shape, output and channel. The sky controls work independently.

### Set physical light units

Select an unlocked lamp and open **Preset** under **Output**. **60 W bulb** sets 800 lm at 2700 K. **Candle** sets 1 cd at 1800 K. Each preset is one level edit. Set **Unit** to **Lumen** for total light or **Candela** for intensity along the beam. Switching units converts the value and keeps the same light. A narrower spot concentrates the same lumens. With candela selected, its centre stays as bright.

Type a nonnegative **Output** and a temperature from 1667 to 25000 K in **Warmth**, then press Enter. Lower temperatures look warmer. The lamp still uses reach, shadow and flicker. Setting **Unit** to **Strength** brings back its old colour and strength, including soft falloff for points and spots. Save the level to keep lamp edits.

On **Sun and sky**, **Noon sun** in the "…" menu previews a cloudless sky with the clock fixed at hour 12, 105000 lux and EV100 15. A candle can be hard to see in sunlight. To compare the lamps indoors, try zero **Sun**, zero **Fill light** and a lower **Exposure** with **Mode** on **Manual**. **Auto** returns to the game's metering. Use **Keep in level** and save to store the sky and exposure together. **Use game values** in the head of the page clears global choices and leaves the lamps alone. See [physical inputs](picture.md#physical-inputs) for the calibration.

### Place a fog volume

In a running level, press ⇧⌘L and choose **Fog volume**. The box starts on the ground at the centre of the view. On its page, set **Shape** to **Box** or **Ellipsoid**. Move, turn or resize it in **Edit**, or enter the centre and full X, Y and Z dimensions in metres and the three angles in degrees. The outline follows the shape. Press Enter after editing a field.

Set **Density** between 0 and 0.2 per metre and **Color** as a hex RGB value. **Feather** fades from zero at the boundary to full strength inside. Use zero for a hard boundary. On an ellipsoid the distance is measured along the shortest radius and the other axes fade in proportion. A width greater than the shortest radius softens even the centre.

Light the fog with a lamp. Overlapping volumes add together. The page **Fog** controls the background independently, so a single cellar can be foggy in a clear level. Low omits placements. Use Medium or higher in perspective. The limit is 64 per level, including hidden and unloaded groups. Hide to compare, undo to revert an edit and save the level to keep the placement.

### Set fog in Light

For sharper fog, raise **Fog** under **Quality** on **Sun and sky**. On Low, **Density** controls how quickly distant silhouettes disappear into sky-lit mist. **Height** controls the transition from the horizon to clear sky. Choose Medium or above to see wind, pooling and placed volumes. Raise **Scene** if steps or silhouettes look jagged. Check the buffer sizes below the steps. These are session settings.

Start the game, open **Fog** and turn on the switch in its head. Use a perspective view. **Density** controls how quickly the air hides distant objects. **Height** sets how far the fog extends above the ground plane. Lower it to keep the air clearer overhead. **Distance** ends the grid at the chosen depth. More distant objects see all the fog up to that depth. **Color** sets the colour of scattered light. Its square shows the chosen colour and opens the red, green and blue sliders.

Raise **Wisps** to break up the fog. **Wisp size** sets the horizontal spacing. Larger wisps stay visible farther away. Play the level or run a Weather preview to see the pattern travel with the air. Holding the clock holds the pattern.

Set **Pool level** to the world height of the surface of the layer you want, then raise **Pooling**. Place the surface between a valley floor and a ridge to keep the ridge clear of the extra fog. Negative heights work below world zero. The extra density reaches full strength one metre below the surface.

Both strengths start at zero. They affect the whole medium, including fog inside placed shapes. To vary just those shapes, leave Fog on and set global Density to zero. Use Medium or higher to see the volume.

In an [isometric view](picture.md#inspect-a-level-in-isometric-view) the sliders change. The fog lies around the player there, or around the middle of a level without one. **Start** is the edge of the clear circle, and at **End** the fog has its full strength. Both count along the ground. **Base height**, a world height, and **Height** give low ground more fog than high places. **Distance**, wisps and pooling belong to the perspective view and come back with it. See [the formula](picture.md#fog-in-an-isometric-view).

Watch the game as you move the sliders. Choose **Keep in level** to record all the choices of **Fog** and **Sun and sky** in one undo step, then save the level. Switching Fog off keeps its values for next time. **Use game values** in the head of **Sun and sky** clears all level lighting choices. Games without level editing can still preview the effect.

New projects start with fog on. An older file keeps its original mist or game settings until you choose fog. [Volumetric fog](picture.md#volumetric-fog) explains how to use the saved choice in a custom game.

### Light cards in a level

A light card is a glowing rectangle that only reflections and the light on real materials show. Up to 24 of them stand in the light part of the level file:

```json
"light": {
  "cards": [
    {"name": "Sign", "direction": {"heading": 90, "elevation": 12}, "half_size": {"width": 14, "height": 4}, "color": {"red": 4, "green": 0.6, "blue": 2.4}}
  ]
}
```

- `heading` counts degrees from north over east, and `elevation` up from the horizon. `half_size` is half of the width and of the height in degrees. The colour is linear and can be brighter than 1.
- A card without a name, a direction, a half size or a colour is refused, and so is a size of zero or less, a name that stands twice, and card 25. The message names the card. `check_levels` finds the same faults without a game.
- A level with at least one card also shows the skyline of the [night city](picture.md#night-city-in-reflections) with its fixed ready values, unless `light.city` holds other ones. Without cards and city nothing changes.

Open **Light cards** on **Sun and sky**, press the plus for a new card, and pick a card in the list to turn, size and colour it. The game shows each change at once, and half a second later it stands in the level as one undo step. **Remove card** or Backspace removes the chosen card. Save the level to keep them.

A rules game reads the cards by itself, also one with `uses_own_light`. A custom game passes its settings through `application.with_surroundings(settings, level.light)` before it draws.

### Keep a selection through edits

The last selected item supplies the active axes. Undo, redo and label changes keep the IDs in the order you chose, even when the outline lists objects and groups in another order. Surface snapping includes the objects carried by a group and skips those same objects when looking for a surface to land on. A refused delete leaves the selection available for repair.

When the editor closes, it saves ordered item IDs and their types for up to 16 recent levels in the editor’s data folder. Reopening the same project and level restores matching IDs after all pages arrive. Deleted items and items on unloaded layers stay out of the selection. Headless sessions leave these preferences alone. The editor harness reports the ordered IDs in `state.level_items` and the active ID in `state.level_item`.

Nested prefab overrides refer to item IDs in the source prefab. Combine changes for one ID into a single entry. If applying a prefab would orphan another instance’s override, restore the source item or remove the conflicting override first. A layer that is unloaded still reserves the IDs of its instances.

### Connect a custom loop

Pass `level_commands.commands_for(.Workbench)` to `app.offer_commands` before `app.start`. Choose `.Game` when the game has a selection screen of its own. In the frame loop, pass each level command to [`level_commands.run`](../../modules/scenes/level_commands/level_commands.blood) with the editor and ground. Reply with `app.answer_text` or `app.refuse`. Report `level_commands.unsaved_changes(editor)` through `app.note_unsaved_changes`.

For a custom lamp renderer, pass `lamp.area(turn, scale)` to `lighting.Light.area` using the group rotation and largest scale component. Use the rotated local −Y direction and pass `lamp.is_area()` when converting output. For points and spots, multiply the optional lamp radius (zero when absent) by the largest group scale component and pass it to `lighting.Light.radius`. Read the active ID from `editor.solo_lamp()` once per frame and skip other level lamps while it is present. Skip muted IDs with `editor.is_muted(id)` alongside your usual visibility checks. [Rules game](../../modules/app/rules_game/fixtures.blood) does this automatically.

Refresh collision shapes and paths before the next simulation step, including during a drag and its cancellation. Check any required spawn points and paths before accepting a change.

### Prove a level round trip

From the engine folder, pass the path of a built rules project to `tools/level_roundtrip.py`. It reads the package entry from `package.blood` and looks for the executable in the project’s `out/` folder. Close the game and the editor first.

- `play PROJECT --out DIR` compares saved objects, terrain and timeline data with the running game. Pass `--checker PROGRAM` to check the level on disk as well.
- Use a disposable project with a clean Git status and the unchanged template level for the other modes. `edit PROJECT --out DIR` checks ordered selection, refused edits, layers, prefabs, undo, save and reopen. Pass `--inspect PROGRAM` to compare consecutive saves.
- `play PROJECT --fixture --out DIR` temporarily adds terrain, crates and a timeline. `window PROJECT --out DIR` checks selection through the headless editor. The driver restores the original level and removes its temporary files.

`play_world` is read-only. It reports objects, movements, terrain heights, timeline cues and the ground used by the rules and renderer at the positions in `ground_at`.

`contact_sheet` draws the middles of six equal parts of the saved cutscene into one PNG, three beside each other in two rows, and answers with the file and the six times. `width` and `height` choose the size of which each picture gets a third, 1280 by 720 without them. It shows a new round of the open level without input, so the running round and its save stay as they are. Two sheets of the same cutscene are the same file.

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

## What is at a place

`interfaces.WorldQueries` is one set of questions for each world. `static_world.StaticWorld` answers it:

```blood
use_hit(world.find_ray_hit(eye, direction, 80.0, interfaces.SIGHT_LAYER | interfaces.GROUND_LAYER))
let body = interfaces.QueryShape.Capsule { radius: 0.3, height: 1.8 }
let blocked = world.find_shape_hit(body, middle, direction, 2.0, interfaces.MOVEMENT_LAYER | interfaces.GROUND_LAYER)
let touched: Vec<interfaces.WorldHit> = []
world.find_overlaps(interfaces.QueryShape.box(math.Vec3.new(1.0, 1.0, 1.0), yaw), middle, interfaces.ALL_LAYERS, mut touched)
let ground = world.find_ground(feet, 3.0, interfaces.MOVEMENT_LAYER | interfaces.GROUND_LAYER)
```

- A `WorldHit` has the distance, the point, the normal out of the thing, its `id` in the asked world and its material. The `id` of the ground is `.None`, and the `id` of a solid is the one that `add_solid` gave.
- A shape stands with its middle at the point. A capsule and a box are always upright. A direction has the length 1.
- A ray that starts inside of a thing does not hit it. A shape that starts in a thing hits it at distance 0, unless it moves out or along its surface.
- The distance of an overlap is not above zero. The shape is free when it moves that far along the normal.
- The layers of a solid come from the flags of its shape: `blocks_movement`, `blocks_camera` and `see_through`. `Solid.game_layers` adds layers of the game, from `interfaces.FIRST_GAME_LAYER` on.
- The ground of the world has to answer `interfaces.SurfaceKinds` too. `impl interfaces.SurfaceKinds for Hills {}` is enough.
- A question changes nothing and allocates nothing, so several workers may ask the same world at the same time. Only a list that the game gives can grow.

Solids can come and go at any time:

```blood
let crate = world.add_solid(static_world.Solid.box(place, math.Vec3.new(1.0, 1.0, 1.0), yaw))
world.set_game_layers(crate, BREAKABLE_LAYER)
let gone = world.remove_solid(crate).bounds()
bodies.wake_area(gone.min, gone.max)
```

- An id stays the same until `remove_solid`, and no later solid gets it. The solids of `StaticWorld.new` have their index in the list as id.
- `contains` tells if a solid is still there. All other calls stop the program for an id that is gone, so ask it first for an id that is older than this step.
- `rigid_bodies` that sleep do not see that a solid has gone, moved or been switched off. `wake_area` wakes them. Take the `bounds` from before the change.
- `set_enabled` hides a solid from all questions, and it keeps its id. It costs less than `remove_solid` and `add_solid`.

## Weather in rules games

The optional top-level field `"weather": {"preset":"storm","seconds":6}` in `level.json` chooses the initial air and the transition time offered by the page **Weather**. The preset is `clear` or `storm`. Use a finite time from 0 to 60 seconds. Omit the field to leave existing levels unchanged. The initial preset takes effect immediately, and ground water accumulates as the game steps.

The optional top-level field `"ground"` holds puddles, one walked lane and slabs for a flat floor. [Puddles, lanes and slabs on a flat floor](picture.md#puddles-lanes-and-slabs-on-a-flat-floor) describes it.

In the rules' `show` function use `let _ = shown.change_weather("storm", seconds)` on the `game_rules.Shown` you return. The method returns false for invalid input. The first timed change in a level without weather starts from Clear. Repeating a request lets it continue. Omitting the request leaves the running weather alone. Use a new request to change back. A request changes the round only. The level stores the starting choice, never a snapshot of a running transition.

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
- `App.begin_surface_pass` is for solid things that are no models. A pipeline for it needs `flat_renderer.SURFACE_COLOR_FORMATS` and `SCENE_DEPTH_FORMAT`, and its shader includes `flat_renderer_surface.slang`. `surface_output` is for what stands still. `moving_surface_output` also takes the movement on the screen, which `screen_motion` gives.
- `samples/forest` shows all of this. Set `--props` to add [fallen trunks and boulders](../../samples/forest/assets/MATERIALS.md) with simple collision boxes.

### Refractive lakes

`samples/forest` and `samples/mountains` accept `--waves` for a spectral water surface. A game adds `water_waves` and `water_view.wave_shader_header()` beside its existing lake shader and header, then creates `water_view.Waves.new(gpu, shaders)?` once.

After `app.begin_scene` and before opening any surface or shadow pass, call `wave_field.update(context.frame, mut app.renderer, wind)`. This records the row and column transforms and derives normals and curvature. The renderer shares the color copy with temporal antialiasing and saves a matching depth copy. In the scene pass use `lake.draw_waves(wave_field, pass, app.renderer, wind, rain)`. Multiple lakes can use one field per frame.

`water.WaveStyle` sets the tile size, strength, full wind speed in metres per second and seed. Wind is a direction scaled from zero to one. `LakeStyle.absorption` sets relative losses in red, green and blue at `clear_depth`. `foam` scales the strength of the [shore foam](water.md#shore-foam) and of the foam on crests, and `caustics` the focused sunlight. Refraction uses the opaque scene visible on screen. It falls back to the original pixel near screen edges and foreground objects. The shoreline comes from the lake mesh. River flow marks use their existing paths.

`LakeStyle.mirror_distance` lets still water mirror what stands around it, up to that many meters away. With 0, the ready value, it mirrors the sky alone. The water follows the ray through the picture. The distance costs next to nothing, so let it reach the farthest thing that the water should show: a ray that ends before it sees only the sky or its shadow. When the picture does not show the place, the depth maps of the sky light say if something stands above the water there, so a canal below a vault stays dark. What is outside of the picture has no detail in the mirror.

A lake with one height can mirror the models themselves, also those outside of the picture or behind something. Call `lake.request_mirror(mut app.renderer)` in each frame after `app.begin_scene` and before the first surface or shadow pass. `draw_waves` then uses that mirror, and `mirror_distance` no longer counts. `samples/flooded_ruin` does it.

- The renderer draws the solid models a second time with a camera below the water, at half of the width and height. Tiles of the picture without water near them stay empty, and without water ahead the pass is left out. It uses the shadows, the lamps and the sky of the frame, with the short light of the lower qualities.
- The pass costs about as many vertices as the surface pass, because all models in its view count, even where little water shows. In `samples/flooded_ruin` it takes about as long as the light pass. Measure it with the profiler before you use it in a scene with many models.
- `app.renderer.model_draws.set_in_mirror(model, false)` keeps all copies of a model out of the mirror, and the next picture shows it. The pass then draws fewer models. The model itself, its part below the water and its shadow stay. Each model starts with the switch on, also one that is loaded again. `mirror_models` in `describe.visibility` counts the copies that the mirror draws.
- A frame has one mirror, and the first height counts. Other lakes, rivers and slopes keep the trace through the picture.
- It shows models, lamps and the sky. People, terrain, glass and particles are not in it.
- Strong waves tear small bright things apart, such as a flame. Water in a sheltered place looks right with a `WaveStyle.strength` near 1.

For buoyancy use `water.WaveField.new(level, wind, flow, style)` and pass the same style, wind and time in seconds as the renderer. Call `field.set_wind(wind)` when the wind changes. Inside the water body, `field.sample(point, seconds)` returns absolute height, normal and water velocity including the base flow. It evaluates the 48 longest square-grid modes without GPU readback. Ripples, the shore fade and higher frequencies are visual only.

`ground_view` makes its whole mesh at the load, which is good for a few hundred metres. A ground of several kilometres takes `landscape_view.LandscapeGround`, which loads the heights near the camera:

```blood
let cache = asset_cache.open("out/ground.cache", cache_key)?
let ground = landscape_view.LandscapeGround.new(app.renderer.gpu, app.shaders, terrain, mut cache, { point => if point.steepness > 0.8 { rock_color } else { grass_color } })?
ground.update(app.renderer.gpu, context.frame, terrain, app.renderer.view)   // After `begin_scene`, before the first pass
ground.draw(surface_pass.pass, app.renderer.view)
```

- `terrain` is a `landscape.Terrain` in world coordinates. Its origin is the x and z of the first sample and may be negative. Pass the camera and the sun view unchanged. `cache_key` must change with the heights, extent or origin. The separate `Terrain.build_backdrop` generator still requires a zero origin.
- The config needs the shader file `landscape_ground` and the header `landscape_view.shader_header()`, and `main` provides `asset_cache.Pages` too.

### Terrain in the rain pass

The hills cast shadows when the game draws them into the shadow maps of the sun. There are four, one for each distance from the camera, and each has a pass of its own. `Scene.ground_heights` tells the renderer where the ground is, so that the maps fit it:

```blood
let ground_heights = landscape_view.ground_heights_near(terrain, app.renderer.view, focus_point)
let scene = application.Scene { focus_point, sky, ground_heights: .Some(ground_heights) }
if ground.take_shape_change() { app.renderer.renew_shadows() }
let shadow_pass = app.begin_shadow_pass(context.frame, scene)
for cascade in 0..shadows.CASCADE_COUNT {
    let .Some(pass) = app.begin_cascade(mut shadow_pass, cascade) else { continue }
    ground.draw_shadows(pass, app.renderer.sun_view(cascade), app.renderer.view, terrain, cascade)
    pass.end()
}
if app.begin_rain_pass(mut shadow_pass) is .Some(pass) {
    ground.draw_rain(pass, app.renderer, terrain)
    pass.end()
}
let surface_pass = app.draw_surfaces(context.frame, move shadow_pass)
```

- A map stays as it is until the camera has moved far enough, the sun has moved, or a still model has changed. `begin_cascade` gives a pass only for a map that is drawn again. So the game draws only still things there. When one of them changes that only the game knows, it calls `app.renderer.renew_shadows()`.
- The shadows reach 100 metres from the camera, or 1.6 times the distance from the camera to the focus point if that is more, up to 420. `app.renderer.shadow_distance` sets another distance. `ground_heights_near` takes the same number.
- `samples/mountains` shows all of this on a ground of two kilometres. Set `--props` to place [weathered rocks and cliff faces](../../samples/mountains/assets/MATERIALS.md) on the slopes.

### Paint the ground

Use `--materials` in Forest to draw the existing hills with layered soil, grass, rock and gravel. Both ground styles use the streamed canopy at the original planting positions. The sample builds a half-metre height grid from the same function used for collisions. It caches the grid and tree data under the user folder in packaged builds. Without this option the same terrain uses vertex colors.

`samples/mountains` accepts `--materials` to add four [CC0 terrain sets](../../assets/terrain/SOURCE.md). Its `materials.blood` builds a weight map on the worker pool. Without the flag the sample keeps its original ground.

Load up to 16 `landscape_view.GroundMaterial` layers with `GroundMaterial.load(gpu, folder, name, meters_per_tile)`, then call `ground.set_materials(gpu, move layers, width, height, weights)?` before a frame. The ground takes ownership of the textures. `ground.clear_materials()` releases them and returns to the original colors. At level replacement, `ground.free()` releases the patch buffers, sparse texture heaps, color texture and any paint layers.

When rain or wetness needs shelter, draw landscape ground into the optional rain pass after the cascades. This adds the terrain height to the same map as roofs. End that pass before drawing surfaces. If you draw only models, the application handles the pass for you.

Before `app.begin_shadow_pass`, set `scene.render_settings.custom_materials = ground.has_materials()` each frame. This prepares the filtered sky and reflectance table for painted terrain even in a landscape with no model groups. Keep the flag true if another custom surface also writes `SURFACE_HAS_MATERIAL`. GPU particles and volume fog request their sky lighting automatically.

Each pixel has one byte per material in palette order. For up to four materials the original RGBA input is also accepted. Use the same stride for updates. Rows run along x and increase toward positive z over the terrain extent. Zero leaves the original ground visible. Partial coverage fades to the original color. To repaint a rectangle, call `ground.update_weights(x, y, width, height, weights)?` with tightly packed rows before `ground.update`. Several edits share one upload per RGBA weight texture in the next frame.

The page [Terrain](start.md#paint-in-the-game-picture) uses `landscape.TerrainFile.brush_hit` on the shown camera ray. It samples the same cubic grid as the rules. `landscape_view.LandscapeGround.set_brush` takes an XZ centre and a radius in metres. A zero radius clears it. The cursor uses the material pass and follows visible fragments, including coarse patches. Very narrow ridges can fall between ray samples or rendered vertices.

In a rules game, the editor connection sends `terrain_preview` with the digest of the saved grid, an optional ring and complete replacement tiles of heights, weights and optional scatter densities. The game validates the batch before applying it. A changed height updates the rules, terrain bounds, streamed heights, roots and sun shadows. A reset or lost editor connection restores the last accepted file. This command has no file write. The page keeps its usual check for outside changes at Save. Projects with their own drawing loop must supply their own drawing and input integration.

The shader filters the weight maps at the fragment, keeps the four highest positive weights (lower index wins a tie) and normalizes their sum. All weights contribute to coverage. Only the selected pairs supply colour, height, normals and roughness. The shader uses texture height to blend the boundaries, projects the maps from three sides on cliffs and fades detail with distance. Each material retains its own tint, tile size and mip chain. The same sky exposure, wetness and snow applied to other materials reach these layers too.

### Large painted worlds

In a project without `terrain.json`, choose **New terrain** in the plus menu beside **Files** and then **New 4 × 4 km world** in the "…" menu. Save the new ground with ⌘S. It starts flat at the field height, centered on the field. Set the field bounds in `kinds.json` to match the intended play space. Creating terrain leaves those bounds alone. Existing grids and layer stacks open as before.

Use **East** and **South** under **Area** to select a destination, then **Go to area** to load the surrounding 256 m square and center the inspection camera there. **At camera** brings the map to a camera you have moved separately. **Area** also shows the center and the number of blocks read. Drag on the map, or turn on **Paint in view** in a running rules game. Sculpt, paint the four preset materials, or choose Scatter for grass, flowers and rocks. A stroke can cross block boundaries. Save, or choose **Reload** in the "…" menu, before moving to a different area. Undo and redo belong to this visit. Save writes the composed samples. Editable layer stacks, tree objects, curves, mountains and biome recipes remain tools for ordinary terrain.

The manifest uses 4001 × 4001 samples at 1 m spacing. Its inline arrays are empty. The `pages` object holds the default height and 32 × 32 keys in row order from the northwest. An empty key gives flat, unplanted ground with full weight on the first preset. Each other key names a verified `landscape/<BLAKE3 hex>.bin`. Each 128 × 128 block has one 11-byte record per sample in row order, with a little-endian float height, four weight bytes totaling 255 and three density bytes. The final blocks include padding. Each shared edge sample has one owner. The worker merges dirty brush tiles with their original blocks and installs the guarded manifest last.

Use `file.take_world()?` on a decoded header before trying `file.build_layers(folder)?`. For a painted world, call `world.load(folder, world.near(point))?`. A 257 × 257 window needs at most nine block reads. Rules games start near PlayerStart or the field center. The camera then drives one background request at a time. The renderer, scatter map and rules collision grid switch together after validation. A live brush pins its area. A late result is discarded. A failed read keeps the last complete area. Restore the block and move away and back to retry. The `play_world` command returns the resident grid and streaming counters, including the number of planted samples.

Keep gameplay close to the camera. Outside the window the height query extends the nearest edge. There is no distant mesh. A teleport can show empty space until its area arrives. Pools without a spare worker process a bounded request inline. The page checks terrain under placed objects. Run `check_scenes` on the project to validate even unvisited blocks. Packaging includes all referenced blocks.

### Landscape layers

The page [Terrain](start.md#height-and-paint-layers) keeps the original height and N material weights of each sample. N is the length of `TerrainFile.layers`, from one through `landscape.MAX_MATERIALS` (16). New terrain starts with the four presets. The [palette controls](start.md#ground-materials) use `stack.add_material(mut file, name)` to append a zero weight to every sample. `stack.undo_material(mut file)` drops only an unused final entry. Decode `terrain.json` into a `landscape.TerrainFile` and call `file.build_layers(folder)` once with its project folder. This validates the source, fills the built arrays and returns a `landscape.TerrainStack` for editing. Rules games, scene checks and the workbench use this reader. Old grids without a stack supply the base directly.

Each edit layer holds only touched indices. `stack.compose(mut file, i)` restarts sample i at the base and applies visible layers bottom to top. A height mark maps the incoming height h to `keep * h + offset` in metres. Raise, Lower and Noise change the offset. Flatten and Smooth blend the mark toward a target. Smooth reads through the selected layer at full strength and ignores higher layers. Layer strength mixes the incoming height with the transformed height.

Paint stores N premultiplied coverages. A dab multiplies all of them by the uncovered fraction, then adds the dab coverage to the chosen channel. The sum, capped at one and multiplied by layer strength, controls the blend toward the normalized color. Rounding cumulative channel boundaries keeps the N byte weights at exactly 255 in total. Recomposition never tries to reverse that rounding.

`stack.snapshot(file)` returns the manifest and blocks. The manifest keeps grid geometry, material names and plants. Its inline height and weight arrays are empty. The stack holds a base digest and ordered edits with settings and a block digest each. Files are named `landscape/<BLAKE3 hex>.bin`. The base contains little-endian 32-bit float heights followed by N bytes per sample. Edit records start with a little-endian 32-bit sample index in increasing order, followed by two floats for height or N for paint. Existing four-slot files retain the same layout. No saved composite is required.

The workbench checks the original manifest and installs new blocks before the manifest in a guarded save. A missing or damaged block prevents loading the candidate. Previously written blocks remain on disk so old manifests can still open. Standard builds follow the referenced blocks. The existing grid limits still apply.

### Generate and erode

Open **Terrain** and choose **Erode**. Enter a whole **Seed** from 0 through 4294967295 and press **Generate**. The mountains scale with the shorter side of the field and fade at its edges. Generate again to replace them, keeping the mask and clearing the previous erosion. Turn off **Visible** to restore the ground under both operations. Turn it on to bring them back together.

With **Stroke** on **Paint**, drag over slopes on the map, or turn on **Paint in view** and drag in the game. The blue area on the map follows the radius and soft edge of your brush. **Erase** clears a strip. Choose a contrasting material of the palette in **Sediment**. It starts on gravel when available. Press **Erode mask**. On the map, dark lines show cuts and gold shows deposits. In 3D, look for channels with the chosen material on the ground below them. With only one material the shape and map still show the deposits. Add a second material for contrast in 3D. Changing the mask clears the simulation until you erode again. Undo and Redo include these changes. Save to keep the result in Play.

The fixed `stack.mountains` layer sits between the base and hand edits. Its optional manifest record stores a seed, visibility, a mask digest and, after erosion, a transfer digest and zero-based sediment slot. Each block runs in row order. The mask holds one byte per vertex. Transfer holds one little-endian float per vertex in metres, negative for a cut and positive for a deposit. Positive thickness blends the selected material up to full cover at one tenth of a grid interval. Hand edits, river beds, roads and biome rules still apply above it and may cover it.

Call `stack.mountains.generate(file.grid(), seed)` for seeded ridge noise. Set mask bytes from 0 to 255. Open `landscape.Erosion` with the engine shader directory on the authoring worker and call `solver.run(stack, file.grid())`. Assign the returned transfer and a valid sediment slot, then recompose the grid and refresh roads, water and biomes. Repeating starts from the same base and seed. Loading the saved result needs no compute pass.

The GPU routes runoff to the steepest of eight neighbours inside the mask. Runoff that collects from multiple cells cuts channels and carries soil. A sink traps its load, and the last step settles everything still in transit. A three-sample filter spreads the change within the mask to soften sharp deposits at confluences. This is a grid approximation for shaping terrain. It cannot resolve channels narrower than the grid or carry soil across a clear mask. The ridge profile, 32 rain steps, retention, carrying capacity, cut limit, map colours and deposit coverage scale have no source.

### Road curves

The optional `stack.roads` array in the manifest holds one `landscape.RoadCurve` per [editor road](start.md#roads-and-paths). Each stores `points` with world `x` and `z` in metres, positive full `width`, positive `verge` in metres and a zero-based material `channel`. A curve needs at least two distinct successive points on the grid. The authoring limits are 128 roads, 4096 points and 65536 metres of control lines in total (no source). The legacy grid and existing layer blocks need no road data.

After changing the vectors, check `stack.road_problem(file.grid())`. After editing lower layers, compose the changed samples first. Call `stack.rebuild_roads(mut file)` in either case. It restores the previous footprint from the stack and returns those indices. The new indices are in `stack.road_samples`. Refresh both sets. Loading through `build_layers` already performs these steps.

A centripetal Catmull–Rom curve interpolates the points. `join_roads` smooths the sampled line and brings nearby ends together. The editor draws the resulting `stack.courses` over the surface. The road beds sample the same lower ground and ramp to meetings. At each grid point the closest section of each road gives its grade and a smooth fade from the edge of the bed through the verge, including around free ends. Overlaps average the profiles and materials by their coverage, with the strongest coverage controlling the blend against the ground. The output is one surface at terrain resolution. Keep paths wide enough for the grid to resolve them. No traffic network is generated.

### Painted water

The optional `stack.waters` holds [editor water](start.md#rivers-and-lakes) as `landscape.WaterShape` vectors. A river has two or more world x,z points in `points`, a `width` of at least two grid intervals and a positive centre `depth`, in metres. The editor starts with the brush diameter or the minimum width and one interval of depth. A lake has one point and a finite absolute `level`, initially one interval above the closest sample. Water uses the road limits on count, points and length separately.

Check `stack.water_problem(file.grid())` after editing. The same `stack.rebuild_roads(mut file)` call restores previous cuts, cuts rivers after sculpting, builds roads and then fills lakes through orthogonal neighbours strictly below the chosen height. Refresh the returned indices, `stack.river_samples`, `stack.road_samples` and changes to `stack.water`. This last grid holds derived `WaterCell` values including elevation, downstream and lateral distances in metres and bank wetness from 0 to 255. Empty means dry. `body` in a cell is the place in `stack.waters`, and `stack.water_paint()` gives the foam of each body for `Lake.set_paint`. The game and editor preview draw it through `water_view.Lake` and apply the bank film to the painted terrain. The original blocks survive curve edits.

The surface follows the falling envelope of the smooth course, half a depth below the uncut ground with a minimum fall of one metre per kilometre. A radius of smooth falloff outside the channel blends into the banks. The steeper cut wins at overlaps where it leaves a lower bed. Higher lake surfaces cover lower ones. These are grid approximations. Sharp turns, crossings and steep cross slopes can truncate the current. The geometry models neither flow volume nor spill physics. The clearance, minimum grade and 1 m/s visual drift have no source.

### Scatter placement

The optional `stack.scatter` digest in the manifest names one binary block. `TerrainStack.scatter` holds its bytes in grid order, three per sample for grass, flowers and rocks. An empty vector means bare ground. A fully cleared map needs no block. Preview tiles use the same layout. An absent or empty tile mask leaves densities alone, while explicit zeroes clear them.

Rules games display [painted scatter](start.md#grass-and-scatter) automatically. In a custom loop, register `scatter` and `plants_view.scatter_shader_header()`, create `plants_view.Scatter.new(gpu, shaders)?`, then call `reset(gpu, terrain, stack.scatter)`. Apply validated preview tiles with `apply`. Call `update(frame, view, terrain)` before rendering and `draw(pass, view)` in the opaque surface pass. Free the scatter with the terrain.

The compute pass tests one candidate per kind per half-metre square anchored at the map origin. A fixed integer hash of the cell and kind sets the offset, density threshold and shape variation. The nearest grid byte controls acceptance from zero to all candidates at 255. Accepted roots sample the final cubic height, including road beds. The GPU writes three indirect draws. Placement repeats when the density or ground changes or the camera enters a new cell. The window spans 96 m per side near the camera, centred on the target in isometric view. Very small patches may contain no candidates. These decorations receive scene lighting and have no collision or shadow casters.

### Biome rules

The [Alpine forest brush](start.md#alpine-forest) stores `stack.alpine` in the manifest with zero-based `rock` and `grass` slots, `steep` in degrees and `tree_line` in world metres. The optional `stack.biome` digest names one row-major byte per terrain sample. Zero leaves the ground alone. A stroke keeps the greater coverage and 255 gives full strength. The recipe can remain after the mask is erased. Legacy projects need neither field.

`TerrainFile.build_layers` evaluates the recipe after sculpting and roads. Road beds and verges keep priority. For incremental edits, compose changed samples first, rebuild roads, then call `stack.apply_biome(mut file, i)` on changed samples and their immediate neighbours. The slope uses height differences divided by distance on each axis, one-sided at borders. At or above the angle the rock slot blends in. Below it the grass slot blends in and `stack.density(i, 0)` returns the greater of hand and biome grass. A game consuming the stack can move the combined scatter out with `stack.take_scatter()`. An editor keeps the inputs for `snapshot`.

`file.conifers(stack.alpine.firs)` returns generated trees separately from hand trees. One candidate per jittered 2 m cell, rounded to grid spacing with a minimum of one sample, is tested against coverage, gentle slope and height strictly below the line. The terrain limit of 200,000 trees gives hand trees priority, then admits sites in grid order. Preview tiles send absolute fir flags. The game rebuilds its tree list when membership changes and follows the height grid for moving roots. Like the hand planting these trees use canopy lighting and shadows and add no trunk collision. Only the inputs are saved.

### Stream a forest

Use `--trees` in `samples/mountains` for 122,880 trees on the same height field. Add `--waves` for a lake under the starting view. The basin changes the terrain cache key and removes submerged tree and rock placements. The dry layout retains the full tree count. `--materials` can be combined with it. The example stores the tree rows and bounds in the level cache. When placements change, change the group name or cache key.

Add `canopy` to the shader files and include `plants_view.shader_header()`, `weather_view.shader_header()` and `plants_view.canopy_shader_header()`. Give `TreeRenderer.new` one height in metres per variant and bounds large enough for the tallest and widest tree including its sway. Even variants have a rounded crown and odd ones taper.

Create the canopy with `plants_view.Canopy.new(gpu, shaders, trees, plants_view.CanopyStyle {}, folder)?`. Give it filesystem access and the folder containing the four [tree materials](../../assets/terrain/SOURCE.md#tree-materials). The default is `assets/terrain`. The GPU needs BC5 and BC7. Keep the canopy alive while the camera moves and the tree pool streams.

The canopy builds two broadleaf and two conifer skeletons from `CanopyStyle.seed` on creation. Placement and variant determine the extra bends at forks, leaf arrangements, orientation, lean, width and tint. A tree keeps these when its chunk returns. All trees share the same index stream and projection atlas.

Call `Canopy.update` once per frame after setting the camera. Call `Canopy.draw` in the surface pass for direct drawing. Wind and the previous camera position supply motion for antialiasing.

| Distance from camera to root | Work per tree |
|---|---|
| Inside 36% of the mesh range | A tapered trunk, roots, branches, textured sprays and up to 1,152 individual folded leaves. The leaves shrink before the end of this range. |
| Up to the mesh limit | The branch mesh and masked sprays use 2,810 triangles. From 72% to 100% of the range, complementary pixel masks crossfade the mesh and sprite. |
| Farther away | One quad with two triangles. Three nearby projections supply blended coverage, color and normals for the current lighting. |

The mesh range is the smaller of `impostor_distance` (52 metres by default) and the tree's height multiplied by `max(2, pixels_per_meter_at_1m / mesh_pixels)`. Larger `mesh_pixels` moves the switch closer to the camera. The default is 215. These values and the fade ranges are visual choices.

At startup the GPU projects each skeleton at 16 bearings on seven elevation rings, plus one view at each pole. A straight-down view rotates the top projection in the tree's local coordinates. This gives 456 shared 144 × 144 tiles, about 48 MiB of RGBA8 across five mip levels before driver alignment. The atlas stores surface properties, so the sun and weather can change without rebuilding it.

Trees shrink to nothing from 75% to 100% of `TreeBounds.view_distance`, using the larger of the absolute x and z distances. Sun shadows keep the full size. `Canopy.set_detail_switches(false)` extends the submitted mesh and leaf ranges beyond both fades and skips the streaming distance cut. The shader keeps the same fades. Forest and Mountains select this comparison mode with `--no-tree-switches`.

For each open sun cascade, call `TreeRenderer.update_shadow_casters` and draw with `.Shadow` and the cascade index. Each tree casts a single projected mask from the sun's direction in its resting pose because the sun reuses its maps. Call `renew_shadows` after felling or regrowing a tree.

### Cull outdoor surfaces against the current frame

Mountains uses the camera patch path and adds the canopy under `--trees`. Forest uses both by default. A project with painted terrain also uses the same path. The nearest visible ring of patches draws directly, so the depth pyramid includes those hills and the opaque models. The GPU tests the remaining patches and the bounds of each visible tree's current streaming chunk. Rows with individual leaves draw directly. The remaining meshes and sprites keep separate draws in distance order. Models are tested after the outdoor pass, so terrain and trees that were drawn can hide them. Sun shadows keep their own view.

For a custom scene, call `app.renderer.begin_outdoor()` after the ground and canopy updates. Pass its result to `ground.prepare_patches` and `canopy.prepare_cards` before `app.begin_shadow_pass`. In the first surface pass draw `ground.draw_occluders`, then call `surface.after_occluders()` once. Draw `ground.draw_remaining` and `canopy.draw_cards` in the returned pass. See [Forest's camera and shadow draws](../../samples/forest/woodland.blood).

Set `app.renderer.gpu_occlusion` to `false` before preparation for a direct comparison. A class also draws directly below 64 candidate rows, above the dispatch limit or with multisampled depth. Terrain with missing pages, a backdrop, cliffs, floors or trenches stays direct. `app.publish_outdoor()` reports `terrain_visibility` and `canopy_visibility` to the harness. Counts refer to patch and tree rows. Forest and Mountains also publish `canopy_detail` before GPU occlusion. `meshes` includes `trees_with_blades`. Add `sprites_only` to `meshes` for the total camera candidates. Use the completed frame serial and validity flag when matching delayed counts to a view.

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

## Streets in a block map

```blood
let blocks = street_grid.BlockMap.new(interfaces.Grid { cols: 40, rows: 24, cell_size: 6.0, origin: math.Vec2.new(-120.0, -72.0) })
for point in street_points { blocks.open_at(point) }

let sides = blocks.built_sides(col, row)
if blocks.is_open(col, row) && sides.north { place_front(col, row) }
let is_street = blocks.open_run(col, row).along_x >= SHORTEST_STREET
let variants = blocks.variants(5, seed)
```

- Each cell starts as built. `open_at` opens the cell at a point. A point outside the grid opens nothing, and a cell outside the grid counts as built.
- North is toward smaller z, and east is toward larger x.
- `open_run` counts the open cells in a straight line along x and along z, with the cell itself. Multiply it by `cell_size` for metres. A built cell has 0.
- `variants` has one number below the count for each cell, row by row. The same map size, count and seed give the same numbers. With five or more variants, cells that touch at a side or a corner never share one.
- `street_grid` does not plan the streets. The game chooses which cells it opens.
- Save the points and open them again after a load. `BlockMap` has no save of its own.
- `samples/town_simulation` prints such a map with `--map`.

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

## Navigation across a large map

`navigation_mesh.NavigationMesh.new` requests the whole map. To keep the geometry around a moving group, create the mesh with `navigation_mesh.NavigationMesh.streaming(config, low, high)` and call `mesh.set_active_area(from, to)` with the world-space rectangle around the group. Pass a tile budget to `mesh.update(sources, ground, budget)` each step. `mesh.waiting_tiles()` counts the work still queued in that rectangle.

When the rectangle moves, tiles in the overlap keep their polygon IDs. Unloaded tiles lose their geometry and connections immediately. A path through one of them becomes stale. Each newly requested tile uses the latest sources, including any broken structures. The map still reserves a slot per tile. Choose the bounds and tile size accordingly.

`samples/ai_planning` starts with a corridor containing both rovers’ endpoints and one tile of margin. If the detour needs more space, it opens the rest of the map before trying the route again.

Keep one `navigation_mesh.JumpLinks.new()` per mesh to discover crossings. Call `world_navigation.refresh_jumps` after a tile update. It considers the centre of each open ledge, checks the jump arc against the static world and leaves manually authored links alone. For custom collision geometry pass a clearance function to `JumpLinks.refresh`. The endpoints are directional, and the path agent needs the required skill in its `navigation_mesh.JUMP` slot. The planner only selects the jump. The game moves along it using `JumpLimits.point` with a fraction of the flight time.

## People on paths

`pathfinding.PathFollowers` is the `Navigator` for people with an own goal each.

- Call `next_step` for each person, and `find_paths` once after them. `find_paths` drops each path that a new wall blocks, and tries goals again that nobody could reach before. If its cells run out, it goes on in the next call with the person behind the last one that got a path, so nobody waits forever.
- With a search on a second task, use `create_request` and `accept_result`, and call `update_changes(ground)` once in each step.
- `Arrived` means that the person stands at the goal. `ArrivedNear(distance)` means that the way ends that many metres before it, for example at a wall. Then do not start the work at the goal.
- Call `remove(id)` when a person dies or leaves.
- `npc_schedule.Npcs` walks people through their day with such a `Navigator`. `Npcs.new(grid)` takes a grid over the area where they walk, with cells of a few metres. `crew.update(mut followers, mut random, others, minute, seconds, { position, feet_height, radius => place.push_out_of_solids(position, feet_height, radius) })` keeps them out of walls when they make room for each other.
- Before each `crew.update`, set `feet_height` of each person in `crew.list` to the floor under the person, for example with `place.find_floor(person.position, person.feet_height).height`. Walls are looked for at this height, and it starts at 0.0. So on ground at another height people would walk through walls. It also keeps people from making room for somebody who stands a floor above. `find_floor` finds no floor that is more than a step above the height that it gets. So after a jump of the clock to a stop on a higher floor, the game sets the height itself.
- With `crew.avoidance.steering = .Some(crowds.SteeringConfig {})` these people see each other coming and walk round each other. `crew.update_on_workers(mut followers, mut random, others, obstacles, minute, seconds, push_out)` does it on all workers and also takes walls and vehicles, as `crowds.Obstacles`. `npc_schedule.MovingBox.to_vehicle` makes a vehicle for it.
- For your own paths, `pathfinding.PathChanges` answers the same question: `update(ground)` tells whether the world changed, and `blocks_path` whether a path is cut.

## A short year

```blood
let calendar = time_of_day.Calendar { days_per_season: 6 }
calendar.advance(hours, mut events)   // DayEnded(day), then SeasonChanged(season)
let sky = skylight.Sky.from_day(calendar.sky_day(47.0))
```

- `days_passed` starts at 0, and the first day is in spring. Set `days_passed` to start in another season.
- `advance` adds to `events`. The game clears the list. A long rest gives one `DayEnded` for each day.
- `sky_day` spreads the short year over the real one, so the sun is high in summer and low in winter. A latitude below 0 is south of the equator.
