# Animation compendium

## Always load

Read this page, then [core/laws.md](core/laws.md) and [core/workflow.md](core/workflow.md), in order. `python3 read.py` prints all three.

## Load for the task

For implementation, combine matching rows and read prerequisites once. For a single question, go straight to the relevant rule. Follow its cross-references, limits and exceptions.

| Task | Open in order | Reference code |
|---|---|---|
| Diagnose a fault | [Symptoms](chapters/14-symptoms.md) first, then the named rule | [Checks](code/check.py) |
| Biped or recorded clips | [Time](chapters/03-time-and-blending.md) → [Rig](chapters/04-rig.md) → [Feet](chapters/05-feet.md) | [Measure](code/measure.py) · [IK](code/ik.py) |
| Stand or walk | [Walk](chapters/06-walk.md) | [Walk](code/walk.py) |
| Start, stop, turn, curve, slope or stairs | [Walk](chapters/06-walk.md) → [Transitions](chapters/08-start-stop-turn-slope-stairs.md) | [Walk](code/walk.py) |
| Run | [Run](chapters/07-run.md) → [Transitions](chapters/08-start-stop-turn-slope-stairs.md) | [Run](code/run.py) |
| Jump, land, trip, fall or get up | [Jump](chapters/09-jump-land-trip-fall-getup.md) → [Poses](chapters/11-poses-and-timing.md) | |
| Gaze, breath, reach, throw, strike, hit or lift | [Upper body](chapters/10-upper-body.md) → [Poses](chapters/11-poses-and-timing.md) | [IK](code/ik.py) |
| Acting, mood, weight or motion without a table | [Poses](chapters/11-poses-and-timing.md) | |
| Grasp, pinch, carry or release | [Hands](chapters/15-hands-and-holding.md) → [Upper body](chapters/10-upper-body.md) | [Hand](code/hand.py) · [Checks](code/check_hands.py) |
| Doors, knobs, wheels, buttons or levers | [Hands](chapters/15-hands-and-holding.md) → [Use](chapters/16-doors-wheels-buttons.md) → [Upper body](chapters/10-upper-body.md) | [Hand](code/hand.py) · [Use](code/use.py) · [Examples](code/demo_hands.py) |
| First-person camera, arms or weapon | [Hands](chapters/15-hands-and-holding.md) → [Use](chapters/16-doors-wheels-buttons.md) → [View](chapters/17-first-person.md) → [Upper body](chapters/10-upper-body.md) | [View](code/view.py) · [Hand](code/hand.py) · [Use](code/use.py) |
| Animals, chains, tails, hair or ragdolls | [Animals](chapters/12-animals-chains-ragdolls.md) → [Time](chapters/03-time-and-blending.md) → [Feet](chapters/05-feet.md). Add [Rig](chapters/04-rig.md) for legs. | |

## Look up a specific rule

With the core already loaded, run `python3 read.py --lookup HAND-8 GATE-37` for the exact rule and threshold. Use [REFERENCE.md](REFERENCE.md) for examples, data, sources and known gaps.
