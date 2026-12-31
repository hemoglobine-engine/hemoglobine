"""CHECK-5 and WORK-12. Exercise the unchanged body checker on isolated copies, and plant the faults for the gates of the engine.

  tools/compendium_faults.py --book BOOK WALK...           six faults in each walk and in the walk of the book
  tools/compendium_faults.py --motion motion.json          the four faults of CHECK-5 in copies of one export of a walk
  tools/compendium_faults.py --clip FILE.clip --out DIR    copies of a clip, each with one fault, and what the gate must say about it.
                                                           With --gates STUDIO the gate answers at once, without an editor
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from compendium import ROOT, check_motion, invoke, unpack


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


def four(source):
    """CHECK-5: swapped sides, all points 3 cm lower, one ankle moved by 10 % of the way, one lost frame of one leg."""
    code = ROOT / "docs/animation-compendium/code"
    missed = 0
    for fault in (None, swap, lower, displace, omit):
        motion = json.loads(source.read_bytes())
        expected = fault(motion) if fault else ()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "motion.json"
            path.write_text(json.dumps(motion, allow_nan=False))
            failures = {gate: text for status, gate, text in check_motion(code, path, False) if status == "FAIL"}
        if fault is None:
            if failures:
                raise ValueError(f"{source}: existing failures {list(failures)}, need a passing control")
            continue
        wanted = expected if isinstance(expected, tuple) else (expected,)
        hit = next((gate for gate in wanted if gate in failures), None)
        # Any FAIL shows that the file cannot pass with this fault. The gate that the rule means is named beside it.
        missed += not failures
        print(f"{'CAUGHT' if failures else 'MISSED'} {fault.__name__}: {hit or next(iter(failures), 'no gate')} {failures.get(hit) or next(iter(failures.values()), '')}, wanted {' or '.join(wanted)}", flush=True)
    return 1 if missed else 0


def judged(studio, paths):
    """What `run.sh gates` says about many files: the faults of each clip, as kind, what, with, the time from and to, and the whole line."""
    done = subprocess.run([studio, "gates", *(path.resolve() for path in paths)], cwd=ROOT / "samples/studio", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    found, own = {}, None
    for line in done.stdout.splitlines():
        head = re.match(r"(\S+): (\d+) faults, ", line)
        if head:
            own = found.setdefault(head[1], [])
        elif own is not None and line.startswith("  ") and line.count("|") >= 4:
            kind, what, other, when, *rest = (part.strip() for part in line.split("|"))
            start, end = map(float, re.match(r"(\S+) to (\S+) s", when).groups())
            own.append((kind, what, other, start, end, " | ".join([kind, what, other, when, *rest])))
    missing = [path.stem for path in paths if path.stem not in found]
    if missing:
        raise ValueError(f"{studio} gates judged no {', '.join(missing[:4])}: {done.stdout.strip()[-300:]}")
    return found


def plant_clip(source, skeleton, out, capsules, studio):
    """One copy of the clip for each gate of the engine and for each class of pairs. Nothing here says that a gate works: that is what the editor or the game answers about the copies."""
    from animation_editor import plant, shapes
    from animation_editor.rig import Clip, Skeleton
    rig = Skeleton(skeleton)
    shapes.load(rig, capsules or shapes.table_of(skeleton, ROOT / "out/plan-28/cache", studio or ROOT / "samples/studio/out/studio"))
    clean = Clip(source)
    if clean.width != len(rig.dofs):
        raise ValueError(f"{source} has {clean.width} joint angles and {skeleton} has {len(rig.dofs)}")
    out.mkdir(parents=True, exist_ok=True)
    cases = {case: (lambda clip, own=own: own(rig, clip)) for case, own in plant.PLANTS.items()}
    for pair in plant.pair_classes(rig):
        cases["cross_" + "_".join(pair)] = lambda clip, pair=pair: plant.crossing(rig, clip, pair)
    planted, weak = {}, 0
    control = plant.write(plant.copy_of(clean), out, "plan28_control")
    for case, fault in cases.items():
        copy = plant.copy_of(clean)
        kind, names, at, value = fault(copy)
        path = plant.write(copy, out, f"plan28_{case}")
        # GATE-14 lets the body parts of a clip without a source overlap by 0.01 of the height, so a shallower crossing cannot be a fault of it.
        shallow = kind == "crossing" and value <= 0.01 * rig.height
        weak += shallow
        if shallow:
            print(f"NOT PLANTED {case}: the deepest legal pose that the search finds is {value * 1000:.1f} mm, and a clip without a source may have {10 * rig.height:.1f}", flush=True)
            path.unlink()
            continue
        planted[path] = (case, kind, names, at)
        if not studio:
            print(f"{path} the gate must say {kind} {' '.join(names)} at {at:.3f} s, planted {value:.4g}", flush=True)
    if not studio:
        return 0
    found, missed = judged(studio, [control, *planted]), 0
    if found[control.stem]:
        raise ValueError(f"{source} is no clean control: {found[control.stem][0][-1]}")
    for path, (case, kind, names, at) in planted.items():
        timed = kind in ("limit", "knee", "crossing", "flip")
        hits = [own for own in found[path.stem] if own[0] == kind and (not timed or own[3] - 0.02 <= at <= own[4] + 0.02)
                and ({own[1], own[2]} == set(names) if kind == "crossing" else all(name in f"{own[1]} {own[2]} {own[-1].split(' | ')[4]}" for name in names))]
        missed += not hits
        said = hits[0][-1] if hits else "; ".join(own[-1] for own in found[path.stem][:3]) or "nothing"
        print(f"{'CAUGHT' if hits else 'MISSED'} {case}: wanted {kind} {' '.join(names)}, the gate says {said[:260]}", flush=True)
    print(f"{len(planted) - missed} of {len(planted)} planted faults are caught, {weak} pairs cannot be planted, the control is clean")
    return 1 if missed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--book", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--motion", type=Path, help="a motion.json of a forward walk")
    parser.add_argument("--clip", type=Path, help="a .clip that a gate finds clean. It is only read")
    parser.add_argument("--skeleton", type=Path, default=ROOT / "assets/skeletons/humanoid.json")
    parser.add_argument("--capsules", type=Path, help="the shapes of a body that only its own program can measure")
    parser.add_argument("--gates", type=Path, help="the built studio, such as samples/studio/out/studio. Its command `gates` then judges each copy")
    parser.add_argument("--out", type=Path, default=ROOT / "out/plan-28/planted")
    parser.add_argument("walks", nargs="*", type=Path, help="CHECK-2 forward walks from the live animator or studio")
    args = parser.parse_args()
    if args.motion:
        return four(args.motion)
    if args.clip:
        return plant_clip(args.clip, args.skeleton, args.out, args.capsules, args.gates and args.gates.resolve())
    if not args.book or not args.walks:
        parser.error("give --book with walks, --motion or --clip")
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        code = unpack(args.book, Path(folder))
        reference = Path(folder) / "reference.json"
        invoke([sys.executable, "-E", "-s", "-B", "demo.py", "walk", "1.3", reference], code, Path(folder) / "demo.log")
        for source in [reference, *args.walks]:
            exercise(code, source, pool)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        sys.exit(f"CHECK-5 incomplete: {exc}")
