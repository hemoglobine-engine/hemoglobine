"""Measure MOVE-8 on full forward sprint captures, including interrupted launches.

Use animator_report.py for the whole-body, contact and joint-limit checks.
python3 -B tools/compendium_live_brakes.py --book /path/to/animation-compendium.zip \
    out/stop_60.json out/row_60.json
"""
import argparse
import json
import math
from pathlib import Path
import tempfile

from compendium import unpack
from compendium_run_actions import knee, mass, projected


def loads(ticks, i):
    return [side for side in "lr" if ticks[i]["planned_" + side] and not ticks[i-1]["planned_" + side]]


def measure(path):
    motion = json.loads(path.read_bytes())
    ticks, fps = motion["playback"], motion["fps"]
    axes = motion["axes"]
    if (motion["kind"] != "action" or fps < 60 or axes["forward"] != [0, 0, -1]
            or axes["up"] != [0, 1, 0] or axes["units_per_metre"] != 1
            or not ticks or any(len(motion[key]) != len(ticks) for key in ("frames", "before_ground"))
            or any(tick.get("wish") is None or tick["step"] != i + ticks[0]["step"]
                   or tick["time"] != tick["step"] / fps for i, tick in enumerate(ticks))):
        raise ValueError("Expected a continuous forward pace_live capture with both poses and speed requests")
    speed = [math.hypot(*p["velocity"]) for p in ticks]
    releases = [i for i in range(1, len(ticks)) if not ticks[i]["wish"] and ticks[i-1]["wish"]]
    if not releases:
        raise ValueError("No release in capture")
    for release, limit in zip(releases, releases[1:] + [len(ticks)]):
        # A release can be followed by several frames of positive pressure.
        # Find the first speed loss. If a strike falls exactly on a tick,
        # its pressure changes speed on the following tick.
        loss = next((i for i in range(release, limit) if speed[i] < speed[i-1]), None)
        if loss is None:
            raise ValueError(f"Frame {release}: no braking pressure")
        first = loss if loads(ticks, loss) else loss - 1
        stop = next((i for i in range(loss, limit) if not speed[i]), None)
        if not loads(ticks, first) or stop is None or ticks[first]["gait"] != "run":
            raise ValueError(f"Frame {release}: expected a running brake on a landing through to zero speed")

        def travel(start, end):
            return math.dist(ticks[start]["root"][::2], ticks[end]["root"][::2])

        duration = (stop - first) / fps
        distance = travel(first, stop)
        entry = speed[loss - 1]
        peak = max((speed[i-1] - speed[i]) * fps for i in range(loss, stop+1))
        print(f"{path.name}  request {release}, first braking load {first}, speed zero {stop}")
        start = next((i for i in range(release-1, -1, -1) if not speed[i]), 0)
        print(f"  command after {travel(start, release-1):.4f} m, "
              f"to speed zero {(stop-release+1)/fps:.4f} s and {travel(release-1, stop):.4f} m")
        print(f"  from load at {entry:.4f} m/s: {duration:.4f} s, {distance:.4f} m, "
              f"peak deceleration {peak:.3f} m/s²")
        if math.isclose(entry, 7.35, abs_tol=1e-5):
            if abs(duration / 1.5 - 1) > 0.25 or abs(distance / 6.9 - 1) > 0.25:
                raise ValueError("MOVE-8: outside the R19 time or distance window at 7.35 m/s")
            print("  R19 at 7.35 m/s: physical braking time and distance within 25%")
        highest = 0.0
        for i in range(first, stop):
            for side in loads(ticks, i):
                stance = next((j for j in range(i+1, stop) if not ticks[j]["planned_" + side]), stop)
                for key in ("before_ground", "frames"):
                    poses = [projected(frame, "ahead") for frame in motion[key][i:stance]]
                    index = "lr".index(side)
                    ankle = poses[0]["legs"][index]["ankle"]["z"]
                    lead = ankle - mass(poses[0])
                    flexion = [knee(frame["legs"][index]) for frame in poses]
                    if key == "frames":
                        highest = max(highest, max(flexion))
                    print(f"  {key} load {i} {side}, COM lead {lead:.5f} m, "
                          f"knee {flexion[0]:.2f}° at load, peak {max(flexion):.2f}° "
                          f"over {(stance-i)/fps:.4f} s of braking support")
                    if ankle <= poses[0]["pelvis"]["z"] or not 0.39 <= lead <= 0.44:
                        raise ValueError(f"MOVE-8: braking print at frame {i} outside the prescribed lead")
        print(f"  maximum drawn stance knee {highest:.2f}° in the straight stop")
        print("  MOVE-8 hardest-stop reference 106–119° comes from the R19 180° turn test "
              "(notes/02 §§9–10, MOVE-9 last contact 0.51 s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("captures", type=Path, nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        unpack(args.book, Path(folder))
    failed = False
    for path in args.captures:
        try:
            measure(path)
        except (ValueError, KeyError) as error:
            print(f"FAIL  {path}: {error}")
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
