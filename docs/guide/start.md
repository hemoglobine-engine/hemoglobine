# Start a game

## Start

A person makes a game in the editor:

```zsh
tools/editor.sh
```

`tools/editor.sh --app` makes `out/Hemoglobine Editor.app`, which opens from Finder. The app begins with the start screen: the recent projects, the samples of the engine, "Open…" (⌘O) and "New project" (⌘N). "New project" asks for a name and a folder. A click on the folder opens a folder dialog. "Create" makes the game, opens it and starts it. ⇧⌘O goes back to the start screen. The name of the project at the top opens a menu with the recent projects, the samples, "Open…" and "New project…".

From a terminal one command does the same, with the same steps and the same template:

```zsh
tools/new_project.sh "My Game"                                        # beside this engine, in the folder my_game
tools/new_project.sh "My Game" ~/games/my_game                        # in this folder, which must not exist yet
tools/new_project.sh "My Game" --level ../old_game/level.json         # begins with a copy of this level
tools/new_project.sh "My Game" --json                                 # the answer as one JSON object
```

It names each step, and at the end the folder and the commands that build and start the game. `--package` gives the package another name than the one that comes from the title.

`--level` takes the `level.json` or a `*.level.json` of a project. Its kinds, checks, prefabs, models, materials, textures, sounds, ground and timeline come along, and so do the levels behind its doors. Files with a licence or a source, such as `LICENSE.txt` or `SOURCES.md`, come from the folders of these files, and from the folder that a model was imported from. The answer names them, or says that there are none. The rules and the numbers are those of the template. A level with another name than `level.json` keeps it, and `levels.json` makes it the first one.

| Exit code | Meaning |
|---|---|
| 0 | The project is there |
| 1 | A step failed |
| 2 | Wrong use: an unknown option, no name, a name or level that cannot be used, or a folder inside of the engine or of the project around it |
| 3 | The name belongs to a part of the engine |
| 4 | The folder is there already. It stays as it is |
| 129, 130, 143 | The terminal was closed, ctrl-C, SIGTERM |

The game grows in a hidden folder `.work-…` beside its place, and gets its place when it is whole. A run that fails or is stopped takes that folder away. After `kill -9` it stays and can be deleted.

An agent has the tool `new_game` for the same work. It makes a game only when the person wants one. The person opens it in the editor, and `open_folder` of the MCP server follows them there.

The new game has its own Git repository with the engine at its last commit as a submodule in `engine/`, the project template files, a font in `assets/fonts`, a `package.lock` that Blood makes, `.mcp.json` and the skills of the engine. Changes of the engine that are not committed are not in the game, and the editor says so. If the last commit of the engine has no editor and no agent tools yet, no game is made: commit the engine first.

Start the game in the editor, or in its folder:

```zsh
blood run my_game.main
blood run my_game.main -- --script "wait 1"      # arguments for the game follow after --
```

The editor command "Make app" (palette, ⌘K) and the MCP tool `make_app` make the macOS app.

"Make web page" and the tool `make_web` build the game for a browser, into its folder `out/web`. The game needs two things: a struct `Game` with the calls that `web/frame.blood.txt` names, which draws rectangles, and a file `web.json` with its title and the art that goes into the page:

```json
{
  "title": "snake",
  "art": {
    "models": ["assets/models/cell.body"],
    "letters": { "font": "assets/fonts/PirataOne.ttf", "sizes": [30, 60], "texts": ["paused"], "signs": "0123456789" }
  }
}
```

### Undo in the active document

Bring a file to the front or edit a value to make that document active. Press **⌘Z** to undo and **⇧⌘Z** to redo. An empty history leaves other documents alone. The picture, the outline and the pages of objects, light and weather share the running level’s steps. While **Paint in view** is on, the brush uses Terrain’s steps.

Hold the undo button beside the names of the open files to see the steps, with the newest at the top. The checkmark shows the current step. Choose an earlier row to go back or a later one to go forward. The menu shows up to 14 steps. The row **Open** with the name of the file goes back as far as the document still remembers. Making a new edit after going back replaces the later steps.

Materials, particles and cutscenes keep the last 200 edits. Successive changes to the same field or slider within a second usually form one step. Turning a preview, playing it and moving the time cursor add no steps. An **Undo** right after an edit of the level waits until the game has taken the edit. **Record key** is separate from editing the key. Undoing a recording restores its draft. Save writes the current result. Undo after saving changes the draft, so save again to update the file.

Terrain, Level, Animation, Dialogue, Thoughts and Code use their own histories and limits. Wait for Terrain to finish updating and finish typing a dialogue field before jumping. Older games may expose only the adjacent level steps. Reopening or reloading a document starts a new history.

### New project files

The editor and `tools/new_project.sh` use [the project template](../../templates/new_game/) to create an empty level with a `PlayerStart` point. You can move and jump immediately. The engine handles the window, menus, settings, input and one save slot. It reloads numbers, kinds and the level while the game runs.

| Project file | What it holds |
|---|---|
| `main.blood` | The title, shader and font paths and a call to `rules_game.run` |
| `rules.blood` | The saved state and the functions that start a round, advance one fixed step and describe the picture |
| `numbers.json` | Settings for the rules, such as jump height |
| `effects.json` | Optional [player effects](player_effects.md) for hunger, poison, ability use and quest rewards |
| `kinds.json` | The field and the palette of shapes and models |
| `level.json` | Original scene and default starting level |
| `*.level.json` | Other playable scenes beside the original |
| `levels.json` | Optional starting level and reset choices |
| `rules.json` | Walker dimensions and any level checks you add |

When upgrading a project that calls `rules_game.run`, add `asset_cache.Pages` beside `platform.Rt` in the `provide` block of `main.blood`. The terrain renderer uses it to cache levels of detail. New projects already include it.

### Several levels in one game

1. Choose **New level…** in the plus menu beside **Files** in a rules game. Enter a new name such as **Courtyard** and choose **Create** for an empty scene with a `PlayerStart` point. For an independent copy of a saved level, right-click it in the list of files, choose **File details** and then **Duplicate level** in the "…" menu. The editor adds `.level.json` to the name.
2. Click a level in the list of files to edit it. Save the current scene first. Each switch starts a fresh editing history. Kinds, prefabs, terrain, timeline, numbers and rules belong to the project. Object IDs, lighting and placement belong to the level.
3. Right-click the level that should open at launch and on **New Game**, choose **File details** and turn on **First level**. Opening a level to edit it leaves this choice alone. Without `levels.json`, games still start in `level.json`.
4. Press ⇧⌘L and add a **Trigger box** at the doorway. On its page, enter the exact filename, for example `Courtyard.level.json`, in **Destination**, press Enter and save. The player travels when its position enters the box. Leave the field empty for an ordinary trigger. Turn on **Once** to allow one use per remembered visit.
5. To travel from rules, read `world.level` and return the target filename in `Shown.next_level` on a fixed step. Clear the request before asking for the same destination again. A rule takes priority over a door on that step. The first visit starts the rules in the destination world. Put the player at `PlayerStart` in your start function.

**Continue** restores the active level, other visited levels and player effects. Returning restores each level’s saved rules state, elapsed time and trigger history, including the player’s last position if the rules store it. The player clock keeps advancing across trips, so entering another scene cannot restart poison. Turn on **Reset on entry** in the details of a level to start that scene fresh on travel. Loading a slot still resumes the active scene. A legacy slot resumes `level.json`. Keep filenames stable, since doors and slots use them directly.

The optional `levels.json` can contain `{"first":"Courtyard.level.json","reset_on_entry":["level.json"]}`. The checker reports missing destinations. The harness command `level_open` takes a `file` argument for editing. Read `play_world` for the active `level` and remembered `visited` files. Goal measurements use the starting world and do not simulate trips between scenes.

### Paint in the game picture

