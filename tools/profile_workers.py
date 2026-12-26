#!/usr/bin/env python3
"""Compare one worker with the default pool outside any game or editor."""
import argparse
import filecmp
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check_image(save, count):
    # Every point lands at (x, y) and stores (x, y, 255, 255). Equality
    # between worker settings alone would also accept the same wrong image.
    image = save.read_bytes()
    if len(image) != 256 * 256 * 4 or any(image[4 * count:]):
        raise SystemExit(f"Unexpected image extent or uncleared pixels in {save.name}")
    for i in range(count):
        x, y = i % 256, i // 256
        if image[4 * i:4 * i + 4] != bytes((x, y, 255, 255)):
            raise SystemExit(f"Unexpected pixel at ({x}, {y}) in {save.name}")


def capture(program, folder, count, trial, single, recording):
    env = os.environ.copy()
    env.pop("BLOOD_THREADS", None)
    if recording:
        env["HEMOGLOBINE_GRAPHICS"] = "metal"
    if single:
        env["BLOOD_THREADS"] = "1"
    mode = "one" if single else "pool"
    save = folder / f"{count}-{trial}-{mode}.{'rgba' if recording else 'json'}"
    output = subprocess.check_output([program, str(count), save], text=True, env=env)
    with (folder / "captures.txt").open("a") as log:
        log.write(f"{save.name} {output.rstrip()}\n")
    result = dict(pair.split("=") for pair in output.split())
    if single and int(result["width"]) != 1:
        raise SystemExit("The runtime ignored the one-worker setting")
    if int(result["draws" if recording else "rollers"]) != count or not save.stat().st_size:
        raise SystemExit(f"Incomplete capture for {save.name}")
    if recording:
        if int(result["touched"]) != count:
            raise SystemExit(f"Unexpected image coverage for {save.name}")
        check_image(save, count)
    return result, save


def measure(program, folder, count, trials, recording):
    # Reverse order in alternate pairs to reduce bias from the first invocation.
    runs = {True: [], False: []}
    equal = True
    for trial in range(trials):
        files = []
        for single in ((True, False) if trial % 2 == 0 else (False, True)):
            result, save = capture(program, folder, count, trial, single, recording)
            files.append(save)
            runs[single].append(result)
        if not filecmp.cmp(*files, shallow=False):
            equal = False

    def median(single, key):
        return statistics.median(float(row[key]) for row in runs[single])

    serial, pooled = (median(single, "median_us") / 1000 for single in (True, False))
    widths = sorted({int(row["width"]) for row in runs[False]})
    width = ", ".join(map(str, widths))
    if widths == [1]:
        width += " (serial)"
    activity = (f"{median(False, 'active_median'):g}" if recording else
                f"{median(False, 'contact_chunks'):g} / {median(False, 'joint_chunks'):g}")
    ratio = f"{serial / pooled:.2f}" if pooled else "n/a"
    row = (f"| {count} | {width} | {activity} | {serial:.4f} | {pooled:.4f} "
           f"| {median(True, 'p95_us') / 1000:.4f} | {median(False, 'p95_us') / 1000:.4f} "
           f"| {ratio} | {'identical' if equal else 'DIFFERENT'} |")
    return row, equal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", choices=("solver", "recording"))
    parser.add_argument("sizes", type=int, nargs="*")
    parser.add_argument("--trials", type=int, default=4, help="number of paired runs per workload")
    args = parser.parse_intermixed_args()
    recording = args.workload == "recording"
    limit = 65536 if recording else 8192
    sizes = args.sizes or ([16, 1024, 16384] if recording else [96, 512, 2048])
    if args.trials < 1 or any(not 1 <= n <= limit for n in sizes):
        parser.error(f"choose at least one trial and sizes from 1 to {limit}")
    if len(set(sizes)) != len(sizes):
        parser.error("choose each size once")
    os.chdir(ROOT)
    Path("out").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=args.workload + "-", dir="out")).resolve()
    print(folder, flush=True)
    program = folder / ("profile_" + args.workload)
    blood = os.getenv("BLOOD") or shutil.which("blood") or str(Path.home() / ".blood/bin/blood")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"]):
        commit += " with local changes"
    subprocess.run([blood, "build", program.name + ".main", "--release", "-o", program], check=True)
    if recording:
        title, size, activity = "Metal command recording", "Draws", "Active threads"
        note = ("Recording includes planning, encoding and joining workers. It excludes GPU completion. "
                "Activity counts threads recording jobs, including the caller if active. "
                "Each draw colours one pixel. The final 256 × 256 RGBA images are compared.")
    else:
        title, size, activity = "CPU rigid body steps", "Rollers", "Contact / joint chunks"
        note = ("Each step includes collision detection, constraint solving and integration. "
                "Activity counts chunks offered on the last step. The final saved states are compared.")
    matched = True
    with (folder / "results.md").open("w") as report:
        print(f"# {title}\n", file=report)
        print(f"Build `{commit}`, {args.trials} paired runs per load. Times are medians of per-run values.", file=report)
        print(f"\n| {size} | Pool width | {activity} | One ms | Default ms | One p95 ms | Default p95 ms | One / default | Output |", file=report)
        print("|---:|---:|---:|---:|---:|---:|---:|---:|---|", file=report)
        for count in sizes:
            row, equal = measure(program, folder, count, args.trials, recording)
            matched &= equal
            print(row, flush=True)
            print(row, file=report, flush=True)
        print("\nRatios above one favour the default pool. Width is available concurrency. "
              "Activity shows the median for the default pool. " + note +
              " Comparisons are byte for byte within each pair. See `captures.txt` for individual runs.", file=report)
    if not matched:
        raise SystemExit("Worker configurations produced different output. See " + str(folder))


if __name__ == "__main__":
    main()
