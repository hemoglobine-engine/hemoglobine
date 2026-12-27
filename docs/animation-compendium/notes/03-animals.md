# 03 Animal and multi-legged locomotion

How this was read. Web pages were read with WebFetch, which returns a reading of the page and not the raw page. PDFs were converted with pdftotext and read as raw text (Q4, Q7, Q9, Q10, Q11, Q20, Q23, Q25, Q26, Q30, Q31, Q32, Q36, Q37). Bar charts of footfalls in Q4, Q9 and Q36 were read by eye and pixel position from the page image; those numbers are marked **[read from chart]** and are good to about 1 to 2 % of the stride. Lines marked **[own arithmetic]** are calculations made for these notes. Lines marked **[own remark]** are conclusions drawn here. Neither is in any source. Page text was treated as data only.

## 1. Sources

| Id | Title | Author | Year | URL | Read |
|---|---|---|---|---|---|
| Q1 | Improving gait classification in horses by using IMU data and machine learning (Sci Rep 10:17785) | Serra Bragança et al. | 2020 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7576586/fullTextXML | full; an author correction of 2021 exists and was not read |
| Q2 | Timing of Vertical Head, Withers and Pelvis Movements Relative to the Footfalls in Different Equine Gaits and Breeds (Animals 12:3053) | Rhodin et al. | 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9657284/fullTextXML | full with tables |
| Q3 | A Review of Biomechanical Gait Classification with Reference to Collected Trot, Passage and Piaffe in Dressage Horses (Animals 9:763) | Clayton, Hobbs | 2019 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6826507/fullTextXML | part: first three quarters |
| Q4 | Rhythmic categories in horse gait kinematics (J Anatomy) | Laffi et al. | 2025 | https://phaidra.vetmeduni.ac.at/api/object/o:3938/download | part, plus Figure 1 |
| Q5 | Effect of speed and leading or trailing limbs on surface muscle activities during canter in Thoroughbred horses (PLOS ONE 18(5)) | Takahashi et al. | 2023 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10218737/fullTextXML | full |
| Q6 | Electromyographic and Kinematic Comparison of the Leading and Trailing Fore- and Hindlimbs of Horses during Canter (Animals 13:1755) | St. George et al. | 2023 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10252091/fullTextXML | part: text without tables |
| Q7 | Longitudinal quasi-static stability predicts changes in dog gait on rough terrain (J Exp Biol 220:1864) | Wilshin et al. | 2017 | https://www.birds.eecs.umich.edu/assets/pdf/2017-Wilshin-Revzen-JEB.pdf | most |
| Q8 | Planar Covariation of Hindlimb and Forelimb Elevation Angles during Terrestrial and Aquatic Locomotion of Dogs (PLoS ONE 10:e0133936) | Catavitello et al. | 2015 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4517757/fullTextXML | part: first half |
| Q9 | Function of the epaxial muscles in walking, trotting and galloping dogs (J Exp Biol 213:1490) | Schilling, Carrier | 2010 | https://carrier.biology.utah.edu/Dave's%20PDF/Schilling%20epaxial%20muscles.pdf | most, plus Figure 3 |
| Q10 | Gait Transitions in Load-Pulling Quadrupeds: Insights from Sled Dogs and a Minimal SLIP Model | Ding, Seleb, Huson, Bhamla, Gan | 2025 | https://arxiv.org/abs/2507.14727 | most |
| Q11 | 16 Ways to Gallop (simulation of a Unitree A1 robot, not an animal) | Alqaham, Cheng, Gan | 2025 | https://arxiv.org/abs/2503.13716 | most |
| Q12 | Speed-Dependent Modulation of the Locomotor Behavior in Adult Mice Reveals Attractor and Transitional Gaits (Front Neurosci 10:42) | Lemieux et al. | 2016 | https://www.frontiersin.org/articles/10.3389/fnins.2016.00042/full | part: first three quarters |
| Q13 | Study of repeatability of gait on a pressure-sensitive treadmill in healthy cats (Front Vet Sci 12; title shortened here) | Weißig et al. | 2025 | https://www.frontiersin.org/journals/veterinary-science/articles/10.3389/fvets.2025.1707477/full | nearly full |
| Q14 | A Canine Gait Analysis Protocol for Back Movement Assessment in German Shepherd Dogs (Vet Sci 7:26) | Surer et al. | 2020 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7158696/fullTextXML | full |
| Q15 | Comparative kinematic gait analysis in young and old Beagle dogs (J Vet Sci 18:521) | Lorke et al. | 2017 | https://synapse.koreamed.org/articles/1041574 | part: text; the angle table is a picture |
| Q16 | Running fast (teaching page, Animal Diversity Web) | University of Michigan | not noted | https://animaldiversity.org/collections/mammal_anatomy/running_fast | full |
| Q17 | Locomotion (lecture page BSCI338M) | University of Maryland | not noted | https://science.umd.edu/classroom/bsci338m/Lectures/Locomotion.html | full |
| Q18 | Scale Effects between Body Size and Limb Design in Quadrupedal Mammals (PLoS ONE 8:e78392) | Kilbourne, Hoffman | 2013 | https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0078392 | part |
| Q19 | Locomotor preferences in terrestrial vertebrates (Sci Rep 6:28825) | Lees, Gardiner, Usherwood, Nudds | 2016 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4933880/fullTextXML | full |
| Q20 | Similarity in multilegged locomotion: bouncing like a monopode (J Comp Physiol A 173) | Blickhan, Full | 1993 | https://polypedal.berkeley.edu/publications/038_Blickhan_SimilarityinMultileggedLocomotion_JCompPhysiol_1993.pdf | most, from a poor scan |
| Q21 | Locomotor kinematics of Asian and African elephants (J Exp Biol 209) | Hutchinson et al. | 2006 | https://digitalcommons.butler.edu/facsch_papers/356 | **abstract only** |
| Q22 | Dynamical determinants enabling two different types of flight in cheetah gallop (Sci Rep 11:9631) | Kamimura et al. | 2021 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8099890/fullTextXML | full |
| Q23 | Universal features in panarthropod inter-limb coordination during forward walking | Nirody | 2021 | https://arxiv.org/abs/2104.01203 | most |
| Q24 | Analysis of Spiders' Joint Kinematics and Driving Modes under Different Ground Conditions (Appl Bionics Biomech 4617212) | Hao et al. | 2019 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6935789/fullTextXML | full |
| Q25 | Active and passive mechanics for rugose terrain traversal in centipedes (J Exp Biol 226:jeb244688) | Diaz et al. | 2023 | https://crablab.gatech.edu/pages/publications/pdf/Diaz_et_al_2023_JEB.pdf | most |
| Q26 | Paper on head-bobbing in the Elegant-crested Tinamou (Ibis; title shortened here) | Hancock, Stevens, Biknevicius | 2014 | https://people.ohio.edu/stevensn/documents/Hancock%20et%20al%202014.pdf | most |
| Q27 | On vision in birds: coordination of head-bobbing and gait stabilises vertical head position in quail (Front Zool 11:27) | Nyakatura, Andrada | 2014 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3987125/fullTextXML | full |
| Q28 | Mixed gaits in small avian terrestrial locomotion (Sci Rep 5:13636) | Andrada et al. | 2015 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC4558583/fullTextXML | nearly full |
| Q29 | Limb, joint and pelvic kinematic control in the quail coping with steps upwards and downwards (Sci Rep 12:15901) | Andrada et al. | 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9508109/fullTextXML | part: first half |
| Q30 | Modulation of orthogonal body waves enables high maneuverability in sidewinding locomotion (PNAS 112:6200) | Astley et al. | 2015 | https://crablab.gatech.edu/pages/publications/pdf/PNAS-2015-Astley-6200-5.pdf | most |
| Q31 | The mechanics of slithering locomotion (PNAS) | Hu, Nirody, Scott, Shelley | 2009 | https://math.nyu.edu/~shelley/papers/HNSS2009.pdf | most |
| Q32 | Convergence of undulatory swimming kinematics across a diversity of fishes (PNAS 118:e2113206118) | Di Santo et al. | 2021 | https://bpb-us-e1.wpmucdn.com/sites.harvard.edu/dist/6/58/files/2022/02/DiSanto.Goerig.etal_.megakinematics.ALL_.2021.pdf | most |
| Q33 | Universal wing- and fin-beat frequency scaling (PLOS ONE 19:e0303834) | Jensen, Dyre, Hecksher | 2024 | https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0303834 | text; the equation is a picture |
| Q34 | The role of wingbeat frequency and amplitude in flight power (J R Soc Interface 19(193)) | Krishnan et al. | 2022 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9403799/fullTextXML | part: first 60 % |
| Q35 | Constraints on muscle performance and the scaling of posture (Biol Lett 9:20130414; title shortened here) | Usherwood | 2013 | https://www.ebi.ac.uk/europepmc/webservices/rest/PMC3730652/fullTextXML | full |
| Q36 | Gait characteristics of cheetahs and greyhounds running on curves (Mammal Study 43:199) | Ichikawa, Matsuo, Haiya, Higurashi, Wada | 2018 | https://petit.lib.yamaguchi-u.ac.jp/27997/files/159218 | most, plus Tables 1 and 2 and Figures 2 and 3 |
| Q37 | The relationship between wingbeat kinematics and vortex wake of a thrush nightingale (J Exp Biol 207:4255) | Rosén, Spedding, Hedenström | 2004 | https://bpb-us-w1.wpmucdn.com/sites.usc.edu/dist/4/81/files/2022/06/RSH_JEB_2004.pdf | part: the kinematics |

