# Modules

A module is one folder with one concern. The folder name is its namespace.

## Rules

1. A module uses only modules that stand above it in the table. `tools/modules.py` refuses anything else.
2. There is no engine object, no base class, no object tree and no event bus. A module gives plain values. The game owns them and calls them.
3. A module answers. It never calls the game back. It returns what happened, and the game decides what that means.
4. The game brings its own types. A module asks them only for what it needs, through a small trait.
5. Rules and picture never share a module. The rules of a module run without a window.
6. A module that a game does not call costs nothing. A warm module allocates nothing in a frame.
7. Only `plat` talks to macOS.
8. A person is a number. Each module keeps its own record for that number. There is no common character type.
9. Two modules of the game rules know each other only through a role of `roles`. For example, `combat` knows a `Target`, but not `health`.
10. Time comes in seconds, and chance comes from a stream of the game. No module knows a step rate or holds a seed of its own.
11. Each state can save itself as a plain struct.
12. A switch that only one game needs shows a wrong cut. Move the cut, and do not add the switch.

## Table

`tools/modules.py` reads this table. The column Uses must name exactly what the code uses.

| Module | Concern | Uses |
|---|---|---|
| `plat` | macOS: Metal, window, keys, pointer, audio output, meters | |
| `timing` | Fixed steps at the rate that the game picks, and the time at which a picture shows | |
| `frames` | The loop of a window: two pictures under way, the pace of the display, rest while nobody sees it, a limit below the display | `plat`, `timing` |
| `controls` | Actions of the game, the keys that start them, key signs | `plat` |
| `settings` | Choices of the player: name, kind, first value, file | |
| `roles` | What a module may know of another one: `Target`, `Actor`, `Owner`, `Values`, `Sign`, `Land`, `Guide`, `Shape`. Cells of the ground. A person is a number | |
| `records` | Data tables in JSON, with errors that name the file and the key | |
| `rand` | Number streams, and numbers that a name always gives | |
| `save` | Slots with a title and a time, one struct of the game in each, written on a second task, and the faults of a file | |
| `turns` | Turns by roll or by side: who joins and leaves, rounds, and what each may still do in a turn | `roles` |
| `orders` | Orders that wait: a queue whose first order runs, is refused or comes too late, and the one order that the player picks while the game stands still | `roles` |
| `overlay` | Numbers of a mapped file with the changes on top: one writer, many readers | |
| `outlines` | Rings and lines on the plane: inside, distance, cuts, round corners, triangles, fast lookup | |
| `health` | Layers that stop a hit one after another, parts of a body, wounds and their care, bleeding, going down, morale as a bar with stages | `roles` |
| `combat` | Sums of reasons with odds and grades, parts picked by weight, deeds that wait, leave and land, throws in an arc, shots, near misses, blasts and cover | `rand`, `roles` |
| `traps` | Things that wait: what sets one off, whom it hurts not, a fuse, chains, who looks for them and finds them | |
| `senses` | What a watcher knows of another one, from unclear to sure to lost: sight, movement at the edge of the eye, sound, smell, the direction of a sound | `rand`, `roles` |
| `groups` | People who guard and act together: alert levels, shouts, bands, calls for help by radio, errands in bounds, routes, places to search, a hunt, prisoners | |
| `mind` | Choice of acts and places by a worth of the game, a few in each step, plans of several acts, the time to think, places behind a thing | `roles` |
| `scene` | Readers for scene files and settings, the place and turn of each node, a library that reads each file once | |
| `sound` | Loads and makes sounds, plays them by group and in space, loops, motors, music with fades, files as streams, loudness | `plat`, `rand` |
| `depot` | Mapped file for a made world: the key of its sources, groups that are made once, sheets, rows of the game, words in order | |
| `places` | The loaded place: what stands in it, the things near a point, what moved, went or changed its look, ready things that come out one by one, which stand belongs to which thing | `outlines` |
| `text` | Font reader, rasteriser, glyph atlas | |
| `armature` | A skeleton as data: bones, joint limits, poses from angles, mirror, proportions, sites such as a mouth | `records` |
| `ik` | Goals, looks, contacts, balance and collision between capsules. A solver for one pose, a solver for a whole clip, a fast solver for one limb | `armature` |
| `grip` | Props with shapes, points and grips. Fingers that touch a grip point or close until they touch, and gestures of an empty hand | `ik`, `records`, `armature` |
| `contact_sheet` | Pictures without a graphics card: capsules, blocks, triangles, several views in one picture | `armature` |
| `animation` | Clips of joint angles, events, root motion, blend spaces, masks, layers, a state machine, inertialization, foot IK, aim, recoil, the view of the first person | `ik`, `records`, `armature` |
| `authoring` | Goals and contacts in time become clips: key poses, timing by a style, the solver over the whole clip | `animation`, `grip`, `ik`, `records`, `armature` |
| `animation_check` | Measures a clip and names each fault: limits, speed, pops, sliding feet, missed goals, penetration, balance | `animation`, `grip`, `ik`, `armature` |
| `body` | `.body` models and their levels of detail | |
| `character_mesh` | Bare bodies as skinned meshes in four levels of detail, sliders for height, build and face, clothes that follow the skin, skin hidden under clothes | `body`, `records`, `armature` |
| `man` | `.bdc` rigs, clips, and poses for models with joints | |
| `dress` | How each person looks: features drawn by a name, pieces on slots and what lies under them, models fitted to the body, one mesh with bones | `body`, `rand`, `records` |
| `ways` | Search over the ground on foot and on wheels, links such as jumps and ladders, search on a second task, kept ways, all places in reach of a price on ground and floors | `depot`, `roles` |
| `motion` | One moving body of any rig on legs, on wings or on wheels: gaits, planted feet, reach, limits, springs, layers of clips | `man`, `roles` |
| `effects` | What comes and goes and changes no rule: flying bits and drops, marks on surfaces, prints that wear off, rings on water, tracers, throws, streams, cords | `rand` |
| `breaks` | Wear of things by number, their broken forms, the fall of a tree or a bridge, a ready stock that takes hits | `overlay`, `roles` |
| `space` | Solids, rooms, towers and tunnels with floors, doors, lines past them, a place out of a solid | `breaks`, `depot`, `overlay`, `roles` |
| `walker` | One body that walks, runs, follows a way, slides, falls, leaps, vaults and climbs over any ground that the game describes | |
| `easing` | Values that follow others smoothly, and angles that wrap | |
| `vehicles` | Kinds of vehicles with numbers, driving over a road, springs, jumps, knocks, seats and doors, fuel, damage, keys, a driver that follows a way | `easing`, `roles` |
| `vehicles_view` | The rig of a vehicle in motion: wheels, doors, steering, lamps, and where the hands and feet of each rider rest | `man`, `motion`, `vehicles` |
| `animals` | Herds that graze, rest, take fright and come back, beasts that guard a den, young that follow, the steering round what is shut, flocks that rise, circle and land, and yard birds with a leader | `easing`, `rand`, `roles`, `save` |
| `inventory` | Things in cells, in slots or in a heap: room, piles, moves, weight | |
| `rooms` | A house from its kind and a seed: rooms, inner walls, doorways and furniture, with a free way to each of them | `rand` |
| `power` | Sources, users and their switches: who feeds whom, breaks, and repairs that take time | |
| `fire` | Burning patches and things: spread by wind and wet, char, heat at a point | `roles` |
| `lying` | Things that lie around: a bounded list, a free spot, a throw that lands and rolls out, a load that somebody drags | `roles` |
| `stats` | Ranks, points, prices, levels, experience, perks, bonuses with their source and end | `roles` |
| `needs` | Meters that drain and fill, with stages: hunger, breath, warmth, oxygen | `roles` |
| `condition` | Change of a thing by use and by time: wear, faults, repair, spoiling, cooking | |
| `making` | Recipes: parts, tools, places, time, grade, what is missing, a bench that works on one job after the other | `roles` |
| `loot` | Tables of what a place holds, drawn from a seed or a stream, and what is left in each place that somebody opened | `rand`, `roles` |
| `gather` | Spots on the ground that give things and grow again: scattering, seasons, the spots near a person | `roles` |
| `rest` | Hours that pass fast, for sleep, for waiting and for long work, and what ends them | |
| `ropes` | Ropes that a person ties and climbs: how a rope lies over the ground, where it can hold, why not, the part to climb | |
| `folk` | People with a day of their own: which stop the hour wants, free places round a spot, rounds in file, passing others and making room. `Folk` steps them all with a `Guide` | `rand`, `roles`, `ways` |
| `companions` | People who follow a leader over his trail: order in the file, short cuts, pace, orders, opinion. `Band` steps them all with a `Guide` | `roles`, `ways` |
| `dialogue` | Talks as graphs: lines, choices, conditions, deeds, checks, memory | `rand`, `records`, `save` |
| `notices` | Lines that come by place, ground, hour or event, once or again, and wait for a quiet moment | |
| `music` | Playlists from folders and from the game, a library that reads them a little in each step, and a player: order, time to find a song, seek, songs that break | `rand` |
| `radio` | Channels with lines by chance and news by hour, a dial that tunes, scans and hears a channel more or less clearly, and a voice that lowers the music | `rand` |
| `journal` | Entries that the game adds or the player writes, corrects and crosses out, what changed since a version, and offers that wait until the player takes or refuses them | |
| `map` | Layers of markers, places with a name, routes, and which marker or place lies at a point | |
| `fps` | Frame counter: pictures per second and the longest gap | |
| `resolution` | Share of the full resolution, fixed or by a time goal | `plat` |
| `daylight` | Date, hour and place of the sun | |
| `optics` | Camera, frame constants, what the camera sees | |
| `use` | Things in reach: a ray against them, the gap to them, what the pointer means, the nearest of each rank. A deed that takes time: its share, the moment it acts, a pause, done or stopped | `optics` |
| `camera` | View from above, over the shoulder and through the eyes: zoom stops, turns, pans, groups, walls between | `easing`, `optics` |
| `shading` | Loads shader texts, draws passes over the full picture | `plat` |
| `strokes` | Lines and dashes in the scene with a width in pixels: before things, faint behind them, or over all | `optics`, `plat`, `shading` |
| `ui` | Canvas, shapes, letters, cards that pop up, text writing, scrolling, hover states, key signs, motion, keys and wheels of a machine | `plat`, `shading`, `text` |
| `lens` | A look through a scope or through two tubes: how the eye comes to it, zoom, sway, kick | `camera`, `optics` |
| `lens_view` | The picture of the tube around it, with a cross and with glare | `lens`, `plat`, `shading` |
| `guides` | Marks that show what a click does: ways, ways with a price, rings, flights, corners, sights, arrows, places for labels, a pointer that says why not | `optics`, `strokes`, `ui` |
| `portrait` | Pictures of a figure or a head for a screen: camera, light, size, when a new one is due. `Plain` is a ready look for a mesh of `dress` | `dress`, `optics`, `plat`, `shading` |
| `hud` | Pieces over the picture: layout with no overlap, gauges, signs, slots, actions, prompts at a thing, compass, notes, rows, a log, a card for the one thing that counts now, bars of shares, news. `Plain` is a ready screen | `plat`, `ui` |
| `tags` | Signs that stay with things of the world: over a head, at the side or at the rim when the thing is outside, together when they crowd, struck out when it ends | `optics`, `ui` |
| `effects_view` | Lists of `effects` to draw, with places and widths in pixels for one view, and no look | `effects`, `optics` |
| `debug` | A panel of live values with names: rows to press, sliders, lines below them | `plat`, `ui` |
| `replay` | A script that presses keys and takes pictures, a hand that plays by chance with orders of the game, faults with their count, broken files, costs of frames | `controls`, `plat`, `rand` |
| `menus` | Pages around a game: front page, slots, settings from `Choice`, loading, a list to save and load, a question, an ending, and the stages of a change of the world behind them. `Plain` is a ready painter | `plat`, `save`, `settings`, `ui` |
| `dialogue_screen` | A column for talks: rows that stay, offers, scrolling, keys and pointer, the place of each row for a painter. `Plain` is a ready painter | `dialogue`, `plat`, `ui` |
| `inventory_screen` | Things on the screen: they fly, lift, shake and follow the pointer over cells and slots, and it answers what the player wants | `plat`, `ui` |
| `stats_screen` | Values and perks on the screen: what the player looks at, the second press that buys, how a tree opens and fills. `Plain` is a ready painter | `plat`, `stats`, `ui` |
| `turns_screen` | The screen of a fight in turns: the strip of the order, what is left in this turn, the button that ends it, the choice of a target. `Plain` is a ready screen | `hud`, `plat`, `turns`, `ui` |
| `journal_screen` | Pages, leaves that turn, writing, crossing out and a pile of offers. It answers what the player did. `Plain` is a ready painter | `journal`, `plat`, `ui` |
| `map_screen` | A view that pans and zooms, the thing under the pointer, names that do not overlap, a legend and a ruler. `Plain` is a ready painter | `map`, `plat`, `ui` |
| `rest_screen` | A picker of hours with the light of each hour, and a strip of the hours that pass | `plat`, `ui` |
| `music_screen` | A music player on the screen: songs and lists as rows, buttons, a volume wheel, a tray that takes and gives a disc, a note with the song that begins. `Plain` is a ready painter | `music`, `plat`, `ui` |
| `radio_screen` | A radio on the screen: switch, knob, scale that the player drags, a needle that sweeps, and a strip of lines that come and go. `Plain` is a ready painter | `plat`, `radio`, `ui` |
| `tiling` | Sparse textures, masks and buffers that follow the eye | `plat` |
| `shadows` | Shadow maps of the sun, for still and for moving things | `optics`, `plat` |
| `lighting` | Lamps and their shadow maps | `optics`, `plat` |
| `skylight` | Colours of the sky by hour, and light from the open sky | `daylight`, `optics`, `plat`, `shading` |
| `ground` | Land from heights or from terraces: height, slope and kind at a point, cliffs, roads, tunnels, ditches, pits, far land. It makes all that on all cores and keeps it in a depot | `depot`, `outlines`, `overlay`, `roles` |
| `ground_view` | The land on the card: heights in tiles that follow the eye, squares in the right size for the eye, the sun and the lamps, holes | `depot`, `ground`, `optics`, `outlines`, `overlay`, `plat`, `tiling` |
| `water` | Rivers, lakes and creeks from their shores: which water is at a point, how deep it is, where it flows, the course of a river | `depot`, `outlines`, `roles` |
| `water_view` | The surface of the water as triangles, marks that drift with the flow | `ground`, `optics`, `outlines`, `plat`, `rand`, `water` |
| `plants` | Plants from areas: density, clearings, sizes and kinds from a seed, turf that fades at its edges, rows of places, thinner growth past the edge, trunks as shapes | `depot`, `outlines`, `rand`, `roles` |
| `plants_view` | Plants on the card: squares near the eye, fewer tufts far away, trees from front to back for the eye and for the sun | `depot`, `ground`, `optics`, `outlines`, `plat`, `tiling` |
| `weather` | Kinds of weather, change, wind, gusts, a forecast, wet and snowy ground | `rand` |
| `weather_view` | What falls over the picture, gusts as lines, dry places, roofs that catch snow | `body`, `optics`, `rand`, `roles`, `weather` |
| `solids` | Draws many models in few calls, for the eye and for each shadow map | `body`, `man`, `optics`, `plat`, `shading`, `shadows` |
| `character_view` | Draws skinned characters and their shadows, picks their level of detail | `character_mesh`, `optics`, `plat`, `shading`, `shadows` |
| `color` | A ready look in flat colours. It only joins the modules above | `body`, `character_view`, `lighting`, `optics`, `plat`, `resolution`, `shading`, `shadows`, `skylight`, `solids` |
| `seen` | Ground never seen, seen before and seen now, the view area of each eye, reach, lit places | `easing`, `roles` |
| `seen_view` | The mask of the seen ground, and the view areas as lists to draw | `plat`, `roles`, `seen`, `tiling` |
| `start` | The core in one piece for a new game: window, picture in `color`, drawing over it, sound, fixed steps, frame counter | `body`, `color`, `fps`, `frames`, `optics`, `plat`, `rand`, `skylight`, `sound`, `text`, `timing`, `ui` |

