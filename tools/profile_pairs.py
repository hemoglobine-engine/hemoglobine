#!/usr/bin/env python3
"""Read existing checkpoint reports without starting a game or touching the GPU."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import re
from pathlib import Path
import statistics


@dataclass
class Profile:
    mean: float
    worst: float
    width: int | None
    recording: float | None
    workers: list[float]
    passes: list[tuple[str, float]]


def read_profile(path):
    lines = path.read_text().splitlines()
    if not lines or lines[0] != "mean ms, worst ms, allocations in a frame":
        raise ValueError(f"{path} has no profiler heading")
    frame = None
    width = None
    recording = None
    workers = []
    passes = []
    gpu = False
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
            frame = (mean, worst)
        elif (match := re.fullmatch(r"Recording elapsed(?: \(width ([1-9][0-9]*)\))?", label)) and not gpu:
            width = int(match[1]) if match[1] else None
            recording = mean
        elif label.startswith("Recording on worker "):
            workers.append(mean)
        elif label == "GPU":
            gpu = True
        elif gpu:
            passes.append((label, mean))
    if not frame or frame[0] <= 0:
        raise ValueError(f"{path} has no positive mean frame time")
    return Profile(*frame, width, recording, workers, passes)


def report(folder, samples):
    rows = []
    for name in samples:
        normal = read_profile(folder / f"{name}.txt")
        one = read_profile(folder / f"{name}_one_worker.txt")
        if one.width is not None and one.width != 1:
            raise ValueError(f"{name} reports a task pool width of {one.width} in the single-worker capture")
        rows.append((name, normal, one))
    print("| Sample | Default mean ms | Worst ms | One worker mean ms | One / default | Pool width | Recording rows above 0 ms | Slowest GPU row by mean |")
    print("|---|---:|---:|---:|---:|---:|---:|---|")
    for name, normal, one in rows:
        active = sum(ms > 0 for ms in normal.workers)
        count = f"{active}/{len(normal.workers)}" if normal.workers else "unreported"
        slowest = max(normal.passes, key=lambda item: item[1], default=None)
        gpu = f"{slowest[0]} ({slowest[1]:.2f} ms)" if slowest else "unreported"
        print(f"| {name} | {normal.mean:.2f} | {normal.worst:.2f} | {one.mean:.2f} | {one.mean / normal.mean:.2f} | {normal.width or 'unknown'} | {count} | {gpu} |")
    measured = [(name, normal.recording, one.recording) for name, normal, one in rows
                if normal.recording is not None and one.recording is not None]
    if measured:
        print("\n| Sample | Recording default ms | Recording one worker ms | One / default |")
        print("|---|---:|---:|---:|")
        for name, normal, one in measured:
            ratio = f"{one / normal:.2f}" if normal and one else "below precision"
            print(f"| {name} | {normal:.2f} | {one:.2f} | {ratio} |")
        print("\nRecording elapsed includes planning, command recording and waiting for workers.")
    else:
        print("\nNo paired recording wall times were present.")
    ratios = [one.mean / normal.mean for _, normal, one in rows]
    print(f"\nMedian of {len(rows)} paired frame-time ratios is {statistics.median(ratios):.2f}.")
    print("Ratios above one favour the default run. The two runs include GPU work and scheduling differences.")
    print("Recording rows use rounded mean times. A zero can hide a short job. GPU rows may overlap.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("sample", nargs="*")
    args = parser.parse_args()
    if args.sample:
        samples = args.sample
    else:
        samples = sorted(p.name.removesuffix("_one_worker.txt") for p in args.folder.glob("*_one_worker.txt"))
    if not samples:
        parser.error("No paired measurements found")
    try:
        report(args.folder, samples)
    except (ValueError, OSError) as problem:
        parser.error(str(problem))


if __name__ == "__main__":
    main()
