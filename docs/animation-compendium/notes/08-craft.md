# 08 Animator craft turned into rules a machine can follow

Collected 2026-12-25. Everything below is paraphrased from the listed sources. Nothing comes from memory.

How to read this file:

- `[Cn]` is the source id. No id means a remark of mine about the sources, and it is marked **Note** or **(calc)**.
- **(calc)** is arithmetic on a number of the source (frames to seconds, radians to degrees, phase fractions). It is not a claim of the source.
- "Read" column: **T** = I read the raw text myself. **X** = the page was opened with WebFetch, which returns a small model's extraction of the page, not the raw text. Check an X fact against the page before you quote it as exact.
- Trust column: **A** = published paper, or named professional. **B** = teacher, school or studio blog. **C** = forum, student work, marketing text or no author.

## 1. Sources

| Id | Title | Author | Year | URL | Read | Trust |
|---|---|---|---|---|---|---|
| C1 | Principles of Traditional Animation Applied to 3D Computer Animation | John Lasseter (Pixar) | 1987 | https://www.ics.uci.edu/~fowlkes/class/ics162/exercises/lasseter.pdf | T, full | A |
| C2 | 04. Animating a walk cycle | Jahirul Amin, CAVE Academy | 2020 | https://caveacademy.com/?p=10258 | X, full | B |
| C3 | 05. Animate a character lift weight | Jahirul Amin, CAVE Academy | 2020 | https://caveacademy.com/?p=10305 | X, full | B |
| C4 | 06. How to animate a jump | Jahirul Amin, CAVE Academy | 2020 | https://caveacademy.com/?p=10622 | X, full | B |
| C5 | Run Cycles: How to Animate a Run Cycle in Maya | Harvey Newman, Animworks | 2026 | https://anim.works/?p=32499 | X, full | B |
| C6 | Art of the Hold | Rex Ahn, Animworks | 2026 | https://anim.works/?p=25924 | X, full | B |
| C7 | The Key Poses of a Run Cycle | AnimSchool, lecture of Angelo Sta Catalina | 2024 | https://blog.animschool.edu/2024/04/10/the-key-poses-of-a-run-cycle/ | X, full | B |
| C8 | Walk Cycle Animation Tips | AnimSchool, Janel Drewis | 2024 | https://blog.animschool.edu/2024/03/14/walk-cycle-animation-tips/ | X, full | B |
| C9 | Animating Weight | AnimSchool, lecture of Anthea Kerou | 2025 | https://blog.animschool.edu/2025/05/02/animating-weight/ (read on the tag page `animating-force`) | X, full | B |
| C10 | Blocking Plus Workflow: Arcs | AnimSchool, Jean-Luc Delhougne | 2025 | https://blog.animschool.edu/2025/08/15/blocking-plus-workflow-arcs/ (read on the tag page `arcs`) | X, full | B |
| C11 | Blocking Plus Workflow: Timing | AnimSchool, Jean-Luc Delhougne | 2025 | https://blog.animschool.edu/2025/08/08/blocking-plus-workflow-timing/ | X, full | B |
| C12 | Blocking Plus Workflow: Breakdowns | AnimSchool, Jean-Luc Delhougne | 2025 | https://blog.animschool.edu/2025/08/22/blocking-plus-workflow-breakdowns/ | X, full | B |
| C13 | What Makes an Appealing Pose? | AnimSchool, Brendan Kirschbaum | 2025 | https://blog.animschool.edu/2025/01/03/what-makes-an-appealing-pose/ | X, full | B |
| C14 | The 12 principles of animation in video games (book excerpt, "Game Anim") | Jonathan Cooper | 2019 | https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games | X, full | A |
| C15 | Head over heels: Upper body movement in gameplay | Simon Unger (IO Interactive) | 2012 | https://gamedeveloper.com/art/head-over-heels-upper-body-movement-in-gameplay | X, full | A |
| C16 | Anatomy of an Enemy Attack in Dark Souls 3 | Jerry Zhang | 2022 | https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3 | X, full | B |
| C17 | Adding Weight to Your Game Design Part 2: Anticipation | Michael Jungbluth | 2010 | https://gamedeveloper.com/design/adding-weight-to-your-game-design-part-2-anticipation | X, full | B |
| C18 | 5 tips to make your game animations better | Dave Bleja | 2016 | https://gamedeveloper.com/design/5-tips-to-make-your-game-animations-better | X, full | B |
| C19 | Anatomy of a Walk Cycle, Part 1 | Alex Kanaris-Sotiriou, Polygon Treehouse | 2019 | https://www.polygon-treehouse.com/blog/2019/1/30/anatomy-of-a-walk-cycle | X, full | B |
| C20 | Anatomy of a Walk Cycle, Part 2 | Alex Kanaris-Sotiriou | 2019 | https://tom-jones-5wlt.squarespace.com/blog/2019/2/1/walk-pt2 | X, full | B |
| C21 | Animation Tips, Part 2 | Alex Kanaris-Sotiriou | 2018 | https://tom-jones-5wlt.squarespace.com/blog/2018/2/9/animation-tips-part-2 | X, full | B |
| C22 | Limp walk cycle (critique thread) | Polycount users Hirnwirbel, monster, Hito | 2015 | https://forums.polycount.com/discussion/156528/limp-walk-cycle | X, full | C |
| C23 | How To Animate A Sneak | Fabio Gioffre, Wacom blog | 2025 | https://community.wacom.com/en-au/how-to-animate-a-sneak-walk-cycle | X, full | B |
| C24 | Animate a Sneaky Walk with Monty | Alexander Williams, Escape Studios | 2024 | https://escapestudiosanimation.blogspot.com/2024/02/animate-sneaky-walk-with-monty.html | X, the post; page cut at 100,000 characters | B |
| C25 | Buffing Animation to a High Sheen | "Kevin" (synchrolux.com), relayed by Steve Hulett, TAG blog | 2008 | https://animationguildblog.blogspot.com/2008/06/ | X, the post; page cut at 100,000 characters | B |
| C26 | Character Animation: Principles and Practice | Michael B. Comet | 1999 | https://comet-cartoons.com/3ddocs/charanim/index.html | X, full | B |
| C27 | Things to Think about while you are animating a human | "Man.With.The.Scar", Key to Keyframes | 2011 | https://keytokeyframes.blogspot.com/2011_05_22_archive.html | X, full | C |
| C28 | Walk workflow (upper body, hips) | "williamsblogger", Surviving Animation | 2010 | https://survivinganimation.blogspot.com/2010/01/walk-workflowupper-body-hips.html | X, full | C |
| C29 | Methods for Exploring Expressive Stance (preprint) | Michael Neff, Eugene Fiume | 2005 | https://www.cs.ucdavis.edu/~neff/papers/stancePrePrint.pdf | T, full | A |
| C30 | Integrating Age Attributes to Virtual Human Locomotion | Le, Boulic, Thalmann (EPFL) | about 2003, year not printed in the text | https://www.isprs.org/proceedings/XXXIV/5-W10/papers/le.pdf | T, full | A |
| C31 | The Effects of Constraining Head Rotation on Eye and Whole-Body Coordination During Standing Turns at Different Speeds | Hollands, Khobkhun, Ajjimaporn, Robins, Richards | 2022 | https://researchonline.ljmu.ac.uk/id/eprint/17597/ | T, methods, results, discussion | A |
| C32 | Tips on Making Fluid and Powerful Animations (report of the GDC 2014 talk of Mariel Cartwright) | Arti Sergeev, 80.lv | 2020 | https://80.lv/articles/tips-on-making-fluid-and-powerful-animations | X, full | B |
| C33 | Locomotion System Design | MoCap Online team | 2026 | https://mocaponline.com/blogs/mocap-news/locomotion-system-design-guide | X, full | C |
| C34 | Sword & Melee Weapon Animation | MoCap Online team | 2026 | https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide | X, full | C |
| C35 | Animation Guide, Motion Matching for Unity | not named | no date | https://motion-matching-for-unity.readthedocs.io/en/latest/animation-guide/ | X, full | C |
| C36 | Animating Turn Animations, CryENGINE 3 manual | Crytek | no date | https://www.cryengine.com/docs/static/engines/cryengine-3/categories/1114113/pages/1310811 | X, full in two parts | A |
| C37 | Anatomy Of A Successful Attack (2.0) | Ben Ruiz (Aztez) | 2014 | https://aztez.com/blog/2014/01/06/anatomy-of-a-successful-attack/ | X, full | A |
| C38 | Pixelblog 9, Melee Attacks (2D pixel art) | Raymond Schlitter | 2018 | https://www.slynyrd.com/blog/2018/9/8/pixelblog-9-melee-attacks | X, text only, times are inside GIFs | B |
| C39 | How Overwatch's first-person animation breathed life into heroes (report of Matt Boehm, GDC 2017) | HyunJun Lee, Inven Global | 2017 | https://www.invenglobal.com/articles/1187/how-overwatchs-first-person-animation-breathed-life-into-heroes | X, full | B |
| C40 | How to Animate a Character Running (2D) | Pilar Newton, Tuts+ | 2016 | https://design.tutsplus.com/tutorials/animation-for-beginners-how-to-animate-a-character-running--cms-25730 | X, full | B |
| C41 | How to Animate a Head Turn (2D) | Pilar Newton, Tuts+ | 2016 | https://design.tutsplus.com/tutorials/animation-for-beginners-how-to%20animate-a-head-turn--cms-26487 | X, full | B |
| C42 | Weight Lift Feedback and Final Animation (student with written corrections) | Scott Moore, Ulster University | 2024 | https://blogs.ulster.ac.uk/scottmoore/?p=2481 | X, full | C |
| C43 | Run cycle guide (2D) | Adobe, no author | no date | https://www.adobe.com/uk/creativecloud/animation/discover/animation-run-cycle.html | X, full | C |
| C44 | Animation Walk Cycles Masterclass | Studio Liddell, no author | no date | https://studioliddell.com/news/animation-walk-cycles-masterclass-build-studio-quality | X, full | C |
| C45 | The 10 mistakes people make when posing characters | Adam Ming | 2025 | https://artgym.substack.com/p/mistakes-people-make-when-posing | X, full | B |
| C46 | Process of Turning (thread) | Daz 3D forum users | 2018 | https://www.daz3d.com/forums/discussion/comment/3596416 | X, full | C |
| C47 | Standing long jump breakdown (student) | Xiaomeng Jiang | 2025 | https://25013834.myblog.arts.ac.uk/?p=33 | X, full | C |
| C48 | How to Keep Your CG Characters Alive | Alexander Williams | 2018 | https://animationapprentice.blogspot.com/2018/10/how-to-keep-your-cg-characters-alive.html | X, the post; page cut at 100,000 characters | B |
| C49 | Animation basics: 5 pro tips for getting your character to walk | Rob Redman, Creative Bloq | 2015 | https://www.creativebloq.com/3d/animation-basics-5-pro-tips-getting-your-character-walk-71515773 | X, full | B |

