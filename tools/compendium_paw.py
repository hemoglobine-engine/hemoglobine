"""Check stored paw targets by calling the supplied walk.py on the two measured soles."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack
from compendium_beast import gait_row


def measure(data, walk, chapter, speed, gait_name):
    if data["creature"] != "bear":
        raise ValueError("Expected the full sole and hinged toes of the bear")
    bones = data["bones"]
    rest = dict(zip(bones, data["rest"]["joints"]))
    sites = dict(zip(data["sites"], data["rest"]["sites"]))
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
        ankle, toe = "foot_"+leg, "toes_"+leg
        fore = leg.startswith("front")
        root = ("upperarm_" if fore else "thigh_")+leg[-1]
        heel, tip = sites["heel_"+leg], sites["toe_"+leg]
        hinge = rest[toe][1]
        rig = walk.Rig(abs(rest["thigh_l"][0]), length("thigh_l", "calf_l"),
                       length("calf_l", "foot_hind_l"), rest[ankle][1],
                       heel[2]-rest[ankle][2], heel[2]-rest[toe][2], heel[2]-tip[2],
                       length("upperarm_l", "thigh_l"), abs(rest["upperarm_l"][0]),
                       length("upperarm_l", "lowerarm_l"), length("lowerarm_l", "foot_front_l"),
                       length("neck", "head"), 0)
        limit = walk.TABLES["walk_5"]["scalars"]["speed_hat"]["mean"]*math.sqrt(walk.G*rig.L)
        gait = walk.Gait(min(limit, speed), rig.L)
        # First recorded ball peak before the middle of swing.
        peak = 0
        for k in range(1, spans//2):
            if gait.curve("ball_up_mL", gait.duty+k*(1-gait.duty)/spans) < gait.curve(
                "ball_up_mL", gait.duty+peak*(1-gait.duty)/spans):
                break
            peak = k
        peak /= spans
        recorded = gait.num("stride_length_L")*rig.L
        errors = []
        for i in range(spans):
            p = (i-round(offset*spans))%spans / spans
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
                x = walk.lerp(x, landing, walk.smooth((p-walk.FIXED_FROM)/(1-walk.FIXED_FROM)))
                if fore and u < .5:
                    pitch -= 24*walk.smooth(u/peak if u < peak else (.5-u)/(.5-peak))
            # Work back from the actual sole pivot to the ankle.
            th, ph = math.radians(pitch), math.radians(bend)
            h = hinge if pitch < 0 else 0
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
    parser.add_argument("--gait", choices=["walk", "gallop"], required=True)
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
