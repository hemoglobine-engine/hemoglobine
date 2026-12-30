---
name: hemoglobine
description: Work on the Hemoglobine engine, its samples or a game made with it. Use for any task that touches `.blood` files that import engine modules, Slang and Metal shaders of the engine, a level, a model, or a running game. Says which tool of the `hemoglobine` MCP server answers which question, and the rules that code of the engine follows.
---

# Working with Hemoglobine

Hemoglobine is a game engine in Blood for macOS. The MCP server `hemoglobine` reaches all of it: the documents, the compiler, the running games. Follow the skill `blood` for the language itself.

## Engine checkpoints

Use the scope of verification requested for this project. The offline path is documented in `docs/engine-checkpoints.md`. It validates both shader targets, the module table, level data, recordings and model payloads. `tools/pack_shaders.sh` runs the standalone shader compiler. `tools/checkpoint.sh` launches games even with no visible window.

## Which tool answers what

| You want to know | Call |
|---|---|
| Is there a module for this? | `modules` with `find` |
| What are its calls? | `reference` with `modules`, or with `find` for one name |
| How do the parts work together? | `guide`, first without arguments, then `page` and `section` |
| Does my code compile? | `check_code`, after each change. It takes under a second |
| Are the levels right? | `check_levels`, first after each change of a level, its kinds or its models. It needs no game and takes milliseconds |
| How do I mend the faults of a level? | `repair_levels` for those marked with `can be repaired`, first with `dry_run` to see each change. It names what is left, and there a person decides |
| Does my change work? | `check_levels`, then `start_game` and `check` for what the files cannot know, and `look` only for a question of looks. See the skill `hemoglobine-verify` |
| How do I change a level? | `place`, with what a thing stands on, against, beside or between. `edit_level` takes meters and degrees, for what no relation says and for numbers that the person gives |
| How do I change what happens in a game? | `read_rules`, then `write_rules`. A number is a name in `numbers.json`, and `solve_number` finds it for a goal of the person |
| What does the person want? | `goals`. `propose_goal` offers one, and only the person accepts it |
| The engine lacks a system | `request_system`. The person decides |
| What is slow? | `profile` |
| What does the game hold now? | `values`, `find`, `texts`, `log` |
| What does the person see and mean by "this"? | `editor` with `state` or `look`. It says what they have open and selected |

If the server is not there, `tools/agent_server.sh` starts it, and `tools/reference.py`, `tools/modules.py` and `docs/` hold the same knowledge.

## The editor

The `editor` tool can show the running game and open supported panels. Leave the person’s selection alone unless a view is needed. Use `own` for an editor session without a window. Ask the game for its state directly. Project creation, manual level changes, asset approvals and other actions listed in `docs/harness.md` require a person in the editor.

## Rules

- Look for a module before you write anything. The engine has more than 130, and a second version of one is a mistake.
- A module uses only the modules that stand above it in the tables of `docs/modules.md`. There is no engine object, no callback into the game, and only `platform` talks to macOS. `check_modules` proves it.
- The game owns its loop. It calls the modules; they never call it.
- Rules of a game have no picture in them, so that tests can play them. The picture reads the state of the rules.
- Units are meters, seconds and degrees. Y points up.
- In the main loop, call `app.publish(name, value)` for each number that matters and `app.label(instance, name)` for each object that matters. Checks find them by these names. Both cost nothing while no agent is connected.
- A value that somebody tunes belongs into a data file. The game loads it again while it runs, like the shaders.

## Before you say that it is done

`check_code`, `lint_code`, `run_tests` for the files that you changed, `check_levels` for a change of a level or of what it is made of, `check_modules` for a change in the engine, and a `check` in the running game for everything that a player can see or feel and the files cannot know. These calls overlap, so send them together.
