# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "scipy"]
# ///
"""Bake a skinned BDM1 from the coarse mesh written by skin.js.

uv run --script refine.py SOURCE.mesh TARGET.mesh
Reads TARGET.subdivision.json. Use a fresh coarse input on every build.
"""
import json
from pathlib import Path
import struct
import sys

import numpy as np
from scipy import sparse

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import subdivision
import tangents


# OpenSubdiv, "Vertex and Varying Data": vertex data takes the same weights as
# position. https://github.com/PixarAnimationStudios/OpenSubdiv/blob/release/documentation/subdivision_surfaces.rst
# Blender's Subdivision Surface manual describes the OpenSubdiv backend and
# Boundary Smooth. The group interpolation itself is in interpolate_dverts_in_faces:
# https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/subdivision_surface.html
# https://projects.blender.org/blender/blender/src/branch/main/source/blender/blenkernel/intern/subdiv_mesh.cc
# Use one column per bone, never interpolate joint numbers.
def stencil(mesh, child):
    """Sparse Catmull-Clark masks. Keep them for slider changes at character creation."""
    p, f = len(mesh.points), len(mesh.sizes)
    ends = mesh.ends.ravel()
    reverse = mesh.ends[:, ::-1].ravel()
    unit = sparse.eye(p, format="csr")
    faces = sparse.csr_matrix((1 / mesh.sizes[mesh.face], (mesh.face, mesh.corners)), shape=(f, p))
    mid = (unit[mesh.ends[:, 0]] + unit[mesh.ends[:, 1]]) / 2
    sides = faces[mesh.face[mesh.first]] + faces[mesh.face[mesh.last]]
    s = mesh.sharp.clip(0, 1)
    edges = sparse.diags((1 + s) / 2) @ mid + sparse.diags((1 - s) / 4) @ sides

    # Catmull-Clark vertex rule: (n - 2) P/n + (sum neighbours + sum faces)/n².
    n = np.maximum(1, np.bincount(ends, minlength=p))
    adjacent = sparse.csr_matrix((np.ones(len(ends)), (ends, reverse)), shape=(p, p))
    around = sparse.csr_matrix((np.ones(len(mesh.face)), (mesh.corners, mesh.face)), shape=(p, f))
    smooth = sparse.diags((n - 2) / n) + sparse.diags(1 / (n * n)) @ (adjacent + around @ faces)
    # Pin the open rim and bisect its edges. Adjacent parts use one topology.
    fixed = np.bincount(mesh.corners, minlength=p) <= 1
    fixed[mesh.ends[mesh.counts != 2]] = True

    def rule(sharp):
        use = np.repeat(sharp > 0, 2)
        count = np.bincount(ends[use], minlength=p)
        neighbours = sparse.csr_matrix((np.ones(use.sum()), (ends[use], reverse[use])), shape=(p, p))
        crease = unit * (3 / 4) + neighbours / 8
        corner = fixed | (count > 2)
        return (sparse.diags(corner.astype(float)) + sparse.diags((~corner & (count == 2)).astype(float)) @ crease
                + sparse.diags((~corner & (count < 2)).astype(float)) @ smooth)

    points = rule(mesh.sharp)
    # OpenSubdiv ComputeFractionalWeightAtVertex, as in subdivision.refined.
    fading = (mesh.sharp > 0) & (child == 0)
    if fading.any():
        at = mesh.ends[fading].ravel()
        count = np.bincount(at, minlength=p)
        total = np.bincount(at, np.repeat(mesh.sharp[fading], 2), minlength=p)
        w = np.divide(total, count, out=np.ones(p), where=count > 0).clip(0, 1)
        points = sparse.diags(w) @ points + sparse.diags(1 - w) @ rule(child)
    return sparse.vstack([points, edges, faces], format="csr")


def strongest(weights):
    """Keep the four influences in skin.js pack(), normalized before the next step."""
    weights.sum_duplicates()
    weights.eliminate_zeros()
    rows = np.repeat(np.arange(weights.shape[0]), np.diff(weights.indptr))
    order = np.lexsort((weights.indices, -weights.data, rows))
    rank = np.arange(len(rows)) - weights.indptr[rows]
    take = rank < 4
    ids = np.zeros((weights.shape[0], 4), dtype="u1")
    shares = np.zeros_like(ids, dtype=float)
    ids[rows[take], rank[take]] = weights.indices[order[take]]
    shares[rows[take], rank[take]] = weights.data[order[take]]
    sums = shares.sum(1, keepdims=True)
    if (sums <= 0).any():
        raise ValueError("a point has no skin weights")
    return ids, shares / sums


