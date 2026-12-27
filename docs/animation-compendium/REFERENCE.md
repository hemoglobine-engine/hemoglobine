# Reference files

## Retrieve a rule

Run from the unzipped compendium. [read.py](read.py) reads the chapters directly. It requires only Python 3.8 or later.

| Need | Command |
|---|---|
| Entry point and both core files | `python3 read.py` |
| Core plus one rule and its check | `python3 read.py HAND-8 GATE-37` |
| Only the requested rules, after loading the core | `python3 read.py --lookup FEET-1 FEET-6 GATE-05` |
| Both conditions for a shared gate | `python3 read.py --lookup GATE-06` |
| Complete chapter including introductory constraints | `python3 read.py --lookup VIEW` |

Use the table in [START-HERE.md](START-HERE.md) for prerequisites. Lookups return the named text only. For example, a first-person grip still requires the hand and interaction rules.

## How to read a rule

| Word | Meaning |
|---|---|
| DO | must be done |
| NEVER | must not be done |
| VALUE | measured numbers. `a ± b` = average and standard deviation between people |
| CHECK | how to test it. `GATE-01` to `22` are lines of `code/check.py`, `GATE-31` to `45` of `code/check_hands.py` |
| IF BROKEN YOU SEE | what a person sees when the rule is broken |
| LIMIT | where the rule or the number ends |
| SOURCE | where it comes from. `[F22]` is a line of `SOURCES.md` |
| NO SOURCE | nothing was found. The number is a decision, not a fact |

Ids: `AXES` chapter 01, `WORK` 02, `TIME` 03, `RIG` 04, `FEET` 05, `WALK` 06, `RUN` 07, `MOVE` 08, `JUMP` 09, `UPPER` 10, `POSE` 11, `BEAST` 12, `CHECK` and `GATE` 13, `FIX` 14, `HAND` 15, `USE` 16, `VIEW` 17.

## Code and data

Run examples from the compendium root. The demo files show how to format recordings. For acceptance use positions captured from the running program.

| Need | File or command |
|---|---|
| Joint geometry and two-bone IK | [measure.py](code/measure.py) · [ik.py](code/ik.py) |
| Stand, walk, turn, stop and run | [walk.py](code/walk.py) · [run.py](code/run.py) · [demo.py](code/demo.py) |
| Walking example | `python3 code/demo.py walk 1.3 walk.json && python3 code/check.py walk.json` |
| Running example | `python3 code/demo.py run 3.5 run.json && python3 code/check.py run.json` |
| Grip, interaction and first-person offsets | [hand.py](code/hand.py) · [use.py](code/use.py) · [view.py](code/view.py) |
| Cup, door, steering and weapon examples | [demo_hands.py](code/demo_hands.py) accepts `cup`, `pull`, `push`, `wheel`, `wheel2` or `gun` |
| Grip example | `python3 code/demo_hands.py cup cup.json && python3 code/check_hands.py cup.json` |
| Gate definitions and implementations | [Checks](chapters/13-checks.md) · [check.py](code/check.py) · [check_hands.py](code/check_hands.py) |

Read only the needed dataset in [tables/human.json](tables/human.json). For example, `python3 -c 'import json; print(json.load(open("tables/human.json"))["walk_3"]["scalars"])'` prints the scalar measurements for the third walking speed.

| Motion | Dataset keys |
|---|---|
| Walking | `walk_1` through `walk_5`, `toe_walk`, `heel_walk` |
| Running | `run_25`, `run_35`, `run_45` |
| Stairs | `stairs_up`, `stairs_down` |
| Level and slopes | `level_up`, `level_down`, `slope_7.5_up`, `slope_7.5_down`, `slope_10_up`, `slope_10_down` |

## Sources and gaps

Look up a citation ID in [SOURCES.md](SOURCES.md). When a chapter marks a gap or you need a further measurement, open the relevant note.

| Topic | Notes |
|---|---|
| Locomotion | [Walking](notes/01-walking.md) · [Running and jumping](notes/02-running-jumping.md) · [Animals](notes/03-animals.md) |
| Solvers | [Feet and IK](notes/04-feet-ik.md) · [Blending](notes/05-blending-math.md) · [Procedural systems](notes/07-procedural-systems.md) |
| Character | [Rig and skin](notes/10-rigs-skinning.md) · [Upper body](notes/09-upper-body-actions.md) · [Hands and first person](notes/13-hands-first-person.md) |
| Evaluation | [Perception](notes/06-perception-metrics.md) · [Craft](notes/08-craft.md) · [AI agents](notes/11-ai-agents.md) |
| Additional sources | [Direct reading](notes/00-own-reading.md) · [Gaps](notes/12-gaps.md) |

## What this book does not have

Walk and run are two programs: the change between them is a rule without code (MOVE-6). Hard braking, cuts, jumps, falls and all actions of chapters 09 to 12 are tables and rules without code. Hands: no measured angles for the thumb round a bar and for a pinch, no measured time for opening a door, for a reload or from hip to aim. Knob, push plate, sliding door, reload and ladder are rules without code. The run is a little crouched (RUN-10). Each chapter names its own gaps with NO SOURCE.

## Preservation check

The 17 chapters, 11 Python references, 14 notes, bibliography and dataset retain their original paths and bytes. The [previous entry page](audit/START-HERE.original.txt) is an archival copy. Use the new [entry point](START-HERE.md) for loading instructions.

Run `shasum -a 256 -c audit/SHA256SUMS` from the compendium root to check all 45 original files against the [source hashes](audit/SHA256SUMS).
