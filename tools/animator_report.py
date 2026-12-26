"""Inspect engine and fitted playback with the supplied compendium's original checker.

python3 -IB tools/animator_report.py --book /path/to/animation-compendium \
    out/walk.json out/walk_start.json --sweep out/transitions.json --intervals
"""

import argparse
import contextlib
import io
import json
import math
from pathlib import Path
import runpy


def gates(checker, motion, verbose):
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        status = checker["check"](motion)
    for line in log.getvalue().splitlines():
        if verbose or not line.startswith("PASS"):
            print(line)
    return status


def support(checker, motion, intervals):
    frames, ground = motion["frames"], motion["ground"]
    axes = motion["axes"]
    down = {side: [False] * len(frames) for side in "lr"}
    for key in ground[0]:
        heights = [
            checker["to_book"](frame[key], axes["left"], axes["up"], axes["forward"],
                               axes["units_per_metre"])[1] - ground[i][key]
            for i, frame in enumerate(frames)
        ]
        contacts = checker["contacts"](heights)
        if intervals:
            print(f"  {key} " + " ".join(f"{a}-{b}" for a, b in contacts))
        for a, b in contacts:
            down[key[-1]][a:b + 1] = [True] * (b - a + 1)
    air = checker["runs"](not left and not right for left, right in zip(down["l"], down["r"]))
    count = sum(b - a + 1 for a, b in air)
    print(f"  air {count}/{len(frames)} frames over {len(air)} intervals")
    if intervals and air:
        print("  air " + " ".join(f"{a}-{b}" for a, b in air))
    return compare_plan(checker, motion["playback"], down, intervals, motion["loop"])


def endpoints(spans, last, loop):
    # A print spanning the loop seam is one interval. Keep both physical endpoints.
    if loop and len(spans) > 1 and spans[0][0] == 0 and spans[-1][1] == last:
        return [(spans[-1][0], spans[0][1])] + spans[1:-1]
    return spans


def compare_plan(checker, playback, down, intervals, loop):
    # FEET-3 compares the endpoints in stride phase, including each change of speed.
    if "planned_l" not in playback[0]:
        print("  FEET-3 contact plan was not recorded")
        return 0
    status = 0
    for begin, end in checker["runs"](p["gait"] != "" or p.get("programmed", False) for p in playback):
        phase = [0.0]
        for i in range(begin + 1, end + 1):
            # MOVE-3 can reset to lift-off when a foot first leaves a short standing print.
            delta = math.remainder(playback[i]["phase"] - playback[i - 1]["phase"], 1.0)
            phase.append(phase[-1] + delta)
        for side in "lr":
            planned = checker["runs"](p["planned_" + side] for p in playback[begin:end + 1])
            measured = checker["runs"](down[side][begin:end + 1])
            if intervals:
                for label, spans in (("planned", planned), ("measured", measured)):
                    print(f"  {label} {side} " + " ".join(f"{begin+a}-{begin+b}" for a, b in spans))
            wraps = loop and begin == 0 and end + 1 == len(playback)
            planned = endpoints(planned, end - begin, wraps)
            measured = endpoints(measured, end - begin, wraps)
            if len(planned) != len(measured):
                print(f"FAIL  FEET-3  {side} planned {len(planned)} intervals, measured {len(measured)}")
                status = 1
                continue
            if planned:
                def error(a, b):
                    diff = abs(phase[a] - phase[b])
                    return min(diff, abs(round(phase[-1]) - diff)) if wraps else diff

                # The first contact can lie on either side of the wrap at frame zero.
                shifts = range(len(planned)) if wraps else (0,)
                drift, target, actual = min(
                    max((error(a, b), begin + a, begin + b)
                        for expected, observed in zip(planned, measured[k:] + measured[:k])
                        for a, b in zip(expected, observed)) for k in shifts
                )
                if drift > 0.03:
                    print(f"FAIL  FEET-3  {side} planned frame {target}, measured {actual}, "
                          f"drift {100*drift:.2f}% of stride, limit 3%")
                    status = 1
    return status


