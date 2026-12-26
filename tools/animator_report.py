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


def support(checker, motion, intervals, turn=None, plot=None, drive=None):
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
    # RUN-10. Keep the observed stance flexion in the report even
    # when all the gates pass. Use the drawn sole contact intervals.
    knees = [(checker["knee_flexion_deg"](f["hip_" + side], f["knee_" + side], f["ankle_" + side]), i, side)
             for i, (p, f) in enumerate(zip(motion["playback"], frames))
             if gait(p) == "run" or motion["kind"] == "run"
             for side in "lr" if down[side][i]]
    if knees:
        peak, i, side = max(knees)
        speed = math.hypot(*motion["playback"][i]["velocity"])
        print(f"  RUN-10 maximum knee flexion in stance {peak:.2f}° at frame {i} {side}, {speed:.3f} m/s")
    status = compare_plan(checker, motion["playback"], down, intervals, motion["loop"])
    if turn is not None:
        status = max(status, check_turn(checker, motion, down, turn, plot))
    if drive is not None:
        status = max(status, check_terrain(checker, motion, json.loads(drive.read_text()), down))
    return status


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
    def active(p):
        if p.get("ascent_phase") is not None:
            return True
        return p["gait"] != "" or p.get("programmed", False)

    for begin, end in checker["runs"](active(p) for p in playback):
        phase = [0.0]
        for i in range(begin + 1, end + 1):
            # MOVE-3 can reset to lift-off when a foot first leaves a short standing print.
            if playback[i].get("ascent_phase") is not None:
                # The terrain solver owns an unwrapped clock, independent of the background walk.
                delta = playback[i]["ascent_phase"] - playback[i-1]["ascent_phase"]
            else:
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


