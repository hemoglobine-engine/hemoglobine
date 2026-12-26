"""Measure chapter 12 on world-space poses exported by studio animal-motion."""
import argparse
import copy
import json
import math
from pathlib import Path
from statistics import mean
import sys
import tempfile

from compendium import ROOT, unpack


def gait_row(chapter, gait):
    label = {"walk": "Walk, horse", "trot": "Trot, horse", "gallop": "Gallop, cheetah, greyhound (rotary)"}[gait]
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


def rise(phase, duty, pair_start, period, height, gravity):
    """TIME-11 cubic through the BEAST-4 low with the JUMP-1 takeoff slope."""
    support = (duty - pair_start) * period
    air = period/2 - support
    t = abs(((phase - pair_start) % .5)*period - support/2)
    if t >= support/2:
        return height - .5*gravity*(t - period/4)**2
    # Solve h = a*t^2 + b*t^3 at takeoff and use h' = g * air/2.
    x = support/2
    high, velocity = height-gravity*air**2/8, gravity*air/2
    a, b = (3*high-velocity*x)/x**2, (velocity*x-2*high)/x**3
    return a*t*t + b*t**3


def fall(frames, index, fps, first, last):
    # check.py GATE-06. Fit the vertical acceleration of the actual pelvis,
    # not the requested height or an acceleration stored in a motion plan.
    t = [(i-(first+last)/2)/fps for i in range(first, last+1)]
    y = [f["joints"][index][1] for f in frames[first:last+1]]
    m2, m4 = mean(x*x for x in t), mean(x**4 for x in t)
    return 2 * (mean(x*x*v for x,v in zip(t, y))-m2*mean(y)) / (m4-m2*m2)


def rotary_checks(check, data, n, book, offsets, period):
    # Integrate the support forces independently at playback resolution.
    # The two integrals have zero mean over a whole cyclic trajectory.
    support = ((offsets[0], offsets[1]+offsets[-1]), (offsets[3], offsets[2]+offsets[-1]))
    flight = ((support[0][1], support[1][0]), (support[1][1], 1.0))
    def force(p):
        for start, end in support:
            if start < p < end:
                return math.pi/(4*(end-start))*math.sin(math.pi*(p-start)/(end-start))
        return 0
    def integral(values):
        y = [0.0]
        avg = mean(values)
        for a, b in zip(values, values[1:]):
            y.append(y[-1] + ((a+b)/2-avg)*period/n)
        return y
    height = integral(integral([book.G*(force(i/n)-1) for i in range(n)]))
    bones, frames = data["bones"], data["frames"]
    root = bones.index("pelvis")
    error = max(abs(f["joints"][root][1]-frames[0]["joints"][root][1]-height[i%n]) for i, f in enumerate(frames))
    check("BEAST-4", error <= .0001, f"height error {error*1000:.4f} mm over {len(frames)} frames")
    def flex(pose):
        p = [pose["joints"][bones.index(name)] for name in ("pelvis", "spine", "chest", "neck")]
        slopes = [math.atan2(b[1]-a[1], a[2]-b[2]) for a,b in zip(p,p[1:])]
        return [a-b for a,b in zip(slopes, slopes[1:])]
    neutral = flex(data["rest"])
    skeleton = json.loads((ROOT/"assets/skeletons"/(data["creature"]+".json")).read_bytes())
    stops = {b["name"]: b["flex"] for b in skeleton["bones"] if b["name"] in ("chest", "spine")}
    # TIME-11, Q9 and Q22. The chest rounds at gathered midflight
    # and the lower back at the following hind landing. Both extend
    # in the middle of the first flight.
    def expected(bone, phase):
        low, high = stops[bone]
        width = min(-low, high)
        first = mean(flight[0])
        peak = (1.0 if bone == "spine" else mean(flight[1])) - first
        u = (phase-first) % 1
        t = u/peak if u < peak else (1-u)/(1-peak)
        return width*(6*t*t-4*t**3-1)

    for start in range(0, len(frames), n):
        cycle = frames[start:start+n]
        y = [f["joints"][bones.index("chest")][1] for f in cycle]
        peaks = [k for k in range(n) if y[k-1] < y[k] >= y[(k+1) % n]]
        check("BEAST-4", len(peaks) == 1, f"stride {start//n+1}, withers peaks {peaks}")
        back = [flex(f) for f in cycle]
        for j, bone in enumerate(("spine", "chest")):
            angles = [math.degrees(a[j]-neutral[j]) for a in back]
            low, high = [angles.index(v) for v in (min(angles), max(angles))]
            # Same angular tolerance as compendium_limits for the
            # encoded joint and all its interpolated samples.
            worst = max(abs(math.radians(actual-expected(bone, i/n))) for i, actual in enumerate(angles))
            check("BEAST-4", worst <= 1e-4, f"{bone} peak residual {worst:.7f} rad over {n} frames")
            check("BEAST-4", flight[0][0] <= low/n <= flight[0][1] and
                  (flight[1][0] <= high/n or high == 0) and angles[low] < 0 < angles[high],
                  f"{bone} extends {angles[low]:.3f} at {low/n:.4f}, rounds {angles[high]:.3f} at {high/n:.4f}")


