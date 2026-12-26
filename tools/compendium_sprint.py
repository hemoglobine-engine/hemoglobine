"""Compare a traced sprint with the supplied Runner plus the chapter 07 sprint rules.

run.py ends at 5 m/s. Keep its Runner, retime its last stride per RUN-3/6,
and check both the reference hinge and the measured one including UPPER-3.
"""
import argparse
import json
from math import ceil, cos, dist, isfinite, pi, radians, sin, sqrt
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack
from compendium_walk import vectors


def sprint_gait(run, hinge):
    """Apply RUN-3, RUN-5 and RUN-6 to the last complete table, run_45."""
    from run import lerp, row, smooth

    class Sprint(run.RunGait):
        def __init__(self, speed, rig):
            if not 5.8 <= speed <= 7.7:
                raise ValueError("RUN-6 contact angles require 5.8–7.7 m/s")
            # Initialize from the last full recording before retiming it.
            self.__dict__.update(original(4.5, rig).__dict__)
            self.v = speed
            self.period = 2 / (0.31 * speed + 1.58)
            self.contact = 0.78 * speed ** -0.89
            self.flight = self.period / 2 - self.contact
            self.stride = self.period * speed
            self.ref_duty, self.duty = self.duty, self.contact / self.period
            weight = (speed - 5.8) / (7.7 - 5.8)
            self.end0 = lerp(17, 34, weight) - row("run_45", "knee_flexion", 0)
            self.end1 = lerp(18.1, 18.5, weight) - row("run_45", "knee_flexion", self.ref_duty)
            # RUN-4. Solve the two known contact lengths at equal height.
            l0, l1 = self.leg(0), self.leg(self.duty)
            f0, u0 = self.ankle(0)
            f1, u1 = self.ankle(self.duty)
            y0, y1 = [-sin(radians(run.hip_yaw(p))) * rig.hip_half for p in (0, self.duty)]
            back = f1 - f0 - speed * self.contact

            def front(z):
                return u0 + sqrt(max(0, l0 ** 2 - (z - y0) ** 2))

            def rear(z):
                return u1 + sqrt(max(0, l1 ** 2 - (z + back - y1) ** 2))

            lo, hi = 0, l0
            for _ in range(50):
                mid = (lo + hi) / 2
                if front(mid) > rear(mid):
                    lo = mid
                else:
                    hi = mid
            self.ahead, self.height0 = lo, front(lo)
            self.e0 = self.thigh(self.duty, lo + back - y1) - self.curve("hip_flexion", self.duty)
            self.e1 = self.thigh(0, lo - y0) - self.curve("hip_flexion", 0)
            self.lift = 0
            heights = [self.swing_leg(lerp(self.duty, 1, i / 40))[2] for i in range(12, 35)]
            self.lift = max(0, max((0.0141 - h) / sin(pi * i / 40) ** 2 for i, h in enumerate(heights, 12)))

        def recorded(self, p):
            if p <= self.duty:
                return p * self.ref_duty / self.duty
            return lerp(self.ref_duty, 1, (p - self.duty) / (1 - self.duty))

        def curve(self, key, p):
            value = row("run_45", key, self.recorded(p))
            curve = run.TABLES["run_45"]["curves"][key]["mean"]
            if key == "hip_flexion":
                slope = (8 / max(curve)) if value >= 0 else (-4 / min(curve))
                return value * (1 + (self.v - 4.5) * slope)
            if key == "knee_flexion":
                if p <= self.duty:
                    return value + lerp(self.end0, self.end1, smooth(p / self.duty))
                stance = max(curve[:int(100 * self.ref_duty) + 1])
                ends = lerp(self.end1, self.end0, smooth((p - self.duty) / (1 - self.duty)))
                high = smooth((value - stance) / (max(curve) - stance))
                return value + lerp(ends, 13 * (self.v - 4.5), high)
            return value

        def foot(self, p):
            if p <= self.duty:
                w = run.WALK_DUTY * p / self.duty
            else:
                w = run.WALK_DUTY + (p - self.duty) / (1 - self.duty) * (1 - run.WALK_DUTY) * 0.999999
            err, up, bend = run.walk_foot(w)
            sole = run.sole_of(lambda name: row("run_45", name, self.recorded(p)))
            pitch = sole - self.flat - err
            return (-abs(pitch) if p <= self.duty else pitch), up, bend

        def stance(self, p):
            f, u, pitch, toe = super().stance(p)
            f += hinge * (sin(radians(pitch)) - sin(radians(toe)))
            u += hinge * (cos(radians(toe)) - cos(radians(pitch)))
            return f, u, pitch, toe

        def swing_leg(self, p):
            x, y, _, pitch, toe = super().swing_leg(p)
            k = smooth((p - self.duty) / (1 - self.duty))
            end, _, bend = self.foot(0.9999999)
            pitch += k * (self.stance(0)[2] - end)
            toe -= k * (end + bend)
            w, r = radians(pitch), radians(toe)
            rig = self.rig
            tip = (y + (rig.ball_fwd - rig.ankle_fwd) * sin(w) - (rig.ankle_up - hinge) * cos(w)
                   + (rig.toe_fwd - rig.ball_fwd) * sin(r) - hinge * cos(r))
            return x, y, tip, pitch, toe

    original = run.RunGait
    return Sprint


