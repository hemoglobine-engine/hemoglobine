---
name: hemoglobine-verify
description: Prove that a change of a Hemoglobine game works, by computation on the files first and then in the running game, in seconds and without playing it by hand. Use after any change of a level or of something that a player can see, hear or feel, before you call it done, when somebody reports that something looks or behaves wrong, and whenever you are about to take a screenshot of a game.
---

# Proving a change

## Offline verification

For compile and asset checks on the engine, see `docs/engine-checkpoints.md`. The offline checker builds its own readers. It leaves input, picture quality, playback, hardware compatibility and timing unmeasured. To analyse a folder of existing timing captures, use `python3 -I tools/profile_pairs.py FOLDER`. The runtime procedure below starts a game.

## Runtime verification

Take the quickest way that can answer. The files know where each thing of a level stands, so ask them first. Ask the running game only for what the files cannot know, and take a picture only when the question is how something looks.

Never play a game in real time to reach a place, and never search a picture of the whole screen for a detail. The engine knows the answer as a number, and it can aim a camera at the detail.

## The order

1. `check_levels`. It computes from the files, in milliseconds and without a game: overlaps, things that float or sink or lie outside of the field, unknown kinds and wrong data. With `file` it takes only the levels that this file has a part in. If this answers the question, you are done.
2. `start_game`. It refuses while a level of the game has a fault. It builds only when the source is newer. The old build keeps answering until the new one is ready, so you can go on asking it. Never make a game or a copy of one to try something: check the project that is open.
3. Get to the moment. `run` with `until` plays minutes in seconds: `{"until":[{"value":"points","above":2}],"seconds":120}`. `play` presses keys, `click` clicks on a text or an object by its name. A game may have commands of its own that jump there: see the answer of `start_game`.
4. `check`, with all conditions in one call.
5. `look` only for a question of looks, at each changed thing alone. Send the looks together.
6. Report what each check measured. A failed check is a result: find the cause, and begin again at 1.

## Faults in the levels

A line such as `FAIL overlap: Crate 26 stands 0.3 m deep in Pillar 6, and 0.05 m is allowed (level.json) [can be repaired]` names the rule, the object with its number, what was measured, what is allowed, the file, and if the engine can repair it. New faults come with the next answer of any tool, also for a level that you change inside of the running game and have not saved.

`repair_levels` mends all faults marked with `can be repaired` together, saves once, checks again and names each fault that is left. With `dry_run` it lists each change and saves nothing. Call it first with `dry_run` when a thing may stand where it does on purpose. A fault with `a person must decide` has no repair: mend its cause when the task says how, or name it to the person.

Repair the cause. Nobody can mark a fault as accepted. Do not make a tolerance in `rules.json` or `kinds.json` larger to silence it: a person decides that.

## Rules of one game

`rules.json` beside the levels says what must be true in this game, and `check_levels` proves it from then on, also after the changes of others. Write the rule when you make the level:

```json
{
  "walker": {"radius": 0.25, "height": 1.7, "step_height": 0.4},
  "rules": [
    {"rule": "reach", "from": "PlayerStart", "to": "Gem", "within": 0.8},
    {"rule": "count", "of": "Gem", "at_least": 1}
  ]
}
```

`reach`: a walker of this size gets from a `from` to each `to`. `count`: there are `at_least` and `at_most` so many objects of this kind. `budget`: the most `triangles` of placed models and the most `lamps` of a level. Without it the standard budget counts: 1,048,576 triangles and 1,024 lamps. There are no other rules yet.

## Turning a wish into checks

| The change | The checks |
|---|---|
| A thing of the level stands somewhere else | `check_levels` |
| A new object stands at the door | `{"object":"Lamp 3","visible":true,"min_pixels":400}`, `{"object":"Lamp 3","near":"Door","within":2}` |
| It must not touch the wall | `{"object":"Lamp 3","apart_from":"Wall 8"}` |
| The menu got a new button | `{"text":"Continue","shown":true}`, `{"clean_text":true}` for overlaps and cut words |
| The figure falls and stands on the ground | `run` with `until` on its place, then `{"object":"Player","at":[0,0,6],"within":0.2}` |
| Damage takes health away | `play` the attack, then `{"value":"health","below":100}` |
| There are 12 enemies | `{"object":"enemy","count":12}` |
| Nothing broke | `{"no_errors":true}` |

`visible` counts pixels that the player really sees. An answer such as `0 pixels visible, covered by Wall 8` names the cause.

## Looking

- `{"object":"Guard"}` fills the picture with the guard, seen from the eye of the player.
- `from` takes Front, Back, Left, Right, Above and Around. `alone` hides everything else.
- `{"with_interface":true}` gives what the player sees. Add `area` to zoom into a corner in full detail.
- `remember` keeps a picture, and `compare_with` says later how many pixels changed and where. Use it to prove that a change left the rest as it was.
- A look stops nothing and moves nothing for the player. Ask for six sides at once.

## Traps

- An answer with `NOTE: this game is older than its source` does not show your change. Call `start_game`.
- Shaders and data files need no new start.
- `set_object`, `set_camera` and `set_rendering` are for trying. They change no file. The engine holds the object where you put it, whatever the game does, until `set_object` with `free` gives it back.
- Another agent may use the same game. `games` says who started what, and `start_game` always gives you a game of your own.
- `hold` stops the clock while you look at a moment. Let it go on afterwards.
