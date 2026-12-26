"""CHECK-5 and WORK-12. Exercise the unchanged body checker on isolated copies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile

from compendium import check_motion, invoke, unpack


def swap(motion):
    for frame in [motion["rest"], *motion["frames"]]:
        for left in frame:
            if left.endswith("_l"):
                right = left[:-1] + "r"
                frame[left], frame[right] = frame[right], frame[left]
    return "GATE-02"


def lower(motion):
    axes = motion["axes"]
    step = [0.03 * axes["units_per_metre"] * x for x in axes["up"]]
    for frame in motion["frames"]:
        for key, point in frame.items():
            frame[key] = [p - x for p, x in zip(point, step)]
    return "GATE-04"


def displace(motion):
    frames = motion["frames"]
    travel = [0.1 * (x - y) for x, y in zip(frames[-1]["pelvis"], frames[0]["pelvis"])]
    for frame in frames:
        frame["ankle_l"] = [p + x for p, x in zip(frame["ankle_l"], travel)]
    return "GATE-03"


def omit(motion):
    frames = motion["frames"]
    # A dropped sample can break the hip link (GATE-03), produce a
    # discontinuity (GATE-11), or both. Drop one in the fastest swing.
    def displacement(i):
        return sum((a - b)**2 for a, b in zip(frames[i]["ankle_l"], frames[i + 1]["ankle_l"]))
    i = max(range(1, len(frames) - 1), key=displacement)
    for name in ("hip_l", "knee_l", "ankle_l", "heel_l", "ball_l", "toe_l"):
        frames[i][name] = frames[i + 1][name]
    return ("GATE-11", "GATE-03")


def freeze(motion):
    frames = motion["frames"]
    for frame in frames:
        for name in ("knee_r", "ankle_r", "heel_r", "ball_r", "toe_r"):
            frame[name] = frames[0][name]
    return "GATE-03"


def reverse(motion):
    motion["frames"].reverse()
    if isinstance(motion["ground"], list):
        motion["ground"].reverse()
    return "GATE-13"


def exercise(code, source, pool):
    def trial(fault):
        motion = json.loads(source.read_bytes())
        expected = fault(motion) if fault else None
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "motion.json"
            path.write_text(json.dumps(motion, allow_nan=False))
            rows = check_motion(code, path, False)
        return expected, {gate: text for status, gate, text in rows if status == "FAIL"}

    _, baseline = trial(None)
    if baseline:
        raise ValueError(f"{source}: existing failures {list(baseline)}, need a passing control")
    cases = {f.__name__: pool.submit(trial, f) for f in (swap, lower, displace, omit, freeze, reverse)}
    for name, result in cases.items():
        expected, failures = result.result()
        gates = expected if isinstance(expected, tuple) else (expected,)
        hit = next((g for g in gates if g in failures), None)
        if hit is None:
            raise ValueError(f"{source} {name} did not trip {expected}, got {list(failures)}")
        print(f"{source.name} {name} FAIL {hit} {failures[hit]}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("walks", nargs="+", type=Path, help="CHECK-2 forward walks from the live animator or studio")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        code = unpack(args.book, Path(folder))
        reference = Path(folder) / "reference.json"
        invoke([sys.executable, "-E", "-s", "-B", "demo.py", "walk", "1.3", reference], code, Path(folder) / "demo.log")
        for source in [reference, *args.walks]:
            exercise(code, source, pool)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        sys.exit(f"CHECK-5 incomplete: {exc}")
