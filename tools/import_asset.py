"""Prepare an editor import in a fresh staging folder. Only the editor publishes files."""
import base64
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from urllib.parse import unquote, urlsplit


def payload(uri, root):
    """Resolve embedded data or a sidecar confined to the selected glTF's own folder."""
    if uri.startswith("data:"):
        header, value = uri.split(",", 1)
        if not header.endswith(";base64"):
            raise ValueError("Expected base64 data in glTF URI")
        return base64.b64decode(value, validate=True)
    address = urlsplit(uri)
    if address.scheme or address.netloc or address.query or address.fragment:
        raise ValueError("Use local files for glTF buffers and images")
    source = (root / unquote(address.path)).resolve(strict=True)
    if not source.is_relative_to(root) or not source.is_file():
        raise ValueError("glTF sidecars must be files beside or below the model")
    return source.read_bytes()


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


def prepare(source, stage, smoothing=None):
    source = source.resolve(strict=True)
    ext = source.suffix.lower()
    if not source.is_file() or source.name.startswith(".") or ext not in {".glb", ".gltf", ".png", ".ogg", ".wav"}:
        raise ValueError("Choose a GLB, glTF, PNG, WAV or Ogg file")
    stage.mkdir(parents=True, exist_ok=False)
    if ext in {".glb", ".gltf"}:
        inputs = stage / "models"
        inputs.mkdir()
        glb = inputs / (source.stem + ".glb")
        if ext == ".gltf":
            pack_gltf(source, glb)
        else:
            shutil.copyfile(source, glb)
        settings = inputs / (source.stem + ".subdivision.json")
        beside = source.with_suffix(".subdivision.json")
        if smoothing:
            levels, angle, crease = map(float, smoothing)
            settings.write_text(json.dumps({"levels": levels, "crease_angle": angle, "crease": crease}, indent=2) + "\n", encoding="utf-8")
        elif beside.is_file():
            shutil.copyfile(beside, settings)
        command = Path(__file__).resolve().with_name("models.sh")
        subprocess.run(["bash", command, inputs, stage / "assets/models", source.stem], check=True)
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


if __name__ == "__main__":
    try:
        prepare(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:6])
    except (OSError, ValueError, IndexError, KeyError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Import failed: {error}")