def gait(frame):
    # Old captures have no gait field. Check the base tracks independently of it.
    tracks = [t["clip"] for t in frame["tracks"] if t["weight"] > 0]
    walking = any(name.startswith("walk_") for name in tracks)
    running = any(name.startswith(("run_", "sprint_")) for name in tracks)
    if walking and running:
        return "mixed"
    if walking or running:
        return "walk" if walking else "run"
    return frame.get("gait", "")


def changes(checker, motion, verbose):
    playback, fps = motion["playback"], motion["fps"]
    states = []
    status = 0
    for i, frame in enumerate(playback):
        mode = gait(frame)
        if mode in ("", "mixed") or (states and states[-1] == mode):
            continue
        states.append(mode)
        if len(states) == 1:
            continue
        # MOVE-6 includes one second before and two seconds after each change.
        first, last = i - fps, i + 2 * fps
        print(f"  frame {i} to {mode} at {math.hypot(*frame['velocity']):.3f} m/s, "
              f"phase {frame['phase']:.4f}, MOVE-6 frames {first}-{last}")
        if first < 0 or last >= len(playback):
            print("FAIL  MOVE-6  incomplete window")
            status = max(1, status)
            continue
        window = dict(motion)
        for key in ("frames", "ground", "playback"):
            window[key] = motion[key][first:last + 1]
        status = max(status, gates(checker, window, verbose))
    if states != ["walk", "run", "walk"]:
        print("FAIL  RUN-1  expected walk, run, walk. Got", states)
        status = max(1, status)
    return status


def report(checker, path, args, sweep=False):
    motion = json.loads(path.read_text())
    playback, fps = motion["playback"], motion["fps"]
    print(f"{path}  {motion['kind']}  {len(playback)} frames at {fps} Hz")
    if (fps < 60 or len(motion["frames"]) != len(playback) or len(motion["ground"]) != len(playback)
            or not playback or (sweep and motion["kind"] != "action")
            or any(p["step"] != playback[0]["step"] + i or p["time"] != p["step"] / fps
                   for i, p in enumerate(playback))):
        print("NOT USABLE. Check capture type, step continuity, timestamps and frame counts.")
        return 2
    status = gates(checker, motion, args.verbose)
    if status == 2:
        return status
    distance = math.dist(playback[0]["root"][::2], playback[-1]["root"][::2])
    speed = distance / (playback[-1]["time"] - playback[0]["time"])
    programmed = sum(p.get("programmed", False) for p in playback)
    if programmed:
        print(f"  programmed base in {programmed}/{len(playback)} frames")
        if any(p.get("programmed") and p["tracks"] for p in playback):
            print("FAIL  Programmed frame also uses a base clip")
            status = max(1, status)
    mixed = sum(gait(p) == "mixed" for p in playback)
    print(f"  mean forward speed {speed:.5f} m/s, mixed walk/run tracks in {mixed} frames")
    if mixed:
        print("FAIL  MOVE-6  walking and running feet mixed")
        status = max(1, status)
    status = max(status, support(checker, motion, args.intervals))
    if args.before_ground:
        heights = {height for ground in motion["ground"] for height in ground.values()}
        if len(motion.get("before_ground", [])) != len(playback) or len(heights) != 1:
            print("NOT USABLE. A ground comparison needs programmed frames on one flat floor.")
            return 2
        print("  programmed pose before ground handling")
        status = max(status, gates(checker, dict(motion, frames=motion["before_ground"]), args.verbose))
    if sweep:
        status = max(status, changes(checker, motion, args.verbose))
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True, help="animation-compendium folder")
    parser.add_argument("files", type=Path, nargs="*", help="steady clips or actions")
    parser.add_argument("--sweep", type=Path, action="append", default=[], help="RUN-1 walk_run action")
    parser.add_argument("--intervals", action="store_true", help="show inclusive sole contact and flight frames")
    parser.add_argument("--verbose", action="store_true", help="show every passing gate too")
    parser.add_argument("--before-ground", action="store_true", help="also check the programmed base on flat ground")
    args = parser.parse_args()
    if not args.files and not args.sweep:
        parser.error("supply at least one capture")
    checker = runpy.run_path(str(args.book / "code/check.py"))
    results = [report(checker, path, args) for path in args.files]
    results.extend(report(checker, path, args, True) for path in args.sweep)
    return max(results)


if __name__ == "__main__":
    raise SystemExit(main())
