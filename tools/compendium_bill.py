"""Check a played bird gesture on its own and over the moving perch."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, clip_info, unpack
from compendium_release import channels
from compendium_beast import time_checks
from compendium_quiet import margin, muzzle


def inspect(data, geometry, book, smooth):
    frames, rest = data["frames"], data["rest"]
    fps, n = data["fps"], data["spans"]
    peck = data["clip"] == "peck"
    expected = 1 + (.04 + 1/30 if peck else 0)
    if (data["loop"] or len(frames) != n+1 or any(data["travel"]) or fps < 300 or
            not math.isclose(n/fps, expected, abs_tol=1e-6)):
        raise ValueError("Expected a complete UPPER-13 passage")
    rig = json.loads((Path(__file__).resolve().parents[1]/"assets/skeletons"/
                      (data["creature"]+".json")).read_bytes())
    bones, sites = data["bones"], data["sites"]
    rows = geometry["rest_and_samples"]
    names = geometry["names"]
    if len(rows) != len(frames)+1 or any(len(r["turns"]) != len(names) or
            not all(map(math.isfinite, r["turns"])) for r in rows):
        raise ValueError("Missing turn")
    errors = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            errors.append(rule)

    check("RIG-5", data["limits"], f"{len(frames)} poses")
    time_checks(check, frames, bones, rest["joints"][0][1], fps, book)
    if peck or data["over"]:
        pairs = data["proximity"]
        check("UPPER-3", len(pairs) == len(frames) and all(
            p["tested"] and p["gap"] >= 0 for p in pairs), f'min {1000*min(p["gap"] for p in pairs):.4f} mm')
        if Path(data["over"]).stem not in ("walk_f", "run_f"):
            feet = [sites.index(p) for foot in data["feet"] for p in foot["points"]]
            slip = max(math.dist(f["sites"][j], rest["sites"][j]) for f in frames for j in feet)
            space = min(margin([f["sites"][j] for j in feet], f["com"]) for f in frames)
            check("FEET-1", slip < .00005, f"maximum slip {1000*slip:.6f} mm")
            check("UPPER-16", space > 0, f"{1000*space:.5f} mm")
    if data["clip"] == "honk":
        index = names.index("head.flex")
        graze = ANIMATION/"goose"/"built"/"graze.clip"
        sample = clip_info(graze)
        limit = next(b["flex"][0] for b in rig["bones"] if b["name"]=="head")
        available = min(channels(graze,sample["count"])[index::len(names)])-math.radians(limit)
        amplitude = min(math.radians(20),available)
        check("RIG-5", amplitude > 0, f"headroom {math.degrees(amplitude):.5f} degrees")
        gap = 0.
        if data["over"]:
            source = Path(data["over"])
            base = clip_info(source)
            width = len(names)
            if not base["loops"] or base["width"] != width or base["skeleton"] != "goose":
                raise ValueError("Expected a goose loop")
            values = channels(source,base["count"])
        for i,row in enumerate(rows[1:]):
            t = i/fps
            if data["over"]:
                phase = (data["start"]+t)/base["step"] % (base["count"]-1)
                start = int(phase)*width
                x = phase-int(phase)
                expected = [(1-x)*values[j]+x*values[j+width] for j in range(start,start+width)]
            else:
                expected = rows[0]["turns"].copy()
            expected[index] -= amplitude*smooth(2*min(t,1-t))
            gap = max(gap,max(abs(a-b) for a,b in zip(expected,row["turns"])))
        check("TIME-11", gap < .0001, f"UPPER-4/5 every channel, max error {gap:.8f}")
        return errors
    if not peck:
        key = "flex" if data["clip"] == "tail_nod" else "side"
        j = names.index("tail."+key)
        lo, hi = map(math.radians, next(b for b in rig["bones"] if b["name"] == "tail")[key])
        if not data["over"]:
            held = max(abs(a-b) for row in rows[1:] for k, (a, b) in enumerate(zip(
                row["turns"], rows[0]["turns"])) if k != j)
            check("TIME-10", held < 1e-6, f"unmasked change {held:.7f}")
        worst = 0
        for i, row in enumerate(rows[1:]):
            t = i/fps
            if t < .2:
                ref = lo*smooth(t/.2)
            elif t < .6:
                ref = lo+(hi-lo)*smooth((t-.2)/.4)
            else:
                ref = hi*(1-smooth((t-.6)/.4))
            worst = max(worst, abs(row["turns"][j]-ref))
        span = math.dist(rest["joints"][bones.index("tail")], rest["tips"][bones.index("tail")])
        check("TIME-11", worst*span < .0001, f"tail arc error {1000*worst*span:.5f} mm")
        return errors

    check("FEET-3", len(data["active"]) == len(frames) and
          all(row == [True,True] for row in data["active"]), "two continuous prints")
    mouth = sites.index("mouth")
    heights = [f["sites"][mouth][1] for f in frames]
    top, hit, release = [round(t*fps) for t in (.24, .64, .64+1/30)]
    check("POSE-3", heights[top] > heights[0] and heights[-1] > heights[release],
          f"wind-up rise {1000*(heights[top]-heights[0]):.4f} mm")
    check("WORK-3", *muzzle(data,frames[hit:release+1]))
    low = min(min(c[1]-c[3],c[5]-c[7]) for r in rows[1:]
              for k,c in zip(geometry["attached"],r["capsules"]) if k == "head")
    check("UPPER-13", low > -.0001 and abs(heights[0]-heights[-1]) < .0001 and
          abs((release-hit)/fps-1/30) < 1e-6,
          f"lowest bill {low*1000:.6f} mm, {hit} to {release} at {fps:.2f} Hz")
    # Independently recover world pitch from the bill ray, including
    # the elbow of the curve. Use the inset sphere's support direction.
    head = bones.index("head")
    def ray(f):
        d = book.sub(f["sites"][mouth],f["joints"][head])
        return math.atan2(d[1],-d[2])
    point = next(s["at"] for s in rig["sites"] if s["name"] == "mouth")
    caps = [(c[k],c["radius"][i]) for c in rig["capsules"] if c["bone"]=="head"
            for i,k in enumerate(("from","to"))]
    end, radius = max(caps, key=lambda x:x[1]-math.dist(x[0],point))
    if radius <= math.dist(end,point):
        raise ValueError("Need an inset bill landmark")
    stop = math.atan2(end[2]-point[2],end[1]-point[1])
    worst = 0
    for i,f in enumerate(frames):
        t = i/fps
        work = smooth((t-.24)/.4) if t <= .64 else 1-smooth((t-.64-1/30)/.4)
        worst = max(worst,abs(ray(f)-ray(rest)+work*stop))
    span = math.dist(rest["joints"][head],rest["sites"][mouth])
    check("TIME-11", worst*span < .0001, f"bill arc error {1000*worst*span:.5f} mm")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("dumps", type=Path, nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book, Path(tmp))))
        import check
        import walk
        errors = []
        for p in args.dumps:
            print(p)
            d = json.loads(p.read_bytes())
            g = json.loads(p.with_suffix(".json.geometry").read_bytes())
            errors.extend(inspect(d,g,check,walk.smooth))
            if args.faults:
                print("WORK-12 freeze active joint")
                if d["clip"] == "peck":
                    j = d["sites"].index("mouth")
                    for f in d["frames"]:
                        f["sites"][j] = d["rest"]["sites"][j]
                else:
                    j = g["names"].index({"honk":"head.flex","tail_nod":"tail.flex"}.get(d["clip"],"tail.side"))
                    for r in g["rest_and_samples"]:
                        r["turns"][j] = 0
                if "TIME-11" not in inspect(d,g,check,walk.smooth):
                    raise ValueError("Missed fault")
        return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
