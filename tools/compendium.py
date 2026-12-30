"""Run the supplied compendium checks offline on examples, stored clips or animator exports."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
import math
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ANIMATION = ROOT / "assets/animation"
STUDIO = ROOT / "samples/studio"
EDITION = "f791798bf952193826904cc35dcdbb6768be57262979a29b22f343f77d1a69f9"
# GATE-11 and GATE-41 need neighbours beyond the sampled velocity change.
# Midpoints alone miss a hitch at the penultimate stored key.
DENSE_STEPS = 4
BODY = {"pelvis", "spine", "chest", "head"} | {
    name + "_" + side for name in ("hip", "knee", "ankle", "heel", "ball", "toe", "shoulder", "elbow", "wrist")
    for side in "lr"
}
DIGITS = ("thumb", "index", "middle", "ring", "little")
EXAMPLES = {"walk": ["1.3"], "run": ["3.5"], "cup": [], "pull": [], "push": [], "wheel": [], "wheel2": [], "gun": []}


def unpack(archive, directory):
    if archive.is_dir():
        from compendium_book import stage_book
        root = stage_book(archive, directory)
    else:
        data = archive.read_bytes()
        if hashlib.sha256(data).hexdigest() != EDITION:
            raise ValueError(f"{archive} is not the recorded edition of the compendium")
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            book.extractall(directory)
        root = directory / "animation-compendium"
    if (root / "tables/human.json").read_bytes() != (ANIMATION / "compendium/human.json").read_bytes():
        raise ValueError("The engine's human table differs from the compendium")
    return root / "code"


def invoke(command, folder, log, *, leg_dump=None):
    result = subprocess.run(command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log.write_text(result.stdout)
    if result.returncode:
        if (leg_dump is not None and leg_dump.is_file() and "UPPER-3: posed legs cross" in result.stdout
                and re.search(r"legs cross on [1-9]\d*/\d+ frames", result.stdout)):
            return  # leg_report below records the failure alongside the original gates.
        raise ValueError(f"{log.name}: {result.stdout.strip()[-400:]}")


def check(code, path, hands):
    script = "check_hands.py" if hands else "check.py"
    result = subprocess.run([sys.executable, "-I", "-B", code / script, path],
                            cwd=code, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    path.with_suffix(".log").write_text(result.stdout)
    rows = [line.split(maxsplit=2) for line in result.stdout.splitlines()
            if line.startswith(("PASS ", "WARN ", "FAIL "))]
    if result.returncode not in (0, 1) or not rows or result.returncode != int(any(r[0] == "FAIL" for r in rows)):
        raise ValueError(f"{script}: {result.stdout.strip()[-400:]}")
    return rows


def coverage(motion, hands):
    frames = motion["frames"]
    if not math.isfinite(motion["fps"]) or motion["fps"] < 60:
        raise ValueError("WORK-5 needs at least 60 frames per second")
    if hands:
        if not frames or not any(side in frames[0] for side in ("l", "r")):
            raise ValueError("CHECK-7 missing hand joints")
        sides = {"l", "r"}.intersection(frames[0])
        for i, frame in enumerate(frames):
            if sides != {"l", "r"}.intersection(frame):
                raise ValueError(f"CHECK-7 hand coverage changed at frame {i}")
            for side in sides:
                hand = frame[side]
                if any(len(hand[digit]) != 4 for digit in DIGITS):
                    raise ValueError(f"CHECK-7 incomplete {side} digit at frame {i}")
                points = [hand[joint] for joint in ("shoulder", "elbow", "wrist")]
                points.extend(point for digit in DIGITS for point in hand[digit])
                if any(len(point) != 3 for point in points):
                    raise ValueError(f"CHECK-7 incomplete {side} point at frame {i}")
        for hold in motion.get("holds", []):
            first, last = hold["from"], hold["to"]
            if not 0 <= first <= last < len(frames):
                raise ValueError(f"CHECK-7 invalid interval {first}..{last}")
            for i in range(first, last + 1):
                f = frames[i]
                if hold["hand"] not in f or hold["thing"] not in f["marks"] or hold["thing"] not in f["things"]:
                    raise ValueError(f"CHECK-7 missing hand, shape or grip mark at frame {i}")
    else:
        if not all(motion.get("radii", {}).get(k, 0) > 0 for k in ("trunk", "forearm", "shank")):
            raise ValueError("CHECK-2 missing radii for GATE-14")
        axes = motion["axes"]
        basis = [axes[k] for k in ("left", "up", "forward")]
        if not frames or any(BODY.difference(frame) for frame in [motion["rest"], *frames]):
            raise ValueError("CHECK-2 requires the rest pose and all 22 markers")
        for point in (p for frame in [motion["rest"], *frames] for p in frame.values()):
            if len(point) != 3:
                raise ValueError("CHECK-2 incomplete body point")
            local = [sum(x * y for x, y in zip(point, axis)) / axes["units_per_metre"] for axis in basis]
            for i in range(3):
                back = axes["units_per_metre"] * sum(x * axis[i] for x, axis in zip(local, basis))
                if not abs(back - point[i]) < 0.0001:
                    raise ValueError("AXES-5 joint did not round trip")


def clip_info(path):
    with path.open("rb") as clip:
        if clip.read(4) != b"CLP1":
            raise ValueError(f"Invalid clip {path}")
        return json.loads(clip.read(int.from_bytes(clip.read(4), "little")))


def stance_knee(code, path):
    # RUN-10 is an observation, with no extra acceptance threshold. Use the
    # book's own contact intervals and angle function on the unmodified dump.
    program = """
