"""Catmull and Clark (1978), with semi-sharp creases (DeRose, Kass and
Truong, 1998), OpenSubdiv uniform decay and linear face-varying data.
"""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import struct

import numpy as np

import gltf_model
import tangents

INFINITE = 10.0  # SHARPNESS_INFINITE in opensubdiv/sdc/crease.h
MOST_LEVELS = 4  # No source
SHARP_ANGLE = 35  # SHARP in levels.py, in degrees


def settings_file(source):
    path = Path(source).with_suffix(".subdivision.json")
    return [path] if path.is_file() else []


def settings(source, model):
    values = dict(levels=0, crease_angle=SHARP_ANGLE, crease=INFINITE)
    for path in settings_file(source):
        try:
            given = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as error:
            gltf_model.stop(model, f"{path.name}: {error}")
        if not isinstance(given, dict):
            gltf_model.stop(model, f"{path.name} needs an object with levels, crease_angle or crease")
        # Face normals turn through at most a half circle.
        limits = dict(levels=MOST_LEVELS, crease_angle=180, crease=INFINITE)
        for key, x in given.items():
            if key not in limits:
                gltf_model.stop(model, f"unknown subdivision key {key}")
            if type(x) not in (int, float) or not 0 <= x <= limits[key]:
                gltf_model.stop(model, f"{key} needs a number from 0 to {limits[key]}")
            if key == "levels" and x != int(x):
                gltf_model.stop(model, "levels needs a whole number")
            values[key] = x
    return int(values["levels"]), values["crease_angle"], values["crease"]


@dataclass
class Mesh:
    """One row per point, per face (size, material, part), or per corner
    (point number, linear attributes and outgoing edge sharpness).
    """
    points: np.ndarray
    sizes: np.ndarray
    corners: np.ndarray
    linear: np.ndarray
    material: np.ndarray
    part: np.ndarray
    sharpness: np.ndarray

    def __post_init__(self):
        self.starts = self.sizes.cumsum() - self.sizes
        self.face = np.repeat(np.arange(len(self.sizes)), self.sizes)
        self.after = np.arange(len(self.corners)) + 1
        self.after[self.starts + self.sizes - 1] = self.starts
        self.before = np.empty_like(self.after)
        self.before[self.after] = np.arange(len(self.after))
        # An undirected edge has one number even across a UV or material seam.
        a, b = self.corners, self.corners[self.after]
        code = np.minimum(a, b) * len(self.points) + np.maximum(a, b)
        keys, first, at, self.counts = np.unique(code, return_index=True, return_inverse=True, return_counts=True)
        self.ends = np.column_stack(divmod(keys, len(self.points)))
        self.edge = at.reshape(-1)
        self.first = first
        self.last = np.zeros_like(first)
        np.maximum.at(self.last, self.edge, np.arange(len(a)))
        self.sharp = self.sharpness[first]
        np.maximum.at(self.sharp, self.edge, self.sharpness)
        self.sharp[self.counts != 2] = INFINITE

    def areas(self):
        # Triangle fan about the first corner. Works for any polygon.
        p = self.points[self.corners, :3]
        offsets = p - p[self.starts[self.face]]
        return np.add.reduceat(np.cross(offsets, offsets[self.after]), self.starts)

    def crease_by_angle(self, angle, crease):
        unit = tangents.unit(self.areas())
        dot = (unit[self.face[self.first]] * unit[self.face[self.last]]).sum(1)
        automatic = self.sharp < 0
        self.sharp[automatic] = np.where(dot[automatic].clip(-1, 1) < np.cos(np.radians(angle)), crease, 0)


