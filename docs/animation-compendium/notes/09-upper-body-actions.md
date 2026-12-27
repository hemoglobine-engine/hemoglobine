# 09 Upper body, gaze, idle and actions

Collected 2026-12-25. Every number below comes from a page or paper that was opened. Nothing is from memory.

How each source was read:

- **text**: the PDF was converted to text and I read the lines myself. These numbers are the safest.
- **extract**: the page was read through WebFetch, where a small model reads the page and answers questions. I did not see the raw page. Long pages were cut at 100,000 characters, which left out reference lists and sometimes a last section. Check a number against the page before you make it a hard rule.
- **derived**: arithmetic done here on a sourced number or formula. It is marked where it is used.
- A sentence that begins with "So" is my conclusion for animation from the facts beside it. The source does not say it.

## 1. Sources

### Main sources

| Id | Title | Authors | Year | URL | Read |
|---|---|---|---|---|---|
| U1 | Fast gaze reorientations by combined movements of the eye, head, trunk and lower extremities (Exp Brain Res) | Anastasopoulos, Naushahi, Sklavos, Bronstein | 2015 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4369292/fullTextXML | extract, main body |
| U2 | The Effect of Different Turn Speeds on Whole-Body Coordination in Younger and Older Healthy Adults (Sensors 21, 2827) | Khobkhun, Hollands, Richards | 2021 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8074235/fullTextXML | extract, main body |
| U3 | Eye-Head Coordination for Visual Cognitive Processing (PLoS ONE) | Fang, Nakashima, Matsumiya, Kuriki, Shioiri | 2015 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4370616/fullTextXML | extract |
| U4 | The Eye-Head Mover Spectrum (CHI 2026, arXiv 2602.06164) | Hu, Sidenmark, Lee, Gellersen | 2026 | https://arxiv.org/pdf/2602.06164 | text, part |
| U5 | A Head-Eye Coordination Model for Animating Gaze Shifts of Virtual Characters | Andrist, Pejsa, Mutlu, Gleicher | 2012 | https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf | text, full |
| U6 | Designing Effective Gaze Mechanisms for Virtual Agents (CHI 2012) | Andrist, Pejsa, Mutlu, Gleicher | 2012 | https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf | text, part |
| U7 | Stylized and Performative Gaze for Character Animation (Eurographics 2013) | Pejsa, Mutlu, Gleicher | 2013 | https://pages.cs.wisc.edu/~bilge/pubs/2013/EG13-Pejsa.pdf | text, part |
| U8 | An Inverse-Linear Logistic Model of the Main Sequence (J Eye Mov Res 10(3)) | Duchowski, Krejtz, Biele and others | 2017 | https://www.mdpi.com/1995-8692/10/3/17 | extract |
| U9 | Validating a Portable Device for Blinking Analyses through Laboratory Neurophysiological Techniques (Brain Sci 12, 1228) | Paparella and others | 2022 | https://www.mdpi.com/2076-3425/12/9/1228/htm | extract |
| U10 | Agreement Between a Pre-Markered T-Shirt and Manual Marker Placement for OEP Measures (Sensors 25, 4464) | Adhikari, Hunsicker, Pain, Dickinson, Winter | 2025 | https://openaccess.sgul.ac.uk/id/eprint/117917/1/sensors-25-04464.pdf | text, methods and tables |
| U11 | Effects of posture on chest-wall configuration and motion during tidal breathing in normal men (thesis, Kobe Univ.) | Takashima | 2017 | https://da.lib.kobe-u.ac.jp/da/kernel/D1006900/D1006900.pdf | text, part |
| U12 | A Novel Method of Analysis for Prolonged-Standing Data | Rekant, Wiltman, Chambers | 2019 | https://stacks.cdc.gov/view/cdc/125393/cdc_125393_DS1.pdf | text, methods and results |
| U13 | Estimation procedures affect the center of pressure frequency analysis (Braz J Med Biol Res) | Vieira, Oliveira, Nadal | 2009 | https://scielo.br/j/bjmbr/a/gkzpT4VK8BXN7WpbN5jFxtD/?lang=en | extract |
| U14 | Characterization of normative hand movements during two functional upper limb tasks (PLoS ONE) | Valevicius and others | 2018 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6013217/fullTextXML | extract |
| U15 | Grasping at laws: speed-accuracy trade-offs in manual prehension (JEP:HPP, author copy) | McIntosh, Mon-Williams, Tresilian | 2018 | https://eprints.whiterose.ac.uk/125678/1/McIntosh_2017_JEPHPP_grasping_at_laws_author_copy.pdf | text, most |
| U16 | An Experimental Validation and Comparison of Reaching Motion Models for Unconstrained Handovers (arXiv 2108.12780) | Chan, Tran, Sheikholeslami, Croft | 2021 | https://arxiv.org/pdf/2108.12780 | text, most |
| U17 | Minimum Jerk Trajectory Generation for Straight and Curved Movements (book chapter, arXiv 2102.07459) | Sharkawy | 2021 | https://arxiv.org/pdf/2102.07459 | text, part |
| U18 | Modeling Relaxed Hand Shape for Character Animation (AMDO 2006) | Neff, Seidel | 2006 | https://www.cs.ucdavis.edu/~neff/papers/amdo_06_NeffSeidel.pdf | text, most |
| U19 | A comparison of performance and kinematics in throwing with the dominant and non-dominant arm in handball players (ISBS 2006) | van den Tillaar, Ettema | 2006 | https://ojs.ub.uni-konstanz.de/cpa/article/view/127/90 | text, full |
| U20 | Fastball pitching performance only slightly decreases after mobility impediment of the pelvis and trunk (Front Sports Act Living) | Leenen, van Trigt, Hoozemans, Veeger | 2022 | https://www.frontiersin.org/articles/10.3389/fspor.2022.1044616/full | extract |
| U21 | Three-Dimensional Upper Body Kinematics and Inter-articular Kinematic Sequence During a Canoe Polo Throw (Front Sports Act Living) | Assila and others | 2021 | https://www.frontiersin.org/articles/10.3389/fspor.2021.777410/full | extract |
| U22 | Comparison of Kinematic Sequences During Curveball and Fastball Baseball Pitches (Front Sports Act Living) | Scarborough, Colón, Linderman, Berkson | 2021 | https://www.frontiersin.org/articles/10.3389/fspor.2021.699251/pdf | text, results |
| U23 | Biomechanical analysis of fist punch gyaku-zuki in karate (ISBS 2008) | Hofmann, Witte, Emmermacher | 2008 | https://ojs.ub.uni-konstanz.de/cpa/article/view/1937/1805 | text, full |
| U24 | Biomechanical Analysis of the Cross, Hook, and Uppercut in Junior vs. Elite Boxers (Front Sports Act Living) | Dinu, Louis | 2020 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7739747/fullTextXML | extract |
| U25 | Biomechanical analysis: a sequence of angular velocity and coordinated muscles activity during baseball hitting (ISBS 2015) | Lim, Park, Kwon | 2015 | https://ojs.ub.uni-konstanz.de/cpa/article/view/6368/5737 | text, full |
| U26 | Kinematics of lower and upper extremity motions during the fencing lunge (ISBS 1998) | Hassan, Klauck | 1998 | https://ojs.ub.uni-konstanz.de/cpa/article/view/965/879 | text, full |
| U27 | Older Adults with Weaker Muscle Strength Stand up from a Sitting Position with More Dynamic Trunk Use (Sensors 18, 1235) | van Lummel and others | 2018 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5948784/fullTextXML | extract |
| U28 | Lifting Techniques: Why Are We Not Using Evidence To Optimize Movement? (IJSPT) | Washmuth, McAfee, Bickel | 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8720246/fullTextXML | extract |
| U29 | Laboratory Analysis of Backpack Design and Walking Gradient Effects on Gait Kinetics and Kinematics (Sports 13, 350) | Grigg, Kabaliuk, Walter | 2025 | https://www.mdpi.com/2075-4663/13/10/350 | extract |
| U30 | Anatomy of an Enemy Attack in Dark Souls 3 (Game Developer) | Zhang | 2022 | https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3 | extract |
| U31 | Thread on hit pause, part 2 | de Heras (developer) | 2021 | https://threadreaderapp.com/thread/1385104062157254660.html | extract |
| U32 | On Reaction Times (Killer Instinct guide) | Infil | not stated | https://ki.infil.net/reaction.html | extract |
| U33 | Sword melee animation guide | MoCap Online Team (vendor blog) | 2026 | https://mocaponline.com/blogs/mocap-news/sword-melee-animation-guide | extract |
| U34 | Hitlag (SmashWiki, community) | community | not stated | https://ssbwiki.com/Hitlag | extract |
| U35 | Parry frame data, Dark Souls 2 (community wiki) | community | not stated | https://darksouls2.wikidot.com/parry | extract |

