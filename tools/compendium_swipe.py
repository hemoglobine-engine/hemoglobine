"""Compare the loaded bear arm masks against the original gaits and the played strike."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack


def read(base):
    return tuple(json.loads(Path(str(base)+suffix).read_bytes()) for suffix in (".json",".json.geometry"))


def compare(folder, gait, side, start, end, book):
    base,_ = read(folder/(gait+"-base"))
    action,geo = read(folder/(gait+"-strike_"+side))
    if (base["bones"]!=action["bones"] or base["fps"]!=action["fps"] or
            action["slot"]!="strike_"+side or not action["limits"] or not base["limits"]):
        raise ValueError("Need matching, in-range base and strike captures")
    names = action["bones"]
    limb = {f"{b}_{side}" for b in ("scapula","upperarm","lowerarm","foot_front","toes_front")}
    rest = [j for j,n in enumerate(names) if n not in limb]
    supports = [i for i,f in enumerate(base["feet"]) if f["bone"] not in limb]
    other = [action["sites"].index(p) for i in supports for p in action["feet"][i]["points"]]
    if len(rest)!=len(names)-5 or len(supports)!=3:
        raise ValueError("Expected one masked foreleg")
    fps = action["fps"]
    n = len(action["frames"])
    if n!=len(base["frames"]) or n!=len(geo["rest_and_samples"])-1 or n<end*fps:
        raise ValueError("Capture is too short")
    floor = margin = math.inf
    error = bend = stretch = 0
    rays = [names.index(n) for n in limb]
    wrong = tested = 0
    # Full-weight interval between the end of the Dwar wind-up
    # blend and the start of SlotState.end. No inertial blends here.
    for i in range(math.ceil(start*fps), math.floor(end*fps)+1):
        a, b = base["frames"][i], action["frames"][i]
        for j in rays:
            rest_length = math.hypot(*book.sub(base["rest"]["tips"][j],base["rest"]["joints"][j]))
            actual = math.hypot(*book.sub(b["tips"][j],b["joints"][j]))
            stretch = max(stretch,abs(actual/rest_length-1))
        for k,indices in [("joints",rest),("tips",rest),("sites",other)]:
            error = max(error,max(math.dist(a[k][j],b[k][j]) for j in indices))
        wrong += sum(flag != (base["active"][i][k] if k in supports else False)
                     for k,flag in enumerate(action["active"][i]))
        r = geo["rest_and_samples"][i+1]
        floor = min(floor,min(min(c[1]-c[3],c[5]-c[7]) for c in r["capsules"]))
        margin = min(margin,action["proximity"][i]["gap"])
        bend = max(bend,math.dist(a["joints"][names.index("foot_front_"+side)],b["joints"][names.index("foot_front_"+side)]))
        tested += 1
    ok = stretch <= .01 and error < .0001 and wrong == 0 and floor>=-.0001 and margin>=0 and bend>.0001
    print("PASS" if ok else "FAIL",gait,side,tested,"samples",
          f"RIG-3 {stretch:.7f} FEET-1 {error*1000:.6f} mm FEET-3 {wrong} differences FEET-4 {floor*1000:.5f} mm UPPER-3 {margin*1000:.5f} mm")
    return ok


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--book",type=Path,required=True)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import check
        results = [compare(args.folder,g,side,.4/2,.8+1/30-.25,check)
                   for g in ("walk_f","gallop_f","gallop_f_4","gallop_f_9_4") for side in ("l","r")]
    sys.exit(not all(results))