def cage_of(m, model, angle, crease):
    # Weld like levels.normals, within each part only.
    _, first, at = np.unique(np.column_stack([m.part, m.places.round(5)]), axis=0, return_index=True, return_inverse=True)
    t = at.reshape(-1, 3)
    valid = (t != np.roll(t, 1, axis=1)).all(1)
    if not valid.any():
        gltf_model.stop(model, "no triangles left after welding")
    triangles = np.arange(t.size).reshape(-1, 3)[valid]
    ids = t[valid]
    p = m.places[triangles]
    unit = tangents.unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
    smooth = (unit[:-1] * unit[1:]).sum(1).clip(-1, 1) >= np.cos(np.radians(angle))

    def joined(i):
        a, b = triangles[i], triangles[i + 1]
        if not smooth[i] or m.part[a[0]] != m.part[b[0]] or m.material[a[0]] != m.material[b[0]]:
            return
        left, right = ids[i].tolist(), ids[i + 1].tolist()
        if len(set(left + right)) != 4:
            return
        # The diagonal runs x2 -> x0 in a and x0 -> x2 in b. Keep
        # the copy of each corner that names the outgoing perimeter edge.
        for j, x0 in enumerate(left):
            if x0 not in right:
                continue
            k = right.index(x0)
            if right[(k + 1) % 3] != left[j - 1]:
                continue
            if m.coordinates is None or np.array_equal(m.coordinates[a[[j, j - 1]]], m.coordinates[b[[k, (k + 1) % 3]]]):
                return [a[j], a[(j + 1) % 3], b[(k + 1) % 3], b[k - 1]]

    i, sizes, chosen = 0, [], []
    while i < len(triangles):
        quad = joined(i) if i + 1 < len(triangles) else None
        chosen.extend(quad if quad else triangles[i])
        sizes.append(4 if quad else 3)
        i += 2 if quad else 1
    sizes, chosen = np.array(sizes), np.array(chosen)
    head = chosen[sizes.cumsum() - sizes]
    used, corners = np.unique(at.reshape(-1)[chosen], return_inverse=True)
    linear = m.colours[chosen] if m.coordinates is None else np.column_stack([m.colours[chosen], m.coordinates[chosen]])
    mesh = Mesh(m.places[first[used]], sizes, corners.reshape(-1), linear, m.material[head], m.part[head], m.creases[chosen])
    mesh.crease_by_angle(angle, crease)
    return mesh


def summed(count, index, rows):
    total = np.zeros((count, rows.shape[1]), dtype=rows.dtype)
    np.add.at(total, index, rows)
    return total


def child_sharpness(sharp):
    # OpenSubdiv uniform decay.
    return np.where(sharp == INFINITE, INFINITE, np.maximum(sharp - 1, 0))


def refined(mesh, pin_boundary=False):
    """One Catmull-Clark step. All fractions below are the face, edge,
    smooth vertex and crease masks in the scheme and OpenSubdiv crease.h.
    """
    p, c, edge = mesh.points, mesh.corners, mesh.edge
    a, b = mesh.ends.T
    f = np.add.reduceat(p[c], mesh.starts) / mesh.sizes[:, None]
    s = mesh.sharp.clip(0, 1)[:, None]
    middle = (p[a] + p[b]) / 2
    smooth = (p[a] + p[b] + f[mesh.face[mesh.first]] + f[mesh.face[mesh.last]]) / 4
    edges = s * middle + (1 - s) * smooth
    child = child_sharpness(mesh.sharp)

    ends = mesh.ends.reshape(-1)
    neighbours = mesh.ends[:, ::-1].reshape(-1)
    n = np.bincount(ends, minlength=len(p))[:, None]
    adjacent = summed(len(p), ends, p[neighbours]) + summed(len(p), c, f[mesh.face])
    smooth = (n - 2) / n * p + adjacent / (n * n)
    lone = np.bincount(c, minlength=len(p)) == 1

    def rule(sharp):
        active = np.repeat(sharp > 0, 2)
        degree = np.bincount(ends[active], minlength=len(p))
        crease = 3 / 4 * p + summed(len(p), ends[active], p[neighbours[active]]) / 8
        return np.where((lone | (degree > 2))[:, None], p, np.where((degree == 2)[:, None], crease, smooth))

    # OpenSubdiv ComputeFractionalWeightAtVertex: only edges that
    # lose their last sharpness in this round enter the average.
    points = rule(mesh.sharp)
    fading = (mesh.sharp > 0) & (child == 0)
    if fading.any():
        at = mesh.ends[fading].reshape(-1)
        count = np.bincount(at, minlength=len(p))
        total = np.bincount(at, np.repeat(mesh.sharp[fading], 2), minlength=len(p))
        w = np.divide(total, count, out=np.ones(len(p)), where=count > 0).clip(0, 1)[:, None]
        points = w * points + (1 - w) * rule(child)

    if pin_boundary:
        rim = mesh.ends[mesh.counts != 2]
        points[rim] = p[rim]
    return split_faces(mesh, np.vstack([points, edges, f]), child)


