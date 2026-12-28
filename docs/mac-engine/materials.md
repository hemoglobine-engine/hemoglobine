# Material parity · 54d2ef90

A card shows one model alone at 128 × 128 pixels with the sky and camera of the Assets thumbnail. Compare the editor preview (P), Room in the checkout (R) and the packaged Room app (E), which uses the same `App.draw_model_card` call as R. The provisional limit is a largest channel difference of 2 out of 255 because `tools/compare_pictures.py:29` counts a pixel only above 2. Alex has yet to confirm this limit.

## Reference surfaces

| Class | Model | Source |
| --- | --- | --- |
| Metal | `brass_vase_01_2k` | Poly Haven brass vase, CC0, `samples/room/assets/MATERIALS.md:3` |
| Wood | `parquet` | Poly Haven herringbone parquet, CC0, `samples/room/assets/MATERIALS.md:3` |
| Glass | `windows` | Two panes with transmission 1, `samples/room/tools/furnish.py:76` |
| Legacy control | `chair` | `samples/room/assets/models/chair.body`, BOD2 without materials |
| Leaves | none in the repository | open |

## Inputs

| Check | Command | Expected result |
| --- | --- | --- |
| D2 · Model files | `diff -r samples/room/assets/models "${TMPDIR:-/tmp}/materials-20/RoomCard-20.app/Contents/Resources/assets/models"` | No output, exit 0 |
| D3 · Decoded materials for all four models | `diff out/materials-20/inputs/checkout.txt out/materials-20/inputs/package.txt` | No output, exit 0 |

## Known differences between the paths

- K1. The card uses June 1 at noon, latitude 45 (`modules/app/application/model_card.blood:13`). A rules level uses June 12 and level settings or a moving hour and latitude 47 (`modules/app/rules_game/rules_game.blood:230-231`). Room has its own hours (`samples/room/main.blood:38`).
- K2. P uses exposure 1.0 (`modules/rendering/flat_renderer/render_settings.blood:8`). A rules level uses its light or the brightness setting (`modules/app/rules_game/rules_game.blood:234`).
- K3. P defaults to Scene. R takes an environment override or Scene. E uses a named preset in `quality.txt` unless overridden (`modules/app/application/app.blood:131-140`). High scales to 0.875 and Scene to 1.0 (`modules/rendering/flat_renderer/quality.blood:27-30`).
- K4. P and R compile Slang source. E loads linked Metal libraries (`apps/game_editor/panels/assets/pictures.blood:9-11`, `modules/app/application/app.blood:102-105`).
- K5. P renews shadows at draw entry (`modules/rendering/flat_renderer/renderer.blood:239-240`). R and E start a scene pass and finish with an overlay (`modules/app/application/app.blood:268,395`).
- K6. The Material panel checks map formats (`apps/game_editor/panels/material.blood:145-160`). The game and prefab preview load the maps without that check (`modules/app/rules_game/picture.blood:66`, `apps/game_editor/panels/assets/pictures.blood:25`).
- K7. All paths read the same DDS bytes. Packaging copies the files unchanged (`modules/app/workbench/profile_resources.blood:54`).
- K8. P shows only base colour for models without materials (`apps/game_editor/panels/assets/pictures.blood:87`, `docs/guide/picture.md:477`). R and E light the instance (`modules/app/application/model_card.blood:20-27`).

## Live session L1

### L1 · Cards and Room pictures without a window (one session, all of D6 to D12)

This session is the windowless part of checklist sessions 2 and 3 for M5 (`docs/mac-engine/checklist.md:146-147`). It stands alone.

- **Build that must exist first:** `apps/game_editor/out/editor-p0`, `apps/game_editor/out/editor`, `samples/room/out/room`, `${TMPDIR:-/tmp}/materials-20/RoomCard-20.app`. Codex made all four in step S7 with its `blood build`, `tools/pack_shaders.sh`, `tools/app.sh` and `ditto` commands. Their digests are in `out/materials-20/builds.sha256`.
- **Scene:** the card of one model (camera, sky and size from `apps/game_editor/panels/assets/pictures.blood:81-84`), for `brass_vase_01_2k`, `parquet`, `windows` and `chair` of `samples/room/assets/models`; and the default Room view of `--shot` (`samples/room/main.blood:208-212`).
- **Quality:** preset `Scene` (no variable; `modules/rendering/flat_renderer/renderer.blood:20`) and preset `High` (`HEMOGLOBINE_QUALITY=high`, `modules/app/application/app.blood:131`; in the app `quality.txt`, `docs/guide/start.md:140`).
- **Route:** none. **Duration:** each command draws one frame and ends by itself (`samples/room/main.blood:235`, default `--frames` 1). No time is set.
- **Actions for Alex**, in a terminal at the repository root, in this order. Each block is one paste.

