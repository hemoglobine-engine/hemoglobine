#!/usr/bin/env python3
"""Compare Crates and Driving physics across worker counts and a restore. The capture command starts both samples without a window. Only a person runs it."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
from itertools import combinations, zip_longest
import json
import os
from pathlib import Path
import re
from statistics import median
from threading import Lock


TIMEOUT_SECONDS = 120  # tools/checkpoint.sh:45-46
PAIRS = 4  # docs/mac-engine/checklist.md:35
WARMUP_STEPS = 24  # samples/crates/yard.blood:70
SAMPLE_STEPS = 120  # samples/crates/yard.blood:71
ROLLERS = 576  # samples/crates/yard.blood:10-21, 2 sides x 2 lanes x 24 rows x 6
# docs/mac-engine/capture.md:64 and rigid_bodies/solver.blood:222 (first width above one).
MODES = (("one", "1"), ("two", "2"), ("pool", None))
VARIANTS = ("plain", "restore", "text")  # docs/mac-engine/capture.md:62-65 and StepTrace.begin
# no source: scripted movement, pointer and blast timings from plan 12 S3
BLAST = "wait 1; keys D {seconds}; move 400 250; key E; wait 0.2; key E; wait 0.2; key E; wait 2"
# no source: scripted approach, boarding and throttle timings from plan 12 S3
DRIVE = "wait 1; keys D 0.4; key E; wait 3; keys W 5"
STILL = "wait 4"  # docs/mac-engine/capture.md:60
LONG_STEPS = 10_000  # samples/crates/main.blood, LONG_RUN_STEPS
LONG_PICTURE = "320x200@1"
# The blasts of BLAST at the middle of LONG_PICTURE. 200 steps more than the checksum needs, because the script counts its seconds in f32.
LONG_SCRIPT = "wait 1; keys D 1; move 160 100; key E; wait 0.2; key E; wait 0.2; key E; wait 168"
LONG_RUNS = (("long-first", []), ("long-second", []), ("long-far", ["--far-body"]))
LONG_TIMEOUT_SECONDS = 1200  # no source


@dataclass(frozen=True)
class Scenario:
    name: str
    script: str
    first: int
    count: int
    restore_before: int

    @property
    def program(self):
        return self.name.split("-")[0]

    @property
    def yard(self):
        return "-yard-" in self.name

    def settings(self, variant):
        window = dict(first=self.first, count=self.count)
        if variant != "plain":
            window["restore_before"] = self.restore_before
        if variant == "text":
            window["through_text"] = True
        return json.dumps(window, separators=(",", ":"))


SCENARIOS = (
    # docs/mac-engine/capture.md:60-65
    Scenario("crates-default-still", STILL, 59, 4, 61),
    Scenario("crates-yard-still", STILL, 59, 4, 61),
    Scenario("driving-rigid-still", STILL, 59, 4, 61),
    # no source: blast durations and trace windows from plan 12 S3
    Scenario("crates-default-blast", BLAST.format(seconds=1), 110, 60, 155),
    Scenario("crates-yard-blast", BLAST.format(seconds=2), 170, 60, 215),
    # no source: drive window from plan 12 S3
    Scenario("driving-rigid-drive", DRIVE, 360, 60, 390),
)


def run_capture(folder, jobs=1):
    import subprocess

    if not folder.is_dir():
        print(f"No capture folder at {folder}")
        return 2
    folder = folder.resolve()
    for program in ("crates", "driving"):
        if not (folder / program).is_file():
            print(f"Missing program: {folder / program}")
            return 2
    if any(path.is_file() for path in folder.glob("*.log")):
        print(f"Capture folder already contains logs: {folder}")
        return 2

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"]):
        commit += " with local changes"
    machine = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    clean = {k: v for k, v in os.environ.items()
             if k != "BLOOD_THREADS" and not k.startswith("HEMOGLOBINE_")}
    # One timing pair per trial and one run per scenario, mode and variant (plan 12 S3).
    total = 2 * PAIRS + len(SCENARIOS) * len(MODES) * len(VARIANTS) + len(LONG_RUNS)
    number = 0
    lock = Lock()

    def run(name, program, args, threads, timeout=TIMEOUT_SECONDS, **extra):
        nonlocal number
        env = dict(clean, **extra)
        if threads is not None:
            env["BLOOD_THREADS"] = threads
        with (folder / (name + ".log")).open("xb") as err, (folder / (name + ".out")).open("wb") as out:
            try:
                status = subprocess.run([folder / program, *args], cwd=Path("samples") / program,
                                        env=env, stdout=out, stderr=err, timeout=timeout).returncode
            except subprocess.TimeoutExpired:
                status = "timeout"
        with lock:
            print(f"run {name}.log status={status}", file=log, flush=True)
            number += 1
            print(f"{number}/{total} {name}.log", flush=True)

    with (folder / "capture.txt").open("w") as log:
        print(f"commit={commit}\nmachine={machine}", file=log)
        for program in ("crates", "driving"):
            digest = hashlib.sha256((folder / program).read_bytes()).hexdigest()
            print(f"{program}_sha256={digest}", file=log)
        log.flush()
        for trial in range(PAIRS):
            for mode in timing_order(trial):
                run(f"phases-{trial}-{mode}", "crates", ["--yard", "--script", STILL],
                    dict(MODES)[mode], HEMOGLOBINE_SOLVER_PHASES="1")
        # Nothing below measures time, so these runs can share the machine.
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            waiting = []
            for name, args in LONG_RUNS:
                waiting.append(pool.submit(run, name, "crates", [*args, "--script", LONG_SCRIPT], None,
                                           LONG_TIMEOUT_SECONDS, HEMOGLOBINE_PICTURE=LONG_PICTURE))
            for scene in SCENARIOS:
                args = ["--yard"] if scene.yard else []
                args.extend(["--script", scene.script])
                extra = {"HEMOGLOBINE_RIGID_VAN": "1"} if scene.program == "driving" else {}
                for mode, threads in MODES:
                    for variant in VARIANTS:
                        waiting.append(pool.submit(run, f"{scene.name}-{mode}-{variant}", scene.program, args, threads,
                                                   HEMOGLOBINE_PHYSICS_TRACE=scene.settings(variant), **extra))
            for job in waiting:
                job.result()
        print("capture complete", file=log)
    print("capture complete")
    return 0


def timing_order(trial):
    # Reverse alternate pairs as in tools/profile_workers.py:57.
    return ("pool", "one") if trial % 2 else ("one", "pool")


# samples/crates/yard.blood:85-97, including the units of the phase report
PHASES = ("prepare_ns", "pairs_ns", "contacts_ns", "grouping_ns", "solve_ns",
          "scatter_ns", "writeback_ns", "finish_ns", "total_ns")
SERIAL = ("prepare_ns", "pairs_ns", "contacts_ns", "grouping_ns", "writeback_ns", "finish_ns")
LOAD = ("awake", "contacts", "joints", "pairs")
TASKS = ("width", "contact_chunks", "joint_chunks", "active_threads")
SUMMARY = re.compile(rf"Crates phases samples={SAMPLE_STEPS} warmup={WARMUP_STEPS} "
                     r"median_us=(\S+) p95_us=(\S+)")


def read_phases(path, errors):
    steps, summaries = [], []
    if not path.is_file():
        errors.append(f"{path.name} missing")
        return steps, None
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("Crates phases step="):
            try:
                row = dict(pair.split("=") for pair in line.split()[2:])
                steps.append({key: int(value) for key, value in row.items()})
            except ValueError:
                errors.append(f"{path.name} invalid step")
        elif line.startswith("Crates phases samples="):
            summaries.append(SUMMARY.fullmatch(line))
    first = WARMUP_STEPS + 1
    if [r.get("step") for r in steps] != list(range(first, first + SAMPLE_STEPS)):
        errors.append(f"{path.name} incorrect step count or order")
    if any(not row.keys() >= set(PHASES + LOAD + TASKS) for row in steps):
        errors.append(f"{path.name} missing phase fields")
    if len(summaries) == 1 and summaries[0]:
        try:
            times = tuple(map(float, summaries[0].groups()))
            if all(0 <= value < float("inf") for value in times):
                return steps, times
        except ValueError:
            pass
    errors.append(f"{path.name} missing or invalid summary")
    return steps, None


def timings(folder, lines):
    lines.extend(["", "On a busy Mac the speed verdict is under load, not an acceptance.",
                  "", "| trial | mode | median_us | p95_us |", "|---:|---|---:|---:|"])
    samples = {"one": [], "pool": []}
    runs = {"one": [], "pool": []}
    errors = []
    for trial in range(PAIRS):
        pair = {}
        for mode in timing_order(trial):
            rows, times = read_phases(folder / f"phases-{trial}-{mode}.log", errors)
            pair[mode] = rows
            samples[mode].extend(rows)
            if times:
                runs[mode].append(times[0])
            middle, high = times or ("n/a", "n/a")
            lines.append(f"| {trial} | {mode} | {middle} | {high} |")
        # T1..T4 of plan 12 S3, report step 5.
        if any(r.get("width") != 1 or any(r.get(k) != 0 for k in TASKS[1:]) for r in pair["one"]):
            errors.append(f"T1 trial {trial}: expected serial dispatch")
        pool = pair["pool"]
        if any(r.get("width", 0) <= 1 for r in pool):
            errors.append(f"T2 trial {trial}: expected pool width above one")
        if pool and (not any(r.get("contact_chunks", 0) + r.get("joint_chunks", 0) > 0 for r in pool)
                     or max(r.get("active_threads", 0) for r in pool) < 2):
            errors.append(f"T3 trial {trial}: insufficient dispatch or active threads")
        if len(pair["one"]) != len(pool) or any(
                a.get(k) != b.get(k) for a, b in zip(pair["one"], pool) for k in LOAD):
            errors.append(f"T4 trial {trial}: awake, contacts, joints or pairs differ")

    lines.extend(["", "| Phase (µs) | one | pool |", "|---|---:|---:|"])
    phases = {}
    for key in PHASES:
        for mode, rows in samples.items():
            values = [row[key] for row in rows if key in row]
            phases[mode, key] = median(values) / 1000 if values else float("nan")
        lines.append(f"| {key} | {phases['one', key]:.1f} | {phases['pool', key]:.1f} |")
    lines.extend(errors)
    # Compare medians of per-run medians, as in tools/profile_workers.py:67.
    one, pool = (median(runs[m]) / 1000 if len(runs[m]) == PAIRS else float("nan")
                 for m in ("one", "pool"))
    ratio = one / pool if pool else float("inf")
    values = f"one={one:.4f} ms pool={pool:.4f} ms ratio={ratio:.2f}"
    if not errors and pool < one:
        return f"D2 speed: PASS {values}"
    if not any(samples.values()):
        reason = "SPEED-FAIL-NO-RUN"
    elif any(e.startswith(("T2 ", "T3 ")) for e in errors):
        reason = "SPEED-FAIL-NO-DISPATCH"
    else:
        slow = max(SERIAL, key=lambda key: phases["pool", key])
        if all(phases["pool", "contacts_ns"] > phases["pool", k] for k in SERIAL if k != "contacts_ns"):
            reason = "SPEED-FAIL-CONTACTS"
        else:
            reason = f"SPEED-FAIL-OTHER {slow}"
    return f"D2 speed: FAIL {values} {reason}"


# Final dispatch line from samples/crates/yard.blood:65.
YARD = re.compile(r"pool width (\d+), offered contact batches (\d+) chunks (\d+), "
                  r"joint batches (\d+) chunks (\d+)")


class Trace:
    def __init__(self, folder, scene, mode, variant, baseline=False):
        self.baseline = baseline
        self.scene = scene
        self.mode = mode
        self.path = folder / f"{scene.name}-{mode}-{variant}.log"
        self.width = None
        self.yard = None
        self.errors = []

    def rows(self):
        headers = []
        count = 0
        if not self.path.is_file():
            self.errors.append("missing log")
            return
        with self.path.open("rb") as log:
            for line in log:
                if line.startswith(b"physics_config "):
                    headers.append(line.decode(errors="replace"))
                elif line.startswith(b"Crates yard step "):
                    self.yard = YARD.search(line.decode(errors="replace"))
                elif line.startswith(b"physics "):
                    expected = self.scene.first + count
                    count += 1
                    try:
                        row = json.loads(line[len(b"physics "):])
                        if type(row["rigid"]["step"]) is not int or row["rigid"]["step"] != expected:
                            self.errors.append(f"expected rigid.step={expected}")
                    except (KeyError, ValueError, TypeError):
                        self.errors.append(f"invalid row at step {expected}")
                        row = {}
                    yield line, row
        if count != self.scene.count:
            self.errors.append(f"{count} rows, expected {self.scene.count}")
        if self.baseline:
            return
        if len(headers) != 1:
            self.errors.append(f"{len(headers)} physics_config headers")
            return
        header = headers[0]
        match = re.search(r"\bpool=(\d+)\b", header)
        self.width = int(match[1]) if match else None
        expected = dict(MODES)[self.mode]
        valid = str(self.width) == expected if expected else self.width and self.width > 1
        if not valid:
            self.errors.append(f"unexpected pool={self.width}")
        config = ("driving rigid=true" if self.scene.program == "driving" else
                  f"crates yard={str(self.scene.yard).lower()}")
        if config not in header:
            self.errors.append(f"expected {config}")

    def dispatched(self):
        if not self.yard:
            return False
        width, _, contacts, _, joints = map(int, self.yard.groups())
        if self.mode == "one":
            return width == 1 and contacts == joints == 0
        return width > 1 and contacts + joints > 0


def difference(a, b, path="", baseline=False):
    """Visit baseline keys first. Only a baseline comparison allows extra keys."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key, value in a.items():
            child = f"{path}.{key}" if path else key
            if key not in b:
                return child, value, "<missing>"
            diff = difference(value, b[key], child, baseline)
            if diff:
                return diff
        if not baseline:
            for key in b:
                if key not in a:
                    return f"{path}.{key}" if path else key, "<missing>", b[key]
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return path + ".length", len(a), len(b)
        for i, (left, right) in enumerate(zip(a, b)):
            diff = difference(left, right, f"{path}[{i}]", baseline)
            if diff:
                return diff
    elif a != b or isinstance(a, bool) != isinstance(b, bool):
        return path, a, b
    return None


