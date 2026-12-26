"""Measure a played two-foot hop and its fixed toe and COM constraints."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import time_checks


def inspect(data, book):
    frames, bones, sites = data["frames"], data["bones"], data["sites"]
    fps, rest = data["fps"], data["rest"]
    if (data["creature"]!="bird" or data["clip"]!="hop" or data["loop"] or
            len(frames) != data["spans"]+1 or fps < 1000 or any(data["travel"])):
        raise ValueError("Expect the complete local hop at native or higher resolution")
    inputs = json.loads((Path(__file__).resolve().parents[1] /
                         "assets/animation/bird/compendium/hop.json").read_bytes())
    a, b = [round(inputs[k]*fps) for k in ("leave","touch")]
    errors = []

    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            errors.append(rule)

    check("RIG-5", data["limits"], f"{len(frames)} samples")
    time_checks(check, frames, bones, rest["joints"][0][1], fps, book)
    pairs = data["proximity"]
    check("UPPER-3", len(pairs) == len(frames) and all(
        p["tested"] and p["gap"] >= 0 for p in pairs), f'min {1000*min(p["gap"] for p in pairs):.4f} mm')
    active = [[i <= a or i >= b]*2 for i in range(len(frames))]
    check("FEET-3", active == data["active"], f"leave {a}, land {b}")
    flight = (b-a)/fps
    height = 9.81*flight**2/8
    scale = math.sqrt(height/.287)  # R24 and POSE-4
    # Check all three axes. A parabola through the pelvis alone can
    # hide a change of speed caused by leg movement in the air.
    com = [f["com"] for f in frames]
    deviations = []
    for i in range(a,b+1):
        t = (i-a)/fps
        deviations.append(math.dist(com[i],book.add(com[a],(0,9.81*t*(flight-t)/2,0))))
    check("JUMP-1", max(deviations)<.0001,
          f"rise {1000*height:.5f} mm, worst COM error {1000*max(deviations):.5f} mm")
    hip = [f["joints"][bones.index("pelvis")][1] for f in frames]
    low = min(range(a), key=hip.__getitem__)
    dip = (com[0][1]-com[low][1])/scale**2
    check("JUMP-2", .08 <= dip <= .16 and 0 < low < a and hip[a] > hip[0],
          f"dip {1000*(hip[0]-hip[low]):.5f} mm, scaled COM {dip:.5f} m")
    for side in "lr":
        toe, heel = [sites.index(k+"_"+side) for k in ("toe","heel")]
        slip = max(math.dist(f["sites"][toe],rest["sites"][toe]) for i,f in enumerate(frames)
                   if active[i][0])
        ground = min(f["sites"][toe][1] for f in frames[a+1:b])
        check("FEET-1", slip < .00005 and ground > 0,
              f"{side} drift {1000*slip:.5f} mm, in-air minimum {1000*ground:.4f} mm")
        angles = []
        for f in frames:
            h,k,p = [f["joints"][bones.index(k+"_"+side)] for k in ("thigh","calf","foot")]
            angles.append(book.angle_deg(book.sub(k,h),book.sub(p,k)))
        j = min(range(a,b),key=angles.__getitem__)
        toe_at_hit = book.sub(frames[b]["sites"][heel],frames[b]["sites"][toe])
        pitch = math.degrees(math.asin(toe_at_hit[1]/book.length(toe_at_hit)))
        check("JUMP-4", abs((b-j)/fps-.055*scale) <= .001 and
              6-.001 <= angles[j] <= 8 and 16-.001 <= angles[b] <= 18 and 8-.001 <= pitch <= 21,
              f"{side} minimum {angles[j]:.4f}°, knee {angles[b]:.4f}°, toe {pitch:.4f}°")
        peak = max(range(b,len(hip)),key=angles.__getitem__)
        check("JUMP-5", math.isclose(angles[peak],76,abs_tol=.01) and
              abs((peak-b)/fps-.23*scale) < .07*scale,
              f"{side} peak {angles[peak]:.5f}° after {(peak-b)/fps:.5f} s")
    before, after = [(hip[i]-hip[i-1])*fps for i in (b,b+1)]
    check("JUMP-5", before < 0 and after < 0 and abs(after/before-1) < .2,
          f"arrival {before:.5f} to {after:.5f} m/s")
    back = max(math.dist(p,q) for key in ("joints","tips","sites")
               for p,q in zip(frames[0][key],frames[-1][key]))
    check("WORK-2", back < .0001, f"return {1000*back:.4f} mm")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("dump",type=Path)
    parser.add_argument("--faults",action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import check
        data = json.loads(args.dump.read_bytes())
        errors = inspect(data,check)
        if args.faults:
            print("WORK-12 displace apex and first toe")
            flight = [i for i,row in enumerate(data["active"]) if not any(row)]
            data["frames"][flight[len(flight)//2]]["com"][0] += .01
            data["frames"][0]["sites"][data["sites"].index("toe_l")][1] += .01
            if not {"JUMP-1","FEET-1"}.issubset(inspect(data,check)):
                raise ValueError("Undetected fault")
        return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
