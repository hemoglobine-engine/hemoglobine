# 10. Skeleton, skinning and proportions

Purpose: facts for an engine-independent rulebook on procedural 3D character animation. Topic: rig, skin and proportion errors that make good motion look broken.

How to read this file

- Every fact carries a source id. **[D]** marks a number that was computed here from sourced numbers or a sourced formula. It is not a quotation of the source.
- "Read" column. **Text** = the extracted text of the document was read directly. **Page** = the page was opened with WebFetch, which answers questions about the page through a small model; numbers come from that answer and were not checked against the raw page. **Part** = only part of the document was served or read.
- Angles are degrees, H = standing height, M = body mass.

## 1. Sources

| Id | Title | Author, year | URL | Read |
|---|---|---|---|---|
| S1 | Joint Range of Motion Study, reference values | CDC, data 2003-2006 | https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html | Page |
| S2 | Public use dataset for normal joint range of motion, protocol and sample tables (same study as S1) | CDC, 2010 | https://stacks.cdc.gov/view/cdc/153156/cdc_153156_DS1.pdf | Text, full |
| S3 | Finger range of motion in healthy Indian volunteers (PMC11436331; authors not captured) | 2024 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11436331/fullTextXML | Page |
| S4 | Thoracic spinal segments, range of motion in vitro (PMC5433776; authors not captured) | 2017 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5433776/fullTextXML | Part |
| S5 | Association between Age, Sex and Cervical Spine Sagittal Plane Motion | Zárate-Tejero et al., 2023 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9967952/fullTextXML | Part |
| S6 | Active Measurement Systems of the Thoracic Range of Movements: systematic review and meta-analysis | Esteban-González et al., 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9026805/fullTextXML | Part |
| S7 | Lumbar inter-vertebral motion and lordosis in healthy adult males | du Rose, Breen, 2016 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4785734/fullTextXML | Page |
| S8 | Normal Ranges of Joint Motion (Stretching FAQ, values after Kurz) | Appleton | https://homepages.physik.uni-muenchen.de/~Klaus.Steinberger/budo/sfaq/stretching_8.html | Page |
| S9 | Joint ROM table (cites Luttgens & Hamilton 1997) | WikEM | https://wikem.org/wiki/Joint_ROM_(Table) | Page |
| S10 | Foot and ankle examination article, Table 5 (PMC5241541; title and authors not captured) | - | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5241541/fullTextXML | Page |
| S11 | Passive quasi-stiffness in the first metatarsophalangeal joint | Heng et al., 2016 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5080733/fullTextXML | Page |
| S12 | Clinical measurement of the dart throwing motion of the wrist (PMC6104201) | - | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6104201/fullTextXML | Page |
| S13 | Kinematic linkage of finger joints: estimating the distal joints | Roda-Sales, Sancho-Bru, Vergara, 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9541616/fullTextXML | Page |
| S14 | Shoulder and scapula kinematics with a portable sensor system (PMC7221052; authors not captured) | - | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7221052/fullTextXML | Page |
| S15 | Shoulder kinematics under 35 versus over 45 years (PMC7924070; authors not captured) | - | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7924070/fullTextXML | Part |
| S16 | Commentary that restates scapulohumeral rhythm (PMC11788122) | - | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11788122/fullTextXML | Page |
| S17 | Scapulohumeral rhythm, teaching page | Thompson, OUHSC | https://ouhsc.edu/bserdac/dthompso/web/namics/scapryme.htm | Page |
| S18 | Body Segment Parameters notebook (tables after Dempster/Winter 2009 and Zatsiorsky/de Leva 1996) | Duarte, BMC | https://raw.githubusercontent.com/demotu/BMC/master/notebooks/BodySegmentParameters.ipynb | Part (tables complete) |
| S19 | Multibody worker model, Table 1 (after Drillis & Contini 1966) (PMC6928058) | 2019 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6928058/fullTextXML | Page |
| S20 | Healthcare 10(10):2054, Tables 4 and 5 | 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9602786/fullTextXML | Part |
| S21 | Gait paper, Table 1 (rule after Kirtley 2004) (PMC10702241) | 2023 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10702241/fullTextXML | Part |
| S22 | Validation of the Drillis & Contini Correlation Model | Almeida et al., 2025 | https://cnb2025.tecnico.ulisboa.pt/prog_cnb2025_web/abstracts_cnb225/ID_387_794_Resumo%20CNB2025%20-%20Drillis%20%20Contini_Final.pdf | Text, two-page abstract |
| S23 | Skinning course, Part I: Direct Skinning Methods and Deformation Primitives | Kavan, 2014 | https://www.skinning.org/direct-methods.pdf | Text, full |
| S24 | Elasticity-Inspired Deformers for Character Articulation | Kavan, Sorkine, 2012 | https://users.cs.utah.edu/~ladislav/kavan12elasticity/kavan12elasticity.pdf | Text, full |
| S25 | Pose Space Deformation | Lewis, Cordner, Fong, 2000 | https://www.scribblethink.org/Work/PSD/PSD.pdf | Text, full |
| S26 | Chapter 3: Skin (CSE169 course reading) | UC San Diego | https://cseweb.ucsd.edu/classes/sp16/cse169-a/readings/3-Skin.html | Page |
| S27 | News report on Le & Hodgins, Optimized Centers of Rotation | phys.org, 2016 | https://phys.org/news/2016-07-character-animation-technique-realistic-joints.html | Page (paper itself too large to fetch) |
| S28 | Retargetting Motion to New Characters (preprint) | Gleicher, 1998 | https://research.cs.wisc.edu/graphics/Courses/cs-838-1999/Papers/retarget-preprint.pdf | Text, full except the closing discussion |
| S29 | Contact-Aware Retargeting of Skinned Motion | Villegas et al., 2021 | https://arxiv.org/pdf/2109.07431 | Text, body and ablation |
| S30 | Skinned Motion Retargeting with Residual Perception of Motion Semantics & Geometry (R2ET) | 2023 | https://ar5iv.labs.arxiv.org/html/2303.08658 | Page |
| S31 | glTF 2.0 specification | Khronos | https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html | Part (coordinates, transforms, skins) |
| S32 | Coordinate System and Spaces | Epic | https://dev.epicgames.com/documentation/en-us/unreal-engine/coordinate-system-and-spaces-in-unreal-engine | Page |
| S33 | Migrating assets from Unity to Unreal | Epic | https://dev.epicgames.com/documentation/en-us/unreal-engine/migrating-assets-from-unity-to-unreal-engine | Page |
| S34 | IK Rig Animation Retargeting | Epic | https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine | Page |
| S35 | Muscle definitions | Unity | https://docs.unity.com/en-us/engine/current/manual/animation-section/animation-mecanim/avatar-creationand-setup/muscle-definitions | Page |
| S36 | HumanDescription.upperArmTwist | Unity | https://docs.unity3d.com/2023.2/Documentation/ScriptReference/HumanDescription-upperArmTwist.html | Page |
| S37 | Twists and Untwists | Cascadeur | https://cascadeur.com/help/rig/advanced_rigging/advanced_rigging_techniques/twist_bones | Page |
| S38 | Common issues | Cascadeur | https://cascadeur.com/help/common_issues | Page |
| S39 | Create pose space deformations | Autodesk Maya | https://help.autodesk.com/cloudhelp/ENU/MayaCRE-CharacterAnimation/files/GUID-00699C13-8CA1-450C-937D-57C7B3DFD8C6.htm | Page |
| S40 | Weighting the Character's Lower Half | Autodesk 3ds Max 2015 | https://help.autodesk.com/cloudhelp/2015/ENU/3DSMax-Tutorial/files/GUID-4F676CAA-1C0A-465F-BD0E-19AF4B1F0B14.htm | Page |
| S41 | Weighting the Character's Upper Half | Autodesk 3ds Max 2015 | https://help.autodesk.com/cloudhelp/2015/ENU/3DSMax-Tutorial/files/GUID-5FC55910-D704-47E8-A11A-2DC9A2B8BA3B.htm | Page |
| S42 | Skinning | UCBUGG course | https://ucbugg.github.io/learn.ucbugg/skinning | Page |
| S43 | Weight Painting Best Practices | Novedge (vendor blog) | https://novedge.com/blogs/design-news/cinema-4d-tip-weight-painting-best-practices-for-clean-joint-deformations-in-cinema-4d | Page |
| S44 | Skin a humanoid model | Roblox | https://create.roblox.com/docs/en-us/art/modeling/skin-a-humanoid-model | Page |
| S45 | Character specifications | Roblox | https://create.roblox.com/docs/art/characters/specifications | Page |
| S46 | Layered clothing | Roblox | https://create.roblox.com/docs/art/accessories/layered-clothing | Page |
| S47 | Fixing Poke-through | Reallusion Character Creator 5 | https://manual.reallusion.com/Character-Creator-5/Content/ENU/5.0/09_Transformer/Fixing-Poke-Through.htm | Page |
| S48 | Rigging with Skeletons (CSE458) | University of Washington | https://courses.cs.washington.edu/courses/cse458/OLD_au08/projects/project6/rigSkel.html | Page |
| S49 | Joint Placement (Maya Rigging Wiki, collected practitioner notes) | - | https://www.sites.google.com/site/mayariggingwiki/rigging-notes/rig-fundamentals/joint-placement | Page |
| S50 | Range of Motion and Neutral Zone of All Human Spinal Motion Segments (PMC11881816) | 2024-2025 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11881816/fullTextXML | Part (patterns only; numbers are in a supplement) |
| S51 | ShoulderTopology (image captions only) | Polycount wiki | http://wiki.polycount.com/wiki/ShoulderTopology | Page |

