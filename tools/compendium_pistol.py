"""Measure the detachable pistol magazine and its seating transform from project equipment."""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
PROP = ROOT / "assets/props/pistol_magazine.json"


def plus(a, b):
    return [x + y for x, y in zip(a, b)]


def minus(a, b):
    return [x - y for x, y in zip(a, b)]


def scale(a, factor):
    return [x * factor for x in a]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def rounded(a):
    return [round(x, 9) for x in a]


def body(path):
    # tools/models/levels.py write. Rigid BOD2 positions are
    # quantised on the three bounding intervals, then stored by axis.
    data = path.read_bytes()
    raw = zlib.decompress(data[72:])
    if data[:4] != b"BOD2" or len(raw) != struct.unpack_from("<I", data, 68)[0]:
        raise ValueError(f"Bad BOD2 header in {path}")
    lo, hi = struct.unpack_from("<3f", raw), struct.unpack_from("<3f", raw, 12)
    count, levels = struct.unpack_from("<2I", raw, 24)
    # wear.py builds these pieces in centimetres. A position step
    # of the magazine in any one axis is below 2 micrometres.
    axes = []
    for j in range(3):
        step = (hi[j] - lo[j]) * .01 / 65535
        if not 0 < step < .000002:
            raise ValueError("Unexpected model scale or precision")
        indices = struct.unpack_from(f"<{count}H", raw, 40 + 8 * levels + 2 * j * count)
        axes.append([round(lo[j] * .01 + step * k, 6) for k in indices])
    return sorted(set(zip(*axes)))


def measure(project):
    char = project / "character"
    item = json.loads((project / "assets/items.json").read_bytes())["weapons"]["pistol"]
    if item["shape"] != "pistol" or item["look"] != "makarov":
        raise ValueError("Expected the project pistol and its detachable box")
    parts = body(project / f"assets/models/wear_magazine_{item['look']}.body")
    if len(parts) != 16:
        raise ValueError("Expected two rigid prisms in the pistol magazine")
    # hero_looks.blood and gun_points.blood. Socket coordinates are
    # in centimetres, listed along and up. The third axis is right.
    script = (char / "sculpt/gun_points.blood").read_text()
    size = float(re.search(r"GUN_SCALE: f32 = ([\d.]+)", script)[1])

    def socket(name):
        forward, up, *right = item["mounts"][name]
        return scale([right[0] if right else 0, up, -forward], .01 * size)

    def grip(file, key):
        text = (char / file).read_text()
        vector = re.search(rf"const {key}: math.Vec3 = math.Vec3 \{{([^}}]*)\}}", text)[1]
        return [float(re.search(rf"{k}: ([-\d.]+)", vector)[1]) for k in "xyz"]

    # worn_gear.blood gun_in_hand adds this offset. place_magazine
    # subtracts the well from the held transform, so the well is the
    # origin of the moving box, not the centre or a finger target.
    shift = minus(grip("worn_gear.blood", "ENGINE_PISTOL_GRIP"),
                  grip("body_measures.blood", "PISTOL_GRIP"))
    origin = socket("mag")
    base = minus(socket("magBase"), origin)
    hold = minus(socket("magHold"), origin)
    widths = sorted(set(abs(p[0]) for p in parts))
    if len(widths) != 2:
        raise ValueError("Expected a widened footplate")
    shaft, plate = [[minus(p, origin) for p in parts if abs(p[0]) == w] for w in widths]
    # CHECK-7 accepts oriented boxes. Use the full support of each
    # prism in its local frame, enclosing all corners. The slot follows
    # the shaft edges. The plate is wider, with one bevel at its front.
    top = [p for p in shaft if p[1] == max(q[1] for q in shaft)]
    low = [p for p in shaft if p[1] == min(q[1] for q in shaft)]
    centre = lambda points: [sum(x) / len(points) for x in zip(*points)]
    slide = minus(centre(low), centre(top))
    direction = scale(slide, 1 / math.hypot(*slide))
    flat = [0, direction[2], -direction[1]]
    if math.hypot(*centre(top)) > 1.e-6 or abs(base[1] - min(p[1] for p in plate)) > 1.e-6:
        raise ValueError("The project sockets have moved away from the loaded piece")

    def shape(corners, along, normal, radius):
        c = centre(corners)
        half = max(abs(dot(minus(p, c), along)) for p in corners)
        across = max(abs(dot(minus(p, c), normal)) for p in corners)
        return {"from": rounded(minus(c, scale(along, half))), "to": rounded(plus(c, scale(along, half))),
                "radius": radius, "flat": rounded(scale(normal, across))}

    # Pinch at the bottom edge, on the actual magBase plane. The
    # magHold mount is below the material and cannot be a contact.
    y = [p[1] for p in plate]
    z = [p[2] for p in plate]
    cut = [(0, (min(y) + max(y)) / 2, d) for d in (min(z), max(z))]
    foot = {"from": rounded(cut[0]), "to": rounded(cut[1]), "radius": widths[1],
            "flat": rounded([0, (max(y) - min(y)) / 2, 0])}
    print(f"RIG-8: {len(parts)} measured corners. Plate {2000 * widths[1]:.3f} × "
          f"{1000 * (max(y) - min(y)):.3f} mm. Hold site below it by {1000 * (min(y) - hold[1]):.3f} mm.")
    return {"name": "pistol_magazine", "shapes": [foot, shape(shaft, direction, flat, widths[0])],
            "points": [{"name": key, "at": rounded(p)} for key, p in (
                ("well", plus(origin, shift)), ("lug", [0, 0, 0]), ("base", base),
                ("magHold", hold), ("shaft_bottom", slide))]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--write", action="store_true", help="Refresh only the measured prop")
    args = parser.parse_args()
    result = measure(args.project)
    if args.write:
        PROP.write_text(json.dumps(result, indent=2) + "\n")
    if json.loads(PROP.read_bytes()) != result:
        raise ValueError(f"{PROP} differs from the measured magazine")


if __name__ == "__main__":
    main()