def compare(left, right, baseline):
    if left is None or right is None:
        if left != right:
            def step(item):
                if item is None:
                    return "<missing>"
                return item[1].get("rigid", {}).get("step", "<invalid>")
            return "rigid.step", step(left), step(right)
        return None
    if left[0] == right[0]:
        return None
    diff = difference(left[1], right[1], baseline=baseline)
    if diff or baseline:
        return diff
    # Equal decoded values can still differ in spelling (including signed zero).
    try:
        a, b = (json.loads(raw[len(b"physics "):], parse_int=str, parse_float=str)
                for raw in (left[0], right[0]))
        diff = difference(a, b)
        if diff:
            return diff
    except ValueError:
        pass
    index = next(i for i, (a, b) in enumerate(zip_longest(left[0], right[0])) if a != b)
    a, b = (item[0][index:index + 1].decode(errors="replace") for item in (left, right))
    return f"$[byte {index}]", a, b


def coverage(scene, rows, traces, checks, observations):
    # Plan 12 S3 C1..C6 and O1..O4 use only the uninterrupted one-worker
    # rows, except for the three final yard dispatch lines.
    def check(name, condition):
        checks.append((name, scene.name, bool(condition)))

    complete = len(rows) == scene.count
    if scene.program == "crates":
        joints = rows[0].get("rigid", {}).get("state", {}).get("joints", []) if rows else []
        check("C1", complete and isinstance(joints, list) and len(joints) >= (ROLLERS if scene.yard else 1))
        if scene.name.endswith("-blast"):
            counts = [len({json.dumps(c["body"]) for c in row.get("wall", {}).get("cells", []) if "body" in c})
                      for row in rows]
            check("C2", complete and counts[0] == 1 and counts[-1] >= 2)
            hits = [r.get("rigid", {}).get("hits") for r in rows]
            check("C3", complete and any(isinstance(h, list) and h for h in hits))
            if complete:
                first, last = (row.get("rigid", {}).get("state", {}).get("slots", [])
                               for row in (rows[0], rows[-1]))
                if any(a.get("is_awake") != b.get("is_awake") for a, b in zip(first, last)):
                    observations["O1"] = "yes"
            observations["O4 " + scene.name] = " ".join(map(str, counts))
        if scene.yard:
            check("C4", all(traces[mode, "plain"].dispatched() for mode, _ in MODES))
    else:
        check("C5", complete and all(isinstance(r.get("suspension"), list) and r["suspension"] for r in rows))
        if scene.name.endswith("-drive"):
            check("C6", complete and all("Seated" in json.dumps(r.get("occupant", {}).get("state"))
                                         and "speed" in r and r["speed"] != 0 for r in rows)
                  and "wheel_distance" in rows[0] and "wheel_distance" in rows[-1]
                  and rows[0]["wheel_distance"] != rows[-1]["wheel_distance"])
            observations["O3"] = sum(r.get("in_air") is True for r in rows)
    observations["O2"] += sum(len(r.get("rigid", {}).get("joint_breaks", [])) for r in rows)


