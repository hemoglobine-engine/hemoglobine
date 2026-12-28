#!/usr/bin/env python3
"""Capture scripted Metal runs for Alex or report on a completed capture offline."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import shlex
import statistics
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
BINARIES = ROOT / "out/occlusion"
MODES = ("before", "on", "off")
TRIALS = range(4)  # docs/mac-engine/checklist.md:35
TIMEOUT = 600  # no source
PASSES = ("depth pyramid", "visible instances", "indirect surfaces",
          "outdoor depth pyramid", "outdoor visibility", "outdoor surfaces")
SHADOWS = {"static shadows", "moving shadows", "shadow view",
           "static lamp shadows", "moving lamp shadows"}


@dataclass(frozen=True)
class Scene:
    entry: str
    options: str
    script: str

    @property
    def views(self):
        return re.findall(r"shot (\w+)", self.script)


# Options from docs/mac-engine/checklist.md:42-45. Opening waits and profile
# intervals follow tools/checkpoint.sh:42,86.
START = "wait 2; shot start; profile on; wait 1.2; profile start"
SCENES = {
    "starter": Scene("starter", "", "key ENTER; " + START),
    "room": Scene("room", "--bounce --reflections",
                  START + "; keys W 1; wait 1; "  # no source
                  "shot walk; profile on; wait 1.2; profile walk"),
    "forest": Scene("forest", "--dense --materials --waves --fog --particles --props",
                    START + "; keys W 4; wait 1; "  # no source
                    "shot walk; profile on; wait 1.2; profile walk"),
    # samples/mountains/main.blood:10,13,21,191,197. W moves 0.9 * 180 m in
    # one second. Q reaches the 900 m limit since 180 * exp(1.2 * 2) > 900.
    "mountains": Scene("mountains", "--trees --materials --waves --fog --props",
                       START + "; keys W 1; "
                       "wait 1; "  # no source
                       "shot ridge; profile on; wait 1.2; profile ridge; keys Q 2; "
                       "wait 1; "  # no source
                       "shot wide; profile on; wait 1.2; profile wide"),
}


def display_size():
    displays = subprocess.run(["system_profiler", "SPDisplaysDataType"],
                              stdout=subprocess.PIPE, text=True)
    match = re.search(r"Resolution: (\d+) x (\d+)", displays.stdout)
    if not match:
        raise ValueError("no display resolution found")
    return f"{match[1]}x{match[2]}@2"  # ScriptConfig scale, application/runner.blood


def runs():
    for scene in SCENES:
        yield scene, "on", "warm"
        for trial in TRIALS:
            shift = trial % len(MODES)
            for mode in MODES[shift:] + MODES[:shift]:
                yield scene, mode, trial


def command(scene, mode):
    spec = SCENES[scene]
    binary = BINARIES / ("before" if mode == "before" else "after") / spec.entry
    return [str(binary), *spec.options.split(), "--script", spec.script]


def environment(picture, mode):
    # docs/mac-engine/capture.md:13-18
    env = os.environ.copy()
    for key in ("BLOOD_THREADS", "HEMOGLOBINE_HARNESS", "HEMOGLOBINE_FULL_DISPLAY",
                "HEMOGLOBINE_GPU_OCCLUSION", "ROOM"):
        env.pop(key, None)
    env.update(HEMOGLOBINE_GRAPHICS="metal", HEMOGLOBINE_QUALITY="high",
               HEMOGLOBINE_PICTURE=picture)
    if mode == "off":
        env["HEMOGLOBINE_GPU_OCCLUSION"] = "0"
    return env


def record_machine(out, picture):
    def read(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).rstrip()

    commit = read("git", "rev-parse", "HEAD")
    status = read("git", "status", "--porcelain").splitlines()
    dirty = any(not line[3:].startswith("plans/") for line in status)
    cpu = read("sysctl", "-n", "machdep.cpu.brand_string")
    macos = read("sw_vers", "-productVersion")
    # A shared machine can supply pictures and counters but no timing verdicts.
    timing = "timing measured under load\n" if os.getenv("OCCLUSION_UNDER_LOAD") == "1" else ""
    (out / "capture.txt").write_text(
        f"commit {commit}\ndirty {'yes' if dirty else 'no'}\npicture {picture}\n"
        f"cpu {cpu}\nmacos {macos}\n{timing}")
    return commit


def capture_run(out, scene, mode, trial, picture):
    folder = ROOT / "samples" / scene
    output = out / scene / f"{mode}-{trial}"
    output.mkdir(parents=True)
    paths = [folder / "out" / f"{view}.{suffix}" for view in SCENES[scene].views
             for suffix in ("png", "txt", "visibility.json")]
    for path in paths:
        path.unlink(missing_ok=True)
    log = output / "log.txt"
    with log.open("w") as stream:
        process = subprocess.Popen(command(scene, mode), cwd=folder, env=environment(picture, mode),
                                   stdout=stream, stderr=subprocess.STDOUT)
        try:
            status = process.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            sys.exit(f"timeout {scene} {mode} {trial}")
    if status:
        sys.exit(f"failed {scene} {mode} {trial}")
    for path in paths:
        if not path.is_file():
            sys.exit(f"missing {path}")
        path.rename(output / path.name)
    if scene == "forest" and "Forest dense placed " not in log.read_text(errors="replace"):
        sys.exit("no dense field")


def capture(args):
    out = args.out
    if out.exists():
        raise ValueError(f"{out} exists")
    picture = args.picture if args.picture is not None else display_size()
    if not args.dry_run:
        for build in ("before", "after"):
            for spec in SCENES.values():
                path = BINARIES / build / spec.entry
                if not path.is_file():
                    raise ValueError(f"missing {path}")
    schedule = list(runs())
    for scene, mode, trial in schedule:
        setting = environment(picture, mode).get("HEMOGLOBINE_GPU_OCCLUSION", "unset")
        print(f"run {scene} {mode} {trial} HEMOGLOBINE_PICTURE={picture} "
              f"HEMOGLOBINE_GPU_OCCLUSION={setting} {shlex.join(command(scene, mode))}", flush=True)
    if args.dry_run:
        return 0
    out.mkdir(parents=True)
    commit = record_machine(out, picture)
    for scene, mode, trial in schedule:
        capture_run(out, scene, mode, trial, picture)
    (out / "complete.txt").write_text(commit + "\n")
    print("capture complete")
    return 0


def read_profile(path):
    # Same heading and row format as tools/profile_pairs.py:22-56.
    lines = path.read_text().splitlines()
    if not lines or lines[0] != "mean ms, worst ms, allocations in a frame":
        raise ValueError(f"{path} has no profiler heading")
    frame = gpu = None
    passes = {}
    for index, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        label, _, values = line.strip().rpartition(": ")
        fields = values.split(", ")
        if not label or len(fields) != 3:
            raise ValueError(f"{path} has an incomplete row at line {index}")
        mean, worst = map(float, fields[:2])
        if not all(math.isfinite(x) and x >= 0 for x in (mean, worst)):
            raise ValueError(f"{path} has invalid times at line {index}")
        if label == "Frame":
            frame = mean
        elif label == "GPU":
            gpu = mean
        elif gpu is not None:
            passes[label] = mean
    if gpu is None:
        raise ValueError(f"no GPU row {path}")
    if frame is None or frame <= 0:
        raise ValueError(f"{path} has no positive mean frame time")
    return gpu, passes


@dataclass
class Summary:
    pixels: str
    visibility: dict
    median: float
    spread: float
    passes: dict

    @property
    def camera(self):
        return self.visibility["camera"]

    @property
    def shadows(self):
        return [(v["reason"], v["direct"]) for v in self.visibility["direct_views"]
                if v["reason"] in SHADOWS]

    def rejected_models(self):
        return self.camera["valid"] and not self.camera["reason"] and self.camera["rejected"] >= 1


def summarize(out, scene, view, mode):
    times = []
    passes = {name: [] for name in PASSES}
    captures = []
    for trial in TRIALS:
        folder = out / scene / f"{mode}-{trial}"
        gpu, rows = read_profile(folder / f"{view}.txt")
        times.append(gpu)
        for name in PASSES:
            if name in rows:
                passes[name].append(rows[name])
        captures.append(json.loads((folder / f"{view}.visibility.json").read_text()))
    first = captures[0]
    visibility = first["visibility"]
    if any(item["visibility"][key] != visibility[key] for item in captures[1:]
           for key in ("camera", "terrain", "canopy", "direct_views")):
        print(f"WARN counters vary {scene} {view} {mode}")
    return Summary(f"{first['scene_w']}x{first['scene_h']}", visibility,
                   statistics.median(times), max(times) - min(times),
                   {name: statistics.mean(values) for name, values in passes.items() if values})


def table(results, under_load):
    def time_ms(value):
        if value is None:
            return "-"
        return f"{value:g}" + (" measured under load" if under_load else "")

    fields = ("reason", "valid", "direct", "eligible", "rejected")
    headings = ["Scene", "View", "Scene pixels",
                *(f"{mode} {key}" for mode in ("before", "on") for key in fields),
                "on terrain rejected", "on canopy rejected",
                *(f"{mode} {key} ms" for mode in MODES for key in ("median", "spread")),
                *(f"on {name} ms" for name in PASSES)]
    lines = ["| " + " | ".join(headings) + " |", "|" + "---|" * len(headings)]
    for (scene, view), modes in results.items():
        on = modes["on"]
        row = [scene, view, on.pixels,
               *(modes[mode].camera[key] for mode in ("before", "on") for key in fields),
               on.visibility["terrain"]["rejected"], on.visibility["canopy"]["rejected"],
               *(time_ms(t) for mode in MODES for t in (modes[mode].median, modes[mode].spread)),
               *(time_ms(on.passes.get(name)) for name in PASSES)]
        lines.append("| " + " | ".join(map(str, row)) + " |")
    return "\n".join(lines) + "\n"


def verdicts(out, results, under_load):
    failures = {rule: [] for rule in ("D8", "D9", "D10", "D11", "D12", "D13", "D14")}
    for scene in ("room", "forest", "mountains"):
        views = [results[scene, view] for view in SCENES[scene].views]
        if not any(modes["on"].rejected_models() for modes in views):
            failures["D8" if scene == "room" else "D9"].append(scene)
        if not under_load:
            on = statistics.mean(modes["on"].median for modes in views)
            off = statistics.mean(modes["off"].median for modes in views)
            if on >= off:
                failures["D12"].append(scene)

    slow = set()
    for key, modes in results.items():
        scene, view = key
        label = f"{scene}/{view}"
        before, on, off = modes["before"], modes["on"], modes["off"]
        if scene in ("forest", "mountains"):
            previous = before.camera["rejected"] if before.camera["valid"] else 0
            if on.camera["rejected"] < previous:
                failures["D9"].append(label)
        picture = f"{view}.png"
        direct = (out / scene / "off-0" / picture).read_bytes()
        if (out / scene / "on-0" / picture).read_bytes() != direct:
            control = (out / scene / "off-1" / picture).read_bytes()
            failures["D10"].append(f"{label} control {'equal' if direct == control else 'differs'}")
        if on.shadows != off.shadows:
            failures["D11"].append(label)
        if not under_load:
            for rule, reference in (("D13", off), ("D14", before)):
                if on.median > reference.median + reference.spread:
                    failures[rule].append(label)
                    slow.add(key)

    for rule, failed in failures.items():
        if under_load and rule in ("D12", "D13", "D14"):
            print(rule, "measured under load")
        else:
            print(rule, "FAIL" if failed else "PASS", *failed)
    if under_load:
        print("floor undecided, measured under load")
    elif not slow:
        print("floor keep")
    else:
        limit = max(results[key]["on"].camera["eligible"] for key in slow)
        others = (modes["on"].camera for key, modes in results.items() if key not in slow)
        if any(c["rejected"] >= 1 and c["eligible"] <= limit for c in others):
            print("floor conflict", limit)
        else:
            print("floor set", limit + 1)
    room = out / "room/on-0"
    if (room / "start.png").read_bytes() == (room / "walk.png").read_bytes():
        print("NOTE room walk equals start")
    return int(under_load or any(failures.values()))


def report(out):
    if not (out / "complete.txt").is_file():
        raise ValueError("incomplete capture")
    metadata = out / "capture.txt"
    under_load = metadata.is_file() and "timing measured under load" in metadata.read_text().splitlines()
    results = {(scene, view): {mode: summarize(out, scene, view, mode) for mode in MODES}
               for scene, spec in SCENES.items() for view in spec.views}
    contents = table(results, under_load)
    (out / "results.md").write_text(contents)
    print(contents, end="")
    return verdicts(out, results, under_load)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("capture")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--picture", metavar="WxH@S")
    run.add_argument("out", type=Path)
    commands.add_parser("report").add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        return capture(args) if args.command == "capture" else report(args.out)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