### Smaller sources, one or two facts each

| Id | Title | Authors | Year | URL | Read |
|---|---|---|---|---|---|
| U36 | Improvements in spatiotemporal outcomes, but not in recruitment of automatic postural responses [title cut] (Front Sports Act Living) | Staring and others | 2022 | https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2022.1008236/full | extract |
| U37 | Age differences in anticipatory and executory mechanisms of gait initiation following unexpected balance perturbations (EJAP) | Laudani and others | 2021 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7862204/fullTextXML | extract |
| U38 | An investigation of the ergonomics and biomechanics of rifle shooting from the standing position (MSc thesis, UCT) | Smith | 1991 | https://open.uct.ac.za/bitstreams/4505ca73-91fc-4f1f-bf2e-03455898d539/download | text (poor scan), part |
| U39 | Perturbing reach elicits anticipatory responses in transport and grasp (Front Hum Neurosci) | Akbaş and others | 2024 | https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2024.1423821/full | extract |
| U40 | Reach-to-grasp after stroke, supine task, healthy control group (Front Neurol 10:408) | Broome and others | 2019 | https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2019.00408/full | extract |
| U41 | Reaction strategies before and after the initiation of counterattacks in elite and sub-elite Kendo athletes (Front Sports Act Living) | Matsuzaki and others | 2026 | https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2026.1947221/full | extract |
| U42 | Development of Shinai-Embedded IMU-Based Sensing System for Motion Analysis of Kendo Swings (Sensors 26, 3356) | Ogai, Sanekata | 2026 | https://www.mdpi.com/1424-8220/26/11/3356 | extract |
| U43 | Using Wearables to Monitor Trunk Kinematics and Accuracy in the Sport of Axe Throwing (Appl Sci 13, 8155) | Evans, Bini | 2023 | https://mdpi.com/2076-3417/13/14/8155 | extract |
| U44 | Comparative Time-Series Analysis of Hip and Shoulder Rotation in Baseball Bat Swings (arXiv 2503.06131) | Okubo, Tachibana | 2025 | https://arxiv.org/html/2503.06131v1 | extract |
| U45 | Kinematic Description of Elite vs. Low Level Players in Team-Handball Jump Throw (JSSM 9) | Wagner and others | 2010 | https://jssm.org/jssm-09-15.xml-Fulltext | extract, tables missing |
| U46 | Performance and Kinematics of Various Throwing Techniques in Team-Handball (JSSM 10) | Wagner and others | 2011 | https://www.jssm.org/jssm-10-73.xml-Fulltext | extract, figures missing |
| U47 | Combat Canceled: God of War & Action Game Design (Game Developer) | Williams | 2008 | https://www.gamedeveloper.com/game-platforms/combat-canceled-i-god-of-war-i-action-game-design | extract |
| U48 | Enemy Attacks and Telegraphing (Game Developer) | Stout | 2015 | https://gamedeveloper.com/design/enemy-attacks-and-telegraphing | extract |
| U49 | The influence of smoothness and speed of stand-to-sit movement [...] (Front Hum Neurosci 18) | Jeon, Dong, Dalby, Goh | 2024 | https://www.frontiersin.org/articles/10.3389/fnhum.2024.1399179/full | extract |
| U50 | Breathing exercises: influence on breathing patterns and thoracoabdominal motion in healthy subjects (Braz J Phys Ther 18) | Vieira and others | 2014 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4311599/fullTextXML | extract, figures missing |