Start a rules game and open **Terrain** in the group **World**. For a flat project choose **New terrain** in the plus menu beside **Files**, press **Create terrain** once and let the game load the grid. Turn on **Paint in view** under **Brush** to enter **Edit**. Move over the ground to see the brush radius in metres. Hold the left button to raise a hill, or drag to shape a ridge. Choose **Lower**, **Smooth**, **Flat** or **Noise**, or the tool **Paint**, to change the ground in another way. The brush targets terrain, even behind a model. Only visible ground shows the rim.

Release for one **Undo** step. Escape cancels the current stroke. Turning **Paint in view** off returns to the map and **Play** restores the saved ground in the game. Both keep the draft. **Reload** in the "…" menu discards the draft. ⌘S writes `terrain.json` beside the level, exits the tool and lets the game reload it. Use the overhead map to place individual trees and assign materials. Save those changes before previewing them in the picture.

### Height and paint layers

Open **Terrain** and choose **Sculpt** or **Paint**. Your original ground stays at the bottom as a read-only base. The first stroke above a bare base creates a layer. The plus of **Layers** adds a height layer while **Sculpt** is chosen, and a paint layer for any ground material while **Paint** is chosen. You can add up to eight layers. Selecting a row picks the matching brush type. The highlighted row is the target.

- Layers apply from the base upward. **Up** moves the selected layer closer to the top. **Down** moves it closer to the base. The layer keeps its number.
- Turning **Visible** off reveals what lies below. Turning it on restores the contribution. **Locked** blocks strokes until you turn it off. A hidden layer also refuses strokes. You can still change a locked layer’s visibility, strength and order.
- Drag **Strength** under **Layers** to set how much the layer counts. Zero gives the same ground as hiding the layer. **Strength** under **Brush** affects new strokes only.
- Try a hill below a flattened patch, then move the hill above the patch. Two additive height strokes alone have the same effect in either order. Paint order matters where the colors overlap.

