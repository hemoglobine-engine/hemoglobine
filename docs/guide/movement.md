# Movement and physics

## A figure that jumps

```blood
let move_config = character_controller.MoveConfig {
    walk_speed: 6.0, run_speed: 6.0, turn_rate: .Some(16.0), momentum: .Some(character_controller.MomentumConfig {})
    air: character_controller.AirConfig {
        fall_gravity_scale: 3.9, release_gravity_scale: 6.3, max_fall_speed: 24.0, air_jumps: 1, late_jump_seconds: 0.1, early_jump_seconds: 0.12
    }
    slide: character_controller.SlideConfig { lies_down: false, steering: 6.0 }
}.with_jump(2.2, 0.42)
let hero = character_controller.Controller.new(start, move_config)
hero.ledge_config = .Some(character_controller.LedgeConfig {})

// In each fixed step.
world.move_solids(platform_poses)
let input = character_controller.Input { direction, jump: is_jump_pressed, jump_held: is_jump_held }
let event = hero.step(world.for_body(move_config), input, app.steps.seconds)
if hits_spring { hero.body.launch(math.Vec3.new(0.0, 14.0, 0.0)) }
```

- `with_jump(height, seconds_to_top)` sets the speed of a jump and the gravity on the way up, in metres and seconds. Each gravity scale multiplies `MoveConfig.gravity`.
- `release_gravity_scale` works while the body rises and `jump_held` is false. It makes a short press a low jump. Below `rise_gravity_scale` it does nothing.
- `jump` is true only in the step in which the player presses the key. `late_jump_seconds` lets him jump after an edge, and `early_jump_seconds` keeps a press until he lands.
- Without `momentum` the body has its full speed at once, and a jump stops in the air when the player lets go of the direction.
- `launch` adds a speed in metres each second. Use it for a spring or a blast.
- `Input.acceleration` is wind or a lift, in metres each second squared. An upward one above the gravity raises the body from the ground.
- `MoveEvent` says when the body jumps, jumps in the air, hits its head, lands or grabs a ledge.
- `foot_radius` is how far the middle of the body can stand past an edge.
- A body that falls or jumps against an edge grabs it when `ledge_config` is set and the player steers at it. The jump key or the direction takes it up, and the opposite direction lets go. `is_hanging` and `ledge_climb_progress` are for the animation.
- A body slides on a solid that is steeper than `static_world.Config.max_slope`. With `lies_down: false` it stays on its feet, can jump, and takes its speed along.
- `CharacterBody.step` does all of this but the ledges. `advance` moves only along the ground.

A body with `turn_rate` gains speed on a path, rounds the corners and slows for a sharp turn and for the end. It stays on the path where the inside of a corner is not free. `corner_radius` is how far before a corner the turn starts. `MoveEvent.distance` always counts the length of the path.

A person of the game with an own position and an own path takes the same motion from `PathMotion`, without a `CharacterBody`:

```blood
let pose = character_controller.PathPose { position: person.position, facing: person.facing, next_index: person.next_index }
let config = character_controller.PathMoveConfig { speed: 1.4, turn_rate: 12.0, corner_radius: 0.3 }
let step = person.motion.follow(corridor, path, mut pose, config, dt)
```

- The game implements `PathCorridor`. `is_corner_free` says whether the person can cut a corner, and `PathCorner.is_free` answers it from an `Environment`. `is_crossing` marks a part of the path that he jumps or climbs: `follow` ends exactly on its first point.
- `PathCenterLine` never cuts a corner.
- `PathStep.length` is the length along the path.
- `PathMotion.update` changes only the speed and the facing. Use it when the game moves the person itself.
- Call `PathMotion.stop` when the person stands still or the game moves him.
- A lower `turn_rate` makes a heavy body: it also gains and loses speed more slowly.

### Platforms, belts and volumes

```blood
let lift = world.add_solid(static_world.Solid.floor(min, max, 0.0, 0.2))
let belt = static_world.Solid { surface_velocity: math.Vec2.new(2.0, 0.0), ..static_world.Solid.floor(belt_min, belt_max, 0.0, 0.2) }

// In each fixed step, before the bodies.
world.move_solids([static_world.SolidPose { solid: lift, position: lift_position, yaw }])

let coins = static_world.TriggerVolumes.new([static_world.TriggerVolume { shape, value: Pickup.Coin }])
for event in events {
    if event.change == .Entered && coins.values[event.volume] == .Coin { coins.set_enabled(event.volume, false) }
}
```

