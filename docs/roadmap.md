# Roadmap of the engine

The goal is a realistic engine for macOS and Windows that uses all cores. This page holds what everybody who builds it has to agree on. The person has approved the plan.

## Rules of the work

1. One iteration is one concern and one commit.
2. Nobody writes or runs a unit test. An old test file changes only so that it still compiles.
3. Nobody but the person starts a game, a sample or the editor. `tools/checkpoint.sh` is for the person.
4. An iteration compiles once before its commit: `blood check .`, and `blood check SAMPLE.main` for a sample whose calls changed. All other checks run once for everything, at a checkpoint.
5. A number in the code comes from a published source, and a comment names it. Without a source the comment says "no source".
6. Each doubt about an old fault is confirmed in the source before anybody repairs it.

## What nobody changes

Animations, and the bodies of people and animals, wait for a word of the person:

- `modules/characters/**`, `modules/physics/{character_controller,walker,vehicles_view}`, `modules/ai/animals`, `modules/rendering/character_renderer`, `shaders/character_renderer.metal`
- `assets/{animation,bodies,clothes,props,skeletons}`, `assets/gestures.json`, `docs/animation.md`, `tools/built_clips.py`
- `samples/{animation,studio,gait,legged_locomotion,warping,ragdoll,animal_behavior}`

These files must compile without an edit. So every public call that they use keeps its name and its parameters, and its `needs` and `fails` grow only where every such caller already holds them. A new field of a public struct has a default value, and a new parameter has one too.

## Threads

- Every core culls, sorts, writes instance rows and records commands. There is no thread for rendering, and none for the game. Only events of the window stay on the main thread, because macOS demands it.
- Parallel work goes through `std.tasks`. Only the entry of a program can provide `std.tasks.PoolTasks`, so each call that a normal frame of a game goes through asks for `std.tasks.Tasks` and hands it on. These are `App.present`, `App.present_scene`, `App.begin_scene_pass`, the calls between them, and the calls of `flat_renderer.Renderer` below them. `BLOOD_THREADS` sets the number of workers.
- `App.draw`, `App.begin_frame`, `App.begin_scene` and `flat_renderer.Renderer.draw` do not ask for it, because files that nobody changes call them without it. They provide `std.tasks.Tasks.Deterministic` inside and record on one worker. They serve pictures for files and the studio. No other path does this: a frame of a game that silently records on one core is a fault.
- The picture does not depend on the number of workers. Each chunk writes to its own place, and the order of draws comes from the data, not from who finished first.
- No worker waits for a lock in a frame. Each worker has its own upload memory.
- A warm frame allocates nothing, on any worker.

## Recording a frame

- A `platform.Frame` holds an ordered list of command buffers. They run in the order in which they were reserved, and workers may record and commit them in any order.
- `Frame.begin_pass` works as before, for games and for `character_renderer`.
- A large pass is recorded by several workers at once, into parts of the same pass. The parts run in the order in which they were made. The caller gets the last part as a plain `RenderPass`, so a game still draws into the open pass.
- `render_graph` takes passes that name what they read and write. It finds which can be recorded at the same time, and records them.
- All passes of the engine for one frame are recorded together as early as their data is known, not one stage after the other.

## The renderer

- `flat_renderer` grows. There is no second renderer. A model without maps looks as it did.
- People are drawn first into the surface targets, in a pass with the two old targets only: normal `Rgba16F` and tint `Rgba8`. Everything else follows with the new targets for material and motion. Their cleared value means "as before".
- A slot of a shader has one owner. The table of slots stands here, and a new slot is added to it in the same commit.
- The light has one file for each concern, so that several people can change it side by side. A new input goes into the struct and the `ARGS` of its own file, and no shader that lights a surface has to change.