Opened, but no usable number for this topic: Daemi and Crawford 2015 (PMC4461827, gaze model without timings), dos Santos and others 2017 (PMC5534162, sway only in figures), Zhu and others 2019 (arXiv 1901.01494), Massaroni and others 2017 (kar.kent.ac.uk/97335, OEP review), Jin and others 2025 (fphys.2025.1607933, no punch timings of its own), DeLucas 2015 (gamedeveloper.com, frame data as a design tool), Bardosi 1990 (ISBS, scan too damaged to trust).

## 2. Look-at: sharing a turn between eyes, head, trunk and feet

### Who moves, by size of the turn

- Below 20° of horizontal shift the eyes do nearly all of it. At about 30° the head already gives about one third. The head's share grows from there. (U4, which cites earlier work)
- Average head rotation in free viewing is about 38° for a 50° gaze shift, with a range of about 30° to 45° between people (N = 80, video in VR). (U4)
- People differ a lot. At 20° the head turns from about 5° to nearly 15°. At 30° it turns from about 12-15° to about 22-25°. From 20° up, "eye movers" and "head movers" stay about 10° apart. So head share is a trait of the character, not random per look. (U4)
- Beyond 50° the torso joins in more and more. Within ±50° it is not normally needed. (U4)
- The range in which the head stays still is about ±18° on average (prior work cited in U3). 90% of gaze shifts without head movement were within ±30° horizontally and ±12° vertically. (U3)
- In a visual search the head gave about 35% of a horizontal shift and about 20% of a vertical one. (U3)
- 57% of head movements that contained saccades held more than one: about 43% held one saccade, about 36% held two. One slow head turn with two or more eye jumps inside it is normal. (U3)

### Limits

- Eye in the head: mechanical limit about ±55° (prior work cited in U3). U5 gives a human range of 45° to 55°. U4 says about 50°, and that more than 30° off centre is rarely held.
- In turns as fast as possible, the eye moved 46.8 ± 5.6° in the head, near its limit, whatever the size of the turn. (U1)
- Head: 80-90° horizontally and 60-70° vertically (cited in U4).

### Order and delay

- Standing turn of 180°, 21 young adults. Onset times by turn speed (U2):

| Segment | Slow, 3 s | Moderate, 2 s | Fast, 1.5 s |
|---|---|---|---|
| Head | 0.53 s | 0.54 s | 0.52 s |
| Thorax | 0.57 s | 0.58 s | 0.55 s |
| Pelvis | 0.65 s | 0.60 s | 0.57 s |
| Leading foot | 0.91 s | 0.82 s | 0.69 s |
| Trailing foot | 1.25 s | 1.13 s | 0.89 s |

- Derived from that table: the thorax follows the head by 30-40 ms, the pelvis follows the head by 50-120 ms, the leading foot by 170-380 ms, the trailing foot by 370-720 ms. A faster turn squeezes the delays, and the order stays head, thorax, pelvis, leading foot, trailing foot at every speed. (U2)
- The zero of the time axis is not clear in U2. Use the differences between segments, not the absolute times. Eyes were not measured there.
- Foot rotation begins on average about 350 ms after the eye (earlier study cited in U1).
- Ankle muscles fire about 30 ms before the eye moves when the target is known. The weight shift is prepared before anything visible turns. (U1)
- Whether head or eyes start first is variable. U5 draws a head delay between -100 ms (head first) and +100 ms (eyes first), a range its authors chose from the literature.
- Odds of head first against eyes first in U5: large shift over 30° 3.05, forced intent 2.20, predictable target 1.6, high vigilance 1.33, high target salience 0.53 (so a salient target favours eyes first). A target that is heard and not seen is always head first.

### Speed and duration

- Standing, as fast as possible, single-step turns (6 adults, U1):

| Turn | Peak head speed in space | Gaze duration |
|---|---|---|
| 90° | 279 ± 80 °/s | 315 ± 75 ms |
| 135° | 363 ± 110 °/s | 449 ± 107 ms |
| 180° | 428 ± 127 °/s | 599 ± 135 ms |