- Call `move_solids` once in each step with all solids that move. A solid that is not in the list stands still in this step.
- `position` is the middle of the lower side of the solid, and `yaw` is as for `Solid.box`. `solid_pose` answers the present one. `place_solid` moves a solid and carries nobody, for example after a load.
- A body rides on its floor, turns with it, and takes its speed into a jump. `CharacterBody.floor_velocity` is that speed.
- Each query looks at every solid that has moved, so keep them to some dozens.
- Crates of `rigid_bodies` meet a solid where it is now, but they do not ride on it.
- A volume that is off or has moved away sends `Left`. `set_position` takes the middle of its lower side.
- `TriggerTracker.reset(who)` forgets where a body was and sends no events. Use it after a jump to a checkpoint.
- For wind, add the values of all volumes for which `tracker.is_inside(who, volume)` is true, and give the sum to `Input.acceleration`.

## Crates, balls and barrels

```blood
let bodies = rigid_bodies.RigidBodies.new()
let crate = bodies.add(rigid_bodies.BodyConfig { shape: .Box { width: 1.0, height: 1.0, depth: 1.0 }, position: math.Vec3.new(0.0, 3.0, 0.0), mass: 25.0 })
let hits: Vec<rigid_bodies.Hit> = []

// In each fixed step. `world` is a static_world.StaticWorld.
hits.clear()
let pusher = rigid_bodies.Pusher { position: feet, velocity }
let free_place = bodies.push(pusher, app.steps.seconds)
bodies.step(world.ground, world, app.steps.seconds, mut hits)

// In each frame.
let pose = bodies.pose(crate, app.steps.fraction)
app.renderer.instances.update(instance_of_crate) { mut instance =>
    instance.position = pose.position
    instance.rotation = pose.rotation
}
```

- `position` is the middle of the shape, as for the shapes of the renderer. The height of a cylinder and of a capsule lies along its y axis. Turn it with `rotation` to lay it down.
- `push` moves what is in the way of a character. It gives back where the character then stands. Set the position of the character to it, or the character walks into heavy bodies.
- `apply_impulse` hits a body at a point, and `explode` throws all bodies in a radius. Both take newton seconds: an impulse of 50 gives a body of 25 kg a speed of 2 m/s. A blast goes through walls.
- A `Hit` tells how fast two things met, for a sound. A body that rests or slides gives none.
- A pile that is still for half a second falls asleep and costs almost nothing. A touch wakes it. After a change of the world, such as an open door, call `wake_area`.
- A fast body does not go through a wall or the ground. Between two bodies a very fast small one can still slip through.
- Call `step` only with fixed steps. The same calls give the same result.
- `save_state` holds all bodies, and saved handles stay valid. A pile that was awake can settle a little differently after a load.
- The numbers in `rigid_bodies.Config` are in metres, kilograms and seconds. The mass of two bodies that touch should differ by less than 20 times.
- `add_moving_solid` adds a solid that the game moves: a lift, a door, the bed of a truck. It carries and pushes bodies, and no body moves it. Call `move_solid` with its new pose before each `step`. Use `set_pose` for a jump to another place. It goes through the ground and through other moving solids. For a loose load in a truck, make one moving solid for each board of its bed.
- `samples/crates` shows all of this but the save and the moving solids. `samples/driving` has those.

## A car to drive

`samples/driving` shows all of this section but the water, the traffic and the rig: a van made of boxes, a load of crates, a ramp, a chase camera and headlights.

```blood
let kind = vehicles.Kind { hull, mass: 1700.0, wheels: move wheels, steering, drive, ground_types: move ground_types, seats: move seats, lamps: move lamps }
let van = vehicles.Vehicle.new(0, start, 0.0, 1.0)
van.prepare(kind, 0.0, true)          // Full health, the fuel and the key.

// `world` is a static_world.StaticWorld. `traffic` and `people` are lists that the game fills before each step.
let road = vehicles.StaticRoad { world, traffic, people, own_vehicle_id: 0, wetness: 0.0 }
van.settle(kind, road, start_height)  // Once, before the first step and after each `teleport`.

// In each fixed step.
let drive_event = van.step(kind, road, vehicles.DriveInput { throttle, steer, handbrake }, seconds, seconds)

// In each frame.
let pose = van.pose_between(app.steps.fraction)
let body = pose.body()
let position_of_part = body.to_world(center_of_part)   // Its rotation is body.rotation.
let wheel = body.wheel(kind, pose, road, van.level, 0)  // `position` and `rotation` of one wheel.
```

