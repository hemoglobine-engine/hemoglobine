"""Measure chapter 12 on world-space poses exported by studio animal-motion."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack


def horse_row(chapter, gait):
    label = "Walk, horse" if gait == "walk" else "Trot, horse"
    row = next(line for line in chapter.splitlines() if line.startswith(f"| {label} |"))
    return tuple(map(float, row.split("|")[2:7]))


def slide(points, start, end):
    x, _, z = points[start]
    return max(math.hypot(px-x, pz-z) for px, _, pz in points[start:end+1])


def contact_error(expected, measured):
    """Pair all entry and exit edges on the loop, including across its seam."""
    size = len(measured)
    errors = []
    for landing in (False, True):
        def edges(flags):
            return [i for i, now in enumerate(flags) if now == landing and now != flags[i-1]]
        a, b = edges(expected), edges(measured)
        if len(a) != len(b) or not a:
            return size
        # Only cyclic shifts preserve the landing order.
        def distance(x, y):
            return min((x-y) % size, (y-x) % size)
        errors.append(min(max(distance(x, b[(i+k) % len(b)]) for i, x in enumerate(a)) for k in range(len(b))))
    return max(errors)


def time_checks(check, frames, bones, hip, fps, book):
    # GATE-10 and GATE-11 from check.py on all the bones of this rig.
    roots = [f["joints"][bones.index("pelvis")] for f in frames]
    jump = max(math.dist(x, y) for x, y in zip(roots, roots[1:]))
    check("TIME-4", jump <= .2 * hip, f"pelvis step {jump*1000:.3f} mm")
    fast = []
    for i in range(len(roots)):
        a, b = max(0, i-3), min(len(roots)-1, i+3)
        fast.append(math.dist(roots[a], roots[b]) * fps / (b-a))
    pops = []
    for index, bone in enumerate(bones):
        q = [book.sub(f["joints"][index], r) for f, r in zip(frames, roots)] if bone != "pelvis" else roots
        acc = [book.length(book.sub(book.add(a, c), book.mul(b, 2))) * fps**2 for a, b, c in zip(q, q[1:], q[2:])]
        for i in range(2, len(acc)-2):
            near = max(acc[max(0, i-6):i-1] + acc[i+2:i+7] + [1.0])
            if acc[i] > 5*near and acc[i]/fps > max(2.5, 1.5*fast[i+1]):
                pops.append((acc[i]/fps, i+1, bone))
    check("TIME-4", not pops, f"{len(pops)} pops, largest {max(pops, default=None)}")


def measure(data, chapter, book, gait, speed):
    results = []

    def check(rule, ok, detail):
        results.append((rule, ok, detail))

    n, fps, frames = data["spans"], data["fps"], data["frames"]
    if not data["loop"] or len(frames) != 3 * n or fps < 60 - 1e-4:
        raise ValueError("WORK-5 needs three complete strides sampled at 60 Hz or faster")
    bones, sites = data["bones"], data["sites"]
    for f in [data["rest"], *frames]:
        for key, names in (("joints", bones), ("tips", bones), ("sites", sites)):
            if len(f[key]) != len(names) or not all(len(p) == 3 and all(map(math.isfinite, p)) for p in f[key]):
                raise ValueError(f"Invalid {key} sample")
    period = n / fps
    rest = dict(zip(bones, data["rest"]["joints"]))
    hip = sum(rest[f"thigh_hind_{side}"][1] for side in "lr") / 2
    froude = speed**2 / (book.G * hip)
    check("BEAST-1", froude < .5 if gait == "walk" else .5 <= froude <= 3, f"Fr {froude:.4f}, {gait}")
    dx, dz, yaw = data["travel"]
    check("BEAST-3", (1 <= period <= 1.3 if gait == "walk" else .6 <= period <= .8)
          and math.isclose(-dz, speed * period, rel_tol=1e-6) and dx == yaw == 0,
          f"stride {period:.6f} s, {-dz:.4f} m, {-dz / period:.4f} m/s")
    check("RIG-5", data["limits"], "joint intervals and cones")
    pairs = data["proximity"]
    if len(pairs) != len(frames) or not all(math.isfinite(x["gap"]) and x["tested"] > 0 for x in pairs):
        raise ValueError("UPPER-3 needs capsule pairs for every frame")
    worst = min(range(len(pairs)), key=lambda i: pairs[i]["gap"])
    pair = pairs[worst]
    hits = sum(p["gap"] < 0 for p in pairs)
    check("UPPER-3", hits == 0, f'{hits} overlaps, minimum {1000*pair["gap"]:.3f} mm at {worst} {pair["first"]} and {pair["second"]}')
    time_checks(check, frames, bones, hip, fps, book)
    offsets = horse_row(chapter, gait)
    duty = offsets[-1]
    legs = ("hind_l", "hind_r", "front_l", "front_r")
    support = [f["bone"] for f in data["feet"]]
    if sorted(support) != sorted(f"hoof_{leg}" for leg in legs):
        raise ValueError("Need four distinct hoof chains")
    actual = {}
    for leg, offset in zip(legs, offsets):
        index = support.index(f"hoof_{leg}")
        intervals = [(c["from"] * fps, c["to"] * fps) for c in data["contacts"] if c["foot"] == index]
        # Prefer actual Clip.planted samples. Older exports only had the register.
        landed = round(offset * n, 8)
        lifted = round(duty * n, 8)
        expected = [round((i-landed) % n, 8) < lifted for i in range(len(frames))]
        planned = [any(a - 1e-4 <= i % n <= b + 1e-4 for a, b in intervals) for i in range(len(frames))]
        if "active" in data:
            planned = [frame[index] for frame in data["active"]]
        bad = sum(a != b for a, b in zip(expected, planned))
        check("BEAST-2", bad == 0, f"{leg} offset {offset}, duty {duty}, {bad} incorrect frames")
        down = [False] * len(frames)
        drift = peel = 0
        low = math.inf
        for name in data["feet"][index]["points"]:
            pos = [f["sites"][sites.index(name)] for f in frames]
            heights = [p[1] for p in pos]
            low = min(low, min(heights))
            for a, b in book.contacts(heights):
                for i in range(a, b+1):
                    down[i] = True
                end = max(a, b - math.ceil(.05 * n)) if name.startswith("toe") and b < len(frames)-1 else b
                drift = max(drift, slide(pos, a, end))
                peel = max(peel, slide(pos, a, b))
        actual[leg] = down
        # FEET-3 uses the unchanged contact reader and both ends of every plant.
        before, after = book.runs(expected), book.runs(down)
        delta = contact_error(expected, down)
        check("FEET-3", delta <= .03*n, f"{leg} error {delta} frames, {before} vs {after}")
        check("FEET-4", low >= -.01 * max(p[1] for p in data["rest"]["sites"]), f"{leg} low {low*1000:.3f} mm")
        check("FEET-1", drift <= book.SLIP and peel <= max(.030, -.03*dz),
              f"{leg} drift {drift*1000:.3f} mm, including release {peel*1000:.3f} mm")
        # BEAST-5. In engine coordinates forward is -Z. A forward knee
        # gives negative X in the cross product of consecutive limb vectors.
        chain = [bones.index(f"{name}_{leg}") for name in ("thigh", "shin", "cannon", "hoof")]
        sign = -1 if leg.startswith("hind") else 1
        wrong = 0
        folds = []
        for frame in frames:
            a, b, c, d = (frame["joints"][j] for j in chain)
            def bend(p, q, r):
                return (q[1]-p[1])*(r[2]-q[2]) - (q[2]-p[2])*(r[1]-q[1])
            wrong += sign*bend(a,b,c) <= 0 or sign*bend(b,c,d) > 1.e-6
            def magnitude(p, q, r):
                dot = (q[1]-p[1])*(r[1]-q[1]) + (q[2]-p[2])*(r[2]-q[2])
                return abs(math.atan2(bend(p, q, r), dot))
            folds.append((magnitude(a, b, c), magnitude(b, c, d)))
        check("BEAST-5", wrong == 0, f"{leg} {wrong} reversals")
        for a, b in book.runs([not v for v in expected]):
            if a == 0 or b == len(frames)-1:
                continue
            peaks = [max(range(a, b+1), key=lambda i: folds[i][k]) for k in (0, 1)]
            check("BEAST-5", a < peaks[1] < peaks[0] < b, f"{leg} swing {a}..{b}, distal then proximal {peaks[::-1]}")
    counts = [sum(pair) for pair in zip(*actual.values())]
    if gait == "walk":
        check("BEAST-2", set(counts) <= {2, 3}, f"{min(counts)} to {max(counts)} supports")
    else:
        flights = book.runs([not count for count in counts])
        check("BEAST-2", len(flights) == 6 and max(counts) == 2, f"{len(flights)} flight windows")
    limits = ((66, 79), (27, 36), (79, 117)) if gait == "walk" else ((56, 89), (47, 92), (61, 78))
    for part, (lo, hi) in zip(("pelvis", "chest", "head"), limits):
        ys = [f["joints"][bones.index(part)][1] for f in frames]
        for i in range(0, len(frames), n):
            y = ys[i:i+n]
            peaks = [k for k in range(n) if y[k-1] < y[k] >= y[(k+1) % n]]
            travel = 1000 * (max(y) - min(y))
            # BEAST-4: troughs at landing in walk and at mid-stance
            # in trot. Sampled extrema are within one frame of the plan.
            lows = [k for k in range(n) if y[k-1] > y[k] <= y[(k+1) % n]]
            start = duty / 2 if gait == "trot" else (offsets[2] if part == "chest" else 0)
            match = len(lows) == 2 and all(min(abs(((k/n - p + .5) % 1) - .5)*n for k in lows) <= 1.0001
                                          for p in (start, start+.5))
            check("BEAST-4", len(peaks) == 2 and match and lo - .001 <= travel <= hi + .001,
                  f"{part} stride {1+i//n} peaks {peaks}, lows {lows}, {travel:.3f} mm, expected {lo} to {hi}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--speed", type=float, required=True)
    parser.add_argument("--gait", choices=("walk", "trot"), required=True)
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("dump", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check
        chapter = next((code.parent/"chapters").glob("12-*.md")).read_text()
        data = json.loads(args.dump.read_bytes())
        def run(d):
            return measure(d, chapter, check, args.gait, args.speed)
        rows = run(data)
        for rule, ok, detail in rows:
            print("PASS" if ok else "FAIL", rule, detail)
        failed = sum(not ok for _, ok, _ in rows)
        print(f"{len(rows)} checks, {failed} FAIL")
        if args.faults:
            if failed:
                raise ValueError("WORK-12 needs a passing measurement before planting faults")
            for rule in ("BEAST-2", "FEET-1", "BEAST-4", "BEAST-5"):
                bad = copy.deepcopy(data)
                if rule == "BEAST-2":
                    bad["active"][0][0] = not bad["active"][0][0]
                elif rule == "FEET-1":
                    bad["frames"][1]["sites"][bad["sites"].index("heel_hind_l")][0] += 2*check.SLIP
                elif rule == "BEAST-4":
                    for f in bad["frames"]:
                        f["joints"][bad["bones"].index("head")][1] = 0
                else:
                    bad["frames"][0]["joints"][bad["bones"].index("shin_hind_l")][2] += 1
                if not any(key == rule and not ok for key, ok, detail in run(bad)):
                    raise ValueError(f"Undetected {rule} fault")
                print("WORK-12 caught", rule)
        return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
