"""Recover the reel from both played contacts and independently test Dwar's linkage."""
import argparse
import json
import math
from pathlib import Path
import sys
import struct
import tempfile

from compendium import unpack, clip_info

ROOT = Path(__file__).resolve().parents[1]


def inspect(file, hand, walk):
    data = json.loads(file.read_bytes())
    meta = clip_info(file.with_suffix("").with_suffix(".clip"))
    name = meta["name"]
    if name not in ("fish_wait","fish_fight","fish_reel","fish_strike","fish_cast"):
        raise ValueError("Expected a fishing action")
    events = {e["name"]:e["time"] for e in meta["events"]}
    cycle = name in ("fish_wait","fish_fight","fish_reel")
    total = meta["count"]-1
    duration = total*meta["step"]
    fps = data["fps"]
    frames = data["frames"]
    if (cycle!=meta["loops"] or fps<60 or len(frames)!=(3*total if cycle else total+1)
            or {(x["hand"],x["prop"]) for x in meta["held"]}!={(1,"rod"),(0,"rod_knob")}):
        raise ValueError("Require complete key coverage and both physical holds")
    if abs(fps*duration-total)>1e-3:
        raise ValueError("Export at each native sample")
    bad = []
    def gate(rule,ok,line):
        print("PASS" if ok else "FAIL",rule,line)
        if not ok:
            bad.append(rule)
    # The engine stores decimal JSON as f32 and compares the end
    # sample directly to each grip's inclusive upper bound.
    def f32(value):
        return struct.unpack("<f",struct.pack("<f",value))[0]
    end = f32(f32(meta["step"])*total)
    gate("HAND-8",all(x["from"]==0 and f32(x["to"])==end for x in meta["held"]) and
         len(meta["contacts"])==2 and all(x["from"]==0 and f32(x["to"])==end for x in meta["contacts"]),
         f"both holds and both supports include final key at {end:.9f} s")
    rod = json.loads((ROOT/"assets/props/rod.json").read_text())
    knob = json.loads((ROOT/"assets/props/rod_knob.json").read_text())["shapes"][0]
    points = {p["name"]:p["at"] for p in rod["points"]}
    axis = points["reel_axis"]
    here = points["reel_handle"]
    # gear_mesh.blood uses a shaft from -6 to -40 mm relative to
    # CRANK and an 80 mm offset. fishing_rod.blood puts the pivot
    # 337.5 mm forward from a butt 357.5 mm behind the grip.
    gate("RIG-8",math.dist(axis,(-.030,-.092,.3575-.3375))<1e-6 and
         math.dist(here,(-.030-(.006+.040)/2,-.092+.080,.020))<1e-6 and
         abs(math.dist(knob["from"],knob["to"])-(.040-.006))<1e-6,"rod and reel mesh sites")
    shaft = rod["shapes"][0]
    gate("HAND-4", abs(shaft["radius"]-.0155)<1e-6 and
         math.dist(shaft["from"],(0,0,.3575-.16))<1e-6 and
         math.dist(shaft["to"],(0,0,.3575-.28))<1e-6 and
         abs(knob["radius"]-.011)<1e-6, "handle and knob dimensions")
    rate = math.floor((60/16)/hand.reach_time(2*math.pi*.080,2*knob["radius"]))
    turns = rate if name=="fish_reel" else 0
    if turns:
        gate("HAND-7",abs(events["turn"]*turns-duration)<1e-5,f"{turns} turns in {duration:.6f} s")
    marks = [row["marks"] for row in frames]
    extent = [math.atan2(m["forward"][1],-m["forward"][2]) for m in marks]
    peak = min(extent),max(extent)
    largest = geometry = crank = 0
    for i,(m,angle) in enumerate(zip(marks,extent)):
        # Local -Z points forward. Unit upward in the pitched rod frame.
        up = (0,math.cos(angle),math.sin(angle))
        forward = m["forward"]
        rel = [x-y for x,y in zip(m["knob_from_wrist"],m["axis"])]
        y = sum(u*v for u,v in zip(up,rel))
        z = -sum(u*v for u,v in zip(forward,rel))
        phase = math.atan2(z,y)
        target = -math.tau*turns*(i%total)/total
        crank = max(crank,.080*abs(math.remainder(phase-target,math.tau)))
        largest = max(largest,math.dist(m["knob_from_wrist"],m["crank"]))
        center = [m["rod"][k]+axis[0]*(k==0)+up[k]*axis[1]-forward[k]*axis[2] for k in range(3)]
        geometry = max(geometry,math.dist(m["axis"],center))
    gate("USE-2",max(crank,largest,geometry)<.001,
         f"{len(frames)} samples. Grip {largest*1000:.5f} mm, crank arc {crank*1000:.5f} mm, pivot {geometry*1000:.5f} mm")
    if cycle:
        gate("UPPER-6",abs(duration-60/16)<1e-5 and peak[1]-peak[0]<1e-4,
             f"steady {math.degrees(peak[0]):.3f} degrees, {duration:.4f} s")
    else:
        cast = name=="fish_cast"
        trigger = events["release" if cast else "hook"]
        gate("POSE-1",abs(trigger-.4)<1e-5 and abs(extent[0]-extent[-1])<1e-4,
             f"event {trigger:.5f}, recovered {math.degrees(extent[-1]):.3f} degrees")
        gate("POSE-3",peak[0]<extent[0]<peak[1] and ((extent.index(peak[1])<extent.index(peak[0]))==cast),
             f"arc {math.degrees(peak[0]):.4f}..{math.degrees(peak[1]):.4f} degrees")
        start = .4-.145 if cast else .2
        finish = 2*(.4-.017)-start if cast else .4
        a,b = (peak[1],peak[0]) if cast else peak
        error = 0
        for i,actual in enumerate(extent):
            t = i/fps
            if t<start:
                expected = walk.lerp(extent[0],a,walk.smooth(t/start))
            elif t<finish:
                expected = walk.lerp(a,b,walk.smooth((t-start)/(finish-start)))
            else:
                ready = finish if cast else finish+1/30
                expected = walk.lerp(b,extent[0],walk.smooth(max(0,(t-ready)/(duration-ready))))
            error = max(error,abs(actual-expected))
        gate("TIME-11",error<.001,f"pitch error {math.degrees(error):.6f} degrees")
        if cast:
            # U19 ordering and drive speeds recovered from the played
            # axes. Each peak is a difference across two adjacent keys.
            peaks = []
            times = []
            for label,back,peak_time,factor in (
                    ("hips_axis",.270,.112,521),("chest_axis",.241,.053,854),("forward",.145,.017,1421)):
                curve = [math.atan2(m[label][1],-m[label][2]) for m in marks]
                onset = .4-back
                fastest = .4-peak_time
                finish = 2*fastest-onset
                strength = factor/1421*(finish-onset)/(2*(.145-.017))
                above,below = (a-extent[0])*strength,(b-extent[0])*strength
                diff = 0
                for i,y in enumerate(curve):
                    t = i/fps
                    goal = walk.lerp(0,above,walk.smooth(t/onset)) if t<onset else (
                        walk.lerp(above,below,walk.smooth((t-onset)/(finish-onset))) if t<finish else
                        walk.lerp(below,0,walk.smooth((t-finish)/(duration-finish))))
                    diff=max(diff,abs(y-curve[0]-goal))
                fastest_speed,i=max(((curve[i]-curve[i+1])*fps,i) for i in range(round(onset*fps),round(finish*fps)))
                peaks.append(fastest_speed)
                times.append((i+.5)/fps)
                gate("UPPER-10",diff<.001 and abs(times[-1]-fastest)<=1/fps,
                     f"{label} error {math.degrees(diff):.6f} degrees, peak {times[-1]:.6f} s")
            gate("UPPER-10",times[0]<times[1]<times[2] and 0<peaks[0]<peaks[1]<peaks[2],
                 f"peak speeds {[round(math.degrees(x),2) for x in peaks]} deg/s")
            top = max(range(round(start*fps),round(finish*fps)),key=lambda i:extent[i]-extent[i+1])
            gate("UPPER-10",abs((top+.5)/fps-.383)<=1/fps and extent[round(trigger*fps)]>peak[0],
                 f"forward peak {(top+.5)/fps:.6f} s, release {trigger:.6f} s")
    return not bad


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--book",type=Path,required=True)
    p.add_argument("hands",type=Path,nargs="+")
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import hand
        import walk
        results = [inspect(file,hand,walk) for file in args.hands]
    sys.exit(not all(results))