- Gaze done in several steps is slower: 172, 211 and 266 °/s, and 506, 611 and 791 ms for the same targets. (U1)
- Duration grows by 3.2 ms per degree in the single-step turns. (U1)
- Bigger turns get more head speed from a longer acceleration phase, not from stronger acceleration: mean 1362 °/s² for all sizes. (U1)
- At a freely chosen speed only 60%, 35% and 25% of turns to 90°, 135° and 180° were done in one gaze step (earlier studies cited in U1). At full speed it was 82%, 78% and 56%. A calm look behind should therefore land in two or more steps most of the time.
- Trunk rotation was on average larger than head-on-trunk rotation throughout these large turns. (U1)
- Timed 180° turns: peak head speed 137, 181 and 272 °/s for 3 s, 2 s and 1.5 s turns. The head led the thorax by at most 17°, 18° and 22°. Steps needed: 4.3, 3.4 and 3.0. The printed step size is 73-79°, which does not add up to 180° with that many steps, so check how U2 counts it. (U2)
- Head movements in search last 200-800 ms. (U3)

### A ready model for animation (U5)

- Peak eye speed grows linearly with shift size and saturates at about 500 °/s at or beyond the eye's range.
- Peak head speed grows linearly with shift size. Their example: a 24° shift gives 50 °/s.
- Speed over progress g (0 to 1): V = 2·Vmax·g for g < 0.5, then V = 4·Vmax·g² - 8·Vmax·g + 4·Vmax. Derived: V is 0 at g = 0, so code that steps this formula needs a small starting push.
- Effective eye range at the start: OMR · (IEP/360 + 0.75), where IEP is the eye's offset away from the target in degrees. During the shift, multiply by (1 - headSpeed/600). So a faster head means a smaller eye range.
- When the eyes reach the target, lock them on it, and let them counter-rotate against the head until the head has finished (VOR).
- "Head alignment" 0% stops the head when the eyes arrive, 100% turns the head until it faces the target.
- Viewers judged this model more realistic than a model without head delay (p = .017). Naturalness overall was only marginally better (p = .068).
- When a speaker names an object, the look towards it should come 800-1000 ms before the word (cited in U6).

### Where sources differ

- Head speed: U5 uses about 2 °/s per degree (24° gives 50 °/s) for calm looks. U1 measured about 3 °/s per degree at 90° with subjects told to go as fast as possible. U2 gives about 0.8 to 1.5 °/s per degree for timed 180° turns (derived). Treat it as a range set by urgency.
- When the head joins: 18° (U3), 20° (U4), 30° as the edge of "large" (U5).

## 3. Saccades and blinks

### Saccades

- Duration grows linearly with size: T = a + b·A. Published pairs collected in U8: a = 37 ms, b = 2.7 ms/° (Baloh 1975). a = 23 ms, b = 2.7 ms/° (Collewijn 1988). a = 20-30 ms, b = 2-2.7 ms/° (the "Eyes Alive" animation model of Lee and others).
- The line holds up to about 80°. Most natural saccades are 15-20° or less, or up to 30° without the head. (U8)
- Peak speed rises almost linearly up to 15-20° and then saturates. One classic fit has a ceiling of 551 °/s and a size constant of 14°. (U8)
- During whole-body turns as fast as possible, a 46.8° eye movement took 261 ± 87 ms with a peak of 448 ± 135 °/s. (U1)
- The eye is never quite still. Microsaccades were 0.40-0.54° on average, at 1.6 to 4.3 per second, lasting 10-20 ms. (U8)
- One cycle of fixation and saccade takes at least about 200 ms. (U3)

### Blinks

| Type (U9, right eye) | Lid travel | Peak closing speed | Peak opening speed |
|---|---|---|---|
| Spontaneous | 7.64 ± 2.78 mm | 96 mm/s | 48 mm/s |
| Voluntary | 11.10 ± 2.75 mm | 170 mm/s | 101 mm/s |
| Reflex | 10.47 ± 2.69 mm | 187 mm/s | 92 mm/s |

- The lid closes about twice as fast as it opens. (derived from U9)
- A spontaneous blink moves the lid less far than a voluntary one: 7.6 mm against 11.1 mm on the right, 5.1 mm against 10.7 mm on the left. A blink that does not fully close is normal. (U9)
- Rate at rest: 16.1 ± 7.6 per minute with one system and 17.3 ± 8.5 with the other. (U9) Derived: one blink every 3.7 s on average, with a very large spread between people.
- Blinks also come with gaze shifts. U7 starts a gaze blink at the start of the shift, or times it so that the lids are closed as the eyes begin to counter-rotate. In that model the lids are fully closed 35% of the way through the blink.
- No opened source gave blink duration in ms. See "Not found".

## 4. Breathing

### Rate and depth (U10, 39 healthy adults aged 18-40, cycling)

| State | Breaths per min | Tidal volume | Inhale time |
|---|---|---|---|
| Rest | 15.7 ± 3.7 | 0.67 ± 0.17 L | 1.56 s |
| Low effort | 25.1 ± 6.6 | 1.36 ± 0.39 L | 1.17 s |
| Moderate | 30.6 ± 7.5 | 1.62 ± 0.38 L | 0.99 s |
| High | 38.4 ± 9.7 | 1.97 ± 0.48 L | 0.82 s |
| Recovery, after 3 min | 24.0 ± 6.6 | 1.37 ± 0.45 L | 1.26 s |

