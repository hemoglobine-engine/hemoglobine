# Room materials

The [brass vase](https://polyhaven.com/a/brass_vase_01) and [herringbone parquet](https://polyhaven.com/a/herringbone_parquet) come from Poly Haven under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The vase uses the supplied glTF mesh. Both use the colour, occlusion, roughness, metallic and OpenGL normal maps from the local 2K sources. The importer packs the largest 1024 × 1024 mip and all smaller levels. The filenames retain the source resolution.

The two thin, double-sided glass panes fit the openings in `models/house.forma`. The floor is a two-millimetre finish over the boards. Neither changes the collision shapes.

Run `python3 -I samples/room/tools/furnish.py` from the engine root to rebuild. The script accepts an optional path to the Poly Haven source folder with `models/brass_vase_01` and `materials/herringbone_parquet`. It needs the same tools as `tools/models.sh`.

The garland mesh uses an original braided cable, brass sockets and four opal bulbs per span. The four wall runs use 22 spans. Five shorter drops light the shelves. At four lamps per span, the room has 108 decorative lights plus the pendant and outside lantern. The wall switch still controls the pendant alone.

The candle on the table is a taper of wax without a flame. `candle` in `samples/room/tools/furnish.py` builds it with `KHR_materials_diffuse_transmission` and `KHR_materials_volume`, so the pendant lamp shines through its body. Its size, colour, roughness, transmission share and absorption have no source. Run `python3 -I samples/room/tools/furnish.py --only candle` from the engine root to rebuild it alone.

## Door sound

Press E near the door. Both [recorded effects](sounds/SOURCES.md) play at the center of the doorway. The camera is the listener, so moving it behind the wall muffles the sound while it plays.

Room uses the plasterboard preset for the plaster and lining in `models/house.forma`. Only collision blocks whose names start with `Wall` in `room.tscn` block the sound. The door itself and the decorative panes stay out of the ray queries. The last door toggle in a frame starts a sound, and its initial trace shares a budget of 13 rays per frame with updates to playing sounds.
