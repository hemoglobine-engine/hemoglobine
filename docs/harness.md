# Agents and the running game

A person and an agent work on the same game at the same time. The person sets the goals and may type any number. An agent says what must be true, and the engine computes the number. Three parts make this work:

- The harness inside of each game (`application`, `harness`, `inspection`). Other programs send it commands while the game runs.
- The MCP server `apps/agent_server`. Agents reach the harness, the compiler and the documents through it.
- The editor `apps/game_editor`. It uses the same harness, so a person and an agent work on the same game at the same time.

## Start

`.mcp.json` names the server, so an agent that opens this repository or the folder of a game made in the editor has its tools at once. By hand:

```zsh
tools/agent_server.sh
```

The skills in `.claude/skills` say how to work with it: `hemoglobine`, `hemoglobine-verify`, `hemoglobine-new-game` and `hemoglobine-module`.

## Check levels without a game

What stands in a file needs no running game and no picture. `check_levels` reads the levels of the project and computes what is wrong, in the process of the MCP server:

```
FAIL  float: Wall 1 hangs 1.5 m above the ground, and 0.02 m is allowed (level.json) [can be repaired]
```

It finds objects that float, sink, overlap, stand twice at one place or outside of the field, unknown kinds and models, and broken numbers and rows. A placed model with a scale below 0.1 or above 10 in its width, height or depth is a fault too, also inside of a prefab, where its final scale in the level counts. Plain shapes can have any scale. Each lamp needs a placed model within 2 m, counted from the lamp to the nearest side of the box around the model. Plain shapes do not count, and the sun needs none. A character that names a clip that its file does not have is a fault too, and the fault lists the clips that exist. With a `terrain.json` beside the level, float and sink count from the sculpted height under the object. `kinds.json` beside the level says how large each kind is and what it looks like. `rules_game` reads the same file through `levels.KindTable`. `rules.json` holds what must be true in this game: `reach`, such as that the player gets to each gem, `count`, and `budget` for the most triangles and lamps of a level. Without a `budget` a level can have 1,048,576 triangles in its placed models and 1,024 lamps, and each report shows both counts. A walker goes over flat ground only.

An agent does not get past the checks in silence. `start_game` and the start of the editor refuse while a level has faults, each tool that changes a level answers with the new ones, and a hook of Claude Code checks each edit and the end of a turn. An agent ends only when the faults are mended or when its last message names them. A game that an agent starts from the shell is not stopped at its start, only at the next edit or end. A person starts a game all the same, and the page Problems of the editor shows the faults. Nobody can mark a fault as accepted. It counts until it is mended.

Each fault says if the engine can repair it or if a person must decide, and why. The tool `repair_levels`, the button **Repair all** on the page Problems and `tools/check_scenes.sh --repair` make the same repair:

| Fault | Repair |
|---|---|
| `float`, `sink` | the thing goes straight down or up until it stands |
| `overlap` | the thing at fault moves sideways by the shortest way, plus 1 cm. One that has sunk into what is below it goes up. When a large thing stands on a smaller one, the large one goes up |
| `field` | the thing moves back inside of the field |
| `scale` | the scale becomes 1 |
| `clip` | the name of the missing clip goes |
| missing models and kinds, twins, the rules of `rules.json`, budgets, lamps without a fixture | none. A person must decide |

What belongs to a prefab or stands by a relation is not moved, and the answer names it. A repair plans all changes together, saves once and checks again, and it leaves no fault that was not there before. A thing whose own repair does not help keeps its place, and the others are mended. While a fault hides a part of the level, such as a missing model or a prefab that nobody can read, or while a layer is not loaded, no thing is dropped or pushed, because it may stand on what is missing. With `dry_run`, or `--dry-run`, it lists each change with its old and its new value and saves nothing. A running game that edits the level makes the changes itself, so nothing that it has not saved is lost, and one undo takes the whole repair back. It does not save the repair while it holds other changes.

The page Problems shows the change below each fault with a button **Repair**, and **Changes** beside the line of a level lists what **Repair all** would do to it. Without a running game **Undo** and **Take back** in Problems restore the file as long as nobody else has changed it.

`tools/check_scenes.sh [FOLDER or FILE]` is the same for a build. Its exit code is 0 without a fault and 1 with one, and 2 when it cannot check. With `--repair` it counts what is left after the repair, and 2 also means that a level could not be repaired. `--repair --dry-run` ends with the code of the real repair. `--json` gives the changes and what is left as data.

`tools/edit_scenes.sh LEVEL.json [--dry-run] [--json] OPERATION [-- OPERATION]...` changes a level from the command line, without the editor and without a running game:

```
tools/edit_scenes.sh samples/flooded_ruin/level.json --dry-run move 49 0 0 2 -- turn 49 90
```

| Operation | What it does |
|---|---|
| `add ITEM X Y Z [NAME=VALUE]...` | adds a kind of `kinds.json`, a point, an area, a path, a lamp or another fixture at a place, and sets its properties |
| `remove ID` | takes a thing out of the level, with all that hangs on it, such as the parts of a prefab |
| `duplicate ID [DX DY DZ]` | makes a copy this far away, or in the east beside the thing |
| `rename ID NAME` | gives another name. The relations that name a point or an area follow |
| `move ID DX DY DZ`, `move-to ID X Y Z` | moves by a distance, or to a place |
| `turn ID DEGREES` | turns around the vertical axis |
| `resize ID SIZE`, `resize ID X Y Z` | sets the scale. An area has `Width`, `Depth` and `Radius` for `set` |
| `set ID NAME VALUE`, `clear ID NAME` | gives one property a value, or takes it out of the file again |

ID is a number, a name such as `"Crate 12"`, or `new` for what the last `add` or `duplicate` has made. The operations run in their order, and when one fails the file stays as it was. All rows of other things keep their bytes. The answer lists the operations, each change with its old and its new value, whether the file changed, and the faults that the edit has brought. They do not refuse it. `--json` gives the same as data, also the reason of a refusal, and `--dry-run` lists it and saves nothing. A running game that holds the level makes the change itself, as `repair_levels` does.

| Exit code | Meaning |
|---|---|
| 0 | done, also for a dry run and for an edit without effect |
| 1 | it could not save, or a running game does not answer or is older than the command |
| 2 | wrong use |
| 3 | there is no such file |
| 4 | the level is broken |
| 5 | the edit is refused |

If a running game stops answering after an edit was sent, the JSON refusal reports `changes_file` as `null`. Inspect the file and the game before retrying. A game can use `level_commands.run_validating` to check the proposed level in both modes before a batch edit is saved. Flooded Ruin uses this to keep its required starting point.

`tools/check_dialogue.sh [FOLDER or FILE]` checks dialogue files in the same way, with the parser of `dialogue`. It also refuses an item, a person, a thought, a skill or a trait that is not in the lists of the object `names`. Its exit code is 0 without an error, 1 with one and 2 when it cannot check. `tools/check_thoughts.sh [FOLDER or FILE]` does the same for files of `thoughts`.

## What the harness promises

- **No call stops the game.** Commands wait in the game until a frame can answer them, and the answers come in any order.
- **Any number at once.** Many agents and the editor use one game, and one agent uses many games.
- **A look is not seen by the player.** It is an extra frame without time in it, with a camera of its own.
- **An answer is measured.** `check` counts the pixels of an object that are really visible, by drawing it alone and comparing the depth with the scene.
- **Time is free.** `run` plays a minute of a small game in about two seconds. The rules of the game take the same fixed steps as in play. The `step` command counts fixed ticks directly, including during slow motion and hit stop, then holds the clock. Zero ticks just holds. A paused menu still receives the requested time and the reply reports `reached=false` if gameplay ticks were suppressed.

## The editor

```zsh
tools/editor.sh                  # opens this workspace
tools/editor.sh ../my_game       # opens the workspace of a game
```

The window is made with the `ui` package of Blood. The picture in its middle comes from the game itself, which runs as a program of its own and draws into memory that both share. So the picture costs no copy, a game that crashes does not take the editor along, and a new build takes the place of the old one while the window stays.

