"""Prepare an editor import in a fresh staging folder. Only the editor publishes files."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
from model_import import options, read_import


MODELS = {".blend", ".fbx", ".glb", ".gltf"}


def export_blender(source, glb):
    script = Path(__file__).resolve().with_name("blender_export.py")
    if python := os.environ.get("HEMOGLOBINE_BLENDER_PYTHON"):
        command = [python, "-I", script]
    else:
        blender = os.environ.get("BLENDER") or shutil.which("blender")
        if not blender:
            blender = "/Applications/Blender.app/Contents/MacOS/Blender"
            if not Path(blender).is_file():
                raise ValueError("Install Blender or set BLENDER to its executable")
        command = [blender, "--background", "--factory-startup", "--disable-autoexec",
                   "--python-exit-code", "1", "--python", script, "--"]
    subprocess.run([*command, source, glb], check=True)


def local_path(uri, root):
    address = urlsplit(uri)
    if address.scheme or address.netloc or address.query or address.fragment:
        raise ValueError("Use local files for glTF buffers and images")
    source = (root / unquote(address.path)).resolve(strict=True)
    if not source.is_relative_to(root) or not source.is_file():
        raise ValueError("glTF sidecars must be files beside or below the model")
    return source


def payload(uri, root):
    """Resolve embedded data or a sidecar confined to the selected glTF's own folder."""
    if uri.startswith("data:"):
        header, value = uri.split(",", 1)
        if not header.endswith(";base64"):
            raise ValueError("Expected base64 data in glTF URI")
        return base64.b64decode(value, validate=True)
    return local_path(uri, root).read_bytes()


def pack_gltf(source, dest):
    """Combine buffers and images into the GLB 2.0 layout used by tools/levels.py."""
    doc = json.loads(source.read_text(encoding="utf-8-sig"))
    if doc["asset"]["version"] != "2.0":
        raise ValueError("Expected glTF 2.0")
    binary = bytearray()

    # The glTF 2.0 specification, GLB file format, requires four-byte alignment.
    def append(data):
        binary.extend(bytes(-len(binary) % 4))
        start = len(binary)
        binary.extend(data)
        return start

    starts = []
    for buffer in doc["buffers"]:
        data = payload(buffer["uri"], source.parent)
        if buffer["byteLength"] != len(data):
            raise ValueError("Buffer length does not match the glTF")
        starts.append(append(data))
    for view in doc["bufferViews"]:
        number = view["buffer"]
        offset = view.get("byteOffset", 0)
        if number < 0 or offset < 0 or offset + view["byteLength"] > doc["buffers"][number]["byteLength"]:
            raise ValueError("Invalid glTF buffer view")
        view.update(buffer=0, byteOffset=starts[number] + offset)
    for image in doc.get("images", []):
        if "uri" not in image:
            continue
        data = payload(image.pop("uri"), source.parent)
        image["bufferView"] = len(doc["bufferViews"])
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            image["mimeType"] = "image/png"
        elif data.startswith(b"\xff\xd8\xff"):
            image["mimeType"] = "image/jpeg"
        else:
            raise ValueError("Use PNG or JPEG textures")
        doc["bufferViews"].append(dict(buffer=0, byteOffset=append(data), byteLength=len(data)))
    doc["buffers"] = [{"byteLength": len(binary)}]
    binary.extend(bytes(-len(binary) % 4))
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with dest.open("xb") as out:
        out.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(binary)))
        out.write(struct.pack("<I4s", len(text), b"JSON"))
        out.write(text)
        out.write(struct.pack("<I4s", len(binary), b"BIN\0"))
        out.write(binary)


def fingerprint(source, project, settings, subdivision):
    def name(path):
        return str(path.relative_to(project)) if path.is_relative_to(project) else str(path)

    digest = hashlib.sha256(json.dumps(settings, sort_keys=True).encode())
    files = [source]
    if source.suffix.lower() == ".gltf":
        doc = json.loads(source.read_text(encoding="utf-8-sig"))
        for row in doc["buffers"] + doc.get("images", []):
            uri = row.get("uri")
            if uri and not uri.startswith("data:"):
                files.append(local_path(uri, source.parent))
    for path in files:
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    if subdivision:
        digest.update(hashlib.sha256(subdivision).digest())
    return dict(source=name(source), dependencies=[name(p) for p in files[1:]],
                **settings, fingerprint=digest.hexdigest())


