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
    coil = data["clip"] == "coil"
    if data["clip"] not in ("swim", "thrash", "coil"):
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
        phase = math.pi/2 if coil else rate*i/data["fps"]
        lateral = [a*math.sin(math.tau*u-phase) for a, u in zip(amp, x)]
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
    if coil:
        check("POSE-1", all(max(s)-min(s) < .0001 for s in samples) and
              max(samples[0]) < 0 < min(samples[2]) and max(samples[-1]) < 0,
              "fixed BEAST-10 common extreme, middle opposite")
    else:
        # Compare adjacent peaks in their own windows so the first and
        # last stations, one full wavelength apart, are distinct in time.
        crests = [max(range(round((u+.25)*n), round((u+1.25)*n)),
                      key=signal.__getitem__) for u, signal in zip(x, samples)]
        check("BEAST-10", all(a < b for a, b in zip(crests, crests[1:])) and
              all(abs(c-(.75+u)*n) <= 1 for c, u in zip(crests, x)), f"crest frames {crests}")
        check("Q32", all(abs((max(s)-min(s))/2-a) < .0001 for a, s in zip(amp, samples)),
              f"mouth and tip half widths {1000*max(samples[0]):.4f}, {1000*max(samples[-1]):.4f} mm")
    if any(abs(row["turns"][geometry["names"].index("jaw.flex")]) > 1e-6
           for row in geometry["rest_and_samples"]):
        check("RIG-5", False, "unexpected jaw movement")
    return failures + clearance(geometry, frames, hands)


def clearance(geometry, frames, hands):
    bad = []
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
    print("PASS" if closest >= 0 else "FAIL", f"UPPER-3 nonadjacent capsule gap {1000*closest:.4f} mm")
    if closest < 0:
        bad.append("UPPER-3")
    return bad


def posture(data, geometry, measure, hands, walk):
    rest, frames, n = data["rest"], data["frames"], data["spans"]
    mode = data["clip"]
    if data["creature"] != "fish" or not data["loop"] or len(frames) != 3*n or any(data["travel"]):
        raise ValueError("Expected three periods without travel")
    rig = json.loads((Path(__file__).resolve().parents[1]/"assets/skeletons/fish.json").read_bytes())
    jaw = next(b for b in rig["bones"] if b["name"] == "jaw")
    stop = math.radians(jaw["flex"][1])
    bones = data["bones"]
    root, head, chin = [bones.index(b) for b in ("trunk", "head", "jaw")]
    mouth = data["sites"].index("mouth")
    at = rest["sites"][mouth]
    offset = measure.sub(rest["joints"][root], at)
    hinge = measure.sub(rest["tips"][chin], rest["joints"][chin])
    expected = dict(zip(geometry["names"], geometry["rest_and_samples"][0]["turns"], strict=True))
    if mode == "hang":
        expected["trunk.y"] = at[1] - measure.length(offset)
        expected["trunk.z"] = at[2]
        expected["trunk.flex"] = -math.pi/2
        expected["head.flex"] = -math.atan2(offset[1], offset[2])
    duration = 60/38 if mode == "gasp" else 10
    worst = demand = drift = 0
    for i, (frame, row) in enumerate(zip(frames, geometry["rest_and_samples"][1:], strict=True)):
        if mode == "gasp":
            phase = (i % n)/n
            demand = stop*walk.smooth(phase/.52 if phase < .52 else (1-phase)/.48)
            arc = measure.rotate(hinge, (-1,0,0), demand)
            goal = measure.add(rest["joints"][chin], arc)
            drift = max(drift, math.dist(goal, frame["tips"][chin]))
        if mode == "hang":
            points = [frame["sites"][mouth], *(frame["joints"][bones.index(b)] for b in
                      ("trunk","spine_1","spine_2","tail")), frame["tips"][bones.index("tail")]]
            drift = max(drift, math.dist(points[0], at), *(math.hypot(x-at[0], z-at[2]) for x, _, z in points))
            if any(a[1] <= b[1] for a, b in zip(points, points[1:])):
                raise ValueError("Chain not hanging in gravity")
        else:
            for field in ("joints", "tips", "sites"):
                for k, (x, y) in enumerate(zip(frame[field], rest[field], strict=True)):
                    if mode != "gasp" or field != "tips" or k != chin:
                        drift = max(drift, math.dist(x, y))
        expected["jaw.flex"] = demand
        for key, value in zip(geometry["names"], row["turns"], strict=True):
            if not math.isfinite(value):
                raise ValueError("Nonfinite pose")
            # Convert the hinge error to tip displacement before the FEET-7 comparison.
            e = abs(expected[key]-value)
            worst = max(worst, e*measure.length(hinge) if key == "jaw.flex" else e)
    errors = []
    def report(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            errors.append(rule)
    report("RIG-5", data["limits"], "intervals and cones")
    report("TIME-13", math.isclose(n/data["fps"], duration, rel_tol=1e-6) and data["fps"] >= 60,
           f'{len(frames)} samples, {n/data["fps"]:.6f} s')
    report("WORK-3", worst < .0001, f"all {len(expected)} coordinates, max error {worst:.8f}")
    report({"gasp":"UPPER-6", "hang":"BEAST-12", "still":"POSE-1"}[mode],
           drift < .0001, f"worst endpoint error {drift*1000:.6f} mm")
    return errors + clearance(geometry, frames, hands)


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
        import walk
        import check_hands
        bad = []
        for path in args.dumps:
            print(path)
            data = json.loads(path.read_bytes())
            geo = json.loads(path.with_suffix(".json.geometry").read_bytes())
            if data["clip"] in ("still", "gasp", "hang"):
                bad.extend(posture(data, geo, measure, check_hands, walk))
                if args.faults:
                    print("WORK-12 changed tail joint")
                    geo["rest_and_samples"][1]["turns"][-1] += .1
                    if "WORK-3" not in posture(data, geo, measure, check_hands, walk):
                        raise ValueError("Missed joint displacement")
                continue
            bad.extend(check_wave(data, geo, measure, check_hands))
            if data["clip"] == "coil":
                if args.faults:
                    data["frames"][0]["tips"][data["bones"].index("tail")][0] += .1
                    if "POSE-1" not in check_wave(data, geo, measure, check_hands):
                        raise ValueError("Missed coil fault")
                continue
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
