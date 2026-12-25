#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Draws the two pictures of the room and makes models/crate.glb, a crate with a texture: samples/room/tools/make_pictures.py

Everything here comes from numbers, so nobody else has rights in it. After it, tools/models.sh makes crate.body.
"""
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOM = Path(__file__).resolve().parent.parent
SIZE = 512
PLANKS = 5
HALF = np.array([0.32, 0.26, 0.26])
BEVEL = 0.012
ROUND_STEPS = 6


def smooth_noise(random, height, width, rows, columns):
    small = Image.fromarray((random.random((rows, columns)) * 255).astype("u1"))
    return np.asarray(small.resize((width, height), Image.BICUBIC), float) / 255


def crate_texture():
    """One side of the crate: five planks, a frame of boards around them, and nails."""
    random = np.random.default_rng(7)
    across = np.arange(SIZE)[:, None] * np.ones(SIZE)
    grain = 0.55 * smooth_noise(random, SIZE, SIZE, 128, 5) + 0.45 * smooth_noise(random, SIZE, SIZE, 256, 9)
    plank = np.floor(across / SIZE * PLANKS).astype(int)
    shade = random.uniform(0.82, 1.08, PLANKS)[plank] * (0.72 + 0.5 * grain)
    gap = np.abs((across / SIZE * PLANKS) % 1 - 0.5)
    shade *= np.where(gap > 0.485, 0.35, 1.0)
    wood = np.array([196, 146, 92]) * shade[..., None]
    board = int(SIZE * 0.13)
    x, y = np.meshgrid(np.arange(SIZE), np.arange(SIZE))
    edge_x, edge_y = np.minimum(x, SIZE - 1 - x), np.minimum(y, SIZE - 1 - y)
    upright = edge_x < board
    level = (edge_y < board) & ~upright
    frame = np.where(upright, 0.70 + 0.5 * grain.T, 0.70 + 0.5 * grain)
    wood = np.where((upright | level)[..., None], np.array([158, 108, 62]) * frame[..., None], wood)
    seam = (upright & (edge_x > board - 5)) | (level & (edge_y > board - 5)) | ((edge_y < board) & (np.abs(edge_x - board) < 2))
    wood[seam] *= 0.45
    picture = Image.fromarray(wood.clip(0, 255).astype("u1"))
    draw = ImageDraw.Draw(picture)
    for a in (board // 2, SIZE - board // 2):
        for b in (board // 2, SIZE // 2, SIZE - board // 2):
            draw.ellipse((a - 6, b - 6, a + 6, b + 6), fill=(70, 66, 64))
            draw.ellipse((a - 4, b - 5, a + 1, b), fill=(150, 146, 140))
    return picture


def poster():
    """A sun over the sea on old paper. Its corners are torn, so a part of the picture is transparent."""
    random = np.random.default_rng(11)
    width, height = 512, 704
    picture = Image.new("RGB", (width * 2, height * 2), (236, 222, 190))
    draw = ImageDraw.Draw(picture)
    draw.rectangle((64, 64, width * 2 - 64, height * 2 - 64), fill=(222, 122, 66))
    for step in range(5):
        radius = 360 - 52 * step
        draw.ellipse((width - radius, 620 - radius, width + radius, 620 + radius), fill=(222 + 6 * step, 122 + 24 * step, 66 + 20 * step))
    for step in range(7):
        top = 800 + 72 * step
        wave = [(64 + i * 8, top + 20 * np.sin(i * 0.16 + step * 1.3)) for i in range((width * 2 - 128) // 8 + 1)]
        draw.polygon([*wave, (width * 2 - 64, height * 2 - 64), (64, height * 2 - 64)], fill=(30 + 4 * step, 104 - 9 * step, 124 - 8 * step))
    draw.polygon([(430, 850), (640, 850), (604, 906), (466, 906)], fill=(70, 38, 30))
    draw.polygon([(528, 520), (528, 836), (664, 836)], fill=(244, 236, 214))
    draw.polygon([(514, 566), (514, 836), (424, 836)], fill=(232, 220, 192))
    picture = np.asarray(picture.resize((width, height), Image.LANCZOS), float) * (0.92 + 0.12 * smooth_noise(random, height, width, 90, 66))[..., None]
    mask = Image.new("L", (width, height), 0)
    ragged = random.uniform(0, 5, 400)
    outline = [(i * 8, ragged[i]) for i in range(5, 65)] + [(width - 1 - ragged[70 + i], i * 8) for i in range(4, 83)]
    outline += [(width - 1 - i * 8, height - 1 - ragged[160 + i]) for i in range(1, 58)] + [(ragged[230 + i], height - 1 - i * 8) for i in range(7, 87)]
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    return Image.fromarray(np.dstack([picture.clip(0, 255), np.asarray(mask.filter(ImageFilter.GaussianBlur(0.7)))]).astype("u1"), "RGBA")


def crate():
    """The six sides, and round edges and corners between them. Each side shows the whole picture."""
    places, normals, coordinates, triangles = [], [], [], []
    for axis in range(3):
        for sign in (-1, 1):
            normal = np.eye(3)[axis] * sign
            up = np.eye(3)[1] if axis != 1 else np.eye(3)[2] * -sign
            right = np.cross(up, normal)
            lines = np.concatenate([-1 + BEVEL_LINES, 1 - BEVEL_LINES[::-1]])
            first = len(places)
            for b in lines:
                for a in lines:
                    cube = normal + right * a + up * b
                    inner = np.clip(cube * HALF, -(HALF - BEVEL), HALF - BEVEL)
                    out = cube * HALF - inner
                    way = out / np.linalg.norm(out)
                    places.append(inner + way * BEVEL)
                    normals.append(way)
                    coordinates.append((0.5 + 0.5 * a, 0.5 - 0.5 * b))
            count = len(lines)
            for row in range(count - 1):
                for column in range(count - 1):
                    corner = first + row * count + column
                    triangles += [corner, corner + 1, corner + count + 1, corner, corner + count + 1, corner + count]
    places = np.array(places, "<f4") + np.array([0, HALF[1], 0], "<f4")
    return places, np.array(normals, "<f4"), np.array(coordinates, "<f4"), np.array(triangles, "<u4")


BEVEL_LINES = np.linspace(0, 1, ROUND_STEPS) ** 1.5 * BEVEL / HALF.min()


def write_glb(path, name, mesh, picture):
    file = io.BytesIO()
    picture.save(file, "PNG", optimize=True)
    body, views = b"", []
    for data in [*(part.tobytes() for part in mesh), file.getvalue()]:
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(data)})
        body += data + bytes(-len(data) % 4)
    places, normals, coordinates, triangles = mesh
    scene = {
        "asset": {"version": "2.0", "generator": "samples/room/tools/make_pictures.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": "wood", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 0.7}}],
        "textures": [{"source": 0}], "images": [{"name": "crate_wood", "mimeType": "image/png", "bufferView": 4}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(places), "type": "VEC3", "min": places.min(0).tolist(), "max": places.max(0).tolist()},
            {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(coordinates), "type": "VEC2"},
            {"bufferView": 3, "componentType": 5125, "count": len(triangles), "type": "SCALAR"},
        ],
        "bufferViews": views, "buffers": [{"byteLength": len(body)}],
    }
    text = json.dumps(scene, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(body), b"BIN\0") + body)


write_glb(ROOM / "models/crate.glb", "crate", crate(), crate_texture())
(ROOM / "assets/pictures").mkdir(exist_ok=True)
poster().save(ROOM / "assets/pictures/poster.png", optimize=True)
