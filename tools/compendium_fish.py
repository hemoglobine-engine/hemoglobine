"""Compare a fish export to BEAST-10, using the archive's rotation and segment code."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack


def check_wave(data, geometry, measure, hands):
    names, sites = data["bones"], data["sites"]
    rest, frames, n = data["rest"], data["frames"], data["spans"]
    if data["creature"] != "fish" or not data["loop"] or len(frames) != 3*n or any(data["travel"]):
        raise ValueError("Expect three complete in-place fish cycles")
    if data["clip"] not in ("swim", "thrash"):
        raise ValueError("Expected an ordinary or fast beat")
    rate = 1.5 if data["clip"] == "thrash" else 1
    failures = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failures.append(rule)

    def stations(row):
        return [row["sites"][sites.index("mouth")],
                *(row["joints"][names.index(s)] for s in ("trunk", "spine_1", "spine_2", "tail")),
                row["tips"][names.index("tail")]]

    check("RIG-5", data["limits"], "intervals and cones")
    check("P15", math.isclose(n/data["fps"], math.tau/rate, rel_tol=1e-6),
          f'{len(frames)} samples, {n/data["fps"]:.6f} s per beat')
    line = stations(rest)
    length = line[-1][2]-line[0][2]
    x = [(p[2]-line[0][2])/length for p in line]
    amp = [length*(.05-.13*u+.28*u**2)/2 for u in x]
    samples = [[] for _ in x]
    worst = [0.0]*len(x)
    height, stretch = 0.0, 0.0
    for i, f in enumerate(frames):
        points = stations(f)
        if not all(len(p) == 3 and all(map(math.isfinite, p)) for p in points):
            raise ValueError("Invalid playback coordinates")
        lateral = [a*math.sin(math.tau*u-rate*i/data["fps"]) for a, u in zip(amp, x)]
        target = (lateral[0], line[0][1], points[0][2])
        for j, p in enumerate(points):
            if j:
                segment = measure.sub(line[j], line[j-1])
                yaw = math.asin((lateral[j]-lateral[j-1])/segment[2])
                target = measure.add(target, measure.rotate(segment, (0, 1, 0), yaw))
                stretch = max(stretch, abs(math.dist(p, points[j-1])-measure.length(segment)))
            height = max(height, abs(p[1]-line[j][1]))
            worst[j] = max(worst[j], math.dist(p, target))
            samples[j].append(p[0])
    check("BEAST-10", max(worst) < .0001, "snout through tip errors mm " +
          " ".join(f"{1000*e:.6f}" for e in worst))
    check("BEAST-10", height < .0001 and stretch < .0001,
          f"vertical {height*1000:.6f} mm, stretch {stretch*1000:.6f} mm")
    # Compare adjacent peaks in their own windows so the first and
    # last stations, one full wavelength apart, are distinct in time.
    crests = [max(range(round((u+.25)*n), round((u+1.25)*n)),
                  key=signal.__getitem__) for u, signal in zip(x, samples)]
    check("BEAST-10", all(a < b for a, b in zip(crests, crests[1:])) and
          all(abs(c-(.75+u)*n) <= 1 for c, u in zip(crests, x)), f"crest frames {crests}")
    check("Q32", all(abs((max(s)-min(s))/2-a) < .0001 for a, s in zip(amp, samples)),
          f"mouth and tip half widths {1000*max(samples[0]):.4f}, {1000*max(samples[-1]):.4f} mm")
    trace = geometry["rest_and_samples"][1:]
    if geometry["attached"] != ["head", "trunk", "spine_1", "spine_2", "tail"] or len(trace) != len(frames):
        raise ValueError("Expected the five longitudinal capsules at every frame")
    closest = math.inf
    for row in trace:
        caps = row["capsules"]
        if len(caps) != 5 or not all(len(c) == 8 and all(map(math.isfinite, c)) for c in caps):
            raise ValueError("Missing capsule endpoints")
        for j, b in enumerate(caps):
            for a in caps[:max(0, j-1)]:
                gap = hands.segments(a[:3], a[4:7], b[:3], b[4:7]) - max(a[3], a[7]) - max(b[3], b[7])
                closest = min(closest, gap)
    check("UPPER-3", closest >= 0, f"nonadjacent capsule gap {1000*closest:.4f} mm")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("dumps", nargs="+", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import measure
        import check_hands
        bad = []
        for path in args.dumps:
            print(path)
            data = json.loads(path.read_bytes())
            geo = json.loads(path.with_suffix(".json.geometry").read_bytes())
            bad.extend(check_wave(data, geo, measure, check_hands))
            if args.faults:
                print("WORK-12 injected reverse wave, frozen tail and overlapping capsules")
                data["frames"].reverse()
                for f in data["frames"]:
                    f["tips"][data["bones"].index("tail")] = data["rest"]["tips"][data["bones"].index("tail")]
                caps = geo["rest_and_samples"][1]["capsules"]
                caps[-1] = caps[0]
                if not {"BEAST-10", "Q32", "UPPER-3"}.issubset(check_wave(data, geo, measure, check_hands)):
                    raise ValueError("Missed planted fault")
        return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