Count: 36 sources with body text read (some only in part, see the last column) and 1 abstract.

Opened, but nothing usable for this topic: Raichlen et al. 2013 (PMC3798186, numbers only in figures), Aminzare et al. 2017 (arXiv 1704.05738), da Silva et al. 2023 (arXiv 2312.05879), Kamimura 2026 (arXiv 2604.00329, model only).

## 2. Words

- **Stride**: one full cycle, from touchdown of a foot to the next touchdown of the same foot.
- **Touchdown phase**: moment of touchdown as a fraction of the stride, counted from the reference leg.
- **Limb phase**: fraction of the stride from the touchdown of a hind foot to the touchdown of the fore foot on the same side (Q3).
- **Duty factor**: stance time divided by stride time. Above 0.5 for a pair of legs there can be no flight of that pair (Q3).
- **Trailing (non-lead) and leading leg**: first and second foot of a left-right pair to land (Q11, Q36).
- **Gathered flight**: legs under the body, spine bent, after the fore feet leave. **Extended flight**: legs stretched, spine stretched, after the hind feet leave (Q22, Q36).
- LH, RH, LF, RF: left hind, right hind, left fore, right fore.

## 3. The gait table

**Reference leg: LEFT HIND, touchdown at 0.** All numbers are fractions of one stride. For asymmetric gaits the left hind is the trailing (first) hind foot; swap left and right for the other lead.

