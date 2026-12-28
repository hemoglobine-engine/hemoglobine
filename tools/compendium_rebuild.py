"""Recompile current compendium candidates and compare their bytes without replacing stored clips."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import built_clips as clips
from compendium_inventory import EXAMPLES, TRANSFERS, sources, state


def source_digest():
    # A clip's .sources covers its data, not the code that interpreted it.
    # Include uncommitted solvers and new modules as well as the selected binary.
    root = clips.ROOT
    files = [root / "package.blood", root / "package.lock", root / "workspace.blood",
             root / "assets/animation/compendium.json"]
    files.extend((root / "modules").rglob("*.blood"))
    folder = root / "samples/studio"
    files.extend(p for p in folder.rglob("*.blood") if "out" not in p.relative_to(folder).parts)
    source = hashlib.sha256()
    for path in sorted(files):
        source.update(path.relative_to(root).as_posix().encode() + b"\0")
        source.update(hashlib.sha256(path.read_bytes()).digest())
    return source.hexdigest()


def provenance(studio):
    return json.dumps({"studio_sha256": hashlib.sha256(studio.read_bytes()).hexdigest(),
                       "source_sha256": source_digest()}, indent=2) + "\n"


def previous_pairs(folder, compiler):
    if not folder:
        return set()
    stamp = folder / "provenance.json"
    report = folder / "comparison.tsv"
    if not stamp.is_file() or stamp.read_bytes() != compiler.encode() or not report.is_file():
        print("Missing or different build provenance, rebuilding all pairs", flush=True)
        return set()
    with report.open(newline="") as previous:
        return {(row["rig"], row["clip"]) for row in csv.DictReader(previous, delimiter="\t")
                if row["result"] == "identical"}


def reuse_pair(previous, folder, creature, name):
    # Keep each successful output self-contained for the next --since run.
    pair = {}
    for ext in (".clip", ".sources"):
        filename = name + ext
        prior = previous / creature / filename
        if not prior.is_file():
            return False
        pair[filename] = prior.read_bytes()
        if pair[filename] != (clips.folder_of(creature) / "built" / filename).read_bytes():
            return False
    for filename, data in pair.items():
        (folder / filename).write_bytes(data)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", required=True, type=Path)
    parser.add_argument("--runner", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--since", type=Path, help="Reuse verified pairs built with the same Studio and source tree")
    parser.add_argument("--corrections-tool", type=Path, default=clips.ROOT / "out/tools/correct_clips",
                        help="Built data tool of tools/correct_clips, which adds the corrections of measured clips")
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
    compiler = provenance(args.studio)
    previous = previous_pairs(args.since, compiler)
    with (out/"comparison.tsv").open("w", newline="") as report:
        writer = csv.writer(report, delimiter="\t")
        writer.writerow(["rig", "clip", "result"])
        for creature, pending in jobs.items():
            if not pending:
                continue
            folder = out/creature
            folder.mkdir()
            names = []
            for name in sorted(pending):
                if (creature, name) in previous and reuse_pair(args.since, folder, creature, name):
                    writer.writerow([creature, name, "identical"])
                else:
                    names.append(name)
            if not names:
                continue
            command = [args.runner.resolve(), args.studio.resolve(), "build", *names, "--out", folder]
            if creature != clips.HUMAN:
                command.extend(["--creature", creature])
            with (folder/"build.log").open("w") as log:
                result = subprocess.run(command, cwd=clips.ROOT/"samples/studio", stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                failed = True
                print(creature, "build returned", result.returncode, flush=True)
            corrections = clips.ASSETS / "clip_corrections"
            if creature != clips.HUMAN:
                corrections /= creature
            corrected = [name for name in names if (corrections / f"{name}.json").is_file()]
            if corrected:
                # A dry run: the audit compares and records nothing in a correction.
                with (folder/"corrections.log").open("w") as log:
                    result = subprocess.run([args.corrections_tool.resolve(), "apply", folder, *corrected, "--dry", "--creature", creature],
                                            cwd=clips.ROOT, stdout=log, stderr=subprocess.STDOUT)
                if result.returncode:
                    failed = True
                    print(creature, "corrections returned", result.returncode, flush=True)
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
    if failed or not expected or different:
        return 1
    if compiler != provenance(args.studio):
        print("Studio or compiler sources changed during comparison, rerun the audit")
        return 1
    (out / "provenance.json").write_text(compiler)
    return 0


if __name__ == "__main__":
    sys.exit(main())