Count: 51 documents opened, 50 independent sources (S1 and S2 are one study). Seven were read directly as text: S2, S22, S23, S24, S25, S28, S29. The rest were read through WebFetch answers.

Weight of evidence: S1 to S7, S11 to S15 and S50 are measurements or reviews. S8 and S9 are secondary lists with no method. S43, S47 and S49 are practice notes, not measurements.

## 2. Joint limit table

Main values are from CDC (S1), healthy people aged 20-44, female / male mean. "Extremes" are the lowest and highest single person among 674 people aged 2-69 (S2). Sign: neutral standing pose = 0.

| Joint and motion | Main value | Extremes (S2) | Other sources | Notes |
|---|---|---|---|---|
| Hip flexion, knee bent | 134 / 130 (S1) | 96 to 159 | 110-130 (S8), 100 (S9) | Knee is allowed to bend during the test, otherwise the hamstrings stop the hip (S2) |
| Hip extension | 18 / 17 (S1) | -12 to 42 | 30 (S8, S9) | **Disagreement.** CDC stops when the pelvis starts to tilt (S2). More apparent extension is pelvis tilt, not hip |
| Hip abduction | 40 (S9), 45-50 (S8) | - | | |
| Hip adduction | 20 (S9), 20-30 (S8) | - | | |
| Hip internal rotation | 40 (S8, S9) | - | | |
| Hip external rotation | 45 (S8), 50 (S9) | - | | |
| Knee flexion | 142 / 138 (S1) | 114 to 164 | 130 (S8), 150 (S9) | Stops when calf and thigh meet (S2), so bulky legs stop earlier |
| Knee beyond straight | 1.6 / 1.0 (S1) | 0 to 19 | 15 (S8) | Treat 0 as the limit for a normal character. S8 is an outlier |
| Knee internal rotation | 10 (S8) | - | | One secondary source |
| Ankle dorsiflexion (toes up) | 14 / 13 (S1) | -10 to 48 | 20 (S8, S10), 30 (S9) | Passive, knee bent at least 30 (S2) |
| Ankle plantar flexion (toes down) | 62 / 55 (S1) | 27 to 90 | 45 (S8), 50 (S10), 20 (S9) | S9 lists 20 plantar and 30 dorsal, the reverse pattern of S1, S8 and S10. Do not use the S9 ankle row |
| Ankle/subtalar inversion | 35 (S10) | - | 20 "supination" (S8) | **Disagreement** S8 versus S10 |
| Ankle/subtalar eversion | 15 (S10) | - | 30 "pronation" (S8) | **Disagreement.** S10 names its references and gives inversion as larger than eversion |
| Big toe up (first MTP) | 65-110 across studies (S11) | - | | About 65-75 needed for push-off (S11) |
| Big toe down | 23-45 across studies (S11) | - | | Wide range partly due to different zero poses |
| Shoulder flexion (arm forward and up) | 172 / 169 (S1) | 122 to 192 | 180 (S8, S9), 138 active in S14 | Includes the shoulder blade in everyday use, see 3.1 |
| Shoulder abduction (arm sideways and up) | 170 ± 13 active (S14) | - | 180 (S8, S9) | |
| Shoulder extension (arm back) | 50 (S9), 60 (S8) | - | | |
| Shoulder adduction | 45 (S8), 50 (S9) | - | | |
| Shoulder horizontal flexion / extension | 130 / 45 (S8) | - | | |
| Shoulder internal / external rotation, arm abducted | 90 / 90 (S9) | - | | One secondary source |
| Elbow flexion | 150 / 145 (S1) | 120 to 166 | 150 (S8), 140 (S9) | Stops when forearm and upper arm muscle meet (S2) |
| Elbow beyond straight | 4.7 / 0.8 (S1) | 0 to 22 | 0 (S9) | Slight in women, near none in men |
| Forearm pronation (palm down) | 82 / 77 (S1) | 40 to 108 | 90 (S8), 80 (S9) | From thumb-up neutral, elbow at 90 (S2) |
| Forearm supination (palm up) | 91 / 85 (S1) | 19 to 131 | 90 (S8), 80 (S9) | Total roll about 160-175 [D], so the twist load on the forearm skin is large |
| Wrist flexion (palm side) | 80-90 (S8) | - | 60 (S9) | **Disagreement** |
| Wrist extension | 70 (S8) | - | 60 (S9) | |
| Wrist radial deviation (thumb side) | 20 (S8, S9) | - | | |
| Wrist ulnar deviation (little finger side) | 30-50 (S8), 30 (S9) | - | | |
| Finger MCP flexion / extension | 84-87 / 22-26 active (S3) | - | | Means, index to little; SD about 8-10 / 6-7 |
| Finger PIP flexion / extension | 92-97 / 13-16 active (S3) | - | | SD 13-17 / 8 |
| Finger DIP flexion / extension | 82-85 / 6-8 active (S3) | - | | SD 13-15 / 6-7 |
| Neck, whole, flexion | 40 ± 10 active, range 13-69 (S5) | - | 70-90 (S8), 60 (S9) | **Large disagreement.** S5 is measured with an instrument on 122 people aged 18-75 |
| Neck, whole, extension | 60 ± 10, range 33-83 (S5) | - | 55 (S8), 75 (S9) | 18-25 years: flexion 47, extension 68. 66-75 years: 35 and 51 (S5) |
| Upper neck only, flexion / extension | 9 ± 3 / 25 ± 7 (S5) | - | | The nod at the skull |
| Neck lateral bend, each side | 35 (S8), 45 (S9) | - | | |
| Neck rotation, each side | 70 (S8), 80 (S9) | - | | Most rotation at C1-C2, about as much as the rest of the neck together (S50) |
| Thoracic, one vertebra pair, flexion or extension | 3-4 in most levels; T1-T2 about 7; T7-T8 2.8 (S4) | - | | Isolated specimens at 7.5 Nm. The rib cage reduces motion a lot (S50), so these are upper bounds |
| Thoracic, one pair, lateral bend each side | 5-6 upper, about 4 lower (S4) | - | | same condition |
| Thoracic, one pair, axial rotation each side | 5-6 upper, 5 middle, 3.3 at T11-T12 (S4) | - | | same condition |
| Thoracic/trunk, standing, pooled | flexion 35, extension 14, lateral bend 30-33 per side (S6) | - | | SD as large as the mean for flexion; mixed instruments. Weak evidence |
| Lumbar flexion + extension | about 80 total, about 60 of it flexion (S7, citing Dvorak 1991) | - | flexion 75, extension 30 (S8) | Second-hand in S7 |
| Lumbar lateral bend | 35 (S8) | - | | |
| Lumbar + thoracic together | flexion 45-50, extension 25, lateral 25, rotation 30 (S9) | - | | **Disagreement** with S7 and S8 |
| Lumbar axial rotation | low compared with other regions (S50) | - | | No number read. Put trunk twist in the thorax and neck, not in the lumbar bones |

