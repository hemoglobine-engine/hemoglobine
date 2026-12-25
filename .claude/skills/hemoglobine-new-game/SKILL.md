---
name: hemoglobine-new-game
description: Make a new game on the Hemoglobine engine, from an idea to something that a person can play. Use when somebody asks for a game, a prototype or a new sample.
---

# A new game

1. Say the game in three sentences: what the player does, what stands in the way, how it ends. Decide the rest yourself unless a choice would change the whole game.
2. Read `guide` with `page` `start`. Then call `modules` with `find` once for each part of the game, all at once: movement, camera, items, enemies, menus, sound, saves. Take what is there.
3. Only a person makes a game: they press New project in the editor. No agent has a tool for it, and you make no game to try something. The game lies beside the engine, holds the engine at its last commit, and begins as the starter: a ball that rolls, jumps and takes coins. `open_folder` follows the person to it.
4. Ask the person for the goals, or offer them with `propose_goal`: a sentence, a measure and a bound, such as a jump that clears a gap of 2 m. Only what the person accepts on the page Goals counts.
5. Write the rules with `write_rules`, after `read_rules`. They hold no service and no number except 0 and 1. Give each other number a name with its unit, and let `solve_number` find its value for a goal. The engine owns the window, the menu, the saves, the camera and the frame. What the player needs and no module does is a `request_system`.
6. Build the level with `place`: say what a thing stands on, against, beside or between. After each step: `check_levels`, `start_game`, `check`, and `look` only for looks. See the skill `hemoglobine-verify`.
7. Play it to its end with `run`, `play` and `until`, once to win and once to lose.
8. Show it to the person with `start_game` and `window` true. `make_app` packs it for others.

A first version is small and whole: it begins, it can be won and lost, and it begins again. Shapes without a file (`guide` with `page` `picture`) are enough for it.
