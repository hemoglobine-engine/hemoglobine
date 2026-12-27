"""Measure the two small-piece handoffs on the complete played loop."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import clip_info, coverage, chord_report, skin_report, unpack
from compendium_view import action_balance, check_digit_mesh, wrist_strain, carry_speed, reach_report, head_report


def piece_motion(frames, fps, i, start, end):
    # HAND-9. One deposited piece and the next supply are distinct
    # instances. Check the lifetime from arrival on the donor palm
    # until the next lay. It includes both parent changes.
    from measure import sub
    centres = [frames[k % len(frames)]["marks"][f"center_{i}"] for k in range(start, end)]
    delta = [math.dist(sub(a, b), sub(b, c)) * fps for a, b, c in zip(centres, centres[1:], centres[2:])]
    for k in range(2, len(delta) - 2):
        near = max(delta[max(0, k-6):k-1] + delta[k+2:k+7] + [.02])
        if delta[k] > 5 * near and delta[k] > .5:
            raise ValueError(f"HAND-9: piece {i+1} pops at frame {start+k+1} by {delta[k]:.3f} m/s")


def delivery_speed(frames, fps, rate, begin, end, i):
    # HAND-9 supplies the specific observed carry band above 0.6 m.
    # For shorter distances use the UPPER-8 reaching measurements.
    wrist = [f["r"]["wrist"] for f in frames[begin:end + 1]]
    steps = [math.dist(a, b) for a, b in zip(wrist, wrist[1:])]
    length = sum(steps)
    if length < .6:
        return carry_speed(frames, fps, rate, begin // rate, end // rate, i)
    duration = (end - begin) / fps
    speed = max(steps) * fps
    top = (steps.index(max(steps)) + .5) / len(steps)
    knots = wrist[::rate]
    v = [math.dist(a, b) for a, b in zip(knots, knots[1:])]
    peaks = sum(a < b >= c for a, b, c in zip(v, v[1:], v[2:]))
    if (length > 1.07 or not 1.32 <= duration <= 1.68 or not .90 <= speed <= 1.47
            or not .21 <= top <= .46 or peaks != 1):
        raise ValueError(f"HAND-9: carry {i+1}, {length:.4f} m in {duration:.3f} s, "
                         f"{peaks} peaks, {speed:.3f} m/s at {top:.1%}")
    return f"{length:.4f} m in {duration:.3f} s, {speed:.3f} m/s at {top:.1%}"


def verify(clip, motion, request):
    from hand import reach_time
    frames, fps = motion["frames"], motion["fps"]
    count = clip["count"] - 1
    cycles = 3
    rate, rem = divmod(len(frames), cycles * count)
    if (clip["name"] != "sort_hands" or not clip["loops"] or not rate or rem or fps < 60 - 1e-4
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)):
        raise ValueError("WORK-5: expected three complete loops")
    if count != 2 * round(60 / (25 * clip["step"])):
        raise ValueError("UPPER-6: expected two light effort breaths")
    held = clip["held"]
    if len(held) != 2 or any(p["prop"] != request["item"] for p in held):
        raise ValueError("HAND-8: expected two separate objects")
    events = clip["events"]
    if [e["name"] for e in events] != ["take_1", "lay_right", "take_2", "lay_left"]:
        raise ValueError("WORK-2: missing take or lay")
    expected = []
    peak = drift = load = gap = facing = deviation = transfer = 0.
    radius = frames[0]["things"]["prop_0_0"]["capsule"][2]
    if radius <= 0:
        raise ValueError("HAND-2: nonpositive piece radius")
    reach_report(frames)
    head_report(motion)
    for i, prop in enumerate(held):
        name = f"prop_{i}_0"
        drop = "left" if i else "right"
        if request[drop] != ("table.left" if i else "table.right"):
            raise ValueError("WORK-2: altered destination")
        dest = [request[drop[0]+k] for k in "xyz"]
        a, b = [round(prop[key] * fps) for key in ("from", "to")]
        c = count * rate if i == 1 else round(held[1]["from"] * fps)
        if [prop["from"], prop["to"]] != [e["time"] for e in events[2*i:2*i+2]]:
            raise ValueError("HAND-9: hold and event times differ")
        for loop in range(cycles):
            offset = loop * count * rate
            expected.append(("r", name, a + offset, b + offset - 1))
            previous = round(held[1-i]["to"] * fps) + offset
            piece_motion(frames, fps, i, previous - (count * rate if not i else 0),
                         previous + (count * rate if i else 0))
            for k in range(a, b + 1):
                f = frames[k + offset]
                p = f["pinch"]
                if (not math.isclose(2 * radius, p["width"], rel_tol=1e-6)
                        or not math.isclose(radius, f["things"][name]["capsule"][2], rel_tol=1e-6)):
                    raise ValueError("HAND-10: pinch width varies")
                gap = max(gap, abs(p["gap"] - p["width"]))
                facing = max(facing, p["facing"])
                deviation = max(deviation, p["index"], p["thumb"])
                places = f["marks"]
                center = places[f"center_{i}"]
                expected_center = places["support"]
                for axis in (0, 2):
                    peak = max(peak, abs(expected_center[axis] - places["palm_l"][axis]))
                if k <= a + round(.1 * fps):
                    peak = max(peak, math.dist(center, expected_center))
                if k >= b - 1:
                    peak = max(peak, math.dist(center, dest))
                if k in (a, b):
                    prev = frames[k + offset - 1]["marks"][f"center_{i}"]
                    transfer = max(transfer, math.dist(center, prev))
            for k in range(b, b + round(.25 * fps) + 1):
                f = frames[k + offset]
                drift = max(drift, math.dist(f["r"]["wrist"], frames[b + offset]["r"]["wrist"]))
                peak = max(peak, math.dist(f["marks"][f"center_{i}"], dest))
        trip = delivery_speed(frames, fps, rate, a + round(.1*fps), b, i)
        # HAND-7/9. Exact moving part of the shared departure
        # and entry. The stationary opening and final closure
        # have a fixed wrist. Check them separately above.
        begin = round((b + .25 * fps) / rate)
        end = round(c / rate)
        back = carry_speed(frames, fps, rate, begin, end, i, reach=True)
        points = [f["r"]["wrist"] for f in frames[begin*rate:c+1]]
        reach = sum(math.dist(x, y) for x, y in zip(points, points[1:]))
        seconds = reach_time(reach, 2 * radius)
        if .38 <= reach <= .85:
            speed_peak = 24 * (7/15)**1.75 * (8/15)**2
            slowest = math.floor(reach * speed_peak / (.82 * clip["step"])) * clip["step"]
            seconds = min(slowest, 1.10, seconds * 2 / 1.75)
        if abs((c-b)/fps - .25 - seconds) > .5 * clip["step"] + 1e-5:
            raise ValueError("HAND-7: regrip duration does not match wrist travel and piece width")
        print(f"HAND-7/9: {request[drop]}, carry {trip}, return {reach * 1000:.2f} mm in {(c-b)/fps:.3f} s including the opening, {back}.")
    actual = [(x["hand"], x["thing"], x["from"], x["to"]) for x in motion["holds"]]
    if sorted(expected) != sorted(actual):
        raise ValueError("HAND-8: CHECK-7 holds do not match the played parents")
    load = max(wrist_strain(f, side) for f in frames for side in "lr")
    print(f"HAND-10: gap error {gap * 1000:.3f} mm. Facing {facing:.3f} deg, individual deviation {deviation:.3f} deg.")
    print(f"HAND-9: site error {peak * 1000:.3f} mm, transfer movement {transfer * 1000:.3f} mm, release drift {drift * 1000:.3f} mm. USE-3: peak strain {load:.4f}.")
    if (load > 1 or max(peak, transfer, drift, gap) > .002 or facing > 50 or deviation > 45
            or motion["mesh_overlaps"]["prop"]["failed"]):
        raise ValueError("HAND-5/8/9/10 or USE-3: sorting failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("clip", type=Path)
    parser.add_argument("body", type=Path)
    parser.add_argument("hands", type=Path)
    args = parser.parse_args()
    clip = clip_info(args.clip)
    motion = json.loads(args.hands.read_bytes())
    request = Path(__file__).resolve().parents[1] / "assets/animation/compendium/sort_hands.json"
    coverage(motion, True)
    with tempfile.TemporaryDirectory() as folder:
        sys.path.insert(0, str(unpack(args.book, Path(folder))))
        action_balance(motion, args.body, standing=True)
        verify(clip, motion, json.loads(request.read_text()))
        for row in [*skin_report(motion), *chord_report(motion)]:
            print(*row)
        check_digit_mesh(motion)


if __name__ == "__main__":
    main()
