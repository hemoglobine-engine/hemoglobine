#!/usr/bin/env -S uv run -q --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Check the pictures and light readings of Flooded Ruin's --measure --fire."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image


# Distances in metres, except for the two fractions of the measured height.
FLAME_LEFT = 1.0  # no source
FLAME_RIGHT = 1.5  # no source
FLAME_TOP = 1.6  # no source
UPPER_BOTTOM = 0.5  # no source
SMOKE_HALF_WIDTH = 1.0  # no source
SMOKE_TOP = 2.0  # no source
COLUMN_HALF_WIDTH = 1.5  # no source
FAR_DISTANCE = 2.0  # no source
GROUND_HALF_WIDTH = 1.5  # no source
GROUND_DROP = 0.05  # no source

BRIGHTER = 0.10  # no source
PART_DIAMETER = 0.1  # no source
FLAME_AREA = 0.25  # no source
CURL_SHARE = 0.15  # no source
SPLIT_PARTS = 2  # no source
SPLIT_FRAMES = 3  # no source
BEND_LOW = 0.5  # no source
BEND_HIGH = 2.0  # no source
SMOKE_SHARE = 0.02  # no source
EMBER_PIXELS = 20  # no source
SHIMMER_PIXELS = 50  # no source
SWING_SHARE = 0.5  # no source
CORRELATION = 0.8  # no source
CHANNEL_DELTA = 2  # tools/compare_pictures.py:29


def lum(picture):
    # shaders/flat_renderer_film.slang:94
    return (0.2126 * picture[..., 0] + 0.7152 * picture[..., 1] + 0.0722 * picture[..., 2]) / 255


def changed(a, b):
    return (np.abs(a - b) > CHANNEL_DELTA).any(axis=2)


def parts(mask, minimum):
    """Count components with eight-way connectivity, marking pixels on entry."""
    pending = np.pad(mask, 1)
    count = 0
    for y, x in zip(*np.nonzero(pending)):
        if not pending[y, x]:
            continue
        stack = [(int(y), int(x))]
        pending[y, x] = False
        size = 0
        while stack:
            row, col = stack.pop()
            size += 1
            for j in range(row - 1, row + 2):
                for i in range(col - 1, col + 2):
                    if pending[j, i]:
                        pending[j, i] = False
                        stack.append((j, i))
        count += size >= minimum
    return count


def xor_share(a, b):
    union = np.count_nonzero(a | b)
    return np.count_nonzero(a ^ b) / union if union else 0.0


