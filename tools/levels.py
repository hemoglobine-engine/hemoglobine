# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "meshoptimizer", "shapely"]
# ///
"""Makes one model, NAME.body, from a GLB of Forma, of Blender or of a model pack. tools/models.sh runs it.

It reads the triangles with their places, normals and texture coordinates, and of each material the base colour with its texture,
the roughness as shine and the emissive factor as glow. It names what it leaves out. The textures go into textures/ beside the model.
A model has levels of detail. A level misses at most half a pixel at the distance where the engine begins to draw it, so no
change of level shows. Two colours in one plane would flicker, so such a model is an error. Each point has a colour, and either a shine or a glow. The points of each named part of the scene have
its number, so that a rig can move the parts apart. Only a model with a texture has texture coordinates. modules/rendering/models/model.blood reads the file.
"""
import base64
import ctypes
import hashlib
import json
import re
import struct
import sys
import zlib
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from meshoptimizer._loader import lib
from shapely import STRtree
from shapely.geometry import Polygon

SHADER_DATA = Path(__file__).resolve().parent.parent / "modules/rendering/model_renderer/shader_data.blood"
DETAIL_PIXELS = float(re.search(r"DETAIL_PIXELS: f32 = ([\d.]+)", SHADER_DATA.read_text())[1])
MISS_PX = 0.5
SHARP = np.cos(np.radians(35))
FIRST, MOST_LEVELS, SAVES = 0.02, 12, 0.12
SAME_PLANE, SAME_AREA = 0.0003, 1e-5
FLOATS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
EXTENSIONS = {"KHR_texture_transform", "KHR_materials_emissive_strength"}
SMALLEST_UV_AREA, STRONGEST_UV = 1e-6, 100.0
# The Python package does not declare the types of this function.
UINTS, FLOAT32S, SIZE = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_float), ctypes.c_size_t
lib.meshopt_simplifyWithAttributes.argtypes = [UINTS, UINTS, SIZE, FLOAT32S, SIZE, SIZE, FLOAT32S, SIZE, FLOAT32S, SIZE, ctypes.POINTER(ctypes.c_ubyte), SIZE, ctypes.c_float, ctypes.c_uint, FLOAT32S]
lib.meshopt_simplifyWithAttributes.restype = SIZE