def measure(data, chapter, book, gait, speed, q20=None):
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
    hare = data["creature"] == "hare"
    paw = data["creature"] == "bear" or hare
    dog = data["creature"] == "dog"
    def chain_names(leg):
        if hare:
            return [f"{name}_{leg}" for name in ("thigh", "shin", "hoof", "toes")]
        if not (paw or dog):
            return [f"{name}_{leg}" for name in ("thigh", "shin", "cannon", "hoof")]
        side = leg[-1]
        base = ("upperarm", "lowerarm") if leg.startswith("front") else ("thigh", "calf")
        return [f"{b}_{side}" for b in base] + [f"foot_{leg}", f"toes_{leg}"]
    hip = sum(rest[chain_names("hind_"+side)[0]][1] for side in "lr") / 2
    froude = speed**2 / (book.G * hip)
    transition = 2 if paw else 3
    check("BEAST-1", {"walk": froude < .5, "trot": .5 <= froude <= transition, "gallop": froude > transition}[gait], f"Fr {froude:.4f}, {gait}")
    dx, dz, yaw = data["travel"]
    timing = 1 <= period <= 1.3 if gait == "walk" else .6 <= period <= .8
    if dog and gait == "walk":
        timing = math.isclose(period, .8, rel_tol=1.e-6)  # Q14
    if gait == "gallop":
        q36 = float(chapter.split("Greyhound at 16 m/s ")[1].split()[0])
        timing = math.isclose(period, q36, rel_tol=1e-6)
    if hare:
        from re import search
        label = {"walk":"lateral walk","trot":"trot","gallop":"rotary gallop"}[gait]
        match = search(label+r" [0-9.]+, ([0-9.]+) Hz",chapter.split("whole ladder, hind duty factor and stride frequency (Q12):")[1])
        target = 1/float(match[1])
        if gait=="gallop":
            import walk
            a,b,c,d = (rest[k] for k in ("thigh_hind_l","shin_hind_l","hoof_hind_l","toes_front_l"))
            shorter = math.dist(a,b)+math.dist(b,c)+min(c[1],d[1])
            cap = walk.TABLES["walk_5"]["scalars"]["speed_hat"]["mean"]*math.sqrt(book.G*shorter)
            target = min(target,walk.Gait(min(speed,cap),shorter).num("stride_length_L")*shorter/speed)
        timing = math.isclose(period,target,rel_tol=1e-6)
    if q20 is not None:
        timing = math.isclose(period, q20, rel_tol=1e-6)
    check("BEAST-3", timing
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
    if dog:
        for k in range(1,5):
            j = bones.index(f"tail_{k:02d}")
            length = math.dist(data["rest"]["joints"][j], data["rest"]["tips"][j])
            gap = max(abs(math.dist(f["joints"][j],f["tips"][j])/length-1) for f in frames)
            check("BEAST-12", gap <= .01, f"{bones[j]} worst length change {100*gap:.6f}%")
    offsets = gait_row(chapter, gait)
    duty = offsets[-1]
    legs = ("hind_l", "hind_r", "front_l", "front_r")
    support = [f["bone"] for f in data["feet"]]
    ends = {leg: ("foot_" if (paw or dog) and not hare else "hoof_")+leg for leg in legs}
    if sorted(support) != sorted(ends.values()):
        raise ValueError("Need four distinct support chains")
    actual, plan = {}, {}
    for leg, offset in zip(legs, offsets):
        index = support.index(ends[leg])
        intervals = [(c["from"] * fps, c["to"] * fps) for c in data["contacts"] if c["foot"] == index]
        # Prefer actual Clip.planted samples. Older exports only had the register.
        landed = round(offset * n, 8)
        lifted = round(duty * n, 8)
        expected = [round((i-landed) % n, 8) < lifted for i in range(len(frames))]
        planned = [any(a - 1e-4 <= i % n <= b + 1e-4 for a, b in intervals) for i in range(len(frames))]
        if "active" in data:
            planned = [frame[index] for frame in data["active"]]
        plan[leg] = planned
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
        chain = [bones.index(name) for name in chain_names(leg)]
        sign = -1 if leg.startswith("hind") else 1
        wrong = 0
        folds = []
        def bend(p, q, r):
            return (q[1]-p[1])*(r[2]-q[2]) - (q[2]-p[2])*(r[1]-q[1])
        def angle(p, q, r):
            dot = (q[1]-p[1])*(r[1]-q[1]) + (q[2]-p[2])*(r[2]-q[2])
            return math.atan2(bend(p, q, r), dot)
        # Q16. The bear stands on a flat palm. Its final ray reaches
        # the toe hinge, not a vertical cannon. Measure the wrist from
        # its own straight standing joint, retaining the signed direction.
        wrist = paw and leg.startswith("front")
        neutral = angle(*(data["rest"]["joints"][j] for j in chain[1:])) if wrist else 0
        for frame in frames:
            a, b, c, d = (frame["joints"][j] for j in chain)
            distal = angle(b, c, d) - neutral
            reverse = distal > 1.e-6 if wrist else sign*bend(b,c,d) > 1.e-6
            wrong += sign*bend(a,b,c) <= 0 or reverse
            folds.append((abs(angle(a, b, c)), abs(distal)))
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
        for name, windows in (("registered", book.runs([not any(row) for row in zip(*plan.values())])),
                              ("measured", flights)):
            acc = [fall(frames, bones.index("pelvis"), fps, a, b) for a, b in windows if b-a >= 3]
            # A single bad endpoint can disappear into the whole-flight
            # fit at high sample rates. Apply the same GATE-06 fit to
            # both halves as well when each has at least four frames.
            half = [fall(frames, bones.index("pelvis"), fps, x, y)
                    for a,b in windows if b-a+1 >= 8
                    for x,y in ((a,(a+b)//2), ((a+b+1)//2,b))]
            check("JUMP-1", len(acc) == 6 and all(abs(g+book.G) <= .1*book.G for g in acc+half),
                  f"{name} flight lengths {[b-a+1 for a, b in windows]}, acceleration {[round(x,3) for x in acc]} m/s², halves {[round(x,3) for x in half]}")
    if gait == "gallop":
        rotary_checks(check, data, n, book, offsets, period)
        return results
    limits = ((66, 79), (27, 36), (79, 117)) if gait == "walk" else ((56, 89), (47, 92), (61, 78))
    for part, (lo, hi) in zip(("pelvis", "chest", "head"), limits):
        ys = [f["joints"][bones.index("spine_04" if dog and part == "chest" else part)][1] for f in frames]
        if hare:
            scale = hip/(2**2/(book.G*.5))
            lo, hi = lo*scale, hi*scale
        if q20 is not None:
            # Measured low removes only the constant FEET-7 reach correction.
            base = min(ys)
            error = max(abs(y-base-rise(i/n, duty, offsets[2]-.5, q20, lo/1000, book.G))
                        for i, y in enumerate(ys))
            check("BEAST-4", error <= .0001, f"{part} worst height error {error*1000:.4f} mm over {len(ys)} frames")
        for i in range(0, len(frames), n):
            y = ys[i:i+n]
            peaks = [k for k in range(n) if y[k-1] < y[k] >= y[(k+1) % n]]
            travel = 1000 * (max(y) - min(y))
            # BEAST-4: troughs at landing in walk and at mid-stance
            # in trot. Sampled extrema are within one frame of the plan.
            lows = [k for k in range(n) if y[k-1] > y[k] <= y[(k+1) % n]]
            # The first fore foot of the pair arrives slightly before
            # the hind foot. Mid-support is half-way from first contact
            # through last release. Both go into flight together.
            start = (duty + offsets[2] - .5) / 2 if gait == "trot" else (offsets[2] if part == "chest" else 0)
            match = len(lows) == 2 and all(min(abs(((k/n - p + .5) % 1) - .5)*n for k in lows) <= 1.0001
                                          for p in (start, start+.5))
            check("BEAST-4", len(peaks) == 2 and match and lo - .001 <= travel <= hi + .001,
                  f"{part} stride {1+i//n} peaks {peaks}, lows {lows}, {travel:.3f} mm, expected {lo} to {hi}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--speed", type=float, required=True)
    parser.add_argument("--gait", choices=("walk", "trot", "gallop"), required=True)
    parser.add_argument("--q20", action="store_true", help="deer trot, notes/03 section 5 and run.py")
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("dump", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check
        chapter = next((code.parent/"chapters").glob("12-*.md")).read_text()
        data = json.loads(args.dump.read_bytes())
        period = None
        if data["creature"] == "hare":
            chapter += (code.parent/"notes/03-animals.md").read_text()
        if data["creature"] == "dog":
            notes = (code.parent/"notes/03-animals.md").read_text()
            assert "Walking German Shepherd at 1.3 m/s, stride 1.0 m, 0.8 s" in notes
            if args.gait == "trot":
                period = float(chapter.split("Dog 17 kg running 3.5 m/s: ")[1].split()[0])
        if args.q20:
            if args.gait != "trot" or not 2.2 <= args.speed <= 5:
                parser.error("Q20 here uses a trot at a recorded biped running speed")
            notes = (code.parent/"notes/03-animals.md").read_text()
            assert "Trotters take steps about half as long as running bipeds" in notes
            import run as reference
            i = 0 if args.speed < reference.SPEED[1] else 1
            rate = reference.lerp(*reference.STEPS_PER_S[i:i+2], args.speed-reference.SPEED[i])
            period = 1 / rate
            actual = data["spans"] / data["fps"]
            print(f"Q20 trotter target {period:.6f} s, Q2 horse comparison 0.60–0.80 s, measured {actual:.6f} s")
        def run(d):
            return measure(d, chapter, check, args.gait, args.speed, period)
        rows = run(data)
        if data["creature"] == "hare" and args.gait != "walk":
            geometry = json.loads(Path(str(args.dump)+".geometry").read_bytes())
            samples = geometry["rest_and_samples"][1:]
            if len(samples)!=len(data["frames"]):
                raise ValueError("Need every played capsule")
            ground, bone, index = min((min(c[1]-c[3], c[5]-c[7]),name,i)
                for i,sample in enumerate(samples)
                for name,c in zip(geometry["attached"],sample["capsules"]))
            rows.append(("FEET-4",ground >= -.0001, f"capsule floor {ground*1000:.5f} mm at {index} on {bone}"))
            if args.gait == "gallop":
                def inclination(pose):
                    x,y = (pose["joints"][data["bones"].index(b)] for b in ("pelvis","neck"))
                    return math.atan2(y[1]-x[1],x[2]-y[2])
                angle = inclination(data["rest"])
                drift = max(abs(inclination(frame)-angle) for frame in data["frames"])
                rows.append(("BEAST-4",drift<.0001,f"girdle pitch error {drift:.7f} rad"))
        for rule, ok, detail in rows:
            print("PASS" if ok else "FAIL", rule, detail)
        failed = sum(not ok for _, ok, _ in rows)
        print(f"{len(rows)} checks, {failed} FAIL")
        if args.faults:
            if failed:
                raise ValueError("WORK-12 needs a passing measurement before planting faults")
            faults = ["BEAST-2", "FEET-1", "BEAST-4", "BEAST-5"]
            if args.gait != "walk":
                faults.append("JUMP-1")
            for rule in faults:
                bad = copy.deepcopy(data)
                if rule == "BEAST-2":
                    bad["active"][0][0] = not bad["active"][0][0]
                elif rule == "FEET-1":
                    bad["frames"][1]["sites"][bad["sites"].index("pad_hind_l" if bad["creature"] == "dog" else "heel_hind_l")][0] += 2*check.SLIP
                elif rule == "JUMP-1":
                    at = next(i for i, row in enumerate(bad["active"]) if not any(row))
                    bad["frames"][at]["joints"][bad["bones"].index("pelvis")][1] += check.SLIP
                elif rule == "BEAST-4":
                    for f in bad["frames"]:
                        f["joints"][bad["bones"].index("chest" if args.gait == "gallop" else "head")][1] = 0
                else:
                    bad["frames"][0]["joints"][bad["bones"].index("calf_l" if bad["creature"] in ("bear","dog") else "shin_hind_l")][2] += 1
                if not any(key == rule and not ok for key, ok, detail in run(bad)):
                    raise ValueError(f"Undetected {rule} fault")
                print("WORK-12 caught", rule)
        return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
