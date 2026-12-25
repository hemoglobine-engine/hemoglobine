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

These files must compile without an edit. So every public call that they use keeps its name, its parameters, its `needs` and its `fails`. A new field of a public struct has a default value, and a new parameter has one too.

## Threads

- Every core culls, sorts, writes instance rows and records commands. There is no thread for rendering, and none for the game. Only events of the window stay on the main thread, because macOS demands it.
- Parallel work goes through `std.tasks`. A public call of the renderer does not ask for `std.tasks.Tasks`. It provides `std.tasks.PoolTasks` inside, so old callers stay as they are. `BLOOD_THREADS` sets the number of workers.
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

One worker at a time changes these, in the order of the plan: `docs/modules.md`, `package.blood`, `workspace.blood`, `modules/foundation/platform/{metal,objc_rt}.blood`, `modules/rendering/flat_renderer/renderer.blood`, `shaders/flat_renderer*.metal`, `modules/sound/game_audio/player.blood`, `apps/game_editor/{state,update}.blood`.

An iteration that adds a module or a dependency writes the needed rows for `docs/modules.md` into its commit message. The person who merges puts them into the tables.

## Checkpoints

`tools/checkpoint.sh 0 --against COMMIT` plays the samples without a window, before and after, and compares the pictures. It writes the times of each part of a frame with all workers and with one.