Axes and angles:

- A vehicle looks along +x at angle 0, and the angle grows from x to z: `atan2(direction.y, direction.x)` of a ground direction. A model that looks along +x needs `Quat.from_rotation_y(-angle)`.
- In the space of a vehicle x is ahead, y is up and z is to the right. 0 is on the ground under its middle. `Kind.wheels`, `seats` and `lamps` use this space.
- The two parts of `Seat.exit_offset` are ahead and to the left.
- A wheel turns around its z axis. The cylinder of `flat_renderer` stands along y: multiply the rotation of the wheel by `Quat.from_rotation_x(PI / 2)`.

The ground:

- `StaticRoad` drives in a `static_world.StaticWorld`. It drives on floors and ramps, over and under bridges, and all other solids stop it. What stands less than `step_height` over the ground does not stop it.
- `OpenTerrain` needs only a ground and lists of boxes. For any other world, answer `vehicles.Environment` yourself. `docs/modules.md` lists its methods.
- `Kind.ground_types` holds one `GroundType` for each number that `SurfaceKinds.kind` gives. For a floor the number is the `material` of its solid. `grip` counts on dry ground, and `wet_grip` multiplies it as far as `wetness` goes from 0 to 1.
- `DriveConfig.max_drop_height` is the highest edge that a vehicle drives down. Set it above the end of each ramp that it should jump from.
- Water that is deeper than `Kind.water.max_wading_depth` stops the engine with the fault `Drowned`. The engine does not start before the vehicle is out of the water.

Driving:

- Each axle holds the vehicle up to its grip. Beyond that it slides, and `Pose.side_speed` and `Pose.slip_angle` tell how much. `DriveEvent.front_slip_speed` and `rear_slip_speed` are for the sound of the tires, smoke and marks.
- `handbrake` locks the rear wheels. `Kind.tires` sets how a slide feels, and `counter_steer` is the help that the player gets. `tires.can_slide: false` keeps a vehicle on its line. Motorcycles and tracked vehicles never slide.
- `parking_brake` is on at the start. The game sets it to false when someone drives. Without it a vehicle rolls down a slope. `Occupant.leave` sets it again.
- A hit takes away only the speed into the obstacle. `DriveEvent.hit_speed` is that speed, and `DriveEvent.impact` also has the place, the direction and the impulse. `hits.can_glance: false` stops the vehicle at each hit.
- A vehicle that is stuck stays where it is. `drive.can_teleport_when_stuck: true` puts it beside the obstacle after a moment, for vehicles that no player watches. `DriveEvent.has_teleported` reports it.
- `Vehicle.velocity` gives the velocity in the world. `Vehicle.teleport` puts the vehicle at another place at rest.

Two vehicles share a hit by their `Kind.mass`. `Fleet.step` gives the other vehicle its part. Call `Fleet.collect_obstacles` before the step of each vehicle, or one hit counts twice. Without a `Fleet`, fill `traffic` with `Vehicle.moving_obstacle`, and give `DriveEvent.impact` to `Vehicle.receive_impact` of the vehicle with the id `impact.vehicle_id`.

Getting in and out: `vehicles.Occupant` is one person, with the states `Outside`, `Entering`, `Seated` and `Leaving`.

- `enter` and `leave` start the way, and answer false when the vehicle is too fast. `Occupant.step` runs in each fixed step and gives the state when it changes. Seat 0 is the driver: the engine starts when they sit and stops when they leave.
- `Vehicle.find_exit` finds a free place beside the vehicle.
- For several people in one vehicle take `Rider` and `Vehicle.update_riders`.

Lamps: `Vehicle.collect_lamp_beams` gives the place and the direction of each lamp that is on. Head lamps are on only while the engine runs and `is_dark` is true. Make a `lighting.Light` of each beam:

