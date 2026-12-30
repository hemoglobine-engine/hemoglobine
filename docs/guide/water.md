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

In the **Level** panel, search by name, edit the water height, floor or rim, and press Enter or **Set**. These changes support undo, redo and save.

Game code chooses how to render each entry. For each `entry` in `level.waters`, look up `level.find_basin(entry.basin)` and use the returned index in `level.basins`. The rectangle runs from `basin.corner` to `basin.corner.add(basin.size)` at `entry.height`. See `Land.from_level` in `samples/flooded_ruin/place.blood`. Run the sample with `--water` to print the loaded values. Terrain painting is independent.

## Shore foam

A pale line runs along the whole shore of painted lakes, painted rivers and lakes of a game, with full waves or without. It is strongest at the water edge and ends at a chosen depth of the water. That depth is the width of the line. It starts at 0.35 metres, and 0 removes the line. So a flat beach has a broad line and a steep bank a narrow one. Noise makes parts of the line weaker, but at least a quarter of its strength stays, so it never has a gap.

`water.Foam` holds the width and the linear color of one body of water:

```blood
lake.style.shore_foam = water.Foam { width: 0.6, red: 0.9, green: 0.85, blue: 0.7 }
```

`water.WaterLook` belongs to all water of a game. Its `foam_irregularity` goes from 0, an almost even line, to 1, and starts at 0.15. Give each lake the same look with `lake.look = look`. `LakeStyle.foam` scales the strength of all foam, also of the foam on the crests of full waves.

For painted water, use **Terrain → Rivers and lakes**. Select a lake or a river and change **Foam width**, **Foam red**, **Foam green** and **Foam blue**. **Foam irregularity** below **All water** counts for every body. The picture changes at once, each click is one step of Undo, and **Save** keeps the values in `terrain.json`: `foam` in each entry of `stack.waters`, and `stack.water_look`. A file without them gets the starting values.

`samples/forest` takes `--foam METRES` and `--foam-irregularity SHARE`, with and without `--waves`.