| Concern | File in `shaders/` | What it gives |
|---|---|---|
| What a surface is | `flat_renderer_surface.metal` | `SurfaceOutput` for the targets, `SurfacePoint` for the light, `read_surface`, `surface_point` |
| How it answers to light | `flat_renderer_reflection.metal` | `ArrivingLight`, `ReflectedLight`, `add_light`, `gloss`, `fresnel` |
| The sun and its shadow | `flat_renderer_sun.metal`, `shadows.metal` | `SunShadows`, `add_sun` |
| Lamps and their shadows | `flat_renderer_lamps.metal`, `lighting.metal` | `Lamps`, `add_lamps` |
| Light of the sky, and what the ground and the walls throw back | `flat_renderer_ambient.metal`, `skylight.metal` | `open_sky_at`, `open_sky_over`, `ambient_light`, `lamp_light_from_walls`, `mirrored_sky` |
| The haze of the air | `flat_renderer_mist.metal` | `mist_kept`, `misted` |
| The picture of the sky and the clouds | `flat_renderer_sky.metal`, `sky.metal` | `sky_behind`, `sky_with_sun` |
| Rain and snow on a surface | `flat_renderer_weather.metal` | `weathered` |
| Fog of war | `flat_renderer_fog.metal` | `fogged` |
| The light and the flash of an instance | `flat_renderer_instance_light.metal` | `instance_light`, `with_instance_light` |
| The sum | `flat_renderer_lighting.metal` | `Lighting`, `LIGHTING_ARGS`, `LIGHTING`, `lit_color` |

### Slots of the shaders

These tables hold every slot of `shaders/`. There is no compute shader yet, so no slot for compute is in use. No sampler has a slot either: each stands in its shader as a `constexpr sampler`.

One function can have 31 buffers, 128 textures and 16 samplers, and a `constexpr sampler` counts too (Apple, Metal Feature Set Tables, October 2026, page 6). The light pass has 2 of them, and the textured transparent models have 3.

A number below 10 belongs to the shader file, so two files use it for different things. From 10 on a number means the same in each file, but for vertex buffer 10. A slot stays bound until the pass ends. So `line_renderer`, which takes the fragment buffers 1 to 3, hides the sky and the settings from a lake or rain that is drawn after it in the same pass. Draw lines last. Who holds the `PreparedFrame` can also call `flat_renderer.Renderer.bind_lighting` after them.

Vertex buffers:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | The view | `camera` | all that take one |
| 0, 1 | Corners, placement | `game_ui` | `ui` |
| 1 | Decals | `flat_renderer` | `flat_renderer` |
| 1 | Streaks or rings | `effects_view` | `effects_view` |
| 1 | Cells of an area | `indicators` | `area_fill` |
| 1 | Lines | `line_renderer` | `line_renderer` |
| 1 | Corners of the lake | `water_view` | `lake` |
| 1 | Rain or snow | `weather_view` | `falling_weather` |
| 2 | Views of the sky light | `skylight` | `falling_weather` |
| 1, 2 | Tufts, style | `plants_view` | `grass` |
| 1, 2, 3 | Corners, bones, light and colours | `portrait` | `portrait` |
| 2 | Patches of the ground | `landscape_view` | `landscape_ground` |
| 2 to 8 | Corners, instances, visible instances, tints, bones, panes, texture coordinates | `model_renderer` | `model_renderer`, `model_pictures`, `flat_renderer`, `flat_renderer_outlines` |
| 2 to 6 | Corners, characters, visible characters, colours, bones | `character_renderer` | `character_renderer` |
| 3 | Size of the output | `flat_renderer` | `flat_renderer_outlines` |
| 9, 10 | Outlines, the outline of each instance | `model_renderer` | `flat_renderer_outlines` |
| 10 | The ground | `landscape_view` | `landscape_ground` |

Vertex textures:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | Depth maps of the sky | `skylight` | `falling_weather` |
| 10, 11, 12, 18 | Heights, cliffs, floors, backdrop | `landscape_view` | `landscape_ground` |

