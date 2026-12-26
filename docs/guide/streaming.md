# Stream level cells

[Hills](../../samples/hills/main.blood) has three displays along the path north, toward negative Z. Set `HEMOGLOBINE_STREAM_CELLS=1` to include them. Each display holds a different number of brass vases on a crate. The overlay counts complete groups, reserved GPU bytes and bytes uploaded this frame.

## Describe the cells

Give `application.LevelStream.new` a list of `application.LevelCell` entries and one `application.StreamBudget`. [The Hills list](../../samples/hills/cells.blood) uses the [ordinary level format](../../samples/hills/cells/near.json). Each object kind names a model in the cell's model folder, without the `.body` extension. Give each cell a distinct group name. A worker reads the level, resolves parent transforms, relations and prefabs, then packs geometry and decodes material images. Cells place decorative models. They do not create solid bodies or change game rules.

Each cell has a world XZ center and an optional floor elevation in metres. Heights in its JSON file are local to the floor. The worker adds the elevation after resolving parent transforms, so the scene checker can use the same model bounds at any height. Keep the matching kinds.json beside the cell files. A cell enters at `load_distance` and stays until `keep_distance`. If the slots fill up, the nearest cells win. Late results for cells outside the selection are discarded. Each stream owns one reply slot, so a worker finishing a previous level can never publish that cell into its replacement. A replacement needs a free slot before it starts.

## Fit the budget

Hills allows 16 MiB divided into two slots of 8 MiB. Each slot covers geometry and texture payloads, including any replacement texture being written. The budget excludes driver padding, resources still in flight, CPU copies of mip chains and anything loaded outside the stream. An error names a group whose geometry and smallest mip levels cannot fit its slot.

The first complete group can appear with only the smallest mip of each map. Inside `detail_distance` the stream requests full detail. Each doubling of distance drops one requested level. The stream writes a new, smaller or larger texture before swapping all bindings. Its model and instance handles stay valid. The old image stays visible while the new one fills. If the camera turns back, the stream discards an unfinished replacement that no longer moves toward the requested detail. The slot keeps enough free space to build the largest next smaller copy so that every promotion can be reversed.

Set `bytes_per_frame` to at least `model_renderer.MIN_UPLOAD_BYTES` so one row always fits. Hills shares 256 KiB among cells each frame and rotates which cell goes first. The byte limit applies to copies. GPU allocation and publishing instance lists still take time.

## Order of calls

1. Create a `CellWorker`. In a task scope, fork `worker.run()` for interactive loading when the task pool has another worker.
2. Call `cells.update(worker, mut app.renderer, eye_xz, background)` before `app.next_frame`. Set `background` to true only when the load worker is running. Scripts and single-worker callers can use false to read synchronously, keeping the same upload limits. If the pool runs the fork on the issuing thread, the worker drains any queued request and switches later reads to this synchronous path. Discarding a stale request does not interrupt a decoder that has started.
3. When switching levels, release the old stream before using its groups in a new one. The worker can stay alive. Its send handle keeps the old reply slot valid and drops a late result when the slot is closed.
4. On exit or a loading error, stop the worker and join its task. Release the worker, then call `application.LevelStream.release(move cells, mut app.renderer)` before stopping the app. This also frees partial uploads.

For a single group without a level file, run `model_renderer.prepare_models` on a task. On the rendering thread, create a `ModelStream` with the prepared group and its slot size. Advance it once per frame and add instances when `advance` first returns true. Call `ModelStream.release` to remove the group and its instances.