def checksum_of(item):
    value = item[1].get("rigid", {}).get("checksum") if item else None
    return value if type(value) is int else None


def compare_checksums(sums, scene, step, failed, problems):
    """D8 across workers for each variant, D9 across the variants of each worker count."""
    modes = tuple(dict(MODES))
    groups = [("D8", [(m, v) for m in modes]) for v in VARIANTS] + [("D9", [(m, v) for v in VARIANTS]) for m in modes]
    for gate, keys in groups:
        values = [sums[key] for key in keys]
        if gate in failed or None not in values and len(set(values)) == 1:
            continue
        failed.add(gate)
        found = ", ".join(f"{m}-{v}={'<missing>' if sums[m, v] is None else sums[m, v]}" for m, v in keys)
        problems.append(f"{gate} {scene.name} rigid.step={step} rigid.checksum: {found}")


def long_run(folder, capture, lines):
    """D10. Three runs of Crates over LONG_STEPS fixed steps give one checksum, the last with a far body until the end."""
    lines.extend(["", "| Long run | step | bodies | checksum |", "|---|---:|---:|---:|"])
    found = []
    for name, _ in LONG_RUNS:
        path = folder / f"{name}.log"
        text = path.read_text(errors="replace") if path.is_file() else ""
        rows = re.findall(r"^Crates checksum step=(\d+) bodies=(\d+) value=(\d+)$", text, re.M)
        good = len(rows) == 1 and int(rows[0][0]) == LONG_STEPS and f"run {name}.log status=0" in capture
        found.append(rows[0][1:] if good else None)
        step, bodies, value = rows[0] if rows else ("n/a",) * 3
        lines.append(f"| {name} | {step} | {bodies} | {value} |")
    if None in found:
        return "D10 long run: FAIL a run is missing or incomplete"
    if len(set(found)) != 1:
        return "D10 long run: FAIL " + " ".join(value for _, value in found)
    return f"D10 long run: PASS steps={LONG_STEPS} bodies={found[0][0]} checksum={found[0][1]}"


