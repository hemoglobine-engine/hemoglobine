# 11. How language model agents fail and succeed at animation, and which work loop helps

How to read this file. Every fact carries a source id (A1 ...). "My inference" and "my observation" mark what I concluded myself. Numbers are copied as the sources give them; the wording is mine. "Full" means the main text was read from start to end; "part" says which part. Sources marked "via page extraction" were read through a tool that turns the web page into an answer to my questions, so exact numbers from them deserve a second look before they become a hard limit.

## 1. Sources

| id | title | authors, year | URL | how read |
|---|---|---|---|---|
| A1 | 3AGameFactory-Motion, with the benchmark DivDynBench | Bohan Zeng et al., 2026 | https://arxiv.org/abs/2611.30013 | full, with supplement |
| A2 | Animation2Code | Anya Ji et al., 2026 | https://arxiv.org/abs/2606.28593 | main text full, appendices E and G |
| A3 | HuM-Eval | Bingzi Zhang, Kaisi Guan, Ruihua Song, 2026 | https://arxiv.org/abs/2604.25361 | full |
| A4 | FreeMotion | Zhikai Zhang et al., 2024 | https://arxiv.org/abs/2406.10740 | main text full, most of the appendix (prompts, commands, limits) |
| A5 | Motion-as-Prompt | Xikai Sun et al., 2026 | https://arxiv.org/abs/2608.11655 | main text full |
| A6 | MotIF | Minyoung Hwang et al., 2024 | https://arxiv.org/abs/2409.10683 | main text |
| A7 | Real-time Animation Generation and Control on Rigged Models via Large Language Models | Han Huang et al., 2023 | https://arxiv.org/abs/2310.17838 | nearly full |
| A8 | How Much Do Large Language Models Know about Human Motion? | Kunhang Li et al., 2025 | https://arxiv.org/abs/2505.21531 | main text via page extraction, appendix results not reached |
| A9 | Cutscene Agent | Lanshan He et al., 2026 | https://arxiv.org/abs/2604.25318 | main text and part of appendix via page extraction |
| A10 | The Quest for Generalizable Motion Generation (MBench, ViMoGen) | Jing Lin et al., 2025 | https://arxiv.org/abs/2510.26794 | part |
| A11 | Kubrick | Liu He et al., 2024 | https://arxiv.org/abs/2408.10453 | main text via page extraction |
| A12 | Eureka | Yecheng Jason Ma et al., 2023 | https://arxiv.org/abs/2310.12931 | part: main text to section 4.4 |
| A13 | Training and Agentic Inference Strategies for LLM-based Manim Animation Generation | Ravidu Suien Rammuni Silva et al., 2026 | https://arxiv.org/abs/2604.18364 | most of main text |
| A14 | ManimAgent | Wenjia Jiang et al., 2026 | https://arxiv.org/abs/2606.30296 | main text to the limitations, no appendix |
| A15 | Generative Action Tell-Tales (TAG-Bench) | Xavier Thomas et al., 2025 | https://arxiv.org/abs/2512.01803 | part via page extraction (about two thirds) |
| A16 | TRAVL (ImplausiBench) | Saman Motamed et al., 2025 | https://arxiv.org/abs/2510.07550 | main text via page extraction |
| A17 | Re2MoGen | Jiakun Zheng et al., 2026 | https://arxiv.org/abs/2604.17807 | main text full, supplement mostly |
| A18 | Iterative Motion Editing with Natural Language | Purvi Goel et al., 2023 | https://arxiv.org/abs/2312.11538 | main text full |
| A19 | Egocentric Bias in Vision-Language Models (FlipSet) | Maijunxian Wang et al., 2026 | https://arxiv.org/abs/2602.15892 | most of the text |
| A20 | ArtiMo | Chunyu Zou et al., 2026 | https://arxiv.org/abs/2608.20699 | main text full, supplement in part (critic prompt, critic accuracy, cost, limits) |
| A21 | GenRA | Andrii Yaroshevych et al., 2026 | https://research.macpaw.com/publications/genra (paper PDF on that page) | nearly full; code not opened |
| A22 | GameFactory-3A repository: the agent's motion skill file and the parameter reference in program.py | OpenDCAI, 2026 | https://github.com/OpenDCAI/GameFactory-3A (agent_skills/asset_qa/motion/SKILL.md; operators/gen_motion/funcs/vibe_motion_utils/motion_utils/program.py) | two files via page extraction. This is the code of A1, so it is not independent evidence |
| A23 | 3DCodeBench | Yipeng Gao et al., 2026 | https://arxiv.org/abs/2606.01057 | part: abstract, section 4.3 in part, appendix D.2. Static 3D models, not motion |

