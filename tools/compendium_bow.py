"""Check bow hold, measured string contacts and cheek anchoring on FK playback."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import clip_info, coverage, chord_report, skin_report, unpack
from compendium_view import action_balance, check_digit_mesh, wrist_strain, carry_speed, reach_report, head_report


def check_bow(clip, motion):
    from measure import sub, angle_deg
    from hand import reach_time
    frames, fps = motion["frames"], motion["fps"]
    rate, rem = divmod(len(frames) - 1, clip["count"] - 1)
    if (clip["name"] not in ("bow_draw", "bow_loose") or clip["loops"] or not rate or rem
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)):
        raise ValueError("WORK-5: incomplete bow playback")
    loose = clip["name"] == "bow_loose"
    event, = clip["events"]
    tool, = clip["held"]
    left, right = motion["holds"]
    if event["name"] != ("loose" if loose else "full_draw") or tool["prop"] != "bow":
        raise ValueError("WORK-2: missing bow or draw event")
    start = round(.5 * fps)
    contact = round(event["time"] * fps)
    last = len(frames) - 1
    if contact != (start if loose else last - start):
        raise ValueError("WORK-5: incorrect event margin")
    release = contact if loose else last
    if (left["hand"] != "l" or not left["thing"].startswith("bow_") or left["from"] != 0
            or left["to"] != last or right["hand"] != "r" or right["thing"] != "string_0"
            or right["from"] != 0 or right["to"] != release):
        raise ValueError("HAND-8: incorrect bow or string parent interval")
    reach_report(frames)
    head_report(motion)
    bend = 90.
    strain = error = touch = cheek = angle = pull = 0.
    for i, f in enumerate(frames):
        marks = f["marks"]
        things = f["things"]
        strain = max(strain, *(wrist_strain(f, side) for side in "lr"))
        for side in "lr":
            arm = f[side]
            plane = angle_deg(sub(arm["wrist"], arm["shoulder"]), marks[f"bend_{side}"])
            bend = min(bend, plane, 180 - plane)
        if loose or i >= contact:
            cheek = max(cheek, math.dist(marks["cheek_r"], marks["palm_r"]))
        if i > release:
            if "string_0" in marks or any(s.startswith("string_") for s in things):
                raise ValueError("HAND-9: string attached after release")
            continue
        a, b, radius = things["string_0"]["capsule"]
        c, top, r = things["string_1"]["capsule"]
        d, bottom, s = things["string_2"]["capsule"]
        if r != radius or s != radius or radius <= 0:
            raise ValueError("HAND-2: string radii inconsistent")
        error = max(error, math.dist(c, b), math.dist(d, a), math.dist(top, marks["top"]),
                    math.dist(bottom, marks["bottom"]))
        start_at_rest = math.dist(marks["string_rest"], marks["string_0"])
        if not loose and i <= start:
            touch = max(touch, start_at_rest)
        if loose or i >= contact:
            aim = sub(marks["rest"], marks["string_rest"])
            actual = sub(marks["rest"], marks["string_0"])
            angle = max(angle, angle_deg(actual, aim))
            pull = max(pull, start_at_rest)
    print(f"UPPER-2: minimum elbow plane angle {bend:.3f} degrees.")
    if bend < 10:
        raise ValueError("UPPER-2: elbow plane undefined")
    print(f"USE-3: peak wrist strain {strain:.5f}. HAND-8: worst tip or join error {1000*error:.4f} mm. "
          f"String touch {1000*touch:.4f} mm, cheek error {1000*cheek:.4f} mm, alignment {angle:.4f} degrees, draw {1000*pull:.3f} mm.")
    if (strain > 1 or max(error, touch, cheek) > .002 or angle > 2 or pull <= 0
            or motion["mesh_overlaps"]["prop"]["failed"]):
        raise ValueError("HAND-5/8 or USE-3: bow contacts failed")
    if loose:
        settle = round(.38 / clip["step"]) * clip["step"]
        if abs(last / fps - 1.0 - .25 - settle) > 1e-5:
            raise ValueError("HAND-9/11: wrong opening or recovery duration")
        print("HAND-9/11: opens on the anchored wrist, then relaxes. No string trajectory after release.")
    else:
        begin, end = round(start / rate), round(contact / rate)
        timings = []
        for who, grip in (("l", left), ("r", right)):
            length = math.dist(frames[start][who]["wrist"], frames[contact][who]["wrist"])
            width = frames[0]["things"][grip["thing"]]["capsule"][2] * 2
            timings.append(reach_time(length, width))
            result = carry_speed(frames, fps, rate, begin, end, 0, hand=who, reach=True)
            print(f"UPPER-8: {who}, {1000*length:.3f} mm, {result}.")
        if abs((end-begin) * clip["step"] - max(timings)) > clip["step"] + 1e-5:
            raise ValueError("UPPER-8: inaccurate duration for the two simultaneous reaches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("clip", type=Path)
    parser.add_argument("body", type=Path)
    parser.add_argument("hands", type=Path)
    args = parser.parse_args()
    clip = clip_info(args.clip)
    motion = json.loads(args.hands.read_bytes())
    coverage(motion, True)
    with tempfile.TemporaryDirectory() as folder:
        sys.path.insert(0, str(unpack(args.book, Path(folder))))
        action_balance(motion, args.body)
        check_bow(clip, motion)
        for row in [*skin_report(motion), *chord_report(motion)]:
            print(*row)
        check_digit_mesh(motion)


if __name__ == "__main__":
    main()