Fragment buffers:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0 | The view | `camera` | all that take one |
| 0 | The scope | `scope_view` | `scope_view` |
| 0, 1 | Holes and their count | `landscape_view` | none, only for a shader of a game |
| 1 | Colours of the sky | `skylight` | `flat_renderer`, `skylight`, `lake`, `falling_weather` |
| 1 | Decals | `flat_renderer` | `flat_renderer` |
| 1, 2, 3 | Lines, style, colours | `line_renderer` | `line_renderer` |
| 2 | Settings of the picture | `flat_renderer` | `flat_renderer`, `lake`, `falling_weather` |
| 2 | Views of the sky light | `skylight` | `skylight` |
| 3 | Size of the output | `flat_renderer` | `flat_renderer`, `flat_renderer_outlines` |
| 3 | The lake | `water_view` | `lake` |
| 3 | Colour of rain or snow | `weather_view` | `falling_weather` |
| 3 | Light and colours | `portrait` | `portrait` |
| 4 | Exposure | `flat_renderer` | `flat_renderer_exposure` |
| 9 | Outlines | `model_renderer` | `flat_renderer_outlines` |
| 10 | The ground | `landscape_view` | `landscape_ground` |
| 12 | Shadow of the sun | `shadows` | `flat_renderer`, `lake` |
| 13 | Lamps | `lighting` | `flat_renderer` |
| 14, 15 | Fog of war, its levels | `flat_renderer` | `flat_renderer`, `lake`, `falling_weather` |

Fragment textures:

| Slot | What | Owner | Files in `shaders/` |
|---|---|---|---|
| 0, 1, 2, 4 | Depth, normal, tint, material of the surfaces | `flat_renderer` | `flat_renderer_surface`, for the light pass |
| 3 | Light of the sky | `flat_renderer` | `flat_renderer`, for the light pass |
| 0, 1, 2 | Depth, normal, picture of a decal | `flat_renderer` | `flat_renderer`, for decals |
| 0, 1, 2 | Depth, normal, depth maps of the sky | `skylight` | `skylight` |
| 0, 1, 2 | Light, halo, exposure | `flat_renderer` | `flat_renderer`, for halo and output |
| 0, 1 | Light, last exposure | `flat_renderer` | `flat_renderer_exposure` |
| 0, 1, 2 | Mask, depth of the mask, depth of the scene | `flat_renderer` | `flat_renderer_outlines` |
| 0 | Colour texture of a model | `model_renderer` | `model_renderer`, `model_pictures`, `flat_renderer` |
| 0 | Large picture of a model | `flat_renderer` | `model_pictures` |
| 0 | Colours of the ground | `landscape_view` | `landscape_ground` |
| 0 to 3 | Glyphs, grain, picture, glyphs as distances | `game_ui` | `ui` |
| 10, 11, 12, 18 | Heights, cliffs, floors, backdrop | `landscape_view` | `landscape_ground` |
| 15, 17 | Static and moving shadows of the sun | `shadows` | `flat_renderer`, `lake` |
| 19 | Shadows of the lamps | `lighting` | `flat_renderer` |
| 20 | Exposure of the last frame | `flat_renderer` | `flat_renderer` |

The game picks the numbers for `fog_of_war_view.FanRenderer`, `water_view.Surface`, `water_view.FlowMarks`, `plants_view.TreeRenderer` and `plants_view.InstanceStreamer`. The shaders of `samples/studio` take fragment buffers 0 and 1 and fragment textures 0 to 2.

These ranges are reserved, with the same numbers for vertex, fragment and compute. Nothing uses them yet. What has a slot today keeps it until its owner moves it. The sizes of the ranges have no source: each has some room to grow.

| For | Buffers | Textures | Samplers |
|---|---|---|---|
| Materials | 16, 17 | 24 to 31 | 0, 1 |
| Cascades | 18, 19 | 32 to 35 | 2 |
| Clustered lamps | 20 to 22 | 36 to 39 | 3 |
| Probes | 23, 24 | 40 to 47 | 4 |
| Atmosphere | 25 | 48 to 51 | 5 |
| Fog volumes | 26, 27 | 52 to 55 | 6 |
| Ambient occlusion | 28 | 56, 57 | 7 |

Buffers 11, 29 and 30 and the textures 21 to 23 and from 58 on are free. Samplers 8 to 15 stay without a slot, as room for the `constexpr` ones.

## The editor

`apps/game_editor` has one file or folder for each panel, in `panels/`. It holds the state of the panel, its messages, its update and its view. `root.blood` is the only file that names all panels, and it only passes messages on. The picture of the game is in `stage/`. What several parts share is in `state.blood`, `games.blood`, `selection.blood` and `asks.blood`.