def stop(model, message):
    sys.exit(f"levels.py: error: {model}: {message}")


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Textures:
    """The base colour textures of a GLB, each with its number from 1 on. Equal pictures count once."""

    def __init__(self, model, j, rest):
        self.model, self.j, self.rest, self.files, self.numbers = model, j, rest, {}, {}

    def number(self, info):
        source = self.j["textures"][info["index"]].get("source")
        if source is None:
            stop(self.model, "a texture is neither PNG nor JPEG")
        if source not in self.numbers:
            name, data = self.picture(self.j["images"][source])
            self.files.setdefault(name, data)
            self.numbers[source] = list(self.files).index(name) + 1
        return self.numbers[source]

    def picture(self, image):
        name = image.get("name") or "texture"
        if "bufferView" in image:
            view = self.j["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            data = self.rest[start : start + view["byteLength"]]
        elif image["uri"].startswith("data:"):
            data = base64.b64decode(image["uri"].split(",", 1)[1])
        else:
            stop(self.model, f"the texture {image['uri']} is not inside the file. Export the model as glTF Binary (.glb)")
        kind = ".png" if data[:4] == b"\x89PNG" else ".jpg" if data[:2] == b"\xff\xd8" else stop(self.model, f"the texture {name} is neither PNG nor JPEG")
        return re.sub(r"[^A-Za-z0-9_-]+", "_", Path(name).stem) + "_" + hashlib.sha256(data).hexdigest()[:8] + kind, data


def read(path, model):
    """The corners of all triangles: their places, normals, surfaces, parts and texture coordinates. Then the names of the parts, and the textures.
    A surface is the tint, and above its 32 bits the number of the texture, or 0."""
    d = Path(path).read_bytes()
    if d[:4] != b"glTF" or struct.unpack_from("<I", d, 4)[0] != 2:
        stop(model, "the file is no glTF Binary of version 2")
    n = struct.unpack_from("<I", d, 12)[0]
    j, rest = json.loads(d[20 : 20 + n]), d[28 + n :]
    if unknown := set(j.get("extensionsRequired", [])) - EXTENSIONS:
        stop(model, f"the file needs {', '.join(sorted(unknown))}. Export it without compression")
    textures, left_out = Textures(model, j, rest), set()

    def array(k):
        a = j["accessors"][k]
        if "bufferView" not in a or "sparse" in a:
            stop(model, "the file has a sparse or empty accessor")
        v = j["bufferViews"][a["bufferView"]]
        wide, kind, start = WIDTHS[a["type"]], np.dtype(FLOATS[a["componentType"]]), v.get("byteOffset", 0) + a.get("byteOffset", 0)
        out = np.ndarray((a["count"], wide), kind, rest, start, (v.get("byteStride") or wide * kind.itemsize, kind.itemsize))
        return out / np.iinfo(kind).max if a.get("normalized") else out

    def coordinates(attributes, info, corners):
        moved = info.get("extensions", {}).get("KHR_texture_transform", {})
        name = f"TEXCOORD_{moved.get('texCoord', info.get('texCoord', 0))}"
        if name not in attributes:
            stop(model, f"a mesh with a texture has no texture coordinates {name}")
        if moved.get("rotation"):
            stop(model, "a material turns its texture. Turn the texture coordinates instead")
        return array(attributes[name])[corners].astype(float) * moved.get("scale", (1, 1)) + moved.get("offset", (0, 0))

    ps, ns, cs, gs, us = [], [], [], [], []

    def walk(k, m, at, part):
        node = j["nodes"][k]
        if "matrix" in node:
            whole = np.array(node["matrix"], float).reshape(4, 4).T
            m, at = m @ whole[:3, :3], m @ whole[:3, 3] + at
        else:
            own = turn(node.get("rotation", (0, 0, 0, 1))) * np.array(node.get("scale", (1, 1, 1)))
            m, at = m @ own, m @ np.array(node.get("translation", (0, 0, 0)), float) + at
        if "skin" in node:
            left_out.add("the skeleton")
        for p in j["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            attributes, material = p["attributes"], j["materials"][p["material"]] if "material" in p else {}
            if p.get("mode", 4) != 4:
                stop(model, "a mesh has lines, points or triangle strips. Export it as triangles")
            corners = array(p["indices"])[:, 0] if "indices" in p else np.arange(j["accessors"][attributes["POSITION"]]["count"])
            if np.linalg.det(m) < 0:
                corners = corners.reshape(-1, 3)[:, ::-1].reshape(-1)
            place = array(attributes["POSITION"])[corners].astype(float) @ m.T + at
            normal = array(attributes["NORMAL"])[corners].astype(float) @ np.linalg.inv(m) if "NORMAL" in attributes else normals(place)
            picture = material.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            ps.append(place)
            ns.append(normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-20)[:, None])
            cs.append(np.full(len(corners), tint(material) | (textures.number(picture) if picture else 0) << 32, "<i8"))
            gs.append(np.full(len(corners), part, "<u4"))
            us.append(coordinates(attributes, picture, corners) if picture else np.zeros((len(corners), 2)))
            left_out.update(ignored(material, attributes))
        for child in node.get("children", []):
            walk(child, m, at, part)

    tops = j["scenes"][j.get("scene", 0)]["nodes"]
    names = [j["nodes"][k].get("name", f"part {k}") for k in tops]
    for part, k in enumerate(tops):
        walk(k, np.eye(3), np.zeros(3), part)
    if len(names) > 128:
        stop(model, f"{len(names)} parts, and 128 is the most. Join some of them")
    if not ps:
        stop(model, "the file has no triangles")
    if left_out:
        print(f"levels.py: {model}: left out: {', '.join(sorted(left_out))}", file=sys.stderr)
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(cs), np.concatenate(gs), np.concatenate(us), names, textures.files


def ignored(material, attributes):
    pbr = material.get("pbrMetallicRoughness", {})
    found = {"normalTexture": "normal maps", "emissiveTexture": "emissive textures", "occlusionTexture": "occlusion textures"}
    out = {what for key, what in found.items() if key in material}
    if "metallicRoughnessTexture" in pbr:
        out.add("roughness textures")
    if material.get("alphaMode", "OPAQUE") != "OPAQUE":
        out.add("transparency")
    if "COLOR_0" in attributes:
        out.add("vertex colours")
    return out


def tint(m):
    """Red, green and blue as on a screen, and one byte more: up to 127 the shine, from 128 on the glow."""
    pbr = m.get("pbrMetallicRoughness", {})
    lit = np.array([0, 0, 0] if "emissiveTexture" in m else m.get("emissiveFactor", [0, 0, 0]), float)
    c = lit / lit.max() if lit.max() > 0 else np.array(pbr.get("baseColorFactor", [1, 1, 1, 1] if m else [0.8, 0.8, 0.8, 1])[:3])
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    more = 128 + round(127 * min(lit.max(), 1)) if lit.max() > 0 else round(127 * (1 - pbr.get("roughnessFactor", 1 if m else 0.5)))
    r, g, b = (int(round(255 * x)) for x in c.clip(0, 1))
    return r | g << 8 | b << 16 | more << 24


def faces(p):
    t = p.reshape(-1, 3, 3)
    return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])