Total: 23 entries, 22 independent of each other.

## 2. Facts: how a model should write motion

### 2.1 Three routes compared
- A1 compares (a) a language model steering a trained motion generator, (b) video generation followed by motion recovery, (c) the language model writing the motion. (a) looks natural and is cheap but is tied to one skeleton and follows details badly. (b) looks strong but misses timing and amplitude and costs more. (c) obeys best and works on any body, but is unstable. [A1]
- Overall score out of 100 on 850 tasks and 50 characters with six body types: route (a) 19.3 to 20.0; route (b) 22.6 to 27.1; route (c) 30.2 to 48.2 depending on the model; route (c) through a compact motion program 36.0 and 50.1. The best system therefore reaches about half of the possible score. [A1]
- For rigs of any kind, a model that writes sparse keyframes directly was preferred over a method that optimises against a generated video: 74.5% of 1,080 blind judgements (ties counted half), with 83% less median time and 84% less cost. [A21]
- The same study found the advantage shrinking with the number of joints: 76 to 78% for rigs under 25 joints, 62% for 25 or more. The authors blame many coupled joints and ask for a real kinematic solver. The video route sometimes looked more natural on organic motion. [A21]

### 2.2 Compact program plus deterministic executor
- Failure: joint values written frame by frame cost many tokens and carry no bone length or contact constraint. Result: interpenetration and sliding feet. Fix: the model writes phases, timing, key events, root motion and one operator per body part; ordinary code makes the curves, solves the limbs, skins the mesh and checks contact. [A1]
- Measured effect of that fix, same model with and without: GPT accuracy 17.27 to 26.13, quality 46.53 to 52.57, aesthetics 37.86 to 49.58, cost per case 0.024 to 0.0087 dollars. Claude accuracy 47.03 to 50.72, quality 49.06 to 52.35, meaning 45.68 to 45.84 (no real change), aesthetics 52.52 to 51.44 (slightly worse), cost 0.065 to 0.047 dollars. A weaker model gains far more. [A1]
- On humanoids, a trained motion model fed with targets and paths written by the agent scored 49.09, against 20 to 25 for a text-to-motion model alone and 57.27 for agent plus framework. Planning by the agent and execution by a solver is the useful split. [A1]
- Asking the model for motion states directly was not satisfactory in FreeMotion; the authors use the model for key poses only and leave the frames between to code and physics tracking. [A4]
- Planning five points (pelvis, wrists, ankles) and letting a pose prior fill in the body is the approach of A17. Reasons given: too much data lowers the quality of the reasoning, and joints that depend on each other leave less room for error. [A17]
- Raw body-model rotations written by a model had wrong direction, wrong size and unreasonable root movement. [A8]
- Structured planning (find the parts, find what causes what, then write a timed plan) raised part overlap from 0.703 to 0.962 compared with one direct request, on hinged and sliding objects. This step gave much more than the critique loop after it (0.962 to 0.985). [A20]

