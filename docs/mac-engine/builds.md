# Mac builds · 95c4f6cb

We built Forest, Mountains, Room, Outpost, Crates, Hills, Starter and Hello for arm64 at High quality with ad hoc signatures. The build Mac ran macOS 27.2.1 and Blood 0.0.22. The raw files are in `out/mac-builds-22/`. The offline checks ran without launching the editor or games. The live checks below followed on the same Mac.

Commit `7144ee93` removed the Starter sample, so we used the editor’s `templates/new_game` template at `out/mac-builds-22/.blood/starter`, with sources linked from the worktree’s ignored build area.

| Check | What was run | Result | Evidence file |
|---|---|---|---|
| D1 | Export the saved Starter profile without a program | pass · `app.sh: linking starter.main with --release` once, `PASS compare (executable=exact, shaders=exact)` | `logs/app-profile.log`, `compare-profile.txt` |
| D2 | Compare two independent Starter links and shader packs | pass · `PASS control with flags:` · `PASS compare (executable=exact, shaders=exact)` | `compare-control.txt`, `compare-flags.txt`, `programs.sha256` |
| D3 | Refuse an occupied destination, missing input and damaged shader pack, then compare all prior digests | pass · `PASS preserve` | `preserve/result.txt`, `preserve/k1.log`, `preserve/k2.log`, `preserve/k3.log` |
| D4 | Inspect signatures, linked libraries and bundle contents against sources | pass · 8 × `PASS standalone` and 8 inspections ending in `compiled files, high` | `standalone/<package>.txt`, `inspect/<package>.txt` |
| D5 | Extract each archive and compare every signed file with the original | pass · 8 × `PASS archive` | `archives/SHA256SUMS`, `archive-check/<package>.txt` |
| D6 | Verify delivery archives beside the script and three argument files | pass · `forest.zip: OK`, `mountains.zip: OK`, `room.zip: OK`, `starter.zip: OK` | `deliver/SHA256SUMS` |
| D7 | Record build checks and live sessions | this page | — |
| D8 | Build Starter and Room twice in the editor and compare the first exports | pass · Starter `PASS compare (executable=exact, shaders=exact)` · Room `PASS compare (executable=exact, shaders=exact)` · Yes (answered by Codex), both second presses showed `Build could not start` and `already exists. Choose another title.` | `compare-editor-starter.txt`, `compare-editor-room.txt`, `editor/L1.txt` |
| D9 | Launch, quit and relaunch on a clean Apple silicon Mac | not seen running · a second clean Mac was unavailable | `clean-mac/status.txt`, local observations in `local-mac/observations.txt` |

Both exact checks passed. The compare flags file contains one empty line.
The two Starter release links had identical SHA-256 digests. Both independent shader packs matched byte for byte. The saved profile JSON was accepted.

## Minimum macOS

| Package | LSMinimumSystemVersion | Mach-O minos |
|---|---|---|
| forest | 15.0 | 15.0 |
| mountains | 15.0 | 15.0 |
| room | 15.0 | 15.0 |
| outpost | 15.0 | 15.0 |
| crates | 15.0 | 15.0 |
| hills | 15.0 | 15.0 |
| starter | 15.0 | 15.0 |
| hello | 15.0 | 15.0 |

## Live sessions

For L1, Codex used the unchanged executable from `tools/editor.sh` in a temporary app bundle so the screen tool could select its window. Starter used `BLOOD_DB=out/plan22-store` for the project’s own compiler cache. Both signed executables and both pairs of signature files also matched.

For the local part of L2, Codex ran the extracted apps from a separate volume outside all checkouts with `PATH=/usr/bin:/bin` on macOS 27.2.1. Forest, Mountains and Room each showed their scenes three times, Starter twice. All four apps quit on Command-Q.

Mountains showed green ridges and controls on the default relaunch and a foggy lake surrounded by trees with the five options in `deliver/mountains.args`. For both launches, Codex used LLDB to set and verify 1% gain on the engine’s own output AudioUnit before playback. Both processes exited with status 0 on Command-Q. See `local-mac/evidence/mountains-2.log`, `mountains-3.log` and `mountains-relaunch-check.txt`.

