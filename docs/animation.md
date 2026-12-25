# Animation and characters

An author never writes the angle of a joint. The author writes goals: which hand holds which thing, which foot stands, where the weight is, and when. One solver makes the poses. A checker measures each clip and refuses a bad one.

## Decisions

1. **One solver for all.** The build, the studio and the game use the same code in Blood. So the studio shows exactly what the game plays.
2. **Sources are JSON.** A key of a bone in a `.bd` file is the thing that goes wrong, and a `.bd` file cannot see a prop. The studio must also write its corrections back into the source. A `.bdc` clip can still be converted and must pass the same checker.
3. **Bone names of the Unreal mannequin**: `pelvis`, `spine_01` to `spine_05`, `clavicle_l`, `upperarm_l`, `lowerarm_l`, `hand_l`, `index_01_l`, `thigh_l`, `calf_l`, `foot_l`, `ball_l`, and twist bones. Clips from other tools fit without a table.
4. **Joint limits in one form.** Each joint has three axes: flex, side and twist. Each axis has a lowest and a highest angle. A hinge has only flex. The solver works directly with these angles, so a pose outside the limits cannot come out.
5. **The clip is solved as one piece**, not frame by frame. The solver holds the contacts, keeps the point of support under the feet and keeps the motion smooth over all frames at the same time. So the weight shifts before a foot leaves the ground, and nobody has to write that.
6. **Style is data.** Delay from the trunk to the fingers, ease, overshoot, the spread of a bend over the spine and the lead of the head are numbers in `style.json`. The studio learns them from the clips that a person has corrected, and each other clip gets them at the next build.

## Modules

| Module | Concern |
|---|---|
| `skeleton` | Bones as data, joint limits, poses, mirror, proportions, sites such as `mouth` |
| `ik` | Goals and contacts, the solver for one pose and for a whole clip, a fast solver for one limb |
| `grip` | Shapes of props, grip points, fingers that close until they touch, gestures |
| `animation` | Clips, events, root motion, blend spaces, masks, additive layers, state machine, inertialization, foot IK, aim, look, recoil |
| `authoring` | Goals to clips, style, gaits for walk and run, learning |
| `animation_check` | Measures a clip, refuses it, draws the contact sheet |
| `character` | Body, proportions and features, skin weights, clothes, hidden skin |
| `character_view` | Draws characters, for the eye and for shadows |

`samples/animation` shows it in the first and in the third person. `samples/studio` is the tool.

## Add an animation

1. Write `assets/animation/clips/NAME.json`. Copy `smoke.json` for one hand, `rifle_ready.json` for two hands, `throw_stone.json` for the whole body.
2. Write keys, not poses. A key has a `time` in seconds and only what changes at that time:
   - `hands`: which `point` of the hand or of the held prop goes `to` which site (`mouth`, `chest`, `world`), and `at` which place.
   - `feet`: the place and the angle of a foot. A foot that no key moves stays on the ground.
   - `body`: `weight` on a foot, `bend`, `twist`, `side`, `turn`, `crouch`. Leave these out if the reach can decide them.
   - `look`: where the eyes go.
   - `pass`: the motion goes through this key without a stop.
3. Name the held props in `held`, with a grip of the prop. Never write an angle of a finger.
4. Build and check it: `samples/studio/run.sh build NAME`. The command names each fault with its time and its limit.
5. Correct the goals until the check says `passed`. `samples/studio/run.sh keys NAME FILE` shows the key poses, and what each goal costs. Two large numbers are two goals that pull against each other.
6. Look at the contact sheet `out/NAME.png`: three sides and the first person. The check cannot see that a motion is ugly.
7. Copy the clip to `assets/animation/built`. Add it to `humanoid.states.json` as a state, or play it in a slot such as `upper_body`.
8. Measure it in motion: `samples/animation/run.sh --measure NAME --at 4` prints the worst jump of a joint and the longest slide of a foot. `--stress 60` does this with random input.

Never call a clip good before steps 4, 6 and 8. Never loosen a limit to pass the check.

A walk or a run has no keys. Add a line to `assets/animation/gaits.json` with its speed, its cycle and the share of time on the ground. Then add it to a blend space in `humanoid.states.json`.

## Correct an animation by hand

`samples/studio/run.sh live NAME --front` opens the window. `/` shows the keys.

1. Drag a blue point: a hand, an elbow, a foot, the hips or the look. Drag a key on the timeline.
2. A draft shows at once. The whole clip and its check follow after some seconds.
3. Press A when the clip is good. The studio approves it as soon as it passes the check. The clip becomes an example, and it keeps the style of that moment for ever.
4. Run `samples/studio/run.sh learn`. It compares the first version of each approved clip with the approved one. It changes the numbers of `style.json` that explain the difference: delays, ease, stiffness of each group, the relaxed posture.
5. Run `samples/studio/run.sh build`. All other clips now have the new style.

`learn` tests itself. It learns from all approved clips but one, and measures that one. It writes nothing if this does not help, or if a clip fails the check with the new style. `learn --dry` only tells the change.

## Add a prop

1. Write `assets/props/NAME.json`: the mass, `shapes` (capsules in metres), `points` and `grips`.
2. A grip names the place of the palm and what each finger does. A finger can touch a point (`contacts`), or it can close until it touches the shape.
3. `samples/studio/run.sh hands FILE` shows all grips.
4. Add a model with the same name to `samples/animation/models`, or let `models.sh` make one from the shapes.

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
4. The engine does the rest: weights, the fit on each body, room over the layer below, and no skin under the cloth.
5. Look at it on all four bodies: `samples/animation/run.sh --body 1 --do crouch_walk --picture FILE`. Look at the armpits, the crotch and the knees.

## Change a body

A person is a list of sliders between -1 and 1, such as `weight`, `muscle`, `shoulders`, `jaw_width`, and a height. `assets/bodies/human.features.json` says what a slider does. An effect moves the skin near a bone, or it makes the bones of a group longer. Clothes and clips fit each body, because a clip stores goals beside its angles.

`assets/bodies/source/make.sh` makes the mesh of the body in Blender with Baku. Run it only to change the form of the body itself.

## Add a creature

1. Write `assets/skeletons/NAME.json`: bones with `flex`, `side` and `twist` limits, the mass of each part, `feet`, `limbs`, `sites` with an eye, and capsules.
2. Write its gaits, its style with one posture, and its limits.
3. Build the clips and look at the sheets. Without a body the sheet draws the capsules.
4. Make a body mesh with the same bone names.

## Known limits

- The first person shows no arms in a walk or a run with empty hands.
- The studio cannot change a gait with the mouse.
- The clips have no motion of the face.
