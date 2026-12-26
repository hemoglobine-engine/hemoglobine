"""Check JUMP-1..5 grounded poses from the reference tables and measured rig."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack
from compendium_crouch import same
from compendium_walk import vectors, xyz


def chain(w, rig, gait, sheet, key, actual):
    """FEET-6 and FEET-8. Resolve the leg triangle over the measured hinge."""
    add, sub, mul, rot = w.add, w.sub, w.mul, w.rotate
    up, forward, left = w.UP, w.FWD, w.LEFT
    pitch, lean, swing = (math.radians(key[field]) for field in ("pitch", "lean", "arm"))
    trunk = rot(up, left, lean)
    result = {"root": (0, 0, 0), "head_forward": forward}
    pelvis = result["pelvis"] = (0, key["rise"], key["ahead"])
    chest = result["chest"] = add(pelvis, mul(trunk, rig.spine))
    result["spine"] = add(pelvis, mul(trunk, 0.3 * rig.spine))
    result["head"] = add(chest, mul(up, rig.neck_head))
    b = rig.ball_fwd - rig.ankle_fwd
    h = rig.ankle_up - sheet["hinge_up"]
    arm_bend = math.radians(gait.mean("elbow_flex"))
    outward = math.radians(rig.arm_hang_out)
    for i, (n, s) in enumerate((("l", 1), ("r", -1))):
        hip = result["hip_" + n] = add(pelvis, mul(left, s * rig.hip_half))
        along = rot(forward, left, -pitch)
        normal = rot(up, left, -pitch)
        hinge = (hip[0], sheet["hinge_up"], b)
        ankle = result["ankle_" + n] = add(sub(hinge, mul(along, b)), mul(normal, h))
        same("JUMP knee", math.dist(hip, ankle), w.leg_length(rig, key["knee"]), 1e-8)
        knee, _, error = w.two_bone(hip, ankle, rig.thigh, rig.shank, forward)
        same("FEET-7", error, 0, 0.0001)
        result["knee_" + n] = knee
        result["foot_forward_" + n] = forward
        result["heel_" + n] = sub(hinge, mul(along, rig.ball_fwd))
        result["ball_" + n] = hinge
        result["toe_" + n] = add(hinge, mul(forward, rig.toe_fwd - rig.ball_fwd))
        upper = add(mul(left, s * math.sin(outward)), mul(rot(mul(up, -1), left, -swing), math.cos(outward)))
        shoulder = result["shoulder_" + n] = add(chest, mul(left, s * rig.shoulder_half))
        elbow = result["elbow_" + n] = add(shoulder, mul(upper, rig.upper_arm))
        # RIG-5 chooses the reachable elbow plane. Independently rebuild
        # the wrist from that direction and the measured elbow bend.
        plane = xyz(actual["arms"][i]["forward"])
        same("elbow plane", math.hypot(*plane), 1)
        fore = rot(upper, w.unit(w.cross(upper, plane)), arm_bend)
        result["wrist_" + n] = add(elbow, mul(fore, rig.forearm))
    return result


def flight(folder, name, source):
    """JUMP-1: test every airborne pelvis against actor-space free fall."""
    played = json.loads((folder / f"{name}_passage.json").read_bytes())
    speed, g = source["speed"], source["gravity"]
    same("JUMP-1 gravity", played["gravity"], g)
    drop = source["action"] == "hard"
    launch = 0 if drop else 0.577 + 0.286
    length = speed / g * (1 if drop else 2)
    heights = []
    for i, frame in enumerate(played["frames"]):
        t = i / played["fps"] - launch
        if not 0 <= t <= length:
            continue
        base = speed**2 / (2 * g) if drop else speed * t
        heights.append(frame["pelvis"][1] - base + 0.5 * g * t * t)
    spread = max(heights) - min(heights)
    same("JUMP-1 height residual", spread, 0, 0.0001)
    print(f"JUMP-1: {len(heights)} airborne samples, {spread * 1000:.4f} mm height residual")


def audit(w, folder, name):
    def read(suffix):
        return json.loads((folder / f"{name}{suffix}.json").read_bytes())

    source = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())
    if source["kind"] != "jump_action":
        raise ValueError(f"{name}: expected a grounded jump source")
    launch = source["action"] == "takeoff"
    sheet, plan, targets, playback = map(read, (".rig", ".plan", ".targets", ""))
    rig = w.Rig(**{k: v for k, v in sheet.items() if k not in ("height", "hinge_up")})
    gait = w.Gait(0, rig.L)
    keys = playback["frames"]
    dt = (0.863 if launch else 0.807) / (len(plan) - 1)
    worst, count, feet = 0, 0, 0
    spans, rem = divmod(len(keys) - 1, len(plan) - 1)
    if rem or not spans:
        raise ValueError("TIME-1: plan and playback differ")
    for i, (key, actual) in enumerate(zip(plan, targets, strict=True)):
        result = chain(w, rig, gait, sheet, key, actual)
        for field, a, b in vectors(w, actual, result):
            distance = math.dist(a, b)
            same(f"{field}, frame {i}", distance, 0, 1e-8)
            worst, count = max(worst, distance), count + 1
        for side in "lr":
            x, y, z = result["ankle_" + side]
            feet = max(feet, math.dist((-x, y, -z), keys[i * spans]["ankle_" + side]))
    if feet > 0.0001:
        raise ValueError(f"{name}: missed ankle ({feet * 1000:.3f} mm)")
    print(f"{name}: {count} vectors, {worst:.3g} max, {1000*feet:.4f} mm ankle")
    if launch:
        depth = plan[0]["rise"] - min(p["rise"] for p in plan)
        if not 0.12 <= depth <= 0.42:
            raise ValueError(f"JUMP-2: dip {depth}")
        same("R25 knee", max(p["knee"] for p in plan), 108, 0.1)
        low = max(plan, key=lambda p: p["knee"])
        same("R25 time down", next(i for i, p in enumerate(plan) if p["knee"] == low["knee"]) * dt, 0.577, dt)
        same("R25 jump height", source["speed"]**2 / (2 * source["gravity"]), 0.522, 0.088)
        final = (keys[-1]["pelvis"][1] - keys[-2]["pelvis"][1]) * playback["fps"]
        same("JUMP-1 release speed", final, source["speed"], 0.20 * source["speed"])
        print(f"JUMP-2: {depth:.3f} m dip, {final:.4g} m/s before release")
    else:
        speed = (keys[0]["pelvis"][1] - keys[1]["pelvis"][1]) * playback["fps"]
        same("JUMP-4 knee", plan[0]["knee"], 17)
        same("JUMP-5 deepest knee", max(p["knee"] for p in plan), 91.5 if source["action"] == "hard" else 88, 0.1)
        same("JUMP-5 speed", speed, source["speed"], 0.20 * source["speed"])
        print(f"JUMP-5: {speed:.4g} m/s after contact")
        flight(folder, name, source)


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
