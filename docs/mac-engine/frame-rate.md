# Frame rate on Apple M5 · 86b12a54

Measured with `tools/frame_rate_capture.py` under the [measurement protocol](checklist.md#measurement-protocol). The evidence folder `out/frame-rate/86b12a54/` is untracked. All frame counts and times were measured under load. Repeat acceptance on an idle machine.

**Incomplete session.** No invalid trace contributes a presentation count. The diagnosis uses the first valid history set per scene, or the first completed route if none was valid. Those histories are provisional. Stalls coincide with activity in a sampled interval. The sample alone cannot establish a cause.

- Room diagnostic 1 was invalid. not frontmost after the route.
- Room acceptance 1 was invalid. not frontmost before the trace, not frontmost after the window, xctrace did not stop, xctrace exit code -9, xctrace export failed, voided: Q1 no, no trace export.
- Forest acceptance 1 was invalid. not frontmost after the window, xctrace did not stop, xctrace exit code -9, xctrace export failed, voided: Q1 no, no trace export.
- Mountains diagnostic 1 was invalid. not frontmost after the route.
- Mountains acceptance 1 was invalid. not frontmost after the window, xctrace did not stop, xctrace exit code -9, xctrace export failed, voided: Q1 no, no trace export.

| Fact | Value |
|---|---|
| Machine | Apple M5, 10 logical cores |
| macOS | 27.2.1 (26B131) |
| Build revision | 86b12a54226d3b9ac43269864b97440b1d167597 |
| Blood | blood 0.0.22 (#609f4152, store vintage #97d9c993) |
| Settings | Metal, High, `HEMOGLOBINE_FULL_DISPLAY=1`, `BLOOD_THREADS` unset |
| Order per scene | diagnostic pass, then acceptance pass |

## Acceptance

| Scene | Options | Distinct presented frames in 60 s | Required | Result | p95 ms | p99 ms | Worst ms | Intervals over 16.7 ms | Intervals over 33.3 ms | Lowest count in one second | Drawable px | Scene px | Display px | Refresh Hz | Pool width | Direct to display | Cold launch s | Attempt | SHA-256 of surfaces.xml |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|---|---:|---:|---|---:|---:|---|
| Room | --bounce --reflections | unavailable | 3600 | under load, not an acceptance | — | — | — | — | — | — | 3420x2148 | 3420x2148 | 3420x2224 | 60 | 10 | — | 0.95 | 1 | — |
| Forest | --dense --materials --waves --fog --particles --props | unavailable | 3600 | under load, not an acceptance | — | — | — | — | — | — | 3420x2148 | 3420x2148 | 3420x2224 | 60 | 10 | — | 1.07 | 1 | — |
| Mountains | --trees --materials --waves --fog --props | unavailable | 3600 | under load, not an acceptance | — | — | — | — | — | — | 3420x2148 | 3420x2148 | 3420x2224 | 60 | 10 | — | 0.66 | 1 | — |

## Diagnosis

| Scene | Frames | Interval p50 ms | Interval p95 ms | Interval worst ms | GPU p50 ms | GPU p95 ms | Next drawable p50 ms | Queue wait p50 ms | Frame submit p50 ms | Over budget GPU / CPU / WAIT | Over 33.3 ms | Stalls with stream or refresh | Top GPU group | Top CPU span | Class | Owner plan |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|---|---|---|
| Room | 256 | 77.73 | 120.76 | 460.85 | 142.38 | 215.40 | 0.03 | 59.78 | 0.01 | 234 / 21 / 1 | 255 | 23 | LIGHTING | Shadows | REFRESH (23)<br>GPU (235)<br>CPU (21) | REFRESH → /Users/alex/Documents/projects/hemoglobine/plans/03-reflections.md<br>GPU → /Users/alex/Documents/projects/hemoglobine/plans/04-lighting.md<br>CPU → /Users/alex/Documents/projects/hemoglobine/plans/08-rendering-threads-158.md |
| Forest | 1111 | 33.55 | 44.95 | 57.21 | 63.67 | 85.58 | 0.07 | 32.32 | 0.01 | 1072 / 0 / 39 | 585 | 186 | LIGHTING | Shadows | STREAM (186)<br>GPU (1111) | STREAM → /Users/alex/Documents/projects/hemoglobine/plans/09-world-streaming.md<br>GPU → /Users/alex/Documents/projects/hemoglobine/plans/04-lighting.md |
| Mountains | 804 | 37.01 | 52.02 | 1094.56 | 66.82 | 89.41 | 0.06 | 22.12 | 0.06 | 767 / 24 / 8 | 604 | 604 | LIGHTING | Shadows | STREAM (604)<br>GPU (775)<br>CPU (24) | STREAM → /Users/alex/Documents/projects/hemoglobine/plans/09-world-streaming.md<br>GPU → /Users/alex/Documents/projects/hemoglobine/plans/04-lighting.md<br>CPU → /Users/alex/Documents/projects/hemoglobine/plans/08-rendering-threads-158.md |

## Rows

### Room

| Lane | Name | Median ms | p95 ms |
|---|---|---:|---:|
| CPU | Cull CPU sum | 0.02 | 0.04 |
| CPU | Frame submit | 0.01 | 0.03 |
| CPU | Input | 0.01 | 0.01 |
| CPU | Instance update and row copies | 0.03 | 0.05 |
| CPU | Light | 0.00 | 0.00 |
| CPU | List and bone uploads | 0.00 | 0.00 |
| CPU | Next drawable | 0.03 | 0.09 |
| CPU | Overlay | 0.19 | 0.28 |
| CPU | Queue wait and pass readback | 59.78 | 102.97 |
| CPU | Recording elapsed | 0.67 | 0.99 |
| CPU | Render | 0.00 | 0.00 |
| CPU | Rules | 0.01 | 0.01 |
| CPU | Screens | 0.04 | 0.05 |
| CPU | Shadows | 8.80 | 12.63 |
| CPU | Sort CPU sum | 0.01 | 0.03 |
| CPU | Views elapsed | 0.04 | 0.06 |
| Pass | lighting | 31.38 | 50.97 |
| Pass | diffuse bounce | 24.07 | 29.34 |
| Pass | antialiasing | 5.32 | 13.13 |
| Pass | reflections | 5.30 | 11.01 |
| Pass | sky light | 4.92 | 9.26 |
| Pass | near shadows | 2.96 | 8.05 |
| Pass | drawn over | 1.19 | 2.49 |
| Pass | surface | 1.17 | 1.98 |
| Pass | sky shadows | 1.11 | 7.35 |
| Pass | moving lamp shadows | 1.07 | 5.92 |
| Pass | overlay | 0.70 | 2.84 |
| Pass | bloom, smaller | 0.69 | 4.72 |

### Forest

| Lane | Name | Median ms | p95 ms |
|---|---|---:|---:|
| CPU | Cull CPU sum | 0.08 | 0.23 |
| CPU | Frame submit | 0.01 | 0.06 |
| CPU | Instance update and row copies | 0.10 | 0.22 |
| CPU | Light | 0.00 | 0.01 |
| CPU | List and bone uploads | 0.00 | 0.00 |
| CPU | Next drawable | 0.07 | 0.10 |
| CPU | Overlay | 0.08 | 0.29 |
| CPU | Queue wait and pass readback | 32.32 | 43.91 |
| CPU | Recording elapsed | 0.35 | 0.96 |
| CPU | Render | 0.00 | 0.00 |
| CPU | Shadows | 0.47 | 1.21 |
| CPU | Simulation | 0.00 | 0.01 |
| CPU | Sort CPU sum | 0.02 | 0.07 |
| CPU | Tree shadows | 0.01 | 0.04 |
| CPU | Trees | 0.05 | 0.15 |
| CPU | Views elapsed | 0.05 | 0.14 |
| Pass | lighting | 9.23 | 12.91 |
| Pass | sky light | 4.80 | 6.80 |
| Pass | antialiasing | 4.23 | 5.84 |
| Pass | indirect surfaces | 4.01 | 5.99 |
| Pass | outdoor surfaces | 3.83 | 6.59 |
| Pass | surface | 1.43 | 4.95 |
| Pass | fog lighting | 1.23 | 1.70 |
| Pass | drawn over | 1.02 | 1.34 |
| Pass | sky shadows | 0.78 | 3.97 |
| Pass | output | 0.67 | 0.91 |
| Pass | scene | 0.45 | 1.39 |
| Pass | halo | 0.44 | 0.55 |

### Mountains

| Lane | Name | Median ms | p95 ms |
|---|---|---:|---:|
| CPU | Cull CPU sum | 0.02 | 0.03 |
| CPU | Frame submit | 0.06 | 0.08 |
| CPU | Instance update and row copies | 0.03 | 0.04 |
| CPU | Light | 0.01 | 0.01 |
| CPU | List and bone uploads | 0.00 | 0.00 |
| CPU | Next drawable | 0.06 | 15.39 |
| CPU | Overlay | 0.29 | 0.38 |
| CPU | Queue wait and pass readback | 22.12 | 37.58 |
| CPU | Recording elapsed | 0.87 | 1.09 |
| CPU | Render | 0.00 | 0.00 |
| CPU | Shadows | 0.72 | 0.94 |
| CPU | Simulation | 0.00 | 0.00 |
| CPU | Sort CPU sum | 0.01 | 0.01 |
| CPU | Tree shadows | 0.11 | 0.53 |
| CPU | Trees | 0.19 | 0.30 |
| CPU | Views elapsed | 0.03 | 0.04 |
| Pass | lighting | 7.73 | 12.93 |
| Pass | outdoor surfaces | 5.61 | 10.93 |
| Pass | surface | 4.30 | 10.33 |
| Pass | antialiasing | 3.72 | 7.40 |
| Pass | sky light | 2.72 | 6.48 |
| Pass | exposure | 0.94 | 2.60 |
| Pass | drawn over | 0.91 | 2.23 |
| Pass | output | 0.80 | 2.65 |
| Pass | outdoor depth pyramid | 0.72 | 1.78 |
| Pass | fog lighting | 0.50 | 1.17 |
| Pass | halo | 0.48 | 1.82 |
| Pass | sky shadows | 0.25 | 1.52 |

## Numbers without a source

| Name | Value | Reason |
|---|---|---|
| TRACE_LEAD_SECONDS | 30 | time for xctrace to start, at least WARMUP_SECONDS |
| TRACE_LIMIT_SECONDS | 100 | TRACE_LEAD_SECONDS + WINDOW_SECONDS + 10 |
| ROUTE_SECONDS | 120 | longer than TRACE_LIMIT_SECONDS - TRACE_LEAD_SECONDS |
| START_TIMEOUT_SECONDS | 180 | wait for the session file and extra trace save time under load |
| FULL_DISPLAY_TRIES | 60 | wait for the full-screen transition |
| ANSWER_TIMEOUT_SECONDS | 20 | wait for one harness answer |
| MAX_INVALID_ATTEMPTS | 3 | bound on repeated invalid attempts |
| ROOM_PERIOD | keys W 5; keys S 5; keys W 5; keys S 5; key F | 20 s, walks and toggles the lamp |
| FOREST_PERIOD | keys W 15 run; keys S 15 run | 30 s, about 59 m out at 4.0 m/s and back |
| MOUNTAINS_PERIOD | keys W 5; keys S 5 | 10 s, about 810 m out at 162 m/s and back |

## Not observed

- The count includes the cost of the running trace.
- Highest quality, packaged apps and Windows are not measured.