def passing_leg(run, rig, gait, runner, frame, passing):
    """UPPER-3 modifies the lateral swing arch alone, before FEET-7."""
    from ik import MAX_REACH, two_bone

    for side, label, shift in ((1, "l", 0), (-1, "r", 0.5)):
        phase = (runner.phase + shift) % 1
        if phase < gait.duty:
            continue
        s = (phase - gait.duty) / (1 - gait.duty)
        nominal = side * gait.width / 2
        opposite = frame["ankle_l"][0] if label == "r" else -nominal
        needed = max(gait.width + passing - side * (nominal - opposite), 0)
        x = nominal + side * needed * sin(pi * s) ** 2
        ahead, up, *_ = gait.swing_leg(phase)
        start = gait.swing_leg(gait.duty)[0]
        finish = gait.swing_leg(0.9999999)[0]
        off = gait.ahead + gait.ankle(gait.duty)[0] - gait.ankle(0)[0] - gait.duty * gait.stride
        z = runner.root.z + run.lerp(off, gait.ahead, (ahead - start) / (finish - start))
        raw, hip = (x, up, z), frame["hip_" + label]
        delta = run.sub(raw, hip)
        far = run.length(delta) - MAX_REACH * (rig.thigh + rig.shank)
        if far > 0:
            raw = run.sub(raw, run.mul(run.unit(delta), far))
        knee, ankle, miss = two_bone(hip, raw, rig.thigh, rig.shank, run.FWD)
        frame["knee_" + label], frame["ankle_" + label], frame["miss_" + label] = knee, ankle, miss


def compare(run, walk, rig, speed, trace, hinge, passing):
    count = len(trace) - 1
    peak, largest, comparisons = 0, (-1, "", 0), 0
    base = run.RunGait
    run.RunGait = sprint_gait(run, hinge)
    try:
        gait = run.RunGait(speed, rig)
        expected = 4 * ceil(gait.period * 60 / 2)
        if count != expected:
            raise ValueError(f"Expected {expected + 1} frames including the seam, got {count + 1}")
        for i, actual in enumerate(trace):
            runner = run.Runner(rig)
            runner.phase = i / count
            runner.root.z = runner.phase * gait.stride
            joints, _ = runner.step(speed, 0)
            if passing:
                passing_leg(run, rig, gait, runner, joints, passing)
            for name, measured, wanted in vectors(walk, actual, joints):
                error = dist(measured, wanted)
                if not isfinite(error):
                    raise ValueError(f"Nonfinite {name} at frame {i}")
                largest = max(largest, (error, name, i))
                comparisons += 1
            for side, shift in (("l", 0), ("r", 0.5)):
                if (runner.phase + shift) % 1 < gait.duty:
                    leg = [joints[key + "_" + side] for key in ("hip", "knee", "ankle")]
                    peak = max(peak, run.knee_flexion_deg(*leg))
    finally:
        run.RunGait = base
    print(f"{len(trace)} frames x {comparisons // len(trace)} targets, largest delta {largest[0]:.9g} "
          f"on {largest[1]} at {largest[2]}, peak loaded knee {peak:.2f} deg")
    return largest[0] <= 1e-10


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("--name", default="sprint_f")
    parser.add_argument("--passing", type=float, required=True, help="UPPER-3 extra lateral travel from studio, in mm")
    parser.add_argument("folder", type=Path, help="Output folder from studio build --trace")
    args = parser.parse_args()
    if not isfinite(args.passing) or args.passing < 0:
        parser.error("Supply a nonnegative measured lateral travel")
    source = json.loads((ANIMATION / "compendium" / f"{args.name}.json").read_bytes())
    if source["kind"] != "sprint":
        parser.error("Expected a sprint source")
    sheet = json.loads((args.folder / f"{args.name}.rig.json").read_bytes())
    with tempfile.TemporaryDirectory() as directory:
        code = unpack(args.book, Path(directory))
        sys.path.insert(0, str(code))
        import run
        import walk
        rig = walk.Rig(**{k: v for k, v in sheet.items() if k not in ("height", "hinge_up")})
        valid = True
        for mode, hinge, passing in (("reference", 0, 0), ("plan", sheet["hinge_up"], args.passing / 1000)):
            print(f"RUN-3/5/6 {mode}", end=" ")
            trace = json.loads((args.folder / f"{args.name}.{mode}.json").read_bytes())
            valid &= compare(run, walk, rig, source["speed"], trace, hinge, passing)
    return int(not valid)


if __name__ == "__main__":
    sys.exit(main())
