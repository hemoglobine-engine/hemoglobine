"""Audit F22 crouching with studio build --trace and studio motion exports.

Use code/check.py separately on the motion exports. GATE-22 compares a
low knee to an upright walk. This audit checks the actual stance target
and the F22 lift and placement independently of that upright comparison.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import tempfile

from compendium import ANIMATION, unpack

DIRECTION = {"ahead": 0, "left": math.pi / 2, "right": -math.pi / 2,
             "back": math.pi, "back_right": -math.pi}


def same(label, a, b, eps=1e-7):
    if not math.isclose(a, b, abs_tol=eps):
        raise ValueError(f"{label}: expected {b:.9g}, got {a:.9g}")


def keys(row, u, tangent=None):
    """Uniform Catmull-Rom in Hermite form, duplicated ends unless clamped."""
    i = min(3, int(u * 4))
    t = 4 * u - i
    slope_a = (row[i + 1] - row[max(i - 1, 0)]) / 2
    slope_b = (row[min(i + 2, 4)] - row[i]) / 2
    if tangent is not None:
        if i == 0:
            slope_a = tangent
        if i == 3:
            slope_b = tangent
    return ((1 - t)**2 * (row[i] * (1 + 2 * t) + slope_a * t)
            + t**2 * (row[i + 1] * (3 - 2 * t) - slope_b * (1 - t)))


def fwd(yaw):
    return complex(math.sin(yaw), math.cos(yaw))


def xz(point):
    return complex(point["x"], point["z"])


def sole(foot, rig):
    """Undo the fitted roll to recover the original floor print."""
    angle = math.radians(foot["pitch"])
    at = foot["ankle"]
    pivot = (rig["ball_fwd"] if angle < 0 else 0) - rig["ankle_fwd"]
    r = complex(pivot, -rig["ankle_up"])
    offset = r * complex(math.cos(angle), math.sin(angle))
    here = xz(at) - fwd(foot["yaw"]) * (pivot - offset.real)
    height = at["y"] - (rig["ankle_up"] * math.cos(angle) - pivot * math.sin(angle))
    return here, height


def target(foot, rig):
    """FEET-6 adds the displacement of the measured toe hinge."""
    angle, toe = (math.radians(foot[k]) for k in ("pitch", "toe"))
    at = foot["ankle"]
    here, up = xz(at), at["y"]
    if angle < 0:
        here += fwd(foot["yaw"]) * rig["hinge_up"] * (math.sin(angle) - math.sin(toe))
        up += rig["hinge_up"] * (math.cos(toe) - math.cos(angle))
    return [-here.real, up, -here.imag]


def contact(frame, foot, key, q, duty):
    """FEET-3 compares the finished sole to the planned contact window."""
    ground = min(frame[f"{point}_{key[0]}"][1] for point in ("heel", "ball", "toe"))
    if foot["down"] and abs(ground) > 0.005:
        raise ValueError(f"FEET-3: {key} support {1000 * ground:.3f} mm off the floor")
    if not foot["down"] and ground <= 0.005 and min(q - duty, 1 - q) > 0.03:
        raise ValueError(f"FEET-3: {key} swing close to the floor at phase {q:.6f}")


def steady_plant(q, duty, speed, period):
    """F1's 5-frame correction around the two MOVE-3 endpoints."""
    def position(p):
        u = (p - duty) / (1 - duty)
        return p + duty * (keys([0, 0.20, 0.50, 0.82, 1], u) - 0.55)

    landing = (q - duty) / (1 - duty) >= 0.5
    near, far = (1.0, duty) if landing else (duty, 1.0)
    point = position(near)
    for _ in range(24):
        mid = (near + far) / 2
        if abs(position(mid) - point) * speed * period < 0.02:
            near = mid
        else:
            far = mid
    t = (near - q if landing else q - near) * period * 30 / 5
    if t <= 0:
        return point - q
    t = min(1, t)
    return position(q) - q + (point - position(near)) * (1 - 3 * t**2 + 2 * t**3)


def low_walk(source, step, phase, sample, rig, frame):
    v = source["speed"]
    yaw = DIRECTION[source["facing"]]
    facing = yaw if source["facing"] in ("left", "right") else 0
    period = 2 / max(1.45 + 0.35 * v, v / 0.72)
    duty = step["duty"]
    if not 0.53 <= duty <= 0.62:
        raise ValueError("F22: duty outside the walk interval")
    same("F22 step clock", step["period"], period)
    stride = period * v * fwd(yaw)
    same("F22 travel", abs(xz(sample["root"]) - stride * phase), 0)
    for side, key in ((1, "left"), (-1, "right")):
        leg = sample[key]
        q = (phase + (0 if side == 1 else 0.5)) % 1
        if leg["down"] != (q < duty):
            raise ValueError(f"{key} contact differs at {phase}")
        contact(frame, leg, key, q, duty)
        same("F22 yaw", leg["yaw"], facing + side * 0.08)
        if q < duty:
            along, rise = 0.45 * duty - q, 0
        else:
            u = (q - duty) / (1 - duty)
            along = steady_plant(q, duty, v, period)
            rise = 0.6 * (0.08 + 0.02 * v) * keys([0, 0.75, 1, 0.60, 0], u)
        expected = stride * (phase + along) + side * 0.10 * fwd(facing + math.pi / 2)
        point, height = sole(leg, rig)
        same("F22 print", abs(point - expected), 0)
        same("F22 lift", height, rise)