| Gait | LH | RH | LF | RF | Duty factor | Flight | Animal, condition | Source |
|---|---|---|---|---|---|---|---|---|
| Walk, ideal lateral sequence | 0 | 0.50 | 0.25 | 0.75 | above 0.5 | none | ideal case | Q3, Q7 |
| Walk, horse measured | 0 | 0.50 | 0.23 to 0.27 | 0.73 to 0.77 | fore 0.62 to 0.65, hind 0.57 to 0.59 | none | four groups of horses, 0.99 to 1.3 s per stride | Q2 |
| Walk, dog | 0 | 0.50 | about 0.15; large dogs 0.05 to 0.20 | LF + 0.50 | 0.66 | none | natural walk | Q3, Q7 |
| Tölt (four-beat running gait, amble family) | 0 | 0.50 | 0.18 (ideal 0.25) | 0.68 (ideal 0.75) | 0.45 to 0.46 | none | ridden Icelandic, 0.55 s | Q2 |
| Fast elephant gait | 0 | 0.50 | moves toward 0.25 when faster | LF + 0.50 | fore larger than hind | never for the whole body | up to 6.8 m/s | Q21 abstract |
| Trot | 0 | 0.50 | 0.44 to 0.49 | 0.94 to 0.99 (that is, with LH or up to 0.06 before it) | fore 0.46 to 0.49, hind 0.39 to 0.46 | two short ones, 0.7 to 4 % of the stride in total | horse, 0.59 to 0.78 s | Q2 |
| Collected trot | 0 | 0.50 | 0.50 to 0.52 | 0.00 to 0.02 | 0.35 to 0.42 | 76 ms, 9.1 % | dressage, 2.3 m/s | Q3 |
| Pace | 0 | 0.50 | 0.10 (by definition within -0.06 to 0.06) | 0.60 | fore 0.36, hind 0.40 | two, 13 % | ridden Icelandic, 0.42 s | Q2, Q3 |
| Canter, right lead | 0 | 0.25 | 0.25 (together with RH) | 0.50 | 0.39 to 0.40 slow; 0.31 at 7 m/s | one, about the last quarter | horse; phases are from a schematic drawing **[read from chart]** | Q4, Q6, duty Q1, Q5 |
| Transverse gallop, right lead | 0 | 0.20 | 0.23 | 0.54 | about 0.28 to 0.34 **[read from chart]** | one, gathered, about 0.88 to 1.00 | dog 25 kg, 4.6 m/s | Q9 |
| Rotary gallop, cheetah | 0 | 0.13 | **0.64** | **0.50** | 0.19 fore trailing, 0.20 fore leading, 0.22 hind trailing, 0.21 hind leading | two: extended 0.34 to 0.51, gathered 0.84 to 1.00 | 15 to 18 m/s, straight | Q36 |
| Rotary gallop, greyhound | 0 | 0.13 | **0.63** | **0.48** | 0.19 to 0.20 | two: extended 0.32 to 0.48, gathered 0.83 to 1.00 | 15 to 18 m/s, straight | Q36 |
| Half-bound | 0 | 0 | not found | LF plus an offset between 0.125 and 0.375 | hind 0.38 | not reported | mouse, 90 to 105 cm/s | Q12 |
| Full bound | 0 | 0 | not found | equal to LF | hind 0.35 | not reported | mouse, above 120 cm/s | Q12 |

