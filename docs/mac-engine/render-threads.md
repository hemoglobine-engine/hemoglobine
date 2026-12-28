# Rendering threads on one Forest crossing

Base revision `d85d110c6c052dd0c5a38e491a1e2edbef3211b3` with the commits of branch plan-08-rendering-threads-158.

```text
75a2157e4ef1295ba309d178ac12e8a773f4748eedec392f9d5e6901881599d5  out/render-threads-158/forest
```

```zsh
caffeinate -di python3 -I tools/profile_crossing.py capture out/render-threads-158 --program out/render-threads-158/forest
```

- **Renderer CPU time (R)**: per frame record, `max(0, cpu_us − row("Simulation") − row("Queue wait and pass readback") − row("Next drawable"))`, in microseconds. This is the time of the frame thread outside simulation and outside the two waits. The checklist does not define the term. This plan picks R because game code draws terrain and trees outside every named span (`samples/forest/woodland.blood` lines 110 to 138).

## Recorded results

d85d110c6c052dd0c5a38e491a1e2edbef3211b3
75a2157e4ef1295ba309d178ac12e8a773f4748eedec392f9d5e6901881599d5  out/render-threads-158/forest
Apple M5
10
ProductName:		macOS
ProductVersion:		27.2.1
BuildVersion:		26B131
Graphics/Displays:

    Apple M5:

      Chipset Model: Apple M5
      Type: GPU
      Bus: Built-In
      Total Number of Cores: 10
      Vendor: Apple (0x106b)
      Metal Support: Metal 4
      Displays:
        Color LCD:
          Display Type: Built-in Liquid Retina Display
          Resolution: 2560 x 1664 Retina
          Main Display: Yes
          Mirror: Off
          Online: Yes
          Automatically Adjust Brightness: No
          Connection Type: Internal

All timings measured under load. D6 under load, not an acceptance.
no (answered by Codex)
{"forward_key":"W","forward_seconds":19,"reverse_key":"S","reverse_seconds":26,"slot":7,"t_in":17.08777799998643,"t_out":24.080456333991606}

PASS D4 valid runs 8 of 8
PASS D5 worker modes
RATIO renderer_cpu_us one=9560.500 adaptive=3734.000 adaptive/one=0.391
PASS D6 renderer CPU ratio <= 0.80 (under load, not an acceptance)
PASS D7 recording overlap 0 of 7050 frames
INFO D8 gpu busy at next start one=100.00% adaptive=100.00%
PASS D9 detail settled 8 of 8
PASS D10 detail parity
PASS D11 bindings
D7 missing recording ends Z=0 clock violations C=0

## Stages

| Stage (µs except counts) | One | Adaptive | Adaptive/one |
| --- | --- | --- | --- |
| R | 9560.500 | 3734.000 | 0.391 |
| cpu_us | 48005.000 | 58174.750 | 1.212 |
| gpu_us | 89491.500 | 110253.750 | 1.232 |
| Simulation | 9.500 | 10.000 | 1.053 |
| Shadows | 1826.750 | 1134.000 | 0.621 |
| Instance update and row copies | 370.500 | 184.500 | 0.498 |
| Views elapsed | 445.250 | 304.500 | 0.684 |
| Cull CPU sum | 380.000 | 366.000 | 0.963 |
| Sort CPU sum | 63.000 | 58.500 | 0.929 |
| Merge elapsed | 0.000 | 0.000 | n/a |
| List and bone uploads | 3.000 | 3.000 | 1.000 |
| Render | 2.000 | 2.000 | 1.000 |
| Light | 7.500 | 6.500 | 0.867 |
| Overlay | 247.000 | 236.000 | 0.955 |
| Recording elapsed | 1073.000 | 714.500 | 0.666 |
| Frame submit | 43.000 | 43.000 | 1.000 |
| Queue wait and pass readback | 36066.500 | 55332.750 | 1.534 |
| Next drawable | 63.500 | 86.000 | 1.354 |
| active recording workers | 1.000 | 3.000 | 3.000 |
| distinct view threads | 1.000 | 5.000 | 5.000 |
| cpu_us p95 | 76370.000 | 106900.000 | 1.400 |
| cpu_us max | 202413.000 | 394462.000 | 1.949 |

## Runs

