# Stream level cells

[Hills](../../samples/hills/main.blood) has three displays along the path north, toward negative Z. Set `HEMOGLOBINE_STREAM_CELLS=1` to include them. Each display holds a different number of brass vases on a crate. The overlay counts complete groups, pending reads and first uploads, reserved GPU bytes, retained mip bytes and bytes uploaded this frame.

## Stream the outdoor routes

`--props` in [Forest](../../samples/forest/props.blood) and [Mountains](../../samples/mountains/props.blood) uses the same cell worker and upload path as Hills. Set `HEMOGLOBINE_STREAM_CELLS=1` to see the detail groups, terrain tile pools and tree instance pool together. Press **P** to retry a failed detail load. Forest keeps **R** for rain.

| Route | Scene options | Cell side | Load and keep radii |
| --- | --- | --- | --- |
| Forest | `--dense --materials --waves --fog --particles --props` | 40 m | 60 m and 70 m |
| Mountains | `--trees --materials --waves --fog --props` | 256 m | 384 m and 448 m |

The original scatter routines register every accepted prop with its world position and instance handle. One persistent group per route supplies the original model geometry and a mip tail starting at 32 pixels on the longest side. The loader discards that group's source images after startup. Each nearby cell prepares the models it uses and binds them to the same instances once all starting mips are ready. It then refines the textures in place. On eviction the stream restores the coarse bindings before releasing the detailed group. A camera move or failed load cannot remove a prop's collision shape. Forest keeps the dense stones, ground and collision data resident.

For the 512-pixel maps, the stream requests levels 0 through 4 as the focus moves away from the cell center. Each column gives the upper distance for that level. The outer band matches the persistent 32-pixel image. Rapid movement or early eviction can skip visible steps.

| Route | 512 px | 256 px | 128 px | 64 px | 32 px |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forest | 40 m | 47.5 m | 55 m | 62.5 m | 70 m |
| Mountains | 256 m | 304 m | 352 m | 400 m | 448 m |

Both routes reserve up to nine active detail slots and one replacement. Each slot allows 8 MiB of GPU payload, 8 MiB for geometry including staging and 4 MiB of retained mips. Decode allows 4 MiB per request. The stream limits copies to 512 KiB per update and retiring GPU payload to 144 MiB. The persistent group has a separate 8 MiB GPU allowance. Detail cells share repeated assets within each group. Different cells can own separate copies of the same model and material.

Landscape ground pages heights, cliffs, floors and backdrop tiles through the sparse texture cache. The canopy loads camera and sun chunks into one fixed pool. Its slot range comes from each chunk's original row offsets. Unused chunks expire after 120 frames. The pool keeps its allocation, so another visit cannot require a larger buffer or leave a replaced one in flight.

| Route | Tile slots | Mac heap bytes | Height mip bytes | Tree rows | Maximum tree pool bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forest | 125 | 2,179,072 | 442,260 | 1,849 before placement exclusions | 59,168 |
| Mountains with `--trees` | 232 | 3,932,160 | 1,577,940 | 122,880 before water exclusions | 3,932,160 |

Each of the four heaps reserves two extra 16 KiB tiles. Mip tails are included in the heap allowance. An update can copy each live tile once plus changed tail data, and each newly requested tree row once. Terrain keeps at most 64 staging tiles between updates. Larger transfers use temporary storage. The window frame queue allows two submitted frames, including the current frame after submission. Terrain upload buffers stay charged to their frame until completion. In both terrain counters, `retiring_bytes` samples pending uploads at the end of recording. The separate `retiring_bound_bytes` adds uploads still pending just before the ground update to all new uploads. This bounds overlap when a previous frame finishes during the update. Tree rows are written directly to the pool. These ceilings apply to streamed payloads. The original height grid, persistent paint textures, visibility lists, collision data, allocator overhead and driver memory are separate.

The harness exposes `terrain_stream`, `canopy_stream`, `prop_stream` and a corresponding `_peaks` value for each. Terrain and canopy report occupied slots, capacity, dropped tiles, total pool allocation, transferred bytes, CPU staging, retained mip or tree data and upload storage pending GPU completion. These pools and the persistent model palette are separate from the detail slots. They use their own residency policies and do not spend the 512 KiB model copy budget.

### Read a route sample

In Forest and Mountains, read `route_stream` and `route_stream_peaks` with the harness `values` command. In Hills, enable the cell displays to read the same `prop_stream`, `prop_stream_peaks` and `prop_stream_budget` fields as the showcases. A cancelled request keeps its reservation while `draining` is true.