Notes on the table.

1. Q36 measured from the trailing fore foot. The lag inside the fore pair (cheetah 13.3 ± 1.7 %, greyhound 15.2 ± 1.6 %) and inside the hind pair (12.8 ± 1.7 %, 12.6 ± 1.8 %) are printed numbers. The hind-to-fore offset is **[read from chart]**, and moving the zero to the trailing hind foot is **[own arithmetic]**.
2. Order of feet. Transverse: hind, other hind, then the fore foot opposite the second hind, then the last fore foot. Rotary: hind, other hind, then the fore foot on the **same** side as the second hind, so the landings run in a circle around the body (Q10, Q36).
3. Canter: trailing hind; leading hind with trailing fore, almost together with a possible small split; leading fore; flight (Q4, Q6). The drawing of Q4 spaces the three beats by a quarter each and leaves half a stride from the last landing to the next first one. The text agrees: the pause after the last beat may last twice as long as the others (Q4).
4. Other values for the lag inside a pair at gallop: dog fore pair 0.18 ± 0.05, hind pair 0.26 ± 0.23 (Q8). The hind pair varies much more.
5. Mouse, whole ladder, hind duty factor and stride frequency (Q12): lateral walk 0.72, 2.6 Hz, up to 30 cm/s; trot 0.60, 4.8 Hz, dominant near 30 cm/s; rotary gallop 0.41, 8.5 Hz and transverse gallop 0.43, 9.3 Hz, both 60 to 105 cm/s; half-bound 0.38, 9.6 Hz; full bound 0.35, 10.1 Hz.
6. Phase classes that Q12 uses: in phase within ±0.125 of 0; opposite within ±0.125 of 0.5; everything between is "out of phase".

## 4. Timing rules for quadrupeds

- Symmetric gaits (walk, tölt, trot, pace): the left and right leg of a pair are half a stride apart. Dog, walk, trot and swim: fore 49.8 ± 1.9 %, hind 50.2 ± 1.3 % (Q8).
- Walk, tölt, trot and pace differ mainly in **one** number, the limb phase: about 0 pace, 0.25 even four-beat, 0.5 trot (Q3, Q7). Trot range 0.44 to 0.56, pace range -0.06 to 0.06 (Q3).
- 67 % of dressage horses walked with a limb phase below 0.25, so a measured walk leans slightly toward pace (Q3). Large dogs lean toward pace, small short-legged dogs toward trot (Q7).
- Each single leg is very regular: equal time from landing to landing in walk, trot and canter (Q4).
- Speed changes the stance far more than the swing. Horse swing 0.26 to 0.55 s across pace, tölt, trot and walk, stance 0.15 to 0.85 s (Q2). Arthropods: swing time nearly constant, stance shortens with speed (Q23).
- Horse stride time: walk 0.99 to 1.3 s, trot 0.59 to 0.78 s, tölt 0.55 s, pace 0.42 s (Q2); canter 0.49 to 0.50 s, about 2.0 Hz (Q1).
- Horse canter to gallop on a treadmill at 7 / 10 / 13 m/s: stride time 544 / 503 / 471 ms; fore stance 168 / 131 / 110 ms; hind stance 172 / 135 / 111 ms; duty factor 0.31 / 0.26 to 0.27 / 0.23 to 0.24 (Q5). Stride length therefore 3.8 / 5.0 / 6.1 m **[own arithmetic]**: speed comes from length, not from frequency.
- Greyhound at 15.2 to 16.3 m/s: stride 284 to 292 ms, each foot on the ground 40 to 51 ms (quoted in Q36 from Usherwood and Wilson 2005).
- Sled dogs: 2.72 Hz at 7.28 m/s, 2.81 Hz at 7.03 m/s. They change between rotary and transverse gallop within a few strides, with no change of speed or stride time (Q10).
- Canter: the trailing fore foot stays on the ground longer than the leading fore foot (Q6). Q5 found no difference between lead sides in duty factor.
- Cat walk at 0.67 m/s: stride 51.8 cm; stance fore 62 to 63 %, hind 59 %; both fore feet down 25 %, both hind feet down 18 %; track width 3.2 cm fore, 2.8 cm hind (Q13).
- Curve: cheetah and greyhound lead with the **inside** fore foot and land in the order outside fore, inside fore, inside hind, outside hind in every stride. On the straight the direction is free (cheetah 21 against 26 strides). Duty factor rises by up to 2.5 points in the curve (Q36, radius 38 m).
- Rough ground (bumps about 0.09 of the withers height): a walking dog shifts its limb phase toward trot by 0.53 to 0.55 rad, that is about 0.085 of the stride (Q7; conversion **[own arithmetic]**).

