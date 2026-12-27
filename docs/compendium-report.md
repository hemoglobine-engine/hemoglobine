# Dwar animation checkpoint

**201 of 208 sources have current builds on the Hemoglobine integration branch.** This includes 141 of 148 human sources and all 60 animal sources. Across speed and side variants, 227 of 234 stored outputs have current records. Each source can produce several clips for different speeds or directions. A build counts only when every variant has current source records. The separate examples stay outside Dwar coverage. The playback evidence and unresolved issues are tracked separately.

## What changed and why

| Feature | Effect in Dwar |
|---|---|
| Animal locomotion and actions | All 60 animal sources have builds. The hare switches from diagonal trot to rotary gallop at the higher speeds. The bear can shift its weight onto its hind paws, rear up and strike on the game’s damage cue. Only the striking arm overrides a moving gait. |
| Riding and passenger aim | Both hands track the controls. Bicycle feet follow the crank. The motorcyclist can rise over the pegs. A seated passenger can aim to either side without moving the shoes off their targets. |
| Signals and small gestures | Surrender, stop, pointing, guards, a head scan, speech, shouting, smoking and adjustments use the actor’s own landmarks. The measured cuff contact stays within 0.022 mm. |
| Paired actions | The shove and fall now share one timeline. The first partner checks found a hand penetrating another body by 109.6 mm during the rear restraint. Fitting the hand to the moving partner reduced that to 1.864 mm. |
| Injuries and support | Pressing a wound, treatment, a side fall and the passive drag and carry poses use real support contacts. The carried pose has a separate shoulder test because the foot-only checker interprets the passenger as falling. |
| Existing traversal and tools | Walking, running, braking, turning, crouching, crawling, climbing, vaults and tool handling retain their original measurement checks. The two vaults kept wrist drift below 1.3 mm. |
| Water and fishing | Swimming and treading water have their own body support. Five rod actions cover waiting, casting, setting the hook, reeling and fighting a fish. The reel follows the actual grip. Both hands remain on the rod through the final key. |
| Archery and disarming | Bow draw ends on the exact starting pose for release. The string reaches the cheek. The two sides of a disarm agree on when hands meet and when possession changes. |
| Boarding and climbing | Entry and exit track the door and wheel. Mounting uses the seat and controls. The slope has fixed palm and toe prints and no longer borrows the ladder grip. |
| Ground work | Picking up, gathering, setting a trap, cooking and cutting wire follow the measured contact positions. Rolling and opening a bedroll use their two different game clocks. |

## Verification boundaries

Motion comes from the supplied animation compendium. The engine and Dwar provide geometry, interaction points, speed requests and event times. No in-game test has been run. The local integration branches are `codex/compendium-all` for Hemoglobine and `codex/compendium-capture-01a2af90` for Dwar. The main checkouts were left untouched.

The original checker results remain visible even where a separate physical measurement explains a failure. The carried passenger still fails the original free-fall test. The supporting shoulder has 0.00012 mm separation and the pair’s combined balance margin is 42.24 mm in the measured reference stance. Some hand capsule warnings come from continuous finger webbing. Mesh crossings between separate digits are counted independently. Hip folds, high-speed braking, downhill travel, moving goose grazing, fall clearance and rifle gaze timing still need review.

## Remaining original work

Seven original sources remain in progress. These are sorting, digging, both throws, the two active hauling motions and hiding a body. The separate consumer check resolves 108 of 123 Dwar human requests. Six declared substitutes still need dedicated work on kneeling speech, snare restraint, healing, downed rifle, pistol reload and prone transitions. Three previous substitutes now have dedicated clips. The reverse clock check matched every rise key, but the prone handoff requires a face-down endpoint. The two inventories count different things and overlap.

## Backlog of new ideas

- Draw the measured vault wall in review sheets so the edge clearance is visible.
- Show complete partner meshes side by side on the same playback timeline.

[Measurements and reproduction steps](compendium.md)
