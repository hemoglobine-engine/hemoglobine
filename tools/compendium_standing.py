"""Independently reconstruct WALK-11 and C22 support, sway and IK targets."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack
from compendium_walk import vectors
from compendium_crouch import same


def standing(w, rig, height, gait, t, hurt):
    add, mul, rot = w.add, w.mul, w.rotate
    up, forward, left = w.UP, w.FWD, w.LEFT
    half = max(rig.hip_half, gait.width / 2)
    x = gait.width * (w.smooth(t % 10 / (10 - 7.5)) - 0.5) * (1 if t % 20 < 10 else -1)
    ahead = 0.066 * height
    z = ahead + 0.01 * math.sin(2 * math.pi * t * 0.6)
    normal = w.leg_length(rig, w.knee_of(gait, 0))
    y = rig.ankle_up + math.sqrt(normal**2 - z**2 - (abs(x) + abs(half-rig.hip_half))**2)
    back = 0
    if hurt:
        back = math.sqrt(ahead**2 + w.leg_length(rig, w.MIN_KNEE)**2 - normal**2) - ahead
        full = rig.thigh + rig.shank
        horizontal = math.hypot(x + rig.hip_half - half, z + back)
        reach = full * w.soft_reach(math.hypot(horizontal, y - rig.ankle_up) / full)
        y = min(y, rig.ankle_up + math.sqrt(reach**2 - horizontal**2))

    result = {"root": (0, 0, 0), "head_forward": forward}
    pelvis = result["pelvis"] = (x, y, z)
    chest = result["chest"] = add(pelvis, mul(up, rig.spine))
    result["spine"] = add(pelvis, mul(up, 0.3 * rig.spine))
    result["head"] = add(chest, mul(up, rig.neck_head))
    for n, s in (("l", 1), ("r", -1)):
        yaw = math.radians(7) if hurt and s == 1 else 0
        ahead = result["foot_forward_" + n] = rot(forward, up, yaw)
        hip = result["hip_" + n] = add(pelvis, mul(left, s * rig.hip_half))
        ankle = result["ankle_" + n] = (s * half, rig.ankle_up, -back if s == 1 else 0)
        pole = w.unit(add(forward, ahead))
        knee, _, _ = w.two_bone(hip, ankle, rig.thigh, rig.shank, pole)
        result["knee_" + n] = knee
        heel = result["heel_" + n] = w.sub(w.sub(ankle, mul(up, rig.ankle_up)), mul(ahead, rig.ankle_fwd))
        result["ball_" + n] = add(heel, mul(ahead, rig.ball_fwd))
        result["toe_" + n] = add(heel, mul(ahead, rig.toe_fwd))
        out = math.radians(rig.arm_hang_out)
        upper = add(mul(up, -math.cos(out)), mul(left, s * math.sin(out)))
        shoulder = result["shoulder_" + n] = add(chest, mul(left, s * rig.shoulder_half))
        elbow = result["elbow_" + n] = add(shoulder, mul(upper, rig.upper_arm))
        fore = rot(upper, w.unit(w.cross(upper, forward)), math.radians(gait.mean("elbow_flex")))
        result["wrist_" + n] = add(elbow, mul(fore, rig.forearm))
    return result


def audit(w, folder, name):
    kind = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())["kind"]
    if kind not in ("idle", "limp_stand"):
        raise ValueError(f"{name}: expected standing source")
    sheet = json.loads((folder / f"{name}.rig.json").read_bytes())
    rig = w.Rig(**{k: v for k, v in sheet.items() if k not in ("height", "hinge_up")})
    gait = w.Gait(0, rig.L)
    goals = json.loads((folder / f"{name}.targets.json").read_bytes())
    worst, count = 0, 0
    if len(goals) != 3601:
        raise ValueError("UPPER-7: expected a 60 s common period and the closing key")
    for i, goal in enumerate(goals):
        expected = standing(w, rig, sheet["height"], gait, i / 60, kind == "limp_stand")
        for field, a, b in vectors(w, goal, expected):
            distance = math.dist(a, b)
            same(f"{field}, frame {i}", distance, 0, 1e-8)
            worst, count = max(worst, distance), count + 1
    frames = json.loads((folder / f"{name}.json").read_bytes())["frames"]
    error = max(math.dist(f["ankle_" + side], (-x, y, -z))
                for side in "lr" for x, y, z in [expected["ankle_" + side]] for f in frames)
    print(f"{name}: {count} vectors, max error {worst:.4g}, {len(frames)} played, ankle error {error * 1000:.4f} mm")
    if error > 0.0001:
        raise ValueError("FEET-7: standing ankle missed its mark")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        sys.path.insert(0, str(unpack(args.book, Path(folder))))
        import walk
        for name in args.names:
            audit(walk, args.folder, name)


if __name__ == "__main__":
    main()
