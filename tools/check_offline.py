#!/usr/bin/env python3
"""Compile and inspect a checkout without starting a sample, editor or game server."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
TARGET = "x86_64-pc-windows-msvc"
FROZEN = """
modules/characters modules/physics/character_controller modules/physics/walker modules/physics/vehicles_view
modules/ai/animals modules/rendering/character_renderer shaders/character_renderer.metal
assets/animation assets/bodies assets/clothes assets/props assets/skeletons assets/gestures.json
docs/animation.md tools/built_clips.py samples/animation samples/studio samples/gait
samples/legged_locomotion samples/warping samples/ragdoll samples/animal_behavior
""".split()


def git(*words):
    return subprocess.check_output(["git", *words], text=True).strip()


def entries():
    for group in ("apps", "samples"):
        for package in sorted(Path(group).glob("*/package.blood")):
            name = re.search(r'^\s*entry:\s*"([\w.]+)"', package.read_text(), re.M)
            if not name:
                raise SystemExit(f"Missing entry in {package}")
            yield name[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("since", help="baseline commit for the Blood lint and whitespace checks")
    parser.add_argument("--windows-sdk", type=Path, help="also cross-build the AI sample for Windows")
    native = parser.add_mutually_exclusive_group()
    native.add_argument("--check-only", action="store_true", help="skip native links except the offline data tools")
    native.add_argument("--native-program", action="append", default=[], metavar="ENTRY",
                        help="link only the named native apps or samples after the common checks, repeatable")
    parser.add_argument("--windows-program", action="append", default=[], metavar="ENTRY",
                        help="cross-link another workspace entry with --windows-sdk, repeatable")
    parser.add_argument("--link-jobs", type=int, default=1, metavar="N",
                        help="run at most N native program builds together (default 1)")
    args = parser.parse_args()
    if args.link_jobs < 1:
        parser.error("--link-jobs needs a positive number")
    if args.windows_program and not args.windows_sdk:
        parser.error("--windows-program needs --windows-sdk")
    os.chdir(ROOT)
    blood = os.getenv("BLOOD") or shutil.which("blood") or str(Path.home() / ".blood/bin/blood")
    env = dict(os.environ, BLOOD=blood, PYTHONDONTWRITEBYTECODE="1")
    base = git("rev-parse", "--verify", "--end-of-options", args.since + "^{commit}")
    head = git("rev-parse", "HEAD")
    if git("status", "--porcelain"):
        raise SystemExit("An offline checkpoint needs a clean checkout. Use a separate worktree to check a commit.")
    Path("out").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="offline-", dir="out"))
    print(f"{head} in {folder}", flush=True)
    failed = []
    reporting = Lock()
    report = folder / "results.txt"
    report.write_text(f"baseline {base}\ncheckout {head}\n")

    superseded = []

    def run(name, *words, extra=None, parallel_link=False):
        log = folder / (name + ".log")
        with log.open("w") as output:
            try:
                result = subprocess.run(words, env={**env, **(extra or {})}, stdout=output, stderr=subprocess.STDOUT)
                ok = result.returncode == 0
            except OSError as problem:
                print(problem, file=output)
                ok = False
        with reporting:
            # Blood can supersede one build when two entries use the same
            # compiler input. Preserve its log and retry only that diagnostic,
            # once the parallel links have all finished.
            status = "pass" if ok else "FAIL"
            if not ok and parallel_link and re.fullmatch(
                r"error: source was superseded by a newer owner \(pid [0-9]+, build\)",
                log.read_text(errors="replace").strip(),
            ):
                log = log.rename(folder / (name + ".superseded.log"))
                superseded.append(name)
                status = "retry"
            elif not ok:
                failed.append(name)
            line = f"{status} {name}  {log}"
            with report.open("a") as output:
                print(line, file=output)
            print(line, flush=True)
        return ok

    programs = list(entries())
    for entry in args.windows_program + args.native_program:
        if entry not in programs:
            parser.error(f"Unknown workspace program {entry}")
    changed = git("diff", "--name-only", "--diff-filter=ACMR", base, "--", "*.blood").splitlines()
    files = [x for x in changed if Path(x).name not in ("workspace.blood", "package.blood")]
    run("whitespace", "git", "diff", "--check", base)
    run("frozen", "git", "diff", "--exit-code", "--name-status", base, "--", *FROZEN)
    run("package", blood, "check", ".")
    run("programs", blood, "check", *programs, "mac_app.main", "profile_solver.main", "profile_recording.main")
    if files:
        run("lint", blood, "lint", *files)
    run("modules", "tools/modules.py")
    run("vulkan", "python3", "-I", "tools/vulkan_layouts.py")
    run("shaders", "tools/pack_shaders.sh", folder / "shaders")

    # These tools read data. They use binaries built here, so a failed build cannot
    # silently fall back to an older validator from the developer's cache.
    if run("check_scenes.main", blood, "build", "check_scenes.main", "--release", "-o", folder / "scenes"):
        run("scenes", folder / "scenes", "samples")
    if run("inspect_levels.main", blood, "build", "inspect_levels.main", "--release", "-o", folder / "levels"):
        run("level-saves", folder / "levels", "templates/new_game/level.json", "samples/flooded_ruin/level.json",
            "samples/hills/cells/near.json", "samples/hills/cells/middle.json", "samples/hills/cells/far.json")
    if run("inspect_models.main", blood, "build", "inspect_models.main", "--release", "-o", folder / "models"):
        run("room-assets", folder / "models", "samples/room/assets/models", "--scene", "samples/room/assets/room.tscn")
        assets = {
            "hello": ("barrel",),
            "forest": ("dead_tree_trunk", "boulder_01"),
            "mountains": ("namaqualand_boulder_02", "rock_face_01"),
            "outpost": ("wooden_crate_01_2k", "barrel_03_2k"),
        }
        for sample, names in assets.items():
            run(f"{sample}-assets", folder / "models", f"samples/{sample}/assets/models", *names)
    if run("bake_fracture.main", blood, "build", "bake_fracture.main", "--release", "-o", folder / "fracture"):
        if run("wall-import", folder / "fracture", "samples/crates/wall.source.json", folder / "wall.json"):
            run("wall-asset", "cmp", "samples/crates/assets/wall.json", folder / "wall.json")
    run("recordings", "python3", "-I", "tools/recorded_sounds.py", "--inspect")
    if args.windows_sdk:
        sdk = args.windows_sdk.resolve()
        libs = [sdk / lib / "x86_64" for lib in ("crt/lib", "sdk/lib/ucrt", "sdk/lib/um")]
        # The editor UI also compiles native Windows sources. Blood and
        # the host Clang driver use different delimiters for include paths.
        include = [sdk / "crt/include", *(sdk / "sdk/include" / part for part in ("ucrt", "shared", "um", "winrt"))]
        windows_env = {"LIB": ";".join(map(str, libs)),
                       "INCLUDE": ";".join(map(str, include)),
                       "C_INCLUDE_PATH": os.pathsep.join(map(str, include))}
        for entry in dict.fromkeys(["ai_planning.main", *args.windows_program]):
            name = entry.removesuffix(".main")
            tag = "ai" if entry == "ai_planning.main" else name
            run(f"windows-{tag}", blood, "build", entry, "--target", TARGET, "-o", folder / f"{name}.exe",
                extra=windows_env)
    if not args.check_only:
        def link(entry, parallel_link=True):
            return run(entry, blood, "build", entry, "-o", folder / entry,
                       parallel_link=parallel_link and args.link_jobs > 1)

        selected = dict.fromkeys(args.native_program or programs)
        native_entries = [entry for entry in selected if entry != "check_scenes.main"]
        with ThreadPoolExecutor(max_workers=min(args.link_jobs, os.cpu_count() or 1)) as pool:
            list(pool.map(link, native_entries))
        for entry in sorted(superseded):
            link(entry, parallel_link=False)
    if git("rev-parse", "HEAD") != head or git("status", "--porcelain"):
        failed.append("checkout changed during compilation")
    if failed:
        raise SystemExit("Failed checks in " + str(folder) + "  " + ", ".join(failed))
    # Consumers must distinguish a successful batch from a partial results
    # log left by an interruption or a change during the last link.
    (folder / "complete.txt").write_text(head + "\n")
    print(f"Passed all selected checks in {folder}")


if __name__ == "__main__":
    main()