Change with age (S1, means): children 2-8 have hip flexion 141 / 131, knee flexion 153 / 148, plantar flexion 67 / 56, dorsiflexion 25 / 23. Ages 45-69: hip extension 17 / 14, knee flexion 138 / 133, dorsiflexion 12 / 12. Neck loses about 2 of flexion and 3.3 of extension per decade (S5).

Engine defaults are not anatomy: Unity gives head nod and head tilt a default range of -40 to 40 and expects the user to tune it (S35).

## 3. Couplings between joints

### 3.1 Shoulder blade and arm

- Classic rule: for every 2 degrees at the ball joint, the shoulder blade turns up 1 degree (S16, S17). Applied to 180 of elevation this gives 120 + 60; applied to 90 it gives 60 + 30 [D].
- First 30 degrees: almost all motion is in the ball joint; the blade moves little and irregularly (S16, S17). After 30 both move together (S17).
- Measured, relative to the start pose: the ratio peaks near 6:1 early and settles near 2:1; computed step by step it stays near 2:1. No age effect on the ratio (S15, about 9 people per group).
- Measured with skin sensors on 50 shoulders (S14), blade upward rotation at arm elevation 30 / 60 / 90 / 120: 2.7 / 9.6 / 18.6 / 25.2 in flexion, 3.8 / 10.7 / 18.1 / 24.0 in abduction. Posterior tilt grows from 2-3 to 10-13. Inward/outward rotation stays within about 5.
- **Disagreement.** S14 from 30 to 120 gives about 0.23-0.25 of blade per degree of arm, that is 3.0:1 to 3.4:1 [D], not 2:1. A usable range for a rig is 0.23 to 0.33 degree of blade or clavicle lift per degree of arm elevation past 30 [D].
- Consequence for rigs: with a stiff clavicle, all elevation lands on the upper arm bone and the armpit and deltoid skin gets a bend about 30 to 50 % larger than in a real body [D: 1 / (1 - 0.23) to 1 / (1 - 0.33)]. An artist example raises the arm with the clavicle bone instead of the shoulder rotation (S51).

