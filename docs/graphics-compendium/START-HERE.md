# Graphics compendium

This guide is about the look of a first-person place: its scale, surfaces, light, nature, effects and interface. It was made by studying 23 published pictures of the game Queen’s Domain. Use it to design a different place with a related sense of scale, texture and light. The pictures are not stored here. Each one has a [written study](SOURCES.md#studies) with measured display colours and a link to the publisher.

For a quick start read [the tide gauge](examples/tide-gauge.md), a worked brief.

## Always load

Read this page, then [core/direction.md](core/direction.md) and [core/review.md](core/review.md), in order. From the root of the repository `python3 docs/graphics-compendium/read.py` prints all three.

1. [Art direction](core/direction.md) has the working rules and says what may change.
2. [Review procedure](core/review.md) describes captures, acceptance and revision.

## Load for the task

| Task | Chapter | Studies |
|---|---|---|
| Design a route, cliff, skyline or vista | [Space](chapters/01-space.md) | 01–06 |
| Build architecture, props, UVs or materials | [Surfaces](chapters/02-surfaces.md) | 02, 07, 08, 13, 15, 17 |
| Light a site, tune fog or colour | [Light](chapters/03-light.md) | 01, 03–06, 09–12 |
| Make foliage, water and sky | [Nature](chapters/04-nature.md) | 01, 03, 04, 11 |
| Direct figures, weapons and first-person framing | [Subjects](chapters/05-subjects.md) | 10, 13–18, 22 |
| Render spells, movement effects and deliberate pixels | [Effects](chapters/06-effects.md) | 08, 11, 17–19, 22, 23 |
| Design a HUD, inventory or dialogue box | [Interface](chapters/07-interface.md) | 06, 20, 21 |
| Find a failure or approve a revision | [Checks](chapters/08-checks.md) | Compare matched views |
| Find the setting of this engine for a rule | [In this engine](REFERENCE.md#in-this-engine) | |

For the movement of figures and hands use the [animation compendium](../animation-compendium/START-HERE.md).

## Look up a specific rule

`python3 docs/graphics-compendium/read.py --lookup SURF-2 LIGHT-3` prints only these rules. `STUDY-08` prints a study with its measurements, `LIGHT` a whole chapter, and `--list` all rules.

## Change a rule

Every rule is a proposal. Write the choices of your project into a copy of [the brief](examples/brief.md) before production. To adapt a rule, keep its ID, write down the reason and replace its check. Keep the observation as it is, or attach new evidence. A colour measured in a picture is a display colour. Do not use it as the colour of a material.

[Evidence and limits](REFERENCE.md) · [Sources and studies](SOURCES.md) · [Tools](tools/README.md) · [Starting values](data/trials.json)