A new panel `Sound` is one new file and at most four lines in `root.blood`:

1. Write `panels/sound.blood` with `const SOUND: str = "sound"` and `fn sound_panel() -> Panel`. The struct `Panel` in `panel.blood` says what a panel can give: its edge, the words on its tab, its `draw`, and when the window calls it. All fields but the first four have a default.
2. Add `sound_panel()` to `every_panel`. A panel without state and without messages of its own is done now: it has its tab, and `show` of an agent opens it by its name. Without this line the compiler says nothing, and the tab is missing.
3. If the panel remembers something, write `struct SoundPanel` with a default for each field, and add `sound: SoundPanel = SoundPanel {}` to `Panels`. The panel finds it in `editor.panels.sound`.
4. If it has buttons or fields, write `enum SoundMsg` and `Editor.receive_sound`, and add `Sound(SoundMsg)` to `Msg` and its line to `pass_on`. The compiler names the line that is missing.

One line cannot do all of this, because Blood has no trait objects and a method of a trait reaches no service.

- A panel asks the game with `editor.ask_for_panel(SOUND, about, command, arguments)`, and its `take` gets the answer or the refusal. `editor.has_asked_for(SOUND, about)` is true until then.
- A panel does not change the state of another one. It calls a function of that panel, such as `show_problem`, or sends its message.
- Two workers can add panels at the same time. They meet only in the lists of `root.blood`, where both lines stay.
- `apps/agent_server/editor_tool.blood` tells agents the names of the panels in a text. A new name goes there too.

## Platforms

The engine runs on macOS on Apple silicon and draws with Metal. Windows on x86-64 with Vulkan comes next. Everything that differs between them is in `platform`. A program for Windows is built on the Mac, and Windows code has been compiled so far but never run.

### The folders of `platform`

All files have the namespace `platform`, so a file can move without a change for anybody who calls it.

| Folder | What is in it |
|---|---|
| `platform` itself | Types that both systems share, and code that calls no system: `graphics` (formats, descriptors, handles), `shader_data`, `ring_buffer`, `upload_memory`, `frame_queue`, `input`, `keys`, `gamepad`, `rumble`, `cursor_shapes`, `display`, `audio_format`, `memory_profiler`, `data_folder`. Also the two services with the calls of both systems: `Rt` in `system_calls`, and `Probe` in `resource_usage` |
| `metal` | The graphics of macOS |
| `macos` | The window, cursors, gamepads, haptics, sound, processes, local sockets, languages, and what reads Objective-C objects |
| `windows` | What Windows does in another way. A function that a public call hands over to begins with `win_` |
| `vulkan` | The graphics of Windows. It has no code for one system but the place of the library, the surface of a window and the locks, so it also runs on a Mac |

### What each platform gives

"Compiled" means that a console program for Windows with this call links.

