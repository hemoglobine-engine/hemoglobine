"""Compare each exported walk or run target against the supplied chapter 06 or 07 program."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import unpack


def requests(data):
    # Chapters 03 and 08, TIME-3. The inputs to Walker.step are smoothed.
    steps = math.ceil(60 / data["fps"])
    dt = 1 / (data["fps"] * steps)
    half_life = data.get("half_life", 0.35)
    if not 0.25 <= half_life <= 0.5:
        raise ValueError("Outside the tested range for walking in chapter 08")
    y = 1.386294 / half_life
    decay = math.exp(-y * dt)

    def advance(x, v, goal):
        j0 = x - goal
        j1 = v + j0 * y
        x = decay * (j0 + j1 * dt) + goal
        v = decay * (v - j1 * y * dt)
        if goal == 0 and abs(x) < 0.01:
            return 0.0, 0.0
        return x, v

    speed = data.get("initial", 0.0)
    turn = acceleration = angular = 0.0
    for entry in data["inputs"]:
        for _ in range(entry["frames"] * steps):
            speed, acceleration = advance(speed, acceleration, entry["speed"])
            turn, angular = advance(turn, angular, entry["turn"])
            yield speed, dt, turn


def footprint(walk, walker, gait, joints):
    phase = walker.phase
    # MOVE-3 specifies the full stride's clearance at every phase. Recreate
    # that stride with the supplied swing function, without the slow scaling.
    full = copy.copy(gait)
    full.slow = 1.0
    stance, lifts = [], []
    for side, shift in (("l", 0), ("r", 0.5)):
        cycle = math.floor(phase + shift)
        p = phase + shift - cycle
        stance.append(p < gait.duty or (side, cycle) in walker.stay)
        extra = 0.0
        if not stance[-1] and gait.slow < 1:
            _, height, pitch, toe = walk.swing_foot(walker.rig, full, p, full.num("stride_length_L") * full.L)
            wanted = walk.low_point(walker.rig, height, pitch, toe)
            lowest = min(joints[key + "_" + side][1] for key in ("heel", "ball", "toe"))
            extra = max(0, wanted - lowest)
        lifts.append(extra)
    return (phase, *stance, *lifts)


def reference(walk, rig, options, count, prints):
    if options.request:
        walker = walk.Walker(rig)
        controls = json.loads(options.request.read_bytes())
        initial, gait = walker.step(controls.get("initial", 0.0), 0.0)
        if "initial" in controls:
            prints.append(footprint(walk, walker, gait, initial))
            yield initial
        for request in requests(controls):
            joints, gait = walker.step(*request)
            prints.append(footprint(walk, walker, gait, joints))
            yield joints
    else:
        if options.run_speed:
            import run
            speed = options.run_speed
            gait = run.RunGait(speed, rig)
            program = run.Runner
        else:
            speed = options.speed
            gait = walk.Gait(speed, rig.L)
            program = walk.Walker
        intervals = 2 * math.ceil(gait.period * 60 / 2)
        if count != intervals + 1:
            raise ValueError(f"Expected {intervals + 1} targets including the seam, received {count}")
        for frame in range(count):
            # Sampling independently avoids rounding to the wrong side of a contact.
            walker = program(rig)
            walker.phase = frame / intervals
            walker.root.z = gait.stride * walker.phase
            yield walker.step(speed, 0.0)[0]


def xyz(p):
    return tuple(p[k] for k in "xyz")


def vectors(walk, actual, ref):
    for key in ("root", "pelvis", "spine", "chest", "head", "head_forward"):
        yield key, xyz(actual[key]), ref[key]
    for key, left, right in (("trunk", "chest", "pelvis"), ("hip_axis", "hip_l", "hip_r"),
                             ("shoulder_axis", "shoulder_l", "shoulder_r"), ("head_up", "head", "chest")):
        yield key, xyz(actual[key]), walk.unit(walk.sub(ref[left], ref[right]))
    for i, side in enumerate("lr"):
        leg, arm = actual["legs"][i], actual["arms"][i]
        for group, keys in ((leg, ("hip", "knee", "ankle")), (arm, ("shoulder", "elbow", "wrist"))):
            for key in keys:
                yield key + "_" + side, xyz(group[key]), ref[key + "_" + side]
        yield "foot_forward_" + side, (math.sin(leg["yaw"]), 0, math.cos(leg["yaw"])), ref["foot_forward_" + side]
        for key, start, end in (("pitch", "heel", "ball"), ("toe", "ball", "toe")):
            r = math.radians(leg[key])
            ahead = walk.mul(ref["foot_forward_" + side], math.cos(r))
            direction = walk.add(ahead, (0, math.sin(r), 0))
            target = walk.unit(walk.sub(ref[end + "_" + side], ref[start + "_" + side]))
            yield key + "_" + side, direction, target
        yield "upper_" + side, xyz(arm["upper"]), walk.unit(walk.sub(ref["elbow_" + side], ref["shoulder_" + side]))


def check_prints(frames, prints, playback):
    import check
    from animator_report import support

    count = len(frames)
    peak = 0
    for k, side in enumerate("lr"):
        planted = None
        for i, (frame, planned) in enumerate(zip(frames, prints, strict=True)):
            leg = frame["legs"][k]
            if abs(leg.get("clearance", 0) - planned[k + 3]) > 1e-10:
                raise ValueError(f"MOVE-3 {side} clearance differs from full-step minimum at {i}")
            if leg["stands"] != planned[k + 1]:
                raise ValueError(f"FEET-3 {side} contact differs from Walker.step at {i}")
            if leg["stands"]:
                if planted is not None:
                    turn = abs(math.degrees(leg["yaw"] - planted))
                    if i and frames[i-1]["legs"][k]["stands"] and turn > 1e-10:
                        raise ValueError(f"MOVE-4 {side} planted yaw changed by {turn} degrees at {i}")
                    peak = max(peak, turn)
                planted = leg["yaw"]
    print(f"MOVE-4 largest change between prints {peak:.8g} degrees")
    if peak > 75 + 1e-10:
        print("FAIL  MOVE-4  more than 75 degrees in one step")
        return 1
    if not playback:
        return 0

    motion = json.loads(playback.read_bytes())
    spans, remainder = divmod(len(motion["frames"]) - 1, count - 1)
    if remainder or not spans or motion["loop"]:
        raise ValueError("Expected a complete non-looping export including every key")
    # Preserve contact endpoints at the exact recorded keys, including
    # one-key contacts. Phase interpolation only measures the endpoint error.
    motion["playback"] = []
    for i in range(len(motion["frames"])):
        a, part = divmod(i, spans)
        b = a + int(part > 0)
        phase = prints[a][0] + math.remainder(prints[b][0] - prints[a][0], 1) * part / spans
        motion["playback"].append(dict(gait="walk", tracks=[], phase=phase, planned_l=prints[a][1] and prints[b][1],
                                       planned_r=prints[a][2] and prints[b][2]))
    if not isinstance(motion["ground"], list):
        ground = {key + "_" + s: motion["ground"] for s in "lr" for key in ("heel", "ball", "toe")}
        motion["ground"] = [ground] * len(motion["frames"])
    return support(vars(check), motion, False)


def compare(walk, args):
    sheet = json.loads(args.rig.read_bytes())
    # walk.Rig takes the dimensions of the sole. The measured toe hinge
    # offset is applied later during conversion to the engine skeleton.
    rig = walk.Rig(**{k: v for k, v in sheet.items() if k not in ("height", "hinge_up")})
    frames = json.loads(args.trace.read_bytes())
    if len(frames) < 2:
        raise ValueError("Expected a time series of walking targets")
    adapted = json.loads(args.adapted.read_bytes()) if args.adapted else frames
    if len(adapted) != len(frames):
        raise ValueError("Missing samples from measured rig trace")
    worst = {}
    measured = {}
    prints = []
    for i, pair in enumerate(zip(frames, reference(walk, rig, args, len(frames), prints), strict=True)):
        for name, plan, expected in vectors(walk, *pair):
            delta = math.dist(plan, expected)
            if not math.isfinite(delta):
                raise ValueError(f"Nonfinite target at frame {i} on {name}")
            worst[name] = max(worst.get(name, (-1, -1)), (delta, i))
        if args.adapted:
            for name, plan, expected in vectors(walk, adapted[i], pair[1]):
                delta = math.dist(plan, expected)
                if not math.isfinite(delta):
                    raise ValueError(f"Nonfinite measured target at {i} on {name}")
                measured[name] = max(measured.get(name, 0), delta)
    if measured:
        print("Measured hinge deltas by target", {key: round(d, 8) for key, d in measured.items() if d > 1e-10})
    peak = max((delta, key, frame) for key, (delta, frame) in worst.items())
    print(f"{len(frames)} frames x {len(worst)} target vectors, largest absolute error {peak[0]:.9g} on {peak[1]} at {peak[2]}")
    # Floating point agreement of two f64 implementations, independent of the motion gates.
    for name, (delta, frame) in sorted(worst.items()):
        if not math.isclose(delta, 0.0, abs_tol=1e-10):
            print(f"{name} differs by {delta:.9g} at frame {frame}")
    status = check_prints(frames, prints, args.playback) if args.request else 0
    return status or int(peak[0] > 1e-10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--rig", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--speed", type=float)
    source.add_argument("--run-speed", type=float, help="Run against the reference with its toe hinge on the sole")
    source.add_argument("--request", type=Path)
    parser.add_argument("--adapted", type=Path, help="Report changes after applying the measured hinge")
    parser.add_argument("--playback", type=Path, help="Compare all FEET-3 endpoints in an action body dump")
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    if args.playback and not args.request:
        parser.error("--playback needs a dynamic walk request")
    with tempfile.TemporaryDirectory() as directory:
        code = unpack(args.book, Path(directory))
        sys.path.insert(0, str(code))
        import walk
        return compare(walk, args)


if __name__ == "__main__":
    sys.exit(main())
