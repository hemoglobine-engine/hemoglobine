# Streaming budgets on Mac · 3ace1438

These are conservative payload bounds for the fixed routes in the [checklist](checklist.md). They come from the [model loader](../../modules/app/application/level_stream.blood), [Hills budget](../../samples/hills/cells.blood), [outdoor budget](../../modules/app/application/outdoor_cells.blood) and [terrain and tree inventory](../guide/streaming.md). Live peaks still require a trip through each scene.

## Admission

| Per stream | Hills | Forest and Mountains |
| --- | ---: | ---: |
| In-flight read per stream, including cancellation | 1 | 1 |
| CPU input ceiling per read | 8 MiB | 4 MiB |
| Geometry and placement limit per slot, including packing overlap | 8 MiB | 8 MiB |
| Retained model mip ceiling per slot | 8 MiB | 4 MiB |
| Model GPU slots, including one replacement | 3 × 8 MiB | 10 × 8 MiB |
| Persistent coarse palette | None | 8 MiB |
| Retiring model GPU payload | 32 MiB | 144 MiB |
| Model copies per display update | 256 KiB | 512 KiB |

A worker has one queue slot and one active decode. A single stream admits one outstanding request and retains its charge until a cancelled job drains. Raw level bytes include nested prefabs and any kinds and rules data used to resolve relationships. The model batch then reuses the input allowance. Geometry includes its own staging. Observe reservations separately from actual payload, since one can include the other.

## Steady route ceilings in bytes

The showcase settings here include materials, trees and props. Forest and Mountains each use one terrain update per display frame. Hills uses the model stream only when `HEMOGLOBINE_STREAM_CELLS=1`. The tree source and GPU pool are separate owners. Each tree chunk remains in its original range, shared by the eye and sun views. The ceiling assumes every candidate row is accepted and copied once, before noise, slope, shore and water exclusions. Actual row counts follow placement.

| Bound | Hills | Forest | Mountains |
| --- | ---: | ---: | ---: |
| Terrain slots × 16 KiB | 0 | 125 × 16,384 | 232 × 16,384 |
| Maximum terrain copy, including all height mips as an upper bound for the tail | 0 | 2,490,260 | 5,379,028 |
| Terrain CPU staging including up to 64 retained tiles and one temporary batch | 0 | 3,096,576 | 4,849,664 |
| Tree rows in CPU storage and in the fixed GPU pool, per copy | 0 | 59,168 | 3,932,160 |
| Combined model, terrain and tree copies per update | 262,144 | 3,073,716 | 9,835,476 |
| Reserved GPU payload including base, detail, four heaps and tree pool | 25,165,824 | 94,512,928 | 100,139,008 |
| Retiring GPU payload including up to two terrain upload sets | 33,554,432 | 155,975,464 | 161,753,000 |
| Combined GPU payload before Metal padding | 58,720,256 | 250,488,392 | 261,892,008 |

Forest reserves 122 height slots, Mountains reserves 229, and both keep three slots for inactive terrain pools. A terrain copy is bounded here by every available tile plus the entire stored height mip chain. The two fixed routes have no distant backdrop. The terrain CPU estimate adds a 1 MiB cache to the larger of the tile batch and mip chain. The four GPU heaps reserve two additional tiles each. The upload limits use the ordinary two-frame display queue. Separate inspection cameras can add a pending submission. Keep them out of a timed route.

## Reading actual use

Read all fields together in one `values` reply. Treat a missing field as unobserved. Confirm selected cells with changing tickets or swaps along the route and nonzero terrain and canopy capacity in both showcases. Without `--props` the prop stream can be empty for an entire trip.

