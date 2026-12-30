# Water

## Water in a level

Add optional `basins` and `waters` arrays to the level. Each name must be unique within its array. All distances are metres.

```json
{
  "next_id": 1,
  "basins": [
    {"name": "Canal", "corner": [-80, -75], "size": [160, 120], "rim": 0.305, "floor": -1.15}
  ],
  "waters": [
    {"name": "Flood", "height": 0, "basin": "Canal"}
  ],
  "objects": []
}
```

The corner is the minimum X and Z. Both size components must be positive. The floor and rim are absolute Y coordinates. In Flooded Ruin the rim is the top of the stone walks, 1.455 metres above the floor. Water must stay strictly below it. The level check reports `water_spill` when water reaches or exceeds the rim and `water_basin` when the reference is missing.

In the editor, choose the row of the basin in the group **World**, or **Water** if the level has several, and change **Rim** or **Floor** under **Basin**, or **Height** under **Water**. These changes support undo, redo and save.

Game code chooses how to render each entry. For each `entry` in `level.waters`, look up `level.find_basin(entry.basin)` and use the returned index in `level.basins`. The rectangle runs from `basin.corner` to `basin.corner.add(basin.size)` at `entry.height`. See `Land.from_level` in `samples/flooded_ruin/place.blood`. Run the sample with `--water` to print the loaded values. Terrain painting is independent.

## Shore foam

A pale line runs along the whole shore of painted lakes, painted rivers and lakes of a game, with full waves or without. It is strongest at the water edge and ends at a chosen depth of the water. That depth is the width of the line. It starts at 0.35 metres, and 0 removes the line. So a flat beach has a broad line and a steep bank a narrow one. Noise makes parts of the line weaker, but at least a quarter of its strength stays, so it never has a gap.

`water.Foam` holds the width and the linear color of one body of water:

```blood
lake.style.shore_foam = water.Foam { width: 0.6, red: 0.9, green: 0.85, blue: 0.7 }
```

`water.WaterLook` belongs to all water of a game. Its `foam_irregularity` goes from 0, an almost even line, to 1, and starts at 0.15. Give each lake the same look with `lake.set_look(look)`. `LakeStyle.foam` scales the strength of all foam, also of the foam on the crests of full waves.

For painted water, choose **Water** in **Terrain**. Select a lake or a river and change **Foam** and **Foam color**. **Foam noise** under **All water** counts for every body. The picture changes at once, each drag of a slider is one step of Undo, and ⌘S keeps the values in `terrain.json`: `foam` in each entry of `stack.waters`, and `stack.water_look`. A file without them gets the starting values.

`samples/forest` takes `--foam METRES` and `--foam-irregularity SHARE`, with and without `--waves`.

## Generated water pictures

`water` makes pictures of water from a size and a seed. All four sides join, so one picture covers any surface. The same arguments always give the same bytes.

```sh
blood build water_pictures.main --release -o out/water_pictures
out/water_pictures waves 256 7 0.05 out/waves.png
out/water_pictures current 256 7 0.5 out/current.png
out/water_pictures loop 32 256 7 0.05 out/loop
```

- `water.wave_picture(size, seed, strength)` holds the tilt of small waves. `strength` is the greatest height that a crest can have, as a share of the side of the water that the picture covers.
- `water.wave_loop(count, size, seed, strength)` holds the same waves in motion. The last picture leads back to the first one. Take 16 pictures or more. To export a loop one picture at a time, use `water.WaveLoop.new(count, size, seed, strength)` and call `picture(i)` for each index from 0 through `count - 1`, as the command line does.
- `water.current_picture(size, seed, base_speed)` holds a current with smooth bends. `base_speed` goes from 0 to 1, and the speed changes by up to 0.3 around it. The result never leaves 0 to 1.

Each picture is RGBA with 8 bits. A byte of a direction holds 128 + 127 * value, so 128 is 0. The waves hold the normal: red is x, green is z and blue is up. The current holds its direction in red (x) and green (z), and its speed in blue as byte / 255. Still water has blue 0.

A lake can take its small waves from these pictures:

```blood
let ripples = water_view.RipplePictures.new(app.renderer.gpu, app.shaders, water.wave_loop(32, 256, seed, strength), 256)?
lake.draw_pictures(ripples, scene_pass.pass, app.renderer.view, wind, conditions.rain)
```

`draw_pictures` replaces `lake.draw`. A list with one wave picture works too. Its waves then drift in two layers. The side in pixels must be a power of two. The argument `tile_meters` is the side of the water that one picture covers. The waves have the height of the picture at full wind, and weaker wind lowers them.

`samples/forest` takes `--ripple-picture` for one picture and `--ripple-loop` for the loop. `--waves` has its own waves and comes first.

## Flow maps

A flow map is a picture that says where the water runs. It holds a direction and a speed for each place, as `water.current_picture` makes them. The small waves of a lake then travel in that direction:

```blood
let flow = water_view.FlowMap.load(app.renderer.gpu, app.shaders, "assets/current.png", corner, meters)?
lake.current = .Some(flow.current)
```

`corner` is the place of the first pixel, with the smallest X and Z. One copy of the picture covers `meters.x` by `meters.y`, and more copies join it on all sides. `FlowMap.new` takes the pixels themselves. Keep the map as long as a lake draws with it, and call `flow.free()` after that. `draw`, `draw_pictures` and `draw_waves` all use it. A lake without a map looks as before.

The ripples come in two copies that run half a cycle apart. In a cycle a copy moves with the water, fades in, fades out and starts again when nobody sees it. So the ripples never stretch, however long the game runs. Two settings of `water.WaterLook` belong to all water of a game:

