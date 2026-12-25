---
name: hemoglobine-verify
description: Prove that a change works in a running Hemoglobine game, in seconds and without playing it by hand. Use after any change that a player can see, hear or feel, before you call it done, when somebody reports that something looks or behaves wrong, and whenever you are about to take a screenshot of a game.
---

# Proving a change in the running game

Never play a game in real time to reach a place, and never search a picture of the whole screen for a detail. The engine knows the answer as a number, and it can aim a camera at the detail.

## The order

1. `start_game`. It builds only when the source is newer. The old build keeps answering until the new one is ready, so you can go on asking it.
2. Get to the moment. `run` with `until` plays minutes in seconds: `{"until":[{"value":"points","above":2}],"seconds":120}`. `play` presses keys, `click` clicks on a text or an object by its name. A game may have commands of its own that jump there: see the answer of `start_game`.
3. `check`, with all conditions in one call.
4. `look` at each changed thing alone. Send the looks together.
5. Report what each check measured. A failed check is a result: find the cause, and begin again at 1.

## Turning a wish into checks

| The change | The checks |
|---|---|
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
