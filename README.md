[![Hemoglobine](docs/brand/hemoglobine.svg)](https://hemoglobine.dev/)

Hemoglobine is an early 3D game engine written in [Blood](https://github.com/anomalyco/blood). Your game owns the main loop, rules and art direction.

- **Worlds** — sculpt terrain, paint forests, lay roads and simulate weather, water and daylight.
- **Characters** — animate people and animals with clips, foot placement, inverse kinematics and ragdolls.
- **Gameplay** — combine physics, pathfinding, combat, dialogue, inventory, audio, saves and replay.
- **Editor** — edit levels, assets and code alongside a live game preview. Inspect the same session through MCP.
- **Rendering** — use Metal on Apple silicon, Vulkan on Windows x64 or export halftone games to the web. Character rendering requires Metal.

**[Mac editor downloads and changelog](https://github.com/hemoglobine-engine/hemoglobine/releases)** · Apple silicon · macOS 15+ · ad hoc signed, unnotarized

Download `Hemoglobine-Editor-arm64.zip` from the newest preview. Unzip and open the app. It includes the engine, samples, Blood and Slang. For an existing game, follow the upgrade steps in the release notes. To build it from source, run [`tools/editor.sh --app`](docs/development.md#build-the-mac-editor).

[Play Snake](https://hemoglobine.dev/#snake) · [Play Vespers](https://hemoglobine.dev/#vespers) · [Start a game](docs/new_game.md) · [Developer guide](docs/development.md) · [Modules](docs/modules.md)
