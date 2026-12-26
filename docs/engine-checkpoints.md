# Engine checkpoints

Run `tools/check_offline.py dd4ca6c3 --windows-sdk "$HOME/.local/share/hemoglobine/windows-sdk"` on a clean checkout on the Mac. Keep `lld-link` on the path. The report in `out/offline-*/results.txt` identifies both commits and the separate logs. Add `--check-only` to skip native links for apps and samples other than the asset and shader tools. A full run builds each program in turn.

## First checkpoint

Commit `e1e8851c` passed 48 steps with Blood 0.0.22. The full run linked 32 samples and four apps on macOS, including the scene checker. Both levels checked by that tool had zero reported faults. The room reader decoded 26 models and seven textures. The Windows cross-build linked `ai_planning.main`.

The shader packer compiled 19 Metal libraries and validated 88 Slang entries for both targets. The two sets of Vulkan headers agreed at 1,006 and 1,011 checks. The module table had 163 entries. The earlier run at `feaca843` exposed a Windows callback in macOS builds, a recursive generic prefab type that could not link and two unreported cache failures. Those problems were corrected before the full rerun.

## Second wave in progress

Commit `618b2371` passed all 13 steps of the shorter run. Its tree is the same as the integration at `90ccdaf5`. This includes type checks for every app and sample, the module table with 164 entries, both asset readers, the Windows AI link, 23 Metal libraries and 123 dual-target shader entries. The full set of native links above applies to the first checkpoint.

## Limits of these results

The checks do not start games, open the editor, measure frame speed or exercise Windows hardware. They give no comparison of rendered frames, input or sound. The Metal compiler reports unused atomic return values in generated histogram code. Seven existing animal clip sets lack source records and are skipped by the module tool. The checks include a separate comparison of the protected paths. No unit tests run.
