"""Compare played bear support changes, the head frame and the measured reach."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack, clip_info
from compendium_beast import time_checks
from compendium_quiet import margin


def swipe(check, data, geo, times, book, walk):
    frames,bones,sites = data["frames"],data["bones"],data["sites"]
    turns, names = geo["rest_and_samples"][1:], geo["names"]
    rest, fps = data["rest"], data["fps"]
    side = data["clip"][-1]
    wrist, elbow, arm = [bones.index(b+"_"+side) for b in ("foot_front","lowerarm","upperarm")]
    wind, hit, end = [round(t*fps) for t in (.2,.4,.4+1/30)]
    check("UPPER-13",abs(times["hit"]-.4)<1e-5 and abs((len(frames)-1)/fps-(.8+1/30))<1e-5,
          f"wind {wind}, hit {hit}, end pause {end}, final {len(frames)-1}")
    loaded = [f["bone"] != bones[wrist] for f in data["feet"]]
    check("FEET-3",sum(loaded)==3 and data["active"]==[loaded]*len(frames),"two hind soles and opposite paw")
    marks = [sites.index(p) for f,flag in zip(data["feet"],loaded) if flag for p in f["points"]]
    drift = max(math.dist(f["sites"][j],rest["sites"][j]) for f in frames for j in marks)
    check("FEET-1",drift<.0001,f"print drift {drift*1000:.6f} mm")
    low = min((f["sites"][sites.index(p)][1],i,p) for i,f in enumerate(frames)
              for foot in data["feet"] for p in foot["points"])
    check("FEET-4",low[0]>=-.0001,f"{low[2]} at {low[1]}, {low[0]*1000:.5f} mm")
    support = min(margin([f["sites"][j] for j in marks],f["com"]) for f in frames)
    check("UPPER-16",support>0,f"support margin {support*1000:.6f} mm")
    def at(i):
        return frames[i]["joints"][wrist]
    recoil = at(wind)[2]-at(0)[2]
    check("POSE-3",recoil>0 and at(hit)[2]<at(0)[2] and abs(at(wind)[0])>abs(at(0)[0]),
          f"back {recoil*1000:.2f} mm, out {abs(at(wind)[0])*1000:.2f} mm")
    joints = frames[hit]["joints"]
    a,b = book.sub(joints[elbow],joints[arm]),book.sub(joints[wrist],joints[elbow])
    miss = abs(math.dist(joints[arm],joints[wrist])-.98*(math.hypot(*a)+math.hypot(*b)))
    level = abs(at(hit)[1]-rest["sites"][sites.index("brisket")][1])
    check("UPPER-1",max(miss,level)<.001,f"extension {miss*1000:.6f} mm, height {level*1000:.6f} mm")
    peak, when = max((math.dist(at(i),at(i+1))*fps,i) for i in range(len(frames)-1))
    angle = book.angle_deg(a,b)
    check("UPPER-11",angle>10 and wind<=when<hit,f"elbow {angle:.3f} degrees, {peak:.3f} m/s at {when}")
    freeze = max(math.dist(f["joints"][j],joints[j]) for f in frames[hit:end+1] for j in range(len(bones)))
    error = max(math.dist(frames[i]["joints"][j],rest["joints"][j]) for i in (0,-1) for j in range(len(bones)))
    check("POSE-1",max(freeze,error)<.0001,f"freeze {freeze*1000:.5f} mm, recovery {error*1000:.5f} mm")
    worst = 0
    peaks = []
    for k,bone in enumerate(("scapula","upperarm","lowerarm","foot_front")):
        index = names.index(f"{bone}_{side}.flex")
        points = [f["turns"][index] for f in turns]
        peaks.append(max(range(wind,hit),key=lambda i: abs(points[i+1]-points[i])))
        for i in range(wind,hit+1):
            u = max(0,min(1,(i/fps-.2-k*.04)/(.2-k*.04)))
            expected = walk.lerp(points[wind],points[hit],walk.smooth(u))
            worst = max(worst,abs(expected-points[i]))
    check("POSE-5",all(a<b for a,b in zip(peaks,peaks[1:])),f"drive peaks {peaks}")
    # The export interpolates neighbouring 300 Hz keys.
    check("TIME-11",worst<=3*math.pi/(.08*300)**2,f"largest swing deviation {math.degrees(worst):.5f} degrees")


def inspect(data, geo, meta, book, walk):
    frames,bones,sites = data["frames"],data["bones"],data["sites"]
    rows, rest = geo["rest_and_samples"][1:],data["rest"]
    fps = data["fps"]
    if (data["creature"]!="bear" or len(frames)!=data["spans"]+1 or len(rows)!=len(frames)
            or data["loop"] or any(data["travel"]) or fps<60):
        raise ValueError("WORK-5 needs the entire action and geometry")
    failed = []
    def check(rule,ok,detail):
        print("PASS" if ok else "FAIL",rule,detail)
        if not ok:
            failed.append(rule)
    check("RIG-5",data["limits"] and all(all(map(math.isfinite,r["turns"])) for r in rows),
          f"{len(rows)} poses")
    time_checks(check,frames,bones,rest["joints"][0][1],fps,book)
    pairs = data["proximity"]
    gap,index = min((p["gap"],i) for i,p in enumerate(pairs))
    check("UPPER-3",gap>=0 and len(pairs)==len(rows) and all(p["tested"] for p in pairs),
          f'{gap*1000:.5f} mm at {index} {pairs[index]["first"]} {pairs[index]["second"]}')
    floor,bone,k = min((min(c[1]-c[3],c[5]-c[7]),b,i) for i,row in enumerate(rows)
                       for b,c in zip(geo["attached"],row["capsules"]))
    check("FEET-4",floor>=-.0001,f"capsule {bone} at {k}, {floor*1000:.5f} mm")
    times = {e["name"]:e["time"] for e in meta["events"]}
    if data["clip"] in ("swipe_l","swipe_r"):
        swipe(check,data,geo,times,book,walk)
        return failed
    if data["clip"]!="rear":
        raise ValueError("Expected rear")
    ready = round(.76*fps)
    check("UPPER-15",abs((len(rows)-1)/fps-1.60)<1e-5 and abs(times["release"]-.76)<1e-5,
          f"release {ready} of {len(rows)-1}")
    supports = {f["bone"]:[sites.index(p) for p in f["points"]] for f in data["feet"]}
    active = [[i<=ready or b.startswith("foot_hind") for b in supports] for i in range(len(frames))]
    check("FEET-3",len(supports)==4 and active==data["active"],"registered supports")
    margins = []
    drift = 0
    for i,(support,f) in enumerate(zip(active,frames)):
        indices = [k for flag,points in zip(support,supports.values()) if flag for k in points]
        drift = max(drift,max(math.dist(f["sites"][k],rest["sites"][k]) for k in indices))
        margins.append(margin([f["sites"][k] for k in indices],f["com"]))
    check("FEET-1",drift<.0001,f"print drift {drift*1000:.6f} mm")
    check("UPPER-16",min(margins)>0,f"minimum support margin {min(margins)*1000:.5f} mm")
    ball,toe,heel = [rest["sites"][sites.index(k+"_hind_l")][2] for k in ("toe_in","toe","heel")]
    miss = max(abs(frames[ready]["com"][2]-ball),abs(frames[-1]["com"][2]-(toe+heel)/2))
    check("RIG-10",miss<.0001,f"transfer and final mass error {miss*1000:.5f} mm")
    def ray(f,start,end):
        return book.sub(f["joints"][bones.index(end)],f["joints"][bones.index(start)])
    def pitch(v):
        return math.atan2(v[1],-v[2])
    neutral = pitch(ray(rest,"chest","neck"))
    delta = path = 0
    for i,f in enumerate(frames):
        t = max(0,(i-ready)/(len(rows)-1-ready))
        err = pitch(ray(f,"chest","neck"))-neutral-walk.smooth(t)*math.pi/2
        delta = max(delta,abs(err))
        phase = walk.smooth(i/ready) if i<ready else walk.smooth(t)
        a,b = (0,ready) if i<ready else (ready,-1)
        expected = walk.lerp(frames[a]["joints"][0][2],frames[b]["joints"][0][2],phase)
        path = max(path,abs(expected-f["joints"][0][2]))
    check("TIME-11",delta<.0001 and path<.0001,f"pitch {math.degrees(delta):.6f} deg, path {path*1000:.5f} mm")
    head = bones.index("head")
    v = book.sub(rest["tips"][head],rest["joints"][head])
    gaze = max(book.angle_deg(v,book.sub(f["tips"][head],f["joints"][head])) for f in frames)
    check("UPPER-4",gaze<.01,f"gaze {gaze:.5f} deg")
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book",type=Path,required=True)
    parser.add_argument("dump",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import check
        import walk
        data = json.loads(args.dump.read_bytes())
        geo = json.loads(args.dump.with_suffix(".json.geometry").read_bytes())
        source = args.dump.with_suffix(".clip")
        if data["clip"]=="swipe_r":
            source = source.with_name("swipe_l.clip")
        return bool(inspect(data,geo,clip_info(source),check,walk))


if __name__=="__main__":
    sys.exit(main())