Use **Undo** and **Redo** for layer changes as well as strokes. Hand-placed trees and the material palette are shared across the stack. Replacing a material changes every use of its channel. ⌘S writes the [landscape blocks](world.md#landscape-layers) and updates `terrain.json`. Keep them together when moving a project. Old terrain opens without conversion until you save.

Projects without that file keep their flat field. Use `world.ground_at(x, z)` in rules to read the sculpted height at any position. The goal solver uses the same surface for landings and the edge of the field. Existing rules that read `world.ground` still get the flat field height.

The project template samples the ground under the player at the start and end of each step. It keeps the level’s solid objects, allows small steps up and down, and blocks a rise above the ball’s step height. Older projects can adopt `move_ball` from [the project template](../../templates/new_game/rules.blood.txt). Each actor needs its own sample. The check uses the feet at each end of the step and can miss a narrow ridge crossed entirely within one step.

### Ground materials

In **Terrain**, choose **Paint**. Each slot under **Materials** has a name and the colour that it has on the overhead map. Click a slot to select it. Add a paint layer if a height layer is selected.

While **Paint in view** is off, choose a preset such as `gravel_road` or a project file such as `assets/sand.material` with a [packed terrain pair](world.md#paint-the-ground) in **Add** to extend the palette up to 16 slots. This selects the new slot and leaves existing paint in place. **Replace** changes the selected material on every paint layer and road. Undo and redo work for both operations. Save the palette with ⌘S and wait for the game to reload before painting in the view.

The picture blends up to four materials at each spot. Stronger paint takes priority. If two weights tie for the last place, the lower slot number wins. Texture height shapes the visible transition. The map shows the paint mix before texture detail. Weaker contributions remain in the layers and can resurface when you hide an edit.

### Roads and paths

Start a rules game with saved terrain. In **Terrain**, choose **Roads**. Click the ground twice to make a road. Keep clicking to bend and extend it. The rings mark control points. The bed follows the slope along its length and levels the ground across its width. The verge blends into the existing landscape.

- Select a road by its row or a ring. Drag a ring to move the road and uncover the previous ground. Escape cancels a drag. Undo and Redo treat a drag as one change.
- Use **Width** for the full bed and **Verge** for the fade on each side. Each drag of a slider is one undo step. Narrow the bed for a path. Pick a material from the terrain palette in **Surface**.
- Press the plus of **Roads** to start another curve. Cross the first road, end near its centre or Shift-click an existing ring to join it. The engine rebuilds junctions from the current positions. The two roads keep separate control points.
- **Remove** reveals the layers below. Choosing another tool returns to the map with the changes in your draft. ⌘S keeps the [editable curves](world.md#road-curves) and reloads the game. An isolated first point stays outside the saved data.

### Rivers and lakes

Start a rules game with saved terrain. In **Terrain**, choose **Water**. Click two points on the ground to cut a river, then click again to extend the bend. The higher end becomes the source. On level ground, start upstream. Adjust **Width** and **Depth** in metres. Make the width several grid cells across for a clear channel. Dark, glossy banks follow the water.

Choose **New lake** and click inside a depression. **Level** sets the surface elevation in world metres. Its slider moves in steps of 0.05 metres. Lowering the surface to the seed's height empties the lake. Above a saddle the water can spread into a neighbouring valley, all the way to the map edge.

**Foam** sets the depth at which the pale line along the shore ends, and 0 removes it. Each body has its own width and color. **Foam noise** under **All water** counts for all water. See [Shore foam](water.md#shore-foam). **Flow** and **Second copy of the ripples** count for all water that has a [flow map](water.md#flow-maps). **Height** under **Waves** also counts for all water. Above 0 it rolls one [large wave](water.md#large-wave) through it and shows the direction, length, speed, sharpness and fineness of the wave.

**Current**, **Stylized** and **Realistic** under **All water** set the whole look of the water at once. **Mirror**, **See the bed through the water** and **Darkening** can change after that. See [Water styles](water.md#water-styles).

Drag a ring to move a point or lake seed. Escape cancels a drag. Select an existing body in the list to adjust or remove it. **Undo** and **Redo** include the cuts. Choosing another tool leaves the draft in Terrain and returns the game to its saved ground. ⌘S keeps the [water shapes](world.md#painted-water) for play.

### Grass and scatter

In **Terrain** choose **Scatter** and turn on **Paint in view**. Set **Kind** to **Grass**, **Flowers** or **Rocks** and **Stroke** to **Paint**. Set **Radius** and **Density**, then drag on the ground. The patch fills as you drag and thins at its edges. Painting again keeps the greater density at each point. Choose **Erase** to clear just the selected kind across the brush, even where several kinds overlap.

Escape cancels the stroke. Undo and Redo each move one stroke. **Sculpt** and **Paint** return to the height and paint layers. On the overhead map you can also draw scatter strokes and see their coverage on release. **Trees** edits individual trees separately. ⌘S keeps the [density map](world.md#scatter-placement) with the landscape. The same densities reproduce the same placement when the game opens.

### Alpine forest

In **Terrain** choose **Biome** and turn on **Paint in view**. Set **Radius** and drag once from a flat onto a hillside. Look for grass blades and firs on the lower ground and exposed rock on steep faces. Switch to **Sculpt** and **Raise** on a height layer. The forest follows the hill as you sculpt. Hide the layer to see the old forest again.

- **Steep** and **Flat** each take a material of the ground palette. Choosing the other rule’s material swaps the two. Start with `cliff_side` and `leafy_grass`. Add a second slot first if the project has just one.
- **Rock from** sets the slope angle in degrees. **Firs below** sets an absolute height in metres. A change of a rule updates the whole patch. A small brush can miss all tree sites.
- **Erase** reveals the ground underneath. Hand trees and hand-painted scatter stay in place. The overhead map also accepts biome strokes. Escape cancels a picture stroke. Undo and Redo restore strokes and rule changes. ⌘S keeps the [recipe and mask](world.md#biome-rules).

### Add a model or change its material

In `rules_game` projects with `kinds.json` and `numbers.json` at the project root, use the list of files to make a model available in the level.

1. Choose **Import…** in the plus menu beside **Files** for a Blender, FBX, GLB or glTF model, review the files and choose **Confirm**. Skip this step if the project already has the `.body` file.
2. Click the `.body` file under **Models** and choose **Level kind…**. Give a new kind a unique name. It starts solid. If the model already has kinds, select the one to change.
3. Leave **Material** on **Original** for the model’s original surfaces, or choose a saved file such as `materials/oak.material`. A shared material covers every surface of every instance of this kind. **Original** removes the override.
4. Choose **Review**. Check the change and the files after **Also packs**, which lie outside the usual folders of an export. Keep models, materials and textures under `assets/`, `materials/`, `levels/` or `prefabs/` for automatic packaging. Other project paths can work locally and need a custom package.
5. Choose **Confirm** to update `kinds.json`. Once the game reloads, drag the model from the list of files onto the scene or press ⇧⌘L and choose its kind. If the model or palette changed on disk, choose **Reload sources** in the "…" menu, then review again. The original kind must still refer to this model.

Review and confirmation both decode the textures the model will use. Embedded material maps must end in `.dds` and resolve relative to the model folder. Shared material maps resolve relative to the project root. The model needs tangents for a shared material and texture coordinates for its maps. Saving a material decodes its maps. Normal, metallic and roughness, occlusion and transmission maps require linear DDS data. A terrain pair needs an sRGB BC7 `_height.dds` and a linear BC7 `_roughness.dds` with the same stem. Before renaming or deleting a texture, the editor checks references inside binary models. Rebuild any model that still uses the texture first. The editor also keeps the three required files `level.json`, `kinds.json` and `numbers.json` at the project root.

### Play a character from another program

1. Export the mesh with its skeleton and actions. Use metres, Y up and +Z forward for glTF. Apply nonuniform scale to the rig before export. For FBX use Blender 4.5 or newer on the import computer. Its [native FBX importer uses ufbx](https://developer.blender.org/docs/features/code_layout/) and passes the takes through the background GLB export. Games need neither tool.
2. Choose **Import…** in the plus menu beside **Files** and pick the original glTF, GLB, Blender or FBX file. Review the paths and confirm. A skinned mesh adds `assets/models/NAME.character` beside the ordinary static `.body`. Keep the packed GLB and the import settings in `models/` for rebuilds and source updates.
3. Click the `.character` file under **Characters** in the list of files. Under **Preview**, choose a **Clip** by name and press the play button. Pause it, drag **Time** or switch between **Front** and **Side**. The imported skin appears on the left and the dressed engine humanoid on the right. A skin without actions shows its rest pose. Keys with constant interpolation (STEP) switch at once, for the position and the rotation of a bone each on its own. The import log and the rows **Hard cut** name these bones, and a slow drag of the slider shows one clean switch.
4. For the comparison use a biped with engine names or common humanoid names such as Hips, Head, LeftArm, LeftForeArm, LeftHand, LeftUpLeg, LeftLeg and LeftFoot with matching right limbs. A Mixamo namespace is fine. Missing matches leave the source playable and the page names the missing joint. A file with no skin makes a static model only.
5. Use **Import settings…** to correct units or the up axis. Linked changes replace the character at its original path and reset the preview. A failed import keeps the previous files. A previously skinned source needs its skin on every save. Give a static replacement a new name.

**Materials** on the same page lists the materials of the character by name. Choose one, and a second copy of the character takes the right side. Change its **Color**, **Glow**, **Metal** and **Roughness**, and only the parts with this material change on this copy. **Changed** says how many parts these are. Choose the name again to bring back the engine humanoid. The page saves nothing. In a game the same change is one call:

```blood
let armour = skin.dress()
let parts = armour.set_material("steel", character_mesh.MaterialValues { base_color: math.Vec3.new(0.6, 0.05, 0.05), metallic: 1.0, roughness: 0.3 })
renderer.characters.push(character_renderer.CharacterInstance { model, matrices, materials: armour.values() })
```

`set_material` sets all four values of every part whose material has exactly this name, and gives back the number of these parts. An unknown name gives 0 and changes nothing. Keep one `Dress` for each copy that looks different. A copy without `materials` looks as the file says.

To place the character in a level, click its `.character` file, choose **Level kind…** and give the kind a name. Drag the file onto the scene, select the new object and write the name of a clip into **Clip** on its page. An empty field gives the rest pose. If the file has no such clip, **Problems** names the object and lists the clips. The list is right again as soon as the file has the clip.

The character pass requires Metal. It draws the base colour, glow, metal and roughness of each material and the strongest four weights per vertex. The import leaves textures, subdivision and distance detail to the static model. A character that a game opens straight from a GLB shows its textures, see [a GLB in a running game](picture.md#a-glb-in-a-running-game). The character keeps named position shapes for future use. Shape animation, constraints, animated scale and separate rigid accessories are outside the skeletal preview. Bake constraints to bones before export. See [the runtime format and calls](../model_format.md#imported-characters). A finished game can also open a GLB that a player adds, see [a GLB in a running game](picture.md#a-glb-in-a-running-game).

### Keep a model linked to Blender

Choose **Import…** in the plus menu beside **Files**, pick the original `.blend` file, review the paths and choose **Confirm**. Use a different filename for each model. Importing another source with the same stem replaces the link after review. The editor uses Blender on the PATH or in `/Applications/Blender.app`. Set `BLENDER` to a different executable, or set `HEMOGLOBINE_BLENDER_PYTHON` to Python with Blender’s `bpy` installed. The background export disables automatic scripts. GLB and glTF imports skip Blender.

Right-click the packed GLB in `models/` or its compiled body in `assets/models/` in the list of files and choose **File details**. Open **Import settings…**, edit the fields, choose **Reimport…** and confirm the changes.

- **Scale** multiplies all dimensions. Use 1 for the original size.
- **Y** as **Up axis** keeps the standard glTF orientation, including Blender’s normal export. **Z** turns an already Z-up file so its Z axis points up in the game.
- **Texture px** caps the longest side in pixels by discarding larger mip levels. Use 0 to keep the original size.
- **Automatic** as **Detail** builds distance-based levels of detail. **Full** keeps the original triangle count at all distances. **Smooth surface…** still uses the separate subdivision settings.

Save the original while the project is open in the desktop editor. The editor watches the source even with another file in front. It also tracks the local buffers and images of a glTF import. For a Blender model, save the blend file again after changing external textures. The converter stages the new files before replacing the body at the same path. Kinds, placements and material overrides stay in place. If conversion fails, read **Log** on the page of the file, fix the source and save again. The last good model stays in the running game.

Keep `models/NAME.import.json` beside `models/NAME.glb`. It records the settings and the last imported content fingerprint. A source inside the project uses a relative path. A source outside uses an absolute path, so import it again from its new location if you move it. The desktop editor checks for changes when a project reopens. A game running alone reads compiled assets. To rebuild from the packed GLB without the original, run `tools/models.sh models assets/models NAME` from the engine with the project paths adjusted as needed.

### Refresh previews and linked files

The page of a material watches its file and its maps. External edits reload a clean material. If you have a draft, choose **Save as copy** or **Reset to file** in the "…" menu to read the changed file. **Retry preview** requests another sphere after a failed preview. The sphere has a fixed sky and does not simulate terrain blending.

The editor refreshes the pictures of models and prefabs when the source or its dependencies change. During a refresh or after a failed update, the page keeps the last successful picture if one is available. A successful replacement takes its place. Renaming or removing the asset retires its old picture.

During an editing session, switching assets, kinds or projects keeps unfinished model overrides. Select the same model and kind to resume. If a model or prefab preview fails, repair the file named on its page and choose **Retry preview**. Fixing a missing texture also triggers a new preview on the next scan. If a texture changes after you reviewed a model override, review the kind again before confirming.

When the live rules game refuses an edit, the previous scene remains active. It watches the latest attempted files as well as the active dependencies, including preset terrain map pairs. Repairing a newly referenced file can trigger another reload. The watcher polls twice per second and checks modification time, metadata change time, file identity and size. An edit that preserves all four can go unnoticed.

Record each key before previewing. The cutscene checks movement, sound and light keys when you play or save it. These keys need objects, sound sources and lamps respectively. In rules projects it checks the saved active level with prefabs expanded, or the first level if no game is connected. A connected game with level tools also supplies its current items, including unsaved edits. If a target is missing, select its key, choose the right item, click **Use selection** and then **Update key**. Save level edits before saving the timeline. If a shared timeline targets an object ID that belongs to different kinds in different saved levels, the editor warns you. Check each binding. Use **Play anyway** or **Save anyway** to keep an intentional binding or a dynamic target that your game creates.

A camera key has an eye, an aim, a field of view and a path. **Curved** glides through the key and **Cut** jumps to it. **Selection** as **Aim at** keeps the camera on a level item, also while a movement track moves it, and three offsets shift the aim in meters.

**Strength** under **Shake** moves the eye by up to that many meters along each axis and the aim by 35 percent of the same movement. **Speed** gives the swings per second. Both ease to the next key inside a shot. The shake depends only on the keys and the time, so each playback shows the same camera. The player option **Camera shake** scales it.

A **Character** key controls an imported character’s position, turn, size, clip, start time in the clip and crossfade. Choose either **Character** or **Movement** for each object. Mixing both tracks for one object prevents playback and saving, even if the keys are at different times. Position, turn and size glide to the next key. The character’s box in the rules follows all three. When a clip repeats, discrete STEP channels switch directly to their first keys. Continuous channels smooth the transition. **Go on** as **Clip** goes on with the one before, and during a crossfade the old clip keeps moving until it is gone. **Stride** is the way that one loop of the clip covers. With it the steps follow the distance, and a foot on the ground stays where it is. Zero plays the clip in real time.

**Selection** under **Gaze** makes the character follow a level item with its gaze, also while the item moves. **Direction** takes a yaw that counts like **Turn**, so the same number looks straight ahead, and a pitch above the horizon. The eyes take a small turn alone, then the head, the chest, and last the hips and feet. Hips and feet turn only while the character stands. A rig without eye bones looks with the head. Planted feet and the gaze need a body with two legs and known bone names. The log names what a body cannot do. If a character or a clip is missing, playing and saving name the key, the clip and the clips that the file has.

**Contact sheet** in the "…" menu asks the running game of the project for six pictures of the saved cutscene, taken from the middles of six equal parts, and shows each with its time below it. Save the timeline first. If a character or clip cannot be resolved, or the simulated round requests travel to another level, the game refuses the sheet and keeps the previous file. The live game continues where it was.

Movement keys set the object’s world position and move its box in the rules on each fixed step. Before the first key the object stays at its authored position. The last key holds. Loading a save or reloading the files seeks directly to the round’s current time.

A **Music** track gives the timeline one song from the sound files of the project. **Repeat** starts it again at its end. Volume keys go from 0 to 1, and the volume changes evenly between them. Before the first key its volume holds already. The song is equally loud wherever the camera stands. It rests while the game is paused, goes on from the same place, and stops with the timeline. After a loaded save it continues at the time of the round. A second song is refused, and a missing file is named before the cutscene plays or is saved.

A **Subtitle** key has a text and a duration, and its bar in the lane is as long as the line stays. The game draws the line low in the picture and above the sound captions, with the text size and the subtitle background that the player chose. A line without a text or a duration, a line that ends after the timeline and two lines that overlap are refused, and the message quotes them.

Dragging a keyed object or its parent previews the authored placement. Releasing the handle resumes the timeline, so edit the keys to change its path. Saving the level leaves the path in the timeline file. A moving box updates its contact location each step. It does not carry riders or sweep the space between steps.

### Package a macOS app from the command line

Run the engine’s `tools/app.sh` from the game folder. Its first lines list the arguments. It builds `mac_app` with Blood and shares the editor’s steps for files, icon, property list and signature. Both paths include `rules.json`, `terrain.json` and the terrain presets when present. The app needs an arm64 slice. Its deployment target is the highest requirement of the staged executable and linked libraries, with a minimum of macOS 14.0. The packer checks the signature before installing the app.

Mac build profiles link Metal libraries offline. The packer checks them against the installed sources and generated headers. The app loads those binaries directly and reports a missing or damaged library without falling back to a developer compiler. Regenerate older packs before using them with a profile.

The legacy file-list mode without a profile or a supplied pack can start the game once with `--pack-shaders` to collect project-specific Slang entries. That mode still compiles Metal source on the player's Mac. List the game’s own shaders in `AppConfig.shader_files`.

Use `tools/app.sh --profile` from a game folder after **Save profile**. This uses the saved Mac name, icon, extra project paths and output `out/Name.app`. Without `--program` it links the current source with `--release`, as **Export** in the editor does. Supply `--program PATH` to pack an existing executable instead, or `--compiled-shaders DIR` to reuse a verified pack. Choose another name if the app exists. The editor reports an external profile change on the page **Export** so you can review unsaved settings before choosing **Reset** in its "…" menu.

Use `--with-engine` to select the editor profile layout. This adds engine shaders and starter fonts. Omitting file arguments selects the editor’s project files listed below. Explicit files replace that list. Include any custom shader sources under `shaders/`.

Use a profile or pass `--compiled-shaders DIR` to package without starting the supplied program. The checks for a supplied pack depend on the layout.

- **With `--with-engine`**, supply the universal engine pack described below. The Mac packer verifies the installed copy against both the current engine and the staged `Resources/shaders` sources before signing. A project override can invalidate an engine pack.
- **Without `--with-engine`**, supply the project files explicitly, including the shader source folders. The Mac packer checks that the directory contains both `.metal` and `.spv` files. You must match the game’s sources, entry points and generated headers yourself.

### Prepare a reusable engine shader pack

Run these commands from the engine root. Choose a new output folder. The first command builds and checks the pack. The second checks an existing pack independently.

```sh
tools/pack_shaders.sh out/PACK
tools/pack_shaders.sh --verify out/PACK/compiled_shaders
```

Pass `out/PACK/compiled_shaders` as `--compiled-shaders`. Keep the rest of the pack beside it for the Windows slot checks. The verifier builds from the current checkout and checks the content digests for the required Slang entries and linked Metal libraries. A missing, ambiguous, stale or damaged required entry fails verification. The offline `inventory.json` lists the resolved files, generated header names, entry points, expanded source digest and linked binary for each library. All four quality profiles share the pack. Quality and feature switches select passes, dimensions and settings at run time.

The Mac pack includes one extra Metal kernel. `probe_grid_metal.slang` uses the shared lighting code with hardware triangle queries. It has a separate binding check and a linked library for Highest. The software probe remains available at every quality level and on devices without ray queries.

The Mac profile merges the project's `shaders/` folder with the engine shaders. Keep libraries and includes directly in this folder. The packer reserves `game_headers.slang` for offline header checks. Declare each extra Slang library and the exact header strings supplied to `AppConfig.shader_files` and `shader_headers` in `shaders/libraries.json`. For example, a project that adds `tint.slang` can use

```json
{"libraries":["tint"],"headers":[{"shader":"tint","slang":"static const float4 TINT = float4(0.08,0.16,0.24,1.0);"}]}
```

A game with a renderer of its own can keep Metal files in this folder that it compiles itself at startup. Name each of them without its ending under `metal`, for example `{"metal":["ground","trees"]}`. The packer leaves them as they are and refuses a name that belongs to an engine file. Open them with `only_metal` of `shader_library.Shaders.open`, because the engine puts its Slang files into the same folder of the app, and its Metal helpers into `shaders/metal`.

Keep sources and includes together in that folder. Use simple names with letters, digits and underscores. The offline tool checks the declarations and follows the includes. It cannot inspect the configuration inside the executable. An undeclared source fails packaging, and a mismatch between the supplied headers and the executable can still fail startup. The existing native Metal library is packed automatically.

By default the Mac profile builds from the merged sources. For reuse, run `tools/pack_shaders.sh --sources MERGED_SHADER_DIRECTORY out/CUSTOM` with a directory containing the engine and project files together. Check with `tools/pack_shaders.sh --verify out/CUSTOM/compiled_shaders MERGED_SHADER_DIRECTORY`. Supplied packs must satisfy both the engine and staged sources. Use the default build when overriding a built-in shader.

### Package a game from the editor

Choose **Export…** in the menu beside **Run**, or press ⌘K and search for **Export…**. Set **Platform** to **macOS** or **Windows**. Pick a **Name** and an optional square PNG as **Icon**. **Icon** lists the PNG files of the project. The Mac uses the image for the app icon. Windows uses it for the game window. The executable keeps its original icon in Explorer.

**Save profile** in the "…" menu writes both targets to `build_profiles.json`. The Windows SDK and redistributable paths stay in the editor session. Clear **SDK folder** to use `LIB`. Leave **Runtime** blank if the PC already has the Visual C++ x64 Redistributable.

**Export** uses the settings on screen and the saved game files. It makes a release build in a new `out/Name.app` or `out/Name-Windows` inside the project. Use a new name to keep an earlier build. The page shows the current step, elapsed time and output. Choose **Stop** to cancel or **Hide** to go on working during the build.

Both targets include engine shaders and starter fonts. They supply missing night sky files in `assets/sky` from the engine. Project copies of `moon.png` and `stars.bin` take precedence. Keep both together to see the same [night sky](picture.md#sun-air-stars-and-moon) during development and after export.

Both targets include these project files when present.

- `assets/`, `materials/`, `levels/` and `prefabs/`
- `level.json`, `levels.json`, root `*.level.json` files, `kinds.json`, `numbers.json`, `rules.json` and `terrain.json`

The engine samples also include any shared models, textures or data listed in `tools/sample_assets.tsv`. Each file keeps its path relative to the engine. An independent project with the same name gets its own files only.

The package holds no graphics quality. The player chooses it in the game. The Mac build uses the offline Metal pack described above. The Windows build uses the offline shader packer below.

A Mac profile can name more project paths in `mac.resources` of `build_profiles.json`, for data that the packer does not find by itself. The command-line Mac profile reads them too and uses the saved icon if none was specified. The packer follows known level, prefab, model, texture and sound references and rejects missing files, ambiguous destinations and paths leading outside the project. The signed `Resources/resource_manifest.json` lists each other resource with its size and SHA-256 digest.

### Pack a Windows folder on macOS

Build a Windows x64 executable with the Windows SDK and the linker on your path. This example uses the built-in shaders and the assets of `hello`. Run it at the root of the engine.

```bash
sdk="$HOME/.local/share/hemoglobine/windows-sdk"
export LIB="$sdk/crt/lib/x86_64;$sdk/sdk/lib/ucrt/x86_64;$sdk/sdk/lib/um/x86_64"
mkdir -p out
~/.blood/bin/blood build hello.main --target x86_64-pc-windows-msvc -o out/hello.exe
tools/windows_app.py --program out/hello.exe --assets samples/hello/assets --app out/Hello-Windows
```

The destination must be new. By default the packer checks the executable, builds the engine shader pack on the Mac and validates the SPIR-V. To reuse a pack, pass `--compiled-shaders PATH/TO/compiled_shaders`. Windows runs the engine verifier above, then compares the Metal and Vulkan slots. It copies the original SPIR-V files for binding rewrites at runtime.

The executable sits beside `Resources`. At startup that folder becomes the working directory. The game can open `assets` and the engine reads `shaders` and `compiled_shaders`.

For games with levels, rules or material folders, replace `--assets samples/hello/assets` with `--project /path/to/your/game` and supply the matching executable. This includes the standard project files of an export. Both options supply missing starter fonts. For additional game data, repeat `--data` for each JSON file. The Windows packer also looks for `terrain.json` beside the assets directory. The Mac packers look in the project root. When they find that file, they include it and its linked landscape blocks and fill missing presets in `assets/terrain` from the engine.

Use `--runtime PATH/TO/VCRUNTIME140.dll` with the x64 DLL from the redistributable, or install the Microsoft Visual C++ x64 Redistributable on the PC. Windows needs Vulkan 1.3. The character renderer still requires Metal. A cross-build checks linking. The packaging tool verifies the shaders. A Windows machine is needed to check display, audio and input.


### Inspect packaged samples

`tools/inspect_bundles.py` reads installed files without starting the game. Run it from the engine root with the name of a sample, the original shader pack and one or both package paths.

```sh
python3 -I tools/inspect_bundles.py outpost out/PACK/compiled_shaders \
    --mac out/Outpost.app --windows out/Outpost-Windows
```

It checks the project and shared files, fonts, shader sources and compiled entries. On macOS it checks the signed manifest, arm64 architecture, deployment floor and signature. Pass `--compare-mac SECOND.app` to compare two Mac resource manifests. For Windows it checks the x64 executable format. Use a pack produced with the same sources and headers as the program. The comparison cannot determine which resources a future code path will request.

### Compare two Mac apps and check delivery

Compare the file lists, property lists, resources, unsigned executables and signatures of two exports.

```sh
python3 -I tools/mac_delivery.py compare out/Editor.app out/CommandLine.app --executable exact --shaders exact
```

Start with exact comparisons. Use `--executable linkage` to compare architectures, minimum macOS and linked libraries when independent links differ. Use `--shaders keys` to compare compiled shader names without their content hashes when independent packs differ.

Check one app for a valid signature, arm64 support, system dependencies, deployment target and complete profile resources.

```sh
python3 -I tools/mac_delivery.py standalone out/Editor.app
```

Extract the ZIP into a temporary directory, compare every file with the original signed app and verify the extracted signature.

```sh
python3 -I tools/mac_delivery.py archive out/Editor.zip --expect out/Editor.app
```

For launch and relaunch checks on a Mac without developer tools, copy `tools/clean_mac_check.sh` with the archives and follow the [clean Mac instructions](../mac-engine/builds.md#live-sessions).

## The editor

```zsh
engine/tools/editor.sh .
```

It shows the running game with its objects, its light and its level, and builds it again with ⌘R. [`docs/harness.md`](../harness.md) lists what it has.

### Source files

Click **Code** in the list of files to expand it, then click a file. Other text files such as `kinds.json` stand below the groups. The centre shows line numbers and syntax colours. You can edit files in the open project. Files outside it, including a separate engine checkout, open read-only. Scroll sideways with a trackpad or Shift and the wheel. Click a blue compiler location in **Problems** to open the file and highlight the line. The local source link in **Log** uses the same view.

Click in the text to type. Drag or hold Shift and use the arrows to select. Double-click a word to select it. Option and the left or right arrow move by words. Use ⌘C to copy, ⌘X to cut, ⌘V to paste, ⌘Z to undo and ⇧⌘Z to redo. Press **⌘S** to save, even halfway through editing a rule. On Windows use Ctrl for these shortcuts.

Press **⌘J** to switch between code and the game without losing edits. **⌘W** closes the file in front. With only one file open that is not a source file, it closes the editor. A dot beside the name of a file marks unsaved edits. Closing a source file, a dialogue, a file of thoughts or a cutscene with such edits offers **Save**, **Don’t save** and **Cancel**. Closing the window or changing projects asks the same for each of them and for materials, particles and terrain. Cancel keeps the draft. Opening another file keeps the edits and asks nothing.

If another program changes or removes the file, saving stops and your draft stays open. Copy any edits you want to keep before discarding the draft and reopening the file. In a recorded project review outside changes in **Problems**. To use another editor, choose **Open in external editor** from ⌘K. The view reads UTF-8 files up to 8 MB. File types unknown to the Blood syntax package use plain text.

#### Results after saving

Save a Blood file to run `blood check` for its project in the background. A check that passes shows nothing. A failed check opens **Problems**. Click a location there to jump to the line. Red line numbers and underlines mark errors in the saved text. Editing hides the marks in the draft. Save again to refresh them. A check leaves the running program alone. Use **⌘R** to build and run the new code.

While a development game is connected, save a watched shader or data file and use **⌘J** to see the result. Rules games watch `level.json`, `kinds.json`, `numbers.json` and linked assets. For a project shader, put the file in the project's `shaders/` folder before starting the game. A rules game started with the harness looks there first and uses the configured shader directory for the remaining files. Keep the same file name and shader interface, including for an overridden include.

A failed reload keeps the last working version in the game. Save a correction to try again. The editor checks JSON syntax even without a running game. For live errors it uses the reported location in the saved file. Messages without a location stay in **Problems** or **Log**. A file the game doesn't watch has no live preview. A level with unsaved scene changes keeps those changes until you resolve them.

### Terminal

Open **Terminal** in the drawer at the bottom. Blood Terminal starts your interactive shell in the open project’s folder. Drag the upper edge of the drawer to make more room for `vim`. The shell runs with your account’s permissions. Commands typed here can change files directly. The editor’s existing review of outside changes still applies.

- Click the grid to type. Control keys and Escape go to the shell. Click the picture or another part of the window to use its shortcuts again.
- Use the wheel or trackpad to scroll through history. Press ⌘F and type a search. Return goes to the next match, Shift–Return to the previous one, and Escape closes Find.
- Drag across text and press ⌘C to copy it. Press ⌘V to paste. Confirm a paste containing line breaks or control characters only after checking the text.
- Switching to another page of the drawer keeps the shell running. After `exit`, use **Restart shell**. Changing projects or closing the editor ends the session, so save work in the shell first.

The editor embeds Blood’s `ui.terminal` pane. Its `LocalSession` runs on a worker. The editor presents each new game picture before passing a bounded chunk of shell output to `PaneState`. The page supports local sessions only. It ignores clipboard requests from shell output and does not open links.

## The calls of a module

```zsh
engine/tools/reference.py interaction save   # Public structs with fields and defaults, enums, traits, functions, and lines of the samples
engine/tools/reference.py --find formation   # Find public names across modules
engine/tools/reference.py --find flat_renderer.Renderer.set_quality squads.Formation.choose
```

`docs/modules.md` tells what each module is for and which traits a game answers. The reference comes from the source at that moment, so it is never old.

## The frame

A game on `application.App` calls these in each frame, in this order:

```blood
while !app.input.quit_requested {
    let .Some(context) = app.next_frame(mut runner) else { continue }
    // 1. Read app.input.
    for _ in 0..app.steps.count { game.step(app.steps.seconds) }
    // 2. Place the model instances between the last two steps with app.steps.fraction.
    let _ = app.begin_scene(camera)
    // 3. Draw the HUD on app.canvas and pick with the mouse. app.renderer.view is the view of this frame.
    app.present(mut runner, move context, application.Scene { focus_point, sky })
}
app.stop(move runner)?
```

- `next_frame` answers `.None` while the window is hidden. Skip the frame then.
- Each `context` must go to `present`. The compiler refuses a loop that leaves with `break` before that. Set `app.input.quit_requested` to end the game.
- `steps` holds the number of rule steps that are due, the length of one step in seconds, and how far the picture lies between the last two steps.
- `set_paused(true)` stops the steps. `set_time_scale(0.5)` gives slow motion, and `slow_down(0.3, 0.5)` gives it for half a second.
- At most `AppConfig.max_steps_per_frame` steps run in one frame, eight without a change. `is_running_slow` is true when the frame dropped time.
- `freeze(0.05)` stops the steps for a moment, for example at a hit. The camera and the screens go on.
- No step runs between `load` and the event that `take_save_events` gives for it. `is_loading` is true in that time.
- Time that passes while the game is paused or hidden is dropped.
- `context.dt` and `context.total_time` go on during a pause. Use them for the camera and the screens.
- `begin_scene` must come before `present` in each frame. Before it, `last_view` gives the view of the last frame, for example to find the ground under the mouse. It is `.None` before the first frame.
- `has_lost_input` is true in one frame when the window lost the focus or the gamepad in use went away. Open the pause menu then.
- `set_fullscreen(true)` or `AppConfig.is_fullscreen` fills the screen. `set_cursor(.Hand)` changes the cursor until the next call, and `.Hidden` hides it. `AppConfig.cursor_styles` gives the cursors your own colours. The styled hand uses the same arrow outline with its own colours. Windows recreates styled cursors when the window scale changes and keeps a system cursor for a shape it cannot create. The application releases its cursor set on shutdown. A custom window loop should pair `window.styled_cursors` with `window.release_cursors` before closing the window.

A value that changes in a step needs its last two states. `timing.Stepped` keeps them:

```blood
let position = timing.Stepped.new(start)
for _ in 0..app.steps.count { position.step(new_position) }
let drawn = position.at(app.steps.fraction)
```

- `teleport` sets both states, so that nothing slides across the level. `timing.Angle` takes the short way around the circle.
- `timing.Cooldown` counts the time between two shots. `try_use(0.13)` answers true when the time is over. It keeps the rest of the step, so a gun with any interval keeps its rate.

## Starting again

A jump back to a checkpoint and the start of a level reset these parts:

1. The body and its last state: `Stepped.teleport`, or both positions of the `character_controller` body.
2. The camera: `rig.teleport(position, .Some(heading))`. The heading is in degrees. The height comes with the next `FollowTarget`.
3. The trigger volumes that the player stood in, so that they send no leave event.
4. The springs of the animation.
5. The light: `app.renderer.auto_exposure.reset()`.

## A run without a window

A script can play the game and make pictures. The game needs one more field in its config, and its loop stays the same:

```blood
let config = application.AppConfig { title, shader_dirs, font, script: application.ScriptConfig.from_arguments() }
let app = application.App.new(config)?
let runner = app.start(config)   // A window, or the script without a window
```

Now `blood run my_game.main -- --script "wait 1; key SPACE; wait 0.5; shot jump"` plays the game and writes `out/jump.png`.

- Each frame of a script is as long as one step, so each run gives the same result.
- `app.frame_time` holds the length of the frame and the time since the start, with and without a window.
- `shot jump` writes `jump.png` in `ScriptConfig.picture_folder`. `application.save_picture` writes any texture as PNG.
- `AppConfig.script_words` names words that the game plays itself, such as `heal` or `teleport`. Take each with `App.take_script_order` before the game reads its input, play it, move its `player` on with `advance_unless(more)`, and give it back with `App.return_script_order`. The same words work in `play` of the harness.
- `profile on` starts to measure, and a later `profile walk` writes `walk.txt` into the same folder: the time of each part of a frame and of each pass on the graphics card, over the last half second. It also writes `walk.visibility.json` with the picture size, the scene size and the visibility counters of the last finished frame. With `HEMOGLOBINE_PICTURE=3200x2000@2` a script draws a picture of that size instead of 1600 by 1000.
- `key` takes a label from `platform.Key.label`: a letter, a digit, or a name such as `ESC`, `ENTER`, `SPACE`, `TAB`, `UP`, `DOWN`, `LEFT` and `RIGHT`. In code the same keys are `platform.Key.Escape` and `platform.Key.Enter`. `ScriptConfig.key_aliases` adds names of the game.
- A place of the mouse is in points: the pixels of the picture, divided by `ScriptConfig.scale`.
- `pad A` presses a button of the gamepad for one frame, and `pad A 0.5` holds it. The names are `A`, `B`, `X`, `Y`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `LEFT_SHOULDER`, `RIGHT_SHOULDER`, `LEFT_STICK`, `RIGHT_STICK`, `MENU` and `OPTIONS`.
- `stick LEFT 1 0` tilts a stick until the next `stick LEFT`. Up and right are positive. `trigger RIGHT 0.7` does the same for a trigger.
- An unknown command ends the run, and `stop` fails with an error that names it.
- A script opens no audio, and `update_saves` waits for the disk.
- A script has its own folder for saves, so it does not touch the saves of the player.

### Compare the states of two runs

Add `--state FILE` to a scripted run of Room or Crates. The run then writes its last state to that file. The command prints `equal` or `different`:

```bash
tools/compare_states.py first.state second.state
```

Two states are equal only if every number has the same bits. There is no tolerance, and zero differs from negative zero. The command stops at the first number that differs. It exits with 0 for equal, 1 for different and 2 for a file that is not a complete state. Writing and comparing change neither state.

These values belong to the state:

| Part | Room | Crates |
|---|---|---|
| Clock | Step count and pause sign | Step count and pause sign |
| Rules | Door, door swing, lamp, apples, rest, stride, heading, the object under the pointer, the open screen, hours to sleep, keys that wait for a step, date and hour | Thrown balls and their count, clicks and keys that wait for a step, health and stage of the wall |
| Character | Place, speed, facing, ground, slide, jump timers and path | The same |
| Bodies | None. The door and the furniture are fixed solids | Every body, joint, contact and sensor visit, the pieces and bonds of the wall, and the nodes of the net. With `--course` also the bodies of the course |
| Random numbers | The room, the conversations, the water fight and the shuffled songs | None |
| Player's things | Camera, inventory, notes, map, stats, conversations, music, radio and the water fight | None |

These values stay out:

- The debug displays: the frame counter, the profiler, `--develop`, and the switches for physics traces and solver timings.
- Picture settings: resolution, quality, accessibility options and the size of the window.
- Values that serve only the picture: the previous poses between two steps, the phase and weight of a stride, sparks, camera smoothing, notices and open sounds.
- Values that each step computes again before it reads them, such as the bounds and pairs of the bodies.

A game of your own calls `app.write_state(config, { mut file => game.visit_state(mut file) })?` after `app.stop`. `visit_state` hands each number to an `interfaces.StateSink`. `CharacterBody`, `Controller`, `RigidBodies`, `Fracture` and `Sheet` have this function already. When you add a value that a later step reads, add it there too.

### Compare two runs step by step

Room, Crates and Driving write one number for each fixed step with `--fingerprints FILE`:

```sh
samples/crates/run.sh --script "wait 1; keys D 2; wait 1" --fingerprints out/first.txt
samples/crates/run.sh --script "wait 1; keys D 2; wait 1" --fingerprints out/second.txt
cmp samples/crates/out/first.txt samples/crates/out/second.txt
```

A line holds the count of the step, which begins at 1, and its fingerprint in 16 hexadecimal digits. A frame that plays several steps writes a line for each of them. A fingerprint mixes the state after the step, the count of the step and the fingerprint before it. The chain begins with the start number of the random numbers. When one step differs, that line and the lines after it differ.

This command names the first step at which two runs part, and it starts no game:

```sh
blood build first_divergence.main -o out/first_divergence
out/first_divergence samples/crates/out/first.txt samples/crates/out/second.txt
```

It prints `No difference in 240 steps.` or `The runs differ first at step 100.` When one run stopped earlier and all shared steps agree, it names the first step that the shorter run lacks. The step numbers are those of the lists. The exit status is 0 without a difference, 1 with one and 2 when a list does not read.

The same start number, inputs and starting state give the same list on the same build and Mac. Another build or another Mac can give another list.

In a game of your own, compute one number from the state of the rules with `checksum.StateHash`. Take `CharacterBody.fingerprint` for a figure and `RigidBodies.checksum` for the bodies. A `StateHash` is also an `interfaces.StateSink`, so `RigidBodies.visit_state` can add sleep and impulses, which the checksum leaves out. Include the random numbers, and leave out what only the picture uses. Call `add` of a `replay.Fingerprints` after each fixed step, and `save` at the end:

```blood
let fingerprints = replay.Fingerprints.from_arguments(seed)
for _ in 0..app.steps.count {
    rules.step(app.steps.seconds)
    if fingerprints.enabled() { fingerprints.add(rules.state_number()) }
}
```

`samples/crates/fingerprint.blood` shows the number of a whole game. Values that change with the length of a frame, such as a camera that turns, belong to the input of a step and not to its state.

### Record a run and play it again

Room and Crates write their input into a small file and play it later:

```sh
samples/room/run.sh --record out/walk.replay
samples/room/run.sh --play out/walk.replay
samples/room/run.sh --play out/walk.replay --script "wait 3600" --fingerprints out/walk.txt
```

Give `--play`, `--record` and `--fingerprints` separate file paths. The recorder also reserves the `.part` file beside its output.

A replay starts from the fresh game, so begin a recording with it too and give both runs the same `--hour`. It plays in a window, or without one beside a long `--script`, and ends after its last step. The keys and the mouse do nothing meanwhile.

The file holds the start number of the random numbers and one input number of 32 bits for each fixed step. A script, a bot and a person go through the same `replay.InputTape`. The game moves by the number that `next` returns, also in a live run, so the replay takes the same path. The game decides what a number means: `samples/room/step_input.blood` keeps the walking direction, the look direction and the pressed action in it, and `samples/crates/step_input.blood` the walking direction, and the direction of a throw or the place of an explosion.

A replay holds steps and no screens. A screen that changes nothing, such as the map or the menu, leaves no trace in it. The recording ends at the last step before the state changes in another way, and the program says so at the end: things moved in the backpack, a note, a talk, a night on the sofa, the water fight, a radio that plays behind a screen, a new game or a loaded save.

The engine refuses a file that is foreign, cut, of the wrong size, damaged or of an unknown version, and a file larger than 64 MiB. It names the reason and starts no run. A failed write leaves the older file as it was.

While a recording runs, a file with the ending `.part` beside it takes each input number before its step is played. A complete recording removes that file. After a crash it stays, and its last number belongs to the step that crashed. The next recording with the same path keeps it as `walk.replay.1.part` and says so at the end.

### Shorten a replay that fails

This command shortens a replay as long as the game fails in the same way:

```sh
blood build minimize_replay.main -o out/minimize_replay
cd samples/crates
../../out/minimize_replay out/long.replay out/short.replay --failure "The wall broke" -- out/crates
```

The words after `--` start the game. The failure is a text that the game prints as an error. With `--crash` instead, it is the crash in which the replay ends, and the first file can be the `.part` file of a crashed recording.

1. The command finds the failing step and saves the replay up to it in `out/short.replay.cut`.
2. It takes out connected pieces, halves first and single steps at the end. The order of the rest and the start number stay.
3. It prints the number of steps before and after, and writes the short replay.

Each attempt is a run of its own without a window, so a crash ends only that attempt. It counts only with the same failure, the same exit status and the same place of the crash. The place is the function and the expression of a trap, or the signal and the functions of its backtrace. At the end no single step can go without the failure. A shorter replay can still exist. `--jobs N` plays N attempts at the same time, and `--seconds N` stops an attempt that takes too long. Such an attempt is played once more alone. If it takes too long again, the command says so, writes the shortest replay so far and ends with status 3.

The game must play `--play` and `--script`, and its runs must repeat exactly. In a game of your own, print a line when the event happens, as Crates does for its wall. `replay.Minimizer` holds the search for a tool of your own.

### Let a bot cross a level

A bot shows whether a player gets to a place, and leaves a recording of its way:

```sh
samples/room/run.sh --bot 4.5,4.6 --record out/way.replay --script "wait 600"
```

It opens the door of Room, plans a way to X 4.5 and Z 4.6 around the walls and the furniture, and walks it. At the end it prints one of three results, its place and the number of its steps:

- `reached`: it stands at the goal, within the radius of its body.
- `stuck`: 45 steps brought it less than 5 cm forward.
- `no path`: no way leads to the goal. The bot says so before it walks, and goes to the nearest place that it can reach.

A run that ends before the bot has a result, for example because its script is too short, prints the place of the bot and ends with status 1.

With `--bot-shuts-door` the door falls shut after the bot has planned its way. `--play out/way.replay` brings the figure to the same place without the bot. Without `--script` the run has a window.

In a game of your own, make the tiles with `build_tiles` of a `static_world` view and give them to `pathfinding.WalkBot.plan`. Call `step` with the place of the body before each fixed step. It answers 0 for standing still, or 1 to 8 for a direction of `pathfinding.walk_direction`. Turn that into the input number of the game, as `samples/room/level_bot.blood` does, so the bot moves the body as a player does.

## Tools for development

- Set `AppConfig.log_folder`, and `App.log` writes a file there with the name of the program. The log of the run before lies beside it as `.previous.log`. In an app bundle take `platform.data_folder("My Game")`, because the folder must be writable.
- In an app bundle the log also gets each line that the program prints as an error, and the message of a trap.
- `App.log.last_run` says if the last run crashed, and where the crash report of macOS lies.
- End the game with `app.stop(move runner)?`. The compiler demands it, because it waits for the last frames. It also writes the normal end into the log.
- `app.show_profiler(mut runner, true)` shows the time and the memory allocations of each part of a frame on the CPU, and the time of each render pass on the GPU. A part that allocates in each frame costs time: keep its buffers. `app.profiler.report()` gives the table as text, also in a script. Put `app.profiler.begin("Rules")` and `app.profiler.end()` around a part of your own. The page **Profiler** in the drawer of the editor [records the P50, P95 and P99](../harness.md#percentiles-of-processor-times) of each part on the CPU.
- In **Profiler**, choose **Measure**, then drag over the graph. **Lost game time** gives the selected frame’s discarded game time in nanoseconds. In a harness `profile` with `history`, read `frames[].game_time`. For each frame, `carried_ns + elapsed_ns = steps × step_ns + kept_ns + dropped_ns`. Elapsed game time includes clock scaling and excludes pauses, loading and suspended intervals. When more whole steps are due than the frame limit, the clock discards the entire excess, including the fractional step.
- `tools/check_clock.sh` checks one rule of the engine: a held clock plays only the steps that somebody asks for. Run it in **Terminal**, from a sample as `../../tools/check_clock.sh` and from your own project as `engine/tools/check_clock.sh`. It visits every state that pause, resume, hold, let go, step and frame can reach, then compares each action with the engine’s clock. **PROVEN** gives the number of states. **BROKEN** gives the actions that lead to the fault. `--limit 5` stops after five states and says **STOPPED EARLY**, which is no proof. `--planted-fault` shows a broken copy of the rule.
- With `AppConfig.is_development` the game loads each shader again when its file changes. `App.changed_files` then names the files of `AppConfig.watched_files` that changed since the last frame. The game loads those itself.
- `samples/room/run.sh --develop` shows all of this.

### Follow an error in Log

Open **Log** below the game. Choose **All**, **Info**, **Warnings** or **Errors** and type part of a message, source path or object name. Search ignores case. **Collapse repeats** in the "…" menu groups matching messages with the same severity and cause, even if another message came between them. The count covers the recent entries in the list. Turn it off to see each occurrence again.

**Pause on error** in the same menu asks the running game to hold its clock when the editor receives a new error, even if the current filter hides it. It starts off. Use **Continue** (⌘P) to resume. Changing filters or replaying history does not pause the game.

Click the blue source location to see the line captured at the fault and open the current file in the same editor used by Problems. The two can differ after a reload. Click the item ID or object name to select it. For example, a malformed particle curve file links to the JSON error and the emitter that uses it.

Games can supply either link or both as the optional fourth argument of `app.log.write`. Use a project-relative or absolute file path and one-based line and column. Use `item` for a level ID or `object` for a runtime inspection name. For a parser that returns a byte offset, `game_log.Cause.at_byte(path, bytes, offset)` captures the line from those bytes.

```blood
app.log.write(.Error, message, game_log.Cause { file: path, line: line, column: column, item: id })
```

## Where to look

| You want | File |
|---|---|
| New project entry and fixed steps | `templates/new_game/main.blood.txt`, `templates/new_game/rules.blood.txt` |
| Rules game window and script loop, menus, settings and save slot | `modules/app/rules_game/rules_game.blood`, `modules/app/rules_game/menu.blood` |
| Things to use, their ranks and the ray of the mouse | `samples/room/interactions.blood` |
| A level from a Godot scene, with walls and things to use | `samples/room/level.blood` |
| A person who walks, runs and has a camera | `samples/room/game.blood`, `samples/room/rules.blood` |
| Buttons, windows, a table, a graph | `samples/widget_gallery/gallery.blood` |
| Keys, mouse and gamepad with contexts | `samples/room/commands.blood` |
| One state for a save, and how to restore it | `samples/room/rules.blood`, `samples/room/session.blood` |
| Settings in a file, and what each setting does | `samples/room/menu.blood` |
| Sounds | `samples/room/sounds.blood`, `Session.play_sounds` in `samples/room/session.blood` |
| Each ready screen of the engine with one `game_ui.ScreenStack` | `samples/room/screens.blood` |
| An inventory with a pack and a belt | `samples/room/backpack.blood` |
| A picture of a character in a screen | `samples/room/player_portrait.blood` |
| Particles and decals | `samples/room/sparks.blood`, `samples/room/decals.blood` |
| A fight with turns, without a grid | `samples/room/water_fight.blood` |
| A fight on a grid, with cover and fog of war | `samples/tactics/game.blood` |
| Workers with jobs, and buildings that the player places | `samples/outpost` |
| Hills and water | `samples/hills` |
| A car, a loose load and a chase camera | `samples/driving` |
| Roads, traffic, a minimap, and a ground that loads behind a loading page | `samples/country_roads` |

## Units and axes

- One unit is one metre. Time is in seconds.
- x points east, y up and z south. The axes are right-handed.
- A camera looks against its `back`. With heading 0, `Camera.orbit` looks north.
- `Camera.orbit` and the field of view take degrees. `Quat.from_rotation_y` and the yaw of a `camera_rig.Rig` take radians.

## Files

- `App.new` goes into the resources of the app bundle, if the program runs from one. So a path such as `assets/models` works from the shell and from Finder.
- A game that reads files before `App.new` calls `platform.enter_bundle_resources` first. `rules_game.run` does it itself.
- `platform.data_folder("My Game")` gives the folder for saves and settings.
- `Settings.save` makes the folder of its file. `Settings.load` fails with `NotFound` on the first start, and the default values stay.
- `format.clock(day.hour)` gives the time as `07:05`.
- `format.duration(seconds)` gives `2:05` or `1:02:05`, and `format.duration(seconds, 2)` gives `1:05.30` for a race. Round a countdown up first, so that it shows `0:00` only at its end.
- `format.grouped(12400)` gives `12,400`, `format.short(12400.0)` gives `12.4k`, and `format.signed(3.0)` gives `+3`.
