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

Game code chooses how to render each entry. Iterate over `level.waters`, look up `level.find_basin(water.basin)` and use the returned index in `level.basins`. The rectangle runs from `basin.corner` to `basin.corner.add(basin.size)` at `water.height`. See `Land.from_level` in `samples/flooded_ruin/place.blood`. Run the sample with `--water` to print the loaded values. Terrain painting is independent.
