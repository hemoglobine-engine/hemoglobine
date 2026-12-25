# Hemoglobine

Hemoglobine is a game engine in the Blood language. It runs on macOS on Apple silicon and draws with Metal. It has no C, C++ or Objective-C source.

## Modules

Each folder is one module with one concern. [`docs/modules.md`](docs/modules.md) lists them, with what each one uses, and holds the rules that they follow.

## Look

A game chooses one of two ways:

- It uses `color.Renderer`. It gives models and a list of things, and gets a finished picture.
- It writes its own passes on `optics`, `shadows`, `lighting`, `shading` and `tiling`. It can add its own numbers to `View` in the macro `VIEW_OF_GAME`.

## Samples

`samples/room` is a small house with a garden. It uses `start` and `color`. Its models are placeholders. It also opens each screen of the engine in the ready look `Plain`: pack, notes, map, values, talk, tapes, radio, turns, rest and menu.

```zsh
samples/room/run.sh
```

`run.sh --help` lists the keys and the options. `--shot FILE` writes a picture and opens no window. `--shot FILE --screen map` writes a picture of one screen.

`samples/animation` is one person in a yard with a ramp, steps and crates, in first and third person. It walks, runs, crouches, jumps, smokes, throws a stone, holds and reloads a rifle and gets up from the ground, in four bodies. `--creature dog --picture FILE` shows a dog. It needs the clips that `samples/studio` writes to `assets/animation/built`. `samples/animation/models.sh` makes its models, also one for each prop of `assets/props`. `--picture FILE` writes one picture and opens no window.

```zsh
samples/animation/run.sh
```

`samples/studio/run.sh live [NAME]` opens the animation studio. It plays each clip, shows its keys, foot contacts and faults, and changes the source with the mouse. A clip, a prop or a style that changes on disk is loaded again at once. `samples/studio/run.sh --help` lists the options.

`samples/bags` shows four kinds of inventory in the terminal: a case with cells, a belt with slots, a heap, and places on a body.

```zsh
mkdir -p samples/bags/out && blood build bags.main -o samples/bags/out/bags && samples/bags/out/bags
```

`samples/talk` plays a talk of `samples/talk/talk.json` in the terminal. The game writes only the talk file. The numbers after the name pick the answers.

```zsh
mkdir -p samples/talk/out && blood build talk.main -o samples/talk/out/talk && samples/talk/out/talk 0,1
```

`samples/drill` drills through ice in the terminal. A script presses the keys, saves and loads. Then a hand plays by chance and looks for faults.

```zsh
mkdir -p samples/drill/out && blood build drill.main -o samples/drill/out/drill && samples/drill/out/drill "keys D 5; tell"
```

`samples/island` prints an island with a river, two woods and a hut in the terminal. Then a day of weather passes. Storms fell trees, and snow may stay on the ground.

```zsh
mkdir -p samples/island/out && blood build island.main -o samples/island/out/island && samples/island/out/island
```

`samples/strider` walks a machine with six legs over a moon. The terminal shows each footfall, the prints and two portraits.

```zsh
mkdir -p samples/strider/out && blood build strider.main -o samples/strider/out/strider && samples/strider/out/strider
```

`samples/station` runs a space station for four days in the terminal: needs, trays that grow again, recipes, wear, levels, a valve to weld, a night of sleep, a crew with a day of its own, a cat that follows, and a cable in a shaft.

```zsh
mkdir -p samples/station/out && blood build station.main -o samples/station/out/station && samples/station/out/station
```

`samples/town` is a small town in the terminal. People walk to work and home, lamps hang on a generator, and a grass fire spreads with the wind.

```zsh
mkdir -p samples/town/out && blood build town.main -o samples/town/out/town && samples/town/out/town
```

`samples/tunes` is a night in a taxi, in the terminal: a radio with three stations, a dial, a tunnel, and two tapes. A folder after the name adds the music files in it.

```zsh
mkdir -p samples/tunes/out && blood build tunes.main -o samples/tunes/out/tunes && samples/tunes/out/tunes
```

`samples/duel` plays a fight of five space ships in turns in the terminal. It shows the strip of the turns, the log and the choice of a target. The keys come from a list in the code.

```zsh
mkdir -p samples/duel/out && blood build duel.main -o samples/duel/out/duel && samples/duel/out/duel
```

`samples/rover` sends a rover over a crater in the terminal. It finds the places that its power can pay, weighs three sites, and plans what it does at the best one.

```zsh
mkdir -p samples/rover/out && blood build rover.main -o samples/rover/out/rover && samples/rover/out/rover
```

`samples/pasture` is a farm in the terminal: sheep that run from a child, a goose that guards her goslings, a night, and a step back to a kept state.

```zsh
mkdir -p samples/pasture/out && blood build pasture.main -o samples/pasture/out/pasture && samples/pasture/out/pasture
```

`samples/papers` keeps the papers of a ship in the terminal: a log with entries, corrections and lines crossed out, and a sea chart with a route, places, dangers and marks in pencil. A wave takes the papers, and the kept copy brings them back.

```zsh
mkdir -p samples/papers/out && blood build papers.main -o samples/papers/out/papers && samples/papers/out/papers
```

`samples/harbour` is a harbour in the terminal. A crane moves a box, a boat lays its three buoys, and the game hears what changed. Then it keeps the state and brings it back.

```zsh
mkdir -p samples/harbour/out && blood build harbour.main -o samples/harbour/out/harbour && samples/harbour/out/harbour
```

## Models and rigs

- `tools/models.sh FROM TO` makes `.body` files from Forma texts. Each file holds all levels of detail. Two colours in one plane would flicker, so the tool refuses such a model.
- `tools/rigs.sh FROM TO` makes `.bdc` files from BoneDry texts.

## Rules

- The engine never names a game, or a thing, a place or a file of a game.
- The engine holds no look of a game. The game gives its colours, fonts, shaders and paths.
- The game owns the main loop and calls the engine. `start.Core.next` gives it one picture at a time.
- A module uses only modules above it in the table.
- Nothing depends on the frame rate.

## Check

Use Blood 0.0.22. Run this in the top folder:

```zsh
blood check
tools/modules.py
```

## Use it in a game

1. Add this repository to the game as a Git submodule in `engine/`.
2. Write `workspace.blood` in the top folder of the game:

   ```blood
   Workspace { members: [".", "engine"], toolchain: "0.0.22" }
   ```

3. Add the engine to `deps` in the `package.blood` of the game:

   ```blood
   Dep { name: "hemoglobine", source: .Path { path: "engine" }, allow_ffi: true }
   ```

   Without `allow_ffi` the check says `ok`, but the build does not link.

Do not use a `.Git` source. Blood then allows only names that start with `hemoglobine.`, and the names here do not.

A game cannot read a private field of an engine type. It cannot add a method to an engine type either.