C2, C3, C4 share one author. C7 to C13 share one school. C19 to C21 share one author. Count them as three voices, not thirteen.

## 2. Walk

### 2.1 Timing

- One step in 12 frames at 25 fps, loop of 24 frames, frame 25 equals frame 1 and is not played [C2]. (calc) 0.48 s per step.
- Most people walk one step per 12 frames at 24 fps, about two steps per second [C8]. (calc) 0.50 s per step.
- Teaching walk: 16 frames per step, cycle of 32 [C24]. Same layout with extremes on frames 1, 17 and 33 [C28]. Neither gives a frame rate.
- Old 2D work often used 8 or 16 frames per step because 12 is harder to divide by hand [C8].
- Normal walk: a foot is on the ground about 60% of the cycle and in the air about 40%. Above 50% ground time it is a walk, below 50% it is a run. Ground time grows a little when the walk gets slower and shrinks when it gets faster [C30].

### 2.2 Key poses, 24-frame loop at 25 fps [C2]

| Pose | Frame | Phase of the cycle (calc) | Hips | Legs and feet | Upper body |
|---|---|---|---|---|---|
| Contact | 1, mirrored 13 | 0.00, 0.50 | centred between the feet, turned toward the front leg | front foot on its heel, back foot on its ball, both feet turned out a little | shoulders turned against the hips, arms opposite to legs, hands drag |
| Down | 4, mirrored 16 | 0.125, 0.625 | lower, weight goes onto the front leg | front foot flat, back foot on its toe | hands still catch up with the arms |
| Passing | 7, mirrored 19 (calc) | 0.25, 0.75 | shifted over the support leg, a little higher | support leg straight under the body, other leg comes through, its toes drag | spine, hips and shoulders straight, arms down at the sides |
| Up | 10, mirrored 22 | 0.375, 0.875 | a little higher again, turned toward the moving leg | back foot rolls off, toes of the front foot drag | shoulders opposite to the hips |

