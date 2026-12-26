"""Prepare a solid-free CHECK-7 input or prove the gun and rifle faults in WORK-12."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import check_motion, invoke, unpack


def swap(motion):
    for frame in motion["frames"]:
        frame["l"], frame["r"] = frame["r"], frame["l"]
    # Reversing the hand frames also reverses the palm normal of HAND-1.
    return "GATE-33", "fingers bend to the palm"


def freeze(motion):
    frames = motion["frames"]

    def travel(hold):
        name, first, last = hold["thing"], hold["from"], hold["to"]
        start = frames[first]["marks"][name]
        return max(math.dist(start, f["marks"][name]) for f in frames[first:last + 1])

    hold = max(motion["holds"], key=travel)
    side = hold["hand"]
    for frame in frames:
        frame[side] = frames[hold["from"]][side]
    return "GATE-37", f"{hold['thing']} does not swim in {side}"


def penetrate(motion):
    frames = motion["frames"]

    def centre(hold):
        index = (hold["from"] + hold["to"]) // 2
        shape = frames[index]["things"][hold["thing"]]
        if "box" in shape:
            point, *axes, size = shape["box"]
            return min(size), index, point, axes[size.index(min(size))]
        if "capsule" in shape:
            a, b, radius = shape["capsule"]
            axis = [y - x for x, y in zip(a, b)]
            u, v = sorted(range(3), key=lambda i: abs(axis[i]))[-2:]
            direction = [0.0, 0.0, 0.0]
            direction[u], direction[v] = -axis[v], axis[u]
            return radius, index, [(x + y) / 2 for x, y in zip(a, b)], direction
        raise ValueError("Use the rifle export with box or capsule grips")

    # GATE-34 prints only the deepest penetration. Pick the thickest held
    # solid, then demand the exact finger, frame and solid in the report.
    hold = max(motion["holds"], key=lambda h: centre(h)[0])
    _, index, point, direction = centre(hold)
    side = hold["hand"]
    # A point exactly on the centreline has no surface normal in HAND-6.
    # Offset one GATE-34 tolerance toward the nearest face.
    step = 0.002 * motion["axes"]["units_per_metre"] / math.hypot(*direction)
    frames[index][side]["index"][3] = [p + step * d for p, d in zip(point, direction)]
    return "GATE-34", f"frame {index} {side} index bone 3 in {hold['thing']}"


def prove(code, source, fault):
    # Each invocation starts from an untouched file. The book and exports
    # remain intact, and the temporary faults and checker logs are discarded.
    motion = json.loads(source.read_bytes())
    expected = fault(motion) if fault else None
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "hands.json"
        path.write_text(json.dumps(motion, allow_nan=False))
        rows = check_motion(code, path, True)
    return rows, expected


def exercise(code, source, pool, reference):
    baseline, _ = prove(code, source, None)
    failures = [gate for status, gate, _ in baseline if status == "FAIL"]
    print(f"{source.name} baseline: {len(baseline)} rows, failures {failures}", flush=True)
    if reference and failures:
        raise ValueError("The unmodified reference must pass")
    cases = {f.__name__: pool.submit(prove, code, source, f) for f in (swap, freeze, penetrate)}
    for name, case in cases.items():
        rows, (gate, detail) = case.result()
        # An existing red gate is never sufficient. Require a new failure
        # for this fault, including the measured target when GATE-34 was red.
        def hits(report):
            return [text for status, key, text in report if status == "FAIL" and key == gate and detail in text]
        caught = hits(rows)
        if len(caught) <= len(hits(baseline)):
            raise ValueError(f"{source.name} {name} did not trigger a new {gate} ({detail})")
        print(f"{source.name} {name}: FAIL {gate} {caught[0]}", flush=True)


def palm_check_input(source, destination):
    # check_hands.py:99-100 executes min() if any frame supplies trunk.
    # With only point targets there are no trunk/solid pairs to reduce.
    # Keep the original trace intact, including trunk and raw mesh data.
    motion = json.loads(source.read_bytes())
    if not motion["frames"] or motion["holds"] != [] or "view" in motion:
        raise ValueError("Expected a world contact trace without rigid holds")
    sides = {None: "lr", "adjust_belt": "lr", "adjust_strap": "r", "shout": "l", "scratch_neck": "r", "check_cuff": "r", "drink": "lr"}[motion.get("site_action")]
    fields = ("palm", "target", "inward", "up") if motion.get("site_action") else ("palm", "target", "inward")
    required = {f"{key}_{side}" for side in sides for key in fields}
    for index, frame in enumerate(motion["frames"]):
        if frame["things"] != {} or "camera" in frame or not required <= frame["marks"].keys():
            raise ValueError(f"GATE-42: frame {index} is not the expected solid-free palm contact")
        trunk = frame.pop("trunk")
        if len(trunk) != 3 or not all(math.isfinite(x) for x in trunk):
            raise ValueError(f"GATE-42: invalid trunk at frame {index}")
    with destination.open("x", encoding="utf-8") as out:
        json.dump(motion, out, allow_nan=False, separators=(",", ":"))
    print(f"GATE-42 not applicable: {len(motion['frames'])} frames with trunk, zero scene solids. "
          f"Only trunk was removed from {destination}. Full trace in {source}.")
    tool = "compendium_signal.py" if motion.get("site_action") else "compendium_view.py"
    print(f"GATE-34 has no solids to measure. Check palm contacts in the full trace with {tool}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True, help="Unmodified animation-compendium.zip")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--check-input", type=Path, help="Write a new checker input for solid-free palm contacts")
    parser.add_argument("hands", type=Path, help="Full studio motion --hands trace, rifle reload for WORK-12")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("Use at least one job")
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        root = Path(folder)
        code = unpack(args.book, root)
        if args.check_input:
            palm_check_input(args.hands, args.check_input)
            return
        gun = root / "gun.json"
        invoke([sys.executable, "-E", "-s", "-B", "demo_hands.py", "gun", gun], code, root / "demo.log")
        exercise(code, gun, pool, True)
        exercise(code, args.hands, pool, False)
    print("WORK-12 proved fault detection. Baseline failures still need repair.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        sys.exit(f"CHECK-7 incomplete: {exc}")
