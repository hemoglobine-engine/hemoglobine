# Dwar animation report

**All 208 original animation sources are built on the Hemoglobine integration branch.** The Dwar integration checkout loads all 124 named human requests with zero unknown clips and zero stand-ins. This is build and offline playback coverage. Visual approval and release are separate.

| What is counted | Built | Why the counts differ |
|---|---:|---|
| Original sources | 208 / 208 | 148 human and 60 animal movements |
| Original outputs | 234 / 234 | Speed and side variants give 164 human and 70 animal clips |
| Additional Dwar outputs | 10 / 10 | Nine dedicated replacements and one transition between kneeling and crouching |
| Installed production clips | 244 / 244 | Each of the 174 human and 70 animal files has a matching solved source record and a byte-identical rebuild |
| Named human requests | 124 / 124 | Dwar selects these explicitly. Its locomotion graph and animal graphs also use the library. |

The running demonstration and the first-person rifle reload were built and checked separately. They stay outside the third-person library. That is why the module inventory lists two unstored examples.

## What changed for the player

| Feature | What it fixes |
|---|---|
| Movement and stopping | The hero can reverse direction with planted steps. Run starts preserve the arm swing. Sprint braking rolls over the front of the shoe and keeps the requested stop timing. |
| Falling, recovering and crawling | Getting off the back and rising from prone use different supports. The character can leave the ground on one knee, move into a crouch or crawl, and return to standing without sliding back to the old position. |
| Hands, weapons and equipment | A downed rifle and pistol reload now have their own grips. The magazine changes hands on the fitted model. Bow draw meets release at the same pose. Each fishing action follows the rod and reel. |
| Two-person actions | Shoving, restraining, disarming, dragging and carrying use the moving partner's contact points. A one-sided reach could previously miss the other person by more than 40 cm during a drag. |
| Work, treatment and gestures | Sorting, digging, gathering, hiding a body, setting a snare, cooking, treating a wound, throwing and handling a bedroll have distinct movements. Kneeling speech and snare restraint have their own timing. |
| Traversal, water and vehicles | The slope uses palm and toe contacts. Vaults keep the hands on the obstacle. Swimming uses water support, passengers keep their shoes planted and bicycle feet follow the crank. |
| Animals | The hare changes gait with speed. A bear can rear or swipe while the other paws support it. A grazing goose can reach the grass as it walks. Birds and fish use the animal measurements in chapter 12. |

## What the measurements show

- Eight controller sequences passed all 200 body checks across 15,840 poses at 60 and 300 Hz. The largest foot slide was 3.6 mm. In a 180° reversal the planted shoe turned at most 0.016°. The controller followed its original path.
- At 6 and 7.35 m/s the sprint corrections removed the measured ankle, knee and wrist hitches. Both speeds passed the original body and hand checks at 120 and 300 Hz.
- Walking and grazing geese kept their feet within 0.92 mm of the planted position across 15 paired captures.
- Crouch foot slide fell from 76.8 mm to 3.0 mm. The Compendium allows 5 mm. A toe that moved 171 mm while getting up now moves 3.8 mm.
- Two elbow hitches during recovery fell from 2.85 to 0.16 m/s and from 0.65 to 0.12 m/s in one-frame speed change. All 23 fitted recovery routes passed their body and hand checks.
- All 244 outputs have offline playback evidence covering 850,728 samples across 342,410 human and 508,318 animal poses. The human hand meshes were also checked at 374,717 poses. No separate fingers crossed and no held prop failed its mesh check.

## What remains visible in the checks

**Six raw support failures** remain in the human library. The foot-based check interprets carrying, rolling after a shove, vehicle entry and exit, swimming and treading water as free fall. The [support measurements](compendium.md#full-body-support-where-neither-shoe-is-on-the-ground) check the shoulder, floor, seat or water in each case.

**The extra finger capsule check flags all 174 human clips.** The full-line check located 2,243,659 lines inside continuous webbing and left 3,747 inconclusive. A separate local check found all 3,747 inside the skin in both the rest and moving poses. Same-side folds in the hip mesh are also recorded.

**The original checkers reported 26 warnings** about knee swing, pelvis movement, limp timing and gaze. Ten point-contact scenes have no solid object for the trunk check. The fitted hero also reaches 81.29° of stance knee bend at 4.552 m/s. Review how low the run looks during play.

On ramps and stairs, both bodies pass the foot and joint checks. All eight descent captures retain the flat-walk pelvis-height failure. The body travels downhill during the interval the checker expects it to rise. The full terrain results remain separate from the stored-clip totals.

## Delivery

The local branches are `codex/compendium-all` in Hemoglobine and `codex/compendium-capture-01a2af90` in Dwar. The engine revision selected by Dwar is recorded in its `tools/engine.version`. No game was launched. Only play can establish how movement reads with the camera, clothing, real obstacles and changing terrain. The main checkouts were left untouched.

## Backlog of new ideas

- Draw the measured vault wall in review sheets so the edge clearance is visible.
- Show both partners' complete meshes side by side on the same playback timeline.

[Measurements and reproduction steps](compendium.md)