import json, sys
sys.path.insert(0, sys.argv[1])
from check import contacts
from measure import knee_flexion_deg, to_book

data = json.load(open(sys.argv[2]))
ground, axes = data.get("ground", 0.0), data["axes"]
def point(i, key):
    return to_book(data["frames"][i][key], axes["left"], axes["up"], axes["forward"], axes["units_per_metre"])
def height(i, key):
    return point(i, key)[1] - (ground[i][key] if isinstance(ground, list) else ground)

peak = []
for side in ("l", "r"):
    sole = [name + "_" + side for name in ("heel", "ball", "toe")]
    intervals = contacts([min(height(i, j) for j in sole) for i in range(len(data["frames"]))])
    for first, last in intervals:
        for i in range(first, last + 1):
            flex = knee_flexion_deg(*(point(i, name + "_" + side) for name in ("hip", "knee", "ankle")))
            peak.append((flex, i, side))
angle, i, side = max(peak)
print(f"Maximum stance knee flexion {angle:.3f} deg at frame {i} {side}")
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", program, code, path],
                            cwd=code, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise ValueError(f"RUN-10: {result.stdout[-250:]}")
    return result.stdout.strip()


def leg_report(log, motion):
    # The six corners can be driven by the same thigh in the shared pelvis.
    # This is a skin fold, distinct from a collision between the two legs.
    text = log.read_text()
    for gate, key in (("UPPER-3", "legs cross"), ("RIG-8", "same-side folds")):
        match = re.search(rf"{key} on (\d+)/(\d+) frames", text)
        if not match or int(match[2]) != len(motion["frames"]):
            raise ValueError(f"{gate} missing leg triangle coverage")
        yield ["FAIL" if int(match[1]) else "PASS", gate, match[0]]


def skin_report(motion):
    skin = motion["skin_crossings"]
    frames = skin["frames"]
    if skin["triangles"] <= 0 or len(frames) != len(motion["frames"]):
        raise ValueError("RIG-8 needs the skinned triangles for every pose")
    if any(not 0 <= f["disjoint_digit_weights"] <= f["distinct_digits"] <= f["all"] for f in frames):
        raise ValueError("RIG-8 invalid triangle counts")
    if sum(f["distinct_digits"] > 0 for f in frames) != skin["distinct_frames"]:
        raise ValueError("RIG-8 inconsistent per-frame and summary counts")
    for key in ("all", "distinct_digits", "disjoint_digit_weights"):
        peak, i = max((f[key], i) for i, f in enumerate(frames))
        affected = sum(f[key] > 0 for f in frames)
        yield ["MEASURE", "RIG-8", f"{key} crossings in {affected}/{len(frames)} frames, peak {peak} at {i}"]


