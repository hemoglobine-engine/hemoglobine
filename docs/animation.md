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

## Order of the work

1. Slice: skeleton, solver, a grip on a real prop, the checker, the contact sheet. It must prove that a pose looks right, that fingers touch and do not enter, and that bad clips are refused.
2. Runtime with states, layers and the first person.
3. Gaits, jump, changes of direction.
4. Body, features, clothes.
5. Clips: smoking, finger pistol, stone throw, rifle.
6. Studio and learning.
7. Sample, and a check of all clips.