### 2.3 What the program contains
- Time may be a fraction of the duration, seconds, or a reference to a named event with an offset. Root displacement is measured in leg lengths, so the same program fits other body sizes. [A1, A22]
- One operator per part: hold still; rotate by curves; aim at a target; swing an arm; place an end effector with keys, planted windows or a gait; spring for cloth, hair and tails; carry a prop. [A22]
- A planted window locks the foot in world space; the default anchor is the middle of the stance. The default share of stance in a gait is 0.6. Between two planted windows without keys the target slides along the ground. [A22]
- In the air, foot keys must be given relative to the body, otherwise the solver stretches the legs towards the floor and reports an unreachable target. [A22]
- The side a knee or elbow bends towards is stated explicitly. If the body turns over (flip, roll, lying), this side must follow the body, not the heading. [A22]
- A target out of reach is replaced by the closest reachable point, and the remaining error is reported, not hidden. [A1]
- Axes are written down once: x is left, y is up, z is forward; angles in degrees. [A22]
- Physical advice in the skill file: landings need cushioning, a hovering body bobs a little, strikes are fast and the trunk turns with the limb, recoil shakes the body. [A22] The effect of these lines was not measured separately.

### 2.4 Ablations of the program
- Without solving the whole limb chain: stiff tail, legs lifted too high in a crouch, broken poses between keys. [A1, shown as pictures, no numbers]
- Without separate phases in time: right poses in the wrong order, for example arms overhead while the character should still gather. [A1, no numbers]
- Fixed times for key poses instead of flexible matching in time: judge score 1.57 against 2.72. [A17]
- Without a description for each body part, users preferred the full version 74 to 26. Without seeing a rendering of the pose, 68 to 32. [A4]

### 2.5 Key poses
- FreeMotion works pelvis, left leg, right leg, torso, head, left arm, right arm, in that order, with at most five adjustments for a part and fewer than ten for a pose. Every part has its own short list of allowed commands. [A4]
- The description of a part must say where it goes, where it is relative to other parts, and how much it is bent. The model must analyse picture and task before it writes. [A4]
- Pelvis commands exist in two forms, with and without support points. With support points the feet are put back to their place after the pelvis moved. [A4]
- Key poses too far apart leave errors that even physics does not repair; too close together makes the work tedious and gives no guidance. For long instructions the model chooses the spacing badly. [A4]
- A17 asks for a key pose every 10 frames at 20 frames a second (every 0.5 s). [A17]
- Linear interpolation looks mechanical. [A8] Spline interpolation is smooth but was the least human-like of three ways to fill the frames: distance to real motion 8.05, against 4.95 for a trained infill and 4.33 for the source clips. [A18]
- GenRA uses clamped cubic curves for translation and scale, and shortest-arc rotation with ease in and out for each interval. The model writes no curve handles, so all results share one feel; the authors name this as a limit. [A21]

### 2.6 What the model must be told
- Useful context: joint hierarchy with rest pose, several rendered views of the mesh with skeleton drawn over it and coloured axes, a short description of the character, optional example motions. [A21]
- Values are offsets from the rest pose, in one right-handed Z-up convention for all characters. Joints that do not move are left out. Euler angles were easier for the model to interpret than quaternions, by the authors' own trials, without published numbers. [A21]
- Forward, right and up of the root are stated in words, and lengths of the limbs and height of pelvis, wrist and head are given in metres. [A7, A17]
- Directions are asked for in words (forward or backward, up or down, left or right) with a sign rule, not as bare x, y, z. [A17]
- Example motions on the same rig work much better than no example; without examples only simple objects were reasonable (qualitative evidence only). [A7] Examples also give a more specific and steady style. [A21, qualitative]
- Example clips can be thinned to about one thirtieth of the tokens with 5.36 degrees median rotation error and 0.344% of body size translation error. [A21]
- Models that reason at length did better than those that do not: 2.72 against 1.77 and 1.54, but another reasoning model reached only 1.83. [A17]

## 3. Facts: known errors in space, axes, left and right, time, physics