- These are the gas analyser values. The marker shirt read 1-2 breaths per minute lower. (U10)
- Derived: a breath cycle lasts 3.8 s at rest and 1.6 s at high effort. The inhale takes about 41% of the cycle at rest and about 50-53% in effort. So at rest the exhale is longer, and in effort both halves are equal.
- Derived: from rest to high effort the rate grows 2.5 times and the depth 2.9 times. Raise both, not only the rate.
- Three minutes after effort the rate is still about 1.5 times and the depth about 2 times the rest value. Do not snap back to idle breathing. The study did not measure earlier or later points.

### Which part moves, and how far (U11, 15 healthy men, quiet breathing, sitting)

| Place | Up | Forward | Sideways |
|---|---|---|---|
| Upper chest, front | 1.9 ± 1.1 mm | 1.9 ± 1.4 mm | about 0 |
| Lower ribs, front | 2.6 ± 1.3 mm | 2.8 ± 1.1 mm | about 0 |
| Lower ribs, side | 2.2 ± 0.9 mm | 2.1 ± 1.1 mm | 1.0 ± 0.9 mm outward |
| Belly, front | 0.9 ± 0.9 mm | 4.8 ± 2.6 mm | about 0 |

- The belly moves most, and almost only forward. The ribs move up and forward by similar amounts. (U11)
- Lying on the back, the upper chest moves far less: 1.1 mm up and 0.7 mm forward. The belly stays about the same: 5.6 mm forward. (U11)
- So real quiet breathing is a matter of millimetres. A visible idle breath in a game is an exaggeration, and that is a style choice.
- In deliberate belly breathing, the belly gave about 60% of the volume (45° recline). (U50)
- No opened source gave shoulder or clavicle movement.

## 5. Standing still: sway and weight shifts

- Sway of the centre of pressure is mostly below 1 Hz. Reported contributions reach 2 Hz. (U13)
- Median forward-back sway frequencies reported by three earlier studies: 0.06, 0.18 and 0.6 Hz. They differ tenfold because test length and processing differ. (U13)
- Definition of a weight shift: more than 10% of body weight moves to the other leg and stays for at least 7.5 s. A fidget is the same change that lasts 0.75 to 7.5 s. (U12, 7 people, 41 h of data)
- People have a style. Five of the seven made more fidgets than shifts. Two made more shifts than fidgets. (U12)
- Both rise with time spent standing: fidgets were significantly more frequent at hour 5, shifts at hour 3. (U12)
- The counts per hour are only in the figures of U12, so no rate is given here.
- Seen only in a search result, not opened: Duarte and Zatsiorsky 1999 reported a shift about every 316 ± 292 s forward-back and every 199 ± 148 s sideways. Another search result for Duarte, Harvey and Zatsiorsky 2000 said about two pattern events of any kind per minute. Check these before use.

## 6. Reaching and the wrist path

### Minimum jerk

- Position follows a polynomial of fifth degree in time. With normalised time τ, speed is (distance/T)·(30τ² - 60τ³ + 30τ⁴). (U17)
- Derived: the peak is at the middle and is 1.875 times the mean speed.

### What real hands do

- Real reaches to grasp are not symmetric. The hand reached peak speed at 25-44% of the movement, not at 50%. When carrying the object to its goal, the peak came at 21-46%. (U14, 20 adults, everyday tasks at 0.8-1.2 m height)
- So the slowing-down half is longer than the speeding-up half. (U14, U15)
- Durations and speeds (U14):

| Movement | Hand path | Time | Peak hand speed |
|---|---|---|---|
| Reach and grasp | 0.38-0.85 m | 0.63-1.10 s | 0.82-1.47 m/s |
| Carry and release | 0.61-1.07 m | 1.32-1.68 s | not extracted |

- Reaches had 1.1 to 1.4 speed bumps, carries 1.3 to 2.5. (U14) One smooth bell is right for a reach. A careful placement ends with a small second correction.
- Repeats of the same movement by one person differ by 13-32 mm along the path. (U14)

### Fitts's law

- For grasping, plain Fitts's law fits poorly: r² of 0.46 to 0.56 for the group. (U15)
- A two-factor model fits with r² of 0.97 to 0.98 (U15, 6 people, told to be quick and accurate). In ms and mm, with logarithms of base 10:
  - by depth D: T = -297 + 341·lg(A) - 54·lg(D)
  - by height H: T = -273 + 346·lg(A) - 72·lg(H)
  - by width W: T = -306 + 297·lg(A) + 0.65·W
- Derived for a 90 mm deep object: 358 ms at 170 mm, 452 ms at 320 mm, 509 ms at 470 mm. These are quick grasps. The everyday reaches of U14 took 0.6-1.1 s, so multiply by about 1.5 to 2 for a calm character.
- More distance raises the peak speed and lengthens both halves. A smaller target leaves the peak speed alone and only lengthens the slowing-down half. (U15)

### Path of the hand

- In standing handovers with a free body, the path was curved in nearly all cases. A straight minimum-jerk path fitted best in 1 of 1195 trials. Its mean error was 14.3 mm, against 2.4 mm for a version with a separate time for the vertical part and 2.0 mm for a conic curve. (U16)
- The vertical part of the movement tends to end sooner than the horizontal part. (U16)
- A handover reach takes about 1.2 s. People also twist the torso through the whole movement, lean at the end if the arm is not long enough, and sometimes step. (U16)