| Part | macOS | Windows |
|---|---|---|
| Number and name of the process, is another one running, the end of the program | Foundation, `kill`, `_exit` | Compiled |
| Working folder, values of the environment, folder for saves, languages | Foundation | Compiled. Saves go to `%APPDATA%` |
| Clock, time of a thread | Foundation, `clock_gettime_nsec_np` | Compiled. The clock is `QueryPerformanceCounter`, as for the sound of Windows |
| Finding and calling Vulkan | Compiled | Compiled |
| Device, queue, memory, buffers, textures, views, samplers, uploads, reading back, the pictures of a window | Metal, and Vulkan through MoltenVK | Written, but never compiled for Windows and never run on either system |
| Shaders, pipelines, frames, passes, fences, pass timer | Metal | Missing. `Gpu.compile_library` fails with a `GpuError`, so a game with Vulkan ends at its start with a reason |
| Window, screen, events, clipboard | AppKit | Missing: user32. `Key` has the key codes of macOS, which are also in the saved bindings, so Windows needs a table from its own codes to `Key` |
| Cursors | `NSCursor` | Missing: `CreateIconIndirect`. The outlines are shared, but `create_cursor` still draws the pixels and makes the `NSCursor` in one function |
| Gamepads, rumble | GameController, Core Haptics | Missing: XInput or GameInput. `Gamepad` and `RumbleMixer` are shared |
| Sound output, sound files | Audio Unit, AVFAudio, a queue of Dispatch | Missing: WASAPI, Media Foundation, and a thread of its own for the output |
| Local sockets | POSIX | Missing: `AF_UNIX` of Winsock, with `WSAPoll`, `ioctlsocket` and `closesocket` in place of `poll`, `fcntl` and `close` |
| Running a program, redirecting the errors | `NSTask`, `dup2` | Missing: `CreateProcessW`, `SetStdHandle` |
| Files inside of an app, text editor, opening a folder, double click on a title bar | AppKit | Missing |
| Crash reports | `~/Library/Logs/DiagnosticReports` | Missing: `crash_report_folder` gives nothing |
| Memory, open files, page reads, slow frames | `proc_pidinfo`, `proc_pid_rusage` | Missing: `K32GetProcessMemoryInfo`. `Gpu.memory_usage` also needs the graphics |
| A picture that two processes share | IOSurface | Missing. Only the editor and an agent that looks at a game need it |
| Sparse textures | Metal, tiles of 16 KB | Missing. The standard blocks of Vulkan have 64 KB, so `TILE_BYTES` and `PixelFormat.tile_size` cannot stay constants of Metal |

Outside of `platform` these places know macOS:

- `asset_cache` has a service of its own with `mmap`, `madvise`, `flock` and `pread`. A game needs it, so it comes before the first window on Windows.
- `game_audio` calls `Rt.pool_push` and `Rt.pool_pop` itself, in `player.blood` and `file_reader.blood`.
- `harness`, `workbench` and `shader_library` build paths from `HOME` and `Library/Caches`.
- `workbench`, `apps/game_editor` and `apps/agent_server` start programs of macOS, such as `codesign` and `open`. Making a game stays on the Mac.

### How one adds a call

A name of a namespace exists only once, also when it is for one system. So a public call has one definition, and that branches:

```blood
pub fn working_folder() -> str needs { Rt } {
    if std.os.target() is .Windows { return win_working_folder() }
    ...
}
```

1. The public call stays where it is, with the same name, parameters, `needs` and `fails`. Its first line asks for Windows, and the rest is the code of macOS. For a program the compiler keeps only the branch of its system, also with `--dev`. Write the question into the function itself. Behind a helper, such as `on_windows()`, both branches stay and the build for Windows stops.
2. The code for Windows is a function `win_...` in `windows/`. It is not `pub`.
3. The function of the system is a line in `Rt`, or in `Probe` if the caller holds only that, with `@target(os: "windows")` in front and a name that begins with `win_`. A normal function cannot provide a service, so a service of its own would change the `needs` of every caller.
4. The C name goes into `symbols` of `package.blood`. Everything of kernel32 links by itself. Another library goes into `windows: Link { libs: ["user32"] }`.
5. A type that both systems use has no field of one system, or it has an `Id`, which only the code that made it reads.

If a program for Windows reaches a call that is missing, the build stops and names the function that lacks the first line: `foreign symbol 'sel_registerName' is @target(os = "macos") and reachable on x86_64-pc-windows-msvc (hemoglobine_platform.Gpu.open)`. This is the list of the work that is left. It names one function each time. A call of C without `@target` stops the linker instead, as an undefined symbol. Two kinds need `@target`, because nothing stops them: calls into Objective-C, which Blood replaces by a trap on Windows, and names that Windows has too, such as `open` and `send`. `blood check` looks at none of this. Only a build for Windows does.

### Building for Windows

`blood` 0.0.22 builds for Windows on a Mac. `lld-link` must be in the `PATH`, and the libraries of Microsoft, as `xwin` unpacks them, in the variable `LIB`:

```sh
SDK=~/.local/share/hemoglobine/windows-sdk
export LIB="$SDK/crt/lib/x86_64;$SDK/sdk/lib/ucrt/x86_64;$SDK/sdk/lib/um/x86_64"
blood build GAME.main --target x86_64-pc-windows-msvc -o GAME.exe
```

