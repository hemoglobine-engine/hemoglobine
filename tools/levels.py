# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "meshoptimizer", "shapely", "pillow"]
# ///
"""Makes one model, NAME.body, from a GLB of Forma, or from a .glb or .gltf of Blender or of a model pack. tools/models.sh runs it.

gltf_model.py reads the file. A model of Forma has colours: of each material it takes the base colour, the roughness as shine and the emissive factor as glow.
Each other model has materials with all that glTF says about them, and tangents. It names what it leaves out. textures.py compresses the pictures into textures/ beside the model.
A model has levels of detail. A level misses at most half a pixel at the distance where the engine begins to draw it, so no
change of level shows. Two colours in one plane would flicker, so such a model of Forma is an error. Each point has a colour, and either a shine or a glow. The points of each named part of the scene have
its number, so that a rig can move the parts apart. docs/model_format.md says how the file is built, and modules/rendering/models reads it.
"""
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
import shapely
from meshoptimizer._loader import lib

# With `python -I` the folder of the script is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import gltf_model
import gltf_character
import model_import
import subdivision
import textures

SHADER_DATA = Path(__file__).resolve().parent.parent / "modules/rendering/model_renderer/shader_data.blood"
DETAIL_PIXELS = float(re.search(r"DETAIL_PIXELS: f32 = ([\d.]+)", SHADER_DATA.read_text())[1])
MISS_PX = 0.5
SHARP = np.cos(np.radians(subdivision.SHARP_ANGLE))
FIRST, MOST_LEVELS, SAVES = 0.02, 12, 0.12
SAME_PLANE, SAME_AREA = 0.0003, 1e-5
SMALLEST_UV_AREA, STRONGEST_UV = 1e-6, 100.0
OPTIONS = mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE
# How much a normal counts beside a place, in sizes of the model: the example of meshoptimizer (README.md, "Attribute-aware simplification") and gltfpack (gltf/mesh.cpp) have this number.
# It also is half a pixel on a sphere as large as the model: if its normals turn by an angle, its light moves by that angle times half of its size.
NORMAL_STRENGTH = 0.5
# The Python package does not declare the types of this function.
UINTS, FLOAT32S, SIZE = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_float), ctypes.c_size_t
lib.meshopt_simplifyWithAttributes.argtypes = [UINTS, UINTS, SIZE, FLOAT32S, SIZE, SIZE, FLOAT32S, SIZE, FLOAT32S, SIZE, ctypes.POINTER(ctypes.c_ubyte), SIZE, ctypes.c_float, ctypes.c_uint, FLOAT32S]
lib.meshopt_simplifyWithAttributes.restype = SIZE


def on_screen(colour):
    """Linear light as sRGB numbers up to 255."""
    return np.round(255 * np.where(colour < 0.0031308, colour * 12.92, 1.055 * np.maximum(colour, 1e-9) ** (1 / 2.4) - 0.055).clip(0, 1)).astype("<u4")