### 3.2 Fingers

- Free finger motion, last joint from middle joint: DIP = 0.52 PIP (index), 0.75 (middle), 0.52 (ring), 0.80 (little); R² 0.95-0.98; nine men (S13).
- During object handling the link is loose (R² 0.48-0.69, mean error 9-13 degrees). The authors recommend the rule only for free motion or for grips with both joints strongly bent (S13). Do not use it for a fingertip pressed flat, where DIP can extend while PIP is bent.

### 3.3 Wrist

- The natural wrist path is oblique: from extension + radial deviation to flexion + ulnar deviation ("dart throwing"). The plane lies 28-57 degrees from the flexion-extension axis, mean 43 (S12, 24 people).

### 3.4 Leg

- Hip flexion depends on the knee: the CDC test lets the knee bend so that the hamstrings do not stop the hip (S2). A straight-leg kick must therefore have a lower limit than 130; no number for it was read.
- Dorsiflexion was measured with the knee bent at least 30 (S2). S10 describes a test that compares the ankle with the knee bent and straight, so the calf couples both. No number for the straight knee was read.
- Soft tissue contact, not bone, ends knee and elbow flexion (S2). For a thick character lower the flexion limit until the skin just touches.

### 3.5 Spine

- Distribute a bend over many joints. Per region: flexion and extension are largest at C1-C2, smallest in the thorax and grow towards the sacrum; lateral bending is spread fairly evenly; axial rotation is largest at C1-C2 and low in the lumbar part (S50).

## 4. Body proportion table

### 4.1 Lengths as a share of standing height H

After Drillis & Contini 1966 as printed in S19. The vertical chain sums to 1.000 H [D].

| Segment | Share of H |
|---|---|
| Head | 0.130 |
| Neck | 0.052 |
| Trunk (shoulder to hip line) | 0.288 |
| Upper arm | 0.186 |
| Forearm | 0.146 |
| Hand | 0.108 |
| Thigh | 0.245 |
| Lower leg | 0.246 |
| Foot height (ankle to floor) | 0.039 |
| Foot length | 0.152 |
| Foot breadth | 0.055 |
| Shoulder width | 0.259 |
| Hip width | 0.191 |

Joint heights above the floor in standing pose [D from S19]: ankle 0.039, knee 0.285, hip 0.530, shoulder 0.818, elbow 0.632, wrist 0.486, fingertip 0.378 H. So the wrist hangs a little below the hip joint and the fingertips end about 40 % of the way up the thigh.

Other values and trust

- Thigh 0.242 female, 0.245 male; foot length 0.151 / 0.152 (S20, Table 4).
- **Disagreement.** Thigh 0.254, lower leg 0.233, foot 0.117 (S21, after Kirtley). Thigh/shank ratio is 1.09 there and 1.00 in S19 [D]. The sum thigh + shank is nearly equal, 0.487 and 0.491 [D].
- The Drillis & Contini authors accept deviations up to 2 cm per segment (S22).
- **Trap.** S20 Table 5 prints a column "length relative to height" with thigh 0.422, shank 0.434 and foot 0.258 for men. As shares of height these are impossible: they add to 1.11 H [D]. They cannot be used as fractions; the text does not say what unit they are.
- Bone ratios used by riggers: upper and lower leg roughly equal so that the leg folds; forearm plus hand slightly longer than the upper arm (S49). S19 agrees: 0.245 versus 0.246, and 0.254 versus 0.186 [D].

### 4.2 Masses as a share of body mass M

One side for limbs. CM = distance of the centre of mass from the upper (proximal) end, as a share of segment length. All from S18.