| Pair | Mode | Frames | Left out | R µs | CPU µs | W1 s | W2 s | W1 m | Exit | Unset |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | one | 777 | 0 | 1427.000 | 67458.000 | 1.595 | 1.622 | 37.323 | 0 | 0 |
| 1 | adaptive | 639 | 0 | 1201.000 | 73021.000 | 1.570 | 1.588 | 37.365 | 0 | 0 |
| 2 | adaptive | 555 | 0 | 17676.000 | 91173.000 | 1.683 | 1.617 | 37.407 | 0 | 0 |
| 2 | one | 1175 | 0 | 1118.000 | 38414.000 | 1.565 | 1.558 | 37.386 | 0 | 0 |
| 3 | one | 1104 | 0 | 17694.000 | 41793.000 | 1.613 | 1.584 | 37.386 | 0 | 0 |
| 3 | adaptive | 1151 | 0 | 3176.000 | 40437.000 | 1.587 | 1.580 | 37.386 | 0 | 0 |
| 4 | adaptive | 806 | 6 | 4292.000 | 43328.500 | 1.604 | 1.665 | 37.344 | 0 | 0 |
| 4 | one | 843 | 6 | 17694.000 | 54217.000 | 1.674 | 1.649 | 37.365 | 0 | 0 |

## Texture detail

| Pair | Mode | W1 mips | Last mips before eviction | Mismatched samples |
| --- | --- | --- | --- | --- |
| 1 | one | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 3 |
| 1 | adaptive | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 6 |
| 2 | adaptive | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 8 |
| 2 | one | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 4 |
| 3 | one | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 5 |
| 3 | adaptive | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 5 |
| 4 | adaptive | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 7 |
| 4 | one | [0, 0, 0, 0, 0, 0] | [4, 4, 4, 4, 4, 4] | 5 |

D12 look: no (answered by Codex)

## What the crossing showed

| Mode | Median R | Recording ended after submit began | GPU still busy at next start | Slot 7 at W1 | Slot 7 at W2 |
| --- | ---: | ---: | ---: | --- | --- |
| One worker | 9,560.5 µs | 0 of 3,899 | 100% | Six maps at level 0 | Evicted |
| Adaptive | 3,734 µs | 0 of 3,151 | 100% | Six maps at level 0 | Evicted |

**D6 is under load, not an acceptance.** The comparison uses the median of four run medians per mode. Each run combines valid frames from both walks. The renderer CPU ratio was 0.391, but individual run medians varied from 1,118 to 17,694 µs. The adaptive mode also spent longer waiting for the queue and pass readback. Repeat on an idle machine before deciding the 20% target.

No recording job crossed the start of submission in 7,050 valid frames. The GPU still had work outstanding at the next frame start in every case. This observation precedes the next simulation step. It does not measure how long the GPU ran into that step. The clock signature was `pub fn std.perf.now_ns() -> u64 = @intrinsic("now_ns")`. No frame failed the clock ordering check.

The followed slot reached full detail in all eight runs and returned to its base bindings after eviction. During the walks, 3 to 8 samples per run showed temporary mip mismatches. No binding was missing or foreign. I saw no visible jump in sharpness or seam on a log or boulder in the paired images. The images sample movement and stops. A tree obscured one return view.

## Capture and verification

- The release build used `98508a41670c682d40fa0414cbf908bdb6841805`. The arm64 executable passed its SHA-256 check. The engine sources matched that revision throughout. The initial workspace and target checks passed, the lint filter found no new symbols, and the frozen paths had no changes or affected callers.
- The module check exited 0 and reported 176 modules. Its final line named two unbuilt humanoid clips, `rifle_reload_first_person` and `run_compendium`. This differs from the expected final line in S8. Both clips lie outside this work.
- The capture client was the only source file changed after the build. Large profile replies timed out. Pair 1 used the original client for the one-worker run. The remaining runs through pair 2 used a larger receive buffer. From pair 3, overlapping histories used independent harness connections to the same process. The timeout and frame-order rules stayed in force. Invalid attempts remain in the capture folder and contribute no frames.
- Pair 4 used the harness for pictures at the start, during both walks and at both stops. The valid picture prefixes are `4-adaptive` and `4-one.retry.1798498152068010000` in `out/render-threads-158/pictures/`. Each mode excluded six intervals containing inspection frames.
- The results cover Forest on this Mac. Starter, Mountains, Room, Windows and independent presentation counts remain unmeasured here. T1 stays open.

## Idle repeat

From the plan 08 worktree on an idle M5, keep the same display setting and use mains power. Use a fresh folder so the client cannot skip any measured runs. The commands reuse the route and verify the same executable.

```zsh
shasum -a 256 -c out/render-threads-158/SHA256SUMS &&
mkdir out/render-threads-158-idle &&
cat out/render-threads-158/route.json > out/render-threads-158-idle/route.json &&
caffeinate -di python3 -I tools/profile_crossing.py capture out/render-threads-158-idle --program out/render-threads-158/forest
```

## Constants marked `# no source`

- `PROFILE_STAGGER_SECONDS` = 0.5 s
- `SAMPLE_SECONDS` = 0.5 s
- `QUIET_SAMPLES` = 3 samples
- `SETTLE_LIMIT_SECONDS` = 30 s
- `SESSION_LIMIT_SECONDS` = 300 s
- `ANSWER_LIMIT_SECONDS` = 10 s
- `QUIT_LIMIT_SECONDS` = 20 s
