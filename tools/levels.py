# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "meshoptimizer", "shapely"]
# ///
"""Makes one model, NAME.body, from the GLB that Forma wrote. tools/models.sh runs it.

A model has levels of detail. A level misses at most half a pixel at the distance where the engine begins to draw it, so no
change of level shows. Two colours in one plane would flicker, so such a model is an error. Each point has a colour, and either a shine or a glow. The points of each named part of the scene have
its number, so that a rig can move the parts apart. models/model.blood reads the file.
"""
import json
import re
import struct
import sys
import zlib
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from shapely import STRtree
from shapely.geometry import Polygon

SHADER_DATA = Path(__file__).resolve().parent.parent / "model_renderer/shader_data.blood"
DETAIL_PIXELS = float(re.search(r"DETAIL_PIXELS: f32 = ([\d.]+)", SHADER_DATA.read_text())[1])
MISS_PX = 0.5
SHARP = np.cos(np.radians(35))
FIRST, MOST_LEVELS, SAVES = 0.02, 12, 0.12
SAME_PLANE, SAME_AREA = 0.0003, 1e-5
FLOATS = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def read(path):
    """The corners of all triangles: their places, normals, colours and parts. Then the names of the parts."""
    d = Path(path).read_bytes()
    n = struct.unpack_from("<I", d, 12)[0]
    j, rest = json.loads(d[20 : 20 + n]), d[28 + n :]

    def array(k):
        a = j["accessors"][k]
        v = j["bufferViews"][a["bufferView"]]
        wide = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(rest, FLOATS[a["componentType"]], a["count"] * wide, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)

    ps, ns, cs, gs = [], [], [], []

    def walk(k, m, at, part):
        node = j["nodes"][k]
        own = turn(node.get("rotation", (0, 0, 0, 1))) * np.array(node.get("scale", (1, 1, 1)))
        m, at = m @ own, m @ np.array(node.get("translation", (0, 0, 0)), float) + at
        for p in j["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            corners = array(p["indices"])[:, 0]
            if np.linalg.det(m) < 0:
                corners = corners.reshape(-1, 3)[:, ::-1].reshape(-1)
            normal = array(p["attributes"]["NORMAL"])[corners].astype(float) @ np.linalg.inv(m)
            ps.append(array(p["attributes"]["POSITION"])[corners].astype(float) @ m.T + at)
            ns.append(normal / np.maximum(np.linalg.norm(normal, axis=1), 1e-20)[:, None])
            cs.append(np.full(len(corners), tint(j["materials"][p["material"]] if "material" in p else {}), "<u4"))
            gs.append(np.full(len(corners), part, "<u4"))
        for child in node.get("children", []):
            walk(child, m, at, part)

    tops = j["scenes"][j.get("scene", 0)]["nodes"]
    names = [j["nodes"][k]["name"] for k in tops]
    for part, k in enumerate(tops):
        walk(k, np.eye(3), np.zeros(3), part)
    if len(names) > 128:
        sys.exit(f"levels.py: error: {len(names)} parts, and 128 is the most")
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(cs), np.concatenate(gs), names


def tint(m):
    """Red, green and blue as on a screen, and one byte more: up to 127 the shine, from 128 on the glow."""
    pbr = m.get("pbrMetallicRoughness", {})
    lit = np.array(m.get("emissiveFactor", [0, 0, 0]), float)
    c = lit / lit.max() if lit.max() > 0 else np.array(pbr.get("baseColorFactor", [0.8, 0.8, 0.8, 1])[:3])
    c = np.where(c < 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    more = 128 + round(127 * min(lit.max(), 1)) if lit.max() > 0 else round(127 * (1 - pbr.get("roughnessFactor", 0.5)))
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


def coarser(p, c, g, miss):
    """The same surface with fewer triangles, at most `miss` metres off."""
    ps, ns, cs, gs = [], [], [], []
    for part in np.unique(g):
        own = []
        for k in np.unique(c[g == part]):
            v, at = np.unique(p[(g == part) & (c == k)].astype("<f4").round(6), axis=0, return_inverse=True)
            at = at.reshape(-1).astype("<u4")
            out = np.zeros_like(at)
            n = mo.simplify(out, at, np.ascontiguousarray(v), target_index_count=0, target_error=miss, options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE)
            own.append(v[out[:n]].astype(float))
            cs.append(np.full(n, k, "<u4"))
            gs.append(np.full(n, part, "<u4"))
        ps.append(np.concatenate(own))
        ns.append(normals(ps[-1]))
    return np.concatenate(ps), np.concatenate(ns), np.concatenate(cs), np.concatenate(gs)


def main(glb, out, made_of):
    p, n, c, g, names = read(glb)
    if flat := shared(p, c, g, names):
        sys.exit("\n".join(f"levels.py: error: {Path(out).stem}: {a} and {b} share {area * 1e4:.1f} cm2 of one plane and would flicker" for a, b, area in flat))
    lo, hi = p.min(0), p.max(0)
    levels = [(0.0, (p, n, c, g))]
    f, longest = FIRST, (hi - lo).max()
    while f < longest * DETAIL_PIXELS and len(levels) < MOST_LEVELS:
        q = coarser(p, c, g, f * MISS_PX / DETAIL_PIXELS)
        if 0 < len(q[0]) < (1 - SAVES) * len(levels[-1][1][0]):
            levels.append((f, q))
        f *= 2 ** 0.5
    rows, counts = [], []
    for _, (q, m, t, part) in levels:
        # The front faces turn clockwise in a .body.
        back = np.arange(len(q)).reshape(-1, 3)[:, ::-1].reshape(-1)
        place = np.round((q[back] - lo) / np.maximum(hi - lo, 1e-9) * 65535).astype("<u2")
        rows.append(np.column_stack([place.view("u1").reshape(len(q), -1), np.round(m[back] * 127).astype("i1").view("u1"), t[back].copy().view("u1").reshape(-1, 4), part[back].astype("u1")]))
        counts.append(len(q))
    rows, at = np.unique(np.concatenate(rows), axis=0, return_inverse=True)
    at, count = at.reshape(-1), len(rows)
    b = np.concatenate([lo, hi]).astype("<f4").tobytes() + struct.pack("<4i", count, len(levels), 0, 0)
    b += np.array([f for f, _ in levels], "<f4").tobytes() + np.array(counts, "<i4").tobytes()
    b += rows[:, :6].copy().view("<u2").T.copy().tobytes() + rows[:, 6:9].T.copy().tobytes() + bytes(count * 19) + rows[:, 13].tobytes()
    b += at.astype("<u2" if count < 65536 else "<i4").tobytes()
    b += struct.pack("<i", 0) + b"TINT" + struct.pack("<i", count) + rows[:, 9:13].tobytes()
    b += b"PART" + struct.pack("<i", len(names)) + b"".join(struct.pack("<i", len(x.encode())) + x.encode() for x in names)
    Path(out).write_bytes(b"BOD2" + made_of.encode() + struct.pack("<i", len(b)) + zlib.compress(b, 9))
    print(f"{Path(out).stem}: {len(names)} parts, {' '.join(str(k // 3) for k in counts)} triangles")


main(*sys.argv[1:])
