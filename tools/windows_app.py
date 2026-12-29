#!/usr/bin/env python3
"""Assemble a Windows x64 folder using engine shaders without starting the game."""
import argparse
import json
import re
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check_image(path, dll):
    # Microsoft PE/COFF, DOS stub offset, machine, characteristics and PE32+ magic.
    with path.open("rb") as source:
        header = source.read(64)
        if len(header) != 64 or header[:2] != b"MZ":
            raise SystemExit(f"{path} has no Windows executable header")
        source.seek(struct.unpack_from("<I", header, 60)[0])
        data = source.read(26)
    if (len(data) != 26 or data[:6] != b"PE\0\0\x64\x86" or data[24:26] != b"\x0b\x02"
            or bool(data[23] & 0x20) != dll):
        raise SystemExit(f"{path} must be a Windows x64 {'DLL' if dll else 'executable'}")


def copy_missing(source, destination):
    if not Path(destination).exists():
        return shutil.copy2(source, destination)
    return destination


def sample_assets(project):
    """Preserve the engine paths used by samples that share assets."""
    folder = project.resolve()
    if folder.parent != ROOT / "samples":
        return
    table = ROOT / "tools/sample_assets.tsv"
    for row in table.read_text(encoding="utf-8").splitlines():
        if not row.strip() or row.startswith("#"):
            continue
        fields = row.strip().split("\t")
        if len(fields) != 2:
            raise SystemExit(f"Invalid row in {table}: {row}")
        name, path = fields
        if name != folder.name:
            continue
        if (not path.startswith(("assets/", "samples/")) or "\\" in path
                or any(part in ("", ".", "..") for part in path.split("/"))):
            raise SystemExit(f"Invalid path in {table}: {path}")
        yield ROOT / path