- Contact is heel first, hips are lowest in Down and highest in Up [C8].

### 2.3 Foot

- After contact the foot needs four frames to be fully flat: roll reaches zero two frames after contact, toes slap down about one frame later [C2]. (calc) roll zero at 0.08 s.
- While the foot is flat it moves back at constant speed in an in-place walk. Any other speed curve slides [C2].
- The supporting foot stays locked for its whole contact window. Correct the root or the hips around the foot, do not move the foot [C44].
- Straight parallel feet look like a penguin march. Turn the feet out a little [C2].

### 2.4 Hips

- Sideways: hips move over the weight-bearing foot on every step [C19, C20, C21].
- Yaw: hips turn with the forward leg and make the stride longer. Without yaw the steps are tiny and mechanical [C19].
- Roll: the pelvis is higher on the weight-bearing side [C19, C21].
- When the foot plants, that side of the hip goes up quickly and holds until the other foot plants. With contact on frames 1 and 17 of a 32-frame cycle the main hip action is at frames 3 and 19, two frames after contact [C28].
- The weight starts to move on heel contact, is complete when the foot is flat, and leaves while the foot rolls forward [C28].
- Path of the hips seen from the front or behind: a figure of eight [C2, C28].
- Hip side shift takes only a couple of frames for a human and longer for a very big creature [C27].
- The body centre moves ahead of the feet in the direction of travel, and the faster the move the bigger that offset [C21].

### 2.5 Offsets up the body

- Hips start the walk, then leg. For a twist the order is hip, torso, shoulder, arm, wrist, fingers [C1].
- Spine twists against the hips and the twist grows step by step up the spine [C2].
- Neck keys two frames later than the spine, head keys one or two frames later than the neck [C2]. (calc) head 3 to 4 frames, 0.12 to 0.16 s, after the spine at 25 fps.
- Forearm and hand keys later than the upper arm, with small finger movement [C2]. One or two frames is often enough to break the robot look [C20].
- The head nods a little after the hip drop, and chest and belly follow the impact [C20].

### 2.6 Loop

- First and last key must have the same value and also the same tangent. Equal values alone still pop [C21, C2].
- Make the last frame equal to the first, but do not show both [C2, C8].
- Check three cycles in a row for pops, root jumps and speed changes [C35]. Play it backwards to find broken arcs and missing weight shifts [C2, C44].

## 3. Run

### 3.1 Timing at 24 fps [C5]

| Kind | Frames per step | Cycle | Seconds per step (calc) |
|---|---|---|---|
| Jog | 10 to 12 | 20 to 24 | 0.42 to 0.50 |
| Run | 8 | 16 | 0.33 |
| Sprint | 6 | 12 | 0.25 |

