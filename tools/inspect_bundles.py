#!/usr/bin/env python3
"""Check packaged sample builds against the same sources and shader pack. No launches."""
import argparse
import filecmp
from pathlib import Path
import plistlib
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def files(path):
    if path.is_file():
        return [path]
    if not path.is_dir():
        raise SystemExit(f"Missing input {path}")
    return sorted(item for item in path.rglob("*") if item.is_file())


def expect(source, dest):
    if not dest.is_file() or not filecmp.cmp(source, dest, shallow=False):
        raise SystemExit(f"Missing or changed {dest} (source {source})")


def check_resources(project, shaders, resources, quality, mac):
    # As in both packers, project files take precedence over shared files.
    required = {}
    for name in ("assets", "levels", "materials", "prefabs", "level.json", "kinds.json",
                 "numbers.json", "rules.json", "terrain.json"):
        if (project / name).exists():
            for item in files(project / name):
                required[item.relative_to(project)] = item
    for item in files(ROOT / "samples/hello/assets/fonts"):
        required.setdefault(item.relative_to(ROOT / "samples/hello"), item)
    for row in (ROOT / "tools/sample_assets.tsv").read_text().splitlines():
        if row.startswith(project.name + "\t"):
            for item in files(ROOT / row.split("\t")[1]):
                required.setdefault(item.relative_to(ROOT), item)
    if (project / "terrain.json").exists():
        for item in files(ROOT / "assets/terrain"):
            required.setdefault(item.relative_to(ROOT), item)
    for item in files(ROOT / "shaders"):
        required[item.relative_to(ROOT)] = item
    for relative, source in required.items():
        expect(source, resources / relative)
    if (resources / "quality.txt").read_text().strip() != quality:
        raise SystemExit(f"Expected {quality} in {resources}")
    suffixes = {".spv", ".metal", ".metallib"} if mac else {".spv"}
    packed = [f for f in files(shaders) if f.suffix in suffixes]
    if {f.suffix for f in packed} != suffixes:
        raise SystemExit(f"Missing compiled shaders in {shaders}")
    installed = resources / "compiled_shaders"
    if {p.relative_to(shaders) for p in packed} != {p.relative_to(installed) for p in files(installed)}:
        raise SystemExit(f"Compiled shader inventory differs in {installed}")
    for item in packed:
        expect(item, installed / item.relative_to(shaders))
    print(f"{resources}: {len(required)} source files, {len(packed)} compiled files, {quality}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", help="directory name under samples, for example outpost")
    parser.add_argument("shaders", type=Path, help="compiled_shaders from the same offline build")
    parser.add_argument("--mac", type=Path, help="macOS .app")
    parser.add_argument("--windows", type=Path, help="Windows package directory")
    parser.add_argument("--quality", choices=("low", "medium", "high", "highest"), default="high")
    args = parser.parse_args()
    project = (ROOT / "samples" / args.sample).resolve()
    if project.parent != ROOT / "samples" or not (project / "package.blood").is_file():
        parser.error("choose an engine sample")
    if not (args.mac or args.windows):
        parser.error("pass --mac, --windows or both")
    if args.mac:
        contents = args.mac.resolve() / "Contents"
        with (contents / "Info.plist").open("rb") as source:
            info = plistlib.load(source)
        program = contents / "MacOS" / info["CFBundleExecutable"]
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(contents.parent)], check=True)
        subprocess.run(["lipo", "-verify_arch", "arm64", str(program)], check=True)
        commands = subprocess.check_output(["otool", "-arch", "arm64", "-l", str(program)], text=True)
        target = re.search(r"^\s*minos\s+([0-9.]+)$", commands, re.MULTILINE)
        declared = info.get("LSMinimumSystemVersion", "")
        if not target or not declared:
            raise SystemExit(f"Missing macOS deployment target in {contents}")

        def version(value):
            return (tuple(map(int, value.split("."))) + (0, 0))[:3]

        if version(declared) < version(target[1]):
            raise SystemExit(f"App declares macOS {declared} but {program.name} needs {target[1]}")
        print(f"{program.name} requires macOS {target[1]}, bundle declares {declared}")
        check_resources(project, args.shaders, contents / "Resources", args.quality, True)
    if args.windows:
        programs = list(args.windows.glob("*.exe"))
        if len(programs) != 1:
            raise SystemExit("Expected one Windows executable")
        description = subprocess.check_output(["file", "-b", str(programs[0])], text=True)
        if "PE32+" not in description or "x86-64" not in description:
            raise SystemExit(f"Unexpected executable type {description}")
        check_resources(project, args.shaders, args.windows / "Resources", args.quality, False)


if __name__ == "__main__":
    main()