def action_clock(source, step, plan, rig, fps, frames):
    """Replay each segment directly from the TIME-3 closed form."""
    dt = 1 / fps
    rate = 1.386294 / 0.35
    target_yaw = DIRECTION[source["facing"]]
    starts = source["action"] == "start"
    first = next((i for i, row in enumerate(plan) if abs(xz(row["root"])) > 0), 0) - 1
    if first < 0:
        raise ValueError("MOVE-2: no travel")
    turn_frames = round(2.22 * abs(target_yaw) / math.pi * fps)
    wish = 0
    if turn_frames:
        wish = plan[1]["yaw"] / (dt * (1 - math.exp(-rate * dt) * (1 + rate * dt)))
        if not math.pi / 3.05 <= abs(wish) <= math.pi / 1.72:
            raise ValueError("MOVE-4: requested rate outside the X2 turn interval")
    elif first:
        raise ValueError("Unexpected stationary interval")
    v_target = source["speed"]
    phase = step["duty"] if starts else 0
    clock = []
    position = yaw = 0
    for i, row in enumerate(plan):
        if i < first:
            t = min(turn_frames, i) * dt
            turn = wish * (1 - (1 + rate * t) * math.exp(-rate * t))
            derivative = wish * rate**2 * t * math.exp(-rate * t)
            if i > turn_frames:
                t = (i - turn_frames) * dt
                turn = (turn + (derivative + rate * turn) * t) * math.exp(-rate * t)
                if abs(turn) < 0.01:
                    turn = 0
            yaw += turn * dt
            period = min(2 / 1.45, min(math.radians(75), 2 * (0.45 - 0.08)) / abs(wish))
            phase = step["duty"] + (0.5 if wish < 0 else 0) + i * dt / period
            speed = 0
        else:
            t = (i - first) * dt
            remaining = (1 + rate * t) * math.exp(-rate * t)
            speed = v_target * ((1 - remaining) if starts else remaining)
            if not starts and speed < 0.01:
                speed = 0
            if i == first:
                phase = step["duty"] if starts else 0
            else:
                phase += dt * max(1.45 + 0.35 * speed, speed / 0.72) / 2
                position += dt * speed * fwd(target_yaw)
        period = 2 / max(1.45 + 0.35 * speed, speed / 0.72)
        clock.append((phase, yaw, speed / v_target, period))
        same(f"TIME-3 frame {i} yaw", row["yaw"], yaw)
        same(f"TIME-3 frame {i} position", abs(xz(row["root"]) - position), 0)
        for shift, key in ((0, "left"), (0.5, "right")):
            q = (phase + shift) % 1
            foot = row[key]
            contact(frames[i], foot, key, q, step["duty"])
            if foot["down"]:
                continue
            if q < step["duty"] - 1e-8:
                raise ValueError(f"{key} foot lifted during stance at frame {i}")
            u = max(0, (q - step["duty"]) / (1 - step["duty"]))
            rise = 0.6 * (0.08 + 0.02 * speed) * keys([0, 0.75, 1, 0.60, 0], u)
            same(f"F22 frame {i} swing lift", sole(foot, rig)[1], rise)
    if starts and not 3 <= phase < 3.5:
        raise ValueError("MOVE-2: start did not end at the fifth load")
    if not starts and (speed or not all(plan[-1][key]["down"] for key in ("left", "right"))):
        raise ValueError("MOVE-1: stop not at rest")
    return clock


def lagged_arm(raw, period):
    # POSE-5. Apply TIME-2 per original sample until repeated cycles agree.
    k = 1 - math.exp(-(period / len(raw)) / (1 / 25))
    end = raw[-1]
    while True:
        start = end
        values = []
        for x in raw:
            end += k * (x - end)
            values.append(end)
        if abs(end - start) < 1e-12:
            return values