- In Hills, enable the displays and read `prop_stream_budget`, `prop_stream` and `prop_stream_peaks`. In Forest and Mountains also read `terrain_stream`, `canopy_stream` and `route_stream`, each with its own `_peaks`.
- `route_stream.combined_bytes` includes live reservations, retiring payload and known allocation padding. Subtract `padding_bytes` on the **same sample** to compare against the final row above. Separate field maxima need not occur together. In Hills, subtract **both** `prop_stream.padding_bytes` and `prop_stream.retiring_padding_bytes` from `prop_stream.combined_bytes`. A resource can be reserved before it is allocated.
- Compare the terrain `retiring_bound_bytes` and `retiring_padding_bound_bytes` with end-of-recording values to see possible overlap during submission.
- The allocation queries cover individual owned Metal model buffers, textures, tile heaps, temporary tile uploads and the tree pool. Unknown sizes contribute zero reported excess. `device_bytes` covers other GPU work too. Internal driver storage, object expansion, metadata, vector spare capacity, the original height grid, persistent paint, visibility and ID lists, resident collision, navigation and static scene data have no attributed per-stream total here. Initial palette copies are outside the steady route upload limit.

## Check when streaming has finished

Use the [replacement guide](../guide/streaming.md#checking-a-replacement) to follow the same slot and ticket within a stream through `prop_stream_cells` and `prop_stream_retiring`. A reselected slot can still show the cancelled ticket during drain. A new ticket can occupy the same slot while the old one retires. A pending image with a lower level number is a move to finer detail. A completed swap increments `mip_swaps` even when the entire copy fit in one update.

- Check the failure first. Retry clears both error indicators. While `waiting_for_gpu` is true the previous selection can remain visible. A held fallback keeps its published content, releases an unfinished replacement and has no new detail demand.
- Stop moving and allow more frames to finish, with inspection views off. Check successive values. Require zero `loading`, `refining`, `reservations.requests`, `prop_stream.staging_bytes`, uploads and retiring charges. Terrain and route staging may include a retained cache. Require no `draining`, GPU wait, failures or awaiting slots. Confirm that the retirement list is empty and that the sum of listed payloads and padding matched the prop counters while pending.
- A single quiet sample does not establish completion. Require stable swap counts after observing movement. Each selected cell must be ready with `mip_demand` present and `mismatched_maps` zero. Record `mip_demand.budget_blocked` as an unmet request for detail. The data is a snapshot, so an operation between two observations can go unseen.
- Compare after three round trips, a reversal, failure and retry, and a level switch. Record no stale publications, the same resident slot set on return, allowing for new tickets and zero outstanding work after draining. Save the real Metal trace for the hitch limit.

## Switching a streamed display in Hills

Use `HEMOGLOBINE_HARNESS=window` and `HEMOGLOBINE_STREAM_CELLS=1` without a script. Allow at least three workers when watching shaders, two otherwise. Press **1** and wait for `requested_slot=0`, `queued=false`, `active_slots=[0]` and no outstanding work. Note the serial in `prop_stream_selection`. Confirm `hills_switch_available` is true. Press **L**, confirm `hills_switch_armed=true`, then press **2**. Check [the switching sequence](../guide/streaming.md#switching-authored-displays-in-hills) and the selection serial. Require a serial increase of two, `requested_slot=2`, `cancelled_slot=1`, a nonzero `cancelled_ticket` and an unarmed switch. Verify the cancelled slot and ticket never publish. Wait for `queued=false`, `active_slots=[2]` and slot 2 ready under a fresh ticket. Check the drain conditions again. `cancelled_uploads` can be zero when cancellation happened before any upload. An outstanding request may already have a reply in the inbox. The counter alone cannot prove the worker was still decoding at interruption.

Record the displayed image separately. The active list identifies ready groups, and visibility depends on the camera. Follow the old group until its replacement is ready and the old group retires. Repeat on failure and retry. Press **0** to resume travel. The world, ground and collision are persistent in this scenario. Record a separate full level switch before accepting S5.

## Switching playable levels

The [packaged assets](evidence.html#out-offline-b20upuro-streaming-extracted-log) match the level inputs for this check. Repeat in the window harness with `HEMOGLOBINE_STREAM_CELLS=worlds` using [the level procedure](../guide/streaming.md#switching-playable-levels-in-hills). The near level loads first. The window, worker, stream and flat floor mesh remain shared. Each published ticket owns a separate static collision world. The floor aligns with the lowest placed model. Colliders use axis-aligned boxes. There are no navigation tiles in these levels.

| After settling | Active slot | Solid count | Gameplay serial |
| --- | ---: | ---: | --- |
| Initial near level | 0 | 2 | Record as N |
| Press L then 2, cancelling middle and reaching far | 2 | 4 | N + 1 |
| Press 2 without interruption | 1 | 3 | N + 2 |
| Return with 1 | 0 | 2 | N + 3 |

Require `hills_switch_available=true` for the interruption. Verify the cancelled ticket never appears in `hills_level`. The selection serial advances twice during interruption, while the gameplay serial advances once. Compare `hills_level.ticket` with the ready cell and `hills_solids` with the table. Check `hills_player` against the recorded spawn and floor before walking into the crate. Watch for an incorrect camera blend. In a separate failed-load capture, require that the last level stays playable until a successful retry. A mip swap must leave the gameplay serial unchanged. Follow old GPU charges to zero and compare the resident set on return.

## Following outdoor detail

Use `values` to match `prop_stream_bindings` with `prop_stream_cells` by slot. Inspect every registered slot, including evicted ones. Require `base == links` outside a ready group, `detail == links` in a ready group and zero missing or foreign bindings. `published_mips` lists the levels actually bound to the group's images in index order. The replacement image is separate until publication. For these maps, levels 0 through 4 mean 512, 256, 128, 64 and 32 pixels. A bound detail group can still be showing its starting 32-pixel image.

Move slowly through the [distance bands](../guide/streaming.md#stream-the-outdoor-routes), using distance from the previous route focus to the cell center. Compare the requested level, the pending image and the displayed levels. At fixed positions allow the uploads to settle. Crossing a band quickly or losing one of the nine available slots can skip a level. Confirm the visual result separately at seams and on reversals.

## Measured routes

Base revision 203ab601, session 1, Apple M5. Window harness, full display, Metal, High, clock factor 1, release build. The tool is `tools/stream_route.py`. The raw runs stay under `out/streaming-09/` on the build machine.

| Scenario | Result | Snapshots | Counted frames | Largest combined payload | Ceiling | Largest copies per update | Ceiling | Dropped tiles | Attributed frames over 33.3 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hills-levels | RESULT PASS | 144 | 1195 | 7255832 | 58720256 | 262144 | 262144 | none | 0 |
| hills-levels-one-worker | RESULT FAIL 1 | 149 | 1035 | 7255832 | 58720256 | 262144 | 262144 | none | 2 |
| hills-failure | RESULT FAIL 1 | 94 | 574 | 7255832 | 58720256 | 262144 | 262144 | none | 3 |
| hills-displays | RESULT FAIL 1 | 302 | 2081 | 8657088 | 58720256 | 262144 | 262144 | none | 13 |
| forest | RESULT FAIL 1 | 505 | 2134 | 21836120 | 250488392 | 1994676 | 3073716 | 0 | 769 |
| mountains | RESULT FAIL 1 | 146 | 718 | 23617664 | 261892008 | 2069444 | 9835476 | 0 | 268 |

All routes were measured under load. The stutter verdict is **under load, not an acceptance**. The table preserves the raw H2 failures. The other checks passed on every route, including the interrupted level change and the missing-file retry. Forest kept 1,415 collision solids. The Hills probes stopped 2.75 m from spawn. The Forest count alone cannot establish contact with individual props.

Repeat on an idle machine with the following command.

```sh
python3 -I tools/stream_route.py run-all --bin out/streaming-09/bin --out out/streaming-09/session-2
```

The picture checks used separate player-camera replays of the recorded inputs so that inspection frames stayed out of the timed runs. The pictures in `session-1/pictures/` show sampled positions and cannot rule out flicker between captures.

- In Forest, did a ground tile or a prop disappear, flicker or show a wrong texture? **No** (answered by Codex).
- In Mountains, did a ground tile or a prop disappear, flicker or show a wrong texture? **No** (answered by Codex).