def parity(folder, baseline, capture, scene, checks, observations, problems, widths, table):
    traces = {(m, v): Trace(folder, scene, m, v) for m, _ in MODES for v in VARIANTS}
    comparisons = [("D4", (m, v), (n, v)) for v in VARIANTS for m, n in combinations(dict(MODES), 2)]
    comparisons += [("D5", (m, "plain"), (m, v)) for m, _ in MODES for v in VARIANTS[1:]]
    if baseline:
        traces["baseline"] = Trace(baseline, scene, "one", "plain", baseline=True)
        comparisons.append(("D7", "baseline", ("one", "plain")))

    # Keep the original bytes for just one step across all runs. Retain only
    # the one-worker data needed by coverage, never the whole yard history.
    rows = []
    failures = set()
    sums_failed = set()
    streams = [trace.rows() for trace in traces.values()]
    for step, group in enumerate(zip_longest(*streams), scene.first):
        current = dict(zip(traces, group))
        sums = {key: checksum_of(item) for key, item in current.items() if key != "baseline"}
        table.append((scene.name, step, *sums.values()))
        compare_checksums(sums, scene, step, sums_failed, problems)
        plain = current["one", "plain"]
        if plain and plain[1]:
            row = plain[1]
            if scene.program == "crates":
                rigid = row.get("rigid", {})
                state = rigid.get("state", {})
                # Interior steps contribute wall, hit and break data only.
                if step not in (scene.first, scene.first + scene.count - 1):
                    state = {}
                row = {"wall": row.get("wall", {}), "rigid": {"state": state,
                       "hits": rigid.get("hits", []), "joint_breaks": rigid.get("joint_breaks", [])}}
            rows.append(row)
        for comparison in comparisons:
            if comparison in failures:
                continue
            gate, left, right = comparison
            diff = compare(current[left], current[right], gate == "D7")
            if diff:
                failures.add(comparison)
                path, a, b = diff
                first, second = traces[left].path, traces[right].path
                problems.append(f"{gate} {scene.name} {first} vs {second} rigid.step={step} "
                                f"{path}: {json.dumps(a)} vs {json.dumps(b)}")

    failed = {gate for gate, _, _ in failures} | sums_failed
    for key, trace in traces.items():
        if key == "baseline":
            if trace.errors or traces["one", "plain"].errors:
                failed.add("D7")
        else:
            if f"run {trace.path.name} status=0" not in capture:
                trace.errors.append("missing successful exit")
            if trace.errors:
                failed.update(("D4", "D5", "D8", "D9"))
            if trace.mode == "pool" and trace.width:
                widths.add(trace.width)
        if trace.errors:
            problems.append(f"{trace.path} " + ", ".join(trace.errors))
    coverage(scene, rows, traces, checks, observations)
    return failed