- The article says "per stride", but its cycle is two of them, so I list it as per step. **Note.**
- Contact and Down can be only one frame apart. The top of the flight is half way between Push and the next Contact [C5].
- Run animation needs a pose on every frame, not every second frame [C5].

### 3.2 Poses

| Pose | Description |
|---|---|
| Contact | Foot lands closer under the body than in a walk, often on the ball. Body leans forward, more at higher speed [C5]. Landing leg nearly straight [C7] |
| Down | Lowest, most compressed. Ground leg clearly bent. Deeper and sharper than in a walk [C5, C7] |
| Push | Ground leg fully extended, drives up and forward [C5]. In some runs the body is already in the air here [C7] |
| Peak | Both feet off the ground, body highest, legs scissor [C5]. Knees keep about the angle of the pose before [C7] |

- Straight leg in Contact against bent leg in Down is what shows weight [C7].
- Realistic run: feet closer together, landing close to the body centre, on the ball. Exaggerated run: foot lands far in front, on the heel [C7].
- Elbows bent near 90 degrees, arms opposite to legs, hands on long arcs [C5]. Stretched arms read as marching [C43].
- Arms start one frame off the legs and one frame off each other [C5].
- Head and chest stay nearly level and on target [C5].
- Spine long in the air, short in Down, same volume [C5].
- 2D cycle of 12 drawings: contact 1, plant 2, lift-off 5, second flight drawing 6 already lower than 5, mirrored contact 7 [C40].

## 4. Walks with a state

### 4.1 Mood

| State | Change to the normal walk | Source |
|---|---|---|
| Angry | feet lifted higher in the Up pose | C2 |
| Depressed | less arm swing, head low | C2 |
| Excited, happy (hops) | fast, head up toward the goal, very short ground time | C1 |
| Sad (hops) | each hop slower than the one before, long ground time, head down | C1 |
| Child | chest leads, arms swing freely | C44 |
| Exhausted adult | shorter stride, head late, pelvis carries more of the action | C44 |

### 4.2 Old age [C30]

- Speed in m/s = 1.669 - 0.0119 x age, for ages 60 to 99. (calc) 0.96 at 60, 0.72 at 80, 0.49 at 99.
- Many old people cannot walk faster than 1.4 m/s.
- Ages 60 to 72: slower, shorter steps, fewer steps per minute, less up and down of the body. Ages 72 to 86: arms and legs lose their normal coupling, extra movements appear. Ages 86 to 104: irregular step rhythm and no arm swing.
- Shorter and broader steps, longer time with both feet down.
- To go faster, old people take more steps per minute. Young people take longer steps.
- Smaller range in hip, knee and ankle, less pelvis turn and tilt, less elbow movement, less push from the toes.
- **Note.** So "old" is not "normal walk played slower". Scale hip flexion down and let the step rate rise with speed.

### 4.3 Sneak

- 24 frames per step, 48 per cycle [C23, C24]. No frame rate given in either.
- Version A [C24]: contacts at 1 and 25, body low and forward at 9 and 33, body back and knee lifted high at 21 and 45. Toes touch before the heel. More up and down than in the normal walk. **Note:** the extraction also names 33 as a contact frame, which contradicts the rest of the same list.
- Version B [C23]: contacts at 1, 25, 49 with chest and pelvis raised, head bent down, feet on tiptoe, arms back with raised hands. Passing at 13 and 37 with the body lowered, pelvis and chest leaning forward. Slow step that speeds up into the next contact. Hair drags.

### 4.4 Limp

- A viewer must see at once which leg hurts. Make the speed difference between the two legs large. If both steps take the same time, make the poses differ: relaxed and upright on the good leg, strained on the bad leg [C22].
- Bad leg: foot turned, knee not bent. Upright trunk. A bent trunk reads as tired, not as limping [C22].
- With a cane: real weight on it, elbow straightens and that shoulder goes up while leaning in [C22].

### 4.5 Carrying a heavy box [C42]

- Body leans back against the load, hips further back, box close to the body, arms straight.
- Much wider stance, legs outward like a triangle, feet turned out.
- Knees never straight during the whole walk, hips drop more in every Down.
- Walk much slower. The back foot stays flat while the other foot is in the air. The heel lifts only in the contact pose.
- The hips go forward only after the front foot is firmly down.
- The box is slightly tilted because one arm is stronger.

## 5. Weight, heavy against light

- Weight is read from the spacing of the poses, not from the poses or the model. Two equal objects look different in weight by timing alone [C1].
- Heavy: slow to start, slow to stop, slow to change direction. Light: starts at once, stops soon [C1].
- A giant moves slower than a man, a tiny character moves quicker [C1].
- Heavy walker: more sudden and less smooth weight transfer [C19], stronger impact and more visible drop [C20], body settles over the support and dips before it rises [C44]. Slower stride [C49].
- Equal timing of all poses makes the character hover [C44].
- Same run cycle on a heavy and a light character with no visible difference means weight is missing [C5].
- Little effort with big movement reads as a light object. Big effort with little movement reads as a heavy one [C9].
- A heavy object does not give at once. The arms give before the object does. Add irregular frames for strain [C27].
- Feet spread under the load when they take weight [C20].

### 5.1 Lift, pose by pose [C3], 25 fps, blocking keys every 2 to 4 frames

