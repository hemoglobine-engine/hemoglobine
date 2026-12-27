"""Check directional F22 plans and F13 body targets against the supplied book."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack
from compendium_crouch import DIRECTION, contact, fwd, keys, lagged_arm, same, sole, steady_plant, target, xz
from compendium_walk import vectors, xyz


HURT, SOUND = 0.53, 0.62
PAIR = (HURT + SOUND - 1) / 2
RIGHT = HURT - PAIR


def body(w, rig, gait, sample, phase, heading, limping=False):
    """WALK-6..10 on the F22 ankle targets, followed by F13 orientation."""
    add, sub, mul, rot = w.add, w.sub, w.mul, w.rotate
    left, up, forward = w.LEFT, w.UP, w.FWD
    rad = math.radians
    yaw = heading
    if limping:
        start, end, contact_phase = (0, RIGHT, 0) if phase % 1 < RIGHT else (RIGHT, 1, 0.5)
        t = phase % 1 - start
        phase = contact_phase + t / (2 * (end - start))
    counter = max(abs(gait.curve("pelvis_yaw", i / 100) - gait.curve("shoulder_yaw", i / 100))
                  for i in range(100))
    chest_turn = -max(-rad(30 - counter), min(rad(30 - counter), yaw))
    eyes = max(-rad(20), min(rad(20), yaw))

    def axes(part, pitch=0):
        angle, roll, tilt = (rad(x * gait.slow) for x in (curve(part + "_yaw"), curve(part + "_roll"), pitch))
        return tuple(rot(rot(rot(v, forward, roll), left, tilt), up, yaw + angle) for v in (left, up, forward))

    def curve(name):
        value = gait.curve(name, phase)
        if not limping or not name.startswith("shoulder_"):
            return value
        period = 2 / max(1.45 + 0.35 * gait.v, gait.v / 0.72)
        dt = 2 * period / 100
        old = gait.curve(name, 1, end=True)
        new = gait.curve(name, 0)
        v_old = (old - gait.curve(name, 0.99)) / ((1 - RIGHT) * dt)
        v_new = (gait.curve(name, 0.01) - new) / (RIGHT * dt)
        blend = 0.5
        x = min(1, (phase % 1) * (2 * period * RIGHT) / blend)
        return (value + (1 - x)**2 * (1 + 2*x) * (old - new)
                + x * (1 - x)**2 * blend * (v_old - v_new))

    def arm_curve(name, p):
        if not limping:
            return gait.curve(name, p)
        period = 2 / max(1.45 + 0.35 * gait.v, gait.v / 0.72)
        raw = [gait.curve(name, i / 100) for i in range(100)]
        delayed = lagged_arm(raw, period)
        if name == "elbow_flex":
            p -= (1 / 25) / period
        index, weight = divmod(p % 1 * 100, 1)
        return w.lerp(delayed[int(index) % 100], delayed[(int(index) + 1) % 100], weight)

    result = {"root": xyz(sample["root"])}
    names = ("left", "right")
    for name in names:
        foot = sample[name]
        n = name[0]
        a = math.sin(foot["yaw"]), 0, math.cos(foot["yaw"])
        result["foot_forward_" + n] = a
        along = rot(a, w.cross(up, a), -rad(foot["pitch"]))
        normal = rot(up, w.cross(up, a), -rad(foot["pitch"]))
        toe = rot(a, w.cross(up, a), -rad(foot["toe"]))
        ankle = result["ankle_" + n] = xyz(foot["ankle"])
        heel = result["heel_" + n] = sub(sub(ankle, mul(along, rig.ankle_fwd)), mul(normal, rig.ankle_up))
        ball = result["ball_" + n] = add(heel, mul(along, rig.ball_fwd))
        result["toe_" + n] = add(ball, mul(toe, rig.toe_fwd - rig.ball_fwd))

    side, ahead = (rot(v, up, yaw) for v in (left, forward))
    scale = gait.slow * rig.L / 1000
    offset = add(mul(side, scale * curve("pelvis_side_mL")), mul(ahead, scale * curve("pelvis_fwd_mL")))
    center = add(result["root"], offset)
    hips, _, pole = axes("pelvis", curve("pelvis_tilt"))
    sides = (1, -1)
    phases = [phase % 1, (phase + 0.5) % 1]

    def height(i, wanted=None):
        delta = sub(add(center, mul(hips, sides[i] * rig.hip_half)), result["ankle_" + "lr"[i]])
        knee = w.MIN_KNEE if limping and i == 0 else w.knee_of(gait, phases[i])
        reach = w.leg_length(rig, knee)
        if wanted is not None:
            length = rig.thigh + rig.shank
            reach = length * w.soft_reach(math.hypot(*add(delta, mul(up, wanted))) / length)
        return math.sqrt(max(0, reach**2 - delta[0]**2 - delta[2]**2)) - delta[1]

    front = int(phases[0] >= 0.5)
    load = w.smooth(t / PAIR if limping else phases[front] / (gait.duty - 0.5))
    rise = height(front) * load + height(1-front) * (1-load)
    pelvis = result["pelvis"] = add(center, mul(up, min(height(i, rise) for i in range(2))))
    lean, tilt = (rad(curve(k) * gait.slow) for k in ("trunk_lean", "trunk_side"))
    trunk = up if limping else w.unit(add(up, add(mul(ahead, math.tan(lean)), mul(side, math.tan(tilt)))))
    chest = result["chest"] = add(pelvis, mul(trunk, rig.spine))
    result["spine"] = add(pelvis, mul(trunk, rig.spine * 0.3))
    sl, su, sf = axes("shoulder")
    for i, n in enumerate("lr"):
        hip = result["hip_" + n] = add(pelvis, mul(hips, sides[i] * rig.hip_half))
        knee, ankle, _ = w.two_bone(hip, result["ankle_" + n], rig.thigh, rig.shank, add(pole, result["foot_forward_" + n]))
        result["knee_" + n], result["ankle_" + n] = knee, ankle
        swing = rad(arm_curve("upperarm_flex", phases[i]) * gait.slow)
        out = rad(rig.arm_hang_out + (arm_curve("upperarm_out", phases[i]) - gait.mean("upperarm_out")) * gait.slow)
        bend = rad(gait.mean("elbow_flex") + (arm_curve("elbow_flex", phases[i]) - gait.mean("elbow_flex")) * gait.slow)
        upper = add(mul(sl, sides[i] * math.sin(out)), mul(add(mul(su, -math.cos(swing)), mul(sf, math.sin(swing))), math.cos(out)))
        upper = rot(upper, up, chest_turn)
        shoulder = result["shoulder_" + n] = add(chest, mul(rot(sl, trunk, chest_turn), sides[i] * rig.shoulder_half))
        elbow = result["elbow_" + n] = add(shoulder, mul(upper, rig.upper_arm))
        result["wrist_" + n] = add(elbow, mul(rot(upper, w.unit(w.cross(upper, rot(sf, up, chest_turn))), bend), rig.forearm))
    _, head_up, look = axes("head")
    result["head"] = add(chest, mul(head_up, rig.neck_head))
    result["head_forward"] = rot(look, up, eyes - yaw)
    return result

def run_body(w, run, rig, sheet, gait, sample, phase, yaw):
    """RUN-2,4,7,8 with F13 orientation and the measured F22 prints."""
    add, sub, mul, rot = w.add, w.sub, w.mul, w.rotate
    up = w.UP
    rad = math.radians
    left, ahead = (rot(a, up, yaw) for a in (w.LEFT, w.FWD))
    hip_turn = rad(run.hip_yaw(phase))
    hip_axis = rot(left, up, hip_turn)
    chest_room = rad(30 - 2 * abs(run.hip_yaw(0)))
    chest_turn = -max(-chest_room, min(chest_room, yaw))
    eyes = max(-rad(20), min(rad(20), yaw))
    axis = rot(up, left, rad(10))
    shoulder_axis = rot(rot(left, up, -hip_turn), axis, chest_turn)
    result = {"root": xyz(sample["root"])}
    pelvis = result["pelvis"] = add(result["root"], mul(up, gait.height(2 * phase)))
    chest = result["chest"] = add(pelvis, mul(axis, rig.spine))
    result["spine"] = add(pelvis, mul(axis, 0.3 * rig.spine))
    result["head"] = add(chest, mul(up, rig.neck_head))
    result["head_forward"] = rot(w.FWD, up, eyes)
    for side, s in (("left", 1), ("right", -1)):
        n = side[0]
        q = phase + (0 if s == 1 else 0.5)
        foot = sample[side]
        a = result["foot_forward_" + n] = rot(w.FWD, up, foot["yaw"])
        along = rot(a, w.cross(up, a), -rad(foot["pitch"]))
        normal = rot(up, w.cross(up, a), -rad(foot["pitch"]))
        toe = rot(a, w.cross(up, a), -rad(foot["toe"]))
        x, y, z = target(foot, sheet)
        ankle = -x, y, -z
        heel = result["heel_" + n] = sub(sub(ankle, mul(along, rig.ankle_fwd)), mul(normal, rig.ankle_up))
        ball = result["ball_" + n] = add(heel, mul(along, rig.ball_fwd))
        result["toe_" + n] = add(ball, mul(toe, rig.toe_fwd - rig.ball_fwd))
        hip = result["hip_" + n] = add(pelvis, mul(hip_axis, s * rig.hip_half))
        knee, endpoint, _ = w.two_bone(hip, ankle, rig.thigh, rig.shank, add(ahead, a))
        result["knee_" + n], result["ankle_" + n] = knee, endpoint
        swing, out = rad(-13 - 17 * math.cos(2 * math.pi * q)), rad(rig.arm_hang_out)
        bend = rad(107 + 13 * math.cos(2 * math.pi * (q - 0.35)))
        upper = add(mul(left, s * math.sin(out)), mul(add(mul(up, -math.cos(swing)), mul(ahead, math.sin(swing))), math.cos(out)))
        upper = rot(upper, up, chest_turn)
        shoulder = result["shoulder_" + n] = add(chest, mul(shoulder_axis, s * rig.shoulder_half))
        elbow = result["elbow_" + n] = add(shoulder, mul(upper, rig.upper_arm))
        result["wrist_" + n] = add(elbow, mul(rot(upper, w.unit(w.cross(upper, rot(ahead, up, chest_turn))), bend), rig.forearm))
    return result


def pressure(w, run, gait, sheet, plan, yaw):
    """The largest FEET-7 reduction is shared by every point of RUN-4."""
    stride = w.sub(xyz(plan[-1]["root"]), xyz(plan[0]["root"]))
    baseline = math.inf
    for s, side, shift in ((1, "left", 0), (-1, "right", 0.5)):
        for q in (0, gait.duty):
            phase = q + shift
            i, t = divmod(phase * (len(plan) - 1), 1)
            a, b = plan[int(i)][side], plan[int(i)+1][side]
            pitch = math.radians(a["pitch"] * (1-t) + b["pitch"] * t)
            axis = w.rotate(w.LEFT, w.UP, yaw + math.radians(run.hip_yaw(phase)))
            hip = w.mul(axis, s * gait.rig.hip_half)
            lateral = w.mul(w.rotate(w.LEFT, w.UP, yaw), s * 0.08)
            site = w.add(lateral, w.mul(stride, 0.4 * gait.duty - q))
            length = sheet["ball_fwd"] - sheet["ankle_fwd"]
            height = sheet["ankle_up"] - sheet["hinge_up"]
            forward = length * (1-math.cos(pitch)) - height * math.sin(pitch)
            ankle = w.add(site, w.mul(w.rotate(w.FWD, w.UP, a["yaw"]), forward))
            x, _, z = w.sub(hip, ankle)
            up = sheet["hinge_up"] + height * math.cos(pitch) - length * math.sin(pitch)
            baseline = min(baseline, up + math.sqrt(max(0, gait.leg(q)**2 - x*x - z*z)))
    gait.height0 = lower = baseline
    length = gait.rig.thigh + gait.rig.shank
    for i, sample in enumerate(plan):
        phase = i / (len(plan) - 1)
        rise = gait.height(phase * 2)
        axis = w.rotate(w.LEFT, w.UP, yaw + math.radians(run.hip_yaw(phase)))
        for s, side in ((1, "left"), (-1, "right")):
            x, y, z = target(sample[side], sheet)
            hip = w.add(xyz(sample["root"]), w.mul(axis, s * gait.rig.hip_half))
            for ankle in (xyz(sample[side]["ankle"]), (-x, y, -z)):
                a, b, c = w.sub(hip, ankle)
                distance = math.hypot(a, b + rise, c)
                reach = length * w.soft_reach(distance / length)
                max_y = math.sqrt(max(0, reach**2 - a*a - c*c)) - b
                lower = min(lower, baseline + max_y - rise)
    gait.height0 = lower


def check_limp(code, played, plan, subdivisions):
    """C22: a shorter load and stiffer knee on the turned-out leg."""
    for down in (True, False):
        bends = []
        for side in ("left", "right"):
            angles = []
            for i, frame in enumerate(played):
                if plan[(i // subdivisions) % (len(plan) - 1)][side]["down"] != down:
                    continue
                a, b, c = (frame[k + "_" + side[0]] for k in ("hip", "knee", "ankle"))
                t = code.dot(code.unit(code.sub(b, a)), code.unit(code.sub(c, b)))
                angles.append(math.degrees(math.acos(max(-1, min(1, t)))))
            bends.append(angles)
        if down and len(bends[0]) >= len(bends[1]):
            raise ValueError("C22: both legs spend the same time under load")
        left, right = (sum(angles) / len(angles) for angles in bends)
        if left >= right:
            raise ValueError("C22: hurt knee bends as far as sound knee")
        phase = "stance" if down else "swing"
        print(f"C22 mean knee bend in {phase}: left {left:.2f}°, right {right:.2f}°")


def audit(code, folder, name):
    import run
    source = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())
    if source["kind"] != "directional":
        raise ValueError(f"{name}: expected a directional source")

    def read(suffix):
        return json.loads((folder / f"{name}{suffix}.json").read_bytes())

    sheet, plan, targets, step = map(read, (".rig", ".plan", ".targets", ".step"))
    played = read("")["frames"]
    rig = code.Rig(**{k: v for k, v in sheet.items() if k not in ("height", "hinge_up")})
    speed = source["speed"]
    running = source["gait"] == "run"
    limping = source["gait"] == "limp"
    if running:
        gait = run.RunGait(speed, rig)
        period = gait.period = 2 / (2.6 + 0.12 * speed)
        gait.contact = period * gait.duty
        gait.flight = period / 2 - gait.contact
    else:
        gait = code.Gait(speed, rig.L)
        if not limping:
            gait.duty = min(0.62, max(0.53, gait.duty))
        period = 2 / max(1.45 + 0.35 * speed, speed / 0.72)
    same("F22 period", step["period"], period)
    same("F22 duty", step["duty"], HURT if limping else gait.duty)
    direction = DIRECTION[source["direction"]]
    heading = direction if source["direction"] in ("left", "right") else 0
    if running:
        pressure(code, run, gait, sheet, plan, heading)
    stride = fwd(direction) * speed * period
    subdivisions, rem = divmod(len(played), 3 * (len(plan) - 1))
    if rem or not subdivisions:
        raise ValueError("Playback and plan on different clocks")
    worst, ankle, count = 0, 0, 0
    for i, (sample, goal) in enumerate(zip(plan, targets, strict=True)):
        phase = i / (len(plan) - 1)
        root = stride * phase
        same("F22 travel", abs(xz(sample["root"]) - root), 0)
        frame = played[i * subdivisions]
        for s, side in ((1, "left"), (-1, "right")):
            foot = sample[side]
            q = (phase - (0 if s == 1 else RIGHT if limping else 0.5)) % 1
            duty = (HURT if s == 1 else SOUND) if limping else gait.duty
            if foot["down"] != (q < duty):
                raise ValueError(f"FEET-3: wrong contact at frame {i}")
            contact(frame, foot, side, q, duty)
            point, height = sole(foot, sheet)
            yaw = math.radians(7) if limping and s == 1 else heading + s * 0.08
            same("W1/F22 toe-out", foot["yaw"], yaw)
            if foot["down"]:
                along, lift = duty * (0.40 if running else 0.45) - q, 0
            elif running:
                u = (q - gait.duty) / (1 - gait.duty)
                slope = -(1 - gait.duty) / (4 * gait.duty)
                along = gait.duty * (keys([0, 0.10, 0.42, 0.85, 1], u, slope) - 0.60)
                lift = 0.20 * keys([0, 0.85, 1, 0.62, 0], u, 0)
            else:
                u = (q - duty) / (1 - duty)
                along = steady_plant(q, duty, speed, period)
                lift = (0.08 + 0.02 * speed) * keys([0, 0.75, 1, 0.60, 0], u)
                if limping and s == 1:
                    p = gait.duty + (1 - gait.duty) * u
                    swing = code.swing_foot(rig, gait, p, speed * period)
                    lift = code.low_point(rig, *swing[1:])
            expected = root + along * stride + s * (0.08 if running else 0.10) * fwd(heading + math.pi / 2)
            same("F22 lift", height, lift)
            same("F22 print", abs(point - expected), 0)
            ankle = max(ankle, math.dist(target(foot, sheet), frame["ankle_" + side[0]]))
        if running:
            expected = run_body(code, run, rig, sheet, gait, sample, phase, heading)
        else:
            expected = body(code, rig, gait, sample, phase, heading, limping)
        for field, a, b in vectors(code, goal, expected):
            distance = math.dist(a, b)
            same(f"{field}, frame {i}", distance, 0, 1e-8)
            worst, count = max(distance, worst), count + 1
    print(f"{name}: {count} vector comparisons, {worst:.3g} max error, {1000 * ankle:.4f} mm worst ankle error")
    if ankle > 0.0001:
        raise ValueError(f"{name}: missed ankle target")
    if limping:
        check_limp(code, played, plan, subdivisions)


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