### Hand opening

- The fingers open while the hand travels. The largest opening comes at 72-81% of the reach and grasp. (U14)
- The largest opening was 99-118 mm for a pasta box and cups. (U14)
- In quick grasps the hand opens about 46 mm wider than the object, until the object is about 50 mm wide. Beyond that there is less margin, and the reach slows down. (U15)
- The hand begins to open almost at once: peak opening speed came 126 ms after the start, and peak hand acceleration at 177 ms. (U39)
- Disagreement: U40 found the largest opening at 36% of the movement. Its people lay on their back and moved the wrist only about 44 mm, so U14 is the better guide for a normal reach.

## 7. Hands and fingers

- Common rule: the last finger joint (DIP) bends 2/3 as much as the middle one (PIP). (Lin and others, cited in U18)
- Relaxed hand of one subject, with gravity cancelled (U18, Table 2), flexion in degrees:

| Finger | MCP | PIP | DIP |
|---|---|---|---|
| Index | 40 | 50 | 35 |
| Middle | 42 | 50 | 38 |
| Ring | 42 | 50 | 38 |
| Little | 29 | 42 | 40 |

- Thumb of the same hand: CMC abduction 42, CMC flexion 28, MCP 36, IP 24. (U18)
- Derived: in this relaxed hand DIP/PIP is 0.70 to 0.76 for three fingers and 0.95 for the little one. The 2/3 rule is close, but it is not exact for a hand at rest.
- With the arm hanging straight down, gravity opens the fingers. The measured change was about -14 to -21° at the MCP, -24 to -30° at the PIP and -28 to -35° at the DIP. (U18)
- Relaxed wrist: it drops 22° forward with the forearm level and the palm down, and 29° sideways with the palm vertical. (U18)
- Rest posture varies between people. Flexion from 21 to 60° was measured across six astronauts (cited in U18).
- When a person lets go, the wrist falls into its relaxed pose in 0.41-0.48 s and the fingers in 0.38 ± 0.13 s. (U18)
- So a flat, straight hand is never the rest pose. The rest pose of the hand also depends on where the forearm points.

## 8. Throwing

### Timeline of a hard standing throw (U19, 11 experienced handball players, dominant arm)

| Time before release | Event | Peak speed |
|---|---|---|
| -270 ms | pelvis turned furthest back | |
| -241 ms | upper torso turned furthest back | |
| -145 ms | ball starts to move forward | |
| -112 ms | pelvis rotation at its fastest | 521 °/s |
| -102 ms | elbow bent the most, 102° | |
| -65 ms | upper arm rolled back the most, 129° | |
| -53 ms | upper torso rotation at its fastest | 854 °/s |
| -37 ms | trunk tilts forward and wrist flexes at their fastest | 281 and 504 °/s |
| -17 ms | elbow extension at its fastest | 1421 °/s |
| 0 | release, 21.5 m/s, elbow still bent 53° | |
| after release | upper arm inward roll at its fastest | 2555 °/s at release |

(Speeds are converted here from rad/s. The furthest-back angles of pelvis, torso and arm are the maxima of table 2 in U19.)

- The weak arm keeps the same order and nearly the same timings. Its speeds are lower and its range is smaller. (U19)
- The cocking phase is taken to start 400 ms before release. (U46)
- Pelvis peak: 438 ± 105 °/s in a jump throw, 367 ± 77 °/s in a pivot throw. (U46)
- Inward roll of the upper arm reaches about 5000 °/s in jump throws (U45) and about 3500 °/s in a seated canoe polo throw (U21).

### Gap between the pelvis peak and the trunk peak

| Movement | Pelvis leads trunk by | Source |
|---|---|---|
| Handball, standing | 59 ms (derived) | U19 |
| Baseball fastball | 32.7 ms | U20 |
| Volleyball spike | 50 ms | cited in U21 |
| Tennis serve | 36 ms | cited in U21 |
| Handball, other study | 29 ms | cited in U21 |
| Canoe polo, seated | -18 ms, trunk first | U21 |

- So with feet on the ground the hips lead by about 30-60 ms, which is 2-4 frames at 60 fps. A seated or floating thrower loses this lead.
- With pelvis and trunk held back by a restraint, the gap shrank to about 20 ms and the pelvis peaked at 720 °/s instead of 675 °/s. Ball speed fell only by 0.6 mph. (U20)
- The strict order pelvis, trunk, arm, forearm, hand is an ideal. None of 71 curveballs showed it exactly. In the most common order (18 of 71) the hand peaked before the forearm. In the next one (17 of 71) the arm and the hand peaked together and the forearm came last. (U22)
- What all of the most common patterns share is pelvis first and trunk second. The order of arm, forearm and hand varies. (U22)

## 9. Punches

- Reverse punch in karate from standing, 3 fighters: 386, 320 and 341 ms in total, from the first hip movement to the full stretch of the arm. (U23)
- Order: the hip starts, then the shoulder, then the arm stretches. The fist's peak speed ends the second of three phases, and a short braking phase follows until the arm is straight. So the fist is fastest before the arm is straight. (U23)
- Peak speeds: hip 1.5-2.5 m/s, shoulder 2.9-3.4 m/s, fist 8.1-8.4 m/s. (U23)
- The braking phase hardly varied between fighters. The start phase varied the most. (U23)
- Boxing, elite rear hand at impact: cross 8.1 m/s, hook 11.2 m/s, uppercut 10.2 m/s. (U24)
- The elbow at impact is still well bent in the hook and uppercut (117° and 100°) and also in the cross (113°). (U24, angle convention not checked)
- What drives the fist: the elbow in a cross (39%), the shoulder in a hook (50%) and in an uppercut (55%). (U24)
- In a cross, elite boxers put 61% of the ground force on the front foot at impact. (U24)

