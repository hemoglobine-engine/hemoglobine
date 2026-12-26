"""Check stored paw targets by calling the supplied walk.py on the two measured soles."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import gait_row


def flat_sole(rig, gait, walk, duty, distance, rotary_keys=None):
    length = gait.num("stride_length_L")*rig.L
    d = gait.duty
    first = math.floor(100*d)/100
    def adjust(p, end=False):
        rate = (gait.curve("ball_fwd_stride",p+.01,end)-gait.curve("ball_fwd_stride",p))*100
        return -(1-duty)/duty-(rate-1)*(1-d)/d
    if rotary_keys:
        curve = [gait.curve("ball_up_mL",d+i*(1-d)/rotary_keys) for i in range(rotary_keys//2)]
        peak = next(i-1 for i in range(1,len(curve)) if curve[i]<curve[i-1])/rotary_keys
    def raw(u):
        p = d+u*(1-d)
        x, y, pitch, toe = walk.swing_foot(rig, gait, p, length, slow0=1)
        x -= walk.lerp(walk.stance_foot(rig,gait,d)[0],walk.stance_foot(rig,gait,0)[0],walk.smooth(u))
        a = max(0, 1-u/peak) if rotary_keys else 1-u
        b = max(0, 1-(1-u)/peak) if rotary_keys else u
        share = 1-(p-x/length)/d+adjust(first)*u*a*a+adjust(.99,True)*b*b*(u-1)
        return share, walk.low_point(rig,y,pitch,toe)*walk.smooth(min(1, min(u,1-u)*(1-duty)/.03))
    def arch(u):
        return math.sin(math.pi*u)*math.sin(math.pi*u/2)
    lift = max(0,max((gait.num("toe_clearance_mm")/1000-raw(i/20)[1])/arch(i/20) for i in range(4,20)))
    factor = min(.020,max(.013,gait.num("toe_clearance_mm")/1000))/(raw(.5)[1]+lift*arch(.5))
    def at(p):
        if p < duty:
            return (p-duty/2)*distance, 0.
        u = (p-duty)/(1-duty)
        fraction, y = raw(u)
        height = (y+lift*arch(u))*factor
        if u < .5:
            t = .03/(1-duty)
            missing = max(0,(.0051 if duty==.45 else .0011)-(raw(t)[1]+lift*arch(t))*factor)
            height += missing*walk.smooth(u/t if u < t else (.5-u)/(.5-t))
        elif duty == .45:
            height *= walk.smooth(min(1,2*(1-p)/(.47-duty)))
        return (.5-fraction)*duty*distance, height
    return at


def measure(data, walk, chapter, speed, gait_name):
    hare = data["creature"] == "hare"
    if not hare and data["creature"] != "bear":
        raise ValueError("Expected the full sole and hinged toes of the bear or hare")
    bones = data["bones"]
    rest = dict(zip(bones, data["rest"]["joints"]))
    sites = dict(zip(data["sites"], data["rest"]["sites"]))
    if hare:
        for other, name in zip(("thigh_l","calf_l","foot_hind_l","upperarm_l","lowerarm_l","foot_front_l"),
                               ("thigh_hind_l","shin_hind_l","hoof_hind_l","thigh_front_l","shin_front_l","hoof_front_l")):
            rest[other] = rest[name]
    spans = data["spans"]
    if not data["loop"] or len(data["frames"]) != 3*spans:
        raise ValueError("WORK-5 requires three complete strides")
    *offsets, duty = gait_row(chapter, gait_name)
    period = spans / data["fps"]
    stride = speed * period
    def length(a, b):
        return math.dist(rest[a], rest[b])
    status = 0
    for leg, offset in zip(("hind_l", "hind_r", "front_l", "front_r"), offsets):
        ankle, toe = ("hoof_" if hare else "foot_")+leg, "toes_"+leg
        fore = leg.startswith("front")
        root = ("upperarm_" if fore else "thigh_")+leg[-1]
        if hare and fore:
            ankle = toe
        heel, tip = sites["heel_"+leg], sites["toe_"+leg]
        hinge = rest[toe][1]
        ball = sites["toe_in_"+leg] if hare and fore else rest[toe]
        rig = walk.Rig(abs(rest["thigh_l"][0]), length("thigh_l", "calf_l"),
                       length("calf_l", "foot_hind_l"), rest[ankle][1],
                       heel[2]-rest[ankle][2], heel[2]-ball[2], heel[2]-tip[2],
                       length("upperarm_l", "thigh_l"), abs(rest["upperarm_l"][0]),
                       length("upperarm_l", "lowerarm_l"), length("lowerarm_l", "foot_front_l"),
                       length("neck", "head"), 0)
        limit = walk.TABLES["walk_5"]["scalars"]["speed_hat"]["mean"]*math.sqrt(walk.G*rig.L)
        gait = walk.Gait(min(limit, speed), rig.L)
        if hare:
            at = flat_sole(rig, gait, walk, duty, stride, 400 if gait_name=="gallop" else None)
            start = rest[ankle]
            if not fore:
                # The full line may move laterally to clear the other pair.
                # Measure that one displacement, then require every frame
                # including all left and right swing phases to keep it.
                mark = data["frames"][0]["joints"][bones.index(ankle)][0]
                opposite = data["frames"][0]["joints"][bones.index(ankle[:-1]+("l" if leg.endswith("r") else "r"))][0]
                if abs(mark+opposite)>.0001 or not -1e-7<=abs(mark)-abs(start[0])<=abs(start[0])+1e-7:
                    raise ValueError("Asymmetric or out-of-range paw track")
                start = mark,start[1],start[2]
            errors = []
            for j, f in enumerate(data["frames"]):
                z, y = at((j-round(offset*spans)) % spans/spans)
                goal = start[0], start[1]+y, start[2]+z-stride*j/spans
                errors.append((math.dist(goal, f["joints"][bones.index(ankle)]), j))
            worst, frame = max(errors)
            print(leg, len(errors), f"targets, worst FEET-7 error {1000*worst:.5f} mm at frame {frame}")
            status |= int(worst >= .0001)
            continue
        # First recorded ball peak before the middle of swing.
        peak = 0
        for k in range(1, spans//2):
            if gait.curve("ball_up_mL", gait.duty+k*(1-gait.duty)/spans) < gait.curve(
                "ball_up_mL", gait.duty+peak*(1-gait.duty)/spans):
                break
            peak = k
        peak /= spans
        recorded = gait.num("stride_length_L")*rig.L
        rotary = gait_name == "gallop"
        def arch(u):
            return math.sin(math.pi*u)*math.sin(math.pi*u/2)
        lift = 0
        if rotary:
            for k in range(4,20):
                u = k/20
                phase = gait.duty + u*(1-gait.duty)
                foot = walk.swing_foot(rig, gait, phase, recorded)
                clear = walk.low_point(rig, *foot[1:])*walk.smooth(min(u,1-u)*(1-duty)/.03)
                lift = max(lift, (gait.num("toe_clearance_mm")/1000-clear)/arch(u))
        errors = []
        for i in range(spans):
            p = (i-round(offset*spans))%spans / spans
            now = p
            if rotary:
                knot = min((0,duty,1), key=lambda v: abs(p-v))
                u = min(1,abs(p-knot)/.03)
                p = knot + (p-knot)*(2*u-u*u)
            assert abs(offset*spans-round(offset*spans)) < 1e-6
            if p < duty:
                x, y, pitch, bend = walk.stance_foot(rig, gait, p*gait.duty/duty)
                x += stride*(duty/2-p)
            else:
                u = (p-duty)/(1-duty)
                phase = gait.duty + u*(1-gait.duty)
                x, y, pitch, bend = walk.swing_foot(rig, gait, phase, recorded)
                # Remove recorded translation. Adjust the distance
                # between prints with MOVE-3 and TIME-11.
                x += recorded*(gait.duty/2-phase)
                x += (stride*duty-recorded*gait.duty)*(walk.smooth(u)-.5)
                landing = stride*(1+duty/2-p) + rig.ball_fwd*math.cos(math.radians(pitch))
                lock = walk.FIXED_FROM
                window = 1-lock-(.03 if rotary else 0)
                x = walk.lerp(x, landing, walk.smooth((p-lock)/window))
                if fore and u < .5:
                    pitch -= 24*walk.smooth(u/peak if u < peak else (.5-u)/(.5-peak))
                y += lift*arch(u)
            # Work back from the actual sole pivot to the ankle.
            x += stride*(p-now)
            th, ph = math.radians(pitch), math.radians(bend)
            h = hinge if pitch < 0 else 0
            if rotary and p >= duty:
                h = hinge*walk.smooth(1-u)
            x -= h*math.sin(ph)+(rig.ankle_up-h)*math.sin(th)+(rig.ball_fwd-rig.ankle_fwd)*math.cos(th)
            y += h*math.cos(ph)+(rig.ankle_up-h)*math.cos(th)-(rig.ball_fwd-rig.ankle_fwd)*math.sin(th)
            for j in range(i, 3*spans, spans):
                desired = (rest[ankle][0], y, rest[root][2]+rig.ankle_fwd-x-stride*j/spans)
                errors.append((math.dist(desired, data["frames"][j]["joints"][bones.index(ankle)]), j))
        worst, frame = max(errors)
        print(leg, len(errors), f"targets, worst FEET-7 error {1000*worst:.5f} mm at frame {frame}")
        status |= int(worst >= .0001)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--speed", type=float, required=True)
    parser.add_argument("--gait", choices=["walk", "trot", "gallop"], required=True)
    parser.add_argument("keys", type=Path, help="animal-motion at the stored interval")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        code = unpack(args.book, Path(tmp))
        sys.path.insert(0, str(code))
        import walk
        chapter = next((code.parent/"chapters").glob("12-*.md")).read_text()
        return measure(json.loads(args.keys.read_bytes()), walk, chapter, args.speed, args.gait)


if __name__ == "__main__":
    sys.exit(main())