Flight in a gallop, from simulation (Q11): with duty factor d and hind-to-fore lag p, there is no flight if 1-d < p < d; gathered only if p < d and p < 1-d; extended only if p > d and p > 1-d; both if d < p < 1-d. Horses have the gathered flight and rarely or never the extended one; cheetahs have both (Q22). Dogs at 4.6 m/s have only the gathered one (Q9).

## 5. Speed of gait changes and size scaling

- Pony: walk to trot at about 2 m/s, trot to gallop at 4 to 5 m/s (Q3).
- Dressage horse: walk 1.4 to 1.8 m/s, trot 3.2 to 4.9 m/s, canter 3.3 to 6.0 m/s. Trot and canter overlap, so speed alone does not fix the gait (Q3).
- Change from walk to run happens at similar Froude numbers over a wide range of sizes, and times scale with the square root of leg length (Q35).
- Quail, lapwing, oystercatcher, pigeon, avocet: walking and grounded running overlap at a Froude number of about 0.5 to 0.6, and 40 to 55 % of the steps there are mixed (Q28).
- Elephant: hind legs get an aerial phase at about Froude 1 while the body as a whole never flies (Q21, abstract).
- Gait-change speed grows with body mass to the power of about 0.21; stride length at trot to gallop with mass^0.38; stride frequency at equal condition with mass^-0.14 (Q18).
- Leg length: fore mass^0.40, hind mass^0.37. Natural swing frequency of the leg: fore mass^-0.20, hind mass^-0.18 (Q18, 44 species).
- Self-chosen walk, M in kg (Q19):

| | Mammals | Birds |
|---|---|---|
| Duty factor | 0.62 M^0.02 | 0.67 M^0.03 |
| Stride frequency, Hz | 1.62 M^-0.15 | 1.21 M^-0.15 |
| Stance, s | 0.38 M^0.17 | 0.56 M^0.17 |
| Swing, s | 0.25 M^0.11 | 0.26 M^0.11 |

- Worked values **[own arithmetic]**, mammal walk: 0.5 kg 1.80 Hz, duty 0.61; 5 kg 1.27 Hz, 0.64; 30 kg 0.97 Hz, 0.66; 500 kg 0.64 Hz, 0.70. The horse of Q2 walks at 0.77 to 1.0 Hz, so the formula is somewhat slow for a horse led by hand.
- Model biped at Froude 1: leg 1 m 3.13 m/s, duty 0.24; 0.5 m 2.21 m/s, 0.31; 0.1 m 0.99 m/s, 0.44. Small animals keep their feet down for a larger part of the stride (Q35).
- Stride frequency at running speed (Q20): cockroach 2.5 g 11.1 Hz at 0.36 m/s; ghost crab 52 g 5.6 Hz at 0.76; dog 17.5 kg 2.27 Hz at 3.5; ram 85 kg 1.57 Hz at 1.66; turkey 7 kg 2.11 Hz at 3.75; rhea 22.5 kg 2.20 Hz at 4.69; human 65 kg 1.34 Hz at 3.97; kangaroo 20 kg 2.27 Hz at 6.77.
- Compression of the virtual leg while running, as a part of its length: trotters 0.10 on average (dog 0.12, cockroach 0.08), running bipeds 0.24, kangaroo 0.36 (Q20). Trotters take steps about half as long as running bipeds and step more often (Q20).
- Peak vertical force in body weights: trotters 1.3 to 2.2, running bipeds 2.3, hoppers 3.8 to 6.0 (Q20).

## 6. Body height, head and spine

Vertical movement of the horse (Q2). Everything moves up and down **twice** per stride in walk, tölt, trot and pace.

| In hand, range in mm | Head | Withers | Pelvis |
|---|---|---|---|
| Walk | 79 to 117 | 27 to 36 | 66 to 79 |
| Trot | 61 to 78 | 47 to 92 | 56 to 89 |

- Walk: the body is a pendulum over a stiff leg. Withers and croup are lowest near landing, while two legs share the load, and highest around the middle of stance. Withers and pelvis rise alternately, 19 to 30 % of a stride apart; the head is about a quarter cycle out from the withers and nearly in step with the pelvis (Q2, Q3).
- Trot: the body is a spring. Head, withers and pelvis go down and up together (within 4 % of the stride), lowest at the middle of each diagonal stance, highest around push-off and flight (Q2, Q3).
- Tölt: head and withers together, pelvis about 30 % out of step (Q2). Shoulder range 70 mm, hip 66 mm, but the centre of mass only 12 mm, which is why it looks smooth (Q3).
- Pace: head and withers together, pelvis 3 to 7 % off (Q2).
- Rule of the lowest point: walk is highest in the middle of stance, run is lowest in the middle of stance (Q3).
- Horse fore legs carry 56 to 57 % of the vertical load at trot, 57.5 % standing (Q3).