All four apps kept their original file hashes and valid signatures. No new crash reports appeared. All times were measured under load and excluded from the verdict.

Clean Mac launches, relaunches and quarantine handling for all four games were **not seen running**. P12 still requires the second Mac’s `clean-mac/results.txt` and `clean-mac/evidence/`.

The original sheets and proof commands follow verbatim. For this revision, substitute the template project above for `samples/starter` in L1 and P11 and pass its workspace path to `tools/editor.sh` before `--open starter`.

### L1 · Editor export of Starter and Room (development Mac)

- **Why Alex:** Only a person can press **Build**: `apps/game_editor/panels/build.blood:113` ignores agents and headless editors. Only Alex starts the editor (Rule 3).
- **Must exist first:** `out/mac-builds-22/apps/starter.app` and `out/mac-builds-22/apps/room.app` (Proof P3), `out/mac-builds-22/compare-flags.txt` (Proof P5), and the commits of steps S2 to S6. `samples/starter/out/starter.app` and `samples/room/out/room.app` must not exist (step S1, Proof P6).
- **Scene, quality, route, duration:** No scene and no route; the session builds and plays nothing. Quality High, the default of a new profile (`modules/app/workbench/build_profiles.blood:10`). Duration: until the panel shows `Package ready` twice; no source sets a time.
- **Actions:**
  1. Stay at the last commit of branch `plan-22-mac-builds`. Change no file under `modules/`, `shaders/`, `samples/` or `assets/` before the session.
  2. In a Terminal in the repository root, run `tools/editor.sh --open starter`. The Terminal start gives the editor the same `PATH` as the command-line exports had.
  3. Open the tab **Build** in the bottom panel (`apps/game_editor/panels/build.blood:28`).
  4. Leave **macOS** selected, the package name `starter` and **High**. Do not choose **Save profiles**.
  5. Choose **Build out/starter.app** (`apps/game_editor/panels/build.blood:230`). Wait until the state line ends with `Package ready` (`apps/game_editor/panels/build.blood:61`).
  6. Choose **Build out/starter.app** once more. Read the state line and the line below it.
  7. Open the sample Room from the start screen. Repeat actions 3 to 6 with the package name `room` and the button **Build out/room.app**.
  8. Quit the editor.
- **Files the session leaves:** `samples/starter/out/starter.app` and `samples/room/out/room.app`.
- **Question for Alex (yes/no):** "After the second press of Build, did the panel show `Build could not start` and a line ending in `already exists. Choose another title.`, for Starter and for Room?" Sources of the two texts: `apps/game_editor/panels/build.blood:106`, `modules/app/workbench/build_profiles.blood:88`.
- **Afterwards:** Codex runs Proof P11, then step S8.
- **While waiting:** Codex finishes D1 to D7 and records D8 as open.

### L2 · Launch and relaunch on a clean Mac

- **Why Alex:** Codex has no second machine, and only Alex starts a packaged app (Rule 3). A packaged game has no harness (`modules/app/application/app.blood:99`), so Alex's eyes decide whether the scene shows.
- **Must exist first:** `out/mac-builds-22/deliver/` (Proof P10) with `starter.zip`, `room.zip`, `forest.zip`, `mountains.zip`, three `.args` files, `SHA256SUMS` and `clean_mac_check.sh`.
- **Which Mac (Alex chooses one):**
  - A · A second Apple silicon Mac that never had Xcode, the Command Line Tools or Homebrew. The macOS version must be at least the highest value in the table `Minimum macOS` of `docs/mac-engine/builds.md`. This option decides D9 in full.
  - B · A fresh macOS virtual machine on Apple silicon. The gate `clean` can pass. A failed launch can come from the virtual graphics device; Codex reports the result as "virtual machine".
  - C · A new user account on the development Mac. The gate `clean` fails, because Xcode and Homebrew stay installed for every account. This option shows only fresh caches and fresh saved state. D9 stays open.