- Body parts fully right, average of the models against the best possible animation in the same format: head 59.4 / 89.6, torso 51.3 / 80.3, left arm 12.8 / 74.0, right arm 14.3 / 76.3, left leg 25.8 / 76.6, right leg 16.7 / 76.1 percent. Arms and legs are where it fails. [A8]
- The plan in words is good (4.57 to 4.68 of 5), the positions are right only 50 to 75% of the time, and the animation scores 3.29 against 4.57 possible. Knowing the action is not the same as placing the limbs. [A8]
- One wrong joint can ruin the motion: 96.88% correct answers still missed the shoulder turn that brings the wrist to the face. [A8] So an average score hides a visible fault (my inference).
- Errors grow with the number of steps and of body parts. Plans also swap the order and forget helping actions. [A8]
- Small questions asked one after another beat one large question (4.67 against 3.93). Coarse to fine choice was best for most parts; for upper arm and upper leg single questions were better. [A8]
- Timing written by models falls mostly on whole and half seconds. [A8]
- Global path right, local action lost: a scorpion followed its half circle but never stabbed with the stinger. [A1]
- Circling motion came back with the wrong path and arrangement; curved paths became straight. [A2]
- With raw 3D coordinates models put characters hundreds of units apart, outside the scene or facing away. Relative distance, named places and "face this character" repaired the format of the request; the paper has no ablation. [A9]
- Numbers in time also fail: clips longer than the shot, gaps, overlaps. Remedy in the paper: compute the end from start plus duration, forbid overlap on one track. [A9]
- What does a figure that faces the camera see? 103 vision models: mean 8.96% right where chance is 25%, best 33.9%. In 75.88% of the answers the model repeats the camera's own view. Longer reasoning does not repair it and often makes it worse. [A19] The test uses symbols, not limbs. That left and right of a character facing the camera are at the same risk is my inference.
- My observation in the printed example of A17: the written explanation contradicts the sign rule of the same prompt. Positive means left, yet a positive value is explained as a move to the right, and a negative height as upward. The numbers and the words of one answer can disagree, so neither should be trusted without a check.
- Wrong sign of a rotation or speed, amount too large or too small, and a part that does not return to rest are the three error kinds that ArtiMo names for its first pass. [A20]
- Raw plans slide, float and penetrate. A refinement against physical rewards lowered floating from 16.85 to 2.46 mm and penetration from 32.84 to 21.70 mm. [A17]
- Many contacts hurt: sitting and reaching succeeded in 95%, lying down in 60%. Dance and long instructions remained weak and lacked a sense of dynamics. [A4]
- Code that declares an animation may show nothing moving: 0% of outputs for GPT and Gemini, 0.5% for Claude, 12% for LLaMA, and up to 11.8% after fine-tuning a small model. [A2]
- Root movement can hide missing limb movement. A1 blocks this with gates: root motion in place of part motion, rescaled mesh, a required part that stays still, almost no motion, a root jump over 0.2 leg lengths in one frame. [A1]

## 4. Facts: vision models as judges of motion

### 4.1 What they miss
- They believe what they see. On paired videos GPT-4o accepted 84.7% of real ones but caught only 32.7% of the impossible ones; Gemini 2.5 Pro 100 and 41.3; Qwen2.5-VL 96.7 and 18.7; InternVideo2.5 92.7 and 12.7. [A16]
- Training a judge to find faults raised its catch rate from 3.3 to 52.7% and at the same time dropped acceptance of real clips from 98.7 to 47.3%. A strict judge also rejects good work. [A16]
- An impossible instant half turn of the body received 0.85 from a vision model and 0.99 from a smoothness metric, against 0.56 from the vision model for the correct clip. Tracking the body's orientation caught it. In return, an extra arm passed rule-based metrics. [A3]
- Correlation with people on action quality: GPT-5 0.45, GPT-4o 0.34, Qwen3-VL-8B 0.34, Gemini 2.5 Pro 0.31; on time consistency 0.38, 0.31, 0.28, 0.26. A metric on skeleton motion reached 0.61 and 0.64, people among themselves 0.72 and 0.71. [A15]
- Gemini 2.5 Pro as judge of rendered body animation: correlation 0.585; it marked correct animations 0.6 points too low. [A8]
- Reviewer of Blender scenes: misreads facing direction and type of action, which limits the whole loop. [A11]
- In ManimAgent the agreement of the vision judge with people was weak and even negative (r = -0.17, 37 videos), and people hardly agreed with each other. The loop still helped, but its own score proves nothing. [A14]
- People also have blind spots: slight floating of feet is seen badly by people and clearly by a computed metric. [A10] People agree less on motion (0.73) than on looks (0.81). [A2]