def prepare_model(source, stage, project, smoothing, overrides, automatic):
    inputs = stage / "models"
    glb = inputs / (source.stem + ".glb")
    model = project / "models" / glb.name
    recipe = read_import(model)
    if not recipe and not automatic:
        recipe = read_import(source)
    if overrides:
        scale, axis, pixels, detail = overrides
        recipe.update(scale=float(scale), up_axis=axis, max_texture_size=int(pixels), detail=detail)
    settings = options(recipe)
    # Smoothing and the settings panel use the original link, even when the
    # person selected the packed project GLB.
    if smoothing or overrides or automatic:
        if recipe.get("source"):
            linked = (project / recipe["source"]).resolve(strict=True)
            if linked.stem != source.stem or linked.suffix.lower() not in MODELS:
                raise ValueError(f"Invalid source for {model.name}")
            source = linked
        elif automatic:
            raise ValueError(f"Missing source for {model.name}")
    beside = model.with_suffix(".subdivision.json")
    if smoothing:
        levels, angle, crease = map(float, smoothing)
        subdivision = (json.dumps(dict(levels=levels, crease_angle=angle, crease=crease), indent=2) + "\n").encode()
    else:
        if not beside.exists() and not automatic:
            beside = source.with_suffix(".subdivision.json")
        subdivision = beside.read_bytes() if beside.is_file() else None
    current = fingerprint(source, project, settings, subdivision)
    body = Path("assets/models") / (source.stem + ".body")
    character = body.with_suffix(".character")
    # The fingerprint describes inputs. Keep track of outputs separately so
    # a missing skin is rebuilt and a broken export cannot silently drop it.
    had_skin = recipe.pop("character", False)
    if (automatic and recipe == current and model.is_file() and (project / body).is_file()
            and (not had_skin or (project / character).is_file())):
        return
    inputs.mkdir()
    if source.suffix.lower() in (".blend", ".fbx"):
        export_blender(source, glb)
    elif source.suffix.lower() == ".gltf":
        pack_gltf(source, glb)
    else:
        shutil.copyfile(source, glb)
    if subdivision is not None:
        glb.with_suffix(".subdivision.json").write_bytes(subdivision)
    glb.with_suffix(".import.json").write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
    command = Path(__file__).resolve().with_name("models.sh")
    subprocess.run(["bash", command, inputs, stage / "assets/models", source.stem], check=True)
    if (stage / character).is_file():
        glb.with_suffix(".import.json").write_text(json.dumps(dict(current, character=True), indent=2) + "\n", encoding="utf-8")
    elif had_skin or (project / character).exists():
        raise ValueError("This linked character lost its skin. Restore the rig or use a new model name.")
    if current != fingerprint(source, project, settings, subdivision):
        raise ValueError(f"{source.name} changed during import. Retry with the latest save.")


def prepare(source, stage, smoothing=None, project=None, overrides=None, automatic=False):
    project = (project or stage).resolve()
    source = source.resolve(strict=not automatic)
    ext = source.suffix.lower()
    if source.name.startswith(".") or ext not in MODELS | {".png", ".ogg", ".wav"}:
        raise ValueError("Choose a Blender, FBX, GLB, glTF, PNG, WAV or Ogg file")
    stage.mkdir(parents=True, exist_ok=False)
    # Only a successful conversion transfers this new folder to the editor.
    # Keep mkdir outside the guard so a pre-existing path is never removed.
    try:
        if ext in MODELS:
            prepare_model(source, stage, project, smoothing, overrides, automatic)
        else:
            with source.open("rb") as file:
                header = file.read(12)
            valid = {".png": header.startswith(b"\x89PNG\r\n\x1a\n"),
                     ".wav": header.startswith(b"RIFF") and header[8:] == b"WAVE",
                     ".ogg": header.startswith(b"OggS")}
            if not valid[ext]:
                raise ValueError(f"Unrecognized {ext} file")
            folder = stage / ("assets/textures" if ext == ".png" else "assets/sounds")
            folder.mkdir(parents=True)
            shutil.copyfile(source, folder / (source.stem + ext))
        for path in sorted(stage.rglob("*")):
            if path.is_file():
                print("Prepared", path.relative_to(stage))
    except BaseException:
        shutil.rmtree(stage)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("stage", type=Path)
    parser.add_argument("smoothing", nargs="*")
    parser.add_argument("--project", type=Path)
    parser.add_argument("--options", nargs=4, metavar=("SCALE", "UP", "PIXELS", "DETAIL"))
    parser.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    try:
        prepare(args.source, args.stage, args.smoothing, args.project, args.options, args.auto)
    except (OSError, ValueError, OverflowError, TypeError, IndexError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Import failed for {args.source.name}: {error}")