| Segment | Mass, Dempster/Winter | CM | Mass, de Leva female | CM | Mass, de Leva male | CM |
|---|---|---|---|---|---|---|
| Head (Winter: head + neck) | 0.0810 | 1.000 | 0.0668 | 0.589 | 0.0694 | 0.598 |
| Trunk | 0.4970 | 0.500 | 0.4257 | 0.415 | 0.4346 | 0.449 |
| - upper trunk | thorax 0.2160 | 0.820 | 0.1545 | 0.208 | 0.1596 | 0.300 |
| - middle trunk | abdomen 0.1390 | 0.440 | 0.1465 | 0.451 | 0.1633 | 0.450 |
| - lower trunk | pelvis 0.1420 | 0.105 | 0.1247 | 0.492 | 0.1117 | 0.612 |
| Upper arm | 0.0280 | 0.436 | 0.0255 | 0.575 | 0.0271 | 0.577 |
| Forearm | 0.0160 | 0.430 | 0.0138 | 0.456 | 0.0162 | 0.457 |
| Hand | 0.0060 | 0.506 | 0.0056 | 0.747 | 0.0061 | 0.790 |
| Thigh | 0.1000 | 0.433 | 0.1478 | 0.361 | 0.1416 | 0.410 |
| Lower leg | 0.0465 | 0.433 | 0.0481 | 0.435 | 0.0433 | 0.440 |
| Foot | 0.0145 | 0.500 | 0.0129 | 0.401 | 0.0137 | 0.442 |

- Each column adds to 1.00 M (trunk + head + both sides) [D]. One whole leg is 0.161 (Dempster), 0.209 female, 0.199 male; one whole arm is 0.050, 0.045, 0.049 [D].
- **Disagreement by definition.** Dempster cuts the thigh at the greater trochanter, de Leva at the hip joint centre, so the thigh is 0.100 in one and 0.142-0.148 in the other, and the trunk differs the other way (S18). Never mix columns of the two models.
- Hand CM: Dempster measures wrist to second knuckle, de Leva wrist to third knuckle (S18).

## 5. Bones, axes, bind pose, spaces, scale

### 5.1 Conventions differ

| System | Hand | Up | Forward | Unit | Source |
|---|---|---|---|---|---|
| glTF 2.0 | right | +Y | +Z (right side is -X) | metre, radian, positive rotation counterclockwise | S31 |
| Unreal | left | +Z | +X (right is +Y) | 1 unit = 1 cm | S32, S33 |
| Unity | left | +Y | Z | 1 unit = 1 m | S33 |
| Roblox avatar | - | +Y | +Z | studs | S45 |

- A 1:1 move from metre units to centimetre units makes a character 100 times too small (S33).
- A wrong up-axis shows as a rotation of 90 degrees about X; Epic names 90 on X as the usual repair for skeletal meshes and their animations (S33).
- glTF node transform order: scale first, then rotation, then translation. Matrices must not skew or shear. Animated nodes use translation, rotation, scale only, not matrices (S31).

### 5.2 Skinning equation and bind pose

- Skin matrix per bone = current world matrix x inverse of the bone's bind matrix. Compute once per frame, not per vertex (S26). Equivalent in S23, S25.
- The bind pose is the pose in which the skeleton fits the mesh. It is often not the zero pose of the joints (S26). Never assume that zero rotations equal the bind pose.
- Store inverse bind matrices with the skin, not with the joints, so that one skeleton can drive several skins such as body and clothes (S26).
- In the bind pose every skin matrix must be the identity, so the skinned mesh must equal the source mesh [D from S26].
- glTF: joints and inverse bind matrices share one order; missing matrices mean identity; the fourth row is 0 0 0 1; all joints share a common root; the transform of the node that holds the skinned mesh must be ignored (S31). Applying it moves the character twice [D].
- Freeze mesh and joint transforms before binding (S42, S45).
- Keep hands and feet in the hierarchy; attach rigid props to a joint node, not to the skin (S31 allows a sword under a hand joint).

### 5.3 Joint axes

- Pick one axis along the bone to the child and keep it for all bones. S24 uses Z along the child bone; S48 uses X along the bone. Either works; mixing does not.
- With X along the bone, child translation is on X only and the rest rotations are zero (S48).
- The bend axis of elbow and fingers must match the real bend direction. Wrong axes are repaired in the joint orientation, never by an animated offset (S48).
- Mirrored limbs: check left and right bend directions. Mirroring can leave knees and elbows facing the wrong way; one tool needs opposite signs left and right, such as 10 and -10 (S38).
- Leave a slight bend in knee and elbow in the rest pose, or set a preferred angle. With a perfectly straight chain the IK solver cannot know the bend side and may bend it backwards (S48).
- Build the leg chain in one plane; put the knee control in front of the knee and the elbow control behind the elbow, in line with the joint (S48).

### 5.4 Quaternions

- q and -q are the same rotation. Before blending bones or keys, flip signs to the same hemisphere; wrong signs give the long way round (S23).
- Do not blend rotation and translation separately around the model origin. It gives worse results than plain linear skinning, because the pivot is then in the wrong place (S23).

### 5.5 Scale

- Dual quaternions hold rotation, translation and at most uniform scale. Non-uniform scale and shear need a first pass that rescales the rest pose, then the rigid pass (S23).
- Under scale or shear, transform normals with the inverse transpose; tangents use the matrix itself (S26). Even without scale, skinned normals are wrong where weights change quickly; the error comes from ignoring the weight gradient (S23).

## 6. Skinning methods and their artifacts