### 4.2 How to ask
- Asking the same model for the probability of yes against no gave 0.566 and 0.556 correlation; asking it for a number gave 0.277 and 0.286. [A3]
- In A1 each score must be one of a few fixed levels and name view, time and what was seen. Quantities that a program can compute are never judged from the picture. With these rules 30 volunteers ranked the methods in the same order as the judge. [A1]
- ArtiMo's judge looks at one joint in one phase at a time, answers fixed questions (direction, amount, unwanted motion, return to rest), chooses from five error names, and gives a repair with type, direction and one of four strengths. Code applies the repair. [A20]
- With known faults planted, that judge found 93.5% of 168: wrong direction 95.5, too small 95.5, too large 91.7, unwanted motion 86.8, no return 100%. [A20] The paper's table as I read it gives no rate of false alarms.
- The same judge ranks its evidence: computed trajectory summary first, then projected axis, then point tracks, and the drawn arrow last. Amount is read from joint numbers, never from arrow length on screen. [A20]
- MBench lets the vision model describe the motion first and then choose the matching text from ten; physics is computed. [A10]
- Wording can leak the answer: a model that saw no video reached 51.2% on a multiple-choice set where chance is 20%. [A16]

### 4.3 How to show frames
- A1 shows time-stamped contact sheets from the front and from the side, with the instruction, the rubric and a short text about the root path. [A1]
- A15 used 40 evenly spaced frames in a 4 by 10 grid because raw video was less reliable. [A15] A8 also got better agreement from frames one second apart than from video. [A8] A2 saw little difference between video and frames. [A2]
- More frames alone hardly help: from 0.5 to 16 frames a second the motion score of Gemini rose by 0.043 and fell again at 24; GPT became slightly worse. [A2]
- Drawing the path of points since the previous shown frame onto the next frame, with a dot at the end, helps. Points that move less than 3% of the picture width are dropped and their number is capped. Together with time stamps and chosen frames, GPT-5.5 rose from 74.9 to 79.1 and from 71.1 to 80.0 on two test sets. [A5]
- Paths need enough frames: gain 0.40 at 0.5 frames a second, 1.80 at 1, 4.41 at 2. With only two frames a path becomes one thick stroke that hides evidence. [A5]
- Good choice of frames: a quarter evenly spaced, the rest at peaks of speed, acceleration and turning with a minimum distance. Frames chosen by meaning made it worse (61.4 and 67.9 against 74.9 for even spacing). [A5]
- Dense labels and masks on the picture hurt (61.8 and 70.8), but numbered marks on objects were best for the question which way something moves (84.5 against 75.5). [A5]
- One key point with its path coloured from start to end beats many flow lines and beats storyboards of 2, 4 or 9 frames, whose single frames become too small. Recall rose 7.9 and 12.7% over the last frame alone. A flat path loses depth, so the authors suggest several views. [A6]
- For hinged objects: first and last frame of each phase with path, arrow, and a sign for an axis that points out of or into the picture. The view with the best sight of the moving part is chosen from front, back, left and right, and the model may ask for another. Without these marks the rotation of a wheel is hard to see. [A20]
- The FreeMotion agent may turn the camera around the character when a part is hidden. [A4] For rigging, each joint is placed in the view of six where it is clearest; valid joints rose from 0.40 to 0.97 and from 0.59 to 0.92. [A1]

## 5. Facts: numeric checks

- Limits used by A1. L is the rest height of the character. First value full credit, second value none; last column is the weight in points. [A1]

