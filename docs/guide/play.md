# Rules of play

## A tactics game on a grid

All of these use one `interfaces.Grid`. A cell is a number: its row times `grid.cols`, plus its column.

| What you need | Call |
|---|---|
| Flat ground | `interfaces.FlatGround` for the camera rig and each module that asks for a terrain |
| The cell under the mouse | `app.renderer.view.ground_cell(mouse_x, mouse_y, grid)`, after `begin_scene`. The mouse is in window pixels, as in `app.input` |
| Walls and units in cells | `pathfinding.TileGrid`: `set_blocked`, `set_occupant`, `clear_occupant` |
| The cells that a unit can reach | `pathfinding.FlatMovementRange`: `begin`, `expand` until `is_done`, then `cells` and `find_path` |
| A unit on its path | `PlannedPath.point_at(distance)` |
| Fog of war | `fog_of_war.TileVisibility.update`, then `app.renderer.fog.set(grid, level)` |
| A clear shot | `fog_of_war.has_clear_line` |
| Cover and hit chance | `combat.grid_cover`, `combat.ModifierSum`, `combat.PercentRoll` |
| Coloured cells | `indicators.AreaRenderer` and `indicators.draw_area_outline`, in the scene pass |
| Where and when an attack lands | `effects_view.GroundAreas`, see [marked areas](picture.md#marked-areas-on-the-ground) |
| The unit under the pointer and the active unit | `ModelInstance.outline` |
| Damage texts and health bars | `world_markers.FloatingTexts` and `world_markers.draw_health_bar` |
| Damage texts and health bars | `world_markers.FloatingTexts` and `world_markers.draw_health_bar`. `add_amount` adds the number to the one that still shows at that place |
| Clicks that belong to the HUD | `is_pointer_over` of `hud.Screen` and `turns_screen.Screen` |
| Sounds with no recordings | `game_audio.PrototypeSound.sound_effect(.Shot)`, for `Setup.add_sound` |

- The outer cells of a `TileGrid` are always blocked. Make the grid one cell larger on each side.
- The start cell of a movement range is always allowed, also when it is blocked.
- Set `NavAgent.unit_id`, so that a unit does not block itself. Other units block the movement range, but `Pathfinder` takes units as obstacles instead.
- A fog level of 0 is clear, and 1 hides everything. The fog darkens models only. Hide the units in it with `is_visible`.
- `AreaRenderer` needs the shader file `area_fill` and `indicators.shader_header()`.
- `hud.Screen.reserve(rect)` keeps the HUD out of an area, for example out of `turns_screen.Screen.areas`. Call it in each frame before `update`.
- `samples/tactics` does all of this.

## From a grid to a route

See `samples/ai_planning/route.blood`. A tile grid estimates how far the rover can go. Its navigation mesh checks the route for the rover’s width. Create `let obstacles = world_navigation.WorldSources.new()` once, then call `obstacles.sync(world)` when a solid changes. Pass `obstacles.sources` and `world.ground` to `mesh.update`. The ground can be a landscape. When its heights change, call `obstacles.sources.mark_changed(bounds)` for the affected area. With a tile budget, check `mesh.waiting_tiles()` before relying on the whole map.

For a building, `world_navigation.StructureSources.add` takes its collision structure, a wall width and a floor thickness. Keep the handles it returns. Call `sync_damage` after a wall falls and `remove` when the building goes away. Supply moving doors as world solids. Tunnel centre lines need a cutout in the terrain and their own walkable surface.

## Running a plan with a behavior tree

In `samples/ai_planning/run_plan.blood`, the planner chooses an order for the work. The tree checks the battery before each action, reports the outcome and records why a step failed. The state for one rover belongs to its `Agent`. Several agents can share the same `Tree`.

1. Create the blackboard keys and a `TreeSpec<Action, Condition>`. Use `behavior_tree.NoCondition` when every check reads the board.
2. Add leaves with `spec.add`. A parent takes the indices of its children. Put its root index and name in `spec.trees`. The file form still accepts nested `child` and `children` nodes.
3. Build with `Tree.build` or read JSON with `Tree.load`. Start a step with `agent.begin_step`, then read `next_order` until it gives `.None`. Answer each test before asking for more orders.
4. For each start, keep the task until the action finishes, then call `report`. On a stop, cancel the work. A late report returns false. Use `start_trace` before the first step and `trace_text` to inspect the run.

## Coordinating lookouts

[The rover survey](../../samples/ai_planning/survey.blood) plans cover with `squads.Formation.choose`. Pass the reachable cost from each rover and a visibility query. The first rover takes the anchor role. Pass its claimed shelter and lookout to later calls so the other two can spread out on opposite sides. A missing position means the caller should hold that rover back.

Keep a single `squads.Coordination` for the assignment and one `behavior_tree.Agent` per rover. Call `begin` for active agents, handle each order and call `report` to queue a radio transmission. Advance the shared channel with `listen` once per step. The flankers wait in cover until the anchor’s message has finished. Reset the team for the next assignment.

## Workers and jobs

The game brings the type of a task, and a worker is a number.

```blood
@derive(Copy, Eq, std.Json) pub enum Task { Deliver { site: u64 }, Build { site: u64 } }

let board = jobs.JobBoard.new<Task>()
let reservations = jobs.Reservations.new<u64>()   // The key of a stock. Here it is the id of a building
let _ = board.offer(.Deliver { site }, 5.0, 3)    // Priority 5, at most 3 workers

// A worker with nothing to do. `score` is a function of the game, and .None means that the job cannot be done now.
if board.find_best({ job => score(job, position) }) is .Some(job) {
    if reservations.reserve_goods(worker, storehouse, 4, stored) { let _ = board.claim(job.id, worker) }
}

// The site is gone.
board.remove_where({ task => task.site() == site }, mut freed_workers)
for worker in freed_workers { reservations.release(worker) }
freed_workers.clear()
```

- `offer` with a task that is on the board already changes its priority and its limit. It adds no second job.
- `find_best` skips full jobs. Of two equal scores, the job that was offered first wins.
- `claim` answers false when the job is gone or full, or when the worker still has a job.
- `release` takes the worker off a job that stays open. Call it when the worker dies, too. `remove` ends the job for all its workers. Call it when the work is done.
- The board does not know the reservations. Release them for each worker that `release`, `remove` or `remove_where` sets free.
- `remove` and `remove_where` add to `freed_workers`. The game clears the list.
- `reserve_goods` answers false when the stock has too little that is not promised yet. `reserve_space` does the same for the space at the target.
- When the worker takes the goods, lower the stock and call `release_goods`. The space stays reserved until `release`.
- Both structs save themselves with `std.Json`.

## Buildings on a grid

```blood
let occupancy = grid_placement.Occupancy.new<u64>(grid)
let size = grid_placement.FootprintSize { cols: 2, rows: 3 }

let .Some(footprint) = size.centered_on(grid, hovered_cell, quarter_turns) else { return }
blocked_cells.clear()
if occupancy.can_place(footprint, { cell => tiles.is_blocked(cell) }, mut blocked_cells) {
    occupancy.place(footprint, building_id)
    for i in 0..footprint.cell_count() { tiles.set_blocked(footprint.cell(grid, i), true) }
}
let door = footprint.turned_cell(grid, 1, 3)   // Column 1, one row in front of the south side
```

- A quarter turn goes against the clock, seen from above. A door in the south then looks east. `Quat.from_rotation_y(footprint.yaw())` turns the model the same way.
- `Footprint.cols` and `rows` are those after the turn. Give a model the size from `FootprintSize`, and let its rotation turn it.
- `turned_cell` takes the column and the row before the turn. They may lie outside the footprint. It answers `.None` outside the grid.
- `centered_on` answers `.None` when the footprint does not fit into the grid.
- `can_place` adds each cell in the way to `blocked_cells`. The game clears the list. The function `is_blocked` is for water, rocks and doors.
- `place` stops the program when a cell has an owner. Ask `can_place` first.
- `Footprint.row_between(grid, from, to)` gives the straight row of a drag for walls, and `area_between` the rectangle. `centered_on` with each cell of the row makes one piece for each cell.
- Save the footprints of the buildings, and call `place` for each after a load. `Occupancy` has no save of its own.
- `samples/outpost` shows jobs, reservations and buildings together.

## Crowds, projectiles and waves

An action game with hundreds of enemies uses these parts. Make each of them once, and update them in the fixed step.

```blood
let flow = pathfinding.FlowField.new(tiles)
let crowd = crowds.Crowd.new(tiles.grid, 512)
let projectiles = combat.Projectiles.new(512)
let spawner = waves.WaveSpawner.new([waves.SpawnKind { weight: 8.0 }, waves.SpawnKind { cost: 5.0, first_wave: 3 }])
crowd.add(PLAYER_ID, player_position, crowds.AgentConfig { weight: std.f32.INFINITY, layers: PLAYER_LAYER })
crowd.add(enemy_id, position, crowds.AgentConfig { radius: 0.4, weight: 1.0, layers: ENEMY_LAYER })
```

One step of the game:

```blood
flow.update(tiles, [player_position])
crowd.set_position(PLAYER_ID, player_position)
for enemy in enemies { crowd.set_wanted_velocity(enemy.id, flow.direction_at(enemy.position).scale(enemy.speed)) }
crowd.update(seconds, { position, radius => place.push_out_of_solids(position, 0.0, radius) })
events.clear()
projectiles.update(world, crowd.index, mut targets, seconds, mut events)
```

- `FlowField` makes one search for all followers, so it is right for many units with the same target. `PathFollowers` is right for people with different goals. A flow field does not use links such as jumps.
- `FlowField.update` searches again when a target enters another cell or when a cell changes. A large map takes several steps, and the old field stays in use until then. `max_cells_per_update` limits one step.
- `NavAgent.half_width` is the clearance of a wide unit in cells. Make one field for each width.
- `FlowField.direction_at` is zero where no way leads to a target. `path_length` gives the way in metres, or `.None`.
- An agent moves towards its wanted velocity. `crowd.push(id, impulse)` knocks it back, and a heavy agent moves less. The push fades with `push_decay_rate`.
- For people who walk round each other in time, instead of pushing each other aside, choose steering: `crowds.CrowdConfig { steering: .Some(crowds.SteeringConfig {}) }`. Then call `crowd.steer(obstacles, seconds)` before each `crowd.update`. It runs on all workers, and the result does not depend on how many there are.
- `crowds.Obstacles.new(grid)` holds what a crowd walks round. Fill `obstacles.walls` once with `add_blocked_cells(cells)`, `add_mesh(navigation_mesh)` or `add(wall)` and then call `build`. Fill `obstacles.vehicles` and `obstacles.others`, such as the player, again before each step.
- With steering, `AgentConfig.priority` says who gives way: with 1 more than the other one an agent does not give way at all. On several floors call `crowd.set_feet_height(id, height)`, so that nobody gives way to people above or below.
- An agent with infinite weight stands where `set_position` puts it, and the others give way.
- `crowd.index` holds the agents with their ids after each update. For pickups or other points, make a `spatial_index.PointIndex`: `clear`, `add` for each point, then `build`. A search without `build` gives the old points.
- `find_in_circle`, `find_in_box` and `find_along_segment` replace the list that you give them. The radius of a point counts. The last argument picks layers, one bit for each side.
- Fire with `projectiles.fire(start, velocity, combat.ProjectileConfig { damage: 14.0, target_layers: ENEMY_LAYER }, .Some(PLAYER_ID))`. The owner and the targets share one kind of id, and a projectile never hits its owner. When the pool is full, `fire` returns `.None`.
- The world of the projectiles is any `interfaces.RayTest`. The targets are your `interfaces.Damageable`, and the ids of the index go into it. Give a dead target no parts, because it stays in the index until the next update. The radius of a point in the index must cover all parts of the target.
- `Projectiles.update` applies the damage. The events are `HitTarget`, `HitWall` and `Expired`. With `pierce_count: 2` a projectile goes through two targets and stops at the third.
- `crowd.save_state()` and `projectiles.save_state()` go into the save. `crowd.restore(saved, { id => config_of_kind(id) })` asks the game for the config of each agent. `projectiles.restore(saved)` keeps what each projectile has struck.
- For aiming with a stick, call `aim_assist.apply(crowd.index, from, direction, { id => can_see(id) })`. It turns the direction towards the target that is nearest to the aim. Multiply the turn speed of the aim by `turn_speed_factor`. `max_angle` is in radians.

Spawn like this:

```blood
spawner.advance(seconds)
while spawner.next_spawn(alive_count, area, mut random, { position, kind => is_free(position, kind) }) is .Some(spawn) {
    add_enemy(spawn.kind, spawn.position)
    alive_count += 1
}
if spawner.is_wave_over(alive_count) { spawner.begin_wave(waves.WaveConfig { budget: 40.0 }) }
```

- Call `begin_wave` once at the start. It counts `wave` up. Each spawn takes the cost of its kind from the budget.
- `waves.SpawnArea` is a box with a distance from `center`, mostly the player. With no free place, the spawner tries again in the next step.

## Quests

The game has an enum for its quests, one for the stages and one for what counts. All three derive `Copy, Eq, std.Json`. The JSON file uses the same names. A fourth type is a reward, for example `@derive(Copy, std.Json) struct Reward { coins: u64 }`. A game without rewards takes `quests.NoReward`.

```json
{ "LostCoins": { "title": "Lost Coins", "stages": {
  "Search": { "text": "Mara lost her coins.", "objectives": [{ "goal": "Coin", "text": "Find the coins", "count": 5 }], "next": "Report" },
  "Report": { "text": "Mara waits.", "objectives": [
    { "goal": "ReturnedCoins", "text": "Give the coins back", "next": "Returned" }, { "goal": "KeptCoins", "text": "Keep the coins", "next": "Kept" }] },
  "Returned": { "text": "Mara has her coins.", "rewards": [{ "coins": 20 }] },
  "Kept": { "text": "Mara is angry.", "failure": true } } } }
```

```blood
let quest_log: quests.QuestLog<QuestId, StageId, Goal, Reward> = quests.QuestLog.load("quests.json")?
let _ = quest_log.start(.LostCoins)
let _ = quest_log.report(.Coin)   // Counts in each active quest that waits for it
quest_log.update(app.steps.seconds)   // In each fixed step, for the time limits
for event in quest_log.take_events() {
    match event {
        .ObjectiveCounted { count, needed, .. } => show_notice("$count of $needed")
        .Completed(quest, ending) => for reward in quest_log.quest(quest).stage(ending).rewards { coins += reward.coins }
        _ => ()
    }
}
```

- An objective also takes `optional` and `hidden`, a quest takes `requires` with a list of quests. A hidden objective shows only when its stage begins.
- `QuestLog.new` takes quests from code. It cannot fail: the program stops when the code defines a wrong quest. Give it a local with its whole type, `let jobs: Vec<quests.Quest<QuestId, StageId, Goal, Reward>> = [...]`.
- `"time_limit": 90` gives a quest 90 seconds from its start. `time_left` is for the clock on the screen. Without time left, the quest gives `TimeExpired` and then `Failed`.
- `"repeatable": true` lets `start` begin a quest again after it ended. `can_start` answers for a job board, and `completion_count` says how often the player did it. One time is enough for the quests that require it.
- `rewards` belong to a stage, so each ending can have its own. The quest log only holds them, and the game gives them.
- Loading fails for an unknown name, a missing text, a stage that nothing leads to and a stage without a way to an ending.
- Only the present stage counts. If the player can have the things before, call `set_count` with the number that they have when the event `StageReached` comes. `set_count` can also lower a count.
- The last stage gives `Completed` or `Failed`, and no `StageReached`.
- `for_each_objective` gives the objectives that the player may see, for a tracker.
- The program stops when it asks for a quest that is not in the file.
- `save_state` and `restore` hold the progress. `restore` gives no events.

## Thoughts

`thoughts` brings short thoughts of the player's character from a file: by the ground, the hour, an event, a thing in sight or a condition. [The module page](../modules.md#thoughts) describes the file, and the editor has a page for it. The game loads it with its own names, so that a wrong name stops the start:

```blood
let mind = thoughts.Thoughts.load("assets/thoughts.json", thoughts.Names { surfaces: ["grass", "snow"], events: ["catch"], skills: ["keen"] })?
let offers: journal.Offers<u64> = journal.Offers.new()
let _ = mind.place_things("valley", names, places)
```

One step of the game:

```blood
let now = barks.Context { time: hours, position: .Some(hero), kind: .Some(ground), hour: .Some(hour), can_show: is_quiet }
mind.update(mut offers, now, ranks, { name => value_of(name) })
for event in events { mind.send_event(mut offers, event, now, ranks, { name => value_of(name) }) }
```

- `offers` holds the thoughts that wait for the player. `thoughts.keep` writes one into the journal, and `offers.refuse` crosses it out.
- `thoughts.last_open` gives the newest one for `hud.Banner`, whose `draw_styled` takes the look from the game.
- Save `mind.save_state()` and `thoughts.open_ids(mind.list, offers)`.

## Cutscenes

```blood
let harbor = cutscenes.Viewpoint { eye: math.Vec3.new(20.0, 9.0, 20.0), target: math.Vec3.ZERO }
let mara = cutscenes.Viewpoint { eye: math.Vec3.new(3.0, 1.8, 4.0), target: math.Vec3.new(0.0, 1.4, 0.0), fov: 30.0 }
let cutscene = cutscenes.Cutscene {
    duration: 9.0, return_duration: 1.5, bar_height: 0.1
    shots: [cutscenes.Shot { start: 0.0, duration: 5.0, from: harbor, to: mara }, cutscenes.Shot.still(5.0, mara)]
    fades: [cutscenes.Fade { start: 0.0, duration: 0.0, darkness: 1.0 }, cutscenes.Fade { start: 0.0, duration: 1.5, darkness: 0.0 }]
    events: [cutscenes.TimedEvent { time: 5.0, event: SceneEvent.Subtitle("My coins!") }, cutscenes.TimedEvent { time: 9.0, event: SceneEvent.StartQuest }]
}
player.play(move cutscene)
player.step(app.steps.seconds)                                       // In each fixed step
for played in player.take_events() { apply(played.event, played.is_skipped) }
let scene_view = player.view(game_camera, app.steps.fraction)        // In each frame, also when nothing plays
let _ = app.begin_scene(scene_view.camera)
```

- A shot moves from `from` to `to` within `duration` and then stays there. It lasts until the next shot starts. With `blend_duration` it blends from the picture before it, and without it is a cut. The first shot can blend from the camera of the game.
- `return_duration` blends back to the camera of the game at the end. With 0 it is a cut.
- The game draws the darkness and the bars. `bar_height` is a part of the height of the picture.
- `skip` gives all events that are left, in their order, with `is_skipped`. Change the world for each event, but show texts and play sounds only when it is not skipped.
- `restore` returns to the saved time and event cursor. It discards any events still waiting in the player. Apply events with `take_events` before saving if the game state must include their effects.
- At each of `confirm_times` the time stands still until `confirm`. A camera that moves at that moment stops too, so end the shot before it.
- Shots, fades, events and confirm times stand in the order of time and within `duration`. The program stops in `play` when they do not.
- `aim_item` and `aim_offset` of a viewpoint follow an item of the level. Pass its present place in the `targets` of `Player.view`. Without it the camera aims at `target`.
- `shake` and `shake_speed` of a viewpoint shake the camera, in meters and in swings per second. Pass `app.canvas.accessibility.shake_scale` as the `shake_scale` of `Player.view`, so that the option of the player counts.
- A blend keeps the horizon level.
- `samples/short_story` shows quests, a cutscene and a talk together.