| Field in a route sample | What it measures |
| --- | --- |
| `live_bytes` | The persistent palette, detail group reservations including any pending image, sparse heaps and tree pool. The base palette is already included. |
| `retiring_bytes` | Previously published models and images awaiting GPU completion, plus terrain uploads in flight. |
| `padding_bytes` | Reported Metal allocation excess over those payloads, including the excess still retiring. A missing allocation size contributes zero. Count each owning allocation once, even when many instances use it. |
| `combined_bytes` | The sum of the three fields above at this sample. The peak is the largest such sum observed on a frame. Adding independent field maxima can overstate it. |
| `retained_cpu_bytes` | Model mip chains, glass and line arrays, height and backdrop mips, and source tree rows. |
| `staging_bytes` | Pending model drawing arrays and placements plus the terrain update’s staging high-water mark. |
| `uploaded_bytes` | Total copies during the update, including writes to the fixed tree pool. |
| `device_bytes` | The whole device reading at the sample, including resources outside the route. |

Use the terrain fields `retiring_bound_bytes` and `retiring_padding_bound_bytes` for conservative overlap during recording. A separate inspection camera can add an in-flight submission beyond the two display frames. The route totals describe samples at the end of recording. Check the component peaks for a mip swap or staging allocation that began and ended inside one update. The prop totals include reservations for partial uploads, so they can exceed the amount already allocated.

### Watch memory in the editor

The part **Memory** of the page **Profiler**, in the drawer of the editor, draws these values over time. While Profiler is open, it asks the game for `prop_stream_budget`, `prop_stream` and `route_stream` up to five times a second. It keeps the last 70 seconds.

| On the graph | Value |
| --- | --- |
| Green line, Models | `prop_stream.reserved_bytes` plus `prop_stream.retiring_bytes` |
| Blue line, Route | `route_stream.live_bytes` plus `route_stream.retiring_bytes`, in Forest and Mountains |
| Red line, Budget | `prop_stream_budget.gpu_bytes` plus `prop_stream_budget.retiring_gpu_bytes` |