def split_faces(mesh, positions, child):
    c, edge = mesh.corners, mesh.edge
    # OpenSubdiv FVAR_LINEAR_ALL. Each old corner starts one new quad.
    u = mesh.linear
    half = (u + u[mesh.after]) / 2
    center = np.add.reduceat(u, mesh.starts) / mesh.sizes[:, None]
    linear = np.stack([u, half, center[mesh.face], half[mesh.before]], axis=1).reshape(len(c) * 4, u.shape[1])
    corners = np.column_stack([c, len(mesh.points) + edge, len(mesh.points) + len(mesh.ends) + mesh.face, len(mesh.points) + edge[mesh.before]])
    sharp = np.zeros_like(corners, dtype=float)
    sharp[:, 0], sharp[:, 3] = child[edge], child[edge[mesh.before]]
    return Mesh(positions, np.full(len(c), 4), corners.reshape(-1), linear,
                mesh.material[mesh.face], mesh.part[mesh.face], sharp.reshape(-1))


def corner_normals(mesh):
    """Connected fans across smooth edges, with area-weighted normals."""
    smooth = (mesh.counts == 2) & (mesh.sharp == 0)
    x, y = mesh.first[smooth], mesh.last[smooth]
    same = mesh.corners[x] == mesh.corners[y]
    a = np.r_[x, mesh.after[x]]
    b = np.r_[np.where(same, y, mesh.after[y]), np.where(same, mesh.after[y], y)]
    group = np.arange(len(mesh.corners))
    while True:
        lo, hi = np.minimum(group[a], group[b]), np.maximum(group[a], group[b])
        if np.array_equal(lo, hi):
            break
        np.minimum.at(group, hi, lo)
        group = group[group]
    return tangents.unit(summed(len(group), group, mesh.areas()[mesh.face])[group])


def section(mesh, levels):
    # docs/model_format.md: SUBD scheme 1, six little-endian words,
    # followed by the original points, polygon sizes, indices and creases.
    marked = (mesh.counts == 2) & (mesh.sharp > 0)
    rows = np.empty((marked.sum(), 3), "<i4")
    rows[:, :2] = mesh.ends[marked]
    rows[:, 2] = mesh.sharp[marked].astype("<f4").view("<i4")
    header = struct.pack("<4s6i", b"SUBD", 1, levels, len(mesh.points), len(mesh.sizes), len(mesh.corners), len(rows))
    return header + mesh.points.astype("<f4").tobytes() + mesh.sizes.astype("<i4").tobytes() + mesh.corners.astype("<i4").tobytes() + rows.tobytes()


def smooth(m, source, model):
    levels, angle, crease = settings(source, model)
    if not levels:
        return m, b""
    mesh = cage_of(m, model, angle, crease)
    cage = section(mesh, levels)
    for _ in range(levels):
        # Forma also builds unbound garments. Preserve their open cuffs.
        mesh = refined(mesh, pin_boundary=m.coordinates is None)
    # Quad diagonal 0-2 preserves the winding and the face attributes.
    at = np.arange(len(mesh.corners)).reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].reshape(-1)
    places = mesh.points[mesh.corners[at]]
    normals = corner_normals(mesh)[at]
    material, part = mesh.material[mesh.face[at]], mesh.part[mesh.face[at]]
    colours, coordinates = mesh.linear[at, :3], mesh.linear[at, 3:]
    frames = np.column_stack([gltf_model.across(normals), np.ones(len(at))])
    for index, surface in enumerate(m.materials):
        if not surface or not surface.sets:
            continue
        rows = np.flatnonzero(material == index)
        if not len(rows):
            continue
        # As in gltf_model.read, map 2 is the normal map. Each UV set has two columns.
        layer = surface.maps[2]
        uv = coordinates[rows, :2]
        if layer:
            start = layer.set * 2
            uv = coordinates[rows, start:start + 2] @ layer.places[:, :2].T + layer.places[:, 2]
        found, sign = tangents.generate(places[rows], normals[rows], uv, np.arange(len(rows)))
        valid = np.linalg.norm(np.cross(normals[rows], found), axis=1) >= 1e-3  # No source, as in gltf_model.read
        frames[rows[valid]] = np.column_stack([found[valid], sign[valid]])
    return replace(m, places=places, normals=normals, tangents=frames, coordinates=coordinates,
                   material=material, part=part.astype("<u4"), colours=colours, creases=None), cage