def tint(m):
    """Red, green and blue as on a screen, and one byte more: up to 127 the shine, from 128 on the glow."""
    pbr = m.get("pbrMetallicRoughness", {})
    lit = np.array([0, 0, 0] if "emissiveTexture" in m else m.get("emissiveFactor", [0, 0, 0]), float)
    c = lit / lit.max() if lit.max() > 0 else np.array(pbr.get("baseColorFactor", [1, 1, 1, 1] if m else [0.8, 0.8, 0.8, 1])[:3])
    more = 128 + round(127 * min(lit.max(), 1)) if lit.max() > 0 else round(127 * (1 - pbr.get("roughnessFactor", 1 if m else 0.5)))
    r, g, b = (int(x) for x in on_screen(c))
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
    _, at = np.unique(f.round(2) + 0.0, axis=0, return_inverse=True)
    at = at.reshape(-1)
    order = np.argsort(at, kind="stable")
    found = {}
    for ids in np.split(order, np.flatnonzero(np.diff(at[order])) + 1):
        ids = ids[use[ids]]
        if len(ids) < 2 or (c[ids * 3] == c[ids[0] * 3]).all():
            continue
        n = f[ids[0]]
        u = np.cross(n, [0, 1, 0] if abs(n[1]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        flat = shapely.polygons(np.stack([t[ids] @ u, t[ids] @ np.cross(n, u)], axis=2))
        x, y = shapely.STRtree(flat).query(flat)
        i, j = ids[x], ids[y]
        near = (x < y) & (c[i * 3] != c[j * 3]) & (np.abs(off[i] - off[j]) < SAME_PLANE)
        for i, j, area in zip(i[near], j[near], shapely.area(shapely.intersection(flat[x[near]], flat[y[near]]))):
            if area > 0:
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


def coarser(p, c, g, miss):
    """The same surface with fewer triangles, at most `miss` metres off."""
    ps, ns, cs, gs = [], [], [], []
    for part in np.unique(g):
        own = []
        for k in np.unique(c[g == part]):
            v, at = np.unique(p[(g == part) & (c == k)].astype("<f4").round(6), axis=0, return_inverse=True)
            at = at.reshape(-1).astype("<u4")
            out = np.zeros_like(at)
            n = mo.simplify(out, at, np.ascontiguousarray(v), target_index_count=0, target_error=miss, options=OPTIONS)
            own.append(v[out[:n]].astype(float))
            cs.append(np.full(n, k, "<i8"))
            gs.append(np.full(n, part, "<u4"))
        ps.append(np.concatenate(own))
        ns.append(normals(ps[-1]))
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(cs), np.concatenate(gs)


class Patch:
    """The triangles of one material in one part, as corners that are rows of `points`: a place, a normal and texture coordinates. `ways` says to which side the bitangent of a point goes.

    All points of a coarser level come from the finest one, so the two sides of a seam keep their own normals, tangents and texture coordinates."""

    def __init__(self, corners, points, ways):
        self.own, at = np.unique(corners, return_inverse=True)
        self.at, self.points = at.reshape(-1).astype("<u4"), points[self.own]
        _, first, joint = np.unique(np.column_stack([self.points[:, :3], self.points[:, 6:], ways[self.own]]), axis=0, return_index=True, return_inverse=True)
        self.joint = joint.reshape(-1).astype("<u4")
        # The same surface, with one point where only the normals differ.
        self.joined = self.points[first]
        total = np.column_stack([np.bincount(self.joint, self.points[:, k], len(first)) for k in range(3, 6)])
        self.joined[:, 3:6] = total / np.maximum(np.linalg.norm(total, axis=1), 1e-20)[:, None]
        sets = [uv_strength(np.column_stack([self.points[:, :3], self.points[:, k : k + 2]]), self.at) for k in range(6, points.shape[1], 2)]
        self.strengths = np.r_[[NORMAL_STRENGTH] * 3, np.repeat(sets, 2)].astype("<f4")
        self.order = np.argsort(self.joint, kind="stable")
        self.counts = np.bincount(self.joint, minlength=len(first))
        self.starts = np.cumsum(self.counts) - self.counts

    def simplified(self, points, at, miss):
        out = np.zeros_like(at)
        n = mo.simplify_with_attributes(out, at, np.ascontiguousarray(points[:, :3]), np.ascontiguousarray(points[:, 3:]), self.strengths, target_index_count=0, target_error=miss, options=OPTIONS)
        return out[:n]

    def coarser(self, miss):
        """The same surface with fewer triangles, at most `miss` metres off. meshoptimizer keeps each seam. Where a surface has hard edges all over, as many a scanned rock has, it can then save nothing.
        So a second try joins the points that differ in their normals alone. Of the two the one with fewer triangles counts."""
        kept = self.simplified(self.points, self.at, miss)
        if len(self.joined) < len(self.points):
            freed = self.simplified(self.joined, self.joint[self.at], miss)
            if len(freed) < len(kept):
                kept = self.parted(freed)
        return self.own[kept]

    def parted(self, corners):
        """Gives each corner back a point of its own. Of the points that were joined it takes the one whose normal fits its triangle best."""
        if len(corners) == 0:
            return corners
        face, counts = np.repeat(faces(self.joined[corners, :3]), 3, axis=0), self.counts[corners]
        begin = np.cumsum(counts) - counts
        rows = self.order[np.repeat(self.starts[corners] - begin, counts) + np.arange(counts.sum())]
        fit = (self.points[rows, 3:6] * np.repeat(face, counts, axis=0)).sum(1)
        best = np.flatnonzero(fit == np.repeat(np.maximum.reduceat(fit, begin), counts))
        return rows[best[np.searchsorted(best, begin)]]


def levels_of(longest, finest, corner_count, make):
    """Pairs of the size where a level begins and the level. Each one saves triangles against the last."""
    levels, f = [(0.0, finest)], FIRST
    while f < longest * DETAIL_PIXELS and len(levels) < MOST_LEVELS:
        level = make(f * MISS_PX / DETAIL_PIXELS)
        if 0 < corner_count(level) < (1 - SAVES) * corner_count(levels[-1][1]):
            levels.append((f, level))
        f *= 2 ** 0.5
    return levels


def in_box(p, lo, hi):
    return np.round((p - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype("<u2")


def text(words):
    return struct.pack("<i", len(words.encode())) + words.encode()


def body(lo, hi, starts, counts, rows, at, names):
    """What both versions of the file have. A row is a point: its place, its normal, its colour and its part."""
    count = len(rows)
    b = np.concatenate([lo, hi]).astype("<f4").tobytes() + struct.pack("<4i", count, len(starts), 0, 0)
    b += np.array(starts, "<f4").tobytes() + np.array(counts, "<i4").tobytes()
    b += rows[:, :6].copy().view("<u2").T.copy().tobytes() + rows[:, 6:9].T.copy().tobytes() + bytes(count * 19) + rows[:, 13].tobytes()
    b += at.astype("<u2" if count < 65536 else "<i4").tobytes()
    b += struct.pack("<i", 0) + b"TINT" + struct.pack("<i", count) + rows[:, 9:13].tobytes()
    return b + b"PART" + struct.pack("<i", len(names)) + b"".join(text(x) for x in names)


def with_colours(m):
    """A model of Forma, in version 2 of the file."""
    if any(x.get("alphaMode", "OPAQUE") != "OPAQUE" for x in m.json_materials):
        m.left_out.add("transparency")
    lo, hi = m.places.min(0), m.places.max(0)
    colours = np.array([tint(x) for x in m.json_materials], "<i8")[m.material]
    levels = levels_of((hi - lo).max(), (m.places, m.normals, colours, m.part), lambda level: len(level[0]), lambda miss: coarser(m.places, colours, m.part, miss))
    rows = []
    for _, (q, n, t, part) in levels:
        # The front faces turn clockwise in a .body.
        back = np.arange(len(q)).reshape(-1, 3)[:, ::-1].reshape(-1)
        rows.append(np.column_stack([in_box(q[back], lo, hi).view("u1").reshape(len(q), -1), np.round(n[back] * 127).astype("i1").view("u1"), t[back].astype("<u4").view("u1").reshape(-1, 4), part[back].astype("u1")]))
    counts = [len(x) for x in rows]
    rows, at = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
    return b"BOD2", body(lo, hi, [f for f, _ in levels], counts, rows, at.reshape(-1), m.names), counts


def octahedral(v):
    """Two numbers of 16 bits for each direction (Cigolle and others, "A Survey of Efficient Representations for Independent Unit Vectors", JCGT 2014)."""
    v = v / np.maximum(np.abs(v).sum(1, keepdims=True), 1e-20)
    folded = (1 - np.abs(v[:, 1::-1])) * np.where(v[:, :2] < 0, -1, 1)
    return np.round(np.where(v[:, 2:] < 0, folded, v[:, :2]) * 32767).astype("<i2")


def map_bytes(x):
    return struct.pack("<4i6f", x.picture, x.set, *x.wraps, *x.places.reshape(-1)) if x else struct.pack("<4i6f", -1, 0, 0, 0, 1, 0, 0, 0, 1, 0)


def material_bytes(m):
    b = text(m.name) + struct.pack("<4f", *m.base_color) + struct.pack("<4f", m.metallic, m.roughness, m.normal_scale, m.occlusion_strength) + struct.pack("<3f", *m.emission)
    b += struct.pack("<4f", m.alpha_cutoff, m.transmission, m.ior, m.specular) + struct.pack("<3f", *m.specular_color) + struct.pack("<2i", m.alpha_mode, m.is_double_sided)
    return b + b"".join(map_bytes(x) for x in m.maps[:6])


def leaf_section(materials):
    """What a material says about the colours of its vertices and about light through a thin leaf. It has the order of MATS, and stands only in a model that needs it."""
    if not any(m.has_colours or m.diffuse_transmission for m in materials):
        return b""
    return b"LEAF" + struct.pack("<i", len(materials)) + b"".join(struct.pack("<if", m.has_colours, m.diffuse_transmission) for m in materials)


def optical_sections(materials):
    """Append to BOD3 in the same sorted order as MATS. Older readers stop after SETS."""
    b = b""
    if any(m.maps[6] or m.maps[7] for m in materials):
        b += b"SPEC" + struct.pack("<i", len(materials))
        b += b"".join(map_bytes(m.maps[6]) + map_bytes(m.maps[7]) for m in materials)
    if any(m.thickness or m.attenuation_distance or m.attenuation_color != [1, 1, 1] or m.maps[8] for m in materials):
        b += b"VOLM" + struct.pack("<i", len(materials))
        b += b"".join(struct.pack("<5f", m.thickness, m.attenuation_distance, *m.attenuation_color) + map_bytes(m.maps[8]) for m in materials)
    return b


def with_materials(m, detail):
    """A model with materials, in version 3 of the file. The triangles of one material stand together, and so do the materials with one base colour texture."""
    ranks = sorted(range(len(m.materials)), key=lambda k: m.materials[k].maps[0].picture if m.materials[k].maps[0] else -1)
    materials = [m.materials[k] for k in ranks]
    material = np.argsort(ranks)[m.material]
    set_count = max(len(x.sets) for x in materials)
    lo, hi = m.places.min(0), m.places.max(0)
    place = in_box(m.places, lo, hi)
    # A point without a normal is on a triangle without an area.
    n = np.where(np.linalg.norm(m.normals, axis=1, keepdims=True) > 0.5, m.normals, [0.0, 1.0, 0.0])
    tangent = octahedral(m.tangents[:, :3])
    tangent[:, 1] = tangent[:, 1] & ~1 | (m.tangents[:, 3] > 0)
    uv = (m.coordinates[:, : set_count * 2] + 0.0).astype("<f4")
    colours = np.array([tint(m.json_materials[k]) for k in ranks], "<u4")[material]
    # A vertex colour multiplies the factor of its material, and the light of its own stays as it is.
    painted = np.array([x.has_colours for x in materials])[material] & (colours >> 24 < 128)
    if painted.any():
        factors = np.array([x.base_color[:3] for x in materials], float)[material[painted]]
        colours[painted] = colours[painted] & 0xFF000000 | on_screen(factors * m.colours[painted]) @ np.array([1, 1 << 8, 1 << 16])
    columns = [place, np.round(n * 127).astype("i1"), colours[:, None], m.part.astype("u1")[:, None], octahedral(n), tangent, uv]
    rows = np.column_stack([np.ascontiguousarray(x).view("u1").reshape(len(x), -1) for x in columns])
    whole = np.ascontiguousarray(rows).view(np.dtype((np.void, rows.shape[1]))).reshape(-1)
    _, first, at = np.unique(whole, return_index=True, return_inverse=True)
    at, rows = at.reshape(-1), rows[first]
    points = np.column_stack([place[first] / 65535 * (hi - lo), n[first], uv[first]]).astype("<f4")
    kinds = material * gltf_model.MOST_PARTS + m.part
    order = np.argsort(kinds[::3], kind="stable")
    kinds = kinds[::3][order]
    finest = np.split(at.reshape(-1, 3)[order], np.flatnonzero(np.diff(kinds)) + 1)
    finest = [x.reshape(-1) for x in finest]
    of_group = np.unique(kinds) // gltf_model.MOST_PARTS
    patches = [Patch(x, points, m.tangents[first, 3]) for x in finest]
    levels = [(0.0, finest)] if detail == "full" else levels_of((hi - lo).max(), finest, lambda level: sum(map(len, level)), lambda miss: [patch.coarser(miss) for patch in patches])
    # The front faces turn clockwise in a .body.
    indices = np.concatenate([x.reshape(-1, 3)[:, ::-1].reshape(-1) for _, level in levels for x in level])
    counts = [sum(map(len, level)) for _, level in levels]
    ranges = [np.bincount(of_group, [len(x) for x in level], len(materials)) for _, level in levels]
    b = body(lo, hi, [f for f, _ in levels], counts, rows, indices, m.names)
    b += b"MATS" + struct.pack("<i", len(m.pictures)) + b"".join(text(f"textures/{name}") for name in m.pictures)
    b += struct.pack("<i", len(materials)) + b"".join(material_bytes(x) for x in materials) + np.concatenate(ranges).astype("<i4").tobytes()
    b += b"TANG" + struct.pack("<i", len(rows)) + rows[:, 14:22].tobytes()
    if set_count:
        b += b"SETS" + struct.pack("<i", set_count) + b"".join(rows[:, 22 + 8 * k : 30 + 8 * k].tobytes() for k in range(set_count))
    return b"BOD3", b + optical_sections(materials) + leaf_section(materials), counts


def main(source, out, made_of, kind="forma", max_texture_size=0):
    model = Path(out).stem
    is_forma = kind == "forma"
    if is_forma:
        m = gltf_model.read(source, model, is_plain=True, missing_normals=normals)
    else:
        settings = model_import.options(model_import.read_import(source))
        character = gltf_character.convert(gltf_model.File(source, model), settings)
        m = gltf_model.read(source, model, scale=settings["scale"], up_axis=settings["up_axis"])
        max_texture_size = int(max_texture_size) or settings["max_texture_size"]
    m, cage = subdivision.smooth(m, source, model)
    if flat := shared(m.places, np.array([tint(x) for x in m.json_materials], "<i8")[m.material] if is_forma else m.material, m.part, m.names):
        print("\n".join(f"levels.py: {'error' if is_forma else 'warning'}: {model}: {a} and {b} share {area * 1e4:.1f} cm2 of one plane and would flicker" for a, b, area in flat), file=sys.stderr)
        if is_forma:
            sys.exit(1)
    if not is_forma:
        m.pictures = textures.compress(m, Path(out).parent / "textures", model, int(max_texture_size))
    version, b, counts = with_colours(m) if is_forma else with_materials(m, settings["detail"])
    # SUBD is a version 3 section. Forma keeps TINT and PART without material maps.
    if cage:
        version = b"BOD3"
        b += cage
    if m.left_out:
        print(f"levels.py: {model}: left out: {', '.join(sorted(m.left_out))}", file=sys.stderr)
    if not is_forma and character:
        Path(out).with_suffix(".character").write_bytes(character)
    Path(out).write_bytes(version + made_of.encode() + struct.pack("<i", len(b)) + zlib.compress(b, 9))
    print(f"{model}: {len(m.names)} parts, {' '.join(str(k // 3) for k in counts)} triangles" + ("" if is_forma else f", {len(m.materials)} materials, {len(m.pictures)} textures"))


if sys.argv[1] == "--hash":
    # A .gltf changes with each file that it names.
    path = Path(sys.argv[2])
    file = gltf_model.File(path, path.stem)
    inputs = [path, *file.other_files(), *subdivision.settings_file(path)]
    digest = hashlib.sha256()
    for item in inputs:
        digest.update(hashlib.sha256(item.read_bytes()).digest())
    # Source locations and save metadata never affect a compiled model.
    digest.update(json.dumps(model_import.options(model_import.read_import(path)), sort_keys=True).encode())
    print(digest.hexdigest(), "skin" if file.j.get("skins") else "static")
else:
    main(*sys.argv[1:])