| Method | Bend | Twist | Cost / limit | Source |
|---|---|---|---|---|
| Linear blend (LBS) | good up to moderate angles; joint loses volume and collapses near 180 | candy wrapper; whole ring shrinks to a point at 180 | cheapest; linear matrices | S23, S25, S26 |
| Dual quaternion (DQS) | bulges at the joint | no candy wrapper | no non-uniform scale; sign handling | S23, S24 |
| Mix of LBS and DQS by a painted weight | compromise | even a little LBS brings the collapse back | extra weight map | S23 |
| Swing/twist split: twist by 2D angle, swing linearly | no bulge | no collapse | separate swing and twist weights work best | S23, S24 |
| Per-vertex centre of rotation | less loss than LBS, less bulge than DQS | same | same inputs as LBS, precomputed | S27 (news level) |

- Cause: an average of rotations is not a rotation. Half of 0 degrees plus half of 180 flattens the mesh onto the axis (S23).
- **Weights cannot repair it.** The wanted shape lies outside what the bones can produce, at shoulder, elbow and forearm (S23, S25).
- Size of the loss at a vertex weighted 0.5/0.5 on a bone pair with relative twist t: remaining radius = cos(t/2) [D from the formula in S23].

| Twist between two neighbouring bones | 30 | 45 | 60 | 90 | 120 | 180 |
|---|---|---|---|---|---|---|
| Radius left at mid blend [D] | 97 % | 92 % | 87 % | 71 % | 50 % | 0 % |

- Rule of thumb from a course text: smooth skinning is fine up to about 60 degrees per joint and fails badly near 180. Insert extra links so that no single bone passes the threshold; three links are often enough (S26). The table agrees: 60 degrees leaves 87 % [D].
- Collapse and bulge are already visible at 90 degrees of twist and bend, not only at extremes (S24, Figure 3).
- Differential twist beyond 360 is lost by matrices, and beyond 720 by quaternions. Do not wind a bone; use several bones (S23).
- Wide weight regions make the DQS bulge worse (S24).

## 7. Twist bones

- Where: forearm (wrist roll), upper arm and thigh (roll at the ball joint). UE5 Manny uses one untwist on the upper arm and two twist joints (S37).
- Value by position: a twist joint halfway along the bone takes 0.5 of the roll (S37). For n joints the share equals the position along the bone, 0 at the still end and 1 at the moving end [D from S37].
- Upper arm and thigh need the reverse: an "untwist" removes the roll of the bone at the shoulder or hip end, so that the skin at the socket does not wring (S37).
- Default split in Unity for the upper arm: 0.5, meaning half at the shoulder, half at the elbow; 0 puts all on the shoulder, 1 all on the elbow (S36).
- Count [D]: forearm roll from neutral to about 85 with one step across the wrist ring leaves about 74 % radius; two steps 93 %; three steps 97 %. Measure from the bind pose: if the bind pose is palm down, full supination is 160-175 of relative roll, and even three steps leave about 88 %. Bind with the thumb up, near the middle of the range.
- Spread the twist over the forearm; do not give one joint 100 % (S43).
- Decompose joint rotation as swing x twist around the bone axis; feed only the twist part to the twist bones (S24 for the split, S37 for the use). Do not copy an Euler angle.
- Joints that sit far off the centre of the limb deform badly when roll joints turn (S49).

## 8. Weight rules

General

- Weights per vertex are not negative and add to 1 (S23, S31). glTF: floats as close to 1 as possible, 8-bit weights exactly 255, 16-bit exactly 65535 before normalising; renormalise after quantising; no joint twice on one vertex (S31).
- At most four bones per vertex is the common limit (S23, S26, S31, S44, S45). In a sample of game characters about 60 % of vertices had one bone, 35 % two, 5 % three, almost none four (S26). A mesh where most vertices have four bones is a warning sign [D].
- No weight on the scene root (S44, S45). Leftover root weight shows as skin that stays behind (S42).
- Lock all bones except the pair that is painted, else tiny stray weights spread (S42). Weight one side, then mirror; centre-line vertices are not mirrored and must be set to both sides by hand (S40, S41).
- At least three edge loops at elbow, wrist, knee and hip; about one per spine joint (S42). Extra loops also at shoulder (S43). Keep polygon size even (S40).
- Volume first, small overlap second: the 3ds Max tutorial calls loss of volume the main fault and interpenetration secondary (S40).
- Smooth in 1-3 passes; more smoothing costs volume (S43).

By joint

| Joint | Rule | Source |
|---|---|---|
| Knee | Below the knee 1.0 calf, above 1.0 thigh. Across the kneecap loops go down in steps of about 0.05, changing over half way up the knee | S40 |
| Elbow | As the knee, but the forearm gets priority over the upper arm; keep the overlap short | S41, S43 |
| Ankle | Top loop 1.0 calf, next loop 0.5/0.5, then 1.0 foot | S40 |
| Heel | Belongs rigidly to the foot. Automatic smooth weights give it half to the calf and deform it badly | S24 |
| Ball of foot | Front of foot 1.0 toe bone; transition about 0.6-0.7 foot, tuned by eye | S40 |
| Hip and groin | Rear crease starts at 0.5 thigh with pelvis, lowest vertices more thigh. The other leg must have 0 | S40 |
| Shoulder | Wide overlap of clavicle and upper arm, small share for the chest | S43 |
| Armpit | Follows upper spine and ribs, not the upper arm | S41 |
| Wrist | Start 0.5/0.5, end near 0.7 forearm, 0.3 hand | S41 |
| Neck | From base up: 1.0, 0.75, 0.5, 0.25 neck, rest head | S41 |
| Belly | 0.5 pelvis, 0.5 first spine bone in the middle | S41 |