1. Preview before the change (P0):

```sh
root=$PWD; mkdir -p "$root/out/materials-20/P0-1"; for m in brass_vase_01_2k parquet windows; do env -u HEMOGLOBINE_HARNESS -u HEMOGLOBINE_QUALITY apps/game_editor/out/editor-p0 --root "$root" --asset-picture "$root/samples/room/assets/models/$m.body" --picture-out "$root/out/materials-20/P0-1/$m.png" || echo "FAILED P0 $m"; done 2>&1 | tee -a out/materials-20/L1.log
```

2. Preview, presets Scene and High, twice each:

```sh
root=$PWD; for run in 1 2; do mkdir -p "$root/out/materials-20/P-scene-$run" "$root/out/materials-20/P-high-$run"; for m in brass_vase_01_2k parquet windows; do env -u HEMOGLOBINE_HARNESS -u HEMOGLOBINE_QUALITY apps/game_editor/out/editor --root "$root" --asset-picture "$root/samples/room/assets/models/$m.body" --picture-out "$root/out/materials-20/P-scene-$run/$m.png" || echo "FAILED P scene $m"; env -u HEMOGLOBINE_HARNESS -u HEMOGLOBINE_QUALITY apps/game_editor/out/editor --root "$root" --asset-picture "$root/samples/room/assets/models/$m.body" --picture-out "$root/out/materials-20/P-high-$run/$m.png" --picture-quality high || echo "FAILED P high $m"; done; done 2>&1 | tee -a out/materials-20/L1.log
```

3. Game from the checkout, presets Scene and High, twice each:

```sh
root=$PWD; for run in 1 2; do mkdir -p "$root/out/materials-20/R-scene-$run" "$root/out/materials-20/R-high-$run"; for m in brass_vase_01_2k parquet windows chair; do (cd samples/room && env -u HEMOGLOBINE_HARNESS -u ROOM -u HEMOGLOBINE_QUALITY ./out/room --shot "$root/out/materials-20/R-scene-$run/$m.png" --card "$m") || echo "FAILED R scene $m"; (cd samples/room && env -u HEMOGLOBINE_HARNESS -u ROOM HEMOGLOBINE_QUALITY=high ./out/room --shot "$root/out/materials-20/R-high-$run/$m.png" --card "$m") || echo "FAILED R high $m"; done; done 2>&1 | tee -a out/materials-20/L1.log
```

4. Packaged app, preset High from `quality.txt`, twice:

```sh
root=$PWD; APP="${TMPDIR:-/tmp}/materials-20/RoomCard-20.app"; for run in 1 2; do mkdir -p "$root/out/materials-20/E-high-$run"; for m in brass_vase_01_2k parquet windows chair; do env -u HEMOGLOBINE_HARNESS -u ROOM -u HEMOGLOBINE_QUALITY "$APP/Contents/MacOS/room" --shot "$root/out/materials-20/E-high-$run/$m.png" --card "$m" || echo "FAILED E $m"; done; done 2>&1 | tee -a out/materials-20/L1.log
```

5. Whole Room view, game twice and app once, preset High, no further option:

```sh
root=$PWD; APP="${TMPDIR:-/tmp}/materials-20/RoomCard-20.app"; mkdir -p out/materials-20/room-R-1 out/materials-20/room-R-2 out/materials-20/room-E-1; for run in 1 2; do (cd samples/room && env -u HEMOGLOBINE_HARNESS -u ROOM HEMOGLOBINE_QUALITY=high ./out/room --shot "$root/out/materials-20/room-R-$run/room.png") || echo "FAILED room R $run"; done 2>&1 | tee -a out/materials-20/L1.log; { env -u HEMOGLOBINE_HARNESS -u ROOM -u HEMOGLOBINE_QUALITY "$APP/Contents/MacOS/room" --shot "$root/out/materials-20/room-E-1/room.png" || echo "FAILED room E"; } 2>&1 | tee -a out/materials-20/L1.log
```

- **Files that the session leaves:** `out/materials-20/L1.log`; 3 PNG files in each of `P0-1`, `P-scene-1`, `P-scene-2`, `P-high-1`, `P-high-2`; 4 PNG files in each of `R-scene-1`, `R-scene-2`, `R-high-1`, `R-high-2`, `E-high-1`, `E-high-2`; `room.png` in each of `room-R-1`, `room-R-2`, `room-E-1`; all below `out/materials-20/`.
- **What Alex answers** (a file cannot hold it):
  1. "Did any of the five blocks open a window? yes or no." Expected: no.
  2. "Did every block return to the prompt by itself? yes or no." Expected: yes.
