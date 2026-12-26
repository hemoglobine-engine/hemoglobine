"""Check every stored dog print against the BEAST-2 clock and walk.py."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import gait_row


def compare(data, walk, chapter, speed, gait, width):
    n = data["spans"]
    if data["creature"] != "dog" or not data["loop"] or len(data["frames"]) != n*3:
        raise ValueError("Expected three whole dog strides at the stored frame rate")
    *offsets, duty = gait_row(chapter, gait)
    rest = dict(zip(data["bones"], data["rest"]["joints"]))
    sites = dict(zip(data["sites"], data["rest"]["sites"]))
    def length(a, b):
        return math.dist(rest[a], rest[b])
    heel = sites["pad_hind_l"][2]
    rig = walk.Rig(abs(rest["thigh_l"][0]), length("thigh_l", "calf_l"),
                   length("calf_l", "toes_hind_l"), rest["toes_hind_l"][1],
                   heel-rest["toes_hind_l"][2], heel-sites["toe_in_hind_l"][2],
                   heel-sites["toe_hind_l"][2], length("thigh_l", "upperarm_l"),
                   abs(rest["upperarm_l"][0]), length("upperarm_l", "lowerarm_l"),
                   length("lowerarm_l", "toes_front_l"), length("neck_01", "head"), 0)
    limit = walk.TABLES["walk_5"]["scalars"]["speed_hat"]["mean"] * math.sqrt(walk.G*rig.L)
    g = walk.Gait(min(speed, limit), rig.L)
    recorded = g.num("stride_length_L")*rig.L
    stride = speed * n / data["fps"]
    def arch(s):
        return math.sin(math.pi*s)*math.sin(math.pi*s/2)
    def sample(s):
        p = g.duty+(1-g.duty)*s
        x,y,angle,toe = walk.swing_foot(rig,g,p,recorded,slow0=1)
        low = walk.low_point(rig,y,angle,toe)
        rise = (1-duty)/(.47-duty) if gait == "trot" else 2
        return x, low*walk.smooth(min(s,1-s)*rise)
    height = g.num("toe_clearance_mm")/1000
    lift = max([0]+[height*(1 if gait == "trot" else 1/arch(i/20))-sample(i/20)[1]/arch(i/20) for i in range(4,20)])
    first = math.floor(g.duty*100)/100
    def gradient(p):
        return (g.curve("ball_fwd_stride",p+.01,p==.99)-g.curve("ball_fwd_stride",p))*100
    def correction(p):
        return -(1-duty)/duty - (gradient(p)-1)*(1-g.duty)/g.duty
    old = walk.stance_foot(rig,g,g.duty)[0]
    new = walk.stance_foot(rig,g,0)[0]
    status = 0
    for leg, offset in zip(("hind_l","hind_r","front_l","front_r"),offsets):
        tip = "toes_"+leg
        fore = leg.startswith("front")
        root = ("upperarm_" if fore else "thigh_")+leg[-1]
        x,y,_ = rest[tip]
        x += math.copysign(width,x) if fore else 0
        errors = []
        for i,f in enumerate(data["frames"]):
            p = (i-round(offset*n))%n/n
            up = 0
            reach = stride*(duty/2-p)
            if p >= duty:
                s = (p-duty)/(1-duty)
                ball,up = sample(s)
                up += lift*arch(s)
                progress = (ball-walk.lerp(old,new,walk.smooth(s)))/recorded
                share = (progress-s*(1-g.duty))/g.duty
                share += s*(1-s)**2*correction(first)+(s-1)*s*s*correction(.99)
                reach = stride*duty*(share-.5)
            wanted = (x,y+up,rest[root][2]-reach-stride*i/n)
            errors.append((math.dist(f["joints"][data["bones"].index(tip)],wanted),i))
        worst,i = max(errors)
        print(f"{leg} {len(errors)} targets, worst FEET-7 error {worst*1000:.5f} mm at frame {i}")
        status |= int(worst >= .0001)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book",type=Path,required=True)
    parser.add_argument("--request",type=Path,required=True)
    parser.add_argument("--width-mm",type=float,required=True,help="UPPER-3 passing width reported by studio")
    parser.add_argument("keys",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0,str(code))
        import walk
        chapter = next((code.parent/"chapters").glob("12-*.md")).read_text()
        request = json.loads(args.request.read_bytes())
        return compare(json.loads(args.keys.read_bytes()),walk,chapter,request["speed"],
                       request["gait"],args.width_mm/1000)


if __name__ == "__main__":
    sys.exit(main())