## Things on the screen

`inventory_screen.Board` holds places and things. It knows no rule of the game.

1. Give each place once with `place`: a sheet of cells or a slot. Of two places that lie over each other, the first one counts. A place with a `reach` keeps a near miss from being a drop outside.
2. After each change call `begin`, then `see` for each thing, then `end`. The board lets each thing fly from its old place to its new one. After `anew` the things lie at once.
3. Give each input to `event`. The board answers what the player wants: `Lifts`, `Click`, `Asks`, `Drops`.
4. In each frame call `carry` with the aim. If it answers yes, try the move without keeping it, and tell the board with `judge` if it fits. Then call `step`.
5. On `Drops` move the thing in your own state, show all things again, and call `drop` last.

A game paints the things from `View.pose` and the places from `Place.mark`. `Board.draw` is a ready painter. `Menu` is a short list beside a thing. `Jobs` is a list of what the player can make.

`ui.Print` and `ui.Plate` keep shapes that do not change, but no letters. Write the letters again in each frame.

`stats_screen.Plain` takes its words from the game in `stats_screen.Words`. No screen of the engine holds a word of its own.

## Buffers of a frame

`plat.Ring` holds three buffers, one for each frame that the graphics card can still read. `Ring.next` takes the size that the frame needs and makes the buffer wider if it is too small. So no list to draw needs a fixed limit.

## Shaders

A shader text belongs to the module of the same name. `body.metal` and `sky.metal` hold what other shaders share about models and the sky. A game names the texts that it shares in `shading.Shaders.open`.

A text can hold `#include "name.metal"`. A file of the game wins over a file of the engine. So a game adds its own marks to `ui` with its own `ui_marks.metal`, and sets the depth of `strokes` with its own `strokes_look.metal`.
