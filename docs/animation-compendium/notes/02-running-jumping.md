# 02. Measured human running, sprinting, jumping, landing and falling

How this was read:
- "WebFetch" means that a small model read the page text (up to the first 100,000 characters) and returned the numbers. I did not see the raw page. Copy a number into a hard rule only after a second look if it is marked with (?).
- "PDF text" means that I read the converted text of the PDF myself.
- "By eye" means a value read from a printed curve, good to about 1 to 2 degrees or 1 cm.
- "Computed" means arithmetic of mine on a sourced formula or on free fall with g = 9.81 m/s². It is not a measurement.

## 1. Sources

| Id | Title | Authors, year | URL | Read |
|---|---|---|---|---|
| R1 | A public dataset of running biomechanics and the effects of running speed on lower extremity kinematics and kinetics | Fukuchi, Fukuchi, Duarte, 2017, PeerJ | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5426356/fullTextXML | part (first 100k of 134k characters, tables included), WebFetch |
| R2 | Differences in running kinematics and stride-to-stride variability between self-paced treadmill and overground running on two surfaces | Kettner, Zengerle, Stein, 2026, J Biomech | https://publikationen.bibliothek.kit.edu/1000196054/186823332 | part (methods, results, figure 1), PDF text |
| R3 | Using statistical parametric mapping to assess the association of duty factor and step frequency on running kinetic | Patoz, Lussiana, Breine et al., 2022, Front Physiol | https://www.frontiersin.org/journals/physiology/articles/10.3389/fphys.2022.1044363/full | part (100k of 123k), WebFetch |
| R4 | Kinematic alterations after two high-intensity intermittent training protocols in endurance runners | García-Pinillos, Molina-Molina, Párraga-Montilla et al., 2019, J Sport Health Sci | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6742619/fullTextXML | nearly full (100k of 105k), WebFetch |
| R5 | 'Whip from the hip': thigh angular motion, ground contact mechanics, and running speed | Clark, Meng, Stearne, 2020, Biol Open | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7595692/fullTextXML | part (100k of 152k; tables are images, formulas are text), WebFetch |
| R6 | Sprint mechanical differences at maximal running speed: effects of performance level | Paradisis, Bissas, Pappas et al., 2019, J Sports Sci (accepted copy) | https://eprints.glos.ac.uk/7917/1/7917%20Bissas%20%282019%29%20Sprint%20mechanical%20differences%20at%20maximal%20running%20speed.pdf | part (methods and all tables), PDF text |
| R7 | Relationship between anthropometric and kinematic measures to practice velocity in elite American 100 m sprinters | Murphy, Clark, Murray et al., 2021, J Clin Transl Res | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8580521/fullTextXML | WebFetch, no cut reported |
| R8 | Angular kinematics during top speed sprinting in male intercollegiate track and field and team sport athletes | Clark, Meng, Walts et al., 2025, Front Sports Act Living | https://www.frontiersin.org/articles/10.3389/fspor.2025.1535798/full | WebFetch, no cut reported; the figure with the angle definitions was not visible |
| R9 | Kinematics of transition during human accelerated sprinting | Nagahara, Matsubayashi, Matsuo et al., 2014, Biol Open | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4133722/fullTextXML | part (100k of 112k; curves per step are images), WebFetch |
| R10 | World-class male sprinters and high hurdlers have similar start and initial acceleration techniques | Bezodis, Brazil, von Lieres und Wilkau et al., 2019, Front Sports Act Living | https://www.frontiersin.org/articles/10.3389/fspor.2019.00023/full (also PMC7739645) | part (100k of 125k), WebFetch, read in both copies |
| R11 | Resisted sled sprint kinematics: the acute effect of load and sporting population | Osterwald, Kelly, Comyns et al., 2021, Sports | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8538495/fullTextXML | part (100k of 168k), WebFetch, trunk rows checked twice |
| R12 | Running technique is an important component of running economy and performance | Folland, Allen, Black et al., 2017, Med Sci Sports Exerc | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5473370/fullTextXML | part (100k of 117k; the table of means is an image), WebFetch |
| R13 | A data-based parametric biomechanical running model driven by pose estimation (master's thesis) | Hansen, Kristiansen, 2022, Aalborg University | https://projekter.aau.dk/projekter/files/473324616/Speciale_DONE.pdf | part (methods, results, figures 3 and 4), PDF text, curves by eye |
| R14 | Changes in key biomechanical parameters according to the expertise level in runners at different running speeds | Fadillioglu, Möhler, Reuter, Stein, 2022, Bioengineering | https://publikationen.bibliothek.kit.edu/1000152096/149542860 | part (methods, results, first part of discussion), PDF text |
| R15 | Vertical and leg stiffness modeling during running: effect of speed and incline | Meyer, Falbriard, Aminian et al., 2023, Int J Sports Med | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10368467/fullTextXML | WebFetch, no cut reported; displacement values are only in figures |
| R16 | Overground gait transitions are not sharp but involve gradually changing walk-run mixtures even over long distances | Baker, Long, Srinivasan, 2025, arXiv 2501.00720v3 | https://arxiv.org/html/2501.00720v3 | WebFetch, no cut reported |
| R17 | Spontaneous overground walk-to-run transitions are prepared during the last walking stride (congress abstract) | De Smet, Segers, De Clercq, 2009, ISB | https://media.isbweb.org/images/conf/2009/data/pdf/505.pdf | full (one page), PDF text |
| R18 | Ankle plantar flexor force production is an important determinant of the preferred walk-to-run transition speed | Neptune, Sasaki, 2005, J Exp Biol | https://sites.utexas.edu/neptune/wp-content/uploads/sites/6031/2020/07/jeb2085.pdf | part (summary, protocol, first results), PDF text |
| R19 | Biomechanical and neuromuscular performance requirements of horizontal deceleration: a review | Harper, McBurnie, Dos'Santos et al., 2022, Sports Med | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9474351/fullTextXML | full in three parts, WebFetch. A review: it reports other people's measurements |
| R20 | Biomechanical determinants of performance and injury risk during cutting: a performance-injury conflict? | Dos'Santos, Thomas, McBurnie et al., 2021, Sports Med | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8363537/fullTextXML | part (100k of 249k, table 1 included), WebFetch |
| R21 | Effect of countermovement depth on the neuromechanics of a vertical jump | McHugh, Alexander Cohen, Orishimo et al., 2024, Transl Sports Med | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11208864/fullTextXML | WebFetch, no cut reported |
| R22 | Larger countermovement increases the jump height of countermovement jump | Sánchez-Sixto, Harrison, Floría, 2018, Sports | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6316300/fullTextXML | WebFetch, no cut reported |
| R23 | Different movement strategies in the countermovement jump amongst a large cohort of NBA players | Rauch, Leidersdorf, Reeves et al., 2020, IJERPH | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7504515/fullTextXML | WebFetch, no cut reported |
| R24 | Predicting time to take-off in a countermovement jump for maximal quickness from upright and squat starting positions | Amasay, Suprak, 2022, J Hum Kinet | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9679178/fullTextXML | WebFetch, no cut reported |
| R25 | Effect of an arm swing on countermovement vertical jump performance in elite volleyball players | Vaverka, Jandačka, Zahradník et al., 2016, J Hum Kinet | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5260575/fullTextXML | WebFetch, no cut reported |
| R26 | An arm swing enhances the proximal-to-distal delay in joint extension during a countermovement jump | Cefai, Shaw, Cushion, Cleather, 2024, Sci Rep | https://repository.essex.ac.uk/39117/1/An%20arm%20swing%20enhances%20the%20proximal%20to%20distal%20delay%20in%20joint%20extension%20during%20a%20countermovement%20jump.pdf | part (methods, timing results), PDF text |
| R27 | Prelanding knee kinematics and landing kinetics during single-leg and double-leg landings in male and female recreational athletes | Li, Song, Jenkins, Dai, 2023, J Appl Biomech | https://par.nsf.gov/servlets/purl/10498700 | part (abstract, methods, table 1), PDF text |
| R28 | Landing kinematics and kinetics at the knee during different landing tasks | Heebner, Rafferty, Wohleber et al., 2017, J Athl Train (proof copy) | https://chs.uky.edu/sites/default/files/2023-12/1062-6050-52.11.25.pdf | part (abstract, methods, first half of the table), PDF text |
| R29 | The analysis of knee joint loading during drop landing from different heights and under different instruction sets in healthy males | Verniba, Vescovi, Hood et al., 2017, Sports Med Open | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5243232/fullTextXML | nearly full, WebFetch |
| R30 | Contribution of lower extremity joints on energy absorption during soft landing | Tamura, Akasaka, Otsudo et al., 2021, IJERPH | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8151821/fullTextXML | nearly full, WebFetch |
| R31 | Dynamic knee valgus alignment influences impact attenuation in the lower extremity during the deceleration phase of a single-leg landing | Tamura, Akasaka, Otsudo et al., 2017, PLoS One | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5478135/fullTextXML | WebFetch, no cut reported |
| R32 | Effects of tripping conditions and repetitions on reactive balance control during walking and carrying tasks | Li, Van Valkenburg, Geske, Borrman, Dai, 2026, Ergonomics | https://stacks.cdc.gov/view/cdc/259479/cdc_259479_DS1.pdf | part (abstract, methods, results), PDF text |
| R33 | An initial passive phase that limits the time to recover and emphasizes the role of proprioceptive information | Le Goic, Wang, Vidal et al., 2018, Front Neurol | https://www.frontiersin.org/articles/10.3389/fneur.2018.00986/full | part (100k of 160k), WebFetch |
| R34 | Biomechanical determinants of injuries from low-level falls (conference review) | Brault, Gardiner, Chimich, Siegmund, 2004, AAFS | https://www.aafs.org/sites/default/files/media/documents/AAFS-2004-C11.pdf | part (first half), PDF text. A review |
| R35 | The biomechanics of healthy older adults rising from the floor independently | Burton, Hill, Davey et al., 2023, IJERPH | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9958992/fullTextXML | WebFetch, no cut reported |
| R36 | Impact of elbow stiffness on running economy in trained athletes | Wilk, Besson, Stockton et al., 2025, Shoulder Elbow | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11656458/fullTextXML | WebFetch, no cut reported |
| R37 | Trunk and shank orientation of elite and sub-elite sprinters in early acceleration (my description, the title was not noted) | Donaldson, Bayne, Bezodis, 2020, ISBS Proceedings 38(1), 188 | https://commons.nmu.edu/isbs/vol38/iss1/188 | abstract only |
| R38 | Relationship between explosive strength capacity of the knee muscles and deceleration performance in female professional soccer players | Zhang, Léam, Fouré et al., 2021, Front Physiol | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8542697/fullTextXML | part (100k of 109k), WebFetch, one statement used |

## 2. Steady running: timing

Terms: a step is one foot contact to the next contact of the other foot. A stride is two steps. Duty factor is the contact time of one foot divided by the stride time. Below 0.5 there is a flight phase.

### 2.1 Measured values by speed

| Speed (m/s) | Contact (ms) | Flight (ms) | Duty factor | Cadence (steps/min) | Step length (m) | Who | Source |
|---|---|---|---|---|---|---|---|
| 2.5 | not given | not given | not given | 162 (80.8 ± 4.6 strides/min) | 0.93 (stride 1.86 ± 0.11) | 28 regular runners, treadmill | R1 |
| 2.5 (9 km/h) | 279 ± 24 | 92 ± 24 | 0.377 ± 0.031 | not given | not given | 115 recreational runners, treadmill | R3 |
| 2.61 | 280 ± 30 | not given | 0.370 ± 0.042 | 161 (80.4 strides/min) | not given | 21 active young adults, treadmill | R2 |
| 2.64 | 300 ± 30 | not given | 0.393 ± 0.026 | 159 (79.3 strides/min) | not given | same people, hard floor | R2 |
| 3.06 (11 km/h) | 250 ± 19 | 111 ± 20 | 0.347 ± 0.025 | not given | not given | as above | R3 |
| 3.5 | not given | not given | not given | 171 (85.7 ± 5.3 strides/min) | 1.23 (stride 2.46 ± 0.15) | as above | R1 |
| 3.61 (13 km/h) | 228 ± 17 | 122 ± 18 | 0.326 ± 0.022 | not given | not given | as above | R3 |
| 4.5 | not given | not given | not given | 183 (91.7 ± 6.7 strides/min) | 1.48 (stride 2.96 ± 0.20) | as above | R1 |
| 5.1 (18.4 km/h) | 190 ± 20 | 150 ± 10 | not given | not given | 1.55 ± 0.15 | 18 endurance runners, track | R4 |
| 5.8 (20.8 km/h) | 170 ± 20 | 130 ± 10 | not given | not given | 1.61 ± 0.17 | same | R4 |
| 7.67 ± 0.27 | 134 ± 12 | 127 ± 10 | not given | 230 (3.83 ± 0.18 per s) | 2.00 ± 0.10 | 13 slower sprinters | R6 |
| 8.44 ± 0.22 | 124 ± 11 | 118 ± 12 | not given | 248 (4.14 ± 0.28 per s) | 2.04 ± 0.12 | 21 medium sprinters | R6 |
| 9.37 ± 0.41 | 107 ± 8 | 124 ± 11 | not given | 260 (4.34 ± 0.29 per s) | 2.17 ± 0.15 | 16 fast sprinters | R6 |
| 9.58 ± 0.27 | 95 ± 5 | 123 ± 7 | not given | 277 (4.62 ± 0.19 per s) | 2.08 ± 0.11 | 19 elite women | R7 |
| 10.59 ± 0.44 | 90 ± 6 | 124 ± 10 | not given | 283 (4.71 ± 0.17 per s) | 2.25 ± 0.11 | 19 elite men | R7 |

Cadence per minute and step length from R1 and R2 are the published stride values multiplied or divided by 2.

### 2.2 Formulas from 3.1 to 10.0 m/s (R5, 40 adults, 154 trials, v in m/s)

- Contact time in seconds: 0.78 · v^(−0.89)
- Step rate per second: 0.31 · v + 1.58
- Step length in metres: 0.72 · v^0.49
- Distance the body travels during one contact: about 0.97 m, nearly the same at all speeds.
- Thigh swing from most backward to most forward, in radians: 0.51 · v^0.56
- Thigh swing during contact, in radians: −0.01 · v² + 0.20 · v + 0.22, mean 0.97 rad (56 degrees).
- Thigh angles are measured from vertical, not from the trunk. At medium and high speed the thigh is about 0.5 rad (29 degrees) forward at foot strike and about 0.5 rad backward at toe-off.

Computed from these formulas:

| v (m/s) | Step rate (per s) | Step length (m) | Contact (ms) | Flight (ms) | Duty factor | Whole thigh swing (deg) |
|---|---|---|---|---|---|---|
| 3 | 2.51 | 1.2 | 293 | 105 | 0.37 | 54 |
| 4 | 2.82 | 1.4 | 227 | 127 | 0.32 | 64 |
| 5 | 3.13 | 1.6 | 186 | 133 | 0.29 | 72 |
| 6 | 3.44 | 1.7 | 158 | 132 | 0.27 | 80 |
| 7 | 3.75 | 1.9 | 138 | 129 | 0.26 | 87 |
| 8 | 4.06 | 2.0 | 123 | 124 | 0.25 | 94 |
| 9 | 4.37 | 2.1 | 110 | 118 | 0.24 | 100 |
| 10 | 4.68 | 2.2 | 100 | 113 | 0.23 | 106 |

Reading of the pattern:
- Contact time falls by two thirds from 3 to 10 m/s. Flight time hardly changes: 105 to 133 ms in the computed row, 92 to 150 ms in the measured rows.
- Going faster from 2.5 to 4.5 m/s: stride length grows by 59 percent, cadence by 14 percent (computed from R1).
- Among sprinters at top speed, faster ones have shorter contact, higher step rate and longer steps, and the same flight time (R6).
- Do not use the flight time formula of R5 for top speed. It is printed as −0.03 · v + 0.14, which gives a negative time. It was not significant either.

### 2.3 Surface and variation

- Overground compared with treadmill at the same 2.6 m/s: cadence lower by under 2 strides/min, contact longer by under 22 ms, hip and knee flexion up to 10 degrees more in parts of the stride (R2).
- Natural variation from stride to stride (coefficient of variation) on a hard floor at 2.64 m/s: cadence 1.7 percent, contact time 3.9 percent, duty factor 3.1 percent, hip range 11.5 percent, knee range 11.2 percent, ankle range 11.3 percent. On a treadmill: cadence 1.4 percent, contact time 3.1 percent, hip, knee and ankle range 5 to 6 percent (R2).
- Stride width: 0.10 m at 2.5 m/s, 0.09 m at 3.5 m/s, 0.08 m at 4.5 m/s, each ± 0.02, no significant trend (R1).
- First contact of the foot at 2.5 / 3.5 / 4.5 m/s: heel 68 / 68 / 61 percent of runners, middle of the foot 14 / 18 / 21, front of the foot 18 / 14 / 18 (R1).

## 3. Steady running: joint angles

### 3.1 Whole stride at 2.64 m/s, hard floor (R2, figure 1, by eye)

Zero percent is foot strike. Toe-off is at about 39 percent. Positive is forward trunk lean, hip flexion, knee flexion, ankle dorsiflexion.

| Moment (percent of stride) | Trunk lean | Hip | Knee | Ankle |
|---|---|---|---|---|
| Foot strike (0) | 14.5 | 29 | 9 | 12 |
| Middle of stance (about 18 to 22) | 17.5, the maximum | 27 to 30, falling | 39, the stance maximum (at 18) | 30, the maximum (at 22) |
| Toe-off (about 39) | 14.5 | −6 | 15, the lowest since stance | −5, moving fast |
| 45 to 47 | 14, the minimum | −9, the most extended | 25, rising | −11, the most pointed |
| Peak swing | 16.8 (at 70) | 47 (at 82) | 92 (at 71) | rises slowly from −11 to 11 until 100 |
| End of swing (100) | 14 | 28.5 | 8 | 11.5 |

- The hip has a small second bump just after foot strike: it goes from 29 to about 33.5 at 12 percent before it extends.
- The trunk nods twice per stride, about 3 to 4 degrees peak to peak, most forward in the middle of each stance.
- The most extended hip and the most pointed ankle come after toe-off, not at it.
- Range during stance: hip 39.7 ± 5.3, knee 32.5 ± 4.7, ankle 35.5 ± 7.8 degrees. Shank at foot strike 14.8 ± 5.9 degrees from its reference (R2, table, hard floor).
- The spread between people is about ± 4 degrees for the trunk and about ± 6 to 10 degrees for the others (by eye).

### 3.2 Peaks by speed (R1, 28 runners, treadmill, degrees)

| Peak | 2.5 m/s | 3.5 m/s | 4.5 m/s |
|---|---|---|---|
| Hip flexion | 43.8 ± 6.1 | 52.8 ± 5.8 | 60.5 ± 6.1 |
| Hip extension | −3.6 ± 4.9 | −8.0 ± 4.6 | −11.8 ± 4.8 |
| Knee flexion (swing) | 93.5 ± 10.4 | 108.7 ± 10.7 | 119.1 ± 10.4 |
| Ankle dorsiflexion | 26.4 ± 2.9 | 26.5 ± 2.5 | 26.8 ± 2.5 |
| Ankle plantar flexion | −16.6 ± 5.5 | −20.5 ± 4.7 | −23.2 ± 4.7 |

Rule of thumb from the table: per 1 m/s, peak hip flexion grows by about 8 degrees, peak swing knee flexion by about 13, hip extension by about 4. Peak dorsiflexion in stance does not change with speed.

### 3.3 Fast running at 5.1 and 5.8 m/s (R4, 18 endurance runners, 2D video, first run of each session)

Convention: angle inside the joint. 180 is straight for hip (trunk to thigh) and knee. The ankle has no stated zero.

| | Foot strike, 5.1 | Mid stance, 5.1 | Toe-off, 5.1 | Foot strike, 5.8 | Mid stance, 5.8 | Toe-off, 5.8 |
|---|---|---|---|---|---|---|
| Hip | 150.5 ± 6.0 | 155.8 ± 4.5 | 161.2 ± 6.7 (?) | 146.4 ± 4.5 | 155.4 ± 5.0 | 193.1 ± 10.1 |
| Knee | 160.8 ± 6.0 | 140.8 ± 5.6 | 163.7 ± 6.2 | 163.0 ± 5.1 | 146.3 ± 5.5 | 161.9 ± 5.2 |
| Ankle | 117.5 ± 6.3 | 101.8 ± 5.1 | 136.5 ± 6.4 | 126.2 ± 8.2 | 110.7 ± 6.7 | 139.2 ± 6.0 |

- As flexion from straight, the knee goes 19 to 39 to 16 degrees at 5.1 m/s and 17 to 34 to 18 degrees at 5.8 m/s. The knee is never straight at foot strike or toe-off.
- (?) The hip at toe-off differs by 32 degrees between two speeds that are close together. The value of 193 agrees with the sprint data of R6. Do not trust 161.

### 3.4 Top speed sprint (R6, 50 sprinters, 2D video at 250 Hz)

Convention: knee and hip are the angles inside the joint, 180 is straight. Shank and trunk are measured against the ground.

| | Foot strike | Toe-off |
|---|---|---|
| Knee | 145 to 147 ± 7 (33 to 35 of flexion) | 161 to 162 ± 7 (18 to 19 of flexion) |
| Hip | 133 to 135 ± 6 (about 46 of flexion) | 202 to 204 ± 8 (about 23 past straight) |
| Shank to ground | 91 to 92 ± 4 (vertical) | 41 to 42 ± 3 |
| Trunk to ground | 79 to 81 ± 5 (about 10 of forward lean) | 83 to 84 ± 4 (about 6.5 of forward lean) |
| Contact point to center of mass, along the ground | 29 to 31 cm in front | 59 cm behind |

- None of these angles differed between slow (7.7 m/s) and fast (9.4 m/s) sprinters. Speed came from shorter contact and a higher step rate.
- The spread printed for the distances (± 40 to 56 cm) cannot be right. It is probably in millimetres.
- Braking part of contact 51 to 56 ms, push part 56 to 79 ms. The push part shrinks with speed, the braking part does not.

### 3.5 Thigh at top speed, measured from vertical

- Elite men at 10.6 m/s: thigh 30 ± 3 degrees forward at foot strike, 24 ± 4 backward at toe-off, 25 ± 5 at the most backward, 76 ± 5 at the most forward, whole range 102 ± 6 (R7, converted by subtracting 180). Time from the most forward thigh to foot strike: 0.11 ± 0.01 s.
- Elite women at 9.6 m/s: 33 forward, 25 backward, 28 most backward, 73 most forward, range 102 (R7, converted).
- College men, track, 10.0 m/s: 28 ± 7 most backward, 76 ± 6 most forward. Team sport men, 8.2 to 9.3 m/s: 34 to 35 most backward, 63 to 65 most forward. Whole range 98 to 105 (R8).
- Faster and better trained sprinters move the same thigh range further to the front. At foot strike of the other leg the swing thigh is already 15 degrees in front of vertical (fast track) but 7 to 11 degrees behind it in team sport athletes (R8).
- The leg sweeps 56 degrees (track) to 61 degrees (team sport) from foot strike to toe-off (R8). The line from center of mass to foot at foot strike is 13 to 18 degrees (R8).
- Swing knee angle at foot strike of the other leg: 49 to 68 degrees, smaller in faster groups. The definition of the angle is only in a figure that I could not see (R8).
- The foot moves backward against the body at 8.2 m/s and down at 2.2 m/s when it touches the ground at 10.6 m/s (R7). A foot that comes down without moving backward is wrong.

### 3.6 Leg angle at slow speeds (R3)

Line of the leg against the vertical at 2.5 / 3.06 / 3.61 m/s: 8.1 / 9.2 / 10.2 degrees in front at foot strike and 13.4 / 15.0 / 16.5 degrees behind at toe-off. The source calls the reference the front-to-back axis; the small size of the angles fits only the vertical (my reading). The leg shortens by 6.4 to 6.5 cm in stance at all three speeds and lengthens by 10.0 to 10.7 cm until toe-off.

## 4. Vertical motion of the center of mass in running

- 18 men on a treadmill at 7 to 15.5 km/h, pooled mean curve: lowest about 1.00 m at 13 percent and 63 percent of the stride, highest about 1.09 m at 38 percent and 88 percent. Zero percent is foot strike of the right foot. Peak to peak about 9 cm. The curve is close to a plain sine with two waves per stride (R13, by eye).
- R13 took foot strike from the peak acceleration of the heel marker, so these phases may be off by a few percent.
- At foot strike the center of mass is about in the middle, about 1.05 m, and going down (R13, by eye).
- Highest minus lowest per stride: experts 9.1 cm at 10 km/h and 9.5 cm at 15 km/h. Novices 8.2 cm and 8.1 cm. Neither speed nor skill made a significant difference (R14, 13 experts, 12 novices).
- Disagreement: R15 found that the vertical displacement gets smaller with speed from 8 to 14 km/h. R14 found no change between 10 and 15 km/h.
- R12 found that some runners bounce more than twice as much as others at the same speed.
- Phase check: with toe-off near 39 percent at 2.64 m/s (R2), the high point near 38 percent lies close to toe-off for slow runners, and in the flight for faster ones who leave the ground earlier. The two studies measured different people, so this is only a hint. The low point is before the middle of the contact, not after it.
- In sprinting the downward part of contact is shorter than the upward part: 55 against 79 ms at 7.7 m/s, 51 against 56 ms at 9.4 m/s (R6).

## 5. Trunk lean

| Condition | Lean from vertical (degrees) | Source |
|---|---|---|
| 2.61 m/s, treadmill | 12 to 15 over the stride | R2, by eye |
| 2.64 m/s, hard floor | 14 to 17.5 over the stride | R2, by eye |
| Top speed, 7.7 to 9.4 m/s | 10 at foot strike, 6 to 7 at toe-off | R6 |
| Top speed zone, 25 to 30 m of a sprint | 10.6 ± 4.9 at foot strike, 9.9 ± 5.5 at toe-off | R11 |
| Step 1 of a sprint | 48.2 ± 19.3 at foot strike, 45.7 ± 19.4 at toe-off | R11 |
| Step 2 of a sprint | 34.3 ± 7.2 at foot strike, 33.0 ± 5.9 at toe-off | R11 |
| Upper trunk at step 25 of a 60 m sprint | 14 (75.7 ± 5.6 from the ground), its most upright | R9 |
| Lower trunk at step 24 | 5 (84.7 ± 7.4 from the ground) | R9 |

- R11 does not say that its trunk angle is from vertical. The values fit only that reading.
- Lean follows acceleration, not speed. It is large in the first steps and small at top speed (R9, R11).
- Pulling a sled at top speed with 30 percent velocity loss brings the lean back to 23 to 24 degrees (R11). Pushing against a load means leaning.
- During one contact the trunk hardly turns: 1 to 6 degrees in the first and third contact of world class sprinters (R10).
- Steady lean between runners of the same speed varies by about 20 degrees (R12). It is a good number for giving characters their own style.
- Elite sprinters hold the trunk more upright in steps 1 to 4 than sub-elite ones (R37, abstract).
- Disagreement: R2 gives 14 to 17 degrees for slow running and R6 gives 6 to 10 for sprinting. R2 used body sensors on the upper and lower spine, R6 a line from hip to shoulder in video. Part of the difference is the method.

## 6. Arms in running

- Elbow flexion, marker data, 18 men at 7 to 15.5 km/h, mean curve by eye (R13): right elbow 96 degrees at right foot strike, highest 117 at 35 percent, lowest 91 at 66 percent. Left elbow 114 at right foot strike, lowest 98 at 15 percent, highest 123 at 87 percent. So the elbow stays between about 90 and 125 degrees, opens and closes by about 25 degrees once per stride, and the two arms are half a stride apart. The zero is not stated; I take zero as straight.
- The spread between people is about ± 15 degrees (R13, by eye).
- Elbow range over a stride at 16 km/h: 38.8 ± 12.6 degrees, 16 trained men (Tartaruga and others, quoted in R36).
- The elbow is most bent about when the leg of the same side has just left the ground and swings back to front (right arm: 35 percent, toe-off of the right foot near 37 to 39 percent in R2). My combination of two studies.
- Pelvis rotation about the vertical axis over one stride: 5 to 28 degrees between runners (R12).

## 7. Walk to run and back

- Treadmill, speed raised by 0.1 m/s every 30 s: people prefer to run from 1.96 ± 0.17 m/s, men 1.94, women 1.98 (R18, 10 adults).
- Other treadmill studies as quoted in R16 and R18: near 2 m/s.
- Overground at will over 800 and 2400 m there is no sharp limit. Between average speeds of 1.9 and 3.0 m/s people mix walking and running. In mixtures walking stays near 1.98 m/s and running near 2.96 m/s, with a gap in between that is used little (R16, 14 adults).
- Hysteresis: the walking speed at the change to running is lower than the running speed at the change to walking in R16. No number is given there.
- Change while accelerating overground, 17 women (R17): 5.0 ± 1.0 walking steps from standstill, then the first running step. Speed rises by 0.42 m/s² during the last three walking steps, then jumps by 0.42 m/s in the change step. The change step is longer and has a lower frequency than the walking steps before it.
- The change is prepared in the last walking stride: first the trunk leans further forward, then knee and hip stay more bent at the end of the swing. The front foot lands 3.5 cm closer to the center of mass (R17).

## 8. Acceleration from standstill (sprint)

- World class men from starting blocks, contact / flight before it (R10, 8 sprinters): contact 1 0.175 s after 0.044 s of flight, contact 2 0.171 after 0.058, contact 3 0.138 after 0.063, contact 4 0.136 after 0.072. Contact is 2 to 4 times longer than flight here. At top speed the flight is about as long as the contact or longer (R6, R7).
- Mixed athletes: contact 0.19 ± 0.02 s in step 1, 0.15 ± 0.01 in step 2, 0.12 ± 0.05 at 25 to 30 m. Team sport athletes are 0.02 to 0.03 s slower than sprinters (R11).
- Joint angles inside the joint, 180 is straight, foot strike to toe-off (R11, 33 athletes): step 1 hip 102 to 177, knee 112 to 147, ankle 103 to 137. Step 2 hip 114 to 177, knee 122 to 151, ankle 105 to 132. So the knee starts 58 to 68 degrees bent and still ends 29 to 33 degrees bent. The reference of 180 for straight is my reading of the values; the text of R11 gives another zero for the hip.
- R11 also lists hip, knee and ankle at top speed, but with a spread of up to 89 degrees. Not usable.
- During contact 1 the hip opens by 78 degrees, the knee by 69, the ankle by 43 (R10, sprinters).
- In the set position the trunk points 19 degrees below horizontal. It rises by 59 degrees until the first foot strike (R10).
- In the first four steps the foot lands behind or below the center of mass. From step 5 it lands in front. The distance grows to 0.26 ± 0.04 m at step 24 (R9, 12 sprinters, 60 m).
- Step frequency is already near its highest at step 4 and has its peak of 4.87 per s at step 8. Step length and speed keep growing: 2.14 m at step 24, 10.04 m/s at step 23 (R9).
- The motion changes in kind at step 4.4 ± 0.9 and step 14.1 ± 2.0 (R9). Three sections: steps 1 to 4, 5 to 14, 15 and later.

## 9. Braking

All from the review R19, which quotes other studies.

- Average deceleration to a stop from a 20 m sprint: −4.4 m/s², first part −3.9, last part −6.0, peak −8.5. It takes 6.9 m and 1.5 s from 7.35 m/s.
- Distance to stop after a sprint of 5 / 10 / 15 / 20 m: 2.9 / 4.9 / 6.6 / 7.9 m.
- Time to stop after 5 / 10 / 15 / 20 m: 0.58 / 0.87 / 1.05 / 1.23 s, with −6.8 / −5.7 / −5.1 / −4.4 m/s². These come from another study than the distances.
- Braking steps before a turn, 4 m run-up: 0.4 for 45 degrees, 2.7 for 90, 3.3 for 135 and 180. With a 20 m run-up: 2.9, 5.4, 6.4, 6.3.
- The foot lands 0.39 to 0.44 m in front of the center of mass, more with more effort.
- Peak knee flexion 106 to 119 degrees and peak hip flexion 79 to 100 degrees in the 180 degree turn test. Knee flexes at 469 to 493 degrees/s in hard braking steps.
- Peak braking force comes within the first 50 ms of contact.
- Compared with accelerating, the knee is straighter and the hip more bent at foot strike when braking, and the foot lands in front of the body (statement without a number in R38).
- Backward lean of the trunk in degrees: not reported in the review.

## 10. Cutting and turning

- 90 degree side step planned in advance, 61 male athletes, mostly soccer players (R20): approach 4.58 ± 0.41 m/s, 3.45 at the start of the last contact, 3.30 at the exit. The step before the last one takes away 1.13 m/s. The table also lists a change of −0.90 m/s over the last contact, which does not fit 3.45 and 3.30. Its definition is in a supplement that was not read, so do not use it.
- Contact times: 0.202 ± 0.041 s for the step before the last, 0.307 ± 0.058 s for the last (R20).
- Last contact: knee 23 ± 5 degrees at foot strike, 63 ± 7 at most. Hip 43 ± 9 at foot strike, 48 ± 11 at most (R20).
- Trunk: forward lean 10 ± 5 degrees at the step before the last, 13 ± 7 at the last. Sideways 15 ± 8 at foot strike and up to 27 ± 10. The source gives these with a minus sign and defines it only in a supplement. Its discussion says that a smaller angle, with the trunk toward the new direction, is the better technique, so the measured lean is probably away from the new direction (R20).
- The foot is planted 0.31 ± 0.05 m to the side and already turned 17 ± 10 degrees (R20).
- Last contact by angle: 0.20 s for 45 degrees, 0.30 s for 90, 0.51 s for 180 (studies quoted in R19). The sharper the turn, the longer the contact.
- 180 degree turn: 0.38 to 0.46 s for the step before the last, 0.52 s for the last (studies quoted in R19).

## 11. Jump on the spot: countermovement, push, takeoff

### 11.1 Depth and time

| Condition | Depth of the center of mass (m) | Time down (s) | Time up to takeoff (s) | Jump height (m) | Source |
|---|---|---|---|---|---|
| Own choice, 10 men, maximal | 0.364 ± 0.046 | 0.70 ± 0.19 | 0.301 ± 0.029 | 0.373 ± 0.044 | R21 |
| Shallow | 0.269 ± 0.056 | 0.77 ± 0.32 | 0.269 ± 0.059 | 0.345 ± 0.048 | R21 |
| Deep | 0.467 ± 0.059 | 0.95 ± 0.37 | 0.428 ± 0.092 | 0.378 ± 0.056 | R21 |
| As quick as possible, 49 athletes | 0.12 ± 0.04 | 0.276 ± 0.059 | about 0.17 (0.448 in all) | 0.287 | R24 |
| Volleyball men, hands still | not given | 0.606 (0.392 + 0.214) | 0.261 ± 0.050 | 0.379 ± 0.057 | R25 |
| Volleyball men, arm swing | not given | 0.577 (0.420 + 0.157) | 0.286 ± 0.048 | 0.522 ± 0.088 | R25 |

- Whole movement until takeoff: 0.85 ± 0.24 s for 178 basketball professionals, 0.72 s for stiff jumpers and 0.93 to 0.98 s for deep ones (R23). 0.80 s without arms and 0.90 s with arms (R26). About 0.86 s (R25).
- Time split: about two thirds down and one third up (R25: 66 to 70 percent before the push up).
- Going deeper than by own choice adds time and no clear height. Going shallower loses height (R21). R22 found a little more height with a deeper dip: takeoff speed 2.59 against 2.54 m/s.
- Reaction to a signal before anything moves: 0.24 ± 0.06 s from upright, 0.20 from a squat (R24).

### 11.2 Speeds (R22, 29 male athletes, hands still unless stated)

- Fastest downward speed: −1.15 ± 0.29 m/s.
- Fastest upward speed: 2.68 ± 0.20 m/s, reached before takeoff.
- Speed at takeoff: 2.54 ± 0.22 m/s, so the body already slows a little while the toes still touch.
- At takeoff the center of mass is 0.12 leg heights above its standing height (R22; leg height is not given in metres). The body is stretched on the toes at takeoff, not in standing height.

### 11.3 Joints

- Lowest point, angle inside the joint, 180 is straight, 18 volleyball men (R25): ankle 79 ± 6, knee 72 ± 10, hip 76 ± 10. With arms: 78, 72, 79, no significant difference. That is a deep dip: about 108 degrees of knee flexion.
- 178 basketball professionals bend from the start pose by: ankle 15.8 ± 4.8, knee 48.9 ± 10.7, hip 41.0 ± 17.7 degrees (R23). Stiff jumpers 13 / 41 / 26, deep jumpers 21 / 60 / 50, hip jumpers 15 / 51 / 55.
- Disagreement: the depth of R25 is much larger than the one of R23. Style and start pose differ. Both are real human jumps.
- Order of the push: hips first, then knees, then ankles. Peak force of the hip extensors at 0.53 s after the start, knee extensors 0.06 s later without arms and 0.20 s later with arms, calf muscles another 0.06 to 0.08 s later, takeoff 0.12 to 0.13 s after that (R26). These are force peaks from a model, not angle peaks.
- The arms start to swing up at 76 percent of the time until takeoff, after the legs have begun to push at 66 percent (R25).
- Arm swing gives 0.14 m or 38 percent more height (R25).

### 11.4 Flight (computed, g = 9.81 m/s²)

| Takeoff speed (m/s) | Rise of the center of mass (m) | Time in the air (s) if it lands at the takeoff height |
|---|---|---|
| 2.44 | 0.30 | 0.50 |
| 2.54 | 0.33 | 0.52 |
| 2.59 | 0.34 | 0.53 |

- R22 reports a flight height of 0.33 to 0.35 m in the text for these jumps, which agrees.
- Drop from 0.30 m: 0.25 s, 2.4 m/s at the ground. From 0.44 m: 0.30 s, 2.9 m/s. From 0.76 m: 0.39 s, 3.9 m/s.

## 12. Landing

### 12.1 Before contact

- The knee is straightest about 55 ms before the feet touch: 6 to 8 degrees. Then it starts to bend and has 16 to 18 degrees at contact (R27, landing on two legs after a jump from a 30 cm box, 52 athletes).
- On one leg: straightest 2 to 5 degrees at 42 to 46 ms before contact, 9 to 10 degrees at contact (R27).
- So the leg reaches for the ground and begins to give before it touches.

### 12.2 Contact and absorption

| Task | Knee at contact | Knee at most | Hip at contact / most | Ankle at contact | Time to the deepest point (s) | Peak force (body weight) | Source |
|---|---|---|---|---|---|---|---|
| Two legs, drop from 76 cm, 65 soldiers | 21.6 ± 7.9 | 91.5 ± 16.4 | 21.6 / 61.4 | 21 pointed | 0.23 ± 0.07 | 3.6 ± 1.2 | R28 |
| Two legs, stop and jump up again | 32.2 ± 10.7 | 101.5 ± 13.7 | 49.5 / 78.2 | 8 pointed | 0.24 ± 0.06 | 1.9 ± 0.6 | R28 |
| Two legs, box 30 cm with forward jump, first 50 ms | 16 to 18 | 54 to 55 already after 50 ms | not given | not given | not given | 3.0 to 3.1 | R27 |
| One leg, same task, first 50 ms | 9 to 10 | 36 to 40 after 50 ms | not given | not given | not given | 4.3 to 4.6 | R27 |
| One leg, box 40 cm, then jump, 34 women | not given | 58 to 60 | not given / 40 to 44 | not given | peak force after 61 to 69 ms | 3.4 to 3.6 (?) | R31 |

- (?) R31 prints the force as N/kg. The size fits only body weights.
- R28 prints the unit of the time as degrees by mistake. I read it as seconds.
- The knee bends at 730 to 755 degrees/s in the first 50 ms on two legs and 545 to 590 on one leg (R27).
- Peak knee load comes about 0.07 s after contact, 0.09 s for the softer landings from the low box (R29).

### 12.3 Soft, natural and stiff

Peak knee flexion in degrees, 20 men, told how to land (R29, ± is the standard error):

| Style | Drop 22 cm | Drop 44 cm | Peak force at 22 / 44 cm (N/kg) |
|---|---|---|---|
| Soft | 75.5 ± 2.4 | 87.7 ± 2.7 | 12.7 / 17.2 |
| Natural | 51.3 ± 2.8 | 67.3 ± 2.9 | 18.2 / 23.1 |
| Stiff | 45.2 ± 2.0 | 59.2 ± 1.7 | 22.4 / 26.6 |

- 20 women from 40 cm, sorted by how much they bend: soft 81 ± 8 knee, 61 hip, 35 to 37 ankle. Stiff 63 ± 6 knee, 51 to 52 hip, 30 to 32 ankle (R30).
- Even a stiff landing bends the knee by 45 to 60 degrees. A landing with nearly straight legs is not in the data.
- From 22 to 44 cm the knee bends 12 to 16 degrees more in every style (R29).

## 13. Tripping and recovering

R32: 20 adults, 15 m walkway, walking at 1.07 to 1.17 m/s, foot stopped in the middle of the swing by a brick 19 cm high or by a cord. No one fell. First trial, walking without load:

- From the foot leaving the ground to the hit: 0.16 to 0.19 s.
- From the hit to the landing of the recovery step: 0.62 ± 0.09 s (brick), 0.51 ± 0.10 s (cord).
- Length of the recovery step: 1.05 ± 0.25 m (brick), 0.87 ± 0.20 m (cord).
- Trunk lean when the recovery foot lands: 18.8 ± 9.8 degrees (brick), 15.9 ± 8.4 (cord). Most in the next 100 ms: 22.6 ± 12.1 and 17.6 ± 10.2.
- After five more trips the brick case has 13.8 and 15.0 degrees. People learn quickly.
- Two ways to recover: put the caught foot down at once and step over with the other leg (87 percent of brick trips), or lift the caught foot over the obstacle (13 percent). With a cord only the first way is possible.
- Carrying a box of 6.8 kg changed little.

## 14. Falling

- From the start of the disturbance to impact: about 0.7 to 0.75 s for falls of young adults from standing (R33, which also quotes 0.7 s from Hsiao and Robinovitch). It was not clear from the part that I read whether R33 measured the impact itself or took this time from the older study.
- Phases (R33): the first 0.2 to 0.3 s are passive, body parts only follow physics. The head stays still in space for 142 ± 31 ms and the trunk for 106 ± 22 ms after the floor moves. Active correction starts at about 0.3 s. That leaves about 0.4 s to do something.
- First muscle activity at 60 to 90 ms. In backward falls the startle of the arms starts at 72 ± 9 ms in those who fall and 109 ± 11 ms in those who recover (R33).
- A floor that slides 40 cm at 0.9 m/s made people fall in 47 percent of trials, at 0.35 m/s in 18 percent. In 92 percent of trials they stepped (R33). The paper gives 23 and 25 subjects in different places.
- Hands: in forced falls of young adults, forward, back and to the side, an outstretched hand hit the ground in every fall. All backward falls also hit the pelvis. In over 70 percent of falls with pelvis contact, hand and pelvis hit within 50 ms of each other (Hsiao and Robinovitch, quoted in R34).
- Direction: after a trip or a missed step down people mostly fall forward or sideways, after a slip backward or sideways (Smeesters and others, quoted in R34).

## 15. Getting up from the floor

R35: 20 healthy adults aged 66 to 81, own way, from lying on the back.

- Time: 6.4 ± 2.0 s, from 4.3 to 12.5 s.
- By way: sitting up first 6.0 ± 1.5 s, sitting to the side first 6.9 ± 0.7 s, rolling over first 7.5 ± 4.4 s.
- Share: sitting up 60 percent, sitting to the side 20 percent, rolling over 20 percent. After that most go through hands and knees or through one knee.
- Largest bends: hip 89 to 97, knee 118 to 129, ankle 30 dorsiflexion and 27 to 33 plantar flexion.
- This is an older group. No young group was read (see Not found).

## 16. Where sources disagree

1. Vertical bounce against speed: smaller with speed (R15), no change (R14).
2. Trunk lean: 14 to 17 degrees in slow running with sensors (R2), 6 to 11 degrees at top speed with video (R6, R11). The method explains part of it.
3. Hip at toe-off in fast running: 161 against 193 degrees inside the same study (R4). R6 supports the larger one.
4. Knee at foot strike: 9 degrees at 2.6 m/s (R2), 17 to 19 at 5 to 6 m/s (R4), 33 to 35 at top speed (R6). This may be a real trend with speed, but every point has another method and other people.
5. Depth of the jump dip: 108 degrees of knee flexion (R25) against about 49 degrees of change from the start pose (R23).
6. Value of a deeper dip: no gain (R21), small gain (R22).
7. Flight time in running: 122 ms at 3.6 m/s (R3), 150 ms at 5.1 m/s (R4), 118 to 127 ms at top speed (R6, R7). All agree that it stays near 0.09 to 0.15 s.
8. Contact in the steps before a 135 degree turn: the review R19 gives 193 / 273 ms in its table and 230 / 235 ms in its text for the same study.

## 17. Not found

- Shoulder swing angles in degrees for running or sprinting. The elbow is covered for jogging speeds only. No elbow data for sprinting.
- A number for the hysteresis between walk to run and run to walk. Sources that have it could not be opened (Segers 2006 and 2007, Abdolvahab 2014 and 2015, a Colorado thesis).
- Trunk lean for every step of an acceleration. Only steps 1 and 2 and top speed were found as numbers. The curves of R9 are images.
- Lean of the trunk backward in braking, in degrees.
- Joint angles at takeoff of a standing jump, and trunk lean at the lowest point.
- Running jumps and long jumps: nothing was read.
- Time to the deepest point for soft against stiff landings. Only one time for unspecified style was found (R28, 0.23 s). Time until the body stands upright again after a landing was not found.
- Trunk angles in landing.
- Speed of the hip or head at impact in a fall, and body angles at impact.
- Tripping while running.
- Time to get up for young adults. A search result mentioned a median of 3.7 s for ages 20 to 50 (EPFL record 219346), but the page could not be opened, so it is not a fact here.
- Rolling after a fall or a landing.

## 18. Pages that could not be opened

- Refused by the site (403, 405, 503) or behind a browser check, not tried around: core.ac.uk copies, peerj.com, cronfa.swansea.ac.uk, deepblue.lib.umich.edu, salford-repository.worktribe.com, cob.silverchair.com, aisberg.unibg.it, scholar.colorado.edu, openrepository.aut.ac.nz, infoscience.epfl.ch, serval.unil.ch, link.springer.com, thieme-connect.com, knowledge.lancashire.ac.uk, opendata.uni-halle.de, preprints.org, the Harvard thesis of Yegian.
- Europe PMC gave server error 500 after several tries: PMC4167636 (soft and stiff landings), PMC3378399 (trips with trunk angle and hip height), PMC2231007 (bounce of running), PMC3778697 and PMC9284670 (gait transition), PMC7054927, PMC2562433 and PMC9078012 (falls), PMC3600918, PMC7735694 and PMC12269904 (landings), PMC5358026 (sprinting). Worth another try later.