def chord_report(motion):
    """Retain capsule failures. Check what lies along each rest and posed contact line."""
    samples = motion["skin_chords"]
    if len(samples) != len(motion["frames"]):
        raise ValueError("HAND-2 incomplete skin line measurements")
    counts = Counter()
    peak = motion["mesh_overlaps"]["fingers"]
    found = False
    for frame, rays in enumerate(samples):
        for ray in rays:
            depth = ray["depth"]
            if not math.isfinite(depth) or depth < .002 or depth > peak["depth"] + 1e-6:
                raise ValueError("HAND-2 inconsistent capsule depth")
            if frame == peak["frame"] and (ray["first"], ray["second"]) == (peak["bone"], peak["other"]):
                found |= abs(depth - peak["depth"]) < 1e-6
            web = ray["first"][-2:] == ray["second"][-2:]
            for chord in (ray["rest"], ray["posed"]):
                if not math.isfinite(chord["length"]) or not math.isfinite(chord["gap"]):
                    raise ValueError("HAND-2 nonfinite line measurement")
                web = web and chord["length"] > 0 and chord["before"] % 2 == chord["after"] % 2 == 1 and chord["inside"] == 0
            gap = ray["posed"]["gap"] > 0
            if web != ray["continuous_web"] or gap != ray["separated"] or web and gap:
                raise ValueError("HAND-2 invalid classification")
            counts["web" if web else "separate" if gap else "unresolved"] += 1
    if found != peak["failed"]:
        raise ValueError("HAND-2 skin lines do not account for the deepest capsule pair")
    yield ["MEASURE", "HAND-2", f'{len(samples)} poses, {counts["web"]} web, {counts["separate"]} separated, {counts["unresolved"]} unresolved']


def check_scene(info, motion):
    # Each scheduled touch needs a measured shape and mark for the correct
    # hand over the contact interval. A camera or an unrelated hold cannot prove it.
    if info["held"] and not motion.get("holds"):
        yield ["ERROR", "CHECK-7", "Held props without measured grip intervals"]
    for touch in info.get("touches", []):
        side = ("l", "r")[touch["hand"]]
        point = touch["point"]
        ranges = [(h["from"], h["to"]) for h in motion.get("holds", [])
                  if h["hand"] == side and h["thing"] == point]
        duration = info["step"] * (info["count"] - 1)
        period = round(duration * motion["fps"])
        required = [i for i in range(len(motion["frames"]))
                    if touch["from"] <= (i % period if info["loops"] else i) / motion["fps"] <= touch["to"]]
        missing = [i for i in required if not any(a <= i <= b for a, b in ranges)]
        if not required or missing:
            yield ["ERROR", "CHECK-7", f"Unverified scene contact {side} {point} at {touch['from']}..{touch['to']} s"]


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


def without_switches(motion):
    """Take the declared jumps out of a copy. Each joint goes on from its last place at its last speed.

    TIME-4 judges the rest: another joint, or another frame of the same joint, keeps its jump. Places
    count from the pelvis, as in GATE-11 of check.py, and the pelvis itself counts from the world.
    """
    frames = motion["frames"]
    sizes = []
    places = {}
    for joint in BODY:
        base = [(0, 0, 0) if joint == "pelvis" else f["pelvis"] for f in frames]
        places[joint] = [[a - b for a, b in zip(f[joint], o)] for f, o in zip(frames, base)]
    for switch in motion["switches"]:
        at, joints = switch["frame"], switch["joints"]
        if type(at) is not int or not 0 < at < len(frames) or not joints or not BODY.issuperset(joints):
            raise ValueError(f"A switch needs a frame inside the motion and joints of CHECK-2: {switch}")
        for joint in joints:
            track = places[joint]
            speed = [a - b for a, b in zip(track[at - 1], track[at - 2])] if at > 1 else [0, 0, 0]
            jump = [a - b - v for a, b, v in zip(track[at], track[at - 1], speed)]
            for place in track[at:]:
                place[:] = [a - b for a, b in zip(place, jump)]
            sizes.append((at, joint, math.hypot(*jump) / motion["axes"]["units_per_metre"]))
    joined = [{joint: [a + b for a, b in zip(places[joint][i], (0, 0, 0) if joint == "pelvis" else places["pelvis"][i])]
               for joint in BODY} for i in range(len(frames))]
    return dict(motion, frames=joined), sizes