def normals(p):
    """The normal of each corner: the mean of the faces round it that turn less than SHARP from its own face."""
    f = faces(p)
    one = f / np.maximum(np.linalg.norm(f, axis=1), 1e-20)[:, None]
    _, at = np.unique(p.round(5), axis=0, return_inverse=True)
    at = at.reshape(-1)
    order = np.argsort(at, kind="stable")
    starts = np.flatnonzero(np.diff(at[order], prepend=-1))
    out = np.zeros_like(p)
    for group in np.split(order, starts[1:]):
        own = one[group // 3]
        out[group] = (own @ own.T > SHARP) @ f[group // 3]
    return out / np.maximum(np.linalg.norm(out, axis=1), 1e-20)[:, None]


def shared(p, c, g, names):
    """The pairs of parts with two colours in one plane. The lowest plane, on the ground, does not count."""
    if len(np.unique(c)) < 2:
        return []
    t, f = p.reshape(-1, 3, 3), faces(p)
    size = np.linalg.norm(f, axis=1)
    f = f / np.maximum(size, 1e-20)[:, None]
    off = (f * t[:, 0]).sum(1)
    use = (size > 1e-8) & ~((f[:, 1] < -0.999) & (t[:, :, 1].max(1) < p[:, 1].min() + 0.001))
    ways, at = np.unique(f.round(2) + 0.0, axis=0, return_inverse=True)
    found = {}
    for k in range(len(ways)):
        ids = np.flatnonzero((at.reshape(-1) == k) & use)
        if len(np.unique(c[ids * 3])) < 2:
            continue
        n = f[ids[0]]
        u = np.cross(n, [0, 1, 0] if abs(n[1]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        flat = [Polygon(np.c_[t[i] @ u, t[i] @ np.cross(n, u)]) for i in ids]
        for x, y in STRtree(flat).query(flat).T:
            i, j = ids[x], ids[y]
            if x < y and c[i * 3] != c[j * 3] and abs(off[i] - off[j]) < SAME_PLANE and (area := flat[x].intersection(flat[y]).area) > 0:
                pair = tuple(sorted((names[g[i * 3]], names[g[j * 3]])))
                found[pair] = found.get(pair, 0) + area
    return [(a, b, area) for (a, b), area in found.items() if area > SAME_AREA]


def uv_strength(v, at):
    """How much an error of the texture coordinates counts beside an error of the places: a picture that slides by a metre is a metre off."""
    p, uv = v[at, :3].reshape(-1, 3, 3), v[at, 3:].reshape(-1, 3, 2)
    along, across = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    uv_area = np.abs(along[:, 0] * across[:, 1] - along[:, 1] * across[:, 0]).sum()
    if uv_area < SMALLEST_UV_AREA:
        return 0.0
    metres = np.sqrt(np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / uv_area)
    return min(metres / max((v[:, :3].max(0) - v[:, :3].min(0)).max(), 1e-9), STRONGEST_UV)


def coarser(p, c, g, uv, miss):
    """The same surface with fewer triangles, at most `miss` metres off."""
    ps, ns, cs, gs, us = [], [], [], [], []
    options = mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE
    for part in np.unique(g):
        own = []
        for k in np.unique(c[g == part]):
            chosen = (g == part) & (c == k)
            points = p[chosen].astype("<f4").round(6)
            v, at = np.unique(np.column_stack([points, uv[chosen].astype("<f4")]) if k >> 32 else points, axis=0, return_inverse=True)
            at = at.reshape(-1).astype("<u4")
            out = np.zeros_like(at)
            if k >> 32:
                strength = np.full(2, uv_strength(v, at), "<f4")
                n = mo.simplify_with_attributes(out, at, np.ascontiguousarray(v[:, :3]), np.ascontiguousarray(v[:, 3:]), strength, target_index_count=0, target_error=miss, options=options)
            else:
                n = mo.simplify(out, at, np.ascontiguousarray(v), target_index_count=0, target_error=miss, options=options)
            own.append(v[out[:n], :3].astype(float))
            us.append(v[out[:n], 3:].astype(float) if k >> 32 else np.zeros((n, 2)))
            cs.append(np.full(n, k, "<i8"))
            gs.append(np.full(n, part, "<u4"))
        ps.append(np.concatenate(own))
        ns.append(normals(ps[-1]))
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(cs), np.concatenate(gs), np.concatenate(us)


def main(glb, out, made_of, overlap="refuse"):
    model = Path(out).stem
    p, n, c, g, uv, names, textures = read(glb, model)
    if flat := shared(p, c, g, names):
        kind = "error" if overlap == "refuse" else "warning"
        print("\n".join(f"levels.py: {kind}: {model}: {a} and {b} share {area * 1e4:.1f} cm2 of one plane and would flicker" for a, b, area in flat), file=sys.stderr)
        if overlap == "refuse":
            sys.exit(1)
    lo, hi = p.min(0), p.max(0)
    levels = [(0.0, (p, n, c, g, uv))]
    f, longest = FIRST, (hi - lo).max()
    while f < longest * DETAIL_PIXELS and len(levels) < MOST_LEVELS:
        q = coarser(p, c, g, uv, f * MISS_PX / DETAIL_PIXELS)
        if 0 < len(q[0]) < (1 - SAVES) * len(levels[-1][1][0]):
            levels.append((f, q))
        f *= 2 ** 0.5
    rows, counts, ranges = [], [], []
    for _, (q, m, t, part, place_on_texture) in levels:
        # The front faces turn clockwise in a .body. The triangles of one texture stand together.
        texture = t[::3] >> 32
        back = np.arange(len(q)).reshape(-1, 3)[np.argsort(texture, kind="stable"), ::-1].reshape(-1)
        place = np.round((q[back] - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype("<u2")
        columns = [place.view("u1").reshape(len(q), -1), np.round(m[back] * 127).astype("i1").view("u1"), (t[back] & 0xFFFFFFFF).astype("<u4").view("u1").reshape(-1, 4), part[back].astype("u1")]
        if textures:
            columns.append((place_on_texture[back] + 0.0).astype("<f4").view("u1").reshape(-1, 8))
        rows.append(np.column_stack(columns))
        counts.append(len(q))
        ranges.append(np.bincount(texture, minlength=len(textures) + 1) * 3)
    rows, at = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
    at, count = at.reshape(-1), len(rows)
    b = np.concatenate([lo, hi]).astype("<f4").tobytes() + struct.pack("<4i", count, len(levels), 0, 0)
    b += np.array([f for f, _ in levels], "<f4").tobytes() + np.array(counts, "<i4").tobytes()
    b += rows[:, :6].copy().view("<u2").T.copy().tobytes() + rows[:, 6:9].T.copy().tobytes() + bytes(count * 19) + rows[:, 13].tobytes()
    b += at.astype("<u2" if count < 65536 else "<i4").tobytes()
    b += struct.pack("<i", 0) + b"TINT" + struct.pack("<i", count) + rows[:, 9:13].tobytes()
    b += b"PART" + struct.pack("<i", len(names)) + b"".join(struct.pack("<i", len(x.encode())) + x.encode() for x in names)
    if textures:
        files = [f"textures/{name}".encode() for name in textures]
        b += b"TEXC" + struct.pack("<i", len(files)) + b"".join(struct.pack("<i", len(x)) + x for x in files)
        b += np.concatenate(ranges).astype("<i4").tobytes() + rows[:, 14:22].tobytes()
        (Path(out).parent / "textures").mkdir(exist_ok=True)
        for name, data in textures.items():
            (Path(out).parent / "textures" / name).write_bytes(data)
    Path(out).write_bytes(b"BOD2" + made_of.encode() + struct.pack("<i", len(b)) + zlib.compress(b, 9))
    print(f"{model}: {len(names)} parts, {' '.join(str(k // 3) for k in counts)} triangles" + (f", {len(textures)} textures" if textures else ""))


main(*sys.argv[1:])