Padding is outside the lines, as in the [route ceilings](../mac-engine/memory.md#reading-actual-use). The rows below the graph give the peak, padding, CPU staging, retained CPU bytes, the last upload and the whole device. A game that the editor starts gets no options. Start Forest or Mountains with their options and `HEMOGLOBINE_HARNESS=window` from a shell, then open the game on the start screen under **Running**. Hills publishes these values only with `HEMOGLOBINE_STREAM_CELLS=1` in its environment. The `state` command of the editor session gives the same numbers in `memory` while Profiler is open.

## Describe the cells

Give `application.LevelStream.new` a list of `application.LevelCell` entries and one `application.StreamBudget`. [The Hills list](../../samples/hills/cells.blood) uses the [ordinary level format](../../samples/hills/cells/near.json). Each object kind names a model in the cell's model folder, without the `.body` extension. Give each cell a distinct group name. A worker reads the level, resolves parent transforms, relations and prefabs, then packs geometry and decodes material images. Cells place decorative models. They do not create solid bodies or change game rules.

Each cell has a world XZ center and an optional floor elevation in metres. Heights in its JSON file are local to the floor. The worker adds the elevation after resolving parent transforms, so the scene checker can use the same model bounds at any height. Keep the matching kinds.json beside the cell files. A cell enters at `load_distance` and can stay until `keep_distance`. If the slots fill up, the nearest healthy cells win. The stream may keep an outgoing display as a fallback while a selected cell loads or has an unresolved failure. It drops the farthest fallback first when the new group becomes visible or demand decreases.

Each request has a unique ticket. Background reads also get a fresh reply channel. Changing the selection invalidates a cancelled request’s ticket immediately. The stream keeps its inbox until the worker releases the last sender, then discards any reply that raced cancellation. The worker checks the ticket again before sending. The stream accepts a reply only for the selected slot and current ticket.

## Recover from a failed load

A missing file, invalid model or oversized group marks its cell as failed. The stream finishes updating the other cells and reports a new error through `update`. Keep calling `update` after handling it. The failed slot stays out of selection until you call `cells.retry_failed()` or leave its keep radius. Read `cells.problem()` for a message and `cells.stats.failed` for the count. When stopping a worker, join it and release its queue to close the reply channels of any unserved jobs. Then supply a new running worker or switch to synchronous loading before retrying.

In interactive Hills, repair the file and press **R** to retry. Scripted Hills exits on a loading error so the caller can see it.

## Fit the budget

Hills allows 24 MiB of GPU payload. It sets `reserve_replacement` to true for two 8 MiB resident slots and one 8 MiB replacement slot. The replacement slot counts toward `gpu_bytes`. Each slot covers geometry, textures and the replacement image during a change of detail. A group that cannot fit its geometry and smallest mips in one slot reports an error.

With the reserve enabled, the loader waits for a free slot before starting a read. The old display can stay visible through the replacement's first complete upload. This requires space for at least two cells. The default `reserve_replacement = false` uses all slots for resident groups. When those slots are full, the stream validates the incoming group before evicting a fallback, then uploads into that slot. A display gap is possible in that mode.

The three optional CPU limits default to unlimited. Hills uses the following allowances.

| Budget | Hills | What it covers |
| --- | --- | --- |
| `decode_bytes` | 8 MiB per request | The level file, nested prefabs and any kinds and rules files read for relations share a raw input limit. After resolving placements the model batch reuses that allowance for all model files plus their declared inflation sizes, checked before parallel decode. Texture reads reuse the allowance one file at a time. A raster source and its RGBA base level must fit together. |
| `geometry_bytes_per_cell` | 8 MiB per slot | Placement records plus the source drawing arrays and the packed arrays that coexist during the copy. Uploaded staging arrays are released after the first complete upload. |
| `mip_bytes_per_cell` | 8 MiB per slot | Unique decoded mip chains including DDS headers. The loader checks raster dimensions and the entire generated chain before decoding. Repeated placements and repeated references to the same map within a group share the charge. |

One worker can have a single active decode and one queued request. Each stream has one reply slot. A cancelled decode can finish its current batch before the worker starts the next request. The bounded path allows twice each model's inflated size for expansion of 16-bit indices and other drawing arrays, then checks the actual source and packed sizes before packing. The first check can reject a model that would have used less space. Loading model bounds for object relations uses the same model ceilings. A bounded read checks the size and file type on one open file, limits the read to that size and rejects a short read or a detected change. Parsed data and expanded instances can occupy more than their file size.

`cells.stats.staging_bytes` counts pending geometry and placements. `cells.peaks` records the largest decode and geometry charges of an admitted cell plus stream totals for staging, retained mips, reserved GPU payload and bytes copied. The stream samples totals before and after uploads and includes both mip tails during a swap, even when it finishes in one frame. A staging buffer contributes to both the per-cell geometry check and the stream-wide staging count. Do not add those counters. The decode and mip limits also apply at different stages to bytes transferred directly into a retained chain.

`cells.stats.reservations` reports the current request count and its finite decode, geometry and mip allowances. A zero byte value means no request or no finite limit. `gpu_slot_bytes` includes complete and partial cells and the slot reserved for the outstanding request. A request that must reuse a fallback slot counts that slot once. `cells.peaks.reservations` includes synchronous reads, even on failure. These are admission limits, so keep them separate from measured payload. A cancelled batch stays in the loading and reservation counts until the stream drains its inbox. The frame loop keeps drawing and processing uploads. A new request in this stream waits for that drain even if loading switches to synchronous mode.

These limits cover payload sizes. Allow additional memory for level and prefab parsing, model metadata, decoder internals, spare allocation capacity, driver overhead and content outside the stream. A failed or cancelled request can use its allowance without producing a sample in `cells.peaks`.

The first complete group can appear with only the smallest mip of each map. Inside `detail_distance` the stream requests full detail. Authored cells drop one requested level with each doubling of distance. Outdoor cells divide the range between full detail and eviction into equal bands and stop at each image's starting level. The stream writes a new, smaller or larger texture before swapping all bindings. Its model and instance handles stay valid. The old image stays visible while the new one fills. If the camera turns back, the stream discards an unfinished replacement that no longer moves toward the requested detail. The slot keeps enough free space to build the largest next smaller copy so that every promotion can be reversed.

Set `bytes_per_frame` to at least `model_renderer.MIN_UPLOAD_BYTES` so one row always fits. Hills shares 256 KiB among cells each frame and rotates which cell goes first. The byte limit applies to copies. GPU allocation and publishing instance lists still take time.

## Retire displayed resources

Hills allows a separate 32 MiB for previously displayed groups and mip tails still in flight. Give `retiring_gpu_bytes` at least enough space for every resident slot to retire together. The default is unlimited. A finite allowance needs a call to `cells.record_frame(context.frame)` before each frame submission that can draw the cells. Call it on the issuing thread. Each submitted frame keeps the resources it uses until the GPU finishes.

The stream charges each outgoing resource once against the last recorded frame that could have used it. It returns those bytes only after that frame and all earlier consumers finish. An unpublished partial upload has no frame charge. If the remaining retirement budget cannot cover the current published payload, the stream keeps the current display and sets `cells.stats.waiting_for_gpu`. The next update checks completion again.

`retiring_bytes` in the counters and peaks is separate from the current GPU payload. The prop counters track Metal allocation excess in `padding_bytes` for live groups and `retiring_padding_bytes` for outgoing ones. Their sum plus current and retiring payload gives `combined_bytes`. Padding follows the same lifetime as its owning buffer or image. The reported excess does not cover internal driver bookkeeping. For finite retirement budgets, `device_bytes` reports total allocations on the device, including other rendering work. Do not add it to the payload counters.

## Checking a replacement

Use the harness `values` command in Forest, Mountains or Hills. In Hills set `HEMOGLOBINE_STREAM_CELLS=1`. These are snapshots. A short upload or cancellation can finish between samples.

- In `prop_stream_cells`, follow a zero-based `slot` and its `ticket` within one stream. The ticket changes on a new request. Zero means the slot has no current or retained request. `awaiting` marks a selected slot without published content. A cancelled read can still be `draining` when the slot is selected again. Check `failed` before retrying.
- A ready cell can display an old texture while `pending_mip` uploads the next level. `published_mips` gives the current level for each bound image in index order. Lower numbers mean finer detail. `prop_stream.refining` counts these pending replacements. `mip_swaps` counts completed changes on that ticket, including changes that finished within one update. A fallback keeps its published image and discards unfinished replacements when deselected.
- For outdoor props, match `prop_stream_bindings` to the cells by `slot`. It includes evicted slots. On the stock routes require `detail == links` once ready, `base == links` before publication and after eviction, and zero `missing` and `foreign`. A missing instance or unloaded model counts as missing. An unrelated live model counts as foreign. A detail group may still show a coarse mip. Use the image levels and a separate visual capture to check refinement.
- In `prop_stream_cells`, `distance` is the horizontal distance in metres from the focus used by the last selection to the cell center. A wait for GPU retirement can keep that selection in effect after the camera moves. Use this value when checking the distance bands.
- For selected, ready cells, `mip_demand.requested_level` gives the distance target before clamping to each map's available levels. `mismatched_maps` counts published maps short of the target or still too detailed. `budget_blocked` means no next change fits the cell's memory allowance and required reversal space. A frame running out of copy time or bytes does not set this flag.
- `prop_stream_retiring` identifies old groups and images still charged to recorded frames. Match `slot` and `ticket` even after slot reuse. A `mip` identifies the image and level change. An absent `mip` means a group. `until_frame` counts frame records in this stream's retirement queue. The row and its payload and padding charges disappear together when that record and all earlier ones are collected. Custom callers can enable this snapshot by calling `cells.observe_retirements()` before the first update.

For a drain check, stop moving and allow frame submission to continue. Compare successive samples. Require no outstanding requests, loading, draining, waiting for the GPU, uploads, refinements or retirement charges. Check for failed and awaiting slots separately. Verify the same resident set, stable swap counts and no outstanding mip changes. Report any budget-limited demand explicitly. A stationary frame between two swaps can have zero pending uploads.

### Switching authored displays in Hills

With the harness attached and `HEMOGLOBINE_STREAM_CELLS=1`, press **1**, **2** or **3** to load just the near, middle or far display from its level file. The corresponding slots are 0, 1 and 2. Press **0** for normal distance selection. **R** retries failures. The ground, collision and worker stay in place. This exercises changing streamed content within one world. Whole-world teardown is a separate check.

1. Press **1** and wait until `prop_stream_selection.active_slots` contains only slot 0. Check that `hills_switch_available` is true. Inline loading can switch displays but cannot interrupt a background read.
2. Press **L** to arm one interruption, then **2**. As soon as the stream has an outstanding request, Hills requests the next slot instead. For a read of slot 1 this selects slot 2. **L** again cancels the armed interruption. Check `hills_switch_armed`. A result may have reached the inbox before the switch.
3. Read `prop_stream_selection` with the cell and retirement snapshots. Its `serial` increases on each accepted selection change. `requested_slot` is absent or null during normal travel. `queued` stays true until the stream can process the selection within its retirement allowance. `cancelled_slot` and `cancelled_ticket` identify an invalidated request. `cancelled_uploads` counts discarded uploads that had never been bound.
4. Confirm that the invalidated ticket never becomes ready. While the new display loads or if it fails, the old display remains in `active_slots`. After success, only the requested slot should remain. Follow the old charges to completion and repeat the drain check.

For an authored stream with a spare replacement slot, `cells.select_cell(.Some(index))` requests a specific group. Use `cells.select_cell(.None)` to resume normal travel. An unchanged choice, invalid index or missing replacement reserve returns false.

### Switching playable levels in Hills

Set `HEMOGLOBINE_STREAM_CELLS=worlds` with the window harness. Hills opens the near level first. **1**, **2** and **3** select the same three authored files as separate playable levels. **L** arms the interruption above and **R** retries. Distance selection is disabled. The usual barrels and rolling terrain belong to the original sample.

[Level entry](../../samples/hills/levels.blood) replaces the static world, player and camera when `cells.published_level()` returns a new ticket. All objects in the new level receive box colliders from their placed bounds. The shared floor mesh moves to the level center at the lowest object height. The collision floor uses the same height. The player starts three metres in front of the objects. The app, worker, stream and floor mesh stay allocated. These levels have no navigation tiles.

1. Wait for `hills_level.slot=0`, two `hills_solids` and no outstanding work. Record the level ticket and serial. Walk into the crate to check collision.
2. With `hills_switch_available=true`, press **L**, then **2**. The request for slot 1 should be cancelled and replaced by slot 2. The selection serial should rise by two. Until slot 2 publishes, check that slot 0 still owns the collision and player. A failure should leave the current world usable through retry.
3. The gameplay serial should rise just once. Require slot 2, four solids and a ticket matching the newly ready cell. Compare `hills_player` to the spawn and floor values while stationary. Walk into the new crate. Verify that later mip swaps leave the player and serial alone.
4. Press **2** without arming the interruption and check three solids. Return to **1**, require a fresh ticket and repeat the drain check. Keep the old ticket's retirement record until its last GPU consumer finishes. Check the return to the original resident set separately from the stream's historical peaks.

## Run the routes from the shell

A person runs `tools/stream_route.py run-all --bin FOLDER --out FOLDER` on the reference Mac. The tool starts Hills, Forest and Mountains one after the other in a full-screen window, travels each route through the harness and writes a `verdict.txt` per route. Each line names one rule, the worst measured value, its limit and the source of the limit. The scenarios are `hills-levels`, `hills-levels-one-worker`, `hills-failure`, `hills-displays`, `forest` and `mountains`. `run SCENARIO` travels one of them. `judge FOLDER` reads a finished run again and starts nothing.

A frame record of the `profile` history carries a `Cell stream` row when the model stream had a read, an upload, a detail change, a copy or a GPU release outstanding in that frame. The row gives the time of the stream update on the frame thread. Forest publishes `forest_solids`, the count of collision solids.

## Order of calls

1. Create a `CellWorker`. In a task scope, fork `worker.run()` for interactive loading when the task pool has another worker.
2. Call `cells.update_for_frame(worker, mut app.renderer, eye_xz, background)` before `app.next_frame`. If a harness or window skips the frame, the next attempt keeps the previous upload count and spends no more bytes. Set `background` to true only when the load worker is running. Scripts and single-worker callers can use false to read synchronously, keeping the same upload limits. If the pool runs the fork on the issuing thread, the worker drains any queued request and switches later reads to this synchronous path. Cancellation is checked between load stages and between parallel batches of up to one file per pool worker. A decode or packing operation already in progress can still finish.
3. When `app.next_frame` returns a frame, call `cells.record_frame(context.frame)` before passing the frame to `app.present`. Do this even when no cells are ready. It renews the copy allowance for the next frame. Callers with their own scheduling can still call `cells.update` directly once per frame.
4. For a pinned level in a shared stream, switch gameplay only on a new published ticket, before advancing the next frame. When replacing the entire stream, release the old stream after submitting its last frame and before using its groups in a new one. Release waits for recorded consumers to finish. The worker can stay alive. The old job’s send handle keeps its own channel alive until the worker releases it.
5. On exit, stop the worker and join its task. Release the worker, then call `application.LevelStream.release(move cells, mut app.renderer)` before stopping the app. This also frees partial uploads.

For a single group without a level file, run `model_renderer.prepare_models` on a task. On the rendering thread, create a `ModelStream` with the prepared group and its slot size. Advance it once per frame and add instances when `advance` first returns true. Call `ModelStream.release` to remove the group and its instances.
