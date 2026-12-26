"""Check BEAST-11 against the played wing sites, P16 joint signals and body geometry."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack


def wing_pairs(names):
    # The stock rigs only register foot collisions. Add every
    # nonadjacent pair involving either wing, including the opposite wing.
    for i, a in enumerate(names):
        for j, b in enumerate(names[:i]):
            if not any(x.startswith(("upperarm_", "lowerarm_", "hand_")) for x in (a, b)):
                continue
            if (a.startswith("upperarm_") and b == "pelvis" or
                    b.startswith("upperarm_") and a == "pelvis"):
                continue
            if a[-2:] == b[-2:] and (a.startswith("lowerarm_") and b.startswith(("hand_", "upperarm_"))
                                     or b.startswith("lowerarm_") and a.startswith(("hand_", "upperarm_"))):
                continue
            yield i, j


def wing_clearance(geometry, reference):
    # Use the greater radius of each tapered segment for a conservative
    # check. An axis-aligned box gives a lower bound before segments().
    names = geometry["attached"]
    pairs = list(wing_pairs(names))
    best = math.inf
    for k, row in enumerate(geometry["rest_and_samples"][1:]):
        caps = row["capsules"]
        if len(caps) != len(names) or not all(len(c) == 8 and all(map(math.isfinite, c)) for c in caps):
            raise ValueError("Invalid capsule export")
        bounds = [(tuple(min(a, b) for a, b in zip(c[:3], c[4:7])),
                   tuple(max(a, b) for a, b in zip(c[:3], c[4:7])), max(c[3], c[7])) for c in caps]
        for i, j in pairs:
            p, q, r = bounds[i]
            u, v, t = bounds[j]
            if any(max(p[h]-v[h], u[h]-q[h]) >= best+r+t for h in range(3)):
                continue
            a, b = caps[i], caps[j]
            gap = reference.segments(a[:3], a[4:7], b[:3], b[4:7])-r-t
            if gap < best:
                best, where = gap, (k, names[i], names[j])
    if not math.isfinite(best):
        raise ValueError("No wing geometry")
    return best, where


def compare(data, geometry, reference, bath=None):
    f, n = data["frames"], data["spans"]
    rows = geometry["rest_and_samples"][1:]
    if (not data["loop"] or len(f) != 3*n or n % 4 or len(rows) != len(f)
            or any(data["travel"]) or any(any(a) for a in data["active"]) or data["contacts"]):
        raise ValueError("Expected three in-place beats with no ground contact")
    glide = data["clip"] in ("glide", "wings_held")
    layer = data["clip"] in ("wings_held", "wings_beat")
    if not glide and data["clip"] not in ("flap", "wings_beat"):
        raise ValueError("Expected glide or flap")
    failed = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)

    check("BEAST-11", math.isclose(data["fps"]/n, 14, rel_tol=1.e-6),
          f'Q37 reference {data["fps"]/n:.6f} Hz, {len(f)} poses')
    check("RIG-5", data["limits"] and all(all(map(math.isfinite, p["turns"])) for p in rows),
          "intervals and cones")
    root = data["bones"].index("pelvis")
    lift = [s["joints"][root][1] for s in f]
    com = [s["com"][1] for s in f]
    if layer:
        folder = ANIMATION/data["creature"]
        slots = json.loads((folder/"states.json").read_bytes())["slots"]
        masks = json.loads((folder/"masks.json").read_bytes())["masks"]
        active = next(s["mask"] for s in slots if s["name"] == "wings")
        selected = next(m["bones"] for m in masks if m["name"] == active)
        if {b["bone"] for b in selected} != {"upperarm_l", "upperarm_r"}:
            raise ValueError("Wing slot no longer matches the two shoulder roots")
        held = [i for i, name in enumerate(geometry["names"])
                if not name.startswith(("upperarm_", "lowerarm_", "hand_"))]
        rest = geometry["rest_and_samples"][0]["turns"]
        error = max(abs(row["turns"][i]-rest[i]) for i in held for row in rows)
        check("P16", error == 0, f"non-wing channels, worst change {error}")
    else:
        check("RIG-10", max(com)-min(com) < .0001, f"vertical centre drift {1000*(max(com)-min(com)):.6f} mm")
    check("BEAST-11", max(lift) == min(lift) if glide or layer else
          all(lift[i+n//2] > lift[i] for i in range(0, 3*n, n)),
          f"trunk rise {1000*(lift[n//2]-lift[0]):.6f} mm")
    for side in "lr":
        arm, tip = data["bones"].index("upperarm_"+side), data["sites"].index("wing_tip_"+side)
        span = math.dist(data["rest"]["joints"][arm], data["rest"]["sites"][tip])
        reach = [math.dist(s["joints"][arm], s["sites"][tip])/span for s in f]
        rises = [s["sites"][tip][1]-s["joints"][arm][1] for s in f]
        angles = [math.degrees(math.asin(y/(r*span))) for y, r in zip(rises, reach)]
        trim = 0
        if layer and not glide and data["creature"] == "goose":
            if not bath or bath["clip"]!="bathe" or bath["creature"]!=data["creature"]:
                raise ValueError("The grounded layer needs --bath from the same goose")
            rig = json.loads((ANIMATION.parent/"skeletons/goose.json").read_bytes())
            radius = max(max(c["radius"]) for c in rig["capsules"] if c["bone"]=="hand_l")
            def required(row):
                pelvis = row["joints"][root]
                v = row["tips"][root]
                pitch = abs(math.atan2(v[2]-pelvis[2],v[1]-pelvis[1]))
                return 37+math.degrees(pitch-math.asin((row["joints"][arm][1]-radius)/span))
            trim = max(0,max(map(required,bath["frames"])))
            print(f"BEAST-11 required centre {trim:.6f} degrees")
        error = max(abs(x - (0 if glide else trim+37*math.cos(i*math.tau/n))) for i, x in enumerate(angles))
        check("BEAST-11", error < .01, f"{side} tip arc max error {error:.6f} degrees")
        spread = max(abs(r-1) for i, r in enumerate(reach) if glide or i % n <= n//2)
        check("BEAST-11", spread < 1.e-5, f"{side} spread error {100*spread:.6f}%")
        if not glide:
            ratios = [reach[i+3*n//4]/reach[i+n//4] for i in range(0, 3*n, n)]
            check("BEAST-11", all(.3-1.e-6 <= r <= .4+1.e-6 and r < .5 for r in ratios),
                  f"{side} mid up/down span {ratios[0]:.8f}")
        for bone, sign in (("lowerarm_", -1), ("hand_", 1)):
            j = geometry["names"].index(bone+side+".side")
            peak = rows[3*n//4]["turns"][j]
            err = max(math.degrees(abs(row["turns"][j] -
                      (0 if glide or i % n <= n//2 else peak*(1-math.cos(2*math.tau*i/n))/2)))
                      for i, row in enumerate(rows))
            check("P16", (glide or sign*peak > 0) and err < .01,
                  f"{bone}{side} spread signal max error {err:.6f} degrees")
    gap, where = wing_clearance(geometry, reference)
    check("UPPER-3", gap >= 0 and len(data["proximity"]) == len(f) and
          all(p["tested"] > 0 and p["gap"] >= 0 for p in data["proximity"]),
          f"wing gap {1000*gap:.5f} mm at {where}")
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--bath",type=Path)
    parser.add_argument("dumps", nargs="+", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check_hands
        failed = []
        for path in args.dumps:
            print(path)
            failed.extend(compare(json.loads(path.read_bytes()), json.loads(
                path.with_suffix(".json.geometry").read_bytes()), check_hands,
                json.loads(args.bath.read_bytes()) if args.bath else None))
        return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
