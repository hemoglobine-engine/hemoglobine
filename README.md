# Hemoglobine

Hemoglobine is a game engine in the Blood language. It runs on macOS on Apple silicon and draws with Metal. It has no C, C++ or Objective-C source.

## Modules

Each folder is a namespace. The last column shows which other modules it uses.

| Folder | What it does | Uses |
|---|---|---|
| `plat` | Objective-C bridge, Metal, sparse textures, window, pointer, audio, meters, fixed steps | nothing |
| `depot` | Mapped file for a made world | nothing |
| `text` | Font reader, rasteriser, glyph atlas | nothing |
| `scene` | Readers for scene files and settings | nothing |
| `rand` | Number streams | nothing |
| `save` | Whole numbers of 64 bits in JSON | nothing |
| `body` | `.body` models and their levels of detail | nothing |
| `man` | `.bdc` rigs, clips, and poses for models with joints | nothing |
| `draw` | Camera, frame constants, sun and lamp shadows, culling, tiles, shader loader. It holds no look | `plat` |
| `color` | A ready renderer in flat colours: sun, sky light, lamps with shadows, halo, mist | `plat`, `draw`, `body` |

`shaders/` holds `view.metal` (frame constants), `light.metal` (shadows), `solid.metal` (models) and `color.metal` (the colour look).

## Look

A game chooses one of two ways:

- It uses `color.Renderer`. It gives models and a list of things, and gets a finished picture.
- It writes its own passes on `draw`. It can add its own numbers to `View` in the macro `VIEW_OF_GAME`.

## Sample

`samples/room` is a small house with a garden. It uses `color`. Its models are placeholders.

```zsh
samples/room/run.sh
```

`run.sh --help` lists the options. `--shot FILE` writes a picture and opens no window.

## Models and rigs

- `tools/models.sh FROM TO` makes `.body` files from Forma texts. Each file holds all levels of detail. Two colours in one plane would flicker, so the tool refuses such a model.
- `tools/rigs.sh FROM TO` makes `.bdc` files from BoneDry texts.

## Rules

- The engine never names a game, or a thing, a place or a file of a game.
- The engine holds no look of a game. The game gives its colours, fonts, shaders and paths.
- The game owns the main loop and calls the engine.
- Nothing depends on the frame rate.

## Check

Use Blood 0.0.22. Run this in the top folder:

```zsh
blood check
```

## Use it in a game

1. Add this repository to the game as a Git submodule in `engine/`.
2. Write `workspace.blood` in the top folder of the game:

   ```blood
   Workspace { members: [".", "engine"], toolchain: "0.0.22" }
   ```

3. Add the engine to `deps` in the `package.blood` of the game:

   ```blood
   Dep { name: "hemoglobine", source: .Path { path: "engine" } }
   ```

Do not use a `.Git` source. Blood then allows only names that start with `hemoglobine.`, and the names here do not.

A game cannot read a private field of an engine type. It cannot add a method to an engine type either.