| check | full | none | weight |
|---|---|---|---|
| deepest ground penetration | 0.01 L | 0.05 L | 20 |
| share of contact frames in which the foot slides | 0.05 | 0.30 | 20 |
| share of airborne frames without support or cause | 0.02 | 0.20 | 10 |
| depth of self-penetration | 0.01 L | 0.05 L | 20 |
| change of rigid edges / 99th percentile of edge stretch | 0.01 / 0.05 | 0.05 / 0.20 | 15 |
| share of acceleration spikes | 0.01 | 0.10 | 15 |

- A joint that is bent at rest and flips its bend in more than 10% of the frames scores nothing for this; 2 to 10% caps the item at 12 points. [A1]
- Example of a testable request: advance 4.0 L within 0.4 L, at least four swings of each limb, diagonal feet touch down within 0.1 s, total slip per stance at most 0.05 L, tail with at least four peaks. [A1]
- Rotations that wrap at 180 degrees need a filter; A1 treats jumps over 45 degrees as suspicious. [A1]
- Noise is separated from legitimate fast motion by comparing the jerk of joint angles with its own smoothed trend. Sudden turns are found through frame-to-frame change of the body's up vector and heading. Limits come from real motion data. A geometric fault multiplies the visual score, so it can veto it. Geometry with vision agreed better with people (0.593 and 0.572) than geometry alone (0.491 and 0.470). [A3]
- MBench computes jitter, ground penetration, floating, foot sliding, amount of motion and body penetration, and leaves only the meaning to a vision model. Less jitter goes together with less lively motion. [A10]
- Motion features carry the judgement: without change over time a metric fell from 0.61 and 0.64 to 0.46 and 0.50. It learned from shuffled, frozen and reversed clips as bad examples; without them 0.54 and 0.57. [A15] Such clips can also test a checker (my inference).
- Tracked points (direction and speed ratio) plus appearance agreed with people in 83.9% of the choices, equal to or better than a strong vision model as judge. [A2]
- Which fault leads to which change, from the skill file [A22]:

| report | change |
|---|---|
| target out of reach | add keys for the time in the air, reduce the amplitude, widen the joint limits, or remove the conflict between planted feet and root path |
| planted foot moves | check the stance windows; anchor in mid-stance; shorten the gait period; lower the root only as far as the toes need |
| foot under the ground | raise the root or turn on the ground check of the mesh |
| limb passes through the body | turn on collision correction and more solver rounds |
| joint angle jumps | filter spikes and smooth lightly (default 1.5 frames) |
| joint bends to the wrong side | set the bend side; use the body's frame when the body is turned over |

## 6. Facts: the loop of render, measure, critique, fix

