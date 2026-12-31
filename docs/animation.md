# Animation and characters

For Dwar production motion, start with [the animation compendium](#the-animation-compendium). Every pose, interval and transition must follow the supplied compendium. Measure bodies, props and the requested interaction on the actual rig. The [editor](#the-goal-editor) is the place where such motion is made. The style learner described below serves older material and does not supply Dwar motion.

An author writes goals: which hand holds which thing, which foot stands, where the weight is, and when. One solver makes the poses. A joint that no goal holds can also be turned on its rings in the editor. Its key then keeps the angle, and no angle is ever written for a single frame. A clip is solved, or it is impossible as it is written.

## Decisions

1. **One solver for all.** The build, the editor and the game use the same code in Blood. So the editor shows exactly what the game plays.
2. **Sources are JSON.** A key of a bone in a `.bd` file is the thing that goes wrong, and a `.bd` file cannot see a prop. The editor must also write its corrections back into the source. A `.bdc` clip can still be converted.
3. **Bone names of the Unreal mannequin**: `pelvis`, `spine_01` to `spine_05`, `clavicle_l`, `upperarm_l`, `lowerarm_l`, `hand_l`, `index_01_l`, `thigh_l`, `calf_l`, `foot_l`, `ball_l`, and twist bones. Clips from other tools fit without a table.
4. **Joint limits in one form.** Each joint has three axes: flex, side and twist. Each axis has a lowest and a highest angle. A hinge has only flex. The solver works directly with these angles, so a pose outside the limits cannot come out.
5. **The clip is solved as one piece**, not frame by frame. First the path of the centre of mass is solved for the whole clip at once (`ik/mass_path.blood`), and the hips follow from it. The point of support lies inside the feet, the hands and the knees that carry the body, and as near as it can to the place where the keys put the mass. So the body leans into a push before the push comes, and the weight shifts before a foot leaves the ground. A gait uses the same solve as a loop. Then the solver moves the legs under these hips and the arms to their goals, and keeps the motion smooth over all frames at the same time. An arm that throws has mass, so the build measures the point of support again with all limbs in it and solves the path again, four times at most (`balance.blood`). A round is worse when the body leans further out of its support or the hands and the feet miss their goals by more. The build then goes back to the best round and moves the hips half as far. The hips move only between keys that name them. They stay on their path in a flight, on a seat and while only the hands carry the body.
6. **Style is data.** Delay from the trunk to the fingers, ease, overshoot, the spread of a bend over the spine and the lead of the head are numbers in `style.json`. `samples/studio/run.sh learn` learns them from the clips that a person has corrected, and each other clip gets them at the next build.

## Modules

| Module | Concern |
|---|---|
| `armature` | Bones as data, joint limits, poses, mirror, proportions, sites such as `mouth` |
| `ik` | Goals and contacts, the solver for one pose and for a whole clip, a fast solver for one limb |
| `grip` | Shapes of props, grip points, fingers that close until they touch, gestures |
| `animation` | Clips, events, root motion, blend spaces, masks, additive layers, state machine, inertialization, foot IK, aim, look, recoil |
| `authoring` | Goals to clips, style, gaits for walk and run, learning |
| `animation_check` | Says if a clip is solved, plays the written clip back, measures the motion of a character in a game |
| `character_mesh` | Body, proportions and features, skin weights, clothes, hidden skin |
| `character_renderer` | Draws characters, for the eye and for shadows |

`samples/animation` shows it in the first and in the third person. The editor plays and corrects the clips in the animation tab of a body, and `samples/studio` is the tool of the command line that builds, checks and measures them.

## The goal editor

**A bone moves only if a key names it.** Each other bone keeps the exact angles of the key before, in each frame.

| The key has | It names |
|---|---|
| `hands` | that arm, from the collarbone to the fingers |
| `feet` | that leg |
| `look` | the neck and the head |
| `body.bend`, `side`, `twist` | the spine |
| `body.crouch`, `weight`, `pitch`, `roll`, `turn`, `firm` | the hips, and the legs that keep the feet on their places |
| `rests` | the hips, the spine and the legs, because the ground decides how they lie |

The first key names the whole body. In a loop, the last key names all that the keys between have named, so the body returns to the first pose. The breath moves only a bone that is named at both ends. The small noise does the same for the arms, the legs and the head, and never touches the hips or the spine.

An arm that no key names still gives way to the ground: it lies down on it, and it never lifts the body.

A hand goal never bends the spine. When the named bones cannot reach a goal, the build stops: `left hand misses magazine.base by 4.2 cm at 1.57 s: move the goal, or name the spine in this key with body.bend, side or twist`.

1. Write `assets/animation/clips/NAME.json`. Copy `smoke.json` for one hand, `rifle_ready.json` for two hands, `throw_stone.json` for the whole body, `rifle_reload.json` for a thing that changes its place, `get_up.json` for a body on the ground, `death_forward.json` for a body that falls.
2. Write keys, not poses. A key has a `time` in seconds and only what changes at that time:
   - `hands`: each hand has one of these states. The loader refuses all others, and names the clip, the hand and the time.
     - `"grip": "rod.reel"`: it holds a grip of a prop.
     - `"to": "knee_l"`: it touches a named place. The place is a site of the body (`knee_l`, `hip_r`, `chin`, `mouth`, `belly`, `chest`, `pocket_l`, `palm_l`), a point of a held prop (`bow.string`) or a point of the scene (`ladder.rung_2`). `point` names the part of the hand or of the held prop that touches: `palm` (when left out), `back`, `index_tip` or `knife.tip`.
     - `"free": true`: its arm hangs from the shoulder by its weight, and swings with the motion of the body like a damped pendulum (`hanging_arms.blood`).
     - `"pose": "fists"`: the arm takes a pose of `assets/animation/arm_poses.json`. The angles are relative to the chest and lie inside the joint limits. The file holds at most eight poses.
     - `"angles": [{"dof": "upperarm.side", "degrees": 50}]`: the arm takes these joint angles, relative to the chest and inside the joint limits. The editor writes them when somebody pulls the hand or the elbow of an arm that touches nothing, also in place of a named `pose`. A joint that the list leaves out keeps the angle of the posture.
     - `"lets_go": true`: the hand is on its way to the state that its next key names.
   - `scene`: the things that stand in the world and that nobody holds, such as a ladder, a wheel, a wall or another person. A thing has a `name`, `at`, `yaw` and `points`. A point with `out` is a surface. A point with `along` and `thickness` is a bar, and the hand slides over the `length` of the bar to the place nearest to its shoulder. A point with only `at` gives no turn. `speed` moves a thing, for a clip that climbs or crawls on the spot.
   - The shape of the point turns and closes the hand (`places.blood`). A palm lies flat on a surface and closes around a bar. Do not write `out`, `up` or a gesture for it. On a level surface the fingers point forward, and the hand rolls over its knuckles when the shoulder stands too high above it.
   - `at` moves a hand at most 3 cm from its place. A point of a held prop at a site of the own body, such as the stock of a rifle at the chest, may still have `at`, `out` and `up`.
   - The built clip keeps the name of each scene point that a hand touches (`Clip.touches`). A game gives the real places in `Request.scene_points`, and `character_animator` brings the hands there. `CharacterAnimations.scene_points(clip)` lists the names that a clip needs.
   - A hand on the ground carries weight only from a key to the next one with the same goal and `contact`.
     A hand on a wall, a rail or a person presses against it with up to 0.3 of the weight of the body. The point of support can then lie outside the feet, on the side of the wall.
   - `feet`: the place and the angle of a foot. A foot that no key moves stays on the ground. A foot with `"free": true` has no goal, for example when the body lies. With a `pitch` above 0 the toes stay level with the ground. In the air or in water give `toe` the same angle as `pitch`, and the toes go on in the line of the foot. `roll` tips the foot about its own length, for a leg that lies turned out, as in `crawl.json`.
   - `body`: `weight` on a foot, `bend`, `twist`, `side`, `turn`, `crouch`. A field that a key leaves out keeps the value of the last key that names it. Write 0 to end it. The solver gives the trunk away first when goals disagree. `firm` 3 makes it hold the hips and the chest three times as hard, for a kneel or a sit that must stay upright. Name both feet in such a key: a leg that a key leaves out keeps its last angles, and the hips bend around it. `pitch` leans the whole body forward: 88 lies face down. `roll` leans it to the side. On an animal with two pairs of legs, `roll` turns the body about its long axis: 90 lies on the right side, -90 on the left side.
     The spine and the hips take these numbers and nothing more. `bend`, `side` and `twist` are the angle of the chest against the hips, added to the posture. To lean the hips too, give `pitch`.
   - The place of the hips is never typed. The build stops at a key with `body.at` and computes the place from what carries the body:
     - Side and depth put the mass over the feet, shared by `weight`. In a full kneel they follow from the thighs over the knees. When a hand misses a goal in the world, the hips go after it.
     - Height comes from the legs that stand. `crouch` 0 is the straight leg and 1 the deepest bend of the knee. With several legs the shortest reach counts, so no leg is asked for more than its length.
     - Between the last key that carries the body and the next one, the hips follow a free fall, and the time in the air gives the height. A body that tips over its feet moves to the place where it lands, faster and faster. A clip that ends in the air ends at the top of the jump, and a clip that begins in the air begins there. A loop has no free fall.
   - `airborne`: no foot carries the body at this key: he jumps, or water, a rope, a slope or another person carries him. Between two airborne keys the body stays in the air, so a long fall needs no key in the middle.
   - `falls`: the body falls from this key to the next one. Nothing keeps its balance there.
   - `rests`: the parts of the body that lie on the ground and carry weight, such as `chest`, `hip_l` or `knee_r`, each with a place `at: [x, z]`. A part that rests in two keys at two places slides from one to the other. A seat, a saddle, water or another person carries the body with three numbers, `at: [x, height, z]`. Such a rest does not count for the balance.
   - `look`: where the eyes go.
   - `pass`: the motion goes through this key without a stop.
   - A clip with `"moves": true` can begin or end while the body moves. `speed_at_start` and `speed_at_end` beside `moves` name the speed in metres a second along the way of the clip. Give `pass` to the first or the last key then. The root and the hips begin or end at that speed, and a foot in the air goes through its keys without a stop. Without a speed the clip begins and ends at rest, and a foot in the air stops at each key.
3. Name the held props in `held`, with a grip of the prop. Never write an angle of a finger. A hand comes to a prop along the normal of its palm, opens before the grip and closes at the grip. No key has to say that.
4. Build it: `samples/studio/run.sh build NAME`. The command says `SOLVED` or `IMPOSSIBLE AS WRITTEN`. Under an impossible clip it names each hold that the body cannot meet, with its size and its time. Then it prints the six largest costs at the time of the largest open hold, each with the name of its rule. The rule with the largest cost is the one to change.
5. Correct the goals until the build says `SOLVED`. `samples/studio/run.sh keys NAME FILE` shows the key poses, and what each goal costs. Two large numbers are two goals that pull against each other.
6. Look at the contact sheet `out/NAME.png`: the front, the side and the back. A clip is made for the view from outside. The solver cannot see that a motion is ugly.
7. Copy `NAME.clip` and `NAME.sources` to `assets/animation/built`. The second file holds a hash of all sources of the clip, a hash of the clip, and the word `solved` or `open`. `tools/modules.py` refuses a built clip that does not fit to it, and names the clips that are `open`. Add it to `humanoid.states.json` as a state, or play it in a slot such as `upper_body`.
8. To show a clip in your own code, call `Clip.pose_at(clip, rig, time, mut pose)`. It applies the root too. Never sample the angles and apply them by hand. `Clip.event_time(name)` gives the time of an event.
9. Measure it in motion: `samples/animation/run.sh --measure NAME --at 4` prints the worst jump of a joint and the longest slide of a foot. `--stress 60` does this with random input. It counts each sole at the height of the ground, so toes that drag on purpose in `get_up` count as a slide.

Never call a clip good before steps 4, 6 and 9.

A walk or a run has no keys. Add a line to `assets/animation/gaits.json` with its `speeds`, or with one `speed` and its `cycle`. The legs give the time on the ground, and `duty` in the file is an error. The arms follow the legs: a hand is most ahead when the foot of the other side is. The height of the hips has no field: the generator computes it from the legs, for each body. In a walk the hips ride as high as the carrying leg allows. The knee is almost straight at the landing, gives way under the load, and has the bend `stance_knee` in the middle of the stance. The foot that leaves rolls further off the ground when its leg is too short for that height. `stance_knee` counts in degrees from the leg at rest (8). Only a crouched gait needs its own. Then add it to a blend space in `humanoid.states.json`.

The time that a foot stays on the ground is the length of its sweep divided by the speed (`ground_time.blood`). The sweep is the farthest that the ankle reaches ahead at the landing (`strike`) and behind at the lift (`push`), inside the limits of the hip and the knee. The leg must stay out of the trunk. A fore leg and a hind leg on the same line meet at most in the middle between them. The rest of the cycle must be enough to swing the leg forward: 1.2 times the root of its length over gravity.

- `"flight": true` is a gait with a flight: a run, a trot, a hop. All feet leave the ground, each foot stays down for at most 0.44 of the cycle, and the legs together carry at most 2.5 times the weight. In a gait without it a foot stays down for 0.52 to 0.64 of the cycle.
- When the cycle does not fit, the generator changes it. When a foot cannot stay on its place in the solved poses, the generator takes a shorter and faster stride and solves the poses again. When no stride fits, it refuses the speed and names the highest one.
- `load_share` of a foot makes its time shorter, for a limp.
- `forward` moves the middle of the sweep, as far as the reach allows.
- `samples/studio/run.sh strides --creature NAME` prints the sweep, the time, the cycle, the natural cycle and the highest speed of each gait.

`"speeds": [1.6, 3, 6, 12]` makes one clip for each speed from the same line (`gait_speeds.blood`). The first clip has the name of the gait. The others have the speed after it: `trot_f`, `trot_f_3`, `trot_f_6`, `trot_f_12`, and `gallop_f_9_4` for 9.4 m/s. The order is free, so the first speed can be the one that other code plays by name. Such a gait has no `speed` and no `cycle`:

- The cycle follows from the speed and the legs by the dynamic similarity of Alexander: the stride is 2.3 times the height of the hind hip, times the Froude number to the power 0.3. The Froude number is the square of the speed over gravity and that height. The limits above still hold.
- A foot is on the ground for four frames or more, so a fast clip has up to 240 frames a second. `rate` is then the lowest rate.
- The solver weighs an acceleration against the cycle. The weight is that of a stride of 0.64 s, the run of a person, and it falls with the square of a shorter cycle. Otherwise the short stride of a small animal costs too much, and its feet slide.

A sample of a blend space is one clip with a typed `x` (and `y`), or a gait: `"samples": [{"gait": "trot_f"}]`. A gait brings all its built clips, and each clip stands at the speed that its own root covers. The mirrored clips have the same names with the other side: `walk_r_3` comes from `walk_l_3`. Between two speeds the space blends the two clips at the same phase of the stride, so the play rate stays near 1. The loader refuses a space with `match_speed` that has a gap: two neighbouring samples between which the play rate would leave `least_rate` to `most_rate`.

In a gait with a flight, the height of the body follows from the time when each foot lands and lifts. `pitch` rocks the trunk about the centre of mass once in each cycle: `middle` and `degrees` lean it forward, and `at` is the phase at which the chest is lowest. A gallop needs it: the chest is up when the hind legs push, and down when the fore legs carry. `rounds` (60) is the most rounds that the solver may take. The studio prints how many it took: at the limit the solve was cut off, so give a gallop more.

A start, a stop and a turn on the spot have no keys either. A line in `assets/animation/steps.json` names the clip, its gait, what it `does` (`start`, `stop` or `turn`), the `turn` in degrees to the left and, if you want, the foot that is `free` first (`l` or `r`). The planner (`step_plan.blood`) computes the rest from the speed of the gait and from the legs: the number of steps, the time and the place of each footfall, the path of the body and the height of the hips. The feet cannot push harder than the ground holds them, no leg reaches farther than it is long, and the weight stays over the feet that stand. When a plan breaks one of these rules, the planner takes one more step, so a stop from a run is longer than a stop from a walk. A start ends in the gait, and a stop begins from it, at the same phase and the same speed. Then the clip (`step_clip.blood`) goes through the same solver and the same exact holds as each other clip, and the build names each hold that the body cannot meet. A clip whose name ends in `_l` is mirrored to `_r`.

The gaits of people and of all animals go through the same contact solver as the clips from keys. While a foot stands, the part of it that touches the ground is held exactly: the heel after the landing, then the whole sole, then the toes. The ground runs back under the body at the speed of the gait, and the foot moves with it. The limbs and the trunk never go into each other or into the ground. A leg in the air has no path to follow. The muscles only swing the thigh or the upper arm forward from the lift to the landing. The joints below it fold by their weight and their tendons, and open again before the foot lands. When the leg would touch the ground or another leg, the solver bends it out of the way. So a gait has no field for the height or the path of a foot in the air. The build names each hold that the body cannot meet.

The neck and the head of such a body keep their direction in the world: they turn back what the trunk turns to the side and about its long axis, inside their joint limits. A gait only moves them up and down (`neck.flex`), so a swing of `neck.side` in a gait works against the rule.

A gait also makes the motions that repeat without a step. `swings` moves a joint by a cosine: `middle` and `degrees` give its range, `times` how often it goes in one cycle, and `at` the phase of its highest value.

- `"speed": 0` without a flight keeps all feet on the ground, for an animal that stands, grazes or beats its wings on the spot.
- `"airborne": true` gives the feet no goal and the body no ground. The legs keep the angles of the posture, and the body keeps its height. A wing beat, a glide and a swim are such gaits. A creature without feet needs it in all its gaits.
- `look` is the weight of the look straight ahead (1). Give 0 when the posture says where the head is.
- `hip_drop` lowers the hip of the leg that swings, in degrees.
- `chest_side` leans the chest to his left all the time, in degrees.
- `chest_sway` leans the chest over the foot that carries, in degrees.

## Correct an animation by hand

Open the editor (`tools/editor.sh`) and choose a body in the group **Animations** of the list **Files** at the left. It opens as a tab in the middle, which shows the body instead of the game, with the lanes of the clip under the picture. The list **Clips** stands below the files, and the inspector at the right shows the chosen keyframe and the clip. The editor uses the open project’s skeletons and animations. An engine sample without its own skeletons or animations can preview the engine library.

Keyframe controls apply to clips with editable keys. Measured clips have separate corrections and, for eligible gaits, a speed slider. The build takes a clip from [the animation compendium](#the-animation-compendium) if there is a request for it, even beside a file with keyframes of the same name. The editor shows such a clip and the handles on its body, but it has no keyframes to change, so a pull does nothing and old keyframes cannot get into the game. All human clips of the engine come from the compendium today. A new file in `assets/animation/clips` without a request of the same name can change by hand.

1. Choose a clip in the list **Clips**, or begin one from the starting pose. The human body has its handles in every pose, also in a project without clips. A pull in the starting pose writes a new clip with two keys: the first holds the starting pose and the second the pull. It takes the name that stands in the field **New clip**, or else `new_animation`. The body moves a little when the clip begins, because the solver puts its weight over the feet.
   Pull a blue handle on the body: a hand, an elbow, a foot, the hips or the look target. Or choose a joint and use its [arrows and rings](#move-and-turn-a-joint). Or drag a keyframe in the lane **Keyframes**, or change a value in the inspector. A pull between two keyframes makes a new one. ⌘Z or the undo button in the bar takes a step back.
2. A draft shows at once. The solved clip follows after some seconds. The editor saves the source by itself. **Give to game** in the “…” menu of the inspector writes the solved clip into `assets/animation/built`, and the game plays it at its next start. A clip that the body cannot meet stays out of the game, and the section **Problems** of the inspector says why.
3. Choose **Approve clip** in the “…” menu of the inspector when it is good. The editor approves it as soon as it is solved. The clip becomes an example, and it keeps the style of that moment for ever.
4. Run `samples/studio/run.sh learn`. It compares the first version of each approved clip with the approved one. It changes the numbers of `style.json` that explain the difference: delays, ease, stiffness of each group, the relaxed posture.
5. Run `samples/studio/run.sh build`. All other clips now have the new style.

A click on the body or on a row of the list gives the keyboard to the clip: Space plays and stops, ← and → go one frame, ↑ and ↓ choose another clip, `,` and `.` go to the next keyframe, K inserts one and Backspace deletes it, B takes the clothes off, H hides the handles, Q, G and E choose the kind of handle, L switches their axes, and 1 to 9 choose the view. A drag beside the handles turns the camera, with Shift it moves it, and the wheel goes nearer.

### Move and turn a joint

Each joint with a range in the skeleton file has a dot on the body, on a human as on an animal. The spine and the neck have one dot each, because their bones move together. The dots of the fingers show while their hand is chosen. A click chooses the joint, and it stays chosen until Escape.

- **Move** (G) shows an arrow for each axis, three planes and a grip in the middle. Hands, elbows, feet, the hips and the look target move. All other joints only turn, and the text over the picture says so.
- **Rotate** (E) shows rings. With **Axes: Local** there is one ring for each axis of the joint, with its name: Flex, Side or Twist. The thick arc is the way that the joint can go in this pose, and the short amber line is where it stands. With **Axes: World** there are three rings along the axes of the world, and the joint follows as far as its own axes allow.
- During a drag only the held axis shows, with the amount as text. Type a number instead of pulling, and end it with Enter. X, Y and Z choose the axis, also before the drag. Escape brings back what was there before the drag.
- A drag stops at the range of the joint and at the first touch of two shapes of the body. The handle turns red, the two shapes get a red outline, and the text names the reason.

The section **Joint** of the inspector shows the angles of the chosen joint with a slider each. The ranges come from the skeleton file of the open project and from nowhere else. A value of an older clip that lies outside of its range stands at the end of its slider and in **Problems**. **Problems** also lists each moment where the clip breaks a rule: a joint past its range, two shapes that go through each other, a foot that slides. A click on a row goes to the time. **Body shapes** in the menu of the view shows the shapes that must not touch.

When a file refuses the edits, for example because it is read-only, **Problems** says so. The edits stay in the window, which tries again and asks before it closes.

A source, a prop, a style or a built clip that another program changes shows at once while the animation is in front. An agent corrects a clip in its source file or builds it again, and shows it in the editor with the action `animation`.

`learn` tests itself. It learns from all approved clips but one, and measures that one. It writes nothing if this does not help, or if a clip becomes impossible with the new style. `learn --dry` only tells the change.

## Preview an animal and change the speed of its gait

Choose a human or an animal in the group **Animations** of the list **Files**. **Body** in the section **Clip** of the inspector also lists project skeletons without an animation style. The engine dog has a skinned mesh. The six other animals with built clips use their skeleton capsules. The lanes under the picture have one row per foot.

Select a walk, trot or gallop of the bear, deer, dog or hare. For a four-legged gait request in `assets/animation/CREATURE/compendium/NAME.json`, the section **Gait** of the inspector shows the Froude number, stride time, stride length and **Speed** in metres per second. The slider stays within the gait limits for the standing hip height and the solver’s cadence range. Clips with a speed in their names, such as `gallop_f_4`, have no slider.

Dragging **Speed** solves the preview again and saves the speed in the request. Press ⌘Z to undo or ⇧⌘Z to redo. The editor reloads changes made in the request file. The agent action `animation_creature` selects a creature by name.

The game keeps playing the installed clip. The section **Gait** says **Not in the game yet** when the new gait differs from it. Before installing the new gait, choose an absolute path for `FOLDER` and follow these steps.

1. Run `samples/studio/run.sh build NAME --creature CREATURE --out FOLDER`. Check for `NAME passes the compiler checks`.
2. From `samples/studio`, run `./out/studio animal-motion FOLDER/NAME.clip FOLDER/NAME.json --creature CREATURE --fps 60`.
3. From the repository root, run `python3 -B tools/compendium_beast.py --book docs/animation-compendium --speed SPEED --gait GAIT --faults FOLDER/NAME.json`. Add `--q20` for a deer or bear trot. Require zero failures and detection of the planted faults.
4. After review, copy `NAME.clip` and `NAME.sources` into `assets/animation/CREATURE/built` together. Follow the correction workflow for clips with saved corrections.

## Add a prop

1. Write `assets/props/NAME.json`: the mass, `shapes` (capsules in metres), `points` and `grips`.
2. A grip names the place of the palm and what each finger does. A finger can touch a point (`contacts`), or it can close until it touches the shape.
   - Fingers that close around a long part go across it. When a grip closes the ring finger and the little finger, and the part under the palm is more than twice as long as it is wide, the loader turns the palm about its own normal until the fingers cross the part at 50 degrees or more. Fingers that lie along a part cannot close around it.
   - Such a grip is free to roll about the part, at most 90 degrees to each side, and to slide along it by the width of the hand. The studio chooses the roll for each clip: the arm that reaches it with its wrist and elbow nearest to the middle of their limits wins. The roll stays the same in the whole clip, and the studio prints it. `palm`, `out` and `up` of the grip only say where the search begins. A grip with `contacts`, such as a pistol grip, does not roll.
   - Only a hand that comes to a prop that the other hand holds (`"grip": "rifle.support"` in a key) rolls. In the hand of `held` the prop lies in the same way in all clips, so it does not jump when the game goes from one clip to the next.
   - The fingers close last, at the angle of the hand that was solved. They stop where they touch the prop in any frame of the hold, so no finger is inside it.
3. A part that can come off, such as a magazine, is a prop of its own. Name the place for it in the `points` of the large prop, and write `"attachments": [{"prop": "magazine", "to": "well"}]`. The part follows the large prop until a hand holds it.
   - A long gun has a grip with `"kind": "butt"`: `palm` is the middle of the butt plate, `out` points to the muzzle. It always lies on the site `shoulder_pocket_l` or `shoulder_pocket_r`, on the side of the hand that fires. That site goes with the collarbone, 5.5 cm inward of the shoulder joint and 1 cm below it. It lies in `assets/skeletons/NAME.sites.json`, so a change of it makes only the clips of long guns old.
   - A key gives such a prop only its direction: `{"hand": "r", "point": "rifle.butt", "out": [0, 0, -1], "up": [0, 1, 0], "world_turn": true}`. The studio refuses `to` and `at` there, a place for another point of that prop, and any place beside a `grip`.
   - `"look": {"to": "rifle.sight"}` brings the eye to the line of the sights: the neck, the head and the collarbone do it inside their limits. The build stops when the eye stays more than 1.5 cm away. `"look": {"to": "rifle.bolt"}` looks at any other point of a held prop.
4. `samples/studio/run.sh hands FILE` shows all grips.
   - A clip that changes a prop for a new one, such as `rifle_reload`, has six events: `NAME_out`, `NAME_at_opening`, `NAME_stored`, `NAME_taken`, `NAME_clear` and `NAME_in`. `retarget.PropSwap.from_clip` reads them.
   - `PropSwap.is_prop_hidden` is true from `NAME_stored` to `NAME_taken`. The game hides the prop then.
   - `Container.place_at` gives the place of the prop at a pocket. A long prop slides down through the hand until its top is below the opening. `Clip.event_time` gives the time of any event.
   - `Retargeter.keep_prop_out_of_trunk` keeps a carried prop its own thickness away from the trunk, and tilts it when only one end is in the way. The end that goes into its `Container` is free. The opening lies on the clothes, so it also tells how thick they are there. `front_depth_at` tells how far the clothed front stands before the spine at any other point.
   - `Retargeter.carry_to_container` joins these rules for the whole way: out of the well (`PropWell`), clear of the trunk and the clothes, into the container and back with the new prop. The game gives the container, the prop and the depth of the clothed front at each height in the rest pose of the body (0 where it does not know it), and gets the place of the prop. It puts the hand on it. `CarriedProp.slide` is how far the prop has slid through the hand.
   - `Retargeter.trunk_frame` gives the frame of the trunk at a height of the rest pose. A pocket on the hips goes with the hips, and one above `TargetBody.chest_height` goes with the chest.
   - `exit_well_straight` keeps a prop on its own axis until it is out of a deep well, such as the grip of a pistol. `clearance` is 0 inside the well and 1 outside.
5. Add a model with the same name to `samples/animation/models`, or let `models.sh` make one from the shapes.

## Add a piece of clothing

1. Write `assets/clothes/NAME.forma` around the reference body in its rest pose, arms 40 degrees down. The cloth must be 2 mm or more away from the skin.
   - `assets/clothes/source/make.py` makes the seven garments of the engine. `fit.py` beside it cuts the body into outlines, so a sleeve or a leg can follow the skin. Copy the garment that is nearest to yours.
   - A garment without folds, such as a helmet, can be written by hand.
2. Run `tools/models.sh assets/clothes assets/clothes NAME`. It makes `NAME.body` with its levels of detail.
3. Add a row to `clothes.json`:
   - `slot`: `feet`, `legs`, `torso`, `outer`, `hands`, `head`, `belt` or `back`.
   - `layer`: a higher layer lies over a lower one.
   - `regions`: the groups of bones whose skin it covers.
   - `ease`: the least room over the skin, in metres.
   - `stiffness`: 0 for cloth, 1 for a helmet.
4. The engine does the rest: weights, the fit on each body, room over the layer below, no skin under the cloth, and no lining more than 8 cm from an opening.
5. Look at it on all four bodies: `samples/animation/run.sh --body 1 --do crouch_walk --picture FILE`. Look at the armpits, the crotch and the knees.

## Change a body

A person is a list of sliders between -1 and 1, such as `weight`, `muscle`, `shoulders`, `jaw_width`, and a height. `assets/bodies/human.features.json` says what a slider does. An effect moves the skin near a bone, or it makes the bones of a group longer. Clothes and clips fit each body, because a clip stores goals beside its angles.

`assets/bodies/source/make.sh` makes the mesh of the body in Blender with Baku. Run it only to change the form of the body itself.

## Add a creature

The dog is the example. Its files are `assets/skeletons/dog.json`, `assets/animation/dog/` and `assets/bodies/dog*`. The goose is the example of a body with two legs and two wings. It has no body mesh. The bird hops: in its gait `hop` both feet have the same `lands`. The fish has no feet, so all its gaits are `airborne`. Its length is 1, and the game scales it.

1. Write `assets/skeletons/NAME.json`: bones with `flex`, `side` and `twist` limits, the mass of each part, `feet`, `limbs`, `sites` with an eye, and the shapes of the body (see below). The origin lies on the ground under the centre of mass. A body with collarbones also gets `shoulders`: `{"collarbone": "clavicle_l", "arm": "upperarm_l", "from": 30, "share": 0.33, "weight": 2}`. The collarbone then stays down until the upper arm is raised `from` degrees from hanging, and takes `share` of each degree above that. An arm that cannot reach its goal otherwise may still raise it, inside the joint limit. A live reach of an arm moves the collarbone by the same rule. A limb has a `root`, a `joint` (its first hinge) and an `end`, and any number of hinges between the last two: a leg of a deer has the elbow and the carpus, or the stifle and the hock. A limit of 0 is the rest pose, so a hinge that is bent at rest has its range moved by that bend. The top of a shoulder blade lies at or below the line of the back.
2. Write `assets/animation/NAME/`: `gaits.json`, `style.json` with one posture, `states.json`, `masks.json`, `foot_ik.json` and `clips/`.
3. Build the clips: `samples/studio/run.sh build --creature NAME`. Look at the sheets. Without a body the sheet draws the capsules.
4. Make a body mesh with the same bone names, and name it in the skeleton file as `body`. `assets/bodies/source/make.sh WORK dog` makes the one of the dog.
5. Look at it: `samples/animation/run.sh --creature dog --do trot --view side --picture FILE`.

### The shapes of a body

Nobody types the shape of a body that has a mesh. The skeleton file names the mesh in `body`, and `Skeleton.load` measures the shapes from it each time, so they cannot differ from the body on the screen. Each line of `shapes` names a bone and its layer, and `collide` says which layers may not pass through each other. A point of the skin belongs to the bone that moves it most. The capsule of a bone is the one whose surface lies nearest to the skin of that bone. `of` names other bones when a shape covers more than its own bone: the chest covers the collarbones too, and the palm has two shapes. In every body, two shapes that may not pass through each other never overlap in the rest pose: each gives way on the side that faces the other. No shape reaches below its soles in the rest pose, so a flat foot never pushes against the ground. A foot with toes ends in a ball around the toe joint, so it can roll over its toes. The four `points` of a foot are measured too, in the order heel, inner side, outer side, toe. They are the outermost points of the skin that carries the weight: all skin up to 0.3 % of the body height above the lowest point. A bone without skin gives an error with its name. A game that draws its own body calls `Skeleton.measure` with that mesh, in the rest pose of its skeleton. `Skeleton.with` scales the shapes with the bones, and `Character.new` measures again when a slider or a length changes the build. A body without a mesh, such as the goose, still has typed `capsules` and typed points of the sole.

### Where the joint ranges of the human come from

These ranges are the averages of men from 20 to 44 years in the CDC study of the normal joint range of motion (Soucie and others, Haemophilia, 2010, https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html):

| Joint | Range in degrees |
|---|---|
| Hip, back and forward | 17.4 and 130.4 |
| Knee, bend | 137.7 |
| Ankle, down | 54.6 |
| Elbow, bend | 144.6 |

All other ranges of the human have no source yet. When a move does not fit into a range, change the request of the move. Never widen the range for a move.

## Put a limb on the ground in a game

These functions place a limb each frame, before `locomotion.solve_limb`:

- `locomotion.bend_to_ground` gives the bend direction for a limb that lies on the ground. The knee or the elbow comes to the given height above the ground. If the limb is bent too much for that, the joint goes out to the given side.
- `locomotion.solve_leg` places a leg whose foot has a turn of its own. `ranges` holds the ranges of the hip, the knee and the ankle, `LimbRanges` of the rig, so a foot that is turned too far takes the knee along only as far as the hip lets it.
- `locomotion.LimbRanges.solve` is the last step for each arm and each leg of a game character. It keeps the limits of the skeleton file in the shoulder, elbow and wrist, or in the hip, knee and ankle. The elbow or the knee swings aside first. When that is not enough, the hand or the foot stays short of its target. No bone changes its length.
- `Trunk.constrain` does the same for the spine: the trunk keeps its length, a bent trunk is shorter from end to end, and the chest stays inside the limits of the spine against the pelvis.
- `Skeleton.joint_range` and `Skeleton.chain_range` give these limits for one joint or for a row of joints, for a body whose bones rest in another direction. `JointRange.excess` measures how far a turn is past them.
- `locomotion.limit_knee_out` turns the bend direction of a leg back until the thigh is turned outward in the hip joint by 52 degrees at most.
- `locomotion.crawl_draws` gives how far each leg of a crawling person is drawn up, from the phase of the gait and the weight of the move. The legs are half a cycle apart, and both are straight at rest. `crawl_roll` gives the roll of the pelvis to the side of the straight leg, 25 degrees at most, so that the hip of the drawn leg comes up.
- `CrawlingBody.leg` places a leg of a crawling person by its joint angles, from the hip joint to the foot: the thigh goes out to the side and turns outward, the knee lies on the ground, and each angle stays in the range of the skeleton: `CrawlingBody.hip` is the `Skeleton.joint_range` of the hip joint. The leg follows the body and has no foot target in the world. The result holds the ankle, the bend direction for `solve_limb` and the turn of the foot.
- `Stance.drag_share` is the part of a swing in which the foot is dragged behind the body before the leg is drawn up. So one leg is straight while the other one pushes.
- `locomotion.kneeling_hip_height` gives the height of the hip joint of a person on one knee, whose rear knee and shin lie on the ground.
- `skeleton.flat_hand_rotation` turns a hand from the direction of its fingers and the direction of its palm, for a palm on a surface.

## Fit a clip to the situation

`samples/warping/run.sh NAME` prints what each technique changes, as a number with it and without it.

### End a motion on a target (motion warping)

A clip source can name windows beside its `events`: `"warp_windows": [{"name": "landing", "from": 0.2, "to": 1.1}]`. The times are seconds of the clip. The build refuses a window that lies outside the clip.

1. Play the clip in a slot with `root_motion: true`.
2. After each `Animator.step`, call `Animator.warp_root(set, body, scale, targets)`. `body` is the place of the person in the world. An `animation.WarpTarget` gives a place and a turn for the name of a window.
3. Move the person by the `RootStep` that comes back: `root` on the ground, already multiplied by `scale`, and `rise` in height.

- At the end of the window the person stands exactly on the target. A target that moves is followed.
- The correction grows with the way that the root travels, so a foot that stands is not pushed. In a window where the root does not travel, it grows with the time.
- Without a target for the window, the clip plays as it is.
- A window that is still open when the slot starts to blend out ends there, and the person is on the target at that time.
- `Clip.warp_window(name)` fails when the clip has no such window. Call it once at load.

### Play a clip by distance (distance matching)

A start, a stop or a landing goes by the metres that are left, not by the time. A state with one `clip` and `"loops": false` says so in the states file: `"distance": {"by": "stop_distance", "kind": "stop"}`. `by` is a number parameter that the game sets before each step.

| `kind` | What the parameter holds | What the clip does |
|---|---|---|
| `start` | The speed in metres a second | It goes on by the metres that the body covers. The play rate stays between `least_rate` (0.6) and `most_rate` (1.35) |
| `stop` | The metres to the stopping point | It shows the pose that has as many metres left |
| `land` | The metres down to the ground | It shows the pose whose lowest foot is as high above the ground |

- `event` names the event of the arrival. Without it, the arrival is the end of the travel, or the first contact of a foot for `land`. After the arrival the clip plays by time.
- The clip never plays backward. When the distance grows, it waits.
- A value below 0 means that the distance is not known. The clip then plays by time. Give it when a person stops short of the point.
- Divide each distance by the scale of the body.
- For a slot, call `Animator.drive_slot(slot, time)` before each step. `DistanceCurve.of_travel` and `of_height` measure a clip once at load, and `DistanceCurve.time_at` gives the time for a distance.

### Fit the stride to the speed (stride warping)

`animation.PoseWarping` works on the joint angles after `Animator.step` and before aim, look and `FootIk`. Each leg goes through `ik.LimbSolvers`, so no joint passes its limit.

```blood
let warping = animation.PoseWarping.new(skeleton, animation.PoseWarpData {})
// In each step. `angles` holds a copy of `animator.output()`.
warping.step(skeleton, mut limbs, mut angles, mut pose, animation.WarpMotion { clip: animator.root, velocity, yaw, ground, weight }, seconds)
```

- `velocity` is the real speed to the right and forward, divided by the scale of the body. `yaw` is the turn of the body, and `ground` is the normal of the ground in the world.
- `weight` is 1 for a person who walks, runs or crouches on the ground. Give 0 in the air, in water, on a ladder, in a seat and for a person who lies.
- The blend space picks the clips first, then the play rate follows the speed. The stride takes what is left, 20 percent at most (`most_stride`). So it works at speeds that are too slow or too fast for the clips. Between two clips it changes nothing.
- A longer stride lowers the hips, by 7 percent of the leg at most (`most_drop`).
- Call `reset` after a teleport.

### The speeds that a creature covers

`CharacterAnimations.speeds(direction)` gives the lowest and the highest speed at which no foot slides, for a direction to the right (x) and forward (y). It counts the clips, the play rates and the stride warping of all states whose space has `match_speed`. `CharacterAnimations.state_speeds(state, direction)` gives them for one state. Both are for a body of scale 1, so multiply them by the scale. A game calls `speeds` once at load and refuses a creature that it moves faster than that.

`CharacterAnimations.new` fails when a transition between two such states has only conditions on the speed, and one of the two states does not cover the speed at which it switches. `samples/studio/run.sh speeds --creature NAME` prints the speeds of each state.

### Turn the legs to the way of travel (orientation warping)

`PoseWarping` also turns the hips and the legs when the person moves in another direction than the body faces, and it leans the body in a turn. Before `Animator.step`, set the parameters `velocity_x` and `velocity_y` to the result of `PoseWarping.clip_velocity(velocity)`. Up to 36 degrees (`most_turn`) off the front or the back, the blend space then plays only the clip that goes forward or backward, and the hips turn. Beyond that the clips to the side come in, and the turn ends at 90 degrees.

- The hips turn as far as the spine can turn the chest back, and the legs do the rest. So the chest and the aim stay where they were, and the feet step along the hips.
- In a turn the body leans about its ankles. The angle that the turn needs is the push to the side against the gravity, counted up to 15 degrees (`most_lean`). The body shows half of it (`lean_share`), so 7.5 degrees at most. `lean_halflife` sets how slowly the lean follows the turn.
- The hips lean into a hill by a fifth of its slope (`slope_lean`), and the trunk by half of that. For the height of the hips on a slope set `FootIk.slope`.
- The turn follows the speed that the game gives. Give a speed that grows and turns with a limit, not one that jumps.

## The stance of an aim

The game asks for an aim in the slot `upper_body`, and never says what the feet do. The slot has `"aim_stance": "full_body"` in the states file. While the person stands still, the animator plays the clip in that slot instead, so the feet, the hips and the legs of the clip are used. When a step, a turn or another stance begins, the clip goes back to the upper body at the same time of the clip. Both ways blend with the `blend_in` of the action.

The rule holds for a clip that holds a prop and keeps both feet on the ground from its first frame to its last. The request must have an `aim`, or the action must play once, such as a reload. A looped clip without an aim, such as `rifle_ready`, stays on the upper body.

## Place the hips of a person who stands or moves

The game gives the hips that its stance wants, and gets the place back:

- `LocomotionState.place_hips` takes the wanted place, the legs (`HipLegs`), the hips of the gait clip (`ClipHips`) and the ground (`HipGround`).
  - In a walk forward on level ground, the knee of the leg that carries the body sets the height (`LocomotionState.carried_hip_height`).
  - On a slope and in each other walk, the hips stay as far below the highest place of the legs as in the clip.
  - In a run the clip gives the height, because no foot carries the body in the air.
  - The hips of a person who stands go down with the lower foot and over the foot that carries more.
- `LocomotionState.drop_to_reach` gives how far the hips must go down until each leg reaches its foot. Give the ankles after the roll of the foot. Let a spring follow the result, so that the hips do not jump.
- `LocomotionState.level_walk_weight` is 1 in a walk forward on level ground and 0 on a steep slope.

## Carry a long gun in a game

The game gives the places on its own bodies and guns. The gun points along -Z.

- `Trunk.shoulder_stock` gives the place of the gun whose butt sits in the pocket of the shoulder. The pocket is a place from the neck in the space of the chest. Use a pocket farther out for the carry than for the aim, so that the elbow stays outside and the eye still comes behind the sights. `Stock` holds the butt and half the size of its plate, so that the plate lies on the chest and not in it.
- `SupportHand.step` holds the handguard with the other hand, between `SupportGrip.front` and `SupportGrip.rear`. When the arm does not reach, the hand slides back, and then `SupportHold.pull` brings the gun closer. Add `pull` to the place of the gun. With `aim` 1 the pull goes only along the barrel, so it never moves the sights away from the eye. `weight` is the share of the hand that holds the gun.
- `Trunk.bring_sight_to_eye` moves an aimed gun until the point `SightFit.sight` is at the eye. That point is the top of the rear sight, or the middle of the scope when the gun has one. `play` says how far the gun may move to the side and up. A gun with `is_shouldered` slides along the chest, so the butt stays in the shoulder.
- `Trunk.lay_cheek_on_stock` then turns the head by 20 degrees at most, until the eye is on the line of the sights. The game gives the place of the eye for a turn of the head.
- `GunElbow.TRIGGER_HAND` and `GunElbow.SUPPORT_HAND` give the direction of each elbow in the carry, in the aim and for a person who lies. They are for a person who shoots with the right hand.

## Known limits

- The first person shows no arms in a walk or a run with empty hands.
- The gait slider changes speed only. Chapter 12 fixes leg order, time on the ground and stride time. Joint keys and corrections remain available for project skeletons.
- The clips have no motion of the face.
- The dog has no run, no sit and no jump. The sample shows it only as a picture.
- No clip has two people who touch each other, such as one who drags the other.

## Solved or impossible

A contact is not a wish with a tolerance. A foot on the ground, a hand on its place, a part that rests, a held prop and a solid body are exact holds inside the solver. The build has two answers:

- `SOLVED`: the body meets each hold in each frame.
- `IMPOSSIBLE AS WRITTEN`: the body cannot meet at least one hold. The build names each open hold with its size, its time and the time from the first to the last open frame. Change the goals of the clip. There is no number that lets such a clip through.

The only number in this decision is `SOLVED` in `ik/holds.blood` (0.5 mm), the precision of the solver. A turn counts as the way of a point 10 cm from the joint.

A gait whose solver holds nothing exactly is `NOT SOLVED`. The build says so, because nobody has asked the question.

Each built clip gets a file `NAME.sources`, which ends in `solved`, or in `open` when the body misses a hold. `tools/modules.py` refuses a built clip whose sources have changed since, and names the open ones, so nobody takes an open clip for a solved one. A clip that stays although its sources have changed gets a record that ends in `earlier`. The tool names these too, and the sources that have no built clip yet. `samples/studio/run.sh check [NAME ...] --creature NAME` names the built clips that are not the solved clips of their sources. It solves nothing. With the name of a clip it also prints its measurements.

The solver sees only its own frames. So `animation_check.check` reads the written clip again and plays it at 240 poses a second. Between two frames it bends the joints as the game does. It prints the largest distance from what was solved, and names each hold that is off by more than that precision. This does not change the answer.

The build also prints measurements. They have no limit and refuse nothing:

| Measurement | What it means |
|---|---|
| `highest speed`, `highest acceleration` | The fastest joint of each group of bones, over 1/60 of a second. A high acceleration is a pop |
| `farthest swing of a joint` | How much of its cone the joint with two axes uses |
| `at its joint limit` | The six joints that stay at a limit for the longest part of the clip |
| `gap between the last and the first frame` | For a loop |
| `point of support outside what carries the body` | The balance. It is not a hold of the solver: the build moves the hips until the point is inside, or until it gives up |

## Faults of a character in a game

`animation_check.motion_faults` measures a character that plays in a game. It decides nothing about a clip. It needs only a list of `BodyMoment`. All transforms of a moment have no turn when the person stands in the rest pose.

| Fault | What it measures | Limit |
|---|---|---|
| `sway` | How far the hips are from their median pose while both feet stay planted | 3 cm, 6 degrees |
| `crooked stance` | The side axis of the hips and of the chest against the ground, and the hips outside the box of the feet. A stance that never changes fails too | 5 degrees, 8 degrees, 3 cm |
| `twisted body` | The turn of the chest against the hips | 50 degrees |
| | The bend of the chest against the hips | 85 degrees |
| | The turn of the head against the chest | 85 degrees |
| | A knee that bends 15 degrees or more, against the hips | 55 degrees |
| | A foot against its knee, as a turn about the shin | 45 degrees |
| | The foot of a straight leg against the hips, as a turn about the leg | 75 degrees |
| `joint limit` | How far each joint of a character is past its range (`BodyMoment.joint_excesses`). The game gives the angles | 2 degrees |
| `stretched bone` | The change of the length of a thigh or a shin from the first moment, and how much longer the trunk is than `BodyMoment.trunk_length` | 1 cm |
| `floating prop` | The distance from the nearest palm to a grip | 6 cm |
| `hand off the grip` | A palm that rests on a long prop for 0.2 s, away from its grips | 6 cm |
| `eye off the sights` | The distance from the eye to the line of the sights for 0.2 s, in moments with a `sight_line` | 1.5 cm |
| `prop in the ground` | The depth of the muzzle or the butt | 0.5 cm |
| `wrong gait` | How far a hand swings along the travel with the foot of its own side | 3 cm |
| | The bend of the carrying knee in a walk, as the legs pass and as the heel lands | 20 degrees |
| | How far the hips turn and tilt from side to side. The two limits are for the turn and for the tilt (`MotionLimits.walk_hips_turn`, `walk_hips_tilt`, `run_hips_turn`, `run_hips_tilt`) | walk: 6 and 4 degrees, run: 10 and 6 degrees |
| | The angle between the line from foot to foot and the way the hips face, at the longest point of a step of 35 cm or more. The feet of a walk, a run or a walk with fast turns must step along the hips (`MotionLimits.diagonal_step`, `GaitKind.Weave`) | 25 degrees |
| | The angle between a leg with its foot down and the trunk, seen along the front of the hips, in a walk, a run or a walk with fast turns. The two limits are for one leg and for both legs that slant to the same side (`MotionLimits.leg_slant`, `both_legs_slant`) | 12 and 6 degrees |

A crawl (`GaitKind.Crawl`) has its own faults in place of those of the other gaits. `animation_check.lying_faults` measures a person who lies still. Heights count from `BodyMoment.ground`.

| Fault | What it measures | Limit |
|---|---|---|
| `wrong gait` in a crawl | The height of the hips | 22 cm (`crawl_hips`) |
| | The bend of the straighter leg at the best moment for each side. The drawn leg must bend 45 degrees more than the other (`crawl_draw`) | 30 degrees (`crawl_straight_knee`) |
| | The median height of each elbow, and of each knee while its leg is drawn up, over its height at rest (`elbow_rest`, `knee_rest`) | 5 cm (`off_ground`) |
| | The height of the lower ankle | 13 cm (`crawl_boots`) |
| `wrong lying pose` | The height of the hips | 20 cm (`lying_hips`) |
| | The median height of each elbow and each knee over its height at rest | 5 cm (`off_ground`) |
| | The bend of each knee | 25 degrees (`lying_knee`) |

`animation_check.strap_faults` needs a list of `StrapMoment`: the points of a strap, the limbs near it with their radius, other surfaces that can hold it up, the shape of the prop and the way down, all in the space of the prop. A moment without `surfaces` and `prop_shape` is allowed.

| Fault | What it measures | Limit |
|---|---|---|
| `strap through a limb` | How often a limb goes through the strap between two moments. A limb that leaves past its own end is no fault | 0 times |
| `hidden strap` | How long the lowest point of the strap hangs less than a third of its free depth below the lower end, with no limb and no surface under the strap that holds it up | 0.2 s |
| | How long more than a third of the strap is inside the prop, held up or not | 0.2 s |

The free depth is the depth at which a strap of that length hangs between those two ends. A strap that has less than 3 cm of free depth is never called hidden for its depth.

- `hand off the grip` leaves out a hand that holds another prop, such as a magazine: `BodyMoment.holds_other_prop`. With `PropMoment.support_rear` the hand may rest anywhere between `support` and that point.
- `sway` and `crooked stance` leave out 0.4 s before a foot lifts and after it lands. The weight must move there.
- `sway` allows more when a hand cannot reach its place with the hips in the median pose. An arm is 65 cm long.
- `crooked stance` adds the slope between the two ankles. It leaves out a body that kneels, sits or lies.
- `twisted body` counts for a body that lies or falls too.
- The bend of a knee starts at the hip joint of the measured body: `BodyMoment.thighs`.
- `motion_faults` does not measure `wrong gait`. A game measures the gait of its own characters with `GaitKind.faults`. `GaitKind` says which faults count: the swing of the hips in `Walk`, `Crouch` and `Run`, a hand that swings with the foot of its own side in `Walk` and `Run` without a prop, and the carrying knee only in `Walk`. `Crawl` has only its own faults. `is_checked_clip` leaves out the faults of the swing. The build does not measure the swing of a clip, so give it only for a clip that you have judged yourself. `BodyMoment.feet_down` says which foot is on the ground, and `BodyMoment.planted` which foot stays on its place in the whole motion.
- `GaitKind.carrying_knee` gives the bend of the knee as the legs pass and as the heel lands, and `animation_check.hip_move` gives how far the hips move and turn from the first moment. Use them for a report without a limit.
- A shoulder at the butt holds a prop alone for 0.25 s, no longer.
- A prop needs the points `muzzle` and `butt` for the last two faults.
- These faults need a skeleton with two hands, two feet and the site `chest`.

## The animation compendium

Each production request names a movement and its inputs. Human requests are in `assets/animation/compendium/`. Animals use `assets/animation/SPECIES/compendium/`. The shared `assets/animation/compendium.json` lists the compiler and its required measurements for each kind. Keep the supplied tables unchanged. Record the rule behind every choice in the implementation. When the book gives a suggestion without a measurement, preserve that qualification. Do not add an invented pose, timing or transition.

1. Build into a fresh folder with `samples/studio/run.sh build NAME --trace --out FOLDER`. Add `--creature SPECIES` for an animal. Check the joint limits, contacts and the support of each phase.
2. Play the stored joint rotations through the studio. Run both supplied human checkers or the corresponding chapter 12 measurements for an animal. Check the final fitted animator separately for transitions and contact with other bodies. Retain the raw results when a more specific support test is needed.
3. Store the solved `.clip` and matching `.sources` together under the corresponding `built/` directory. Verify the game request, events, slots, contact windows and installed files. See [the production checks](compendium.md#dwar-production-checks) and [the coverage report](compendium-report.md).

### Standalone examples

Build the following examples into a separate folder. The third-person game loads the production library as a whole.

- `samples/studio/run.sh build run_compendium --out FOLDER` computes the clip. The solver, the style and the gaits of the engine take no part in it.
- `samples/studio/run.sh motion CLIP FILE` writes the joints of any built human clip as `motion.json` for `code/check.py` of the compendium. `CLIP` is a name in `assets/animation/built/` or the path of a `.clip` file. A relative path counts from `samples/studio/`.
- A motion with bones that switch on purpose, such as the step keys of an imported character, names them in its `motion.json`: `"switches": [{"frame": 31, "joints": ["elbow_l", "wrist_l"]}]`. `frame` is the first frame with the new pose, and `joints` are all joints that the switch moves. `python3 tools/compendium.py motion.json` then takes these jumps out of a copy and runs GATE-10 and GATE-11 of the unchanged `check.py` on it. All other gates read the motion as it is, and every other jump of every joint still fails. The report lists each switch with its size.
- `samples/studio/run.sh questions CLIP FOLDER` draws the two pictures for its questions: ten moments of one loop with their times.
- `samples/studio/run.sh rig` prints the rig sheet.

`rifle_reload_first_person.json` is a clip for the view from the eye only. It names the gun, the magazine, their grips and the place of the pouch, and holds no time and no angle.

- `samples/studio/run.sh build rifle_reload_first_person --out FOLDER` computes the clip and prints what it found: the stance, the time of each reach, how far each hand misses its place, and how deep it goes into a thing.
- The hand is exact where it touches the gun or a magazine that slides in the gun or the pouch. In the air the target gives way, never the joint.
- UPPER-8 sets reach timing. USE-1 allows the familiar pouch to be found by touch. The distance between magazines follows from the measured hand and magazine clearance, bounded by the reach of the same arm under UPPER-1.
- `samples/studio/run.sh eye CLIP FILE` draws ten moments from the eye of the player, and `film CLIP FOLDER` draws each frame.