def heading_plot(path, curves, fps, target):
    # MOVE-5. One point per solver tick, including both standing margins.
    from html import escape
    width, height = 840, 340
    n = len(curves[0])
    scale = max(max(values) for values in curves)
    plot = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            '<g font-family="sans-serif" font-size="13" fill="#152e45">',
            f'<text x="60" y="24">{escape(path.stem)} · {target:g}° · {fps} Hz</text>']
    for value in range(0, int(abs(target)) + 1, 45):
        y = 286 - 224 * value / scale
        plot.append(f'<text x="10" y="{y+4}">{value}°</text><path d="M60 {y}h760" stroke="#dbe4e8"/>')
    for t in range((n-1) // fps + 1):
        x = 60 + 760 * t * fps / (n-1)
        plot.append(f'<text x="{x}" y="313" text-anchor="middle">{t} s</text>')
    names = ("Head", "Chest", "Pelvis", "Left foot", "Right foot")
    colors = ("#ac3241", "#037a66", "#27489a", "#866523", "#7b6989")
    for k, (values, name, color) in enumerate(zip(curves, names, colors)):
        points = " ".join(f"{60+760*i/(n-1):.2f},{286-224*y/scale:.2f}" for i, y in enumerate(values))
        dash = ' stroke-dasharray="5 4"' if k > 2 else ""
        plot.append(f'<text x="{325+95*k}" y="24" fill="{color}">{name}</text>')
        plot.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="1.8"{dash}/>')
    plot.append("</g></svg>")
    path.write_text("\n".join(plot))


def check_turn(checker, motion, down, target, plot):
    frames = motion["playback"]
    if abs(target) not in (90, 180) or any(len(p.get("yaw", [])) != 5 for p in frames):
        print("NOT USABLE. A stepping turn needs 90 or 180 degrees and all five measured bone headings.")
        return 2
    # Accumulate signed yaw relative to the initial drawing, crossing ±pi continuously.
    curves = [[0.0] for _ in range(5)]
    direction = math.copysign(1.0, target)
    for a, b in zip(frames, frames[1:]):
        for values, old, new in zip(curves, a["yaw"], b["yaw"]):
            values.append(values[-1] + direction * math.degrees(math.remainder(new - old, math.tau)))
    status = 0
    for i, side in enumerate("lr"):
        values = curves[i + 3]
        for label, held in (("planned", (p["planned_" + side] for p in frames)), ("measured", down[side])):
            spans = checker["runs"](held)
            if len(spans) < 2:
                print(f"FAIL  MOVE-4  no step on {side}")
                status = 1
                continue
            drift = max(max(values[a:b+1]) - min(values[a:b+1]) for a, b in spans)
            step = max(abs(values[b] - values[a]) for (_, a), (b, _) in zip(spans, spans[1:]))
            # MOVE-4 specifies planted yaw to one decimal place (0.0°).
            # Show the unrounded residual and retain millidegrees on the step cap.
            ok = round(drift, 1) == 0 and round(step, 3) <= 75
            print(f"{'PASS' if ok else 'FAIL'}  MOVE-4  {label} {side}  "
                  f"held {drift:.6f}°, largest step {step:.6f}°")
            status = max(status, int(not ok))
    for label, lead, follow in zip(("head vs chest", "chest vs pelvis"), curves, curves[1:]):
        difference = [a-b for a, b in zip(lead, follow)]
        ok = round(min(difference), 3) >= 0 and max(difference) > 0
        print(f"{'PASS' if ok else 'FAIL'}  MOVE-5  {label}  "
              f"lead {min(difference):.6f}° to {max(difference):.6f}°")
        status = max(status, int(not ok))
    if any(round(c[-1], 3) != abs(target) for c in curves[:3]):
        print("FAIL  MOVE-5  target and final heading differ")
        status = 1
    if plot is not None:
        heading_plot(plot, curves, motion["fps"], target)
    return status


def check_terrain(checker, motion, drive, down):
    """Compare table 8-1 or 8-2 with measured joints, keeping the entire path in the gates."""
    series, frames, ground = motion["playback"], motion["frames"], motion["ground"]
    if (drive["fps"] != motion["fps"] or drive["settle"] != series[0]["step"]
            or len(drive["frames"]) != series[-1]["step"]
            or any(p.get("ascent_phase") is None for p in series)):
        print("NOT USABLE. The terrain request log and capture do not match.")
        return 2
    flight = drive["stairs"]
    forward = math.copysign(1, series[-1]["root"][2] - series[0]["root"][2])
    if flight:
        direction = "up" if flight["rise"] > 0 else "down"
        row = "stairs_" + direction
        label = "MOVE-11"
        lo = flight["edge"]
        hi = lo + (flight["count"] - 1) * flight["depth"]

        def inside(point):
            return lo <= forward * (point[2] - series[0]["root"][2]) <= hi
    else:
        direction = "down" if forward > 0 else "up"
        angle = math.degrees(math.atan2(drive["height"], drive["length"]))
        # At steeper grades MOVE-10 clamps the posture to the outer recording.
        if round(angle, 4) != 7.5 and round(angle, 4) < 10:
            print(f"NOT USABLE. No single recorded comparison for a {angle:.4f}° slope.")
            return 2
        row = "slope_" + ("7.5" if round(angle, 4) == 7.5 else "10") + "_" + direction
        label = f"MOVE-10 {angle:.4f}°"

        def inside(point):
            return 0 <= drive["ramp_z"] - point[2] <= drive["length"]
    # GATE-19 uses world Y over 2% to 28% of a stride. Show the
    # elevation traversed during the same measured interval. Keep the
    # untouched world-space gate and its original result above.
    starts = [[a for a, _ in checker["runs"](down[s]) if a] for s in "lr"]
    periods = [b - a for side in starts for a, b in zip(side, side[1:])]
    if periods:
        stride = sum(periods) / len(periods)
        intervals = [(round(a + .02 * stride), round(a + .28 * stride))
                     for side in starts for a in side if a + .3 * stride < len(series)]
        if intervals:
            def surface(i):
                z = series[i]["root"][2]
                if flight:
                    steps = 1 + (forward * (z - series[0]["root"][2]) - lo) / flight["depth"]
                    return flight["rise"] * min(flight["count"], max(0, steps))
                return drive["height"] * min(1, max(0, (drive["ramp_z"] - z) / drive["length"]))

            change, a, b = min((frames[b]["pelvis"][1] - frames[a]["pelvis"][1], a, b)
                               for a, b in intervals)
            print(f"  GATE-19 interval {a}-{b}, world pelvis {change*1000:+.1f} mm, "
                  f"course elevation {(surface(b)-surface(a))*1000:+.1f} mm")
    table = checker["TABLES"][row]
    values, middle, lean, pitch, clearance = [], [], [], [], []
    for i, (p, f) in enumerate(zip(series, frames)):
        _, up, ahead = checker["pelvis_frame"](f["hip_l"], f["hip_r"], f["pelvis"], f["chest"])
        interior = all(inside(f[name + side]) for side in "lr" for name in ("heel_", "toe_"))
        if interior:
            trunk = checker["sub"](f["chest"], f["pelvis"])
            lean.append(math.degrees(math.atan2(forward * trunk[2], trunk[1])))
        for sign, side in enumerate("lr"):
            hip = checker["hip_flexion_deg"](f["hip_" + side], f["knee_" + side], up, ahead)
            knee = checker["knee_flexion_deg"](f["hip_" + side], f["knee_" + side], f["ankle_" + side])
            values.append((hip, knee))
            if interior:
                middle.append((hip, knee))
            if not flight or not i or not inside(f["ball_" + side]):
                continue
            before = series[i - 1]["ascent_phase"] + 0.5 * sign
            now = p["ascent_phase"] + 0.5 * sign
            if int(before) < int(now):
                pitch.append(checker["foot_pitch_deg"](f["heel_" + side], f["ball_" + side]))
            if direction == "down":
                at = table["scalars"]["toe_clearance_at_percent"]["mean"] / 100
                event = math.floor(now) + at
                if before < event <= now:
                    key = "toe_" + side
                    prior = frames[i - 1][key][1] - ground[i - 1][key]
                    after = f[key][1] - ground[i][key]
                    clearance.append(1000 * (prior + (after - prior) * (event - before) / (now - before)))
    if not middle or (flight and not pitch) or (row == "stairs_down" and not clearance):
        print("NOT USABLE. Insufficient samples inside the measured terrain.")
        return 2
    print(f"  {label} {row}, {len(lean)} frames with both feet inside")
    for j, key in enumerate(("hip_flexion", "knee_flexion")):
        ref = max(table["curves"][key]["mean"])
        print(f"  {key} peak {max(v[j] for v in values):.2f}° entire path, "
              f"{max(v[j] for v in middle):.2f}° inside, recording {ref:.2f}°")
    print(f"  trunk against vertical {min(lean):.2f}° to {max(lean):.2f}° inside")
    if pitch:
        print(f"  pitch at first landing sample {min(pitch):.2f}° to {max(pitch):.2f}°")
    if clearance:
        print(f"  toe clearance at {at:.0%} {min(clearance):.2f} to {max(clearance):.2f} mm, "
              f"recording {table['scalars']['toe_clearance_mm']['mean']:.2f} mm")
    return 0


def requests(playback, fps):
    """Report actual travel and speed after each wish, including an interrupted launch."""
    if not any(p.get("wish") is not None for p in playback):
        return 0
    if any(p.get("wish") is None for p in playback):
        print("NOT USABLE. Missing wishes in a command sequence.")
        return 2
    first = [i for i, p in enumerate(playback) if not i or p["wish"] != playback[i-1]["wish"]]
    for start, end in zip(first, first[1:] + [len(playback)]):
        if start == 0:
            continue
        wish = playback[start]["wish"]
        previous = playback[start-1]
        block = playback[start:end]
        distance = math.dist(previous["root"][::2], block[-1]["root"][::2])
        speeds = [math.hypot(*p["velocity"]) for p in block]
        print(f"  request frame {start}, {wish:.3f} m/s, actual {speeds[0]:.3f} to {speeds[-1]:.3f} m/s, "
              f"peak {max(speeds):.3f} m/s, travel {distance:.3f} m")
        if not wish:
            stopped = next((i for i, speed in enumerate(speeds) if not speed), None)
            settled = next((i for i, p in enumerate(block) if not gait(p)), None)
            if stopped is not None and settled is not None:
                print(f"  speed zero after {(stopped+1)/fps:.4f} s, standing after {(settled+1)/fps:.4f} s")
            elif end == len(playback):
                print("FAIL  MOVE-1  final stop did not reach standing")
                return 1
            else:
                print("  another request arrived before the stop completed")
    return 0


def rig_limits(playback):
    # Same thresholds as the rig report on the studio source clips.
    status = 0
    for key, label in (("limits", "final"), ("source_limits", "programmed")):
        if not any(p.get(key) for p in playback):
            continue
        peaks = [(i, p[key]) for i, p in enumerate(playback) if p.get(key)]
        if key == "limits" and len(peaks) != len(playback):
            print("NOT USABLE. Missing rig measurements.")
            return 2
        failed = sum(x["excess"] > 1e-4 or x["share"] > 1 + 1e-6 for _, x in peaks)
        i, angle = max(peaks, key=lambda pair: pair[1]["excess"])
        j, cone = max(peaks, key=lambda pair: pair[1]["share"])
        print(f"{'FAIL' if failed else 'PASS'}  RIG-5  {label}, {failed}/{len(peaks)} outside range, "
              f"peak excess {angle['excess']:.8f} rad {angle['dof']} frame {i}, "
              f"swing {100*cone['share']:.6f}% {cone['bone']} frame {j}")
        status = max(status, int(bool(failed)))
    return status


def report(checker, path, args, sweep=False, turn=None, drive=None):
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
    plot = path.with_suffix(".yaw.svg") if args.plot_turns and turn is not None else None
    status = max(status, support(checker, motion, args.intervals, turn, plot, drive))
    status = max(status, rig_limits(playback), requests(playback, fps))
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
    parser.add_argument("--turn", nargs=2, action="append", default=[], metavar=("DEGREES", "FILE"),
                        help="MOVE-4/5 stepping turn with signed target in degrees")
    parser.add_argument("--terrain", nargs=2, action="append", default=[], metavar=("FILE", "DRIVE"),
                        help="compare the entire path and the slope or stair portion to MOVE-10/11")
    parser.add_argument("--plot-turns", action="store_true", help="write the five measured yaw curves beside each turn")
    parser.add_argument("--intervals", action="store_true", help="show inclusive sole contact and flight frames")
    parser.add_argument("--verbose", action="store_true", help="show every passing gate too")
    parser.add_argument("--before-ground", action="store_true", help="also check the programmed base on flat ground")
    args = parser.parse_args()
    if not args.files and not args.sweep and not args.turn and not args.terrain:
        parser.error("supply at least one capture")
    checker = runpy.run_path(str(args.book / "code/check.py"))
    results = [report(checker, path, args) for path in args.files]
    results.extend(report(checker, path, args, True) for path in args.sweep)
    results.extend(report(checker, Path(path), args, turn=float(angle)) for angle, path in args.turn)
    results.extend(report(checker, Path(path), args, drive=Path(drive)) for path, drive in args.terrain)
    return max(results)


if __name__ == "__main__":
    raise SystemExit(main())
