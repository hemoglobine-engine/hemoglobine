"""Audit UPPER-14 ordering, FEET-1, UPPER-16 and return to the base pose."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import time_checks
from compendium_quiet import margin


def audit(data, book, walk):
    frames, rate = data["frames"], data["fps"]
    sites, bones = data["sites"], data["bones"]
    if data["creature"] != "bear" or data["loop"] or len(frames) != data["spans"]+1 or any(data["travel"]):
        raise ValueError("Expected the full nonlooping animal reaction")
    axis = {"flinch_back": (0, 0, 1), "flinch_forward": (0, 0, -1), "flinch_left": (-1, 0, 0)}[data["clip"]]
    failures = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failures.append(rule)

    check("UPPER-14", .3 <= data["spans"]/rate <= .5 and
          any(x["name"] == "hit" and x["time"] == 0 for x in data["events"]), "U33 duration and hit")
    check("RIG-5", data["limits"], "intervals and cones")
    pairs = data["proximity"]
    check("UPPER-3", len(frames) == len(pairs) and all(
        p["tested"] > 0 and math.isfinite(p["gap"]) and p["gap"] >= 0 for p in pairs),
        f'minimum {1000*min(p["gap"] for p in pairs):.4f} mm')
    time_checks(check, frames, bones, data["rest"]["joints"][0][1], rate, book)

    def track(name):
        if name in sites:
            return [f["sites"][sites.index(name)] for f in frames]
        return [f["joints"][bones.index(name)] for f in frames]

    def onset(points):
        return next((i for i, (a, b) in enumerate(zip(points, points[1:]), 1)
                     if math.dist(a, b)*rate > .1), len(frames))

    mark = track("brisket")
    travel = [sum((a-b)*c for a, b, c in zip(p, mark[0], axis)) for p in mark]
    first, left, right, head = [onset(track(j)) for j in ("brisket", "lowerarm_l", "lowerarm_r", "head")]
    check("UPPER-14", first < min(left, right) and max(left, right) < head < len(frames),
          f"chest {first}, elbows {left} {right}, head {head}")
    check("UPPER-14", first < len(frames) and travel[first] > 0,
          f"brisket along hit {1000*max(travel):.4f} mm")
    points = [sites.index(s) for foot in data["feet"] for s in foot["points"]]
    if len(data["feet"]) != 4 or not points:
        raise ValueError("Expected all bear prints")
    planted = len(data["active"]) == len(frames) and all(f == [True]*4 for f in data["active"])
    drift, floor, speed = 0, 0, 0
    for i in points:
        sample = track(sites[i])
        floor = max(floor, max(abs(p[1]) for p in sample))
        drift = max(drift, max(math.dist(p, sample[0]) for p in sample))
        speed = max(speed, max(math.dist(p, q)*rate for p, q in zip(sample, sample[1:])))
        planted &= book.contacts([p[1] for p in sample]) == [(0, len(frames)-1)]
    check("FEET-1", drift <= .005, f"drift {drift*1000:.5f} mm")
    check("FEET-3", planted, f"four supports, max floor error {floor*1000:.5f} mm")
    check("UPPER-14", speed <= .1, f"sole speed {speed:.5f} m/s")
    support = min(margin([f["sites"][i] for i in points], f["com"]) for f in frames)
    check("UPPER-16", support > 0, f"minimum margin {support*1000:.4f} mm")
    if not data["over"]:
        # UPPER-14 / POSE-5. Resolve the angular excursion at the
        # brisket directly from its played lever. Compare its whole
        # curve with walk.smooth, including the interpolated poses.
        j = bones.index("chest")
        rays = [book.sub(p, f["joints"][j]) for f, p in zip(frames, mark)]
        t = round(2*rate/24)
        k = book.cross(rays[0], rays[t])
        k = book.mul(k, 1/max(1.e-12, book.length(k)))
        def angle(ray):
            x = book.dot(ray, rays[0])-book.dot(k, ray)*book.dot(k, rays[0])
            return math.atan2(book.dot(k, book.cross(rays[0], ray)), x)
        peak = angle(rays[t])
        def recoil(s):
            return walk.smooth(s/(2/24)) if s < 2/24 else 1-walk.smooth((s-2/24)/(.4-4/24))
        deviation = max(math.dist(v, book.rotate(rays[0], k, peak*recoil(i/rate)))
                        for i, v in enumerate(rays))
        check("POSE-5", deviation < .001, f"brisket curve discrepancy {1000*deviation:.6f} mm")
        residual = max(math.dist(a, b) for k in ("joints", "sites", "tips")
                       for a, b in zip(frames[0][k], frames[-1][k]))
        check("UPPER-14", residual < .0001, f"residual {1000*residual:.6f} mm")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("dumps", nargs="+", type=Path)
    args = parser.parse_args()
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check
        import walk
        for path in args.dumps:
            print(path)
            data = json.loads(path.read_bytes())
            failed.extend(audit(data, check, walk))
            if args.faults and not data["over"]:
                print("WORK-12 frozen head, slipping support and shifted hit")
                frames = data["frames"]
                head = data["bones"].index("head")
                pad = data["sites"].index(data["feet"][0]["points"][0])
                mark = data["sites"].index("brisket")
                for row in frames:
                    row["joints"][head] = frames[0]["joints"][head]
                frames[len(frames)//2]["sites"][pad][0] += .01
                frames[len(frames)//2]["sites"][mark][0] += .01
                if not {"UPPER-14", "FEET-1", "POSE-5"}.issubset(audit(data, check, walk)):
                    raise ValueError("Missed planted reaction fault")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