| Place | What it holds |
|---|---|
| Bar on top | The project and its menu, Run with its options, Stop, Pause, One step, the speed, the state of the game with its frame rate, Search (⌘K), and the choice between the inspector and the agent |
| Left | One filter for both lists. Above, the files of the project by kind: levels, dialogues, thoughts and the cutscene first, then models, characters, textures, materials, particles, sounds, prefabs, animations and code. Below, what the file in front consists of: the world, the layers and the objects of a level, the talks of a dialogue, the thoughts of a file, or the clips of a body |
| Middle | The files that are open, each with a tab. An amber dot marks unsaved work, also on a material or a particle file in the list **Files**. ⌘S writes the file in front together with a changed material and changed particles, and a number that is still being typed counts. A level shows the game: **Edit** turns the camera, chooses, moves, turns and sizes objects with handles, and **Play** sends keys and mouse to the game. A dialogue shows its script, and Play plays it. Thoughts stand in a table with what brings them, and Play sets the world in which they come. An animation shows the body above its lanes, and the cutscene the game above its tracks. A GLB file shows its model, and a source file its text |
| Right | The inspector with what is chosen, and nothing else: an object, a layer, sun and sky, fog, weather, water, puddles, terrain, a material, particles, a file of the assets, a line of a dialogue, a thought or a keyframe. The chat with an agent, what agents do in the game and what they ask for take its place while Agent is on |
| Drawer below | What the running game says: Log, Problems, Goals, Profiler with the times and the memory, Values with the saves and effects of the player, and Terminal. The arrow at the right closes it, and its bar stays |

A right click on an object, in the picture or in the outline, chooses it and opens the menu of what one can do with it. **Open as text** in the menu of a file shows its source, also for a level or a dialogue. The plus beside **Level** (⇧⌘L) inserts prefabs, lamps, areas and models, and the plus beside **Files** imports files and makes new files and layers. A press on the undo button that lasts half a second opens the list of the steps.

An agent shows a page or a menu with the action `show`. `name` is the name of a page, `find` for the search with its words in `text`, `export` for the sheet that packs the game, or `menu_project`, `menu_run`, `menu_undo`, `menu_new`, `menu_insert`, `menu_object`, `menu_snap` or `menu_view` for a menu. `menu_close` closes the open menu. In the answer of `state`, `menu` names the open menu without `menu_`, and is empty while none is open. `question` names the file whose edits the window asks about before it closes. A menu that has no such name stands there as `choices`, `layer` or `color`. Only a person chooses in a menu. The names of pages that share a place still work: `speed` and `memory` open Profiler, `saves` and `status_effects` open Values, and `requests` opens the page Requests of the agent chat.

The action `export` presses **Export** in the sheet that `show` with the name `export` has opened, and with the name `stop` it presses **Stop**. While the sheet is open, `export` in the answer of `state` gives the platform, the title, the file that is made, `is_running`, `failed`, the shown step with its seconds, and the output.

The start screen (⇧⌘O) has the recent projects, the samples, and the games that run now, also those of agents. `editor` opens it with `start_screen`, and only the person opens a project there. The MCP tool `open_folder` follows them to it.

⌘K finds the objects of the level, the files, and everything that a button does or an agent can order. A change of a level item goes into the level, with undo and a file. A change of another object only holds that object in the picture (`set_object`), until `free` gives it back to the game.

⌘S submits unfinished fields together and writes the level after the game accepts them. If a value is invalid, correct it or press Escape to discard the edit. Run, Stop and opening another folder ask before discarding unsaved level changes. Only a person can repeat that action to discard them. Closing the editor window requests a final save for games it started offscreen.

The inspector of a lamp reads `lamp` on its group in the `level` reply, for the parts **Shape**, **Output** and **Mixing**. It carries `shape`, `characters_only`, `is_spot`, `reach`, `radius`, `cone`, the maximum group `scale`, `solo` and `mute`. The last unfiltered page also lists `unloaded_lamps` by ID, name and kind when any exist.

The editor sends `level_lamp` with a group `id` and one edit. For dimensions and the temporary mix, use `reach` (positive metres), `radius` (finite, nonnegative metres), `cone` (full spot angle strictly between 0 and 180 degrees), `solo` or `mute` (booleans). Send absolute dimensions with `is_preview` true while dragging, then the final dimension without it. Cancel with just `id` and `is_cancelled` true. A drag holds that lamp and dimension until completion. The reply reports `ids` and `undo_steps`. Mix changes share level history and stay out of saved data.

For the light channel, send `level_lamp` with `{"id":3,"characters_only":true}` to light just characters. Replace `3` with the lamp group ID and use `false` to light everything again. Change this field alone on an unlocked lamp outside a drag. A change takes one undo step. Saving keeps the restriction in `lamp.characters_only`. Missing means false.

To store the light of a point lamp when the level loads, send `{"id":3,"stored_group":0}` with a group from 0 to 3. `{"id":3,"is_live":true}` takes it out of its group. Both are one undo step. The lamp row returns `stored_group`, and `set_rendering` with `{"stored_lamps":false}` shows the marked lamps live.