## 10. Swings: sword, bat, axe

No opened source measured a sword cut or an axe chop joint by joint. The nearest data:

- Two-handed bat swing (3 recreational players): peak speeds rise in the order pelvis 389 °/s, trunk 601 °/s, bat tip 1953 °/s. The trunk was turned 22° against the pelvis just before contact. (U25) An earlier study it cites gives 33° between foot-off and contact.
- Bat swing filmed at 60 fps (4 players): in skilled players shoulder rotation peaked 1 frame after the wrist snap. In unskilled players it peaked 3 frames before it. (U44, very small sample)
- Bat swing plane against the horizontal: hips 13-22° in all players, shoulders 26-36° in skilled players and 41-52° in unskilled ones. (U44)
- Kendo strikes of an opponent lasted about 200-267 ms. (U41)
- A repeated kendo practice swing takes 0.5-1.0 s for the full cycle. (U42)
- Reaction time of trained fighters to a strike: 387-391 ms. (U41)
- Fencing lunge (4 young fencers): foil peak 2.9-3.7 m/s, hip peak 1.8-2.2 m/s. The hit comes within 0.1 s of the peak. The correct order is arm first, legs after. Two of the four did it the other way round. (U26) So a thrust is arm first, and a throw or swing is hips first.
- Axe throw, overhead: the axe goes back to about 135° of shoulder flexion and leaves the hand slightly before 90°. (U43)
- Two-handed weapon in a game, from a vendor's guide: both hands stay on the grip for the whole attack, and the trunk drives the swing, not the arms. The body turns a little further than the arms and then comes back to centre. (U33)

## 11. Attack timing in games

### Phases

- Vendor guide, at 30 fps (U33):

| Part | Light attack | Heavy attack |
|---|---|---|
| Wind-up | 0.1-0.2 s | full visible motion, no number |
| Swing | 0.2-0.4 s | 0.4-0.8 s |
| Whole attack | 20-35 frames (0.7-1.2 s) | 45-80 frames (1.5-2.7 s) |
| Recovery, heavy two-handed | | 0.8-1.5 s |

- The blade is fastest at about 60-70% of its arc and carries on 30-60° past the target. (U33)
- Dark Souls 3 enemies (U30): signal and attack together last at least 340 ms. The damaging part is 2-4 frames. The held end pose is at least 240 ms if it is bait, or 170 ms if a return follows. The return is the longest phase. Some moves are shorter on purpose.
- Weapon weight changes the start-up more than the damaging part. Parry moves in Dark Souls 2, in frames, frame rate not stated on the page (U35):

| Weapon | Start-up | Active | Recovery |
|---|---|---|---|
| Dagger | 11 | 8 | 41 |
| Thrusting sword | 13 | 14 | 45 |
| Curved greatsword | 25 | 11 | 40 |
| Greatsword | 31 | 8 | 40 |
| Ultra greatsword, great hammer | 39 | 9 | 49 |

- These are parries, not attacks. They show a pattern, not attack values.
- A fair attack needs a readable delay before it. The source gives no number. (U48)
- Players react to one clear signal in about 265 ms, 16 frames at 60 fps. (U32)
- In practice, 15 frames is mostly not reactable, 19 is the edge if the weapon rises first, 27 is easy when it is the main threat, about 45 is easy for beginners. (U32)
- A long start-up whose first frames barely move is as hard to read as a short one. The first frames of the wind-up must change the silhouette. (U32)

### Hit stop

| Game or source | Freeze on hit | Source |
|---|---|---|
| Street Fighter V | 8 / 12 / 15 frames for light / medium / heavy | U31 |
| Devil May Cry 5 | heavy attacks only | U31 |
| God of War | every attack | U31 |
| Smash Ultimate | floor(damage × 0.65 + 6) frames at base, cap 30 | U34 |
| Smash Ultimate, 15% hit | 15 frames | U34 |
| Vendor guide | 1-4 frames, or 2-4 frames of slowed motion | U33 |

- The sources disagree by a factor of about four. Fighting games freeze for longer than the vendor guide suggests for action games.
- Hit pause slows only the attacker and the victim. The rest of the world goes on. (U31) The vendor guide instead slows global time to 0.02 for 3-5 frames. (U33)

### Cancels

- Leaving an attack early may be allowed only before the hit, only after it, or at any time. God of War's basic attacks can be left before the hit, and its strong specials only after it. (U47)
- Vendor guide: the next attack of a combo may start from about 70% of the recovery. (U33)

## 12. Being hit, pushed or recoiling

