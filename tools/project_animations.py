"""Use the engine's animation tools on one project's assets. Never build a library implicitly."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

import built_clips as clips


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Game folder with assets/animation")
    parser.add_argument("action", choices=["check", "list", "stamp", "build", "gate", "measure"])
    parser.add_argument("name", nargs="?", help="One clip name for stamp, build, gate or measure")
    parser.add_argument("--out", type=Path, help="New output folder for build, gate or measure")
    parser.add_argument("--studio", type=Path, default=clips.ROOT / "samples/studio/out/studio")
    parser.add_argument("--tool", type=Path, default=clips.ROOT / "out/tools/correct_clips")
    parser.add_argument("--runner", type=Path)
    parser.add_argument("--jobs", type=int, default=2)  # Same two jobs as the compendium production checks.
    args = parser.parse_intermixed_args()
    project = args.project.resolve()
    animation = project / "assets/animation"
    if not animation.is_dir():
        parser.error(f"missing {animation}")
    if args.action in ("check", "list"):
        if args.name:
            parser.error("check and list read the project library without building clips")
    elif args.action == "measure":
        if not args.name or args.name.startswith("-"):
            parser.error("give one clip name or .clip path")
    elif not args.name or args.name.startswith(("-", ".")) or "/" in args.name or "\\" in args.name:
        parser.error("give one clip name")
    if args.action in ("build", "gate", "measure") and (not args.out or args.out.exists()):
        parser.error("--out must name a new folder")
    if args.jobs < 1:
        parser.error("--jobs must be positive")

    # The existing file readers share this base. Set it before importing the correction defaults.
    clips.ASSETS = project / "assets"
    import compendium_corrections as corrections

    args.corrections = clips.ASSETS / "clip_corrections"
    if args.action == "check":
        # built_clips prints paths relative to the owner of the assets.
        clips.ROOT = project
        faults = clips.faults() + corrections.faults()
        for fault in faults:
            print(fault, file=sys.stderr)
        if not faults:
            print("ok: project clips and corrections")
        return int(bool(faults))
    if args.action == "list":
        return corrections.listing(args.corrections)
    if args.action == "stamp":
        return corrections.stamp(args.name, args.corrections)

    # Studio resolves its data at STUDIO/../../assets. Both levels already exist in a project.
    os.environ["STUDIO"] = str(animation)
    args.names = [args.name]
    if args.action == "gate":
        return corrections.gate(args)
    if args.action == "build":
        prefix = [str(args.runner.resolve())] if args.runner else []
        result = subprocess.run([*prefix, str(args.studio.resolve()), "build", args.name, "--out", str(args.out.resolve())],
                                cwd=clips.ROOT / "samples/studio")
        if result.returncode:
            return result.returncode
        if (args.corrections / (args.name + ".json")).is_file():
            return subprocess.run([str(args.tool.resolve()), "apply", str(args.out.resolve()), args.name, "--assets",
                                   str(clips.ASSETS), "--dry"]).returncode
        return 0

    import compendium
    compendium.ANIMATION = animation
    sys.argv = [sys.argv[0], "--studio", str(args.studio.resolve()), "--production", "--skin",
                "--jobs", str(args.jobs), "--out", str(args.out.resolve())]
    if args.runner:
        sys.argv.extend(["--runner", str(args.runner.resolve())])
    sys.argv.append(args.name)
    return compendium.main()


if __name__ == "__main__":
    sys.exit(main())
