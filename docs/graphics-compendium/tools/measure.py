# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow"]
# ///
"""Measures the tones of an 8-bit SDR capture, or takes the recorded tones of a study, and tests them against limits.

--study needs no package. A capture needs NumPy and Pillow: `uv run` gets them.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("p10", "p50", "p90", "spread", "dark_pct", "bright_pct")


def measure(path):
    try:
        import numpy as np
        from PIL import Image
    except ImportError as error:
        raise ValueError(f"A capture needs NumPy and Pillow. Start this tool with `uv run`. ({error})") from error
    with Image.open(path) as image:
        is_opaque = image.mode == "RGB" or image.mode == "RGBA" and image.getextrema()[3] == (255, 255)
        if not is_opaque or image.getexif().get(274, 1) != 1:
            raise ValueError("The capture must be an upright, opaque RGB picture in SDR sRGB.")
        pixels = np.asarray(image)[:, :, :3]
    height, width, _ = pixels.shape
    if min(height, width) < 16:
        raise ValueError("The capture is too small.")
    # Without most of the interface at the edges.
    middle = pixels[round(height * 0.15):round(height * 0.85), round(width * 0.05):round(width * 0.95)]
    luma = middle @ [0.2126, 0.7152, 0.0722]
    p10, p50, p90 = [round(float(value)) for value in np.percentile(luma, [10, 50, 90])]
    dark, bright = [round(float(100 * share.mean()), 2) for share in (luma < 8, luma >= 247)]
    return dict(zip(NAMES, (p10, p50, p90, p90 - p10, dark, bright)))


def recorded(study):
    with (ROOT / "data/measurements.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if int(row["id"]) == study:
                return {name: float(row[name]) if name.endswith("_pct") else int(row[name]) for name in NAMES}
    raise ValueError(f"There is no study {study}.")


def failures(tones, limits):
    if not isinstance(limits, dict) or not limits:
        raise ValueError("The file of limits is empty or not an object.")
    failed = []
    for name, ends in limits.items():
        if name not in tones or not isinstance(ends, list) or len(ends) != 2 or \
                not all(type(end) in (int, float) and math.isfinite(end) for end in ends) or ends[0] > ends[1]:
            raise ValueError(f"The limit {name!r} must be a known name with a range of two numbers.")
        if not ends[0] <= tones[name] <= ends[1]:
            failed.append([name, tones[name], ends])
    return failed


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("capture", nargs="?", type=Path)
    source.add_argument("--study", type=int, help="Take the recorded tones of this study")
    cli.add_argument("--compare", type=int, metavar="STUDY", help="Give the difference from the recorded tones of a study")
    cli.add_argument("--limits", type=Path, help="A JSON file with a range for each tested name")
    args = cli.parse_args()
    tones = measure(args.capture) if args.capture else recorded(args.study)
    result = {"source": str(args.capture) if args.capture else f"study {args.study}", "tones": tones}
    if args.compare is not None:
        other = recorded(args.compare)
        result["minus_study"] = args.compare
        result["difference"] = {name: round(tones[name] - other[name], 2) for name in NAMES}
    if args.limits:
        result["failures"] = failures(tones, json.loads(args.limits.read_text(encoding="utf-8")))
        result["gate"] = "FAIL" if result["failures"] else "PASS"
    print(json.dumps(result, indent=2))
    return int(bool(result.get("failures")))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