- Without `LIB` the linker says `could not open 'kernel32.lib'`.
- A program opens a console. With `LINK="/SUBSYSTEM:WINDOWS /ENTRY:mainCRTStartup"` in front of `blood build` it opens none. The flag in `ld_flags` is refused in 0.0.22.
- `llvm-readobj --file-headers --coff-imports GAME.exe` shows the form of the program and each function that it takes from Windows.
- A program needs `VCRUNTIME140.dll`, which comes with the Visual C++ Redistributable. Windows does not have it by itself.

### Vulkan, also on a Mac

Vulkan can be proved only on the Mac, so the same code has to run there through MoltenVK. `vulkan/` holds the device and its resources. The shaders, pipelines, frames and passes behind it are missing.

- **The choice is made at the start.** Windows always takes Vulkan. On macOS `Gpu.open` takes Metal, and Vulkan if `HEMOGLOBINE_GRAPHICS` is `vulkan`. If no Vulkan is found, that is a `GpuError` and not a silent Metal. `Gpu.open` is the only place that asks: everything else comes from the `Gpu`.
- **`HEMOGLOBINE_GRAPHICS_DEBUG=1` turns on the validation layers.** Their warnings and errors go to the errors of the program. Without the layers the game does not start and says how to install them.
- **`Id` minus 1 is an address.** There lies a `VulkanDevice`, `VulkanBuffer`, `VulkanTexture` or `VulkanSwapchain`, and `load_struct` reads it. For a sampler it is one word, the `VkSampler`.
- **`tools/vulkan_layouts.py` compares the declarations with the headers of Khronos.** Run it after each change of `structs`, `constants` or the features in `device`. The compiler itself compares only the sizes.
- **The handle says which it is.** The `Id` of a Metal object is an address and therefore even, and that of a Vulkan object is odd. So a call of the graphics begins with `if std.os.target() is .Windows || pass.encoder.is_vulkan() { return ... }`. A program for Windows has no code for Metal. A program for macOS has both, and pays one test of a bit for each call.
- **Nobody links Vulkan.** `VulkanLibrary.open` loads `vulkan-1.dll` on Windows, and on a Mac the loader of Khronos or MoltenVK from Homebrew. So a game also starts where no Vulkan is and can say what is missing, and a game for macOS ships no MoltenVK. MoltenVK calls itself a portability driver, so the loader of Khronos shows it only to an instance with `VK_KHR_portability_enumeration`.
- **A pass writes its calls down.** Blood calls an address that it finds at run time only through an `@indirect` function, and `Rt` can have none, because the callbacks of the sound need `Rt`. So `call_vulkan` hands a list of calls to one function for C, which makes them all. Each entry into that function costs three lookups of values of the thread and a few checks, too much for each draw. So a draw of a `RenderPass` only writes ten words into memory that the frame keeps, and `RenderPass.end` hands them over at once. The compiled code of a trial makes three small copies for each draw. Its time has not been measured.
- **The list lies behind the `Id` of the pass.** A `RenderPass` is borrowed and not `mut` when it draws, and one worker owns it. What a call takes by address, such as a viewport, must lie in the same memory until the pass ends.
- **Each function of Vulkan takes at most eight words**, or a command buffer and three `f32`. Only `vkCmdPipelineBarrier` and `vkCmdWaitEvents` of the Khronos functions take more, and `vkCmdPipelineBarrier2` and `vkCmdWaitEvents2` do their work.
- **Metal orders the passes by itself, and Vulkan does not.** `render_graph` knows what each pass reads and writes. A pass outside of it needs a barrier for everything in front of it. A barrier names no texture, because every texture stays in the layout `GENERAL`.
- **A frame tells the device when it begins and ends.** `VulkanDevice.begin_work` gives it a number, `submit` hands its command buffers to the queue and gives the number to wait for, and `end_work` comes after that. What anybody frees in between lives on until the graphics card is done, as with Metal. An upload of `Texture.write_level` or a new private buffer goes in front of the next `submit`.
- **`submit` takes the drawables too.** It waits until the picture of the window is free, changes its layout, and shows it. A `Drawable` must be drawn into by the same `submit` that gets it.
- **The Y axis of the screen points the other way in Vulkan.** A viewport with a negative height turns it, so no shader changes. Depth goes from 0 to 1 in both.