- `app.renderer.lights.add_dynamic` holds for one picture. Call it in each frame, before `app.present`.
- `cone_angle` is half of the cone, in radians. 0 gives a light without a cone. `range` is in metres. `color` is linear and can go above 1.
- Lights show only when the sky is dark. The renderer shows 12 lights, and only the 2 nearest dynamic ones throw shadows.
- `owner_id` is the `owner_id` of the model instances of the vehicle, so that its own body does not shade its lamps.

A driver without a player: `Driver.step` follows a path and gives the input and a `DriverState`. A state that starts with `Needs` waits for the game.

| State | Who acts | How it ends |
|---|---|---|
| `Driving` | The driver | At the end of the path, or when the vehicle does not get ahead |
| `StartsReversing` | The driver. It shows for one step | `Reversing` follows |
| `Reversing` | The driver | After `reverse_duration`, with `NeedsPath` |
| `NeedsPath` | The game: find a new path from here. It shows for one step | The driver follows the path that it gets, also the old one |
| `WaitsForPerson` | The driver. A person is in the way, with `yields_to_people` | When the person has gone |
| `Arrived` | The game: give a new path and set `next` to 0 | With a new path |
| `NeedsReset` | The game: move the vehicle, or leave it there. It has reversed `max_reverse_count` times | With `Driver.reset`. Until then the vehicle gets no throttle |

A rig for `vehicles_view`: `N` counts from 0.

| Part | Bone | Clip |
|---|---|---|
| Body | `p_body` | `pitch`, `roll`, and `lean` for a motorcycle |
| Wheel `N` of `Kind.wheels` | `p_wheel_N` | `spin_N`, and `susp_N` for its spring |
| Door `N` of `Seat.door_index` | `p_door_N` | `door_N` |
| Fork | `p_fork` | `steer` |
| Crank of a bicycle | `p_crank` | |
| Trailer | `p_hitch` | `hitch` |

`p_body`, `pitch`, `roll`, and the bones and clips of the wheels and doors must be there, but `susp_N` can be missing. All others can be missing too.

## Things to use

Give each thing that the player can use an `interaction.Target`: a `kind` of your own, a place, a size and a height. This is a door, an item and a person from `samples/room`:

```blood
@derive(Copy, Eq) enum Interactable { Door, Barrel, Ida }

let targets = [
    interaction.Target { kind: Interactable.Door, position: math.Vec3.new(-1.4, 0.0, 2.41), half_size: math.Vec2.new(0.49, 0.03), height: 2.1 }
    interaction.Target { kind: Interactable.Barrel, position: math.Vec3.new(3.55, -0.15, 2.35), half_size: math.Vec2.new(0.3, 0.3), height: 0.84 }
    interaction.Target { kind: Interactable.Ida, position: math.Vec3.new(-1.0, -0.15, -4.4), half_size: math.Vec2.new(0.22, 0.22), height: 1.75 }
]
let interactor = interaction.Interactor { position, foot_height, look_direction }
let best_index = interaction.find_best_target(interactor, targets, .None, 1.6, { i => match targets[i].kind {
    .Door | .Ida => .Some(0)
    .Barrel => if apples_in_barrel > 0 { .Some(1) } else { .None }
} })
if best_index is .Some(i) { use_thing(targets[i].kind) }
```

- The last argument gives the rank of the thing at index `i`. Rank 0 wins over rank 1, also when the thing of rank 1 is nearer. The highest rank is 15.
- Between things of the same rank the nearest one wins. A thing in the look direction counts as half a metre nearer. `Interactor.facing_bonus` changes that.
- The rank `.None` means that the player cannot use the thing now. Here the barrel is empty.
- `find_best_target` returns the index in `targets`, or `.None` when nothing is in reach. The number 1.6 is the reach in metres.
- `position` is the middle of the bottom of the thing. `axis` is the direction of `half_size.x` on the ground.
- A target with a `building_id` can be used only when the third argument is the same id. So nobody uses the sofa through the wall.
- `raycast_targets(targets, ray, max_distance, building_id)` returns the index and the distance of the first target on a ray. Make the ray with `View.screen_to_ray`. It does not know the reach, so check `interactor.distance_to(target, reach)`.
- `samples/room/interactions.blood` asks the ray first and then the nearest thing. The targets come from `metadata/interaction` in `room.tscn`.