1. Look at the object: weight on one side, fingers loose, one hand faster than the other.
2. Go down: hips move back out for balance, spine in a strong C, knees wide, object near the hips, both hands under it.
3. Anticipation: go a little lower first.
4. Lift: hips lead, then up the spine, then down the arms. Object near the chest, legs still very bent.
5. Rest the object on the knees, change the grip.
6. Last push: feet move, body lowers, hips under the object, spine changes from C to the opposite curve, legs straighten, up onto the balls of the feet.

- The body centre stays over the feet at all times [C3].
- Slow timing and tight spacing for weight, wide spacing for a ping-pong ball [C3].
- Hands and object move as one. A small overlap of hand into object is better than a visible gap [C3].
- If the first try fails, show a new grip and a harder second try [C9].

## 6. Anticipation, action, recovery

- An action has three parts: preparation, action, ending [C1, C26].
- The faster the action, the more anticipation it needs, or the viewer misses it [C1, C26, C6]. Example: an exit of only 3 or 4 frames worked because the anticipation was long [C1].
- A slow action needs very little anticipation [C1].
- Bigger payoff, longer anticipation. Small anticipation promises a small action [C17, C14].
- Before a jump the anticipation often lasts more frames than the jump [C11]. Give the top of the jump some hang time [C11].
- Movement out of rest needs it too: the weight shifts before the foot lifts [C26].
- A windup held as a moving hold, not as a frozen one, reads as stored energy [C6].
- Two strong poses may need only three frames between them [C12].

### 6.1 Jump

Example of a standing long jump, 100 frames at 24 fps, student work [C47]:

| Phase | Frames | Seconds (calc) |
|---|---|---|
| Preparation, deepest crouch at 30 | 1 to 30 | 1.25 |
| Take-off, arms drive from 38, feet leave at 45 | 30 to 45 | 0.63 |
| Air, top at 60 | 45 to 72 | 1.13 |
| Landing, ground contact at 80, settled at 100 | 72 to 100 | 1.17 |

**Note.** The page puts "landing preparation" at 72 and ground contact at 80, so real air time is 45 to 80. (calc) 35 frames, 1.46 s. That is long for a human jump by C47's own numbers, so take the pose order from it and not the air time.

- Before the crouch: up onto the balls of the feet, arms up, then swing back into the crouch [C4].
- Crouch: one big C from hips through neck to head. Take-off: legs straight, spine straighter, arms through [C4].
- Rise and fall take equal time. Keys sit close together at the top and wide apart near the ground [C4].
- In the air one leg is late and the arms are offset [C4].
- Landing goes lower than the crouch before the jump. While the hips already rise, the spine still goes down. Without that the body is one lump [C4].
- Toes slam down within a couple of frames on landing [C4]. The feet land a few frames apart and the arms move longer [C26].
- Spine, neck and head each late by a couple of frames [C4].
- Never stop dead after landing: extra step, weight shift or small bounce [C11].

## 7. Squash, stretch, follow-through, overlap, arcs, spacing

- Volume stays constant: scale up along the path, scale down on the two other axes, and turn the scale axis into the direction of movement [C1]. (calc) In 3D, a stretch of s along the path needs 1/sqrt(s) on each of the two other axes. In 2D, half the height needs double the width [C26].
- A jointed body squashes by folding and stretches by extending. It needs no scaling [C1]. In games this means long legs at take-off and landing [C14].
- Rigid things do not squash. Soft parts squash more than hard parts [C1].
- If a fast object does not overlap itself from one frame to the next, the eye sees separate pictures. Stretch it until the positions nearly touch, or use motion blur [C1].
- Loose parts drag behind and stop later. Heavier parts drag further and settle longer, light parts drag less and stop sooner [C1].
- Two feet of a character in a very fast exit left one or two frames apart [C1].
- After a landing the follow-through came two frames after the base touched the floor [C1].
- Joints stop one after another along the limb. The hand stops a little after the arm [C26].
- A second action starts before the first one is complete [C1].
- Head overlap: after the stop the head goes a little past and settles back [C41].
- Game version: one frame past the final pose, then back [C32]. Faster motion gets more overshoot [C38].
- After a punch the head snaps after the body has stopped [C14].
- Even 3 frames of ease make a limb less stiff. Never go from full speed to zero in one frame [C26].
- Fast in, slow out gives a weapon weight without a late reaction [C14].
- Every hand, head and foot path is a curve. A head turn dips or rises a little half way [C26].
- With rotation or position keys far apart, fast moves flatten the arc. Keep the path curve and the timing curve separate [C1].
- IK feet and hands move in straight lines between keys. They need extra keys for an arc [C2, C3, C4].
- Too clean arcs look floaty [C14].
- One spline problem to test for: overshoot just before or after a big change of value, for example a foot that sinks into the floor before a jump. Fix: flat tangents or an equal key next to the extreme [C1].

### 7.1 What the number of in-betweens says, head moving from one shoulder to the other [C1]

| In-betweens | Reads as |
|---|---|
| 0 | hit by a tremendous force |
| 1 | hit by a hard object |
| 2 | nervous twitch |
| 3 | dodges |
| 4 | crisp order |
| 5 | friendly invitation |
| 6 | sees something attractive |
| 7 | tries to see better |
| 8 | searches |
| 9 | considers |
| 10 | stretches a sore muscle |