Spine.

- Dog walk: bends sideways and twists, as a wave that travels from front to back. Trot: small up-down bending twice per stride, all parts at once. Gallop: large up-down bending, one bend and one stretch per stride, travelling from front to back and growing toward the tail, in time with the trailing hind leg (Q9).
- Walking dog: the trunk is most bent to one side at the end of the swing of the hind leg on that side, and most stretched on that side near lift-off of that leg (Q9).
- Walking German Shepherd at 1.3 m/s, stride 1.0 m, 0.8 s: chest-loin joint 4° up-down and 3° sideways; loin-pelvis joint 3° up-down and 9° sideways; pelvis tilt range 8°, pelvis yaw 7° (Q14).
- Gallop: spine bent in the gathered flight, stretched in the extended flight; the largest bend is near the 12th thoracic vertebra; pitch of the whole body is small compared with the bending (Q22). The back stretches while the hind legs push, which lengthens the stride (Q16).
- Simulated robot gallop at 5 m/s: trunk pitch range 10 to 20°, roll 4 to 11°, yaw at most 5° (Q11). Robot with a stiff trunk, so only a rough guide.

## 7. The joints a quadruped leg has

- Shoulder blade: tied to the trunk by muscle and ligament only, not by bone. It swings back and forth with the stride and acts as an extra segment of the fore leg. The collar bone is small or gone in runners. The pelvis is fused to the spine, so the hind leg starts at the hip (Q16).
- Longer strides come from longer legs, a reduced collar bone and up-down bending of the spine; faster strides from more moving joints and a light lower leg (Q17).
- Feet: whole sole on the ground (humans, bears), toes only (dogs, cats), hoof tip only (deer, horses). The "backward knee" of a hind leg is the ankle (hock); the heel bone sticks out behind it as a lever (Q16). In birds the "backward knee" is also the ankle joint (Q29).
- Horse: the single long bone below the knee or hock is about as long as the other main leg bones (Q16).
- Fore leg of a horse in stance: the wrist (carpus) locks straight and the leg works as a strut that the withers vault over; hind legs are angled and work as springs. The fetlock sinks early in stance and springs back late. Fore legs brake more, hind legs push more (Q3).

Folding order of a trotting Beagle, 1.7 to 1.8 m/s (Q15, words only, the angle table is a picture):

| Joint | Stance | Swing |
|---|---|---|
| Shoulder | bends slowly | most bent at the start of swing |
| Elbow | small bend, then stretches | bends strongly, peak in mid swing |
| Wrist (carpus) | most stretched at landing, nearly constant | starts to bend strongly at the end of stance |
| Hip | stretches all through stance, most stretched at lift-off | bends |
| Knee (stifle) | bends at landing, then stretches | bends again to mid swing, stretches at the end |
| Hock (tarsus) | bends at landing, most stretched at lift-off | most bent in swing |

- Range in a walking German Shepherd, in the paper's own angle convention: hip 31° (40 to 71), knee 27° (44 to 71), hock 24° (98 to 122) (Q14).
- Foot lift of a mouse: about 0.6 cm in walk, trot and rotary gallop, about double in bounds (Q12).

## 8. Six, eight and many legs

Reference for insects: a leg R3 (hind right). Phase "same side" is the lag of the next leg in front; phase "across" is the lag of the opposite leg of the same segment (Q23).

| Pattern | Same side | Across | Legs in the air at once | Use |
|---|---|---|---|---|
| Wave | 1/6 (0.17) | 0.5 | one | slowest |
| Tetrapod | 1/3 (0.33) | 0.5 | two | middle |
| Tripod | 0.5 | 0.5 | three: front and hind of one side with the middle of the other | fast |

Touchdown phases that follow from this, R3 = 0 **[own arithmetic]**. Wave: R3 0, R2 0.17, R1 0.33, L3 0.5, L2 0.67, L1 0.83. Tetrapod: R3 0, R2 0.33, R1 0.67, L3 0.5, L2 0.83, L1 0.17. Tripod: R3, R1, L2 at 0; R2, L3, L1 at 0.5.

