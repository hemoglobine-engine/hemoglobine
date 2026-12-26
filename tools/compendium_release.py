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


def channels(path, count):
    raw = path.read_bytes()
    info = clip_info(path)
    start = (int.from_bytes(raw[4:8], "little")+11)//4*4
    if info["count"] < count:
        raise ValueError("Too few source poses")
    return struct.unpack_from(f'<{count*info["width"]}f', raw, start)


def compare(path, book):
    data = json.loads(path.read_bytes())
    geo = json.loads(Path(str(path)+".geometry").read_bytes())
    name, creature = data["clip"], data["creature"]
    clip = path.parent/(name+".clip")
    meta = clip_info(clip)
    source = "flinch_"+name[4:] if creature == "bear" else "idle"
    reference = ANIMATION/creature/"built"/(source+".clip")
    base = clip_info(reference)
    fps, frames, bones = data["fps"], data["frames"], data["bones"]
    if (data["loop"] or any(data["travel"]) or not fps >= 59.999 or
            len(frames) != data["spans"]+1 or len(geo["rest_and_samples"]) != len(frames)+1
            or meta["skeleton"] != creature or not math.isclose(base["step"], meta["step"])
            or base["width"] != meta["width"] or data["spans"] % (meta["count"]-1)):
        raise ValueError("Incomplete or incompatible WORK-5 export")
    failed = []
    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)
    step = meta["step"]
    release, = [e["time"] for e in data["events"] if e["name"] == "release"]
    n = round(release/step)
    offset = round(release*fps)
    diff = max(abs(a-b) for a,b in zip(channels(clip,n+1),channels(reference,n+1)))
    check("BEAST-13", n >= 1 and diff < .0001, f"{n+1} incoming poses, max channel error {diff:.8f}")
    energy = json.loads((path.parent/(name+".energy.json")).read_bytes())
    jump = max(b-a for a,b in zip(energy,energy[1:]))
    check("BEAST-13", len(energy)==meta["count"]-n and all(math.isfinite(x) for x in energy)
          and jump <= 0 and energy[-1]<energy[0], f"{len(energy)} energies, max increase {jump:.10f} J/kg")
    log = (path.parent/"build.log").read_text().splitlines()
    settled = any(line.startswith(name+": BEAST-13 ") and "asleep true" in line for line in log)
    duration = (len(energy)-1)*step
    check("BEAST-13", settled and duration <= 5, f"sleep {settled} after {duration:.5f} s")
    check("RIG-5", data["limits"], "all intervals and swing cones")
    rig = json.loads((ANIMATION.parent/"skeletons"/(creature+".json")).read_bytes())
    indices = [data["sites"].index(site) for foot in data["feet"] for site in foot["points"]]
    drift = max(math.dist(f["sites"][j],frames[0]["sites"][j]) for f in frames[:offset+1] for j in indices)
    check("FEET-1", drift < book.SLIP, f"before release {drift*1000:.5f} mm")
    sole = min(f["sites"][j][1] for f in frames for j in indices)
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
