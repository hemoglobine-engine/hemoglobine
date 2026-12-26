"""Compare BEAST-13 release samples to their stored input and the raw energy trace."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import tempfile

from compendium import ANIMATION, clip_info, unpack
from compendium_beast import time_checks


def same_step(a, b):
    # Metadata serializes the shortest decimal for a single precision step.
    return struct.pack("<f", a) == struct.pack("<f", b)


def channels(path, count):
    raw = path.read_bytes()
    info = clip_info(path)
    start = (int.from_bytes(raw[4:8], "little")+11)//4*4
    if info["count"] < count:
        raise ValueError("Too few source poses")
    return struct.unpack_from(f'<{count*info["width"]}f', raw, start)


def verify_curve(physical, clip, divisions, check, names, rig):
    """TIME-11, in the units of a single physical interval."""
    source, baked = clip_info(physical), clip_info(clip)
    size, count = source["width"], source["count"]
    if (baked["count"] != (count-1)*divisions+1 or baked["width"] != size
            or source["events"] != baked["events"] or source["contacts"] != baked["contacts"]):
        raise ValueError("The physical timeline changed")
    original = channels(physical, count)
    result = channels(clip, baked["count"])
    if not all(math.isfinite(x) for x in (*original, *result)):
        raise ValueError("Non-finite physical or baked value")
    expected = list(result)
    for j in range(size):
        column = original[j::size]
        points = result[j::size]
        if points[::divisions] != column:
            raise ValueError("A physical key changed")
        delta = [b-a for a,b in zip(column,column[1:])]
        slopes = [0.]
        for a,b in zip(delta,delta[1:]):
            limit = 3*min(abs(a),abs(b))
            slopes.append(0. if a*b <= 0 else max(-limit,min(limit,(a+b)/2)))
        slopes.append(0.)
        for i in range(count-1):
            for k in range(1, divisions):
                x = k/divisions
                expected[(i*divisions+k)*size+j] = ((2*x**3-3*x*x+1)*column[i]+(-2*x**3+3*x*x)*column[i+1]
                            +(x**3-2*x*x+x)*slopes[i]+(x**3-x*x)*slopes[i+1])
    # RIG-5. Apply the measured swing ellipse after computing both axes.
    for bone in rig["bones"]:
        if "flex" not in bone or "side" not in bone:
            continue
        own = bone["name"]
        for name in ([own, own[:-2]+"_r"] if own.endswith("_l") else [own]):
            axes = [names.index(name+"."+axis) for axis in ("flex", "side")]
            limits = [[math.radians(a) for a in bone[axis]] for axis in ("flex", "side")]
            for i in range(baked["count"]):
                if i % divisions == 0:
                    continue
                a, b = [i*size+j for j in axes]
                x, y = expected[a], expected[b]
                r, s = limits[0][int(x >= 0)], limits[1][int(y >= 0)]
                if r and s:
                    length = math.hypot(x/r,y/s)
                    if length > 1:
                        expected[a], expected[b] = x/length,y/length
    worst = max(abs(a-b) for a,b in zip(result,expected))
    check("TIME-11", worst < 1e-6, f"{count} unchanged keys, maximum curve error {worst:.9f}")


def compare(path, book):
    data = json.loads(path.read_bytes())
    geo = json.loads(Path(str(path)+".geometry").read_bytes())
    name, creature = data["clip"], data["creature"]
    clip = path.parent/(name+".clip")
    meta = clip_info(clip)
    request = json.loads((ANIMATION/creature/"compendium"/(name+".json")).read_bytes())
    trip = request["kind"] == "four_foot_trip"
    source = "walk_f" if trip else "flinch_"+name[4:] if creature == "bear" else "idle"
    reference = ANIMATION/creature/"built"/(source+".clip")
    base = clip_info(reference)
    physical = path.parent/(name+".physical.clip") if creature == "deer" else clip
    original = clip_info(physical)
    divisions = round(original["step"]/meta["step"])
    capture_rate = 2 if creature == "deer" else 1
    fps, frames, bones = data["fps"], data["frames"], data["bones"]
    if (data["loop"] or any(data["travel"]) or not fps >= 59.999 or
            len(frames) != data["spans"]+1 or len(geo["rest_and_samples"]) != len(frames)+1
            or meta["skeleton"] != creature or not same_step(base["step"], capture_rate*original["step"])
            or divisions < 1 or not same_step(meta["step"]*divisions,original["step"])
            or base["width"] != meta["width"] or data["spans"] % (meta["count"]-1)):
        raise ValueError("Incomplete or incompatible WORK-5 export")
    failed = []
    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)
    rig = json.loads((ANIMATION.parent/"skeletons"/(creature+".json")).read_bytes())
    if physical != clip:
        verify_curve(physical, clip, divisions, check, geo["names"], rig)
    step = original["step"]
    release, = [e["time"] for e in data["events"] if e["name"] == "release"]
    n = round(release/step)
    offset = round(release*fps)
    if trip:
        landing, = [e["time"] for e in base["events"] if e["name"] == "step_front_l"]
        start = round(landing/base["step"])-1
        raw = reference.read_bytes()
        address = (int.from_bytes(raw[4:8],"little")+11)//4*4
        address += 4*base["count"]*base["width"]
        width = base["width"]
        expected = list(channels(reference,start+n+1)[start*width:])
        origin = struct.unpack_from("<fff",raw,address+12*start)
        for i in range(n+1):
            x,z,yaw = struct.unpack_from("<fff",raw,address+12*(i+start))
            if yaw != 0 or origin[2] != 0:
                raise ValueError("Expected straight walk")
            expected[i*width] += x-origin[0]
            expected[i*width+2] += z-origin[1]
    elif creature == "deer":
        if n != capture_rate:
            raise ValueError("Unexpected standing release time")
        width = base["width"]
        incoming = channels(reference,2)
        midpoint = tuple((a+b)/2 for a,b in zip(incoming[:width],incoming[width:]))
        expected = incoming[:width]+midpoint+incoming[width:]
    else:
        expected = channels(reference,n+1)
    diff = max(abs(a-b) for a,b in zip(channels(physical,n+1),expected))
    check("BEAST-13", n >= 1 and diff < .0001, f"{n+1} incoming poses, max channel error {diff:.8f}")
    energy = json.loads((path.parent/(name+".energy.json")).read_bytes())
    jump = max(b-a for a,b in zip(energy,energy[1:]))
    check("BEAST-13", len(energy)==original["count"]-n and all(math.isfinite(x) for x in energy)
          and jump <= 0 and energy[-1]<energy[0], f"{len(energy)} energies, max increase {jump:.10f} J/kg")
    log = (path.parent/"build.log").read_text().splitlines()
    settled = any(line.startswith(name+": BEAST-13 ") and "asleep true" in line for line in log)
    duration = (len(energy)-1)*step
    check("BEAST-13", settled and duration <= 5, f"sleep {settled} after {duration:.5f} s")
    check("RIG-5", data["limits"], "all intervals and swing cones")
    if creature == "bear":
        axis, sign = {"forward":(2,-1),"back":(2,1),"left":(0,-1)}[request["direction"]]
        delta = sign*(frames[-1]["com"][axis]-frames[0]["com"][axis])
        check("WORK-2",delta > 0,f"{name} COM displacement {1000*delta:.3f} mm")
    planted = [j for j in range(len(data["feet"])) if all(a[j] for a in data["active"][:offset+1])]
    if not planted:
        raise ValueError("Missing incoming support")
    if trip:
        start_time = landing-base["step"]
        active = sorted(c["foot"] for c in base["contacts"] if c["from"] <= start_time and c["to"] >= landing)
        if planted != active:
            raise ValueError("Different incoming contacts from BEAST-2 walk")
    elif len(planted) != 4:
        raise ValueError("Incomplete four foot support")
    indices = [data["sites"].index(site) for j in planted for site in data["feet"][j]["points"]]
    all_sites = [data["sites"].index(site) for foot in data["feet"] for site in foot["points"]]
    drift = max(math.dist(f["sites"][j],frames[0]["sites"][j]) for f in frames[:offset+1] for j in indices)
    check("FEET-1", drift < book.SLIP, f"before release {drift*1000:.5f} mm")
    sole = min(f["sites"][j][1] for f in frames for j in all_sites)
    floor = min(min(c[1]-c[3],c[5]-c[7]) for sample in geo["rest_and_samples"][1:] for c in sample["capsules"])
    check("FEET-4", min(sole,floor) >= -.01*rig["height"], f"sole {sole*1000:.4f}, capsule {floor*1000:.4f} mm")
    pairs = data["proximity"]
    p=min(pairs, key=lambda p:p["gap"])
    check("UPPER-3",len(pairs)==len(frames) and p["gap"] >= 0, f'{p["first"]}/{p["second"]} {p["gap"]*1000:.4f} mm')
    time_checks(check, frames, bones, data["rest"]["joints"][0][1], fps, book)
    return bool(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book",required=True,type=Path)
    parser.add_argument("captures",nargs="+",type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        sys.path.insert(0,str(unpack(args.book,Path(temp))))
        import check
        failed=False
        for path in args.captures:
            print(path)
            failed |= compare(path,check)
        return failed


if __name__ == "__main__":
    sys.exit(main())
