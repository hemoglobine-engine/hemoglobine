# Perception and metrics (sources read directly)
| id | title | URL | read |
|---|---|---|---|
| M1 | PhysDiff | https://arxiv.org/html/2212.02500 | part (reader) |
| M2 | OmniControl | https://arxiv.org/html/2310.08580 | part (reader) |
| M3 | Guided Motion Diffusion | https://arxiv.org/html/2305.12577 | part (reader) |
| M4 | EDGE | https://arxiv.org/html/2211.10658 | part (reader) |
| M5 | UnderPressure | https://arxiv.org/html/2208.04598 | part (reader) |
| M6 | MBench | https://arxiv.org/html/2510.26794 | part (reader) |
| M7 | HuM-Eval | https://arxiv.org/html/2604.25361 | full (reader) |
| M8 | Realistic Throwing Animations, Vicovaro 2014 | https://studios.disneyresearch.com/wp-content/uploads/2019/03/Perceptual-Evaluation-of-Motion-Editing-for-Realistic-Throwing-Animations-Paper.pdf | abstract + thresholds |
| M9 | Perception of Physicality Errors, Yamac 2024 | https://www.cs.ucdavis.edu/~neff/papers/PerceptionOfPhysicalityErrors_TAP_2024.pdf | abstract + thresholds |
Abstract/snippet only: Prazak 2011 (slide <21 mm still seen in most conditions; corrected always preferred); Reitsma & Pollard 2003 (horizontal errors seen more easily than vertical; added acceleration more than deceleration); Kimodo docs (toe <0.05 m on this and next frame = contact; >0.2 m/s = skate).
M1: penetrate/float in mm, tolerance 5 mm. M2,M3: skate = foot moves >2.5 cm per frame-pair while height <5 cm, share of frames. M5: contact = summed force >5% body weight; phases <0.1 s dropped; skate = mean horizontal foot speed in contact, m/s. M4: PFC formula. M6: people barely see slight foot float.
M8 (50% acceptance): release speed +48% / -25.8% overarm, -14% underarm; whole motion speed: slower to -34.7/-38.8%, faster +24.8% overarm, +14.2% underarm.
M9: light lifts (25% effort) with no weight not noticed; heavy ones noticed >75%.
O4: ROM limit tolerance 15 deg; bone length error scale 0.40; score = 100(1-0.5 freq-0.3 sev-0.2 persistence).
