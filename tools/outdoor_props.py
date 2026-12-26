# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "meshoptimizer"]
# ///
"""Reduce the four CC0 outdoor props before importing them with tools/models.sh."""
import argparse
import ctypes
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import meshoptimizer as mo
import numpy as np
from meshoptimizer._loader import lib

# As in tools/levels.py, the Python wrapper omits this function's ABI.
uints = ctypes.POINTER(ctypes.c_uint)
real = ctypes.POINTER(ctypes.c_float)
size = ctypes.c_size_t
lib.meshopt_simplifyWithAttributes.argtypes = [
    uints, uints, size, real, size, size, real, size, real, size,
    ctypes.POINTER(ctypes.c_ubyte), size, ctypes.c_float, ctypes.c_uint, real,
]
lib.meshopt_simplifyWithAttributes.restype = size

ROOT = Path(__file__).resolve().parents[1]
# No source for the triangle and texture budgets. The importer makes the
# runtime levels of detail and block-compressed mip chains after this step.
SAMPLES = {
    "forest": {"dead_tree_trunk": 8000, "boulder_01": 5000},
    "mountains": {"rock_face_01": 6000, "namaqualand_boulder_02": 5000},
}


def reduce_mesh(folder, model, triangles):
    """Each selected source is a single indexed glTF primitive, with one binary buffer."""
    source = folder / f"{model}_2k.gltf"
    scene = json.loads(source.read_text())
    mesh, = scene["meshes"]
    primitive, = mesh["primitives"]
    buffer, = scene["buffers"]
    file = folder / buffer["uri"]
    binary = bytearray(file.read_bytes())

    def array(index):
        item = scene["accessors"][index]
        view = scene["bufferViews"][item["bufferView"]]
        if "byteStride" in view or "sparse" in item or view["buffer"] != 0:
            raise ValueError(f"{model} needs tightly packed accessors")
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[item["type"]]
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[item["componentType"]]
        start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
        return np.frombuffer(binary, dtype, width * item["count"], start).reshape(-1, width)

    attrs = primitive["attributes"]
    positions = array(attrs["POSITION"])
    normals, uv = array(attrs["NORMAL"]), array(attrs["TEXCOORD_0"])
    original = array(primitive["indices"]).reshape(-1)
    indices = original.astype("<u4")
    # As in levels.Patch, join points split by normals but keep both sides of
    # each UV seam. Without this the boulder's split edges prevent collapse.
    if model == "boulder_01":
        _, first, shared = np.unique(np.column_stack((positions, uv)), axis=0, return_index=True, return_inverse=True)
        shared = shared.reshape(-1)
        total = np.zeros((len(first), 3))
        np.add.at(total, shared, normals)
        sizes = np.linalg.norm(total, axis=1, keepdims=True)
        normals[first] = np.where(sizes > 1e-7, total / np.maximum(sizes, 1e-7), normals[first])
        indices = shared[indices].astype("<u4")
    else:
        first = np.arange(len(positions))
    attributes = np.column_stack((normals[first], uv[first]))
    reduced = np.empty_like(indices)
    count = mo.simplify_with_attributes(
        reduced, indices, positions[first], attributes,
        np.array([0.25, 0.25, 0.25, 0.4, 0.4], dtype="<f4"),
        target_index_count=3 * triangles, target_error=0.035,
    )
    if count == 0 or count >= len(indices) or count % 3:
        raise ValueError(f"failed to reduce {model}")
    original[:count] = first[reduced[:count]]
    scene["accessors"][primitive["indices"]].update(
        count=count, min=[int(original[:count].min())], max=[int(original[:count].max())],
    )
    file.write_bytes(binary)
    (folder / f"{model}.gltf").write_text(json.dumps(scene, separators=(",", ":")))
    print(f"{model}: {len(indices) // 3} to {count // 3} triangles", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="?", default=Path.home() / ".local/share/hemoglobine/sources/polyhaven")
    parser.add_argument("--sample", choices=SAMPLES)
    args = parser.parse_args()
    sources = args.sources
    if "CC0" not in (sources / "LICENSE.txt").read_text():
        raise ValueError("Expected the CC0 Poly Haven source pack")
    (ROOT / "out").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as work:
        for sample, models in SAMPLES.items():
            if args.sample and args.sample != sample:
                continue
            output = ROOT / "samples" / sample / "assets/models"
            for model, triangles in models.items():
                folder = Path(work) / model
                shutil.copytree(sources / "models" / model, folder)
                reduce_mesh(folder, model, triangles)
                subprocess.run([ROOT / "tools/models.sh", "--max-texture-size", "512", folder, output, model], check=True)


if __name__ == "__main__":
    main()
