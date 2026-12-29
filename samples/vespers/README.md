# Vespers

An endless single-player shooter. Keep moving, use the pillars for cover and aim for the eyes. The shotgun has unlimited shells. A direct shot through an incoming bolt destroys it. A small arrow on either edge points toward the nearest enemy outside the view.

## Arenas

1. **Cloister**. Dodge the biting skulls and watch the winged Harpy. A bright mouth gives away its next shot.
2. **Foundry**. Duck behind the wide furnaces. The Lance draws back and marks a lane on the floor. Step out of the lane and fire while it recovers.
3. **Crypt**. Fight the Seraph in the central aisle or retreat through the side passages. Its five-shot volley becomes seven shots at half health, with less time between attacks.

Clearing an arena restores 10 health. The cycle repeats with more enemies, shorter spawn intervals and tougher bosses. The best kill count lasts until the game closes.

## Pickups

Walk over a symbol to collect it. The cross restores up to 35 health and waits until you need it. The lightning bolt grants eight seconds of rapid fire (Fury). The shield blocks all damage for six seconds (Ward). Timers carry across levels. Arenas start empty of pickups. The second kill drops a relic where the enemy fell. From the Crypt onward, one more drops two thirds of the way through each fight. At 65 health or less the next drop is a cross unless there is already one on the ground.

## Play

Click or press Enter to start. Move with WASD, aim with the mouse and hold the left button to fire. The arrow keys move forward, move backward and turn. Space fires. P pauses or resumes, Escape releases the mouse, M toggles sound and R restarts after death.

On a touchscreen, tap to start. Drag on the left to move. Hold and drag on the right to fire and aim.

## Build

Use Blood 0.0.26 and wasm-ld. The extra single-file build uses Node 18 or newer. From the engine root run

```sh
samples/vespers/build.sh
```

Open `samples/vespers/out/Vespers.html` directly in a browser with WebGL 2. The [website build](../../modules/interface/brand/README.md#stage-the-website) uses `out/web/game.wasm` for the fullscreen `/#vespers` section. The native entry lives in its own package so the web player can depend on the game without importing the native program.

For the native macOS build and the tests run

```sh
samples/vespers/run.sh
blood test -k 'vespers.' -k 'halftone.'
```

## How it works

The native application and the WASM module share the Blood game. The controller runs at 120 Hz. Hemoglobine's camera rig drives aiming, the character controller moves on a flat court, and collision shapes limit movement and pellet travel. Each pellet uses the combat module to select the first target. The wave count grows without a final round. The game caps concurrent enemies at 16.

The halftone renderer projects and shades procedural triangles. The game uses the same ink palette and Pirata One lettering as Snake. Only preprinted words and digits go into the web module. The sound module generates mono samples on demand. The page submits rectangles to WebGL, forwards input and plays samples.

The first-person view shows just the weapon. The camera follows input directly. The weapon uses the controller's stride phase, a 50 ms recoil peak and a muzzle flash of five ticks. The 28 mm lift and 44 mm setback are design choices. The weapon test checks the sight line, near plane and collision envelope over 240 ticks including a shot and a 90° turn. It repeats the check with an elevated sight, a gun moved into the near plane and an oversized gun. There is no player skeleton or hand rig.