def check_switches(code, path, motion, rows):
    prepared, sizes = without_switches(motion)
    copy = path.with_name(f"{path.stem}.switches.json")
    copy.write_text(json.dumps(prepared, allow_nan=False))
    jumps = ("GATE-10", "GATE-11")
    kept = [row for row in rows if row[1] not in jumps]
    kept.extend([status, gate, f"{text} (outside the declared switches)"] for status, gate, text in check(code, copy, False) if gate in jumps)
    kept.extend(["MEASURE", "TIME-4", f"declared switch of {joint} at frame {at}, {size * 1000:.1f} mm"] for at, joint, size in sizes)
    return kept


def check_motion(code, path, hands, motion=None):
    if motion is None:
        motion = json.loads(path.read_text())
    coverage(motion, hands)
    points_only = (hands and motion.get("holds") == [] and "view" not in motion
                   and any("trunk" in f for f in motion["frames"])
                   and all(f.get("things") == {} for f in motion["frames"]))
    if points_only:
        with tempfile.TemporaryDirectory() as folder:
            prepared = Path(folder) / path.name
            palm_check_input(path, prepared)
            rows = check(code, prepared, hands)
        rows.append(["MEASURE", "GATE-42", "No solid pairs. Checked joint and palm data without optional trunk."])
    else:
        rows = check(code, path, hands)
    if motion.get("switches"):
        if hands:
            raise ValueError("Only a body motion can declare switches")
        rows = check_switches(code, path, motion, rows)
    if not hands and motion["kind"] == "run":
        rows.append(["MEASURE", "RUN-10", stance_knee(code, path)])
    if not hands and not any(gate == "GATE-14" for _, gate, _ in rows):
        raise ValueError("GATE-14 was not exercised")
    if hands:
        if "skin_crossings" in motion:
            rows.extend(skin_report(motion))
        if "skin_chords" in motion:
            rows.extend(chord_report(motion))
        for pair, hit in motion.get("mesh_overlaps", {}).items():
            depth = hit["depth"] * 1000
            if not math.isfinite(depth) or not 0 <= hit["frame"] < len(motion["frames"]):
                raise ValueError(f"HAND-5 invalid {pair} measurement")
            rows.append(["FAIL" if hit["failed"] else "PASS", "HAND-5",
                         f"{pair} {depth:.3f} mm at frame {hit['frame']} {hit['bone']} {hit['other']}"])
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(source, args, code, out, label, target, native):
    name = source.stem
    rows = []
    rate = {"motion": name, "pass": label, "requested_fps": target}
    try:
        if args.examples:
            hands = not EXAMPLES[name]
            demo = "demo_hands.py" if hands else "demo.py"
            file = out / f"{name}.json"
            invoke([sys.executable, "-E", "-s", "-B", demo, name, *EXAMPLES[name], file], code, out / f"{name}.demo.log")
            rows.extend(check_motion(code, file, hands))
        elif source.suffix == ".json":
            file = out / source.name
            file.write_bytes(source.read_bytes())
            hands = "finger_radius" in json.loads(file.read_text())
            if args.hands and not hands:
                raise ValueError("Expected a CHECK-7 hand export")
            rows.extend(check_motion(code, file, hands))
        else:
            rate["clip_sha256"] = digest(source)
            if native and rate["clip_sha256"] != native["clip_sha256"]:
                raise ValueError("Stored clip changed since native playback")
            if label == "dense":
                if "actual_fps" not in native:
                    raise ValueError("Dense playback requires the measured native clock")
                target = rate["requested_fps"] = DENSE_STEPS * native["actual_fps"]
            info = clip_info(source)
            if info["name"] != name or info["skeleton"] != "humanoid":
                raise ValueError(f"Expected humanoid/{name}, got {info['skeleton']}/{info['name']}")
            for kind in ("body", "hands"):
                path = out / f"{name}.{kind}.json"
                command = [*args.prefix, args.studio, "motion", source, path]
                if label != "native":
                    # Studio rounds up to whole subdivisions. Allow the two f32
                    # roundings of step and duration at an exact multiple (e.g.
                    # 119.99999 Hz x 2). Verify the exported clock and spans below.
                    command.extend(["--fps", str(target * (1 - 2**-22))])
                if kind == "hands":
                    command.append("--hands")
                    if args.skin:
                        command.append("--skin")
                elif args.legs:
                    command.append("--legs")
                log = out / f"{name}.{kind}.studio.log"
                invoke(command, STUDIO, log, leg_dump=path if kind == "body" and args.legs else None)
                data = path.read_bytes()
                rate[kind + "_sha256"] = hashlib.sha256(data).hexdigest()
                motion = json.loads(data)
                del data
                rate[kind + "_samples"] = len(motion["frames"])
                if kind == "body":
                    rate["actual_fps"] = motion["fps"]
                rows.extend(check_motion(code, path, kind == "hands", motion))
                if kind == "body" and args.legs:
                    rows.extend(leg_report(log, motion))
                if kind == "hands":
                    hands_fps = motion["fps"]
                    if args.skin and "skin_crossings" not in motion:
                        raise ValueError("RIG-8 requested but no hand triangles were exported")
                    rows.extend(check_scene(info, motion))
                del motion
            if digest(source) != rate["clip_sha256"]:
                raise ValueError("Stored clip changed during playback")
            if rate["actual_fps"] != hands_fps or rate["body_samples"] != rate["hands_samples"]:
                raise ValueError("Body and hands have different playback clocks")
            actual = rate["actual_fps"]
            if actual < target and not math.isclose(actual, target, rel_tol=2**-22):
                raise ValueError(f"Requested {target} Hz, measured only {actual} Hz")
            if label == "dense":
                endpoint = 0 if info["loops"] else 1
                if rate["body_samples"] - endpoint != DENSE_STEPS * (native["body_samples"] - endpoint):
                    raise ValueError("Dense playback must include every quarter of each native interval")
    except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as exc:
        rows.append(["ERROR", "export", str(exc).replace("\n", " ")])
    return name, rows, rate