def write_icon(source, destination, work):
    """Use PNG-compressed ICO entries for the small and large window icons."""
    images = []
    for side in (16, 32, 48, 256):
        output = work / f"icon-{side}.png"
        subprocess.run(["/usr/bin/sips", "-s", "format", "png", "-z", str(side),
                        str(side), source, "--out", output], check=True)
        pixels = output.read_bytes()
        if (not pixels.startswith(b"\x89PNG\r\n\x1a\n") or len(pixels) < 24
                or struct.unpack_from(">II", pixels, 16) != (side, side)):
            raise SystemExit(f"Cannot resize {source} to {side} pixels")
        images.append((side, pixels))
    offset = 6 + 16 * len(images)
    with destination.open("wb") as target:
        target.write(struct.pack("<HHH", 0, 1, len(images)))
        for side, pixels in images:
            target.write(struct.pack("<BBBBHHII", side % 256, side % 256, 0, 0,
                                     1, 32, len(pixels), offset))
            offset += len(pixels)
        for _, pixels in images:
            target.write(pixels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, required=True, help="cross-linked .exe")
    parser.add_argument("--app", type=Path, required=True, help="new destination folder")
    parser.add_argument("--compiled-shaders", type=Path,
                        help="reuse the compiled_shaders directory of a matching tools/pack_shaders.sh build")
    parser.add_argument("--work", type=Path, help="existing staging folder next to the destination")
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--assets", type=Path, help="game assets to install as Resources/assets")
    sources.add_argument("--project", type=Path, help="project folder, including assets and optional game data")
    parser.add_argument("--quality", choices=("low", "medium", "high", "highest"))
    parser.add_argument("--icon", type=Path, help="PNG for the Windows game window")
    parser.add_argument("--data", type=Path, action="append", default=[], help="game JSON file to place beside assets, repeat for each")
    parser.add_argument("--runtime", type=Path, help="redistributable x64 VCRUNTIME140.dll")
    args = parser.parse_args()
    destination = args.app.absolute()
    if destination.exists() or destination.is_symlink():
        parser.error(f"{destination} already exists")
    staging = args.work or destination.parent
    if args.work and (not staging.is_dir() or staging.resolve().parent != destination.parent.resolve()):
        parser.error("the staging folder must be an existing sibling of the destination")
    project = args.project if args.project else args.assets.parent
    assets = project / "assets" if args.project else args.assets
    if not project.is_dir() or (args.assets and not assets.is_dir()):
        parser.error("provide a game project or assets directory")
    if any(path.resolve().is_relative_to(assets.resolve()) for path in (staging, destination)):
        parser.error("keep the destination and staging folder outside the assets directory")
    shared = list(sample_assets(project))
    for source in shared:
        if not source.exists():
            parser.error(f"missing sample resource {source}")
        if any(path.resolve().is_relative_to(source.resolve()) for path in (staging, destination)):
            parser.error(f"keep the destination and staging folder outside {source}")
    if args.icon and (not args.icon.is_file() or args.icon.suffix.lower() != ".png"):
        parser.error("choose an existing .png icon")
    extra = []
    if args.project:
        for name in ("levels", "materials", "prefabs"):
            folder = project / name
            if folder.is_dir():
                if any(path.resolve().is_relative_to(folder.resolve()) for path in (staging, destination)):
                    parser.error(f"keep the destination and staging folder outside {folder}")
                extra.append(folder)
    if args.program.suffix.lower() != ".exe":
        parser.error("the program needs an .exe extension")
    data = {}
    for item in args.data:
        if not item.is_file() or item.suffix.lower() != ".json" or item.name.lower() in data:
            parser.error(f"expected distinct game JSON files, check {item}")
        data[item.name.lower()] = item
    if args.project:
        for name in ("level.json", "levels.json", "kinds.json", "numbers.json", "rules.json"):
            if (project / name).is_file():
                data.setdefault(name, project / name)
        for scene in sorted(project.glob("*.level.json")):
            if scene.name.startswith(".") or scene.is_symlink() or not scene.is_file():
                continue
            previous = data.setdefault(scene.name.lower(), scene)
            if previous.name != scene.name:
                parser.error(f"level names differ only by case: {previous.name}, {scene.name}")
    terrain = project / "terrain.json"
    if terrain.is_file():
        data.setdefault("terrain.json", terrain)
    check_image(args.program, False)
    if args.runtime:
        if args.runtime.name.lower() != "vcruntime140.dll":
            parser.error("the runtime must be named VCRUNTIME140.dll")
        check_image(args.runtime, True)

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".windows-", dir=staging) as work:
        if args.compiled_shaders:
            cache = args.compiled_shaders.resolve()
            if cache.name != "compiled_shaders" or not cache.is_dir():
                parser.error("choose compiled_shaders inside a completed engine shader pack")
            subprocess.run([ROOT / "tools/pack_shaders.sh", "--verify", cache], cwd=ROOT, check=True)
            subprocess.run(["python3", "-I", ROOT / "tools/check_shader_slots.py", cache.parent], check=True)
        else:
            pack = Path(work) / "pack"
            subprocess.run([ROOT / "tools/pack_shaders.sh", pack], cwd=ROOT, check=True)
            cache = pack / "compiled_shaders"
        stage = Path(work) / "app"
        resources = stage / "Resources"
        compiled = resources / "compiled_shaders"
        compiled.mkdir(parents=True)
        shutil.copy2(args.program, stage / args.program.name)
        if args.runtime:
            shutil.copy2(args.runtime, stage / "VCRUNTIME140.dll")
        else:
            (stage / "Requirements.txt").write_text(
                "Install the Microsoft Visual C++ x64 Redistributable for VCRUNTIME140.dll before starting the game.\n"
            )
        if assets.is_dir():
            shutil.copytree(assets, resources / "assets")
        else:
            (resources / "assets").mkdir()
        # Even an assets-only sample can refer to ../hello/assets/fonts.
        shutil.copytree(ROOT / "samples/hello/assets/fonts", resources / "assets/fonts",
                        dirs_exist_ok=True, copy_function=copy_missing)
        shutil.copytree(ROOT / "assets/sky", resources / "assets/sky",
                        dirs_exist_ok=True, copy_function=copy_missing)
        for folder in extra:
            shutil.copytree(folder, resources / folder.name)
        for source in shared:
            target = resources / source.relative_to(ROOT)
            if source.is_dir():
                shutil.copytree(source, target, dirs_exist_ok=True, copy_function=copy_missing)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                copy_missing(source, target)
        if args.quality:
            (resources / "quality.txt").write_text(args.quality + "\n", encoding="utf-8")
        if args.icon:
            write_icon(args.icon, resources / "icon.ico", Path(work))
        for item in data.values():
            shutil.copy2(item, resources / item.name)
        if "terrain.json" in data:
            manifest = data["terrain.json"]
            stack = json.loads(manifest.read_bytes()).get("stack")
            if stack is not None:
                blocks = manifest.parent / "landscape"
                target = resources / "landscape"
                target.mkdir(exist_ok=True)
                for key in {stack["base"], *(layer["block"] for layer in stack["edits"])}:
                    if not re.fullmatch("[0-9a-f]{64}", key):
                        parser.error("invalid landscape block name")
                    block = blocks / f"{key}.bin"
                    if blocks.is_symlink() or block.is_symlink() or not block.is_file():
                        parser.error(f"missing or linked landscape block {block}")
                    shutil.copy2(block, target / block.name)
            presets = resources / "assets/terrain"
            presets.mkdir(exist_ok=True)
            for item in (ROOT / "assets/terrain").iterdir():
                if item.is_file() and not (presets / item.name).exists():
                    shutil.copy2(item, presets / item.name)
        shutil.copytree(ROOT / "shaders", resources / "shaders")
        binaries = sorted(cache.glob("*.spv"))
        if not binaries:
            raise SystemExit("No Vulkan entry points in the shader pack")
        for path in binaries:
            shutil.copy2(path, compiled / path.name)
        stage.rename(destination)
    print(f"Packed {args.program.name} with {len(binaries)} SPIR-V files in {destination}")
    if not args.runtime:
        print("This folder requires the Microsoft Visual C++ x64 Redistributable on the Windows PC.")


if __name__ == "__main__":
    main()
