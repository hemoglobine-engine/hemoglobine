#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Compares the pictures of two folders by name: tools/compare_pictures.py BEFORE AFTER

Each line gives the mean and the largest difference of a channel from 0 to 255, and the share of pixels that differ by more than 2.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def main():
    before, after = Path(sys.argv[1]), Path(sys.argv[2])
    for old in sorted(before.glob("*.png")):
        new = after / old.name
        if not new.exists():
            print(f"{old.stem}: no picture after the change")
            continue
        a, b = (np.asarray(Image.open(path).convert("RGB"), int) for path in (old, new))
        if a.shape != b.shape:
            print(f"{old.stem}: the size changed from {a.shape[1]}x{a.shape[0]} to {b.shape[1]}x{b.shape[0]}")
            continue
        difference = np.abs(a - b)
        share = 100 * (difference.max(axis=2) > 2).mean()
        print(f"{old.stem}: mean {difference.mean():.3f}, largest {difference.max()}, {share:.2f} % of the pixels")


if __name__ == "__main__":
    main()
