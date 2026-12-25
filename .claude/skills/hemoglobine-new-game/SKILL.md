---
name: hemoglobine-new-game
description: Make a new game on the Hemoglobine engine, from an idea to something that a person can play. Use when somebody asks for a game, a prototype or a new sample.
---

# A new game

1. Say the game in three sentences: what the player does, what stands in the way, how it ends. Decide the rest yourself unless a choice would change the whole game.
2. Read `guide` with `page` `start`. Then call `modules` with `find` once for each part of the game, all at once: movement, camera, items, enemies, menus, sound, saves. Take what is there.
3. `new_game` with a `title`, and a `folder` outside of the engine if it should not lie beside the current one. `name` sets the package; without it, the package is made from the title. It copies the starter: a figure that moves, a menu, settings, a save slot, and an `.mcp.json`, so that an agent in the new folder has these tools too. The game holds the engine at its last commit, without changes that are not committed. Then call `open_folder` with the `folder` of the game.
4. Write the rules in files without a picture, with tests beside them (`rules_tests.blood`). `run_tests` plays them.
5. Write the picture and the input. Call `app.label` for each thing with a role and `app.publish` for each number of the rules.
6. After each step: `check_code`, `start_game`, `check`, `look`. See the skill `hemoglobine-verify`.
7. Play it to its end with `run`, `play` and `until`, once to win and once to lose.
8. Show it to the person with `start_game` and `window` true. `make_app` packs it for others.

A first version is small and whole: it begins, it can be won and lost, and it begins again. Shapes without a file (`guide` with `page` `picture`) are enough for it.
