#!/usr/bin/env python3
"""Measure the engine's CPU-only rigid body steps without a game or GPU."""
import argparse
import filecmp
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def capture(program, folder, rollers, trial, single):
    env = os.environ.copy()
    env.pop("BLOOD_THREADS", None)
    mode = "pool"
    if single:
        env["BLOOD_THREADS"] = "1"
        mode = "one"
    save = folder / f"{rollers}-{trial}-{mode}.json"
    output = subprocess.check_output([program, str(rollers), save], text=True, env=env)
    with (folder / "captures.txt").open("a") as log:
        log.write(f"{save.name} {output}")
    result = dict(pair.split("=") for pair in output.split())
    if single and int(result["width"]) != 1:
        raise SystemExit("The runtime ignored the one-worker setting")
    return result, save


def measure(program, folder, rollers, trials):
    # Reverse order in alternate pairs to reduce bias from the first invocation.
    medians = {True: [], False: []}
    equal = True
    widths = set()
    for trial in range(trials):
        files = []
        for single in ((True, False) if trial % 2 == 0 else (False, True)):
            result, save = capture(program, folder, rollers, trial, single)
            files.append(save)
            medians[single].append(float(result["median_us"]))
            if not single:
                widths.add(result["width"])
        if not filecmp.cmp(*files, shallow=False):
            equal = False
    serial, pooled = (statistics.median(medians[key]) for key in (True, False))
    return (f"| {rollers} | {', '.join(sorted(widths))} | {serial / 1000:.3f} | {pooled / 1000:.3f} "
            f"| {serial / pooled:.2f} | {'identical' if equal else 'DIFFERENT'} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rollers", type=int, nargs="*", default=[96, 512, 2048])
    parser.add_argument("--trials", type=int, default=4, help="number of paired runs per workload")
    args = parser.parse_args()
    if args.trials < 1 or any(not 1 <= n <= 8192 for n in args.rollers):
        parser.error("choose at least one trial and 1 to 8192 rollers")
    if len(set(args.rollers)) != len(args.rollers):
        parser.error("choose each roller count once")
    os.chdir(ROOT)
    Path("out").mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="solver-", dir="out")).resolve()
    print(folder, flush=True)
    program = folder / "profile_solver"
    blood = os.getenv("BLOOD") or shutil.which("blood") or str(Path.home() / ".blood/bin/blood")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"]):
        commit += " with local changes"
    subprocess.run([blood, "build", "profile_solver.main", "--release", "-o", program], check=True)
    with (folder / "results.md").open("w") as report:
        print("# CPU rigid body profiles\n", file=report)
        print(f"Build `{commit}`, {args.trials} paired runs per load. Times are medians of per-run median step times.", file=report)
        print("\n| Rollers | Default pool width | One worker ms | Default ms | One / default | Final saves |", file=report)
        print("|---:|---:|---:|---:|---:|---|", file=report)
        for count in args.rollers:
            row = measure(program, folder, count, args.trials)
            print(row, flush=True)
            print(row, file=report, flush=True)
        print("\nRatios above one favour the default pool. Width is available concurrency. "
              "The timing includes collision detection, constraint solving and integration. "
              "Saved states are compared byte for byte within each pair. See `captures.txt` for the raw measurements.", file=report)


if __name__ == "__main__":
    main()
