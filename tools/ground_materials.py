# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Pack the four CC0 terrain sets into the two mipmapped DDS maps used by GroundMaterial."""
import argparse
from pathlib import Path
import sys

import numpy as np

# Isolated Python omits even the directory of this tool. Only load the engine's
# own compressor from there. The directory of downloaded textures is input data.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import textures

PRESETS = ("forest_ground_04", "leafy_grass", "cliff_side", "gravel_road")


def pack(source, output, name):
    def data(kind):
        return (source / name / f"{name}_{kind}_2k.jpg").read_bytes()

    # No source. Keep the 512 and smaller levels of the 2K maps.
    first = 2
    folder = textures.Folder(output, {}, name, 0)
    colors = textures.colour(data("diff"), None)[first:]
    heights = textures.red(data("disp"))[first:]
    albedo = [np.concatenate([color, height], axis=2) for color, height in zip(colors, heights, strict=True)]
    folder.write(f"{name}_height.dds", textures.COLOUR, albedo)

    normals = data("nor_gl")
    slopes = textures.normal(normals)[first:]
    # The green channel of Poly Haven's ARM map is roughness. Filter it
    # together with the normal map using the same rule as a model material.
    surface = textures.surface(None, data("arm"), 1.0, normals, 1.0)[first:]
    packed = []
    for xy, material in zip(slopes, surface, strict=True):
        z = np.sqrt(np.maximum(0, 1 - ((xy * 2 - 1) ** 2).sum(axis=2, keepdims=True)))
        packed.append(np.concatenate([xy, z * 0.5 + 0.5, material[..., 1:2]], axis=2))
    folder.write(f"{name}_roughness.dds", textures.NUMBERS, packed)
    textures.pixels.cache_clear()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Poly Haven materials folder")
    parser.add_argument("--output", type=Path, default=Path("assets/terrain"))
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    for preset in PRESETS:
        pack(args.source, args.output, preset)
        print(preset, flush=True)