**Disagreement:** S41 keeps the underarm off the upper arm; S44 blends upper arm and upper torso at the underarm. S44 also admits that candy wrapping at the shoulder may remain in a simple rig.

Automatic weights: smoothness-only methods (bounded biharmonic) spread too far, which deforms the heel and over-extends the shoulder (S24). Always run the pose test after automatic weighting.

## 9. Corrective shapes

- Problem areas: shoulder, elbow, forearm in the source paper (S25).
- Store a corrective as an offset from the skinned result in the local bone frame, so it is zero when the limb only moves rigidly (S25).
- Drive it by pose, interpolated smoothly, with an adjustable falloff. One dimension is enough for an elbow; a shoulder needs two or more (S25).
- Usually 1 to 10 sculpted poses per vertex region (S25).
- Always store a neutral pose, so that correctives are off at rest. Do the extreme poses first, in-betweens where needed (S39).
- Choose driver type: swing, twist, or both (S39).
- Independent (not normalised) poses add up; normalised poses share a total between 0 and 1 (S39).
- Without sculpting tools an agent can add a helper bone that moves or scales with the joint angle, for example for a muscle bulge (S25, S26).

## 10. Joint placement errors

| Joint | Place | Sign of a wrong place | Source |
|---|---|---|---|
| Hip | Legs begin inside the pelvis, not below it; upper leg joint lies forward of the base of the spine | Buttock or groin collapses, leg hinges from the crotch [D] | S49 |
| Knee | In the plane of hip and ankle, slight bend in the rest pose; upper and lower leg nearly equal | Leg cannot fold, IK flips | S48, S49 |
| Ankle | Near the lower end of the shin; may sit slightly high | Barefoot ankle bone slides | S49 |
| Spine | Realistic: towards the back. Cartoon: near the centre. Start: half way between | Belly or back swells in a bend [D] | S49 |
| Clavicle | Near the body centre line, towards the front | Shoulder lifts without the collarbone | S49 |
| Shoulder | Middle of the joint region, slightly higher and slightly outside the point where the arm meets the torso | Pinched deltoid, torn armpit [D] | S49 |
| Elbow | Towards the back of the arm, near the surface | Tip of the elbow vanishes in a bend [D] | S49 |
| Thumb | Turned about 45 from the fingers | Thumb closes sideways [D] | S49 |
| Fingers | High and forward in the finger; at least one palm bone on the little finger side for cupping | Knuckles sink [D] | S49 |

- Move the shoulder over its range before weighting everything: the elbow must reach overhead and the hands must meet behind the back (S49).
- Skin a test version early with temporary joints (S49).

## 11. Retargeting between proportions

- Copying joint angles keeps angles, not positions. On a figure of 60 % size the feet skate and float, and hands miss objects (S28).
- Root translation is a length and must be scaled. Angles need no scaling (S28). Scale by the ratio of leg lengths (S29).
- Scale around the right point: floor for height. Scaling around the world origin moves the character away from the object it should touch; shift the whole motion back by the average contact error, smoothed (S28).
- Heel height: read it from the rest pose of each character and add it to the ground height; do not assume the heel joint is at 0 (S29).
- IK per frame alone restores contacts but adds snaps, because one frame does not know that the foot lands in the next. Smoothing the result breaks the contacts again. Change offsets slowly: keys every 2, 4 or 8 frames at 30 Hz in the examples (S28). Too sparse keys (8) overshoot (S28).
- Do not force the original footprints on a shorter character: the strides become unnaturally long. Let the footprints move and accept a shorter travelled distance (S28).
- Contact partners must be adapted together, otherwise the smaller dancer is lifted by the hand (S28).
- Copying angles gives the lowest joint error, yet looks wrong, because proportion changes the meaning: folded arms become something like clapping (S30). Numeric joint error is no proof of quality.
- Body width counts: most penetration is arm against torso (S30). Skeleton-only methods cannot see it (S29).
- Numbers on the Mixamo test set: limb vertices inside the body 9.02 % in the library motion itself, 9.23 % with copied angles, 5.94 % with the balanced method; removing penetration without regard for contact gives 4.68 %, but contact distance grows from 3.57 to 5.31 cm (S30). So stock motions already contain about 9 % penetration on characters.
- Pushing all overlap to zero makes motion stiff and breaks wanted contacts. Overlap near armpit and crotch is not objectionable to viewers; weight penalties by surface distance between the parts (S29).
- Viewers preferred contact-aware results in 80 % of 340 comparisons (S29).
- Match the rest poses first: A-pose versus T-pose differences go straight into every frame (S34). Map limbs as chains, so that bone counts may differ, and define the pelvis explicitly (S34).
- Rotation-only animation is the safe default. Unity applies bone translation on humanoids only when it is switched on, and only for chest, upper chest, neck, upper legs and shoulders (S35).

## 12. Clothes and body

- Use the same skeleton for body and clothes, and copy the skin weights from the body to the garment; poke-through is repaired first by weight transfer (S47).
- Order the layers from inside to outside and resolve each against the layer below (S47).
- Cage method: each garment has an inner surface that wraps the body and an outer surface on which the next layer sits (S46). Bodies need only the outer one (S45).
- Smooth skinning does not prevent self-intersection, not even the elastic variant (S24).
- Shared cause [D from S23]: skin and cloth at the same place, but with different weights, move to different places. A garment vertex must have the weights of the nearest body point, not weights computed from its own distance to the bones.

## 13. Checks that catch the errors

Thresholds marked [D] are proposals computed from the facts above, not values from a source.