def arm_clock(source, rig, stance, frames, clock, gait_type):
    length = rig["thigh"] + rig["shank"] + rig["ankle_up"]
    gait = gait_type(source["speed"], length)
    rest = gait_type(0, length).mean("elbow_flex")

    def curve(channel):
        return [gait.curve(channel, i / 100) - gait.mean(channel) for i in range(100)]

    def at(row, phase):
        p = phase % 1 * 100
        i = math.floor(p)
        return (1 - (p - i)) * row[i % 100] + (p - i) * row[(i + 1) % 100]

    arm = curve("upperarm_flex")
    forearm = curve("elbow_flex")
    diffs = []
    for frame, (phase, yaw, moving, period) in zip(frames, clock, strict=True):
        swing = lagged_arm(arm, period)
        bend = lagged_arm(forearm, period)
        for side, shift in (("l", 0), ("r", 0.5)):
            q = phase + shift
            sh, el, wr = (frame[name + "_" + side] for name in ("shoulder", "elbow", "wrist"))
            u = [x - y for x, y in zip(el, sh)]
            v = [x - y for x, y in zip(wr, el)]
            forward = -math.sin(yaw) * u[0] - math.cos(yaw) * u[2]
            flex = math.degrees(math.atan2(forward, -u[1]))
            cosine = sum(a * b for a, b in zip(u, v)) / (math.hypot(*u) * math.hypot(*v))
            roll = math.degrees(math.acos(max(-1, min(1, cosine))))
            elbow = stance["elbow"] + at(bend, q - (1 / 25) / period)
            diffs.append((abs(flex - moving * at(swing, q)),
                          abs(roll - (1 - moving) * rest - moving * elbow)))
    upper, lower = (max(d) for d in zip(*diffs))
    if max(upper, lower) > 0.001:
        raise ValueError(f"TIME-2/6 arm reconstruction missed by {upper:g}, {lower:g} degrees")
    print(f"POSE-5 upper arm and elbow errors {upper:.6f}, {lower:.6f} degrees")


def verify(folder, name, gait_type):
    source = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())
    if source["kind"] != "crouch":
        raise ValueError(f"{name}: expected a crouch source")

    def read(tag=""):
        return json.loads((folder / f"{name}{tag}.json").read_bytes())

    rig, stance, playback = read(".rig"), read(".stance"), read()
    same("UPPER-15 measured eye", stance["eye"], source["eye"], 0.0001)
    if not 90 <= stance["knee"] <= 135 or stance["lean"] > 45:
        raise ValueError("UPPER-15: outside the measured half-to-full squat")
    frames = playback["frames"]
    if source["action"] == "idle":
        worst = max(math.dist(f[key], frames[0][key]) for f in frames for key in ("ankle_l", "ankle_r"))
        if worst >= 0.0001:
            raise ValueError(f"MOVE-1: {worst} m ankle drift")
        print(f"{name}: {len(frames)} samples, {1000 * worst:.4f} mm ankle drift")
        return
    step, plan = read(".step"), read(".plan")
    loop = source["action"] == "walk"
    spans = len(frames) // 3 if loop else len(frames) - 1
    stride, rem = divmod(spans, len(plan) - 1)
    if not stride or rem:
        raise ValueError("Plan and playback have different clocks")
    same("MOVE-4 end yaw", plan[-1]["yaw"], 0 if loop else DIRECTION[source["facing"]])
    if loop:
        yaw = step["heading"]
        yaw -= max(-math.pi / 6, min(math.pi / 6, yaw))
        samples = frames[:spans:stride]
        clock = [(i / len(samples), yaw, 1, step["period"]) for i in range(len(samples))]
    else:
        samples = frames[::stride]
        clock = action_clock(source, step, plan, rig, round(playback["fps"] / stride), samples)
    arm_clock(source, rig, stance, samples, clock, gait_type)
    previous = {}
    error = 0
    for i, sample in enumerate(plan):
        if loop:
            low_walk(source, step, i / (len(plan) - 1), sample, rig, frames[i * stride])
        for key in ("left", "right"):
            foot = sample[key]
            got = frames[i * stride]["ankle_" + key[0]]
            error = max(error, math.dist(target(foot, rig), got))
            if not foot["down"]:
                continue
            at, rise = sole(foot, rig)
            same(f"MOVE-3 floor {i}", rise, 0)
            if key in previous:
                old, point, yaw = previous[key]
                if i == old + 1:
                    same(f"MOVE-4 planted yaw {i}", foot["yaw"], yaw)
                    same(f"MOVE-3 planted print {i}", abs(at - point), 0)
                elif abs(foot["yaw"] - yaw) > math.radians(75) + 1e-7:
                    raise ValueError(f"MOVE-4: over 75 degrees on {key} step {i}")
            previous[key] = (i, at, foot["yaw"])
    if error >= 0.0001:
        raise ValueError(f"{name}: ankle targets missed by {error * 1000:.3f} mm")
    print(f"{name}: {len(plan)} sample pairs, {error * 1000:.4f} mm worst ankle error")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        code = unpack(args.book, Path(directory))
        sys.path.insert(0, str(code))
        from walk import Gait
        for name in args.names:
            verify(args.folder, name, Gait)


if __name__ == "__main__":
    main()
