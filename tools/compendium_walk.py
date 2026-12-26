"""Compare each exported walk or run target against the supplied chapter 06 or 07 program."""
import argparse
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
    y = 1.386294 / 0.35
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


def reference(walk, rig, options, count):
    if options.request:
        walker = walk.Walker(rig)
        controls = json.loads(options.request.read_bytes())
        initial = walker.step(controls.get("initial", 0.0), 0.0)[0]
        if "initial" in controls:
            yield initial
        for request in requests(controls):
            yield walker.step(*request)[0]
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
    for i, pair in enumerate(zip(frames, reference(walk, rig, args, len(frames)), strict=True)):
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
    return int(peak[0] > 1e-10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--rig", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--speed", type=float)
    source.add_argument("--run-speed", type=float, help="Run against the reference with its toe hinge on the sole")
    source.add_argument("--request", type=Path)
    parser.add_argument("--adapted", type=Path, help="Report changes after applying the measured hinge")
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        code = unpack(args.book, Path(directory))
        sys.path.insert(0, str(code))
        import walk
        return compare(walk, args)


if __name__ == "__main__":
    sys.exit(main())
