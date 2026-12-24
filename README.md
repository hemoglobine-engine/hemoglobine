# Hemoglobine

Hemoglobine is a game engine in the Blood language. It runs on macOS on Apple silicon and draws with Metal. It has no C, C++ or Objective-C source.

## Modules

Each folder is a namespace. None of them uses another one.

| Folder | What it does |
|---|---|
| `plat` | Objective-C bridge, Metal, sparse textures, window, pointer, audio, meters |
| `depot` | Mapped file for a made world |
| `text` | Font reader, rasteriser, glyph atlas |
| `scene` | Readers for scene files and settings |
| `rand` | Number streams |
| `save` | Whole numbers of 64 bits in JSON |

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
