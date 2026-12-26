"""Compare standing animals to UPPER-6/7, every foot site and the support polygon."""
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


def muzzle(data, frames):
    # Reconstruct the sagittal frame from the played head tip. Compare
    # the mouth to the smallest possible inset of the measured muzzle.
    # A sphere containing the mouth must touch before the mouth can.
    rig = json.loads((Path(__file__).resolve().parents[1]/"assets/skeletons"/
                      (data["creature"]+".json")).read_bytes())
    head, mouth = data["bones"].index("head"), data["sites"].index("mouth")
    rest = data["rest"]
    _, y, z = rest["joints"][head]
    _, ty, tz = rest["tips"][head]
    _, my, mz = rest["sites"][mouth]
    a, b = ty-y, tz-z
    points = [(c[key][1], c[key][2], c["radius"][i])
              for c in rig["capsules"] if c["bone"] == "head"
              for i, key in enumerate(("from", "to"))]
    points.extend((s["at"][1], s["at"][2], 0) for s in rig["sites"] if s["bone"] == "head")
    inset = max(r-math.hypot(py-my, pz-mz) for py, pz, r in points)
    inset = max(0, inset)
    error = clearance = 0
    for f in frames:
        _, hy, hz = f["joints"][head]
        _, py, pz = f["tips"][head]
        dy, dz = py-hy, pz-hz
        cos = (a*dy+b*dz)/(a*a+b*b)
        sin = (a*dz-b*dy)/(a*a+b*b)
        bottom = min(hy+cos*(j-y)-sin*(k-z)-r for j, k, r in points)
        clearance = max(clearance, abs(bottom))
        error = max(error, abs(f["sites"][mouth][1]-inset))
    return max(clearance, error) < .0001, (f"muzzle error {1000*clearance:.6f} mm, "
            f"mouth inset {1000*inset:.6f} mm, error {1000*error:.6f} mm")


def dips(data):
    # UPPER-5. Recover the limiting angle from the entire bill hull,
    # then check the world pitch at and between each timed contact.
    rig = json.loads((Path(__file__).resolve().parents[1]/"assets/skeletons/goose.json").read_bytes())
    head, mouth = data["bones"].index("head"), data["sites"].index("mouth")
    rest = data["rest"]
    _, hy, hz = rest["joints"][head]
    _, my, mz = rest["sites"][mouth]
    points = [(c[key][1], c[key][2], c["radius"][i]) for c in rig["capsules"]
              if c["bone"] == "head" for i,key in enumerate(("from","to"))]
    points.extend((s["at"][1], s["at"][2], 0) for s in rig["sites"] if s["bone"]=="head")
    angle = math.atan2(hz-mz,hy-my)
    for y,z,r in points:
        d = math.hypot(y-my,z-mz)
        if d:
            angle = min(angle,math.atan2(z-mz,y-my)+math.acos(min(1,r/d)))
    def pitch(f):
        v,w = f["joints"][head],f["tips"][head]
        return math.atan2(w[1]-v[1], v[2]-w[2])
    err = 0
    frames = data["frames"]
    half = data["spans"]//10
    if half*10 != data["spans"]:
        raise ValueError("Expected all ten dip boundaries")
    for i,f in enumerate(frames):
        t = 1-abs(1-i/half%2)
        err = max(err,abs(pitch(f)-pitch(rest)+angle*t*t*(3-2*t)))
    ok, measure = muzzle(data,frames[half::2*half])
    ok = ok and math.degrees(err)<.01
    print("PASS" if ok else "FAIL","UPPER-5",measure,"max pitch error",math.degrees(err))
    return ok


def bill_aim(data, book):
    frames, rest = data["frames"], data["rest"]
    head, neck = map(data["bones"].index, ("head", "neck_1"))
    charge = data["clip"] == "charge"
    tilt = math.radians(0 if charge else 20)
    worst = 0
    for k, j in [("sites", data["sites"].index(name)) for name in ("mouth", "eye")]:
        x, y, z = book.sub(rest[k][j], rest["joints"][head])
        expected = [x, y*math.cos(tilt)-z*math.sin(tilt), y*math.sin(tilt)+z*math.cos(tilt)]
        error = max(math.dist(expected, book.sub(f[k][j], f["joints"][head])) for f in frames)
        worst = max(worst, error)
    if charge:
        y = [f["joints"][neck][1] for f in frames]
        height = (max(y)+min(y))*.5
        reach = sum(math.dist(rest["joints"][j], rest["joints"][j+1]) for j in range(neck, head))
        for f in frames:
            x, y, z = f["joints"][neck]
            target = [x, height, z-math.sqrt(reach**2-(height-y)**2)]
            worst = max(worst, math.dist(f["joints"][head], target))
    return worst < .0001, f"task and gaze sites, worst {worst*1000:.6f} mm"


