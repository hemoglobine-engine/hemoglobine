# Dwar animation checkpoint

**181 of 208 sources have current builds on the Hemoglobine integration branch.** This includes 121 of 148 human sources and all 60 animal sources. Across speed and side variants, 207 of 234 stored outputs have current records. Each source can produce several clips for different speeds or directions. A build counts only when every variant has current source records. The separate examples stay outside Dwar coverage. The playback evidence and unresolved issues are tracked separately.

## What changed and why

| Feature | Effect in Dwar |
|---|---|
| Animal locomotion and actions | All 60 animal sources have builds. The hare switches from diagonal trot to rotary gallop at the higher speeds. The bear can shift its weight onto its hind paws, rear up and strike on the game’s damage cue. Only the striking arm overrides a moving gait. |
| Riding and passenger aim | Both hands track the controls. Bicycle feet follow the crank. The motorcyclist can rise over the pegs. A seated passenger can aim to either side without moving the shoes off their targets. |
| Signals and small gestures | Surrender, stop, pointing, guards, a head scan, speech, shouting, smoking and adjustments use the actor’s own landmarks. The measured cuff contact stays within 0.022 mm. |
| Paired actions | The shove and fall now share one timeline. The first partner checks found a hand penetrating another body by 109.6 mm during the rear restraint. Fitting the hand to the moving partner reduced that to 1.864 mm. |
| Injuries and support | Pressing a wound, treatment, a side fall and the passive drag and carry poses use real support contacts. The carried pose has a separate shoulder test because the foot-only checker interprets the passenger as falling. |
| Existing traversal and tools | Walking, running, braking, turning, crouching, crawling, climbing, vaults and tool handling retain their original measurement checks. The two vaults kept wrist drift below 1.3 mm. |

## Verification boundaries

Motion comes from the supplied animation compendium. The engine and Dwar provide geometry, interaction points, speed requests and event times. No in-game test has been run. The local integration branches are `codex/compendium-all` for Hemoglobine and `codex/compendium-capture-01a2af90` for Dwar. The main checkouts were left untouched.

The original checker results remain visible even where a separate physical measurement explains a failure. The carried passenger still fails the original free-fall test. The supporting shoulder has 0.00012 mm separation and the pair’s combined balance margin is 42.24 mm in the measured reference stance. Some hand capsule warnings come from continuous finger webbing. Mesh crossings between separate digits are counted independently. Hip folds, high-speed braking, downhill travel, moving goose grazing, fall clearance and rifle gaze timing still need review.

## Remaining original work

The 27 outstanding sources cover boarding, mounting, fishing, swimming, carrying and dragging, disarming, projectile and bow actions, ammunition, sorting, recovery, and work with tools. Dwar also labels nine motion requests as stand-ins. Those are tracked separately so that an existing alias cannot inflate the number of distinct builds.

## Backlog of new ideas

- Draw the measured vault wall in review sheets so the edge clearance is visible.
- Show complete partner meshes side by side on the same playback timeline.

[Measurements and reproduction steps](compendium.md)