C26 gives the same idea in frames without a rate: 5 frames a hit, 30 a "no", 60 a neck stretch.

## 8. Holds and idle

- A 3D character that stops completely looks dead. A drawn one can hold still [C48].
- Copy the last pose to ten frames later and change it a little in the direction in which the body was already moving [C4]. No rate on that page. (calc) 0.4 s at the 25 fps of C2 and C3.
- Arrive a little before the extreme of the pose and use the hold to finish it [C6].
- After a tense pose do the reverse: extreme early, then arms sink and fists loosen slowly [C6].
- Use a different amount of drift for every body part. All parts freezing on the same frame is the mistake [C6].
- Breath: high in the chest for a nervous character, belly for a relaxed one, more effort for an exhausted one [C6]. Fast and shallow for nervous [C27]. The breath passes through belly, chest, shoulders and neck, not one bone [C27].
- Hair, cloth and capes keep moving and settle after the body [C6].
- Fast blink reads as alert, slow blink as tired [C26]. In a head turn the eyes are closed in the middle pose [C41].
- Two objects that touch need more than one frame of contact, or nobody sees it [C27].

## 9. Posing

- The pose must read as a black shape. If it does not, it is a weak pose [C26, C1]. Put the acting hand to the side of the body and not in front of it [C1].
- One line of action through the whole figure, from the toe through leg and trunk to the end of the hand or prop [C13]. No line of action means stiff, whatever the detail [C45].
- Twins: both arms or both legs in the same position doing the same thing look wooden. Every part must differ a little from its partner, in pose [C1] and in time [C26].
- Untwinned stretch: feet turned slightly differently, head turned to one side, chest turned and tilted so that one arm is higher, that arm starts first [C1].
- Standing start pose: hips tilted a little, shoulders tilted the other way, hips over one leg, head toward the goal, feet at a slight angle, knees bent [C4].
- Lifting the right foot tilts the hips and moves the weight to the left foot first. **Source is weak:** a student page (https://isicazy.myblog.arts.ac.uk/?p=148), used only for this line.
- Character looks as if it falls: move the body centre over the foot that carries the weight [C21].
- Low momentum rule for balance: the ground projection of the mass centre is inside the outline of the feet [C29]. Near the edge of that outline the pose is more exciting [C29].
- Pushing: feet behind, trunk forward. Upright trunk makes the object weightless [C9].
- Too many twists and gestures are a mistake as well [C45].

### 9.1 Posture and meaning [C29]

- Trunk toward an object is attraction, away from it is repulsion.
- Chest forward: pride. Belly forward: no bodily pride. Head forward: a thinker. Elbows near the body: humble. Elbows out: arrogant. Shoulders up: tension.
- Hunched shoulders, trunk forward, sunken chest: sad. Shoulders up: joy or hot anger. Shoulders forward: disgust, despair, fear.
- The head should not turn the full way to a target. Eyes do part of it, above all in a casual, indifferent or frightened character.

### 9.2 Spine shapes as numbers [C29]

Joint angle = amplitude x weight. Side view (sagittal) weights, positive bends forward **(sign is my reading of the hunched pose)**:

| Shape | Abdomen | Chest | Neck | Head |
|---|---|---|---|---|
| Large S | 0.15 | -0.10 | -0.12 | -0.10 |
| Large C | 0.15 | 0.15 | 0.15 | 0.10 |
| Small S | 0.15 | -0.20 | 0.06 | -0.10 |
| Small C | -0.15 | 0.30 | 0.15 | 0.10 |

Front view (coronal) weights:

| Shape | Abdomen | Chest | Neck | Head |
|---|---|---|---|---|
| Large S | 0.08 | -0.10 | -0.12 | -0.06 |
| Large C | 0.15 | 0.15 | 0.12 | 0.06 |
| Small S | 0.15 | -0.20 | 0.12 | 0.06 |
| Small C | -0.15 | 0.30 | 0.12 | 0.06 |

- "Old man" extreme: Large C with amplitude 2.6, knee bend 0.9, mass centre moved back 0.2. (calc) if radians, as the table of the reach pose says: abdomen, chest, neck 22 degrees each, head 15, knees 52.
- "Soldier" extreme: Small S with amplitude 2.2, extra abdomen angle -0.7, knees 0, mass centre moved forward 0.3. The unit of the mass centre is not given.
- Knees start to bend only near the end of the way from upright to hunched. Do not blend all joints at the same rate.
- A small negative amount of the coming pose is a ready-made anticipation.
- Small random changes of the shape values keep a character from holding one identical pose.

## 10. Turning, starting, stopping

### 10.1 Turn on the spot by 180 degrees, measured on 12 healthy young adults [C31]

Start of rotation after the cue, in seconds:

| Turn time | Eye | Head | Chest | Pelvis | Leading foot | Trailing foot |
|---|---|---|---|---|---|---|
| fast, 1.5 s | 0.55 | 0.56 | 0.57 | 0.55 | 0.67 | 0.89 |
| slow, 3 s | 0.63 | 0.67 | 0.68 | 0.66 | 0.86 | 1.29 |

- (calc) Leading foot starts 0.11 s after the head in a fast turn and 0.19 s in a slow one. Trailing foot 0.33 s and 0.62 s after the head. At 30 fps: 3 and 6 frames, 10 and 19 frames.
- Head, chest and pelvis start almost together. The difference between them is in the angle: the head is ahead of the chest by up to 20.7 degrees (fast), 12.6 (2 s), 9.3 (slow).
- Steps for 180 degrees: 3.5 (fast), 4.1 (2 s), 4.8 (slow). Foot turn per step: 77, 68, 61 degrees.
- **Note.** So a slow turn has more and smaller steps, not the same steps played slower.

### 10.2 Craft view

- Order for a standing turn: eyes, head, hips, then the foot lifts and swings, the outer leg plants, the other leg steps back and plants [C46].
- Eyes lead the head [C1].
- Turn of 90 degrees while running, to the right in the article: first plant with the foot in front of and outside the body centre to brake, second plant behind and outside to push. The body turns under a head that stays nearly still [C15].
- The body turns around its own centre, not around the planted foot. A hard foot lock makes the body swing around the floor point [C15].
- Pivot: plant, turn through, push off [C33]. Give reversals of 180 and 90 degrees their own animation [C33].
- Turn clip length 0.3 to 1 s [C35].
- Engine example, run start with reversal: root keeps its old direction until frame 10, turns linearly from 13, done at 16 [C36]. The text also says the change takes frames 10 to 16. No frame rate.
- Start: weight shift, push with the first foot, lean into the direction. Stop: slight forward lean that goes back to upright [C33].

## 11. Limits of games

- Player character: as little anticipation as reads. Too little has no weight, too much feels unresponsive. Enemies get longer anticipation because the player must read it [C14].
- One frame of anticipation is already much better than none [C32].
- Jump: the body mass leaves the ground at once, and only light parts show the anticipation [C18].
- Too long a recovery is as bad as too long an anticipation. Mark the frame at which control returns, before the end of the clip [C14].
- Response: 50 to 100 ms feels tight, above 100 ms is noticed, about 200 ms feels slow [C16, which quotes Mick West].
- Real speed looks too slow in a game. Hold key poses longer than in life [C14].
- Instant full speed with no lean and no push-off looks weightless [C14].
- The head is what the player sees most, more than the feet. Spend effort there and on starts, stops and turns [C15].
- First person: nothing may cover the aim point, reloads included [C39].
- Foot speed must equal root speed. A walk made for 1.5 m/s and moved at 2.5 m/s skates [C33].
- All gaits start on the same foot, with the same number of steps and the same arm phase, or blends cross the feet [C36, C33].

### 11.1 Attack times

| Item | Value | Source |
|---|---|---|
| Enemy warning plus strike | at least 340 ms, longer for a new move. (calc) 10 frames at 30 fps, 20 at 60 | C16 |
| Strike with active hit area | 2 to 4 frames, rate not given | C16 |
| Weapon swing | at most 6 frames, rate not given | C37 |
| End pose plus return, chance for the player | at least 170 ms, usually the longest phase | C16 |
| Light attack, all | 20 to 35 frames at 30 fps, swing 6 to 12, anticipation 0.1 to 0.2 s | C34 |
| Heavy attack, all | 45 to 80 frames at 30 fps, swing 12 to 24, recovery 0.8 to 1.5 s | C34 |
| Freeze on hit | 1 to 4 frames [C34], "a few" for both fighters [C37] | C34, C37 |
| Fastest point of the swing | 60 to 70% of the arc, not its end | C34 |
| Follow-through of a side swing | 30 to 60 degrees past the centre | C34 |

- Impact: one extremely exaggerated frame, and only one [C18].
- Smear covers the area of both poses. One smear frame is usually enough [C18, C38].

## 12. Named mistakes

| Mistake | Symptom | Cause | Fix | Source |
|---|---|---|---|---|
| Foot sliding | planted foot drifts | foot speed not equal to body speed | lock foot, correct root and hips | C44, C2, C33 |
| Knee pop | knee snaps for a frame | listed as a technical fault, cause not explained in what I read | fix after the acting is right | C25 |
| Loop pop | jump at the seam | tangents differ | equal values and equal tangents | C21, C2 |
| Twinning | wooden, stiff | same pose or same time left and right | vary pose, offset by a few frames | C1, C26 |
| Everything arrives together | robot, beginner look | all keys on one frame | offset by 1 to 2 frames down the chain | C14, C20, C25 |
| Dead hold | looks like a CG doll | all curves flat | moving hold, breath | C48, C4, C6 |
| Even spacing | robotic, hovering | keys at equal distances | uneven gaps, ease | C9, C11, C44 |
| Floaty run | no landing | equal spacing in the air | leave the push gently, speed up into the landing, deeper Down | C5 |
| Walk poses at run speed | hurried walk | no lean, heel far in front | run poses, lean, ball of the foot | C5 |
| Upright run | treadmill jog | no lean | lean forward | C5 |
| Flat hips | body looks hung up | no drop, no side shift | rework Down and push-off | C44 |
| Static hips | tiny steps | no hip yaw | turn hips with the leg | C19 |
| Hips too high in Up | forced hop | too much lift | small lift | C2 |
| Whole trunk bobs as one | block | no delay above the pelvis | late shoulders, arms, head | C44 |
| Body falls over | off balance | mass centre not over support foot | move the hips over the foot | C21 |
| Hands float off an object | weightless | hand and object keyed apart | tie them, overlap a little | C3 |
| Sinking before a jump | foot in the floor | spline overshoot | flat tangent or extra key | C1 |
| One frame off the arc | visual pop | one bad key | move the key, add none | C10 |
| Head breaks the arc | shot feels off | sudden change over a few frames | check head and spine first, delay the head | C10 |
| Over-smoothed | sharpness gone | too much curve cleaning | go back to a saved version | C25 |
| Limp reads as tired | wrong leg or no leg hurt | trunk bent, both legs alike | upright trunk, stiff knee, turned foot | C22 |
| Instant reversal | snap | no pivot animation | pivot with plant and push | C33 |

## 13. Checklists

Before work, for every pose: what does the character think, where is the weight, does it read as a black shape, is there one line of action, is left different from right [C13, C21, C26, C1].

Order of work:

1. Root or pelvis first, then spine, then legs, then arms and head, fingers last [C26, C27, C2].
2. Acting and poses before technical cleaning [C25].

Final pass:

1. Starts and stops of every move, and how the force passes from part to part [C25].
2. No two body parts hit on the same frame by accident [C25].
3. Arcs, seen as drawn paths: hips first, then outward [C3]. Head and spine frame by frame [C10].
4. Knee pops, spacing errors, frozen parts, changes between IK and FK [C25].
5. Feet: drift, floating, sinking [C44, C35].
6. Hip height at Down [C44].
7. First and last frame of a loop, three loops in a row [C44, C35].
8. Real speed, in the engine, with the real camera [C44].
9. Somebody who has not seen it [C25].

## 14. Where the sources disagree

1. **Step time.** 12 frames [C2, C8] against 16 [C24, C28]. C2 is at 25 fps, C8 at 24, the two others give no rate.
2. **Highest point of a walk.** After passing, in Up [C2, C8]. In passing [C40, in a side remark].
3. **Passing frame.** Frame 7 of 24 [C2]. C44 puts it at 12, one frame before the next contact at 13. C2 is consistent in itself, C44 is not. Use C2.
4. **Run cycle.** 16 frames at 24 fps [C5], 12 drawings [C40], 8 frames, not above 10 for beginners [C43]. The 2D pages do not say how long a drawing is shown.
5. **Running foot.** Ball of the foot for a realistic run [C5, C7], heel for an exaggerated one [C7], always heel in the 2D guides [C40, C43].
6. **Sneak.** Body high at contact and low at passing [C23]. Low 8 frames after contact and high 20 frames after it [C24].
7. **Order in a turn.** Craft says eyes, head, then hips [C46, C1]. Measurement says head, chest and pelvis start within 0.02 s of each other, and the head is ahead in angle [C31]. Use the measured one.
8. **What leads.** Hips lead walking and big moves, eyes lead the head [C1]. C15 puts the head first in importance for games, not in time.
9. **Anticipation.** The faster the longer [C1, C26, C6]. As short as possible for a player [C14, C18]. Both hold: the first for what is watched, the second for what is controlled.
10. **Heavy objects.** C9 says that they fall faster. C1 says that a heavy body is slower to speed up and to slow down. Do not use the line of C9.
11. **Walking speed.** C35 calls 3 to 4 m/s a normal walk and 1 to 2 m/s a slow one. C33 uses 1.5 m/s as its walk, and C30 says that many old people cannot go above 1.4 m/s. Do not use the speed table of C35.
12. **Arcs.** Make them clean [C10]. Too clean is floaty [C14].

## 15. Not found

Not in any page that I could read:

- Degrees for hip yaw, hip roll, hip drop, spine twist and arm swing in a walk or run. Every craft source describes them in words only.
- Frames for the weight shift before the first step, and for a start or a stop. Craft sources give the order only.
- Frames for a limp, for a carried load, for a child, for moods. Only directions of change.
- Number of frames of a blink from an animator.
- Length of a readable hold in frames. Only the "ten frames later" of C4.
- Lean angle in degrees against running speed.
- How to remove a knee pop, step by step. C25 only names it.
- Frames of settle after a heavy or light stop.
- Blend times between game clips.
- Slides or transcript of any GDC talk. C32 and C39 are reports by others.

Search results mentioned some of these, but I list nothing that I know from a search snippet only.

## 16. Pages that did not open

I did not try to get around any of them.

- Login page: courses.cs.washington.edu, course CSE 459 (walk assignment, polish checklist, run tutorial).
- Refused (403): animationmentor.com, pluralsight.com, awn.com (Larry's Toon Institute), siliconera.com, amara.org, cgchannel.com.
- Captcha: pmc.ncbi.nlm.nih.gov, PMC8074235 (turn speed in young and old adults) and PMC5013047 (first step). C31 is a different paper, from the open repository of its university.
- Not there: evl.uic.edu copy of C1 (404). Uppsala blog archive with the Overwatch talk is retired.
- Opened but without usable facts: blendernation.com "How to Fix Bad Walk Cycles" (only announces a video), education.siggraph.org Lasseter summary (definitions only), publish.obsidian.md/mister-chad (pose names only), dandylyons.github.io (link to the Cartwright talk), isicazy.myblog.arts.ac.uk/?p=199 (student notes), Penn slides on pivot turns (figures without readable values).
- Formula for step frequency in C30 lost a symbol in the text extraction. Look at the PDF before you use it.