The Mac cannot prove everything. MoltenVK 1.4.2 gives Vulkan 1.4, but names no extension for ray queries or for mesh shaders, and a graphics card in a PC has memory of its own. Both need a computer with Windows.

## Shaders

New shaders are written in Slang, in `shaders/NAME.slang`. `shader_library` gives Metal its text and Vulkan its SPIR-V. A `.metal` file loads by the same calls as before, and `character_renderer.metal` stays one. `area_fill.slang` is the smallest example.

### A file

- `Shaders.precompile`, `library` and `enable_reload` take a name without its ending. The first folder that has a file of this name decides, so a file of the game wins. If one folder has both, the `.slang` file wins, and the `.metal` file serves only a start that has neither `slangc` nor the text in the cache. `Shaders.spirv(name, entry_point)` gives the bytes for Vulkan.
- A file names each engine file that it uses with `#include "camera.slang"`, at the start of a row. The library puts the text there, and only once. `slangc` itself finds no file: it runs in an empty folder, because the cache and the reload would not see a change of what it reads. So an `import` of a file, or an `#include` with a blank in front of it, is an error. The shared files of `Shaders.open` go only before `.metal` files.
- An entry point has `[shader("vertex")]`, `[shader("fragment")]` or `[shader("compute")]` in front of it. The library compiles each one alone. A pipeline finds it by its plain name, also when two of them have helpers of the same name.
- The structs of Blood come through `platform.ShaderHeader`. Its field `slang` stands before the `.slang` file, and `text` before the `.metal` file. Both take `platform.shader_struct<T>()`. The library checks the size of each struct again in the Metal text. No struct of `ShaderData` has a gap, so an equal size means equal places.
- Write helpers as `[ForceInline]`. Without it Slang puts all slots into a struct in the memory of the thread.
- Use `SV_VulkanVertexID` and `SV_VulkanInstanceID`. They count as `[[vertex_id]]` and `[[instance_id]]` do. `SV_InstanceID` leaves out the first instance of the draw.

### Slots

A slot is declared at the level of the file, never on a parameter of an entry point. The number for Metal and the binding for Vulkan are the same. Buffers and textures use the same numbers on Metal, so each kind has its own set on Vulkan.

| What | Declaration | Metal | Vulkan |
|---|---|---|---|
| Constants | `platform.slang_constants("View", "view", 0)` writes `[[vk::binding(0, 0)]] ConstantBuffer<View> view : register(b0);` | `buffer(0)` | set 0 |
| Rows | `platform.slang_buffer("Line", "lines", 1)` writes `[[vk::binding(1, 0)]] StructuredBuffer<Line> lines : register(t1);` | `buffer(1)` | set 0 |
| Texture | `[[vk::binding(2, 1)]] Texture2D<float4> tints : register(t2);` | `texture(2)` | set 1 |
| Depth map | `[[vk::binding(3, 1)]] DepthTexture2D sun_map : register(t3);` | `texture(3)`, as `depth2d` | set 1 |
| Sampler | `[[vk::binding(0, 2)]] SamplerState smooth : register(s0);` | `sampler(0)`, which `platform` does not bind | set 2 |

- Without `register` Metal takes any free number and nothing says so. Without `vk::binding` the compiler stops with an error.
- A storage texture (`RWTexture2D`, `WTexture2D`) ignores every number on Metal. It takes the first free texture number in the order of the declarations. Look at the Metal text in the cache before you bind one.
- Two things in one slot of one entry point stop the compiler of Metal. Nothing finds them for Vulkan.

### Layouts

- Structs of Blood lie equally on both targets, because SPIR-V is made with `-fvk-use-scalar-layout`. The Vulkan device needs `scalarBlockLayout`, and `spirv-val` needs `--scalar-block-layout`.
- Never put a `float3` into a constant buffer: the next field lies at 16 on Metal and at 12 on Vulkan. `ShaderData` refuses it.
- Write a matrix as `float4 name[4]`, as the headers do.