| Error | Automatic check | Basis |
|---|---|---|
| Wrong bind matrices or double transform | Skin the mesh in the bind pose; the largest vertex offset must be about 0 | S26, S31 |
| Wrong unit or axis | Height in metres between plausible bounds; head above pelvis on the up axis; toes in front of heels on the forward axis; factor 100 or rotation 90 are the typical faults | S31, S33 |
| Mirrored or left-handed bones | Determinant of every bone's rotation part = +1; flex both knees by +30: both feet must go backwards [D] | S38 |
| Weights | Sum 1, none negative, at most 4 bones, none on the root, none of the other leg | S31, S40, S44, S45 |
| Joint limits | Every frame, every joint: decompose into swing and twist, compare with section 2. Fail outside the extremes, warn outside the mean | S1, S2, S24 |
| Knee or elbow the wrong way | Signed angle in the bend plane; knee below -2 or elbow below -5 is suspect in adults [D] | S1 |
| Stiff shoulder | At arm elevation above 60, clavicle + scapula share of elevation must be at least about 0.15-0.33 [D] | S14, S16 |
| Candy wrapper | Relative twist between neighbouring bones that share vertices: warn above 45-60. Or ring perimeter in pose / in rest below 0.87 [D] | S23, S26 |
| Volume loss or bulge | Area of the cross-section at each joint in a 90 bend against rest; look at 90, not only at the extreme | S24, S43 |
| Weight painting | Fixed pose set: each hinge at 90, arm sideways and overhead, hands behind the back, wrist fully rolled, deep squat, leg raised, head turned; then back to rest with zero drift | S42, S43, S49 |
| Placement | In the pose set, look at the elbow tip, heel and kneecap; they must stay rigid on their bone | S24, S49 |
| Proportions | Compare all shares with section 4.1; the standing fingertip must be near 0.38 H and the hip near 0.53 H, tolerance about 2 cm per segment | S19, S22 |
| Straight chain | Rest angle of knee and elbow must not be exactly 0, or a preferred bend must be set | S48 |
| Foot contact | Toe: height up to 3 cm and movement up to 1 cm per frame, heel: movement up to 1 cm per frame, at 180 cm body height; fill gaps by majority over 5 frames | S29 |
| Retargeting | Root path / leg length equal in source and target; foot speed 0 during contact; hands within the contact tolerance | S28, S29 |
| Retargeting jerk | Compare high-frequency content before and after; new spikes at foot strikes mean per-frame IK | S28 |
| Penetration | Share of limb vertices inside the body per frame; ignore pairs that are close along the surface. About 9 % is the level of unrepaired stock motion | S29, S30 |
| Wanted contact lost | Distance hand vertices to body surface when the source touches; S29 detects touch below 0.2 cm (shortest character 138 cm) or at similar velocity (cosine above 0.9) | S29 |
| Clothes | Count body vertices outside the garment surface in the pose set; compare weights of garment vertex and nearest body point [D] | S46, S47 |
| Quaternion flip | Dot product of consecutive keys, and of bones to be blended, must be at least 0 | S23 |

## 14. Where sources disagree, short list

1. Neck flexion: 40 measured (S5), 60 (S9), 70-90 (S8).
2. Hip extension: 17-18 with fixed pelvis (S1) versus 30 (S8, S9).
3. Ankle: S9 reverses plantar and dorsal; S8 and S10 oppose each other on inversion and eversion.
4. Wrist flexion: 60 (S9) versus 80-90 (S8).
5. Shoulder rhythm: 2:1 (S15, S16, S17) versus 3.0-3.4:1 from S14 [D].
6. Trunk flexion: 45-50 for lumbar and thoracic together (S9) versus 60-75 for the lumbar part alone (S7, S8).
7. Thigh and trunk mass: Dempster versus de Leva, due to different cut planes (S18).
8. Thigh versus shank length: equal (S19) versus 1.09 (S21).
9. Underarm weights: ribs only (S41) versus blend with the upper arm (S44).

## 15. Not found, or not readable

- Clavicle angles (elevation, retraction, axial roll) during arm raising. The bone-pin study (Ludewig 2009, PMC2657311) exists, but the full-text service returned an error each time; only a search snippet was seen, so nothing was used.
- Lumbar range per vertebra and lumbar axial rotation in degrees. PMC2899583 and PMC2223353 were not served. Per-level numbers of S50 are in a spreadsheet supplement.
- Range of the small toes, thumb joints, finger spread.
- Lower limits for the hip with a straight knee and for the ankle with a straight knee.
- Pose-dependent joint limits in numbers (Akhter & Black 2015: publisher site refused the fetch).
- Straight-measured arm span. The table in S19 gives 2 x 0.440 + 0.259 = 1.139 H [D] for arms plus shoulder width; no source on arm span was read, so do not place shoulder joints at the full shoulder width without a check.
- Proportions of children and stylised characters in heads.
- The original de Leva, Drillis & Contini and Winter publications; values here come from secondary tables (S18, S19).
- The Le & Hodgins paper (file too large) and the 2002 SIGGRAPH character setup course (too large).
- Blender manual, Physiopedia, Pluralsight, Second Life forum, Autodesk Learn, DVA table: the sites refused automated reading. Not used.
- Unreal retarget operation page: empty when fetched. So no facts on stride warping or speed planting.
- Measured thresholds at which viewers notice volume loss, penetration or a wrong proportion. None read; thresholds in section 13 marked [D] need a visual test.
- A sourced number of twist joints per limb for a given quality; the counts in section 7 are computed.
- A sourced rule for minimum distance between cloth and skin.
