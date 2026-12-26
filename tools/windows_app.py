#!/usr/bin/env python3
"""Assemble a Windows x64 folder using engine shaders without starting the game."""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, required=True, help="cross-linked .exe")
    parser.add_argument("--app", type=Path, required=True, help="new destination folder")
    parser.add_argument("--assets", type=Path, required=True, help="game assets to install as Resources/assets")
    parser.add_argument("--data", type=Path, action="append", default=[], help="game JSON file to place beside assets, repeat for each")
    parser.add_argument("--runtime", type=Path, help="redistributable x64 VCRUNTIME140.dll")
    args = parser.parse_args()
    destination = args.app.absolute()
    if destination.exists() or destination.is_symlink():
        parser.error(f"{destination} already exists")
    if not args.assets.is_dir() or destination.resolve().is_relative_to(args.assets.resolve()):
        parser.error("provide an assets directory outside the destination and keep the destination outside it")
    if args.program.suffix.lower() != ".exe":
        parser.error("the program needs an .exe extension")
    data = {}
    for item in args.data:
        if not item.is_file() or item.suffix.lower() != ".json" or item.name.lower() in data:
            parser.error(f"expected distinct game JSON files, check {item}")
        data[item.name.lower()] = item
    terrain = args.assets.parent / "terrain.json"
    if terrain.is_file():
        data.setdefault("terrain.json", terrain)
    check_image(args.program, False)
    if args.runtime:
        if args.runtime.name.lower() != "vcruntime140.dll":
            parser.error("the runtime must be named VCRUNTIME140.dll")
        check_image(args.runtime, True)

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".windows-", dir=destination.parent) as work:
        pack = Path(work) / "pack"
        subprocess.run([ROOT / "tools/pack_shaders.sh", pack], cwd=ROOT, check=True)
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
        shutil.copytree(args.assets, resources / "assets")
        for item in data.values():
            shutil.copy2(item, resources / item.name)
        if "terrain.json" in data:
            presets = resources / "assets/terrain"
            presets.mkdir(exist_ok=True)
            for item in (ROOT / "assets/terrain").iterdir():
                if item.is_file() and not (presets / item.name).exists():
                    shutil.copy2(item, presets / item.name)
        shutil.copytree(ROOT / "shaders", resources / "shaders")
        binaries = sorted((pack / "compiled_shaders").glob("*.spv"))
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
