"""Recompile current compendium candidates and compare their bytes without replacing stored clips."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys

import built_clips as clips
from compendium_inventory import EXAMPLES, TRANSFERS, sources, state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True, type=Path)
    parser.add_argument("--runner", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--since", type=Path, help="Skip unchanged pairs already verified in a previous build directory")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    failed = False
    different = total = 0
    # Freeze the list before starting slow high-resolution skin builds.
    jobs = {rig: {n for group in sources(rig).values() for n in group} for rig in clips.creatures()}
    jobs[clips.HUMAN].update((clips.compendium_names() - EXAMPLES) | TRANSFERS)
    for rig, names in jobs.items():
        for name in sorted(names):
            verdict = state(rig, name)
            if verdict != "candidate":
                print(rig, name, verdict, flush=True)
                failed = True
    if failed:
        print("Fix missing, stale or unresolved production builds before comparison")
        return 1
    expected = sum(map(len, jobs.values()))
    if args.since:
        # Only skip if both artifacts still match the prior successful build.
        with (args.since/"comparison.tsv").open(newline="") as previous:
            for row in csv.DictReader(previous, delimiter="\t"):
                rig, name = row["rig"], row["clip"]
                if row["result"] != "identical" or name not in jobs.get(rig, ()):
                    continue
                if all((args.since/rig/(name + ext)).read_bytes() ==
                       (clips.folder_of(rig)/"built"/(name + ext)).read_bytes()
                       for ext in (".clip", ".sources")):
                    jobs[rig].remove(name)
    with (out/"comparison.tsv").open("w", newline="") as report:
        writer = csv.writer(report, delimiter="\t")
        writer.writerow(["rig", "clip", "result"])
        for creature, pending in jobs.items():
            names = sorted(pending)
            if not names:
                continue
            folder = out/creature
            folder.mkdir()
            command = [args.runner.resolve(), args.studio.resolve(), "build", *names, "--out", folder]
            if creature != clips.HUMAN:
                command.extend(["--creature", creature])
            with (folder/"build.log").open("w") as log:
                result = subprocess.run(command, cwd=clips.ROOT/"samples/studio", stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                failed = True
                print(creature, "build returned", result.returncode, flush=True)
            for name in names:
                files = [name + ext for ext in (".clip", ".sources")]
                changed = [f for f in files if not (folder/f).is_file() or
                           (folder/f).read_bytes() != (clips.folder_of(creature)/"built"/f).read_bytes()]
                writer.writerow([creature, name, ",".join(changed) or "identical"])
                total += 1
                if changed:
                    different += 1
                    print(creature, *changed, flush=True)
            report.flush()
            print(creature, len(names), "compared", flush=True)
    print(total, "rebuilt,", expected - total, "matched previous pairs,", different, "differences")
    return int(failed or expected == 0 or different != 0)


if __name__ == "__main__":
    sys.exit(main())
