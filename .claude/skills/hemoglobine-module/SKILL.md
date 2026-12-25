---
name: hemoglobine-module
description: Add or change a module of the Hemoglobine engine itself. Use when a task touches `modules/`, `shaders/` or `docs/modules.md`, or when a game needs something that no module does yet.
---

# A module of the engine

Read the rules at the top of `docs/modules.md` before the first line. They decide where code belongs.

1. `modules` with `find`: is this a new concern, or a missing call of a module that is there? Prefer the second.
2. A module has one concern, one folder `modules/GROUP/NAME`, and the namespace `NAME`. The name must not be one of Blood's own packages.
3. It takes what it needs as parameters and gives back values. It keeps no global state, knows no game, and never waits.
4. Put it into the table at a place below everything that it uses. The column Uses names exactly what the code uses. The table of the folders names it too.
5. Tests stand beside the code in `NAME_tests.blood`. They measure behaviour, not the shape of the code.
6. A module with a picture gets a place in a sample, so that `start_game` and `look` can show it.
7. An agent must be able to do what a person can do with it. If the module is something that people edit or steer, give it commands of the harness, as `level_commands` does for `level_editor`. `docs/harness.md` says how.

Done means: `check_code`, `lint_code`, `check_modules`, `run_tests` on the tests of the module, and `check` and `look` in the sample that shows it.
