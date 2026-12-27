"""Evaluate paired flat-ground playback of Dwar's bear graph with and without an attack."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import time_checks


def compare(data, book):
    bones, sites = data["bones"], data["sites"]
    # check.py GATE-10 uses the two segment lengths plus ankle
    # height above the heel on the measured rest rig.
    rig=json.loads((Path(__file__).resolve().parents[1]/"assets/skeletons/bear.json").read_bytes())
    rest={s["name"]:s["at"] for s in rig["bones"]}
    heels={s["name"]:s["at"] for s in rig["sites"]}
    # The bear skeleton expands the right side by reflection.
    length=(math.dist(rest["thigh_l"],rest["calf_l"])
            + math.dist(rest["calf_l"],rest["foot_hind_l"])
            + rest["foot_hind_l"][1] - heels["heel_hind_l"][1])
    fps=data.get("fps",60)
    print(f"Playback {fps} Hz, TIME-4 limit {200*length:.3f} mm per step")
    takes = {(x["speed"],x["side"]):x for x in data["takes"]}
    if data.get("grounded") is False:
        print("Diagnostic only. Contact locks and terrain correction are disabled.")
    failed = []
    for (speed,side),move in takes.items():
        def gate(label,ok,line):
            print("PASS" if ok else "FAIL",speed,side,label,line)
            if not ok:
                failed.append((speed,side,label))
        if side=="base":
            onset = move["onset"]
            frames = move["frames"]
            gap, i = min((gap,i) for i,gap in enumerate(move["gaps"]) if i>=onset)
            gate("UPPER-3",gap>=0,f"clearance {gap*1000:.5f} mm at {i}")
            time_checks(gate,frames[onset-1:],bones,length,fps,book)
            continue
        base = takes[speed,"base"]
        onset = move["onset"]
        frames = move["frames"]
        if len(frames)!=len(base["frames"]) or len(frames)!=3*onset or onset<=0:
            raise ValueError("Need a baseline, approach, full action and recovery")
        indices = [i for i,name in enumerate(sites)
                   if ("_hind_" in name or "_front_" in name) and not name.endswith("front_"+side)
                   and name.startswith(("toe","heel"))]
        if len(indices)!=12:
            raise ValueError("Need three sets of four support sites")
        top = bones.index("foot_front_"+side)
        pairs = list(zip(frames,base["frames"]))
        diffs = [math.dist(m["joints"][top],b["joints"][top]) for m,b in pairs]
        hit = onset+round(.4*fps)-1
        gate("POSE-1",max(diffs[:onset])<.0001 and diffs[hit]>.02 and diffs[-1]<.02,
             f"impact delta {diffs[hit]*1000:.3f} mm, final {diffs[-1]*1000:.3f} mm")
        margin, i = min((gap,i) for i,gap in enumerate(move["gaps"]) if i>=onset)
        pair = move["pairs"][i] if "pairs" in move else ""
        gate("UPPER-3",margin>=0,f"clearance {margin*1000:.5f} mm at {i} {pair}, baseline {base['gaps'][i]*1000:.5f} mm")
        for name,a,b in (("entry",onset,onset+round(.2*fps)),("swing",onset+round(.2*fps),2*onset-round(.25*fps)),
                         ("exit",2*onset-round(.25*fps),2*onset),("settle",2*onset,len(frames))):
            worst = min((move["floor"][i],i) for i in range(a,b))
            gate("FEET-4",worst[0]>=-.0001,
                 f"{name} floor {worst[0]*1000:.5f} mm at {worst[1]}, base {base['floor'][worst[1]]*1000:.5f} mm")
            drift = max((math.dist(x["sites"][k],y["sites"][k]),i,sites[k])
                        for i,(x,y) in enumerate(pairs[a:b],a) for k in indices)
            gate("FEET-1",drift[0]<.0001,f"{name} support delta {drift[0]*1000:.5f} mm at {drift[1]} {drift[2]}")
        time_checks(gate,frames[onset-1:],bones,length,fps,book)
    return not failed and len(takes)==12 and data.get("grounded") is True


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path)
    p.add_argument("--book",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import check
        sys.exit(not compare(json.loads(args.capture.read_bytes()),check))