- Animation2Code, three rounds with a small model: appearance and motion 0.67 / 0.23 to 0.73 / 0.28. The first round gave most (4.4% and 9.0%), the last little (0.9% and 3.0%). Two critics, one for the picture and one for the code, were the best of four designs. [A2]
- ArtiMo, at most three rounds: overlap 0.962 to 0.985, occupancy 0.848 to 0.899. It repaired what the first pass misses, such as a button that must return. Each round cost 95 to 130 seconds. [A20]
- A1: at most four turns of the agent, on average 2.2 to 2.4. Inside the executor at most five solver rounds, the best one is kept. A correction counts only if the error really falls; otherwise it stops. Four small corrections exist (arm clearance, foot lift, shift of the end effector, root height). Larger faults need a new program from the agent. [A1]
- Eureka: five rounds with 16 candidates each. Two rounds beat the same 32 candidates in one round. Showing the value of every part of the reward over time instead of one total mattered: without it the score fell by 28.6%. A human first version improved the result. A hard skill worked only after a simpler one had been learned first. [A12]
- Search over several plans, scored on renderings, against one attempt: 1.96 to 2.72. [A17]
- Manim code: returning the renderer's error once raised mean visual similarity from 34.3 to 41.7, documentation in addition to 43.4. This loop repairs crashes, not looks. Small models can get worse with long documents. [A13]
- 3D model code: up to two retries with the error raised runnable results from 70.2 to 97.4%. Full coding-agent tools raised them equally but did not improve the shape. When the model looked at four renderings of its own work and could correct it twice, the gain with a text request was small but positive for all models listed (0.003 to 0.009); with a reference picture it was negative for four of five. A correction that breaks the script is undone. Smaller models changed good work more readily. [A23]
- ManimAgent: at most two repairs for crashes and two for looks, counted separately; the whole script is rewritten; the version with the best score is delivered, not the last one, because a polishing pass can make things worse. [A14]
- Memory of earlier work, 200 entries: accepted at first try 62.0 to 84.9%, rounds 12.2 to 6.5, human score 3.26 to 3.88 of 5. Successes help the first try, failures shorten the repair. Examples without code are weaker (75.0%), random ones too (69.6%). No more gain above about 250 entries. Only two successes and three failures are shown for each scene. [A14]
- Documentation and tutorials found by search cut the rounds in Kubrick from 20.25 to 11.90. More specialised sub-agents gave no clear gain. The reviewer there receives key frames and also start and end coordinates, type and speed of the motion. [A11]
- Editing: small commands (joint, direction word, moment described by an event, amount set by code) scored 4.48 to 4.52 of 5 for following the instruction, against 1.56 and 1.72 for generators with a mask. The system needs a description of the source motion, because otherwise "kick higher" does not say which leg. It cannot do requests about force. [A18]
- GenRA sends the current sparse keys with every change request and returns the complete new set, so errors from repeated resampling do not add up. Parts that were not named stay as they were (shown in examples, not measured). [A21]

## 7. Where the sources disagree

1. Contact sheet or single picture with path. A1, A8 and A15 use many frames; A6 finds storyboards worse than one frame with a path because each frame gets too small. Likely reconciliation (my inference): few large frames per sheet, with one path.
2. Left and right. A8 finds that models understand left, right, forward and backward in text; A9, A11 and A19 show failures with facing and viewpoint in pictures. Text knowledge does not carry over to pictures (my inference).
3. Main source of gain from A5: the text credits the paths, but for GPT-5.5 the time stamps gave more (1.9 against 1.3 points).
4. Numbers in the request. A1 and A21 use numeric targets with success; A9 and A18 avoid raw numbers from the model. Common ground: numbers in body units or as angles of one joint work, absolute scene coordinates do not (my inference).
5. How many rounds. A2 and A20 gain most at the first pass or round; A12 keeps improving over five rounds of search with a numeric score.
6. More frames. A2 sees little value; A5 needs more frames for its paths to work.
7. Splitting the work. A11 sees no clear gain from more agents; A2 is best with two critics; A20 gains most from separate stages for seeing and planning.
8. Is a vision judge usable? A1 gets the same ranking of methods as people, and A20 finds 93.5% of planted faults; A3, A8, A14, A15 and A16 show weak agreement. The first two give the judge narrow questions, computed numbers and marked pictures.
9. Euler angles or quaternions. A21 prefers Euler angles, A7 used quaternions, A9 avoids both in favour of named targets. Nobody published a measured comparison.

## 8. Not found

- An error rate of language or vision models for left against right limbs of a character. A19 is the nearest, with symbols.
- An ablation of the number or choice of camera views for judging character motion.
- A controlled test of a written animation rulebook alone. A1 with and without its framework is the nearest, and that includes an executor.
- A measured gain per round for procedural walking or running of characters. The loop numbers come from web animation, hinged objects, static models, 2D teaching films and robot rewards.
- Formulas and limits of MBench for its physical checks on the pages I read; correlations there are only in a figure.
- An ablation or a round limit in Cutscene Agent.
- The rate of false alarms of the ArtiMo judge.
- The effect of single lines of the skill file A22.
- DORI (arXiv 2603.11410) answered with "not found". LL3M, ViewSpatial-Bench, T2MBench, OmniManim and ManimCode were seen only in search results and are not used.