- These are points on one smooth scale, not separate gaits. With speed the duty factor falls and the same-side phase climbs toward 0.5 (Q23).
- Rules: swing starts run from back to front on each side; left and right of one segment alternate; swing time stays the same and stance shortens (Q23).
- With n pairs of legs the same-side phase lies between 1/n and 0.5 (Q23). (The text extraction leaves open if n counts legs per side or per animal; for the wave above it is 1/6 with six legs.)
- Ants use the tripod from 5 to 30 body lengths per second; stick insects rarely pass 1 body length per second and rarely use the tripod (Q23). Insects almost never leave the ground (Q23). Very fast cockroaches, mites and spiders change to a wave along the body (Q23).
- After the loss of a leg the same rules hold with that leg left out (Q23).
- Ghost crab: runs on alternating groups of three, 6 of its 8 legs (Q20).
- Tarantula (*Grammostola rosea*, 33 g, 0.11 m/s, cycle 1.55 s): alternating tetrapod, L1 + L3 with R2 + R4, then L2 + L4 with R1 + R3. Duty factor per leg pair front to back 0.68, 0.69, 0.70, 0.66. At least five legs, mostly six, are on the ground (Q24).
- Spider leg: seven segments (coxa, trochanter, femur, patella, tibia, metatarsus, tarsus). Working angles on flat ground: femur-patella 84 to 135°, tibia-metatarsus 90 to 166°, patella-tibia 137 to 173°, metatarsus-tarsus 88 to 163°. The first two move most and are stretched by fluid pressure, not by muscle (Q24).
- Centipedes, flat ground (Q25). *Scolopendra polymorpha*: wave runs front to back, phase between neighbours 0.95, duty 0.50, 6.0 Hz, stride 0.17 body lengths, body waves with the legs. *Scolopocryptops sexspinosus*: wave runs back to front, phase 0.37, duty 0.50, 6.3 Hz, stride 0.20 body lengths, body stays straight; on rough ground it turns the wave around.
- Side-to-side waving of the body comes only with the front-to-back leg wave, grows with speed and is nearly absent when slow (Q25). Legs that hit something bend passively and go on (Q25).
- Millipedes: wave back to front, and left and right legs are often in step (Q23). Some many-legged runners have only 3 of 40 legs on the ground, duty 0.075 (Q23).

## 9. Birds on foot

- Leg joints of a quail at 0.6 m/s (Q29), angle at landing / 15 % of stance / lift-off: knee 120 / 98 / 60°; ankle 125 / 112 / 112°; toe joint 158 / 143 / 142°. Hip about 42° at landing, opens by 15 to 17° to lift-off, bends until 85 % of the swing. So the knee **bends** all through stance and the hip hardly moves, unlike a human.
- Quail pelvis: pitched back about 10°, rocks about twice per step. The thigh is spread 37° at landing and 18° at lift-off (Q29).
- Small birds rarely fly while running. Avocet, lapwing and oystercatcher have flight only above 1.0 to 1.4 m/s and then in 16 to 23 % of steps; pigeon and quail had none (Q28).
- Head bob: a **hold** phase, head fixed in space while the body moves on, and a **thrust** phase, head moves faster than the body to a new point in front (Q26). It is not a nod.
- Tinamou, 0.4 to 1.6 m/s: hold takes 0.59 - 0.31 v of the bob cycle (v in m/s), from 0.51 when slow to 0.06; at the highest speed there is no bob and the neck is stretched (Q26).
- Timing: thrust starts near touchdown and hold starts near lift-off on average (Q26). Quail: thrust starts just before both feet are down when walking, around mid-stance when running (Q27).
- The bob keeps the head level: quail head moves 0.61 cm vertically in walk and 0.65 cm in run; with the timing turned around it would be 1.08 and 1.96 cm (Q27).
- No bob on a treadmill or blindfolded: vision drives it (Q27). Gulls and herons bob only while feeding (Q26).

## 10. Snakes

Slithering (lateral undulation), young milk snakes about 36 cm (Q31):

- Wave period 2 s, wavelength 0.4 ± 0.1 body lengths, amplitude 0.10 ± 0.03, speed 0.22 ± 0.08 body lengths per period (0.15 to 0.4). No net sideways motion.
- Curvature along the body can be written as alpha · cos(k·pi·(s + t)): one wave that runs from head to tail.
- Friction on cloth: forward 0.11, backward 0.14, sideways 0.20. The difference is what moves the snake. A snake therefore **does slip** a little: speed per period is smaller than the wavelength **[own remark]**.
- The curved crests are lifted slightly, the load rests on the straighter parts: about 35 % faster and 50 % more efficient in the model.

Sidewinding (Q30):

- Two waves run from head to tail with the same length and period, one horizontal and one vertical, a quarter cycle apart (measured 87 ± 9° or 267 ± 10°; the sign sets left or right).
- About 44 % of the body rests on the ground at a time. Resting parts do **not** slip. Travel is sideways to the body.
- About 0.65 Hz straight, 0.87 Hz while turning.
- Gentle turn: let the horizontal amplitude grow along the body, 26 ± 18° per cycle. Sharp reversal: jump the vertical wave by half a cycle, 89 ± 28° per cycle, body does not rotate.

## 11. Fish