def verdict(ok):
    return "PASS" if ok else "FAIL"


def write_report(folder, baseline):
    manifest = folder / "capture.txt"
    capture = manifest.read_text().splitlines() if manifest.is_file() else []
    if "capture complete" not in capture:
        print(f"No complete capture at {folder}")
        return 2
    lines = ["# Physics parity across workers", ""]
    lines.extend(s for s in capture if s.startswith(("commit=", "machine=", "crates_sha256=", "driving_sha256=")))
    reference = any(s.startswith("machine=") and "Apple M5" in s for s in capture)
    lines.append("reference_machine=" + ("yes" if reference else "no"))
    width_index = len(lines)
    lines.extend(s for s in capture if s.startswith("run ") and not s.endswith(" status=0"))
    speed = timings(folder, lines)

    long_verdict = long_run(folder, capture, lines)
    lines.extend(["", "| Scenario | D4 | D5 | D8 checksum across workers | D9 checksum after a restore |", "|---|---|---|---|---|"])
    checks, problems, widths, table = [], [], set(), []
    observations = {"O1": "no", "O2": 0, "O3": 0}
    totals = dict(D4=0, D5=0, D7=0, D8=0, D9=0)
    for scene in SCENARIOS:
        failed = parity(folder, baseline, capture, scene, checks, observations, problems, widths, table)
        for gate in totals:
            totals[gate] += gate not in failed
        lines.append(f"| {scene.name} | " + " | ".join(verdict(gate not in failed) for gate in ("D4", "D5", "D8", "D9")) + " |")
    lines.insert(width_index, "pool_width=" + (", ".join(map(str, sorted(widths))) or "unknown"))
    head = ("scenario", "step", *(f"{m}-{v}" for m, _ in MODES for v in VARIANTS))
    (folder / "checksums.tsv").write_text("".join("\t".join(map(str, row)) + "\n" for row in (head, *table)))
    lines.append("")
    for check, name, ok in sorted(checks):
        lines.append(f"{check} {name}: {verdict(ok)}")
    lines.append("")
    lines.extend(f"{key}: {value}" for key, value in observations.items())
    lines.extend(problems)

    total = len(SCENARIOS)
    verdicts = [speed]
    for gate, label in (("D4", "worker"), ("D5", "restore")):
        n = totals[gate]
        verdicts.append(f"{gate} {label} parity: {verdict(n == total)} ({n} of {total} scenarios)")
    missing = sorted({check for check, _, ok in checks if not ok})
    verdicts.append("D6 coverage: " + ("FAIL " + " ".join(missing) if missing else "PASS"))
    verdicts.append("D7 baseline: " + (verdict(totals["D7"] == total) if baseline else "SKIPPED"))
    for gate, label in (("D8", "worker"), ("D9", "restore")):
        verdicts.append(f"{gate} {label} checksums: {verdict(totals[gate] == total)} ({totals[gate]} of {total} scenarios)")
    verdicts.append(long_verdict)
    (folder / "results.md").write_text("\n".join(lines + [""] + verdicts) + "\n")
    print(*verdicts, sep="\n")
    failed = [line.split()[0] for line in verdicts if ": FAIL" in line]
    if failed:
        print("FAIL physics parity:", *failed)
        return 1
    print("PASS physics parity")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture", help="run Crates and Driving without a window")
    capture.add_argument("folder", type=Path, metavar="FOLDER")
    capture.add_argument("--jobs", type=int, default=1, metavar="N", help="runs at once, after the timing pairs")
    report = commands.add_parser("report", help="compare the captured logs without launching programs")
    report.add_argument("folder", type=Path, metavar="FOLDER")
    report.add_argument("--baseline", type=Path, metavar="FOLDER")
    args = parser.parse_args()
    ROOT = Path(__file__).resolve().parents[1]
    os.chdir(ROOT)
    if args.command == "capture":
        return run_capture(args.folder, max(args.jobs, 1))
    return write_report(args.folder, args.baseline)


if __name__ == "__main__":
    raise SystemExit(main())