- `flow_cycle_speed` is the number of cycles in a second, from 0 to 4. It starts at 0.35. One cycle carries the ripples by one metre where the speed of the map is 1, so faster cycles make faster water. With 0 the ripples stay in place. The argument `cycle_meters` of the map changes the metre.
- `flow_two_copies` switches the second copy off. Then the small waves fade out once in each cycle, and the water costs less.

For painted water, put a PNG into the project and name it in `terrain.json` as `flow_map` in `stack`. It covers the terrain once. A painted river adds its own steady current, one metre in each cycle downstream, and its streaks run as before. **Flow** and **Second copy of the ripples** stand under **All water** when **Water** is chosen in **Terrain**. The picture changes at once, and ⌘S keeps both in `stack.water_look`.

`samples/forest` takes `--flow-map FILE.png`, `--flow-cycles NUMBER` and `--one-flow-copy`, also with `--waves`. The file covers the lake once.

## Large wave

One large wave can roll through all water of a game. `water.GerstnerWave` in `WaterLook.wave` sets it:

| Field | Meaning | First value |
|---|---|---|
| `height` | How far a crest stands above the still water, and a trough below it, from 0 to 4 metres. 0 leaves the water flat | 0 |
| `direction` | Where the wave runs to, in degrees. 0 is +x, 90 is +z | 22.4 |
| `length` | Metres from crest to crest | 12 |
| `speed` | Metres per second of a crest | 2.1 |
| `sharpness` | From 0 to 1. 0 moves the water only up and down. Higher values also push it sideways, and that makes the crests narrow. A crest never folds over | 0.55 |
| `parts` | The fineness of the surface: 4 to 64 flat parts along the longer side of the water. A wave needs at least four parts for each length | 64 |

```blood
let look = water.WaterLook { wave: water.GerstnerWave { height: 1.5, length: 30.0, speed: 5.0 } }
let lake = water_view.Lake.new(gpu, shaders, ground, area, water_view.LakeStyle {}, look)?
```

The wave works with `lake.draw` and `lake.draw_waves`. Light and reflections follow its slope. Toward the shore it gets lower, so a trough never uncovers the bed. The waves of the wind and the rain stay on top of it.

Change `lake.look.wave` at any time, and the next picture shows it. Only the mesh can become too coarse, when the water has fewer cells than the wave has parts. So ask `lake.needs_rebuild()` after a change, and call `lake.rebuild_area` when it is true. A game lake counts the parts along the longer side of its `LakeArea`. Painted water counts them along the longer side of the square around all water of the terrain.

`wave.point(still, seconds, depth)` tells where a point of the still water is at a time, with its normal and velocity. `wave.sample(level, place, seconds, depth)` gives the surface above a place, for things that float. Take `app.renderer.view.time` for the seconds, and the depth of the still water there. Without a depth both answer for deep water.

For painted water, choose **Water** in **Terrain**. **Height** under **Waves** starts the wave and shows the other settings. The game shows each change while the wave runs. Changes of the wave that follow each other are one step of Undo, and ⌘S keeps the wave in `stack.water_look.wave` of `terrain.json`.

`samples/mountains --waves` takes `--wave JSON` with these fields, for example `--wave '{"height":2,"length":40,"speed":7.9}'`. `--calm` takes the waves of the wind away, and `--outline` publishes the computed upper edge of the water as `water_outline`.

## Water styles

`water.WaterLook` holds all settings that the water of a game shares. A style fills in the whole set, and then each value can change:

```blood
let look = water.WaterLook.of(.Realistic)
look.darkening = 2.0
if lake.set_look(look) is .Some(reason) { app.log.write(.Warning, reason) }
```

| Value | Range | Current | Stylized | Realistic |
|---|---|---|---|---|
| `foam_irregularity` | 0 to 1 | 0.15 | 0.15 | 0.65 |
| `mirror`, a part of the width and height of the picture | 0, or 0.05 to 1 | the game decides | 0 | 0.5 |
| `see_through`, the view through the water | yes or no | the game decides | no | yes |
| `darkening` with depth | 0 to 4 | 1 | 1 | 1.35 |
| `flow_cycle_speed`, for ripples on a flow map | 0 to 4 | 0.35 | 0.35 | 0.35 |
| `flow_two_copies` of these ripples | yes or no | yes | yes | yes |
| `wave.height` of the large wave, in metres | 0 to 4 | 0 | 0 | 0.35 |

`Current` changes nothing. `set_look` refuses a value outside of its range with a sentence, and the old look stays. `lake.look` gives back the style and every value. The style stays the one of the last choice when a value changes.

Painted water and other lakes without full waves need two calls. Call `lake.request_look(mut app.renderer)` in each frame after `app.begin_scene` and before the first surface or shadow pass. Then draw with `lake.draw_look(pass, app.renderer, wind, rain)` instead of `lake.draw`. Games of `rules_game` do this already. `draw_waves` follows the look too: without the view through the water it draws flat water, and with `mirror` at 0 it mirrors the sky alone.

A frame has one mirror, for one height. Of several painted lakes, the nearest one in the picture gets it. A river falls, so no mirror fits it. Rivers and the other lakes mirror what the picture shows, and the sky beyond it. The mirror holds models. Ground, trees and grass come from the picture on every water. See [Refractive lakes](world.md#refractive-lakes) for the cost of the mirror.

For painted water, choose **Water** in **Terrain** and then the style under **All water**. The values stand below it. ⌘S keeps them in `stack.water_look` of `terrain.json`.

`samples/flooded_ruin` takes `--water-style Stylized` and `--water-style Realistic`. Agents read the look with `water_look` and change it with `set_water_look`, in this sample and in each game of `rules_game`.