def write_gates(out, reports):
    with (out / "gates.tsv").open("w", newline="") as table:
        writer = csv.writer(table, delimiter="\t")
        writer.writerow(["motion", "result", "gate", "measurement"])
        for name, rows in reports.items():
            for row in rows:
                writer.writerow([name, *row])
                if row[0] != "PASS":
                    print(name, *row)
    for prefix in ("body", "hands"):
        gates = Counter(g for rows in reports.values() for g in
                        {gate for status, gate, _ in rows if status == "FAIL"}
                        if (g.startswith("HAND-") or (g.startswith("GATE-") and int(g.split("-")[1]) >= 31)) == (prefix == "hands"))
        if gates:
            print(prefix, dict(sorted(gates.items())))
    counts = Counter(status for rows in reports.values() for status in {r[0] for r in rows})
    print(f"{len(reports)} motions, {counts['FAIL']} with failures, {counts['WARN']} with warnings, {counts['ERROR']} incomplete")
    return 2 if counts["ERROR"] else int(bool(counts["FAIL"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, default=ROOT / "docs/animation-compendium",
                        help="Checked-in Compendium directory or unmodified animation-compendium.zip")
    parser.add_argument("--production", action="store_true",
                        help="Require native playback and every quarter interval (automatic for a full library scan)")
    parser.add_argument("--fps", type=int, action="append", default=[],
                        help="Add a playback rate (at least 60, repeatable). Studio rounds up to whole subdivisions.")
    parser.add_argument("--out", type=Path, default=ROOT / "out/measurements")
    parser.add_argument("--studio", type=Path, default=STUDIO / "out/studio", help="Built studio executable")
    parser.add_argument("--runner", type=Path, help="Run the studio through a local command scheduler")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--examples", action="store_true", help="Run the book's eight examples")
    parser.add_argument("--skin", action="store_true", help="Measure hand triangle crossings in every clip frame")
    parser.add_argument("--legs", action="store_true", help="Check posed leg triangles in every clip frame")
    parser.add_argument("--hands", action="store_true", help="Require CHECK-7 format for standalone JSON inputs")
    parser.add_argument("clips", nargs="*", help="Human clip names, .clip files or .json exports. Default: all stored human clips")
    args = parser.parse_args()
    if args.jobs < 1 or (args.examples and (args.clips or args.hands)):
        parser.error("Use at least one job and run examples separately")
    args.studio = args.studio.resolve()
    args.prefix = [args.runner.resolve()] if args.runner else []
    built = ANIMATION / "built"
    if args.examples:
        files = [Path(name) for name in EXAMPLES]
    elif args.clips:
        files = [Path(c).resolve() if c.endswith((".clip", ".json")) else built / f"{c}.clip" for c in args.clips]
    else:
        args.production = True
        files = sorted(built.glob("*.clip"))
    if not files or len({f.stem for f in files}) != len(files) or any(f.name in (".json", ".clip") for f in files):
        parser.error("Expected at least one motion with a unique name per file")
    if any(fps < 60 for fps in args.fps):
        parser.error("--fps must be at least 60")
    if (args.production or args.fps) and any(f.suffix != ".clip" for f in files):
        parser.error("--production and --fps require stored .clip inputs")
    if (args.legs or args.skin) and any(f.suffix != ".clip" for f in files):
        parser.error("Mesh measurements require .clip inputs")
    outputs = [key for f in files for key in ([f.stem + ".body", f.stem + ".hands"] if f.suffix == ".clip" else [f.stem])]
    if len(set(outputs)) < len(outputs):
        parser.error("Clip and JSON export names would collide")
    args.out.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=args.out.resolve(), prefix="batch-"))
    print(out, flush=True)
    with tempfile.TemporaryDirectory() as directory:
        code = unpack(args.book, Path(directory))
        if any(f.suffix == ".clip" for f in files):
            # Keep one exporter version for the whole batch, even across a rebuild.
            args.studio = Path(shutil.copy2(args.studio, Path(directory) / "studio"))
            (out / "studio.sha256").write_text(hashlib.sha256(args.studio.read_bytes()).hexdigest() + "\n")
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            passes = [("native", 60)]
            if args.production:
                passes.append(("dense", None))
            passes.extend((f"fps-{fps}", fps) for fps in dict.fromkeys(args.fps))
            status, native, rates = 0, {}, []
            for label, target in passes:
                folder = out if label == "native" else out / label
                if len(passes) > 1:
                    print(f"Playback {label}", flush=True)
                folder.mkdir(exist_ok=True)
                batch = list(pool.map(lambda f: measure(f, args, code, folder, label, target, native.get(f.stem)), files))
                status = max(status, write_gates(folder, {name: rows for name, rows, _ in batch}))
                gates = digest(folder / "gates.tsv")
                for source, (name, _, rate) in zip(files, batch):
                    if source.suffix == ".clip":
                        rate["gates_sha256"] = gates
                        rates.append(rate)
                        if label == "native":
                            native[name] = rate
    if rates:
        with (out / "rates.tsv").open("w", newline="") as table:
            fields = ("motion pass requested_fps actual_fps body_samples hands_samples "
                      "clip_sha256 body_sha256 hands_sha256 gates_sha256")
            writer = csv.DictWriter(table, fieldnames=fields.split(), delimiter="\t")
            writer.writeheader()
            writer.writerows(rates)
    return status


if __name__ == "__main__":
    sys.exit(main())