def skin(ids, shares, bones):
    return sparse.csr_matrix((shares.ravel(), ids.ravel(), np.arange(len(ids) + 1) * 4), shape=(len(ids), bones))


def level_data(data, level, bones, options):
    # BDM1 layout from skin.js encode and body_measure.SkinnedBody.decode.
    n, t = level["points"], level["triangles"]
    positions = np.frombuffer(data, "<f4", n * 3).reshape(n, 3).astype(float)
    normals = np.frombuffer(data, "<f4", n * 3, n * 12).reshape(n, 3)
    ids = np.frombuffer(data, "u1", n * 4, n * 24).reshape(n, 4)
    shares = np.frombuffer(data, "u1", n * 4, n * 28).reshape(n, 4) / 255
    tones = np.frombuffer(data, "u1", n * 4, n * 32).reshape(n, 4)
    corners = np.frombuffer(data, "<u4", t * 3, n * 36).astype(np.int64)
    parts = np.repeat(np.arange(len(level["parts"])), [part["count"] for part in level["parts"]])
    # There are no UV columns in BDM1. Its four tone channels and authored
    # normals travel with position. Never split a shared point at a part boundary.
    values = np.column_stack([normals, tones])
    mesh = subdivision.Mesh(positions, np.full(t, 3), corners, np.empty((len(corners), 0)),
                            parts, parts, np.full(len(corners), -1.0))
    levels, angle, crease = options
    mesh.crease_by_angle(angle, crease)
    # The procedural slider uses the geometric normal at the coarse point.
    smooth = tangents.unit(subdivision.summed(n, corners, mesh.areas()[mesh.face]))
    base = positions.astype("<f4").tobytes() + smooth.astype("<f4").tobytes() + data[n * 24:n * 32].tobytes()
    total = sparse.eye(n, format="csr")
    for _ in range(levels):
        child = subdivision.child_sharpness(mesh.sharp)
        step = stencil(mesh, child)
        total = step @ total
        ids, shares = strongest(step @ skin(ids, shares, bones))
        values = step @ values
        mesh = subdivision.split_faces(mesh, step @ mesh.points, child)

    # The same quad diagonal as subdivision.smooth, preserving part order.
    triangles = mesh.corners.reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    counts = np.bincount(mesh.part, minlength=len(level["parts"])) * 2
    for part, start, count in zip(level["parts"], counts.cumsum() - counts, counts):
        part.update(first=int(start), count=int(count))
    level.update(points=len(mesh.points), triangles=len(triangles))
    # skin.js pack: quantize once, charging the remainder to the largest share.
    packed = np.rint(shares * 255).astype(int)
    packed[:, 0] += 255 - packed.sum(1)
    fields = [mesh.points.astype("<f4"), tangents.unit(values[:, :3]).astype("<f4"), ids,
              packed.astype("u1"), np.rint(values[:, 3:]).clip(0, 255).astype("u1"), triangles.astype("<u4")]
    # SDLT: original slider inputs and one compressed sparse row per output point.
    # Counts and point numbers use the same unsigned 32-bit width as BDM1 indices.
    total.eliminate_zeros()
    table = struct.pack("<II", n, total.nnz) + base
    table += total.indptr.astype("<u4").tobytes() + total.indices.astype("<u4").tobytes() + total.data.astype("<f4").tobytes()
    return b"".join(x.tobytes() for x in fields), table


def build(source, target):
    data = source.read_bytes()
    options = subdivision.settings(target, target.name)
    if not options[0]:
        target.write_bytes(data)
        return
    if data[:4] != b"BDM1":
        raise ValueError(f"{source} is not a BDM1 body")
    size, = struct.unpack_from("<I", data, 4)
    header = json.loads(data[8:8 + size])
    at = 8 + (size + 3) // 4 * 4
    bodies, tables = [], []
    for level in header["levels"]:
        end = at + level["points"] * 36 + level["triangles"] * 12
        body, table = level_data(memoryview(data)[at:end], level, len(header["bones"]), options)
        bodies.append(body)
        tables.append(table)
        at = end
    if at != len(data):
        raise ValueError("expected the original coarse mesh from skin.js")
    text = json.dumps(header, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    target.write_bytes(b"BDM1" + struct.pack("<I", len(text)) + text + b"".join(bodies) + b"SDLT" + b"".join(tables))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