- **Scene, quality, route, duration:** Launch 1 and launch 2 show the default scene of each game. Launch 3 uses the fixed options of `docs/mac-engine/checklist.md:40` to 47: Room `--bounce --reflections`; Forest `--dense --materials --waves --fog --particles --props`; Mountains `--trees --materials --waves --fog --props`; Starter has no launch 3. Quality High, read by the game from `Contents/Resources/quality.txt` (`modules/app/application/app.blood:132`). No route. Duration: until the scene shows; `docs/mac-engine/checklist.md:139` asks only to load the level, quit and relaunch.
- **Actions:**
  1. Copy the folder `out/mac-builds-22/deliver` to the chosen Mac, by AirDrop, a USB drive or a shared folder.
  2. On that Mac, open Terminal. Run `cd` with the path of the copied folder. Run `bash clean_mac_check.sh`.
  3. For each game the script opens the app. Look at the window. Quit the game with Command-Q. Answer the question of the script with `y` or `n`.
  4. If macOS refuses to open an app: open System Settings, Privacy & Security, choose **Open Anyway**, then answer `r`. This approval is expected with the ad hoc signature; `/Users/alex/Documents/projects/hemoglobine/plans/24-public-mac-release.md` removes the approval.
  5. Do not start `git`, `xcrun`, `otool`, `lipo`, `clang` or `make` on that Mac. macOS then offers to install the developer tools.
  6. Copy the file `results.txt` and the folder `evidence` from that folder to `out/mac-builds-22/clean-mac/` on the development Mac.
- **Files the session leaves:** `out/mac-builds-22/clean-mac/results.txt` and `out/mac-builds-22/clean-mac/evidence/`.
- **What Alex looks at, and the question (yes/no, asked by the script per launch):** "Did <game> show its scene in a window and quit on Command-Q?" The script writes each answer into `results.txt`.
- **Afterwards:** Codex runs Proof P12, then step S8.
- **While waiting:** Codex finishes D1 to D7 and records D9 as open.

### P11 · After live session L1: compare the editor exports (D8)

Run only after Alex reports that session L1 is finished.

```bash
(
set -uo pipefail
ev=out/mac-builds-22
test -z "$(git diff --stat "$(cat "$ev/revision.txt")" HEAD -- modules shaders samples assets tools/shader_pack tools/sample_assets.tsv)" || { echo "FAIL sources changed since the command-line exports"; exit 1; }
mkdir -p "$ev/editor"
bad=0
for p in starter room; do
	mv "samples/$p/out/$p.app" "$ev/editor/$p.app" || { bad=1; continue; }
	python3 -I tools/mac_delivery.py compare "$ev/editor/$p.app" "$ev/apps/$p.app" $(cat "$ev/compare-flags.txt") > "$ev/compare-editor-$p.txt" 2>&1 || bad=1
	tail -n 1 "$ev/compare-editor-$p.txt"
done
[ "$bad" = 0 ]
)
```

Expected: exit 0 and two lines that start with `PASS compare`. D8 passes when both lines pass and Alex answered "yes" to the question of L1. A `FAIL` line names the rule and the paths that differ; report the whole file. Do not repair a difference; a difference between the two paths lies in Blood code.

### P12 · After live session L2: read the clean Mac result (D9)

Run only after Alex has copied the result files to `out/mac-builds-22/clean-mac/`.

```bash
(
set -uo pipefail
ev=out/mac-builds-22
grep -E '^(FAIL|NOTE)' "$ev/clean-mac/results.txt"
grep -c -E '^PASS (starter|room|forest|mountains) launch [123]: ' "$ev/clean-mac/results.txt"
grep -x 'PASS clean: developer tools, compilers and engine caches' "$ev/clean-mac/results.txt" && tail -n 1 "$ev/clean-mac/results.txt" | grep -x 'RESULT PASS'
)
```

Expected: no line that starts with `FAIL`; the number `11` (three launches each for Room, Forest and Mountains, two for Starter); the line `PASS clean: developer tools, compilers and engine caches`; the line `RESULT PASS`. D9 passes only with all four. With option C of session L2 the line `PASS clean` is absent, and D9 stays open.

## Known differences

- The editor builds the profile on screen. Save profiles first so the command line reads the same values.
- The `make_app` task uses the legacy layout and was outside this comparison.
- The app identifier is `local.<package>` and the property list omits `CFBundleVersion`.
- We did not interrupt a build with a signal.
- The missing input in D3 was an explicit package path. We did not plant a missing file referenced by project data. The [earlier packaging evidence](README.md) covers that failure.