def measure(data, book, walk):
    failed = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)

    bones, sites, rest = data["bones"], data["sites"], data["rest"]
    frames, n, fps = data["frames"], data["spans"], data["fps"]
    preen = data["clip"] == "preen_l"
    bath = data["clip"] == "bathe"
    resting = preen or bath or data["clip"] == "rest"
    duration = 120/16 if bath else 60/16 if resting else 60
    if not (data["loop"] and len(frames) == 3*n and math.isclose(n/fps, duration, abs_tol=1e-5)
            and fps >= 60-1e-4 and not any(data["travel"])):
        raise ValueError("WORK-5 requires three complete stationary loops at >=60 Hz")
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
    bird = data["creature"] in ("bird", "goose")
    count = 2 if bird else 4
    if len(feet) != count or len({foot["bone"] for foot in feet}) != count:
        raise ValueError(f"Expected {count} distinct print records")
    check("FEET-3", len(data["active"]) == len(frames) and
          all(row == [True]*count for row in data["active"]), f"{count} continuous plants")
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
    head = bones.index("head")
    if not resting:
        # UPPER-7, U12. The widest pair gives a conservative load transfer.
        track = max(ankles)-min(ankles)
        holds = n//6
        load = min((1 if k%2 == 0 else -1)*(frames[k*holds+i]["com"][0] -
                   frames[(k-1)*holds+i]["com"][0])/track
                   for k in range(1, 18) for i in range(holds//4, holds))
        check("UPPER-7", load > .1, f"minimum transfer over 7.5 s holds {100*load:.4f}%")
        peak = max(math.dist(a, b)*fps for f, g in zip(frames, frames[1:])
                   for key in ("joints", "tips", "sites") for a, b in zip(f[key], g[key]))
        # Compare the entire half-second window, including turning points.
        width = round(fps/2)
        moving = all(f["joints"][head] != g["joints"][head] or
                     f["joints"][head] != frames[i+width//2]["joints"][head]
                     for i, (f, g) in enumerate(zip(frames, frames[width:])))
        check("UPPER-7", peak <= .1 and moving, f"peak {peak:.6f} m/s, head moves {moving}")
    belly = sites.index("belly")
    drop = rest["sites"][belly][1] - frames[0]["sites"][belly][1]
    marks = [("belly", "sites", belly, .005, 0),
             ("chest", "sites", sites.index("chest"), .002, 2)]
    if not bird:
        rib = bones.index("spine_04" if data["creature"] == "dog" else "chest")
        marks.append(("ribs", "joints", rib, .003, 1))
    err = {"head": 0, "sway": 0}
    for i, f in enumerate(frames):
        t = i*duration/n
        for name, key, j, size, delay in marks:
            p = (t - .04*delay)*16/60 % 1
            amount = size*walk.smooth(p/.41 if p < .41 else (1-p)/.59)
            err[name] = max(err.get(name, 0), abs(rest[key][j][1]-drop-amount-f[key][j][1]))
            if name == ("belly" if bird else "ribs"):
                z = rest[key][j][2] - (0 if bird else amount) - (0 if resting else .01*math.sin(math.tau*.6*t))
                err["sway"] = max(err["sway"], abs(f[key][j][2]-z))
        if not preen and not bath:
            err["head"] = max(err["head"], abs(f["joints"][head][1]-frames[0]["joints"][head][1]))
    check("UPPER-6/7", max(err.values()) < .00005, f"{len(frames)} poses, max errors mm " +
          " ".join(f"{k} {1000*x:.6f}" for k, x in err.items()))
    if resting:
        if not preen:
            check("FEET-7", drop > .0001, f"supported descent {drop*1000:.4f} mm")
        seam = max(math.dist(a,b) for i in range(2*n) for key in ("joints","tips","sites")
                   for a,b in zip(frames[i][key],frames[i+n][key]))
        check("TIME-6", seam < .0001, f"repeat difference {seam*1000:.5f} mm")
    if data["clip"] == "graze":
        check("WORK-3", *muzzle(data, frames))
    if data["clip"] in ("charge", "chew"):
        check("Q26/UPPER-4", *bill_aim(data, book))
    if data["clip"] in ("alert","stance"):
        # Eye and mouth are fixed on the head. Check the complete
        # head frame using the tip and the eye offset, including pitch.
        eye = sites.index("eye")
        direction = ["tips", "sites"]
        angle = 0
        for key, j in zip(direction, (head, eye)):
            start = book.sub(rest[key][j], rest["joints"][head])
            angle = max(angle, max(book.angle_deg(start, book.sub(f[key][j], f["joints"][head]))
                                   for f in frames))
        check("UPPER-4", angle < 2, f"view change {angle:.6f} degrees")
        neck = bones.index("neck_1" if bird else "neck")
        length = sum(math.dist(rest["joints"][j], rest["joints"][j+1]) for j in range(neck, head))
        left = min(length-(f["joints"][head][1]-f["joints"][neck][1]) for f in frames)
        lift = min(f["sites"][eye][1]-rest["sites"][eye][1]+drop for f in frames)
        check("UPPER-7", lift > 0 and left >= -.0001,
              f"eye elevation {1000*lift:.4f} mm, neck travel left {1000*left:.4f} mm")
    if bird:
        for side in "lr":
            arm, tip = bones.index("upperarm_"+side), sites.index("wing_tip_"+side)
            spread = math.dist(rest["joints"][arm], rest["sites"][tip])
            spans = [math.dist(f["joints"][arm], f["sites"][tip])/spread for f in frames]
            check("BEAST-11", min(spans) >= .3-1.e-6 and max(spans) <= .4+1.e-6,
                  f"{side} folded span {min(spans):.6f} to {max(spans):.6f}")
    if data["creature"] == "dog":
        for k in range(1, 5):
            j = bones.index(f"tail_{k:02d}")
            length = math.dist(rest["joints"][j], rest["tips"][j])
            gap = max(abs(math.dist(f["joints"][j], f["tips"][j])/length-1) for f in frames)
            check("BEAST-12", gap <= .01, f"{bones[j]} worst length change {100*gap:.6f}%")
    return bool(failed)


def preening(data, geo):
    frames, n, rate = data["frames"],data["spans"],data["fps"]
    rail = geo["attached"].index("upperarm_l")
    mouth = data["sites"].index("mouth")
    # The upper arm is horizontal in the parent frame. Recover the
    # stroke directly from the X coordinate of the measured bill.
    samples = geo["rest_and_samples"][1:]
    if len(samples)!=len(frames):
        raise ValueError("Incomplete wing capture")
    first = samples[0]["capsules"][rail]
    length = math.dist(first[:3],first[4:7])
    def along(i):
        cap = samples[i]["capsules"][rail]
        return (frames[i]["sites"][mouth][0]-cap[0])/(cap[4]-cap[0])
    reach = max(map(along,range(n)))
    if not 0 < reach <= 1:
        raise ValueError("Bill outside the left wing")
    width = first[3]*2+reach*(first[7]-first[3])
    t = 1.75*(-.306+.297*math.log10(1000*length*reach)+.65*width)
    strokes = round((n/rate)/(2*t))
    if strokes < 1:
        raise ValueError("No whole preening stroke")
    miss = 0.
    for i,(f,s) in enumerate(zip(frames,samples)):
        q=1-abs(2*strokes*i/n%2-1)
        u=reach*q**3*(10+q*(6*q-15))
        cap=s["capsules"][rail]
        target=[a+(b-a)*u for a,b in zip(cap[:4],cap[4:])]
        pitch = -s["turns"][geo["names"].index("pelvis.flex")]
        target[1]+=target[3]*math.cos(pitch)
        target[2]+=target[3]*math.sin(pitch)
        miss=max(miss,math.dist(f["sites"][mouth],target[:3]))
    valid=miss<.0001
    print("PASS" if valid else "FAIL","UPPER-8",strokes,"cycles",round(reach*length*1000,4),
          "mm pass, max bill error",round(miss*1000,5),"mm")
    return valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("dumps", type=Path, nargs="+")
    parser.add_argument("--faults", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import check
        import walk
        bad = False
        for path in args.dumps:
            print(path)
            data = json.loads(path.read_bytes())
            if args.faults and data["clip"] in ("charge", "chew"):
                for name in ("mouth", "eye"):
                    marker = data["frames"][-1]["sites"][data["sites"].index(name)]
                    saved = marker[1]
                    marker[1] += .01
                    detected = not bill_aim(data, check)[0]
                    marker[1] = saved
                    print("WORK-12", name, "caught" if detected else "missed")
                    bad |= not detected
            if args.faults and data["clip"] == "graze":
                for name in ("mouth", "head"):
                    f = data["frames"][0]
                    at = (f["sites"][data["sites"].index(name)] if name == "mouth"
                          else f["tips"][data["bones"].index(name)])
                    height = at[1]
                    at[1] += .01
                    detected = not muzzle(data, [f])[0]
                    at[1] = height
                    print("WORK-12", name, "caught" if detected else "missed")
                    bad |= not detected
            if data["clip"] == "preen_l":
                bad |= not preening(data,json.loads(Path(str(path)+".geometry").read_bytes()))
            if data["clip"] == "bathe":
                bad |= not dips(data)
            if data["clip"] in ("rest", "preen_l", "bathe"):
                geo = json.loads(Path(str(path)+".geometry").read_bytes())["rest_and_samples"][1:]
                floor = min(min(c[1]-c[3], c[5]-c[7]) for f in geo for c in f["capsules"])
                valid = len(geo) == len(data["frames"]) and floor >= -.0001
                print("PASS" if valid else "FAIL", "FEET-4 capsule floor", floor)
                bad |= not valid
            bad |= measure(data, check, walk)
        return bad


if __name__ == "__main__":
    sys.exit(main())