## 9. Rules this evidence supports

1. Write a compact motion program (phases, events, root path, one operator per part, contact windows). Let code make curves, limb solutions and skinning. Never write joint values for every frame. [A1, A4, A8, A17, A22]
2. Before any number, write the ordered phases in words, with helping actions such as gathering, weight shift and return to rest. Give each phase its own time window. [A1, A8, A20]
3. For each key pose, describe every body part: where it goes, relative to which other part, how much it bends. Start with the pelvis, then legs, trunk, head, arms. [A4, A8]
4. Write the axes, the sign rule, the forward direction, the rest pose and the limb lengths at the top of the work. [A7, A17, A21, A22]
5. Use body-relative words, leg lengths and named targets. Avoid absolute scene coordinates. [A1, A9, A17, A18, A22]
6. Prove left, right and facing by computation (for example the sign of a point in the character's own frame). Never decide them from a picture alone. [A19, A11, A3; the method in brackets is mine]
7. After writing numbers with a sign, compute where the part really went and compare that with the sentence of the plan. [A20, and my observation in A17]
8. Tie moments to events and phases, not to loose times. Compute ends from start plus duration. Be suspicious of times that all fall on whole and half seconds. [A1, A8, A9, A18, A22]
9. Lock planted feet in world space, anchored in mid-stance. Give feet body-relative keys in the air. State the bend side of every knee and elbow. [A1, A22]
10. If a target is out of reach, report the remaining error and change the plan. Do not let the leg stretch. [A1, A22]
11. Measure physics with code on the deformed mesh: penetration, sliding, floating, self-penetration, bend flips, spikes, stretch. Start with the limits of section 5. [A1, A3, A10]
12. A hard numeric fault vetoes a good visual impression. An average may not hide one bad joint. [A3, A1, A8]
13. Use the eye for meaning, silhouette, weight and timing, and only with narrow questions: one part, one phase, a fixed list of faults, with view, time and evidence. Never ask only whether it looks right. [A1, A3, A16, A20]
14. Expect a judge to say yes too easily. Test it with planted faults (wrong sign, too small, frozen, reversed, no return) before trusting it. [A16, A20, A15]
15. Show time-stamped front and side sheets with frames large enough to read. Add frames at peaks of speed and turning to evenly spaced ones. [A1, A5, A6]
16. Draw the path of one or a few points (foot, hand, pelvis) between the shown frames. Do not cover the picture with labels. Do not use a path with only two far apart frames of a fast motion. [A5, A6, A20]
17. Give the judge computed values together with the picture, and let the values win in a conflict. [A1, A11, A20]
18. Choose the view with the best sight of the moving part and turn the camera when it is hidden. [A4, A20, A1]
19. Feed back every measured part of the score, not one total. [A12]
20. Work in rounds: run, measure, look, change. Plan for one to four rounds. Keep the best version so far and accept a change only if the error falls. [A1, A2, A14, A20, A23]
21. Repair crashes separately from motion faults, each with its own limit. A running program proves nothing about the motion. [A13, A14, A23]
22. Small fault: change one parameter. Wrong structure: rewrite the plan. [A1, A14, A20]
23. For hard motions make several plans and choose by measurement and rendering. Get a simple version right first. [A12, A17]
24. Keep working examples with their code and a short list of known faults with their repair. Show only the few that fit. [A7, A11, A14, A21, A22]
25. Check that the required part really moves, and that root movement does not stand in for limb movement. [A1, A2]
26. Do not smooth until the motion is dead; low jitter and lively motion pull against each other. [A10] Spline curves alone are not natural motion. [A18, A8]
27. Change only what was asked, keep the other parts and an earlier version to return to, and edit the sparse keys, not the sampled frames. [A18, A21]
28. Use a kinematic solver as soon as many joints are coupled; from about 25 joints direct writing loses much of its advantage. [A21, A1]