- **Afterwards:** Codex runs "Proof", part L1.

## After the session

1. The session used the builds of S7:

```sh
shasum -a 256 -c out/materials-20/builds.sha256
```
Expected: four lines that end in `OK`. Otherwise the session is void: R5.

2. The session log holds no failure, and every picture exists with its size:

```sh
grep -c "^FAILED" out/materials-20/L1.log; file out/materials-20/P0-1/*.png out/materials-20/P-scene-1/*.png out/materials-20/P-scene-2/*.png out/materials-20/P-high-1/*.png out/materials-20/P-high-2/*.png out/materials-20/R-scene-1/*.png out/materials-20/R-scene-2/*.png out/materials-20/R-high-1/*.png out/materials-20/R-high-2/*.png out/materials-20/E-high-1/*.png out/materials-20/E-high-2/*.png | grep -c "PNG image data, 128 x 128"; file out/materials-20/room-R-1/room.png out/materials-20/room-R-2/room.png out/materials-20/room-E-1/room.png | grep -c "PNG image data, 1600 x 1000"
```
Expected: `0`, then `39`, then `3`. (39 = 5 P folders with 3 cards and 6 R and E folders with 4 cards. 1600 by 1000 is the default size, `samples/room/main.blood:124`.) Otherwise: R5.

3. The comparisons. `tools/compare_pictures.py` walks the first folder (line 19), so the folder with fewer pictures stands first:

```sh
c=out/materials-20/compare; e=out/materials-20
tools/compare_pictures.py $e/P-scene-1 $e/P-scene-2 > $c/P-scene_repeat.txt
tools/compare_pictures.py $e/P-high-1 $e/P-high-2 > $c/P-high_repeat.txt
tools/compare_pictures.py $e/R-scene-1 $e/R-scene-2 > $c/R-scene_repeat.txt
tools/compare_pictures.py $e/R-high-1 $e/R-high-2 > $c/R-high_repeat.txt
tools/compare_pictures.py $e/E-high-1 $e/E-high-2 > $c/E-high_repeat.txt
tools/compare_pictures.py $e/P0-1 $e/P-scene-1 > $c/P0_vs_P-scene.txt
tools/compare_pictures.py $e/P-scene-1 $e/R-scene-1 > $c/P-scene_vs_R-scene.txt
tools/compare_pictures.py $e/P-high-1 $e/R-high-1 > $c/P-high_vs_R-high.txt
tools/compare_pictures.py $e/R-high-1 $e/E-high-1 > $c/R-high_vs_E-high.txt
tools/compare_pictures.py $e/P-high-1 $e/E-high-1 > $c/P-high_vs_E-high.txt
tools/compare_pictures.py $e/room-R-1 $e/room-R-2 > $c/room_R_repeat.txt
tools/compare_pictures.py $e/room-R-1 $e/room-E-1 > $c/room_R_vs_E.txt
tools/compare_pictures.py $e/P-scene-1 $e/P-high-1 > $c/P-scene_vs_P-high_info.txt
wc -l $c/*.txt
```
Expected line counts: P files 3; `R-scene_repeat`, `R-high_repeat`, `E-high_repeat`, `R-high_vs_E-high` 4; both `room_` files 1.

4. Pass or fail with limit 0 (D6, D7, first half of D12):

```sh
for f in P-scene_repeat P-high_repeat R-scene_repeat R-high_repeat E-high_repeat P0_vs_P-scene room_R_repeat; do grep -Ev ': mean [0-9.]+, largest 0, ' out/materials-20/compare/$f.txt && echo "FAIL $f" || echo "PASS $f"; done
```
Expected: seven lines `PASS`. A `FAIL` line follows the offending comparison lines.

5. Pass or fail with limit 2 (D8 to D11, second half of D12):

```sh
for f in P-scene_vs_R-scene P-high_vs_R-high R-high_vs_E-high P-high_vs_E-high room_R_vs_E; do grep -Ev ': mean [0-9.]+, largest [0-2], ' out/materials-20/compare/$f.txt && echo "FAIL $f" || echo "PASS $f"; done
```
Expected: five lines `PASS`.

The results are in `out/materials-20/results.md`.

## Open

- Obtain a licensed leaf model with alpha mode MASK.
- Check shared materials and the Material panel sphere in the reopened level and export in sheet L2.
- Confirm the channel limit with Alex.
- Decide whether to share map format checks across the paths (K6).
