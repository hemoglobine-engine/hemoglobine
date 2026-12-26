"""Compare standing quadrupeds to UPPER-6/7, every foot site and the support polygon."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import time_checks


def turn(a, b, c):
    return (b[0]-a[0])*(c[2]-a[2]) - (b[2]-a[2])*(c[0]-a[0])


def margin(points, centre):
    def chain(seq):
        side = []
        for p in seq:
            while len(side) > 1 and turn(side[-2], side[-1], p) <= 0:
                side.pop()
            side.append(p)
        return side[:-1]

    points.sort(key=lambda p: (p[0], p[2]))
    hull = chain(points) + chain(reversed(points))
    if len(hull) < 3:
        raise ValueError("No support polygon")
    return min(turn(a, b, centre)/math.hypot(a[0]-b[0], a[2]-b[2])
               for a, b in zip(hull, hull[1:]+hull[:1]))


def measure(data, book, walk):
    failed = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)

    bones, sites, rest = data["bones"], data["sites"], data["rest"]
    frames, n, fps = data["frames"], data["spans"], data["fps"]
    if not (data["loop"] and len(frames) == 3*n and math.isclose(n/fps, 60, abs_tol=1e-5)
            and fps >= 60-1e-4 and not any(data["travel"])):
        raise ValueError("WORK-5 requires three stationary one-minute loops at >=60 Hz")
    for f in [rest, *frames]:
        for k, names in (("joints", bones), ("tips", bones), ("sites", sites)):
            if len(f[k]) != len(names):
                raise ValueError(k)
        for p in [*f["joints"], *f["tips"], *f["sites"], f["com"]]:
            if len(p) != 3 or not all(map(math.isfinite, p)):
                raise ValueError("Invalid pose")
    check("RIG-5", data["limits"], "intervals and cones")
    pairs = data["proximity"]
    check("UPPER-3", len(pairs) == len(frames) and all(
        p["tested"] > 0 and math.isfinite(p["gap"]) and p["gap"] >= 0 for p in pairs),
        f'minimum gap {1000*min(p["gap"] for p in pairs):.5f} mm')
    time_checks(check, frames, bones, rest["joints"][0][1], fps, book)
    feet = data["feet"]
    if len({foot["bone"] for foot in feet}) != 4:
        raise ValueError("Expected four print records")
    check("FEET-3", len(data["active"]) == len(frames) and
          all(row == [True]*4 for row in data["active"]), "four continuous plants")
    points, ankles = [], []
    for foot in feet:
        indices = [sites.index(name) for name in foot["points"]]
        points.extend(indices)
        j = bones.index(foot["bone"])
        ankles.append(rest["joints"][j][0])
        slip = max(math.dist(f["joints"][j], rest["joints"][j]) for f in frames)
        for k in indices:
            heights = [f["sites"][k][1] for f in frames]
            if book.contacts(heights) != [(0, len(frames)-1)]:
                check("FEET-3", False, sites[k])
            slip = max(slip, max(math.dist(f["sites"][k], rest["sites"][k]) for f in frames))
        check("FEET-1", slip < .00005, f'{foot["bone"]} ankle and sole max {1000*slip:.6f} mm')
    balance = min(margin([f["sites"][i] for i in points], f["com"]) for f in frames)
    check("UPPER-16", balance > 0, f"minimum margin {1000*balance:.3f} mm")
    # UPPER-7, U12. The widest pair gives a conservative load transfer.
    track = max(ankles)-min(ankles)
    holds = n//6
    load = min((1 if k%2 == 0 else -1)*(frames[k*holds+i]["com"][0] -
               frames[(k-1)*holds+i]["com"][0])/track
               for k in range(1, 18) for i in range(holds//4, holds))
    check("UPPER-7", load > .1, f"minimum transfer over 7.5 s holds {100*load:.4f}%")
    head = bones.index("head")
    peak = max(math.dist(a, b)*fps for f, g in zip(frames, frames[1:])
               for key in ("joints", "tips", "sites") for a, b in zip(f[key], g[key]))
    # Compare the entire half-second window, including turning points.
    width = round(fps/2)
    moving = all(f["joints"][head] != g["joints"][head] or
                 f["joints"][head] != frames[i+width//2]["joints"][head]
                 for i, (f, g) in enumerate(zip(frames, frames[width:])))
    check("UPPER-7", peak <= .1 and moving, f"peak {peak:.6f} m/s, head moves {moving}")
    rib = bones.index("spine_04" if data["creature"] == "dog" else "chest")
    drop = rest["joints"][head][1] - frames[0]["joints"][head][1]
    marks = [("sites", sites.index("belly"), .005), ("joints", rib, .003),
             ("sites", sites.index("chest"), .002), ("joints", head, 0)]
    err = [0.0]*5
    for i, f in enumerate(frames):
        t = i*60/n
        for k, (key, j, size) in enumerate(marks):
            p = (t - .04*k)*16/60 % 1
            amount = size*walk.smooth(p/.41 if p < .41 else (1-p)/.59)
            err[k] = max(err[k], abs(rest[key][j][1]-drop-amount-f[key][j][1]))
            if k == 1:
                z = rest[key][j][2] - amount - .01*math.sin(math.tau*.6*t)
                err[4] = max(err[4], abs(f[key][j][2]-z))
    check("UPPER-6/7", max(err) < .00005, f"{len(frames)} poses, max belly/ribs/chest/head/sway mm " +
          " ".join(f"{1000*x:.6f}" for x in err))
    if data["creature"] == "dog":
        for k in range(1, 5):
            j = bones.index(f"tail_{k:02d}")
            length = math.dist(rest["joints"][j], rest["tips"][j])
            gap = max(abs(math.dist(f["joints"][j], f["tips"][j])/length-1) for f in frames)
            check("BEAST-12", gap <= .01, f"{bones[j]} worst length change {100*gap:.6f}%")
    return bool(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("dumps", type=Path, nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check
        import walk
        bad = False
        for path in args.dumps:
            print(path)
            bad |= measure(json.loads(path.read_bytes()), check, walk)
        return bad


if __name__ == "__main__":
    sys.exit(main())