Send `level_lamp` with `{"id":3,"shape":{"kind":"Rectangle","width":1.28,"height":0.44}}` or `{"id":4,"shape":{"kind":"Disc","diameter":0.9}}` (example sizes in local metres, no source). Use `"Point"` or `"Spot"` with no face dimensions to switch back. The reply to `level` gives the active dimensions in `lamp.shape`. Omitted sizes keep their previous values or the [defaults](guide/world.md#edit-lamps-in-light). A shape edit is a separate undo step on an unlocked lamp, outside a drag. Sizes must be positive, finite and appropriate for the kind. A face determines its own shadow softness. Convert lumens to axial candela by dividing by π for either face.

For soft shadows, set `radius` on a point or spot lamp. The radius in the command, level and reply is local to the group. The renderer multiplies it by `scale`. Missing or zero selects the fixed filter. Changing radius leaves output and the shadow switch intact.

The lamp row also returns optional `output`. Send `level_lamp` with `{"id":4,"output":{"unit":"Lumen","value":800,"kelvin":2700}}` or select `"Candela"` for axial intensity. Set all three fields as one step. Output must be finite and nonnegative and temperature must be in 1667–25000 K. Send `{"id":4,"legacy":true}` to restore the original controls. Only reach, cone and radius support preview.

Use `sun_lux` (0–200000) and `ev100` (−6 to 20) in `set_rendering` for preview or `level_light` for the complete saved settings. Check `rendering.game`, `rendering.changed` and `lamps_in_view` in the rendering reply. EV100 wins if both exposure modes are supplied. Previewing `exposure` alone switches back to the multiplier. An empty preview restores the saved mode.

A layer with more than 300 objects shows them in pages, also after filtering. Selecting an object reveals its page. The editor fetches large levels from current games in batches and waits for a complete revision before replacing the hierarchy.

The list of clips at the left keeps the row of the selected clip in view. After a click on a row, after ↑ or ↓, after the action `animation` of an agent, after a change of the filter and after a new list of clips, the list moves only as far as the row needs: a row above the view comes to its top and a row below it to its bottom, each 6 points from the edge. A row in view does not move, and the wheel scrolls freely. A filter that hides the selected clip leaves the selection as it is. In the answer of `state`, the fields `list_area` and `list_offset` of the animation give the place of the list in the window and how far its rows have moved up, in points.

While a game started by the editor is open, the editor periodically copies its unsaved level to `out/editor-recovery/` in the project. Copies include edits the game has accepted. Unfinished fields and active drags can still be lost. The editor requests a copy at most once every five seconds and keeps a separate file for each level and session. Use **Recovery copies** in the menu of the plus beside **Files** to inspect them. After a crash, compare the newest copy with the original level and keep a backup before replacing the original. The editor never loads a recovery copy automatically.

**Fall marks** in the menu of the view, at the top right of the picture, and the key M take a clip to its last pose and show the points that meet the ground and the walls while a dead body slides: the hips, the head, the hands, the heels and the toes, as `corpse_slide.find_marks` measures them from the skeleton. An agent does the same with the action `animation_fall_marks`, and `fall_marks` in the answer of `state` gives each point as a place and a radius in metres. `samples/animation` takes the command `fall_body` and publishes `fallen_bodies` with the place, the turn, the tilt, the state and the work of each body. With `--track`, `fall_track` gives the joints of the newest one after each step.

A clip that plays with a second person shows both bodies while an animation is in front. `assets/animation_pairs.json` names the two clips of each pair and the place of the second body in the frame of the first: `x` and `z` in metres and `yaw` in degrees. Forward is negative Z, and the left of the body is negative X. `distance` reads one number from another data file and moves the body by `x` and `z` times that number, so the number is typed in one file only. Both clips read the time of the timeline, which is as long as the chosen clip. A loop repeats at its own length, and a clip that plays once holds its last frame. **Partner** in the menu of the view and the key P hide and show the second body, and an agent does the same with the action `animation_partner`.

**Wall shapes** in the menu of the view and the key W show what the walls of a level push: the ball around each hand, as `grip.hand_ball` measures it from the skeleton, and the rounded stick around a held prop, as `Prop.stick` finds it from the shapes of the prop. An agent does the same with the action `animation_wall_shapes`, and `wall_shapes` in the answer of `state` gives each shape as two ends and a radius in metres. `samples/animation` publishes `hand_walls` with the overlap of each hand, `weapon_wall` with the choice (`Free`, `Raised` or `PulledBack`) and the overlap of the rifle, and with `--track` the joints of each step as `track`. `--through-walls` leaves the hands and the rifle where the clips put them and only measures, so one build shows the same way before and after.

A GLB file from the list **Files** opens in the middle. For a file from any other folder, choose **Viewer** in the search (⌘K). The page imports nothing and changes no file. Write the path into **Path** in the inspector and press Enter, or choose **Open other file…** in the menu with the three dots. The model stands on the stage in its own materials, and the camera shows all of it at any size. A model shorter than half a metre or longer than five metres is drawn at a power of ten of its size, so a line of the floor then stands for that power of ten in metres. If the file cannot be read, the inspector says why and the model before it stays.

| Key | What it does |
|---|---|
| Space | Plays or stops the clip |
| P, N | The clip before and the next one, each from its beginning |
| Arrows | Move the model on the ground, as the picture shows it |
| Q, E | Turn the model by 15 degrees |
| R | Puts the model back into the middle and shows all of it |
| F | The camera follows the model or stays |
| T | The next tint: none, red, green, blue |
| I | Shows the time of the clip and the frame rate |

Each key has its control in the inspector or, for the clips, in the bar over the picture. A drag on the stage turns the camera, a drag with Shift or the middle button moves the picture, and the wheel goes nearer and farther. An agent does the same with the action `viewer`: `name` is `open` with a path as `text`, `clip` with a name, `next`, `previous`, `play`, `pause`, `time` with seconds, `move` with `left`, `right`, `away` or `near`, `turn` with `left` or `right`, `reset`, `follow`, `tint` with a colour, or `numbers`. `state` then has `viewer` with the clips, the clip, its time, the size in metres and the reason when a file cannot be read.

Without a window, the editor writes a picture of a chosen clip and moment and ends:

```
tools/editor.sh --glb-picture /path/to/Pilot.glb --clip SignalLeft --clip-time 0.5 --picture-out /tmp/pilot.png
```

`--picture-size 1280x720`, `--picture-heading 30` in degrees and `--picture-tint red` are optional. The output is one line of JSON with the clips, the size of the model and what the picture shows. The exit code is 0 with a picture, 1 when the file cannot be read or written, with the reason on the error output, and 2 for a wrong call.

Agents reach the same window with the tool `editor`: `state` says what the person has open and selected and which menu is open, `look` gives a picture of the window, and the other actions press the buttons that `EDITOR_ACTIONS` lists. `repair` presses Repair all for the level that `name` gives, or Repair for the object in `name`, and refuses while a change from outside waits for a person. None of them drags or clicks at a place. Dialogues, thoughts and animations accept edits to project files: `dialogue` and `thoughts` do what a control of the open file does, and its `text` is what a person types there. Approval stays with the person at the window. With `own` an agent gets an editor without a window for itself, and that one ends when the server of the agent is gone.

While a character from the list **Files** is in the inspector, `state` holds `character`: the clips with their length and `steps`, the time, and `pose`, the place and the turn of every joint in the last picture. `steps` names each bone that switches without a blend, `position` or `rotation`, and the times of its keys. `materials` lists the names of the materials with the number of parts and the four values of the file. `ready` says that the picture and the pose belong to `seconds`. The action `character` takes `open`, `clip`, `play`, `pause`, `time`, `front` or `side` in `name`. With `material` in `name` and the name of a material in `text` a second copy of the character appears beside the first and wears an override. `base`, `glow`, `metal` and `roughness` change its four values, `override` in the state gives them back with the number of changed `parts`, and `material` without a text takes it off. An unknown name changes 0 parts.

`files` in `state` lists all files of the project. Use `open_file` with one of these paths as `name` to read text. For a compiler jump, pass `open_file` the exact location after a compiler arrow (`--> `) in `problems`. The `code` state reports the file, line count, highlighted line (zero for a file opened without a target) and whether the view is shown. Use `show` with `code` or `game` to switch between source and stage. Only a person can open an external editor.

The game command `log` returns recent occurrences in increasing `number` order. Pass the last number as `after` for updates or subscribe with `watch` and event `log`. Repeated writes have separate numbers even when the file rolls them into a summary. Each entry has `level`, `text` and, in new games, `cause`. A positive `line` names a source position in `file`, with `column` and optional captured `excerpt`. A positive `item` names a placed item. When the cause includes `level_file`, the editor only follows the link in that level. Older entries without the field still use the current level. For other objects, `object` can name an inspected object.

The editor action `log` takes `level` with text `all`, `info`, `warning` or `error`, or `search` with the query in `text`. The names `collapse` and `pause` toggle **Collapse repeats** and **Pause on error** in the menu with the three dots. For `object` or `source`, send the entry number as `text`. A remote source request shows the captured location in Log and never starts an external application.

Unsaved dialogue work in the current project stays in `state.drafts` even when another file is in front. The action `dialogue` takes one of the names below in `name` and its argument in `text`. While a dialogue is in front, `state` holds `dialogue`: the file, the talks, the asides, the choice, the rows and fields of the choice, the problems and the preview. While an aside is selected, talk warnings follow `problems` in `talk_notes`. Number the two lists together in that order.

| `name` | `text` |
|---|---|
| `open` | A path from the folder of the project on |
| `reload`, `save`, `undo`, `redo` | Nothing |
| `filter` | The words to look for |
| `talk`, `aside`, `line` | An id |
| `answer` | The number of an answer of the chosen line, from 1. 0 chooses the line again |
| `set` | `FIELD=TEXT` for a field of the choice, as `state` names it. The objects of the file, `actions`, `speakers`, `facts` and `names`, are fields of each talk |
| `new_talk`, `new_aside`, `new_line`, `new_answer` | Nothing |
| `delete` | Nothing. A talk or an aside goes with the second call |
| `problem` | The number of a problem, from 1 |
| `preview` | A line id, or nothing for the start |
| `choose` | The number of an offer. `fail` after it lets a check fail |
| `value` | `NAME=NUMBER` for the preview |

The action `thoughts` does the same for a file of thoughts, and `state` then holds `thoughts`: the file, the ids of all and of the shown thoughts, the chosen one with its trigger and its fields, the problems, the names that the preview takes and what it has said.

| `name` | `text` |
|---|---|
| `open` | A path from the folder of the project on |
| `reload`, `save`, `undo`, `redo` | Nothing |
| `filter` | The words to look for |
| `thought` | An id. Nothing chooses the file itself |
| `set` | `FIELD=TEXT` for a field that `state` names. `when` takes call, ground, hour, event, notice or condition. An empty text takes the field away |
| `new`, `duplicate` | Nothing |
| `delete` | Nothing. The thought goes with the second call |
| `problem` | The number of a problem, from 1 |
| `preview`, `edit` | Nothing. The first starts the preview again, the second goes back to the table |
| `hour`, `wait` | The hour from 0 to 24, or the hours that pass |
| `ground`, `sight` | A name from `grounds` or `sights`, or nothing |
| `event` | A name from `events` |
| `call` | The id of a thought |
| `quiet` | `on` or `off` |
| `value` | `NAME=NUMBER` for the preview: the rank of a skill or a value of a condition |

### Animation through the editor

The **Game actions** list comes from each project body. Choosing an existing action opens its clip. Choosing an empty action fills the clip name for creation. Other names stay available for studies. The editor reports supported names in `game_actions` and whether the selected name is used in `used_in_game`. A saved playback file takes effect when the game reloads the library.

Use the `editor` tool with `{"action":"show","name":"animation"}`. Read `animation` in the reply or ask for `state`. Wait while `kind` is `reading`. An `empty` library has a body and no clips. In that case, `can_add` tells you whether you can create the first clip. For `error`, read `problem`. Check the selected `creature`, the drawn `body` and `preview_ready` before using `look`.

| Action | Argument and effect |
|---|---|
| `animation` | Set `name` to one of `clip_names` or use `body/BODY` with a skeleton from `bodies`. |
| `animation_creature` | Set `name` to a member of `creatures`. Wait for that body to load before choosing a clip. |
| `animation_add` | Give a new clip name in `name`. Start with a lowercase letter and use lowercase letters, digits and underscores. The editor saves the source and selects it. Omit `text` for keyframes. On the human rig, use `rest` for `idle`, `limp_stand` or `crouch_idle`, or `gait` for a locomotion action. Both use the project’s measurements. |
| `animation_view`, `animation_clothes` | Use a camera name from `views` for the first action. The second toggles clothing on a human. `side_left` and `side_right` look from the left and the right of the body. `side` is the same place as `side_right`. `hand_l` and `hand_r` go with a hand and are near enough to judge its fingers. |
| `animation_camera` | Send any of `heading=90 pitch=10 distance=2 target=hand_l` as `text`. Heading 0 looks from behind and 90 from the right of the body. The camera goes with the joint in `target`, and `target=body` gives it back to the whole body. Read `camera`. |
| `animation_controls`, `animation_partner` | Toggle the handles of the body, in any pose, or the second body of a paired clip. |
| `animation_wall_shapes` | Without `text`, toggle what the walls push. With `text` `body`, toggle the outlines of all shapes of the body. `shows_body_shapes` says whether they show. |
| `animation_select` | Choose a joint from `joints`, or `look` on a human, with `text`. Without `text` the joint is let go, as with Escape. The chosen joint stays in `selected`, and `joint` holds its place, its angles and their ranges. `joint.kind` is `hinge`, `cone`, `cone+twist` or `fixed`, and `target` for `look`. `joint.refusal` says why the joint has no handles of the present kind, or is empty. |
| `animation_handle`, `animation_space` | Send `select`, `move` or `turn`, and `world` or `local`. The first is the kind of handle, and the second its axes. |
| `animation_check` | Run the gates on the shown clip now. Read `faults` and `limb_ranges`. |
| `animation_export` | Send `motion=/whole/path.json` to write the frames for `check.py` of the compendium, or `hands=/whole/path.json` for `check_hands.py`. |
| `animation_sheet` | Send a side and a file, such as `front=/whole/path.png`. The sides are `front`, `side_left`, `side_right`, `hand_l`, `hand_r` and `top`. The sheet holds ten moments of the clip, each with its time in seconds, in cells of 800 by 1000 pixels. A `.json` with the same name stands beside it for the [picture review](picture_review.md). Wait until `sheet.state` is `done`. The time, the view and the chosen joint stay as they are. |
| `animation_bind`, `animation_game` | Toggle bind pose when `can_bind`, or project playback when `can_show_game`. For project playback, `name` may be a route from `routes`. |
| `animation_play`, `animation_reverse` | Toggle playback or its direction when `can_play`. |
| `animation_time`, `animation_frame`, `animation_speed` | Send `text` with seconds from zero through `duration`, a frame step of `-1` or `1`, or a speed factor of `0.1`, `0.25` or `1`. Seeking pauses the clip. |

For the following actions, set `name` to the selected `clip`. Key and edit numbers start at 1. Zero in `chosen_keyframe` or `chosen_edit` means no selection. Frame numbers start at 0. The editor reports the actual values after rounding, including the limits imposed by neighbouring keys.

| Action | `text` and effect |
|---|---|
| `animation_key` | Send a key number from `key_times`, `insert` at the current time or `delete` on a selected key. For both `keys` and `joints`, `loop` adds a one-second return to the first pose. `once` removes the automatic return. Read `loops` for the current mode. `extend` adds one second and selects the new key before any return. For `keys`, `pass` toggles pass-through and `clear` clears the selection. |
| `animation_value` | For a selected human key, use `key=value` from `values`. Time and hold use seconds. Bend, turn, twist and side use degrees. Crouch and weight use the ranges shown. |
| `animation_targets` | For a selected human key, send JSON with a hand pose, a gaze target or control movements. For example, `{"right":{"pose":"reach","gesture":"point"}}` uses the project's arm and hand definitions. |
| `animation_joint` | For `joints`, send an axis from `axes` to see its value and limits. Send `axis=value` to set it at the current frame, adding a key if needed. Use metres for root translation and degrees for rotations. For `keys`, send a joint from `joints` with its axis, such as `hand_l.flex`, to choose it, or `hand_l.flex=12` to turn it to 12 degrees. |
| `animation_move` | Move the chosen joint along the axes of the present `space`: `x=0.05`, `xy=0.05,0.02` or `xyz=0.01,0,0.02` in metres. It writes the same bytes as an arrow or a plane pulled the same way, as one step of undo. `handle` is `move` afterwards. |
| `animation_turn` | Turn the chosen joint by degrees about one of its axes, `flex=5`, `side=-3` or `twist=2`, or about an axis of the world, `x=10`, `y=10` or `z=10`. `handle` is `turn` afterwards. |
| `animation_gait` | Set gait speed in metres per second between `gait.least` and `gait.most`. |
| `animation_undo`, `animation_redo` | Use the selection's history when `undo_steps` or `redo_steps` is positive. |
| `animation_goal` | Stage `key=value` from `motion_goals` when `can_rebuild`. A goal change invalidates the previous solve. |
| `animation_rebuild`, `animation_discard` | Preview the staged motion goals or restore the saved clip. Wait for the solve to finish and check `error` and `issues`. |
| `animation_correction` | When `can_correct`, use `add=axis`, `select=index`, `degrees=value` or `delete`. To change timing, send a frame field from `correction_values` such as `full_from_frame=6`. Values run through `last_frame`. |
| `animation_publish`, `animation_apply_correction` | Save playback when `can_publish`, or apply the pending correction when `can_apply_correction`. |

After a move or a turn, `applied` says what the body did: metres along X, Y and Z of the world, or degrees of flex, side and twist. `blocked_by` is `limit`, `contact`, `axis` or empty, and `blocked_reason` says it in a sentence. A blocked action is no failure. `faults` lists what the gates found in the clip, each with its kind, its text, what it is about, its time span, its worst time and its value beside the limit. Any fault keeps a clip of `keys` from the game. A clip of `joints` stays back for a fault of the kind `limit` or `crossing`, and a measured clip only for `limit`: the people who were measured had other bodies than the one that plays it. `can_publish` is false until the gates have seen the last change. `unsaved` is true while an edit is only in the window, and `save_problem` says why a file refused it. While a file refuses an edit, an editor without a window refuses `open`, `open_folder` and `animation_creature` with that reason, and also the first `quit`. A second `quit` ends it without the edit.

An answer to a move or a turn comes when the body has stopped. Other commands wait for that, except `state`, `commands` and `quit`.

A loop includes its return key in `key_times`. For human keys, edit the first pose to change the return pose. For joints, changing either endpoint updates both. The return key stays while looping. In Once mode playback stops on the final pose, or on the first pose when reversed.

Open the project folder from the start screen and select **Animation**. A project with a custom renderer declares the build target `character_preview.main` in `tools/character_preview/package.blood`. The editor builds that target on demand and asks it for project rigs and drawings through `game_editor.CharacterPreview`. The target calls `game_editor.serve_preview()` with its own renderer. The editor keeps the timeline, solving, playback and controls in the same window. Switching projects closes the previous renderer. A failure to load the declared renderer appears in the Animation panel.

**Game actions** lists the names the project requests for this rig. Select a name to open the existing clip or fill in the new clip name. The editor saves key, gait and correction edits in the project automatically. **Save playback clip** writes the solved motion the game reads. Motion goals stay in the preview until that save. Check the returned `message`, the editor's `notice` and the next `state` for file errors. Restart a running game to load the saved clips. A solved or published clip still needs visual review. Only a person can approve a clip.

### Accessibility

With a game attached, choose **Player options…** in the run options beside **Run**. Each selection saves to the running game’s player preferences. **Preview subtitles and marks** draws a named line, a warning and, when enabled, a sound description in the game. **Shake camera** applies one impulse at the chosen strength. Close the in-game options to view the preview.

The game command `accessibility` returns `rows`, `open` and `preview`. Each row has a key, label, ordered choices and zero-based selected index. Send `set_accessibility` with `{"key":"text_size","value":2}` to save the largest size. The game refuses unknown keys and invalid indices. Use `{"preview":true}` or `{"preview":false}` to show or hide the preview and `{"shake":true}` to try an impulse. These preview controls last only for the session. Rules games publish `holding_act` alongside `sounds_begun`.

In the editor use action `show` with name `accessibility`, then action `accessibility` with the row key as name and the exact choice label as text. The names `preview`, `hide` and `shake` operate the preview buttons.

### Effects

With a rules game attached, open **Values** in the drawer, where **Effects** stands below the values, or use the editor action `show` with name `status_effects`. The read-only game command `status_effects` takes an empty object. Without [player effects](guide/player_effects.md), `enabled` is false. Otherwise `lines` holds the HUD rows with the action called Act. The snapshot gives `seconds`, `health`, the `food` fraction, `weak`, the affected number’s `effective` value, poison `ticks`, `poison_left` and `cooldown` in seconds, current `stock` and `paid` quest titles. Reading the report never spends items or advances a timer.

### Saves

With a rules game running, open **Values** in the drawer, where **Saves** stands below the values, or use the editor action `show` with `name` set to `saves`. This part marks the slot used by Continue, shows which saves will upgrade on load and gives the menu reason for each refused slot.

The read-only game command `save_slots` takes an empty object. It returns the current format version in `current` and a `slots` array. Each row has a `label`, an `is_continue` flag and either a readable source `version`, a refusal `reason`, or neither for an empty slot. Version zero means the original unversioned format. The command uses the last scan, read or write. Polling does not rescan files or return the saved game data.

### Day cycle

The level's `light` table, `level_light` and `set_rendering` accept `year` (1901–2099), `month` (1–12), `day` (valid Gregorian day of that month), `latitude` (−80 to 80 degrees north), `hour` (0–24), `day_minutes` (0–60 simulation minutes) and physical `haze` (0–4, default 1). Invalid choices leave the previous state in place. The level defaults to June 12, 2026 and 47° north. A preview inherits the current game date and latitude for omitted fields. Each call replaces the previous preview. Send an empty object to clear it.

With a round clock, a positive length advances the start hour by 24 × elapsed seconds / (60 × length), wrapping at midnight on the same date. Zero or an hour alone holds the start. Omitting both keeps game time. In `rendering`, `game` holds the unmodified sky and settings, `changed` holds temporary overrides, `clock` gives start hour, hours per second and round seconds when available, and `shown` reports the actual sky after preview.

For a day sky, `rendering.daylight` describes the prepared light. `direction` points from a surface toward the directional light and `color` gives the linear beam after cloud cover and noon calibration. `sun_height` and physical `moon_height` are sines of elevation. `moon_share` runs from 0 at the solar horizon to 1 at −5°. It measures the handoff even if the moon is below the horizon. `ev100` is the manual setting if present. `exposure_blend` is the new frame’s adaptation weight. `rooms` counts installed room probes and `room_share` weights their light before spatial blending.

When a cloud volume is active, `rendering.clouds.base` and `rendering.clouds.top` estimate the incoming direct light above the viewer before cloud self-shadowing. Each reports `sun` and `moon` as separate linear luminances and `red`, `green`, `blue` as their combined linear color in scene units. The estimates use the prepared light and air with the horizon at each layer boundary. See [Cloud lighting](guide/picture.md#cloud-lighting).

For [cloud types and the cloud map](guide/picture.md#cloud-types-and-cloud-map), send `{"cloud_field":{"kind":"Broken"}}` to `set_rendering`. The level light and `level_light` take the same field. Include all other lighting to keep when replacing level light. Valid kinds are `Fair`, `Broken`, `Overcast` and `Storm` with initial cover 0.25, 0.6, 1 and 0.95. Explicit `cloud_cover` overrides that value. An active weather front still controls cover.

Add an optional `mask` inside `cloud_field` with exactly 256 integers from 0 (clear) to 255 (full). Each of the 16 rows runs west to east, starting in the north. The cell at column i and row j is centered at X = (i − 7.5) × 512 and Z = (j − 7.5) × 512 meters, counting from zero. Omit the mask to use procedural coverage. An all-zero mask leaves the lower layer empty. A malformed field refuses the command. Read `rendering.game` for authored settings, `rendering.changed` for preview and `rendering.clouds.field_revision` for changes applied to the active volume.

The editor action `light` accepts `cloud_type` with a kind as text and `cloud_map` with `Open`, `Close`, `Paint`, `Erase`, `Clear` or `Automatic`. Send `cloud_start`, optional `cloud_move` and `cloud_end` with text containing a normalized [x,z] pair, from [0,0] in the northwest to [1,1] in the southeast. Release applies the preview. Keeping a level remains a person’s action.

Use the action `light` with the name `quality` to open the part **Quality** of the page **Sun and sky**. The active `clouds` record includes `width`, `height` and `shadow_size` in pixels.

Use `cloud_highlights` in the level light, `level_light` or `set_rendering`. The range is 0 for softest to 1 for full forward scattering. The default is 0.65. Check `rendering.clouds.highlights` for the applied value. This control acts on direct sunlight in the lower layer. It leaves the global camera exposure and the ground beam unchanged.

Use `high_clouds` (0–1, default 1) in the level light, `level_light` or `set_rendering` to control the streaks above that layer. With the volume active, `rendering.clouds.high_clouds` gives the strength sent to the shader and `rendering.clouds.high` gives the same direct light estimate at 9000 m, or null at zero strength. See [High clouds](guide/picture.md#high-clouds).

Read `frame` for the last picture and `last_change` for the frame when the beam last changed. `refreshed` and `waiting` count shadow cascades, `environment` marks publication of a complete filtered sky and `bounce_layers` counts updated grid layers. These are rendering decisions, independent of GPU timings.

Use editor action `light` with the field name and numeric text. Use `scrub` for a temporary hour and `follow` to return to playback. Only the person can keep the authored values as a single undo step. Save the level to write them. See [Day cycle in a level](guide/picture.md#day-cycle-in-a-level).

### Placed fog volumes

Use `level_add` with `{"item":"Fog volume","at":[0,0]}`. The group stores `"fog":{"shape":"box","density":0.018,"color":"#ffffff","feather":0.5}` by default. Use `level_item` for fields and `level_change` with the returned ID, for example `{"ids":[4],"values":{"shape":"ellipsoid","Rotation Y":45,"feather":0}}`. Use `level_transform` for normal stage edits. [Placement and limits](guide/world.md#place-a-fog-volume) apply to saved and live changes.

The `level` row has `fixture` set to `fog`, a centred local bounding box and a world-space outline. In the `describe` reply, `rendering.fog_regions` counts placements submitted to the prepared grid, including those outside the view. Read `rendering.fog_grid` alongside it for dimensions from the same frame. It is zero when the grid is inactive. Rules games skip hidden and zero-density groups.

### Level fog

Use the same `fog` object in the level's `light` table, the temporary `set_rendering` command and the person-only `level_light` command. The latter replaces the full light table, so include any other choices to keep. An empty `set_rendering` clears preview. An empty `level_light` returns all lighting to the game.

```json
{"fog":{"enabled":true,"density":0.018,"height":12,"color":{"red":0.85,"green":0.9,"blue":0.95},"distance":120}}
```

Omit `fog` to inherit the game's choice and preserve any legacy `mist_density`. Within the object, `enabled` defaults to false and the numbers default to the example above. Density ranges from 0 to 0.2 per metre, scale height from 0.1 to 120 m, distance from 1 to 1200 m and linear RGB components from 0 to 1. Invalid values refuse the entire change.

The optional fog fields `wisps` and `pooling` range from 0 to 1 and default to zero. `wisp_size` ranges from 0.1 to 120 m and defaults to 6 m. `pool_level` ranges from −120 to 120 m in world Y and defaults to 1 m. For the editor action `light`, use `fog_wisps`, `fog_wisp_size`, `fog_pooling` and `fog_pool_level`. In `describe`, `rendering.fog_travel` gives the prepared horizontal [X, Z] wind displacement in metres before any local gust. It reads zero with an inactive grid.

An isometric view measures the same fog along the ground. It reads `density`, `height`, `color` and the optional fields `start` (0 m or more, default 10), `end` (at least 1 m after `start` and at most 1200 m, default 60) and `base_height` (−120 to 120 m in world Y, default 0). The perspective view ignores these three. For the editor action `light`, use `fog_start`, `fog_end` and `fog_base_height`.

Use `set_quality` to replace the running game's graphics profile. For example, send `{"preset":"Medium","textures":"High","fog":"Extreme"}`. Fields are `preset`, `lighting`, `shadows`, `textures`, `depth`, `fog`, `clouds` and `effects`. `shadows` follows `lighting` while it is `Scene`. Each accepts `Scene`, `Low`, `Medium`, `High`, `Highest` or `Extreme` in that order. `antialiasing` is `Scene`, `Off`, `Edges`, `Shapes` or `Temporal`. `path` is `Full` or `Simple`, see [the simple path](guide/picture.md#the-simple-path). Send an empty object to restore Scene and the full renderer. Omitted overrides inherit the preset. Invalid names or values reject the entire update. These settings do not edit the level. The editor action `light` accepts a single name such as `quality_fog` with numeric text from 0 to 5 in the same order. Use `quality_path` with 0 for Full or 1 for Simple.

Use `set_debug_view` with `{"view":"Roughness"}` to show one ingredient of the picture in place of the finished one, and `{"view":"Finished"}` to bring that back. `look` takes the same names as `debug_view` for its own picture alone, so the game and its player go on with what they show. The names are `Finished`, `SurfaceDirection`, `BaseColor`, `Depth`, `IsometricDepth`, `Glow`, `Metal`, `Roughness`, `ShadowMap`, `SunShadow` and `StoredLight`. `rendering.debug_view` gives the choice of the session. No level keeps it. The editor action `light` takes the name `debug_view` with one of these names as text. See [Debug views](guide/picture.md#debug-views) for what the colours mean.

Read the requested profile in `rendering.quality` and the current depth target dimensions, sun map side and view mip bias in `depth_size`, `shadow_pixels` and `texture_bias` after a frame.

The `rendering` reply includes the game's request in `game`, preview in `changed`, render size in `view` and actual cell counts in `fog_grid` (columns, rows, layers). All three counts are zero when the volume is inactive. The editor action `light` accepts numeric text with `fog_enabled` (0 or 1), `fog_density`, `fog_height`, `fog_distance`, `fog_red`, `fog_green` and `fog_blue` for preview.

### Weather preview and level settings

Use editor action `show` with name `weather`. Action `weather` with name `storm`, `clear`, `gust` or `reset` uses the same controls as the page **Weather**. These actions only preview. In rules games a person can drag **Change in**, choose **Keep in level**, then save. **Remove level weather** in the menu with the three dots clears the starting choice. Each edit takes one step in level history and leaves the light of the level intact.

The person-only `level_weather` command accepts `{"preset":"storm","seconds":6}` or `{}` to remove the pair. A full `level` reply includes `weather`. The preset is `clear` or `storm`. Seconds must be finite and in [0, 60]. Only games offering the command can keep weather.

The person-only `level_ground` command accepts `{"ground":{...}}` with the entry of [the level file](guide/picture.md#puddles-lanes-and-slabs-on-a-flat-floor), or `{}` to remove it. With `"is_preview":true` the game shows it and the level stays as it is. A full `level` reply includes `ground`.

Send `preview_weather` to the game with `{"target":"storm"}` to start a transition. Target `clear` changes back gradually. Target `reset` immediately hands the picture back to the game. Use `weather` to read the last rendered scene. When `active` is false the game is drawing its own scene without a weather reading. For active weather, `towards_storm` identifies the target, `seconds` gives the whole duration, `progress` the completed fraction and `preview` the override status. An optional `seconds` on `preview_weather` adjusts the pace at the current fraction. Zero finishes immediately. Omit the time on reset.

The reply reports elapsed simulation seconds, transition progress, cloud cover, horizontal wind in XZ, rainfall in mm/h, streak count and XYZ velocity, fog contribution and total mist density per metre, wetness, and the magnitude of the direct light colour. Speeds are in m/s. Use `hold` and `step` for repeatable observations. A look consumes no step.

`crack_fill` and `puddle_fill` are shares from zero to one derived from saved wetness. They correspond to **Cracks** under **Details** and **Puddles** under **Now** on the page **Weather**. A full level can still leave dry areas on screen. Use [puddle placement](guide/picture.md#puddles-and-wet-materials) to check a particular surface.

During a weather preview, send `inspect_rain` with `{"component":"Sheets"}`. The choices are `All`, `Hidden`, `Streaks`, `Sheets` and `Splashes`. The corresponding editor action is `weather` with name `rain` and the choice in `text`. The game rejects unknown choices and requests outside preview. Reset restores `All`.

Read `rain_view`, `drops`, `sheets` and `splashes` in `weather`. The counts cover submitted streaks, sheet planes and burst sites before depth and shelter rejection. A hidden layer reports zero. The override leaves the weather clock and wetness alone.

Use `send_gust` with `{}` to move a local gust through the view. To aim at world coordinates, supply both `x` and `z` in metres. The gust travels along the prevailing wind, reaches the chosen point after two simulation seconds and ends after four. The game refuses an incomplete point or a second gust while the first is active. Starting a gust forks the game weather if needed, starting from Clear when there is no reading. Use `preview_weather` with target `reset` to leave the preview.

The `weather` reply includes `gust_active` throughout the crossing and `gust_m_s` for the local contribution in m/s. The signed `wind_x` and `wind_z` include that contribution. The rain velocity describes a reference streak at the same reading position. Each visible drop samples its own world position. No level edit is sent.

### Look of the water

Send `water_look` to a game with water to read the style and every value that all its water shares. Send `set_water_look` with `{"style":"Realistic"}` to choose a whole set, and with single values such as `{"darkening":2}` to change the present one. Both in one call start from the style. The reply is the whole new look. A value outside of its range, an unknown field or an unknown style refuses the command, and the water stays as it is. An empty object returns to the saved look. A successful file reload or level switch also resets this override. An active Terrain panel draft keeps control of its preview. The change is for the picture only: a person keeps a look under **All water** when **Water** is chosen in **Terrain**. See [Water styles](guide/water.md#water-styles) for the values.

## Claude Code or Codex in Terminal

Open **Terminal** in the drawer and click **Claude Code** or **Codex**. The editor builds the engine tools in the background and starts the interactive program in the project folder. If the editor cannot find it, set `CLAUDE` or `CODEX` to its executable path before opening the editor. Sign in and review permissions in the program as usual. The launcher passes the `hemoglobine` MCP settings for this session only.

Select a crate in the level, then type “Move the selected crate to the wall” in Terminal. With one wall in the level, the agent can identify it from the running game. The `editor` tool with action `state` reads the launching window's current selection, level file and game process. Calling `place` with `selected` set to true and `against` set to the wall's name reads the selection again. It needs one selected level object. The running game applies the usual placement checks and you can undo the move.

Click **Shell** to return to your shell, and the program name to resume. Exit the program before starting another one. Changing project or closing the editor ends both sessions. Terminal programs can use their own shell and file tools. In a recorded game the **Problems** page still requires a person to review outside changes.

## An agent of the editor

Press **Agent** at the top right to open the chat in place of the inspector. Choose a model in the list below the message field before starting a chat. It begins with **Standard**. Type a message and press Enter or **Send**. Replies appear as they arrive. Click a tool name to expand its arguments and result. **Game activity** in the menu with the three dots shows requests to the running game. Scroll up to read earlier messages and choose **Latest message** in the same menu to follow the latest reply again.

While tools are building or an answer is in progress, **Queue** adds an order. The next order goes out only after the previous result. Use the × beside a pending order to remove it. **Stop** interrupts a working agent and discards pending orders. **End agent** in the menu with the three dots ends one that waits, and then another model can be chosen. Changing projects also stops the agent.

After a turn, use the plus for **New chat** or the clock for **Past chats**, both at the top of the chat. Each entry shows the first order, model and number of retained orders. Opening one sends nothing. Sending a follow-up after a restart gives a fresh agent up to 32,000 bytes of recent quoted user and assistant dialogue. Tool results, editor messages and pending orders stay out of that context. Ask the agent to check the current game again if it needs live facts.

The editor stores chats as plain JSON under `~/Library/Application Support/Hemoglobine Editor/Chats` on macOS or `%APPDATA%/Hemoglobine Editor/Chats` on Windows, grouped by a digest of the project path. Each retains the last 400 notes, each limited to 4,000 bytes plus a truncation mark. Saved notes can include tool data. Close the editor before removing files there. Claude's own session persistence stays off.

Only a person can send orders or choose a chat in the window. The editor starts `claude` with this server's tools alone and disables personal settings. If the program speaks before listing its tools, lists a foreign tool or starts a foreign call even during streaming, the editor ends it. Recorded projects still require review of outside changes in **Problems**.

From a shell the same goes with `tools/editor.sh --order TEXT`, once for each order, and `--model NAME`. With `--headless` no window opens, the words of the agent go to the shell, and the editor ends after the last answer. `CLAUDE` names the program if it does not lie on the `PATH`.

## What an agent says, and what the engine computes

| Work | The agent says | The engine |
|---|---|---|
| Level, `place` | what a thing stands on, against, beside, between or in, or a row, ring, grid or scatter with a count | computes each place from the sizes in `kinds.json` and the walker in `rules.json`, proves it with the checks of the levels, and saves the relation. The thing follows its wall. A running game refuses it, and `level_save` too, when somebody else has changed the file of the level since the game read it. `position` in a level means that a person, `edit_level` or a repair put it there |
| Level, `place` with `dry_run` | the same | does all of this and saves nothing. The answer lists each change with its old and its new value, says if the file would change, and gives the same list as JSON. The real call makes exactly these changes, and a call that it would refuse is refused with the same words |
| Level, `repair_levels` | the level, when the project has several | plans the repair of all simple faults, saves once and checks again. The answer lists each change, also as JSON, and names each fault that is left with the reason. `dry_run` gives the same list and saves nothing |
| Level, `edit_level` | operations in numbers, such as a move by meters or a turn by degrees, for what no relation says | runs them in their order, all or none, and saves once. The answer lists each operation and each change, also as JSON, and names the new faults. `dry_run` gives the same list and saves nothing. A thing that it moves or turns keeps no relation |
| Rules, `read_rules` and `write_rules` | the whole text of the rules, and names for numbers | checks the source, compiles a copy without the tests of the person, then runs those tests and checks the level. It replaces the files only when all of it passed, and starts no game |
| Numbers, `solve_number` | a name of `numbers.json` and a goal | finds the value with a formula or by playing the rules, so that all goals hold, or names the goals that conflict. It tries values from 0.02 to 200, and saves none when a file of the game changed meanwhile |
| Goals, `goals` and `propose_goal` | an offer | measures each goal of the person from what the player sees. Only a click on the page Goals writes one |
| A missing system, `request_system` | what is missing and what for | names a module that does it already, or shows the request on the page Requests of the agent chat, where a person approves or declines |

### Review a terminal agent’s changes

Open **Problems** to see outside changes in one list. **New project**, `tools/new_project.sh` and the tool `new_game` start a record automatically. For an existing game, choose **Watch** beside **Files are not watched** before the agent starts. The engine workspace is exempt. The record covers files the engine has saved and watches project `.blood`, `.json` and `.prefab` files. It skips hidden folders, build output, dependencies and unrecorded assets, and filters Git-ignored additions. Edits from other programs appear alongside the agent’s edits. The record cannot tell who wrote them.

Choose **Difference** beside a file. Red lines with a minus sign show the recorded text. Green lines with a plus sign show the text on disk. The blue header gives the old and new line ranges. A tab appears as an arrow and a carriage return as ␍. Use the arrows to move between changes and **Source** to open the current location of the file in the middle. A removed file has no current source.

- **Accept** above the open difference updates the record with just that group of lines.
- **Take back** beside it restores those lines on disk. The editor keeps the displaced file under `.hemoglobine/taken_back` in a numbered folder.
- **Accept** and **Take back** in the row of a file decide the whole file, including empty and binary files. **Accept all** and **Take all back** apply to the full list.

Unanswered changes stay visible. If either version changes before a decision, review the refreshed diff. An unsaved source draft stays in its open file. Review compares the recorded and on-disk files only.

Only a person can answer. Until the last change is resolved, the engine blocks agent edits, starts, builds, tests, packaging and goal measurements. A person can still start the game. Terminal programs retain their own file permissions.

One thing stays possible, and a person should know it. The check for numbers reads the source of the rules. It follows names, constants, functions and lists, so a speed that is put together from 0 and 1 is refused, but it proves nothing about somebody who hides a number on purpose.

What an agent cannot do, whichever program it runs in:

| It cannot | Because |
|---|---|
| make a game in a folder that is there, or inside of the engine or of the open project | `new_game` refuses it. It takes a level only from the open project, and it refuses while a change from outside waits for the person |
| leave a game behind | a game without a window ends two seconds after the server that started it is gone. One that holds changes which no file has, or that somebody else uses, goes on |
| choose a folder, or name a path outside of the project | `open_folder` follows the window of the person, and tasks and `check_levels` refuse such a path |
| pass options to a program or to the compiler | tasks refuse a word that begins with `-` |
| use the commands that move an object by hand | `level_weather`, `level_ground`, `level_light`, `level_add`, `level_change`, `level_transform`, `level_align`, `level_paste`, `level_lamp` and `level_mark` are for the window of the person, and a game with a level editor of its own takes no keys and no mouse from an agent. `edit_level` does the same work in numbers, and `repair_levels` moves a thing to mend a fault that the checks have measured. Both list each change |
| write a goal, approve a request, accept a file, write to the agent in the chat | only a click in the window does it, and the session of the editor has no command for it |

## A game for agents

A game with `application.App` answers all common commands without a line of code. Two calls make it easy to talk about, and they cost nothing while nobody is connected:

```blood
app.publish("points", game.points)
app.label(gate_instance, "Gate")
```

`check` and `run` then take `{"value":"points","above":10}` and `{"object":"Gate","visible":true}`. All instances with the same label count as one object.

A game can offer commands of its own:

```blood
app.offer_commands([harness.CommandInfo { name: "jump_to_wave", about: "Starts a wave.", parameters: [harness.Parameter { name: "wave", kind: .Integer, about: "Its number.", is_required: true }] }])
```

It takes them once a frame with `app.take_commands()` and answers each with `app.answer` or `app.refuse`. `samples/flooded_ruin` and `rules_game` offer the commands of `level_commands` this way. A level change takes effect in the running game and `level_save` writes the file.

## Without the MCP server

Two variables turn the harness on:

| Variable | Meaning |
|---|---|
| `HEMOGLOBINE_HARNESS` | `offscreen` draws without a window, `window` shows one |
| `HEMOGLOBINE_PICTURE` | The size of the picture without a window, such as `1600x1000@2` |

The game then writes `~/Library/Caches/hemoglobine/sessions/PROCESS.json` with the path of its socket. Each line there is one JSON object: `{"id":1,"command":"look","arguments":{"object":"Gate"}}`. The answer has the same `id`, and a `result` or an `error`. The command `commands` lists everything that the game takes.

A picture does not go through the socket. The answer of `look` names a shared surface of macOS, and the reader sends `release` with its number when it has read it.

`describe` reports `shaders.revision`, `shaders.is_reloading` and `shaders.is_watching`. A rules game publishes `files_reloaded` and `file_notice`. The editor command `state` lists `drafts` with `panel`, `file`, `detail` and `notice`. After starting Starter from the new project template, a person runs `python3 -I tools/hot_reload_check.py run --out DIR` to apply planted faults.

A game says with `app.note_unsaved_changes` what would be lost at its end. `quit` refuses then and names it, and goes on with `{"discard_changes":true}`. The MCP tools `stop_game`, `start_game` and `open_folder` do the same, but only for a game that the agent started itself. Changes in a game of the editor belong to the person.

A game without a window ends by itself when nobody asks it anything for ten minutes. One with unsaved changes sleeps until somebody asks. An app of a game, from `make_app` or `tools/app.sh`, has no harness: a player's app opens no socket.

## Percentiles of processor times

Send `record_timings` with `{"on":true}` to record how long each processor part of a frame takes. Send `{"on":false}` to stop and `{"clear":true}` to drop what is recorded. A recording that starts again continues with the same samples. While it is off, nothing is stored.

`timings` returns the parts in the order of the page Profiler. `count` is the number of samples of a part since the last clear, with one sample for each frame in which the part ran. `stats` has the mean, P50, P95 and P99 of its last 2,048 samples. Each percentile is the smallest sample that this share of the samples does not exceed, so it is always a measured time. `worst_ns` covers the whole recording, including samples that have left the store. Add `{"samples":true}` for the stored samples, with the oldest first. All times are in nanoseconds.

The game sorts only to answer `timings`. For a clean recording, stop it before you ask. While the page Profiler is open, it asks with `since` for the newer samples twice a second, and its view **Recorded** shows the same numbers, computed in the editor. **Record**, **Stop recording** and **Clear recording** stand in the menu with the three dots. The editor action `measure` does the same with the name `record`, `stop` or `clear`.

**Export CSV…** in the same menu asks for a place and writes the samples behind the shown percentiles. The view **Recorded** then shows the path of the file, or why it could not be written. The editor action `measure` with the name `export` takes a `.csv` file inside of the project as `text`. The game command `export_timings` writes the same table to `out/timings.csv` in the folder of the project and answers with the path.

The columns are `part_number`, `part_name`, `sample_index` and `time_ns`. The parts have the order of the page and count from 0. Sample 0 is the oldest of its part, and a part has at most 2,048 lines. Two parts can share a name under different parents, so group by `part_number`.

## Measuring a Mac window

Use `HEMOGLOBINE_HARNESS=window`, `HEMOGLOBINE_QUALITY=high` and `HEMOGLOBINE_FULL_DISPLAY=1` for a full-scale capture. The last setting requests full screen and fixes the main camera at 100% of drawable pixels after preset and menu changes. It leaves the effect budget alone. Wait for the full-screen transition. Script pictures and offscreen windows cannot measure display performance.

The `profile` command with `{"seconds":1,"history":true}` returns up to 180 recent frames. Check `dropped`, each frame's `omitted`, `render.omitted` and `render.direct_views_omitted` before using it. Treat this short history as a diagnostic sample. A full route also needs a presentation trace counting distinct displayed frames. Queue submissions and the harness frame rate cannot establish that count.

The reply also holds `sound`, which counts from the start of the sound and not from the start of the capture. `last_us` is the time that the last block of sound took, `longest_us` the longest time of any block, and `slow_blocks` counts the blocks that took longer to make than they play. `limit_us` is how long the last block plays: a block of 512 samples at 48,000 per second lasts 10,667 microseconds. Without `history` the last line of the report gives the same values. A game without a sound output, such as each game without a window, has no `sound`, and `silence` says why. `sound_buffer` holds `length_us`, the length of the output buffer that the device took, and `gaps`, how often it ran dry since the sound started. It is absent on Windows. In the editor choose **Run in own window** in the run options, open that game on the start screen, press **Measure** on the page Profiler and choose **Averages** to see the rows of **Sound**.

- `render` records drawable and scene dimensions, the display's backing size, full-screen flag, refresh rate, rate reduction and worker pool width. Reject any interval in which the scene is absent, the window leaves full screen or scene pixels differ from drawable pixels. Check the drawable against the active display and account for any screen area the system reserves.
- `view_parts` identifies the thread, view, cull and sort times in nanoseconds. The CPU sums can overlap. Compare `Views elapsed` for wall time. The merge is included in elapsed time. Instance updates include the first row copies. `slot` and `since_frame` identify the last contents of that ring slot. Only `since_frame == 0` indicates fresh storage. Slot zero recurs normally. `row_copies` counts actual copies, including corrections after bone placement.
- Queue wait and pass readback, drawable acquisition, frame submit and worker recording have separate rows. GPU timings come from completed frames. Check the matching `window.cpu_serial` and `window.gpu_serial`, the valid and pending flags and `skipped_drawables`. A `had_look` interval includes a separate inspection camera. Repeat the route without inspection requests for clean timing.
- `submit` holds clock values of one window submission in nanoseconds. `recording_end_ns` is the latest end of a recording job. `submit_start_ns` and `submit_end_ns` bracket the commit on the frame thread. `next_start_ns` is taken when the next frame begins. `gpu_busy_at_next_start` says that the GPU had not completed this submission at that moment. A frame without a window submission has no `submit`. `python3 -I tools/profile_crossing.py report FOLDER` evaluates these fields.
- `camera_draw_steps` in `describe.visibility` counts the draw steps of the camera list of the models: one for each material of each visible model and level of detail, however many copies it has. `camera_triangles` counts the triangles of the same draws, with each copy. Both belong to `submitted_serial` and count what the list asks for, before the depth pyramid rejects hidden rows.
- In history, `render.visibility_serial` identifies the scene submission. The renderer fills `render.camera`, `render.terrain` and `render.canopy` independently when their results arrive. Use only a result with `valid` set and a matching `serial`. A valid zero is measured or direct. A missing result can still be pending when the capture ends. An invalid result carries a `reason` such as a busy readback slot or unavailable Metal counters. `skipped` is cumulative in the order results arrive. A late result for an older frame can carry a higher count, so do not subtract adjacent frame values. Look and probe submissions can create gaps in this sequence. Window serials and history row numbers have separate sequences.
- `render.direct_views` records the CPU model lists for that same `visibility_serial`. Each `index` identifies a list in this submission, with zero reserved for the camera. Match it to `view_parts[].view` where available. Each list gives the `direct` row count and a `reason`, including shadow passes, transparent ordering and inspection probe selection. The reason `occluders` names the rows that the surface pass draws before the pyramid, and `water mirror` those of the water mirror. `render.mirror_models` gives the same count by itself, 0 without a mirror. The history keeps up to 192 lists independently of worker timings. A positive `direct_views_omitted` means the list is incomplete. Room reports its separate reflection submissions in `reflection_profile.faces` through the `values` command. [Match visibility and timing within each face](guide/picture.md#reflections).
- In `describe.visibility`, the CPU lists and `mirror_models` follow `submitted_serial`. Each of `camera`, `terrain` and `canopy` carries its own most recently completed serial. Compare only valid results. Direct and eligible rows partition the submitted set. Indirect and rejected rows partition the eligible set. A row can feed several material draws. `HEMOGLOBINE_GPU_OCCLUSION=0` selects direct drawing for a matched comparison.
