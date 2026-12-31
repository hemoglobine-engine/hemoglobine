#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Where the pictures of two folders differ: picture_places.py BEFORE AFTER

Each line gives the rectangles in points of the window (two pixels each), as left, top, width and height, and the share of the pixels in all of them.
Differences nearer than 24 points to each other are one rectangle.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

CELL = 24  # pixels, no source


def rectangles(changed):
    """Joins the cells of a coarse grid that hold a changed pixel and touch each other."""
    rows, columns = (n // CELL + 1 for n in changed.shape)
    grid = {(r, c) for r in range(rows) for c in range(columns) if changed[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL].any()}
    while grid:
        group, waiting = set(), [grid.pop()]
        while waiting:
            r, c = waiting.pop()
            group.add((r, c))
            near = {(r + i, c + k) for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2)} & grid
            grid -= near
            waiting += near
        top, left = min(r for r, _ in group) * CELL, min(c for _, c in group) * CELL
        part = changed[top:(max(r for r, _ in group) + 1) * CELL, left:(max(c for _, c in group) + 1) * CELL]
        ys, xs = np.nonzero(part)
        yield (left + int(xs.min())) // 2, (top + int(ys.min())) // 2, (int(xs.max() - xs.min()) + 2) // 2, (int(ys.max() - ys.min()) + 2) // 2


def main():
    before, after = map(Path, sys.argv[1:3])
    for old in sorted(before.glob("*.png")):
        new = after / old.name
        if not new.exists():
            print(f"{old.stem}: missing after the change")
            continue
        a, b = (np.asarray(Image.open(path).convert("RGB"), int) for path in (old, new))
        if a.shape != b.shape:
            print(f"{old.stem}: another size, {b.shape[1]}x{b.shape[0]}")
            continue
        changed = np.abs(a - b).max(axis=2) > 0
        if changed.any():
            places = sorted(rectangles(changed), key=lambda own: -own[2] * own[3])
            print(f"{old.stem}: {100 * changed.mean():.3f} % of the pixels at " + ", ".join(f"{x},{y} {w}x{h}" for x, y, w, h in places[:6]) + (f" and {len(places) - 6} more" if len(places) > 6 else ""))
    for new in sorted(after.glob("*.png")):
        if not (before / new.name).exists():
            print(f"{new.stem}: only after the change")


if __name__ == "__main__":
    main()
