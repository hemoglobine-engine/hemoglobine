# Hemoglobine animation checkpoint

**137 of 208 animation sources have current builds for every variant.** That covers 88 of 148 human sources and 49 of 60 animal sources. Across three offline verification runs, all 160 current clips and their source records matched a rebuilt copy byte for byte. The remaining 71 sources still use the previous animation system. Two separate examples sit outside these counts.

The supplied animation compendium governs motion. The engine supplies measured rigs, joint limits, scene targets and prop dimensions. A matching build establishes reproducibility. Some skin and motion checks remain open. Gameplay has not been verified.

## What changed and why

| Feature | Why it matters |
|---|---|
| Walking, running, turns, stops, crouching and crawling | Foot contacts, stride timing and reach follow the body through changes of pace and direction. |
| Rope and ladder climbing, low and high vaults | Hands anchor to measured surfaces. Wrist drift stayed below 1.3 mm in both vaults. The largest measured intrusion into the edge was 0.011 mm. |
| Weapon handling, tool use, hands on hips and restrained hands | Each hand follows its prop or contact site. Measured palm spacing removed the overlap between the two restrained hands. |
| Kneeling, shoving, falling and recovery | The kneeling pose keeps the working palm on target and cleared the hip fold in all 1,350 sampled poses. Shove and reaction share the same contact window. |
| Animal gaits, feeding, flight, swimming and falls | Each rig uses its own contacts. The bear now falls forward from its walk. The deer keeps its physical poses through impact without the shin crossing the spine. |

## Open checks

- Finger capsules still overlap by up to 5.25 mm near the webbing. The closing hand checks detected no crossing between distinct digits. Hip skin still folds on some vault and movement frames.
- The hardest brake, downhill pelvis measurements and moving goose graze need further work. The rifle reload still has three warnings for gaze arriving too late. The forward and backward human fall probes still measure some skin below the floor.
- The game schedules the shove for 1.10 s and the reaction for 2.05 s. Both clips last 2.30 s. The bird hop has 0.22 s scheduled for 0.37 s of motion. The paired checks use measured sites and partial surfaces. Full partner mesh contact and live timing remain unverified.

The integrated work is on `codex/compendium-all`. This work did not edit the main checkout or change the game’s engine pin. No game was launched.

## Backlog

**Remaining original scope** includes 60 human actions covering gestures, partner interactions, travel, tools and weapons. The 11 animal sources are bear rear, stance and swipe, deer rest, goose bathing, honking, preening, resting and swimming, and hare rest and trot variants.

**New ideas, left unimplemented**

- Draw the measured vault wall in the review sheets so a reviewer can see the edge clearance directly.
- Show both complete partner meshes on one offline timeline so a reviewer can inspect shove and shield contacts from either side.

[Measurement notes and reproduction steps](compendium.md)