### What works on one target only

These come from trials with Slang 2026.24.2 on an M5. SPIR-V was checked with `spirv-val` and never ran.

| What | Metal | Instead |
|---|---|---|
| `AppendStructuredBuffer` | Binds the wrong buffers without a word | `RWStructuredBuffer` and an `Atomic<uint>` in the arguments of the draw |
| Size of a compute group | The Metal text does not hold it, and `ComputePipeline.threads_per_group` gives another one | The caller passes the numbers of `[numthreads]` |
| Samplers in the shader | `SamplerState { Filter = ... }` is refused | `__target_switch` with `__requirePrelude("constexpr sampler ...;")` and `__intrinsic_asm "$0.sample_compare(name, $1, $2)"` for Metal |
| `Gather` on a `DepthTexture2D` | Does not compile | `__intrinsic_asm "$0.gather(name, $1)"` for Metal |
| `Texture2D all[]`, `ResourceDescriptorHeap` | Does not compile | `DescriptorHandle<Texture2D<float4>>` in the rows of a buffer, 8 bytes on both targets |
| `RayDesc` beside a `DescriptorHandle` | Does not compile | Declare the struct with `__requirePrelude` |
| `RAY_FLAG_ACCEPT_FIRST_HIT_AND_END_SEARCH` | Ignored without a word | `accept_any_intersection(true)` in a function for Metal |
| `InterlockedMax` on `uint64_t` | Does not compile | `atomic_max_explicit` through `__intrinsic_asm`. The M1 has no such call |
| `WaveMatch`, `WaveMultiPrefixSum`, `WaveActiveAllEqual`, `WaveClusteredSum`, `[WaveSize]` | Missing | Other wave calls work |
| `AllMemoryBarrier`, `DeviceMemoryBarrier` | Each thread of the group must reach it | Never inside of a branch |
| `SubpassInput<uint>` | Works, but its SPIR-V is not valid | `SubpassInput<uint4>`, at the level of the file |
| `[SpecializationConstant]` | `platform` cannot load such a function yet | |

A storage texture that a shader only writes is a `WTexture2D` with `.Store` and a `[format("rgba16f")]`. An `RWTexture2D` costs a fence at each write on Metal.

### The compiler

- The engine is checked with Slang 2026.24.2. `shader_library` takes `slangc` from `SLANGC`, then from the `PATH`, then from `~/.local/slang/bin`.
- What it writes lies in `~/Library/Caches/hemoglobine/shaders`, under a hash of the options, the entry point and the whole source, the version of `slangc`, and a hash of the content. A damaged file does not fit its name, so it is compiled again. Any number of programs can use the folder at once. If it cannot be written, each start compiles again. It is safe to delete, and nothing cleans it.
- Without `slangc` the cache answers for each source that it knows. For another one the `.metal` file beside it serves, and without such a file `Shaders.library` fails and says what to install. Packing does not put the compiled text into an app yet. Until it does, each `.slang` file that an app for another Mac needs keeps a `.metal` file beside it that draws the same, as `area_fill` does.
- An error names the `.slang` file and its row, also when the compiler of Metal finds it. A running game keeps its last good shader.
- A reload waits for `slangc` in the frame, for 10 seconds at most. Then the shader has an error. `platform.run_program` takes the limit.
- The ways around in the table use calls that are internal to Slang. Check them again before you take another version.

## Names of shared files

One worker at a time changes these, in the order of the plan: `docs/modules.md`, `package.blood`, `workspace.blood`, `modules/foundation/platform/{graphics,system_calls,metal/metal}.blood`, `modules/rendering/flat_renderer/renderer.blood`, `shaders/flat_renderer*.metal`, `modules/sound/game_audio/player.blood`, `apps/game_editor/{root,state,panel}.blood`.

An iteration that adds a module or a dependency writes the needed rows for `docs/modules.md` into its commit message. The person who merges puts them into the tables.

## Checkpoints

`tools/checkpoint.sh 0 --against COMMIT` plays the samples without a window, before and after, and compares the pictures. It writes the times of each part of a frame with all workers and with one.
