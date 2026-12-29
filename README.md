[![Hemoglobine](docs/brand/hemoglobine.svg)](https://hemoglobine.dev/)

Hemoglobine is an early 3D game engine written in [Blood](https://github.com/anomalyco/blood). Your game owns the main loop, rules and art direction.

- **Worlds** — sculpt terrain, paint forests, lay roads and simulate weather, water and daylight.
- **Characters** — animate people and animals with clips, foot placement, inverse kinematics and ragdolls.
- **Gameplay** — combine physics, pathfinding, combat, dialogue, inventory, audio, saves and replay.
- **Editor** — edit levels, assets and code alongside a live game preview. Inspect the same session through MCP.
- **Rendering** — use Metal on Apple silicon, Vulkan on Windows x64 or export halftone games to the web. Character rendering requires Metal.

**Build the Mac app** on Apple silicon with [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26).

```sh
tools/editor.sh --app
```

Open `out/Hemoglobine Editor.app` in Finder. Keep the engine checkout for shaders and tools.

[Play Snake](https://hemoglobine.dev/#snake) · [Play Vespers](https://hemoglobine.dev/#vespers) · [Start a game](docs/new_game.md) · [Developer guide](docs/development.md) · [Modules](docs/modules.md)
