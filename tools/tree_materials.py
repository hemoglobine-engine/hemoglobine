# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Compile Poly Haven tree maps into the engine's mipmapped DDS materials."""
from pathlib import Path
import argparse
import io
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textures


def compile_maps(source, output):
    folder = textures.Folder(output, {}, "tree materials", 0)
    for name, prefix in (("canopy_leaves", "jacaranda_tree_leaves"),
                         ("canopy_needles", "fir_tree_01_twig")):
        with Image.open(source / f"{prefix}_diff_1k.jpg") as color, Image.open(source / f"{prefix}_alpha_1k.jpg") as mask:
            if color.size != mask.size:
                raise ValueError(f"Mismatched coverage for {prefix}")
            color.putalpha(mask.convert("L"))
            packed = io.BytesIO()
            color.save(packed, format="PNG")
        # Same coverage cutoff as pigment() in canopy.slang.
        folder.write(name + ".dds", textures.COLOUR, textures.colour(packed.getvalue(), 0.5))
    bark = (source / "bark_willow_diff_1k.jpg").read_bytes()
    bumps = (source / "bark_willow_nor_gl_1k.jpg").read_bytes()
    folder.write("canopy_bark.dds", textures.COLOUR, textures.colour(bark, None))
    folder.write("canopy_normal.dds", textures.NORMAL, textures.normal(bumps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Directory containing the six 1K JPEG maps")
    parser.add_argument("--output", type=Path, default=Path("assets/terrain"))
    args = parser.parse_args()
    compile_maps(args.source, args.output)
