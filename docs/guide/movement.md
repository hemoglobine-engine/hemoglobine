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
- `world.set_walk_bounds(min, max)` gives a `StaticWorld` a limit on the floor plan, and `world.remove_walk_bounds()` takes it away. The whole width of a body stays inside, on the ground and in the air, and it slides along the edge as along a wall. A body outside comes in with its next step. On an axis where the limit is narrower than the body, it stands in the middle. `has_room` and `can_stand` refuse places outside. The walker of game rules follows the same rule at the edge of its field. Try `samples/hills/run.sh --jump`.
- `body.fingerprint()` and `hero.fingerprint()` give the whole state as one number. See [Comparing a character between two runs](#comparing-a-character-between-two-runs).

The walking body sweeps each horizontal move to the first blocking side, then sweeps the remaining distance along that side. This also applies to pushes, paths, slides, currents and rule walkers. A rise within step height is checked at the foot radius. The body stays on the lower support if the rise would push its head into a ceiling. A high step blocks at the body radius. Custom `Environment` implementations with obstacles should supply `sweep` for continuous collision detection and keep `push_out` for overlap recovery. The sweep takes a unit direction and a distance in metres. In an empty environment its default returns `.None`.

### Contact classes

`MoveEvent.contacts`, `CharacterBody.contacts` and the rule walker's `Moved.contacts` hold the first four distinct contacts of the last step. Read `items[0]` through `items[count - 1]` in encounter order. Each item gives a unit `normal` pointing away from the surface and its `id` in the world, or `.None` on terrain. The sweep records sides and steps as it reaches them. The controller also records overlap corrections deeper than 0.1 mm, head impacts and the final supporting floor.

The `kind` is `.Ground` on flat support, `.Slope` up to the world's walkable limit, `.Steep` above it, `.Ceiling` from 30 degrees downward and `.Wall` on the remaining sides. Room and Hills publish `player_contacts` for the harness's `values` command. In a game, call `app.publish("player_contacts", moved.contacts.report())` while `app.has_harness()` to expose the same ordered list.

`MoveEvent` and the rule walker's `Moved` also answer two questions about the step:

- `hit_wall` is true while a wall, a step that is too high, ground that is too steep, the edge of a rule level or a limit from `set_walk_bounds` blocks the body. A step that the body climbs leaves it false, unless a wall stands behind the step.
- `hit_head` is true when a ceiling stops a jump or step, or when a sideways move meets a thing that hangs down in front of the upper half of the body. A step blocked by a ceiling also sets `hit_wall`.

```blood
let moved = state.guard.step(world, movement, input, seconds)
if moved.hit_wall { state.bump_count += 1 }
```

### How deep a body sticks

`world.for_body(move_config, body_height).penetration(feet)?` returns the deepest overlap of the standing body with a solid or with the ground, in metres. Ask it at any place, also before the next step pushes the body out. A body that stands free or touches a wall gets 0, apart from rounding. A step that the body can climb counts only as far as its top lies above the feet. The question moves nothing. A size or a place that no body can have fails with `static_world.BodyError`, whose `message` names the problem. Room and Hills publish the depth as `player_penetration`.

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
- A solid that has moved costs a question no more than one that stands still. Each move of more than a few centimetres changes the index, so do not list solids that stand still.
- Crates of `rigid_bodies` meet a solid where it is now, but they do not ride on it.
- `world.nearest_point(id, at)` gives the point of one solid that is nearest to `at` on the floor plan, for example the spot on a wall for a hand. Beside a flat side it lies straight across, and beyond a corner it is the corner. For a point inside the solid it is that point itself. `Collider.nearest_point` answers the same for one shape. Try `samples/crates/run.sh --wall-point`.
- A volume that is off or has moved away sends `Left`. `set_position` takes the middle of its lower side.
- `TriggerTracker.reset(who)` forgets where a body was and sends no events. Use it after a jump to a checkpoint.
- For wind, add the values of all volumes for which `tracker.is_inside(who, volume)` is true, and give the sum to `Input.acceleration`.

### Comparing a character between two runs

`CharacterBody.fingerprint` turns a character into one number of 64 bits. The same state always gives the same number, and a change in the last bit of any one covered value gives another one. Taking it changes nothing.

| Covered | Values |
| --- | --- |
| Place and speed | Position, foot height, facing, all speeds, the speed of the floor, pushes, distance walked |
| Ground | If the body is in the air, and for this floor and the one before: height, tilt and the solid that it belongs to |
| Jump | Vertical speed, highest point, air jumps used, both time windows for a late or an early jump |
| Slide | State, times, speed, start height and the lock |
| Path | All points, the next one, waiting, the time without progress, the corner that the body rounds |

It leaves out what only the picture reads: the place and foot height before the last step, and the phase and weight of the stride. It also leaves out `contacts`, the list of what the last step touched, because each step empties it first. `Controller.fingerprint` adds the jump, climb or ledge that the body is in, and the settings of the controller. `CharacterBody.step` takes its settings from the game, so a game that changes them during a run must compare them itself.

Both numbers come from `visit_state` in `modules/physics/character_controller/visit_state.blood`. When you add a value that a later step reads, add it there.

Room and Crates print the number after each fixed step of a script. Two runs with the same script on the same build and Mac give the same lines:

```sh
cd samples/room
./out/room --script "keys W 2; keys D 1 run; wait 1" --character-fingerprint 2>first.log
./out/room --script "keys W 2; keys D 1 run; wait 1" --character-fingerprint 2>second.log
diff <(grep '^character ' first.log) <(grep '^character ' second.log)
```

## A character with clothes

The body, the clothes and the clips of the engine lie in `engine/assets`. When you make the app of your game, add `engine/assets` to its files, so that the app bundle holds it too.

Load the character once. It needs no model group:

```blood
let assets = "engine/assets"
let human = armature.Skeleton.load("$assets/skeletons/humanoid.json")?
let body_mesh = character_mesh.BodyMesh.load("$assets/bodies/human.mesh", human)?
let features = character_mesh.Features.load("$assets/bodies/human.features.json", human)?
let wardrobe = character_mesh.garments("$assets/clothes/clothes.json", human, body_mesh)?
let outfit: Vec<u64> = []
for i in 0..wardrobe.len() { if ["field_jacket", "trousers", "boots"].any({ name => name == wardrobe[i].data.name }) { outfit.push(i) } }
let character = character_mesh.Character.new(human, body_mesh, features, character_mesh.Shape {}, wardrobe, outfit)?
let model = app.renderer.character_draws.add(app.renderer.gpu, character)
app.renderer.characters.push(character_renderer.CharacterInstance { model, matrices: [] })

let animations = animation.AnimationSet.load(human, "$assets/animation/built", "$assets/animation/humanoid.masks.json", "$assets/animation/humanoid.states.json")?
let animator = animation.Animator.new(human, animations)
let foot_ik = animation.FootIk.new(human, animation.FootIkData {})
let camera_anchor = animation.CameraAnchor.new(animation.CameraData {})
let pose = human.rest_pose()
let world_pose = human.rest_pose()
let foot_probes: Vec<math.Vec3> = []
let foot_grounds: Vec<animation.FootGround> = []
```

The game owns `position`, `velocity` and `yaw`. In each rule step it moves them, then it poses the body:

```blood
let (sine, cosine) = std.f32.sin_cos(yaw)
animator.parameters.set_number("velocity_x", velocity.x * cosine - velocity.y * sine)?
animator.parameters.set_number("velocity_y", -velocity.x * sine - velocity.y * cosine)?
animator.parameters.set_number("speed", velocity.length())?
animator.parameters.set_bool("grounded", true)?
animator.step(human, animations, app.steps.seconds)
human.apply(animator.output(), mut pose)

let root = armature.Transform { p: position, q: math.Quat.from_rotation_y(yaw) }
foot_ik.probes(pose, root, mut foot_probes)
foot_grounds.clear()
for probe in foot_probes { foot_grounds.push(animation.FootGround { height: level.ground_height(probe.x, probe.z), normal: math.Vec3.Y }) }
foot_ik.step(human, mut pose, root, foot_grounds, animator.planted, 1.0, app.steps.seconds)
camera_anchor.step(human, pose, app.steps.seconds)
for i in 0..pose.global.len() { world_pose.global[i] = root.mul(pose.global[i]) }
```

In each frame it gives the pose to the renderer. `rig` is a `camera_rig.Rig.new_third_person(camera_rig.Config {}, ground_position, heading)`, and `rig.rotate` turns it with the mouse or the stick:

```blood
character.matrices(world_pose, mut app.renderer.characters[0].matrices)
let target = camera_rig.FollowTarget { position: math.Vec2.new(position.x, position.z), foot_height: position.y, move_direction: velocity, steering: .Keys }
let view = rig.update(level, target, app.canvas.w, app.canvas.h, context.dt)
let _ = app.begin_scene(view)
```

For first person, the camera sits at the eyes and the head is hidden:

```blood
let back = camera_rig.backward_direction(rig.yaw, rig.third_person.pitch)
let view = camera_rig.camera_from_yaw(root.point(camera_anchor.at), back, rig.yaw, 0.62, 0.03)
app.renderer.characters[0].hidden_parts = character.head
```

- `level` is a struct of your game. `level.ground_height` is your own function. For the camera, `level` implements `interfaces.Terrain`, `interfaces.RayTest`, `camera_rig.ViewBounds` and `camera_rig.CollisionQuery`. `samples/animation/level.blood` shows all of them.
- `velocity` lies on the ground: its `x` is east and its `y` is south. The parameters `velocity_x` and `velocity_y` are the speed to the right and forward, as the body sees it.
- The names of the parameters come from `humanoid.states.json`. `crouch`, `fall_speed` and the trigger `jump` are there too. `animator.parameters.fire("jump")?` fires a trigger.
- `animator.play(animations, "upper_body", "smoke", animation.PlayOptions {})?` plays a clip over the walk.
- Keep the poses of the last two steps and show the pose between them with `app.steps.fraction`. Otherwise the body stutters on a fast screen.
- In third person, set `hidden_parts` back to 0. `animation.fit_view` turns the trunk and the arms with the camera, so that the hands show in first person.
- A rifle sling or a bag strap is an `animation.Strap.new(path, prop_shape, animation.StrapData {})`. `path` goes from swivel to swivel in the space of the prop, and its length is the length of the strap. `prop_shape` is a list of capsules in that space that the strap must stay out of. The strap is a chain of 12 points with fixed ends. Keep one `animation.StrapMotion` for each strap and call `StrapMotion.step` in each frame, with the place of the prop in the world, the limbs as `animation.StrapObstacle` capsules in the world and the frame time. The chain runs at 60 steps a second whatever the frame time is, and the picture shows it at the time of the frame. A limb pushes the strap and never jumps through it, and a strap that is caught slides along the limb. Up to 16 capsules count, those of the prop included. Each capsule must keep its place in the list, and a capsule with a radius of 0 is left out. `StrapMotion.links` has one transform for each point, in the space of the prop: bind the mesh to them as bones, with `Strap.points` as the rest pose and `Strap.nearest_link` for the weights. Call `StrapMotion.reset` when the strap appears: the next step puts it at rest outside all limbs, on the side it would hang to. `animation_check.strap_faults` reports a strap that passes through a limb or that is hidden.
- `samples/animation` does all of this, with jumps, stairs, props and four bodies.

## A character that animates itself

`character_animator` turns one request for each step into the finished pose. It plays the states and clips, turns the body in place, aims, looks, puts the feet on the ground and keeps hands and feet on their contacts. It works for people and for animals: an animal has only the parts that its skeleton and its files have.

Tell it where the ground is:

```blood
impl character_animator.Ground for Level {
    fn foot_ground(level: Level, probe: math.Vec3) -> animation.FootGround {
        animation.FootGround { height: level.ground_height(probe.x, probe.z), normal: level.ground_normal(probe.x, probe.z) }
    }
}
```

Load the files once. A name that the files do not have is an error here, and not later in the game:

```blood
let assets = "engine/assets"
let human = armature.Skeleton.load("$assets/skeletons/humanoid.json")?
let set = animation.AnimationSet.load(human, "$assets/animation/built", "$assets/animation/humanoid.masks.json", "$assets/animation/humanoid.states.json")?
let animations = character_animator.CharacterAnimations.new(human, move set, character_animator.Config {})?
let throw_stone = character_animator.Action { clip: animations.clip("throw_stone")?, slot: animations.slot("upper_body")? }
let body = character_animator.CharacterAnimator.new(human, animations, start, 0.0)
let request = character_animator.Request {}
let shown_pose = human.rest_pose()
```

In each fixed step, fill the request and call `step`:

```blood
request.position = position
request.velocity = velocity
request.facing = facing
request.stance = if is_crouching { .Crouch } else { .Stand }
request.actions.clear()
if throws { request.actions.push(throw_stone) }
body.step(human, animations, request, level, app.steps.seconds)
```

In each frame, show the pose between the last two steps:

```blood
body.output.pose_between(human, app.steps.fraction, mut shown_pose)
```

- An action plays as long as it stands in `request.actions`. Leave it out and it fades. Change its `serial` to play it again.
- A `Contact` holds a hand, a foot or a site at a place in the world. Give the place anew in each step, and the hand follows it. When the place is out of reach, the hand stays behind and no bone gets longer.
- With `root_motion`, an action moves the body. Read `body.position` after `step`.
- A `HeldProp` holds a prop with one hand or two. `animations.two_handed_prop` takes the places of the hands from a clip. When the prop of the game has another shape than the one in the clip, give the result and a `grip.Prop` with the shapes to `animations.fit_hold`: it lays both palms on the surface and closes the fingers until they touch. Do that once when the prop is loaded, it takes about 1 ms for each hand. In a step the fingers only take the stored angles. When the next hold has the same `id`, the hands go over to it.
- A hand that swings into a wall comes out of it along the normal of the wall, and the arm bends after it. Tell the animator the walls with the second method of `Ground`:

  ```blood
  fn find_walls(level: Level, center: math.Vec3, radius: f32, mut hits: Vec<interfaces.WorldHit>) {
      interfaces.WorldQueries.find_overlaps(level.world, .Sphere { radius }, center, interfaces.SOLID_LAYER, mut hits)
  }
  ```

  Without it no hand is moved, and a hand that touches nothing keeps its pose exactly. `body.output.hand_walls` has one row for each hand: `pushed`, the overlap of the clip in `depth` and what is left of it in `overlap`, in metres. The push changes the picture only: `body.position` and the next step know nothing of it. A hand that a `Contact` holds stays where the contact puts it. `body.keeps_out_of_walls = false` turns the push off and still measures `depth`.
- A weapon stays out of the same walls when its `HeldProp` has a `stick`, the rounded stick around it:

  ```blood
  rifle.stick = .Some(grip.Prop.load("$assets/props/rifle.json")?.stick())
  ```

  For a rigid part that extends beyond the stick, set `HeldProp.attachment` to a second `grip.Stick` in the weapon’s local coordinates. The Animation sample transforms the seated magazine from the trigger hand into rifle space. The two sticks move together and the reported overlap covers both.

  The smallest turn upward that clears the wall raises it, up to 83 degrees. When no turn is enough, or the arms cannot make it, the weapon is pulled back. Both hands keep their grips. `body.output.weapon_wall` tells the `choice` (`Free`, `Raised` or `PulledBack`), the overlap of the clip in `depth` and what is left of it in `overlap`, in metres. The choice is the target. During the raise, `push` includes the temporary clearance for the barrel and any movement along the wall that keeps the grips seated. Without `find_walls` or without a `stick` the weapon keeps its pose. `body.keeps_out_of_walls = false` turns this off as well.
- `body.output.events` has the events of this step, and `body.output.props` has the place of each held prop.
- `./run.sh --stress 60`, `--contacts 20` and `--states 4` in `samples/animation` print what slides and what breaks.

Hits, falls and deaths go through the same object. The body moves by physics until it is back on its animation:

```blood
body.push(human, chest, impulse)
body.go_limp(human, chest, impulse)
if body.lies_still() {
    let place = body.lying_place(human, animations, get_up, ground)
    body.get_up(place)
}
```

`push` is a shove that the body answers and recovers from. When it throws the hips more than half a meter off, the body falls. `go_limp` is a death or a knockout. For `get_up`, set the position and the facing of the request to those of `place`, and play the clip as an action from the same step on. While the body is limp, `Ground.touch_sphere` tells what it meets. Without your own version it knows only the height of the ground, so write one when the body must meet walls and furniture. `rigid_bodies.touch_solid` answers it for one solid.

A game chooses for each death. When the body dies in a recorded animation instead, `corpse_slide` keeps that fall as it is and moves only the body as a whole:

```blood
let slides = corpse_slide.Slides.new()
let fall = slides.add_fall(corpse_slide.Fall.new(clip, human, corpse_slide.find_marks(human))?)

// At the death. The hit has a direction along the floor and a speed.
let id = slides.start(fall, feet, yaw, corpse_slide.Hit { direction: math.Vec2.new(0.0, -1.0), speed: 2.4 })

// In each fixed step. `world` answers interfaces.WorldQueries, as static_world.StaticWorld does.
slides.step(world, app.steps.seconds)

// In each frame, for a body that does not rest yet.
if slides.find(id) is .Some(body) {
    corpse_slide.recorded_pose(clip, human, 1.0, body.seconds_between(fraction), mut recorded)
    human.place(recorded, body.root_between(fraction), mut shown)
}
```

The body slides on for 0.3 to 1.6 metres, from a speed of 1.5 to 3.4 metres a second. Up to eight marks stay outside of the walls and above the ground. `find_marks` takes the hips, the head, the hands, the heels and the toes from the skeleton, and a game may give its own. At a wall the body turns until it lies along it. On a slope or on stairs it tilts with the ground, by at most 20 degrees. After 0.25 seconds without motion `is_resting` is true for good: the body asks the world nothing more, and a game keeps its last picture. So a floor that goes away later does not move it. There is room for 48 bodies, and a new one takes the place of the oldest. Then `find` gives nothing for the old handle. `save` and `restore` keep the bodies in a saved game. The key K in `samples/animation` shows it.

## Crates, balls and barrels

```blood
let bodies = rigid_bodies.RigidBodies.new()
let crate = bodies.add(rigid_bodies.BodyConfig { shape: .Box { width: 1.0, height: 1.0, depth: 1.0 }, position: math.Vec3.new(0.0, 3.0, 0.0), mass: 25.0 })
let hits: Vec<rigid_bodies.Hit> = []

// In each fixed step. `world` is a static_world.StaticWorld.
hits.clear()
let pusher = rigid_bodies.Pusher { position: feet, velocity }
let free_place = bodies.push(pusher, app.steps.seconds)
figure.apply_separation(world.for_body(move_config, pusher.height), move_config, free_place)
bodies.step(world.ground, world, app.steps.seconds, mut hits)

// In each frame.
let pose = bodies.pose(crate, app.steps.fraction)
app.renderer.instances.update(instance_of_crate) { mut instance =>
    instance.position = pose.position
    instance.rotation = pose.rotation
}
```

- `position` is the middle of the shape, as for the shapes of the renderer. The height of a cylinder and of a capsule lies along its y axis. Turn it with `rotation` to lay it down.
- `BodyConfig.gravity_scale` multiplies world gravity for one body. It defaults to 1, including in older saves. Use 0 for weightlessness, 0.5 for half gravity or a negative value to rise. Nonfinite values count as 1. Try `samples/crates/run.sh --gravity`.
- `BodyConfig.locks` stops a body from moving along or turning around chosen axes of the world. All six switches are off by default, including in older saves. With `turn_x`, `turn_y` and `turn_z` a crate slides but never tips over. Movement locks keep the chosen coordinates of `Body.position` fixed under pressure, blasts, joints and moving solids. When the centre of mass of a hull or compound lies away from that origin, a free turn can move the centre of mass along a locked axis. The locked components of a velocity set by the game stay zero. `set_pose` can still move the body. A body with `move_y` rests on nothing, so level ground gives it no friction. Try `samples/crates/run.sh --locks`.
- `push` moves what is in the way of a character and returns a proposed horizontal position. Pass it to `CharacterBody.apply_separation` with the same environment and move settings used for `step`. This checks walls and steps and appends any new contacts to the body.
- `apply_impulse` hits a body at a point, and `explode` throws all bodies in a radius. Both take newton seconds: an impulse of 50 gives a body of 25 kg a speed of 2 m/s. A blast goes through walls.
- `add_force` pushes a body at its centre of mass in newtons, and `add_torque` turns it in newton metres about the axes of the world. Both act evenly through the whole next `step` and end with it, so call them before each step for a lasting push, such as a rocket or a propeller. Several calls before one step add up. Both wake a sleeping body. A solid that the game moves ignores them. A save keeps what waits for the next step. Try `samples/crates/run.sh --forces`.
- Two surfaces that touch mix their friction as the square root of the product, and their bounciness as the larger value. `Material.friction_rule` and `Material.bounciness_rule` choose another rule: `.Average`, `.Smaller`, `.Larger` or `.Product` of the two values. Give ice `.Smaller`, and it stays slippery under rubber. When both bodies choose, the rule of the one that was added first decides, also after a save. The level has `Config.world_friction_rule` and `Config.world_bounciness_rule`, and counts as added first. A chosen friction rule also mixes the rolling resistance. On the level, that of the body counts alone. Try `samples/crates/run.sh --mixing`.
- `Material.torsional_friction` brakes the spin of a body on the spot, such as a top. It works for every shape and is 0 by default. The brake grows with the pressure at the contact and with the distance from there to the centre of mass. It does not slow a ball that only rolls. Between two bodies the values mix by the friction rule, so without a chosen rule a body with 0 takes the brake away. On the level, the value of the body counts alone. `rolling_resistance` also brakes a spin on the spot, but only that of balls, capsules and cylinders. Set it to 0 to set the two apart. Try `samples/crates/run.sh --torsion`.
- A `Hit` tells how fast two things met, for a sound. A body that rests or slides gives none.
- A pile that is still for half a second falls asleep and costs almost nothing. A touch wakes it. After a change of the world, such as an open door, call `wake_area`.
- Fast bodies sweep against each other and static shapes. For large turns and reversals, the engine checks the solver's substeps. It checks for separation and a second impact even if two parts touched at the start. A very brief separation between probes can still be missed.
- On later slices of a fast turn or a redirected path, the engine checks ground, static solids, hulls and mesh triangles even when the body starts closer than the solver’s contact tolerance. A small positive gap stays clear until contact. A point already touching can settle within the allowed overlap. At the limit the sweep checks for inward motion, allowing a micrometre of rounding at the boundary. On a plane it uses the full remaining line segment to detect a shallow descent.
- On a horizontal plane the cylinder sweep follows the lowest support at each end of each chord. Tilting can put this point between rim samples. If the first support was already within tolerance and rocking lowers the opposite rim too far, the sweep also checks that point from its own starting height. Spinning around the cylinder's own axis leaves its support height unchanged.
- When a wide body descends across a ridge, the sweep checks whether its underside approaches the shared edge even on the slope facing away from its travel. This works on supplied grids and on ridges represented by the fallback height samples.
- After impact on a supplied grid, the engine checks a continuing ground contact again if a point on the body can move farther than `contact_distance`, even when the body has slowed below the fast-body threshold.
- A landscape reports its grid automatically. Other height functions use 5 cm squares by default. Each square has four triangles meeting at a sampled center. This catches some ridges between corner samples. A ridge narrower than one square falls between the samples. The sweep course in Crates has such a ridge, 0.02 m wide. Set `Config.ground_cells` to a cell no larger than half the base of the narrowest ridge. For a known grid, return `.Grid { cell_size, origin }` from `Terrain.collision_sampling` or override it with `Config.ground_cells`. These grids keep their original two triangles per cell. A flat plane can return `.Plane`.
- `find_ray_hits` lists every body on the way of a ray, for example all that one bullet passes through: `let has_more = interfaces.WorldQueries.find_ray_hits(bodies, from, direction, 50.0, interfaces.ALL_LAYERS, 8, mut hits)`. The list runs from the nearest hit to the farthest one. Each body stands in it once, with the place where the ray enters it. Static solids and rigid bodies both exclude an entry exactly at the maximum ray distance. The first hit is the answer of `find_ray_hit`. At equal distances the body with the lower slot comes first.
- The list gets at most the given number of hits, and these are the nearest ones. The answer is true if there are more. A sensor never appears, and the layers count as for the single ray. A body that contains the start of the ray is left out, even when another of its parts lies ahead. `static_world.StaticWorld` answers the same question. Its ground gives the first hit only, and at equal distances it comes before the solids. Try `samples/crates/run.sh --ray`.
- `find_nearest` gives the nearest place on any body, for example to snap a hook to it: `interfaces.WorldQueries.find_nearest(bodies, hand, 2.0, interfaces.ALL_LAYERS)`. The answer names the body, the `point` on its surface, the `distance` and the `direction` from there to the asked point. It is `.None` if no body is within the largest distance. Ask `static_world.StaticWorld` the same question for the level.
- If the asked point lies in a body, the distance is 0 and `point` is the asked point. Moved by `depth` along `direction` it is out of the body by the shortest way. A compound counts as one body, so this way leads out of all its parts. Of two bodies that are equally near, the one with the lower slot counts. The ground counts before the solids. On a terrain grid the search uses both triangles of each cell in reach. For a height function without a grid, the search follows the local slope and can miss a nearer place behind a hill. A mesh of `collision.StillShapes` has no inside, because it counts only from its front. Try `samples/crates/run.sh --nearest`.
- `find_clearance` tells how much space is free between a shape and the nearest body: `interfaces.WorldQueries.find_clearance(bodies, interfaces.SolidShape.box(size), place, rotation, 2.0, interfaces.ALL_LAYERS)`. The shape is a `ball`, a `capsule`, a `box`, a `cylinder` or a `hull` of `interfaces.SolidShape`, at any rotation. The answer has the `distance` and the `id` of the body. It is `.None` if no body is within the largest distance. Ask `static_world.StaticWorld` the same question for the level.
- The distance is 0 if the shape touches the body or overlaps it. What is closer than 0.1 mm touches. Any other distance is at most 0.025 mm too long and never too short, besides the rounding of an `f32`. A gap between two parts of a compound is free space. The order of equal distances, the layers, the sensors, the uneven ground and the front of a mesh count as for `find_nearest`. Make the shape once and ask with it often, because it holds a list of its corners. Try `samples/crates/run.sh --clearance`.
- Call `step` only with fixed steps. The same calls give the same result.
- `bodies.checksum()` gives one number of 64 bits for the whole world. It holds the exact bits of the place, rotation, speed and spin of each body, in the order in which the game made them. It only reads. The same calls on the same build and Mac give the same number after each step. A far body that touches nothing leaves the number as it was once it is removed.
- `save_state` preserves handles, sleeping groups, moving targets and the impulses used to resume joints and contacts. It keeps the order in which the bodies were made. Registered hulls derive their edges and normals from the same face loops before and after a load. Layer and mask bits are stored as decimal text, and older numeric values still decode. Bodies from an older save count in the order of their slots. Pass the same `Config`, world and fixed step when resuming. Older saves have no per-point impulses, so an awake pile can settle differently after a load.
- The numbers in `rigid_bodies.Config` are in metres, kilograms and seconds. The mass of two bodies that touch should differ by less than 20 times.
- `add_moving_solid` adds a solid that the game moves: a lift, a door, the bed of a truck. It carries and pushes bodies, and no body moves it. Call `move_solid` with its new pose before each `step`. Use `set_pose` for a jump to another place. It goes through the ground and through other moving solids. For a loose load in a truck, make one moving solid for each board of its bed.
- In [workshop.blood](../../samples/crates/workshop.blood), a moving solid holds the gate post in place. The gate is a compound attached to the post by a spring hinge with angle limits and a breaking force.

### Reading a sweep

After each fixed step, read `bodies.sweep_stats()`. The counters start fresh each step. A sweep can stop at the last checked pose before the solver reports a `Hit`. Use a smaller step if the limits recur.

- `path_slices` counts the checked portions of a replay. `path_limits` reports motion cut short after 64 recorded substeps or a turn needing more than 32 slices of 22.5° in a substep. The renderer still interpolates between the outer poses. Give `move_solid` intermediate targets for turns over 180°.
- `sensor_limits` reports reduced sampling, an outer-pose sweep or exhausted re-entry checks. On an ungridded plane, ground sensors use the farthest point toward the plane along its normal. This covers sloped planes too. A turning sensor checks for a dip between clear endpoints at up to 64 intermediate poses. An unresolved arc adds to this counter and falls back to the usual sweep. The body can keep moving. A brief visit may be missed.
- `axis_limits`, `root_limits` and `advance_limits` count exhausted contact searches. `impact_limits` reports stalled or exhausted impact chains. A body follows at most eight successive contacts per segment. `redirected_stops` counts stops after a carrier changes its path.
- `sampled_ground` counts uses of the default grid. Invalid or oversized sweep windows stop travel and increment `ground_limits`. Including the border, a sweep window allows 65,536 corner heights and a contact window allows 1,048,576. On the default grid, a window of W × H corners also samples (W − 1) × (H − 1) centers. The resulting limits are 130,561 and 2,095,105 heights per window. `ground_contact_fallbacks` counts fallback contact queries.
- `ground_refinements` counts searches where the terrain ray reported no hit but the end point was blocked. After twelve refinements a body uses the last clear position. A sensor uses the blocked side to confirm a visit. `chord_limits` counts turns cut short at eight ground chords.

### Choosing sensor visitors

A sensor never blocks motion. Use `add_sensor` for a whole sensor, or set a compound part's `sensor` filter. To enable extra visitors for one owner and all its sensor parts, call `bodies.set_sensor_targets(owner, rigid_bodies.SensorTargets { sensors: true, scenery: true, ground: true })`. Each option defaults to false.

| Visitor | Enable with | Event stream and identity | Filter |
| --- | --- | --- | --- |
| Body or moving solid | Default | `sensor_events()` gives a visitor handle | Both filters must meet |
| Another owner's sensor | `sensors` | `sensor_target_events()` gives `.Sensor { handle, part }` | Both filters must meet. Only the observer needs to opt in |
| Static solid | `scenery` | `sensor_target_events()` gives `.Solid(id)` | Sensor mask includes a solid layer |
| Static hull or mesh | `scenery` | `sensor_target_events()` gives `.Shape(id)` | Sensor mask includes a shape layer |
| Terrain | `ground` | `sensor_target_events()` gives `.Ground` | Sensor mask includes `interfaces.GROUND_LAYER` |

A sensor with no layers sees nothing. Part numbers use the original compound list, with zero for a whole sensor. Read both streams after `step`. A pass through can give `.Begin` then `.End` in one step. A later re-entry can give another begin. For current occupants use `find_visitors` and `find_sensor_targets`.

When a wall stops a body or an impact changes its direction, the engine checks each leg of the motion. A moving sensor and its visitor use the same split times. A touch at a bend can produce a transient visit. Only contact at the final pose keeps the visitor inside.

Turning and compound shapes can leave and return in one slice. The engine checks the union of all eligible parts at the endpoints, seven interior times and the recorded turns and stops. For compound or redirected pairs, forward and reverse sweeps of up to 16 candidate part pairs across the legs identify extra intervals to check. The engine verifies overlap between their boundaries. For scenery and terrain, up to 24 distinct confirmed times per visit survive deduplication. The engine checks between those times and the bends. Between two clear checks it sweeps the remaining leg once forward and once backward, at most 24 times per visit, and adds what it finds. Hitting either limit increases `sensor_limits` when further checks are needed.

Each gap bracketed by contact produces `.End` and then `.Begin`. Adjacent clear samples belong to one gap. A pass that starts and ends outside retains its original swept event pair even if no sample catches the contact.

An inconclusive ground sample increments `sensor_limits` when no other part confirms contact. Short gaps between probes can be missed. A departing visitor is checked for earlier returns only if the current query still finds the same handles. A removal reports the final `.End` without looking up stale handles. Events are grouped by visit within each stream. They do not give a global impact timeline.

Removing a body or changing a filter can end a visit on the next step. Check `bodies.contains(handle)` before reading a body from an event. A new body in the same slot has a different handle. Save and restore include the chosen options and active visits.

If `set_pose` moves an existing visitor clear, the first slice checks the new starting pose. Only subsequent motion can trigger a new pass. Moving back inside produces `.End`, `.Begin`. Crossing and finishing outside adds one final `.End`. Moving away without another contact gives only the original `.End`. The jump itself has no swept path.

Keep the IDs returned by a custom `Solids` provider stable across steps. By default `find_sensor_solids` uses `find_solids`. Override it if your provider filters out scenery that blocks sight alone or belongs to a game layer. The built-in `StaticWorld` and `Colliders` adapters query enabled scenery with the sensor's mask.

### Baking a breakable wall

Crates loads a wall whose fragments and bonds are already in `assets/wall.json`. After editing [the wall recipe](../../samples/crates/wall.source.json), rebuild the asset from the engine root.

```sh
blood build bake_fracture.main --release -o out/bake_fracture
out/bake_fracture samples/crates/wall.source.json samples/crates/assets/wall.json
```

The importer takes a box `size` in metres and 2 to 64 distinct `sites` strictly inside it, measured from the centre. Each site produces one Voronoi cell. Keep six sites for this sample, one per fragment colour. The importer checks the saved geometry and bonds before replacing the output.

In [fragments.blood](../../samples/crates/fragments.blood), `bodies.add_fracture` turns the baked cells into one compound. After each step, pass only that step’s hits to `wall.apply_hits`. When bonds break, disconnected groups become separate bodies. Draw each cell using its current body handle. For a blast that destroys the entire wall, pass the matching destruction event to `wall.apply_break`.

### Floating crates and cloth

Before each fixed step, call `bodies.float_in(seconds, sample)`. The callback receives a world-space XZ point. Return the wave field’s sample there at the current simulation time, or `.None` outside the water. The solver uses the submerged volume of each solid part for buoyancy and the moving surface for drag and lift. See [tank.blood](../../samples/crates/tank.blood).

For a flag, use `cloth.Sheet.new(grid, fabric, .LeftEdge)`. Use `.TopEdge` for a curtain. The grid counts vertices and its `across` and `down` vectors span the whole sheet. After stepping the bodies, call `sheet.step(bodies, wind, seconds)` with a `rigid_bodies.Wind`. Bodies deflect the cloth. The cloth applies no force back to them. [net.blood](../../samples/crates/net.blood) draws strands between neighbouring vertices.

### Sharing a physics step

With `std.tasks.Tasks` in scope, replace the call to `bodies.step` in the example above with `bodies.step_parallel(world.ground, world, app.steps.seconds, mut hits)`. Both take a fixed step. Use `std.tasks.PoolTasks` at the entry point for a worker pool. The step groups independent contacts and joints so a body gets its impulses in the same order across workers. Smaller groups stay on the calling thread.

`bodies.solver_dispatch()` describes the most recent step. Check `width`, `contact_batches`, `contact_chunks`, `joint_batches` and `joint_chunks`. A batch is a parallel call. A chunk is a slice the pool can schedule. One worker can execute several slices. The counts cover all sweeps in the step. A sleeping world may skip the solver entirely.

For a repeatable measurement without a game, see the [CPU solver profile](../engine-checkpoints.md#cpu-solver-profile). The rollers in that workload have no cargo.

### Comparing fixed steps

For a scripted Crates or Driving replay, set `HEMOGLOBINE_PHYSICS_TRACE='{"first":59,"count":4}'` to capture fixed steps 59 through 62. Steps begin at one. With no setting there is no trace. Use an identical script long enough to reach the final step in every run. Keep this separate from the solver timing run below. The records can be large.

1. Start with `BLOOD_THREADS=1`, then repeat with it unset. Use the same scene options, inputs, fixed step, assets and starting state. For Driving set `HEMOGLOBINE_RIGID_VAN=1`. In Crates use `--yard` for the motor workload. Capture standard error separately for each run.
2. Repeat with `HEMOGLOBINE_PHYSICS_TRACE='{"first":59,"count":4,"restore_before":61}'`. Just before step 61, the game saves and rebuilds its rigid bodies in memory with the same solver configuration. This keeps the surrounding game, net, fracture and vehicle controller live. File decoding and full game restoration require separate evidence. Add `"through_text":true` to send the saved state through its JSON text before the rebuild.
3. Require success and a `physics_config ` header identifying the sample, mode, task pool width and trace settings. A pool width does not establish that multiple workers ran. A malformed setting, out-of-window restore, simultaneous yard profiling or a script ending too early fails the capture.
4. Compare the JSON records prefixed with `physics `. Verify the exact number and order of `rigid.step` values before comparing the fields, including array order. Keep the headers separate from this comparison. Compare the worker configurations and each restored run against its uninterrupted counterpart.

`rigid.checksum` is `bodies.checksum()` after that step. Two runs can be compared by this one column. `rigid.state` includes body and joint generations, sleep state, moving targets, impulses, current contacts and sensor occupancy. Each row also records the fixed step duration, sweep counters, ordered contact and sensor events, broken joints and only the hits added in that step. A gap in the records cannot establish matching behavior.

Crates adds wall cells, remaining bond strength and all net positions, velocities and pins. Driving adds chassis and axle associations, steering, occupant, vehicle save data and live motion fields. In the air the vehicle save uses its last grounded pose. Use the rigid chassis slot for the actual pose and the separate live `wheel_distance` for wheel travel. Unexercised events still need a capture that produces them.

`tools/physics_parity.py` records and compares these runs for six scripted scenarios. It writes the checksums of all runs side by side into `checksums.tsv`. See [Physics parity across workers](../engine-checkpoints.md#physics-parity-across-workers).

### Capturing the mixed Crates yard

This optional capture launches Crates. From the engine root, build once and run the same scripted yard twice with matching graphics settings. The comparison measures rigid bodies only. Use a separate frame capture at display scale for the Mac frame-rate target.

```sh
mkdir -p samples/crates/out
capture=$(mktemp -d "$PWD/samples/crates/out/phases.XXXXXX")
blood build crates.main --release -o "$capture/crates"
cd samples/crates
env BLOOD_THREADS=1 HEMOGLOBINE_SOLVER_PHASES=1 "$capture/crates" --yard --script "wait 4" 2>"$capture/one.log"
env -u BLOOD_THREADS HEMOGLOBINE_SOLVER_PHASES=1 "$capture/crates" --yard --script "wait 4" 2>"$capture/pool.log"
```

Look for `Crates phases samples=120` in both logs. The first 24 fixed steps warm up the yard. The next 120 are reported after shutdown, with the median and 95th percentile in microseconds. Repeat in reverse order to check run-to-run variation. Compare the same step numbers, body and constraint counts before comparing times.

To instrument another scene, call `bodies.set_solver_profiling(true)` once and read `bodies.solver_profile()` after each step. Profiling defaults to off. Each row covers the rigid-body step in nanoseconds.

- `prepare_ns` covers moving solids and initial bounds. `pairs_ns` includes repeated searches after waking neighbours. `pairs` counts candidates from the final search. `contacts_ns` covers solver input, joint setup and contact generation.
- `grouping_ns` covers constraint grouping and scratch space. `solve_ns` includes integration, parallel work, joins and the serial scatter of results. `scatter_ns` is already part of `solve_ns`.
- `writeback_ns` covers storing motions and joint results. `finish_ns` includes continuous sweeps, events and sleep. `total_ns` spans the rigid-body step. Cloth, buoyancy setup, fracture processing and rendering occur outside it.
- `active_threads` counts distinct threads that executed chunks, including the caller if it participated. `least_chunks` and `most_chunks` give the range per participating thread. All three are zero on the serial path. The widest group counts are zero when grouping was skipped. These counts cannot establish simultaneous execution or a match in simulation state.

### Running the sweep course

Crates with `--course` adds 18 cases in three separate rigid-body worlds beside the yard.

```sh
blood build crates.main --release -o samples/crates/out/course/crates
(cd samples/crates && env -u BLOOD_THREADS -u HEMOGLOBINE_PHYSICS_TRACE ./out/course/crates --course --script "wait 5" 2>out/course/final.log; echo "final exit $?" >> out/course/exits.txt)
```

The script writes the course report to `samples/crates/out/course/final.log`. In each event, the number is the step within the case, starting at zero. `B` marks entry and `E` marks exit.

| Case | What moves | Expected report |
|---|---|---|
| `pass` | A free ball crosses a thin plate | `events=0B,0E` |
| `shuttle` | A moving ball crosses the plate six times, reversing each step | `events=0B,0E,1B,1E,2B,2E,3B,3E,4B,4E,5B,5E` |
| `dwell` | A ball stops inside the plate and leaves on step 4 | `events=0B,4E` |
| `gap_wide` | A ball passes two plates with an 8 cm gap between visits | `events=0B,0E,0B,0E` |
| `gap_brief` | A ball passes two plates with a 1 cm gap between visits | `events=0B,0E,0B,0E` |
| `turn` | A bar spins past a stationary ball twice | `events=0B,0E,2B,2E` |
| `turn_gap` | Two blades spin past the ball twice each | `events=0B,0E,0B,0E,2B,2E,2B,2E` |
| `carried` | A moving plate carries the ball back through the sensor | `events=0B,0E,0B,0E` |
| `teleport` | A ball jumps clear, moves back inside and leaves again | `events=0B,2E,2B,4E` |
| `ground_twice` | A sensor ball crosses two ridges in one step | `events=0B,0E,0B,0E` |
| `ridge_wide_drop_sampled` | A box drops onto the wide ridge on default squares | `deepest_mm` at most 25 |
| `ridge_wide_lee_sampled` | A box falls across the far slope of the wide ridge on default squares | `deepest_mm` at most 25 |
| `ridge_narrow_drop_sampled` | A box drops onto the narrow ridge between default samples | Record `deepest_mm` only |
| `ridge_narrow_lee_sampled` | A box falls across the far slope of the narrow ridge between default samples | Record `deepest_mm` only |
| `ridge_wide_drop_grid` | A box drops onto the wide ridge on the supplied grid | `deepest_mm` at most 25 |
| `ridge_wide_lee_grid` | A box falls across the far slope of the wide ridge on the supplied grid | `deepest_mm` at most 25 |
| `ridge_narrow_drop_grid` | A box drops onto the narrow ridge on the supplied grid | `deepest_mm` at most 25 |
| `ridge_narrow_lee_grid` | A box falls across the far slope of the narrow ridge on the supplied grid | `deepest_mm` at most 25 |

`limits=` lists the sums of `sensor_limits`, `path_limits`, `ground_limits` and the five search counters over the 20 steps of the case.

With default sampling, `ridge_narrow_drop_sampled` reported `deepest_mm=198` and `ridge_narrow_lee_sampled` reported `deepest_mm=197`.

## A car to drive

The driving sample carries crates in a van with a chase camera and headlights. By default it uses the road model shown below.

Set `HEMOGLOBINE_RIGID_VAN=1` to give the van a compound chassis and wheels on suspension joints. In [game.blood](../../samples/driving/game.blood), `vehicles.RigidVehicle.new` adds them to the same world as the cargo. Each fixed step calls `drive`, steps the bodies once and calls `read_back` to update the van. Skip `van.step` in this mode. Use the rig’s `body` and `wheel` methods with the same interpolation fraction when drawing.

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