- A game hit reaction lasts 0.3-0.5 s, comes in four directions, can be interrupted by the next hit and moves the body a little. (U33)
- Stepping after a strong pull of the ground (18 people after a stroke, so slower than healthy): step onset at 280-290 ms forward and 320 ms backward. Step length 0.48-0.55 m forward and 0.37-0.44 m backward. The step itself takes 0.25-0.33 s. (U36)
- In that study the trunk leaned 18-22° when the foot landed forward and only about 2° when it landed backward. (U36)
- A sideways pull just before a planned step shortens it in young adults from 52.5 to 43.7 cm. The preparation grows from 501 to 580 ms. (U37)
- So a stagger is a delay of about 0.3 s and then a step of about 0.3 s. A foot that moves in the same frame as the hit will look wrong.
- Rifle recoil, .308 calibre, standing, 9 shooters: the push on the shoulder lasts 24-35 ms and averages 212-294 N. (U38) That is about 2 frames at 60 fps, so recoil is a jolt, and everything after it is the body's answer.
- The energy into the shoulder varied from 17 to 43 J between shooters with the same rifle. Posture and muscle tension were offered as the reason. (U38)

## 13. Sitting, lifting, carrying

### Standing up (U27, older adults, highest of three seat heights, called 100%)

- Total 1.60 s: 0.76 s of leaning forward, then 0.84 s of rising. (medians)
- The trunk leans forward by 38 ± 8° at a peak of 113 °/s, and then comes back 29 ± 9° at a peak of 57 °/s.
- With the seat at 80% of that height the lean grows to 42° and the total to 1.70 s.
- So the trunk leans first, for about half of the time, and the rise comes after that. A character that rises with an upright back will look wrong.

### Sitting down

- Knees bend 73 ± 9° at a normal pace and 81 ± 9° when told to land softly. (U49, 12 young adults) No duration was given.

### Lifting from the floor (U28)

| Style | Knee flexion | Trunk flexion |
|---|---|---|
| Stoop | under 45° | about 90° |
| Semi-squat | about 90° | about 45° |
| Squat | about 135° | under 30° |

- Stoop is described as the quicker one. No number. (U28)
- Seen only in a search result, not opened: 15 kg box lifts took 4.6 s freely, 4.9 s in squat and 5.9 s in stoop, which contradicts U28 on stoop being quicker. Check before use.

### Carrying on the back (U29, 8 people, pack of 15% of body weight, 1.1 m/s)

- Forward lean of the lower trunk on the flat: 11.6° without a pack and 16.3° with a pack, so about 5° more.
- Uphill at 12°: 13.9° without and 17.7° with. Downhill at 12°: 9.6° without and 15.3° with.
- When 30% of the load hangs in front, the lean is only about 1° more than without a load. (U29)
- The range of trunk movement in a stride did not change with the pack. (U29)

## 14. Where sources disagree, in short

| Topic | Values | Better choice, and why |
|---|---|---|
| Head joins the look from | 18° (U3), 20° (U4), 30° (U5) | a threshold per character between 15° and 30°, because people differ (U4) |
| Hand speed profile | symmetric, peak at 50% (U17), peak at 21-46% (U14) | asymmetric for grasping and placing |
| Hand path | straight (minimum jerk), curved (U16) | curved for a standing body |
| Largest hand opening | 72-81% (U14), 36% (U40) | 72-81%; U40 used a tiny movement lying down |
| Fitts's law for grasping | poor fit, r² about 0.5 (U15) | the two-factor formula of U15 |
| DIP/PIP | 0.67 (cited in U18), 0.70-0.95 (measured in U18) | 0.67-0.76, except the little finger |
| Pelvis before trunk | +59, +50, +36, +33, +29 ms, and -18 ms seated | +30 to +60 ms with feet on the ground |
| Hit stop | 1-4 frames (U33), 8-15 frames (U31) | depends on the genre |

## 15. Not found

- Blink duration in ms, split into closing, closed and opening. The papers that hold it (Kwon 2013, Sforza 2008, Sanchis-Jurado 2020) were blocked or gave an error.
- Weight shifts or fidgets per minute as a printed number in an opened source.
- Amplitude of standing sway in mm. The data paper that was opened shows it only as graphs.
- Neck as a part of its own. Every opened source treats head on trunk as one joint, so there is no sourced split between neck bones, or between chest and spine bones.
- Share of upper ribs, lower ribs and belly in breathing volume, at rest and in effort. Shoulder and clavicle movement in breathing.
- Breathing in the first minutes after effort, and how long it takes to return to rest.
- Two-handed holds: no source with numbers. Only the vendor's remark that both hands stay on the grip.
- Finger coupling from measured grasps (Santello and others). The pages gave errors.
- Eye ahead of the hand when picking something up, in ms (Lavoie 2018). The thesis was blocked.
- Elbow and shoulder angles over time in a reach.
- Joint-by-joint timing of a sword cut or an axe or hammer blow.
- Jab, cross and hook durations. One search result named 405 ms for a jab, but the paper could not be opened.
- Fighting-game start-up, active and recovery tables by attack strength. Capcom, Dustloop, SuperCombo mirror and Prima pages refused access.
- Pushing a heavy object, carrying a box in front, duration of sitting down.
- Step reaction of healthy people to a push on the body. The numbers here are from people after a stroke.
- How far shoulder and muzzle move in recoil, and how long the return takes.
- Facial basics: no source was looked for beyond blinks and gaze.
- Flash and Hogan 1985 itself was not opened, because the PMC service gave an error and the journal refused access. The minimum-jerk facts come from U16 and U17.

## 16. Access notes

- Europe PMC returned HTTP 500 for about ten articles on every try. They were left alone after one or two retries.
- Pages behind a bot check (UCLan, HAL, UMH, the SuperCombo mirror) were not read and not worked around.
- PDFs were saved by WebFetch itself and converted with pdftotext into `/private/tmp/claude-501/s/370658134099/scratchpad/sources/upper/`.