- Envelope over 44 species, tip-to-tip, x = 0 snout to 1 tail tip, in body lengths: y = 0.05 - 0.13 x + 0.28 x² (Q32; the minus sign is lost in the PDF text and was confirmed by the value at the tail). Values **[own arithmetic]**: 0.050 at 0, 0.035 at 0.25, 0.055 at 0.5, 0.11 at 0.75, 0.20 at 1.
- Median head 0.03, tail 0.18 body lengths. The head is never still (Q32).
- Faster swimming means a faster tail beat, not a wider one and not another wavelength (Q32).
- Wavelength at 1 body length per second: eel 0.58, trout 1.00, mackerel 0.96, tuna 1.17 body lengths (Q32).
- Phase grows evenly from head to tail (Q32).

## 12. Wing beats

- Frequency in Hz (Q34): dunlin 13.2; guillemot 7.7 to 9.7; pigeon 6.7 in a tunnel, 5.2 in the wild; cormorant 5.7; fulmar 4.7; barn owl 4.4; shearwater 4.1; tropicbird and kittiwake 4.0; gannet 3.9; grey-headed albatross 3.1; wandering albatross 2.8; frigatebird 2.6.
- Law over 414 insects, birds and bats: frequency proportional to the square root of mass, divided by wing area (Q33). The constant was read as 0.88, its units were not readable, so calibrate on one known animal.
- Thrush nightingale, 30 g, half span 0.131 m, 5 to 10 m/s (Q37): 14.0 to 15.0 Hz, only 7 % change with speed. Wing tip swings ±0.079 m around a middle that lies 0.015 m below the horizontal; the amplitude does not change with speed. That is about ±37° for a straight wing **[own arithmetic]**.
- The wing tip path is close to a sine (Q37).
- Downstroke takes 0.55 - 0.011 v of the beat (v in m/s): about 0.50 when slow, 0.45 when fast (Q37).
- Upstroke: the wing is folded. Span in mid upstroke is about 0.3 to 0.4 of the span in mid downstroke (Q37, see disagreement 7). A wing that goes up as wide as it goes down is wrong **[own remark]**.
- Barn swallow: span ratio falls from 0.5 to 0.15 between 4 and 13 m/s (quoted in Q37 from Park et al. 2001).

## 13. Where the sources disagree or contradict themselves

1. **Tölt and pace.** Q1: tölt 0.42 s, duty 0.36; pace 0.54 s, duty 0.44. Q2: tölt 0.55 s, duty 0.46; pace 0.42 s, duty 0.36 to 0.40. The two look swapped. The table uses Q2, because it lists each leg and fits a tölt without flight. An author correction of Q1 exists and was not read.
2. **Walk stride time in Q1** is printed as 1.80 s, but its own frequency (0.95 Hz) and stance (0.65 s at 60.6 %) give about 1.05 s, which fits Q2. Do not use 1.80 s.
3. **Limb phase of the walk in Q4** peaks at 0.76, not 0.25. Its own gait drawing shows the fore foot a quarter after the hind foot of the same side. The text calls it hind to fore; the numbers fit fore to hind. Use 0.25.
4. **Pace** is 0.10 in ridden Icelandics (Q2), outside the -0.06 to 0.06 of the definition in Q3.
5. **Head bob and feet.** Q27 finds a fixed link with the steps in quail; Q26 finds only a loose one in tinamous (13 to 17 % of trials inside the confidence interval).
6. **Fish classes.** Textbooks say that the head moves less from eel to tuna; Q32 measured no such trend.
7. **Span ratio in Q37.** The text says that it grows with speed, the printed line has a minus sign (0.34 - 0.009 v). With plus it gives 0.39 to 0.43, with minus 0.30 to 0.25. Only the order of magnitude is safe.
8. **Lead side in canter.** Q6 finds a longer stance for the trailing fore leg, Q5 finds no effect of the lead.

## 14. Not found

- Gallop and canter phases per leg measured on a horse; the canter row rests on a drawing. Gallop, trot and bound phases of a cat. The hind-to-fore offset of bound and half-bound.
- Spine angle in degrees at gallop. Shoulder blade rotation in degrees. Printed joint angle curves for the fore leg of dog or horse.
- Froude number of trot to gallop. For the horse walk to trot, a value of 0.35 was seen only in a search snippet (Griffin et al. 2004), not in an opened paper: **not verified**.
- Head and body height in canter and gallop.
- A formula for stride length from leg length and Froude number.
- Diagonal amble with numbers. Hopping kinematics beyond Q20.
- Concertina and straight-line (rectilinear) crawling of snakes.
- Wing fold angles at shoulder, elbow and wrist. Wing beats of insects in degrees. Pectoral fin swimming.
- Tail motion of land animals.

Refused or blocked pages were left alone: cob.silverchair.com, rvc-repository.worktribe.com, clok.uclan.ac.uk, knowledge.lancashire.ac.uk, pubmed.ncbi.nlm.nih.gov, the Butler PDF of Q21, and several papers that Europe PMC does not serve.