def check(folder):
    data = json.loads((folder / "fire.json").read_text())
    width, height = data["width"], data["height"]
    bx, by, ppm = data["base_x"], data["base_y"], data["pixels_per_meter"]
    diameter, length = data["diameter"], data["height_m"]

    def picture(name, frame):
        with Image.open(folder / f"{name}_{frame:03d}.png") as image:
            # Signed channels allow a difference in either direction.
            return np.asarray(image.convert("RGB"), dtype=np.int16)

    def span(lo, hi, extent):
        return slice(max(0, min(extent, math.ceil(lo))), max(0, min(extent, math.floor(hi) + 1)))

    def box(left, right, top, bottom):
        return span(top, bottom, height), span(bx - left * ppm, bx + right * ppm, width)

    top = by - FLAME_TOP * length * ppm
    flame = box(FLAME_LEFT, FLAME_RIGHT, top, by)
    upper = box(FLAME_LEFT, FLAME_RIGHT, top, by - UPPER_BOTTOM * length * ppm)
    smoke = box(SMOKE_HALF_WIDTH, SMOKE_HALF_WIDTH, by - SMOKE_TOP * ppm, top)
    column = box(COLUMN_HALF_WIDTH, COLUMN_HALF_WIDTH, 0, by)
    far = np.abs(np.arange(width) - bx) > FAR_DISTANCE * ppm
    ground = box(GROUND_HALF_WIDTH, GROUND_HALF_WIDTH, by + GROUND_DROP * ppm, height)
    minimum = (PART_DIAMETER * diameter * ppm) ** 2
    areas, curls, controls, ground_light = [], [], [], []
    centres = {"calm": [], "steady": [], "wind": []}
    split = 0
    for frame in data["frames"]:
        base = picture("none", frame)
        ground_light.append(lum(base[ground]).mean())
        reference = lum(base[flame])
        masks = {}
        for name, positions in centres.items():
            mask = lum(picture(name, frame)[flame]) - reference > BRIGHTER
            masks[name] = mask
            # The upper and flame boxes share the same top and horizontal extent.
            x = np.nonzero(mask[:max(0, upper[0].stop - flame[0].start)])[1]
            if x.size:
                positions.append(x.mean() + flame[1].start)
        areas.append(np.count_nonzero(masks["calm"]))
        curls.append(xor_share(masks["calm"], masks["steady"]))
        controls.append(xor_share(masks["steady"], masks["steady"]))
        split += parts(masks["calm"], minimum) >= SPLIT_PARTS

    outcomes = []

    def report(name, ok, values):
        outcomes.append(ok)
        print("PASS" if ok else "FAIL", name, values)

    area, required = np.mean(areas), FLAME_AREA * diameter * length * ppm**2
    report("D7 flames", area >= required, f"mean pixels {area:.6g} >= {required:.6g}")

    curl = np.mean(curls)
    calm_sd, steady_sd = (np.std(centres[n]) if centres[n] else math.nan for n in ("calm", "steady"))
    report("D8 curl", curl >= CURL_SHARE and calm_sd > steady_sd,
           f"xor/union {curl:.6g} >= {CURL_SHARE}, centre SD calm {calm_sd:.6g} > steady {steady_sd:.6g}")
    report("D9 split", split >= SPLIT_FRAMES,
           f"frames {split} >= {SPLIT_FRAMES}, parts >= {SPLIT_PARTS}, pixels per part >= {minimum:.6g}")

    def bend(name, control=False):
        mean = np.mean(centres[name]) if centres[name] else math.nan
        calm = np.mean(centres["calm"]) if centres["calm"] else math.nan
        shift = mean - calm
        want = data["bend_shift"] * ppm
        lo, hi = BEND_LOW * want, BEND_HIGH * want
        offset = data["light_wind_offset"]
        ok = lo <= shift <= hi and offset > 0
        report("control bend" if control else "D10 wind bend", not ok if control else ok,
               f"{name} {mean:.6g}, calm {calm:.6g}, shift {shift:.6g} px, want {want:.6g}, "
               f"range [{lo:.6g}, {hi:.6g}], light offset {offset:.6g} m > 0")

    bend("wind")
    last = data["frames"][-1]
    base = picture("none", last)
    smoke_change = changed(picture("only_smoke", last)[smoke], base[smoke])
    share = smoke_change.mean() if smoke_change.size else math.nan
    report("D11 smoke", share >= SMOKE_SHARE, f"changed {share:.6%} >= {SMOKE_SHARE:.0%}")
    sparks = np.count_nonzero(lum(picture("only_embers", last)[column]) - lum(base[column]) > BRIGHTER)
    report("D12 embers", sparks >= EMBER_PIXELS, f"pixels {sparks} >= {EMBER_PIXELS}, luminance gain > {BRIGHTER}")
    change = changed(picture("only_shimmer", last), base)
    inside, outside = np.count_nonzero(change[column]), np.count_nonzero(change[:, far])
    report("D13 heat shimmer", inside >= SHIMMER_PIXELS and outside == 0,
           f"column {inside} >= {SHIMMER_PIXELS}, far {outside} = 0")
    light = data["light_calm"]
    low, high = min(light), max(light)
    swing = SWING_SHARE * data["light_swing"]
    corr = np.corrcoef(light, ground_light)[0, 1] if np.ptp(light) and np.ptp(ground_light) else math.nan
    report("D14 flickering light", low <= 1 - swing and high >= 1 + swing and corr >= CORRELATION,
           f"min {low:.6g} <= {1 - swing:.6g}, max {high:.6g} >= {1 + swing:.6g}, r {corr:.6g} >= {CORRELATION}")

    again = changed(picture("none_again", last), base)
    total = np.count_nonzero(again)
    report("control same run", total == 0, f"changed {total} = 0, channel delta > {CHANNEL_DELTA}")
    bend("calm", control=True)
    zero_curl = np.mean(controls)
    report("control curl", zero_curl < CURL_SHARE, f"steady xor/union {zero_curl:.6g} < {CURL_SHARE}")
    zero_shimmer = np.count_nonzero(again[column])
    report("control shimmer", zero_shimmer < SHIMMER_PIXELS, f"column {zero_shimmer} < {SHIMMER_PIXELS}")
    return 0 if all(outcomes) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, metavar="FOLDER")
    raise SystemExit(check(parser.parse_args().folder))
