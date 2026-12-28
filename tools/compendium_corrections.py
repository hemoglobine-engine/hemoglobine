"""List, stamp and gate the corrections of measured clips. tools/modules.py refuses a stale or unheld one."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import built_clips as clips

CORRECTIONS = clips.ASSETS / "clip_corrections"
TOOL = clips.ROOT / "out/tools/correct_clips"
KEYS = {"clip", "sources_sha256", "edits", "built_sha256", "built_edits"}
EDIT_KEYS = {"channel", "degrees", "from_frame", "full_from_frame", "full_to_frame", "to_frame"}
FRAME_KEYS = ("from_frame", "full_from_frame", "full_to_frame", "to_frame")
STALE = "its sources changed after the correction was made. A person keeps or removes it in the tab Animation of the editor"
UNHELD = "the built clip does not hold it. Run the gate command and copy the corrected pair to assets/animation/built"
RANK = {"PASS": 0, "MEASURE": 0, "WARN": 1, "FAIL": 2, "ERROR": 3}
WORDS = ["PASS", "WARN", "FAIL", "ERROR"]


def names(folder=CORRECTIONS):
    return sorted(path.stem for path in folder.glob("*.json"))


# Must match sources_digest in modules/app/clip_corrections/correction.blood.
def sources_digest(name, body=clips.HUMAN):
    whole = hashlib.sha256()
    for file in clips.source_files(body, name):
        whole.update(file.encode() + hashlib.sha256((clips.ASSETS / file).read_bytes()).digest())
    return whole.hexdigest()


def built_sha256(name, body=clips.HUMAN):
    path = clips.folder_of(body) / "built" / f"{name}.clip"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def edits_fault(edits, key):
    if not isinstance(edits, list):
        return f"{key} must be a list"
    for number, edit in enumerate(edits, 1):
        if not isinstance(edit, dict) or set(edit) != EDIT_KEYS:
            return f"{key}, edit {number} needs exactly the keys {', '.join(sorted(EDIT_KEYS))}"
        if not isinstance(edit["channel"], str) or type(edit["degrees"]) not in (int, float) or not math.isfinite(edit["degrees"]):
            return f"{key}, edit {number} needs a channel and a number of degrees"
        frames = [edit[frame] for frame in FRAME_KEYS]
        if not all(type(frame) is int and frame >= 0 for frame in frames) or frames != sorted(frames):
            return f"{key}, edit {number} needs four frames in rising order"
    return None


# None for a correction that is current and held, else what is wrong with it.
def fault(name, folder=CORRECTIONS, body=clips.HUMAN):
    if name not in clips.compendium_names(body):
        return f"there is no measured clip {name}"
    try:
        data = json.loads((folder / f"{name}.json").read_text())
    except (OSError, ValueError):
        return "it is not valid JSON"
    if not isinstance(data, dict) or set(data) != KEYS:
        return f"it needs exactly the keys {', '.join(sorted(KEYS))}"
    if data["clip"] != name:
        return f"its clip must be {name}"
    for key in ("edits", "built_edits"):
        wrong = edits_fault(data[key], key)
        if wrong:
            return wrong
    if data["sources_sha256"] == "":
        return f"it has no stamp. Run python3 -B tools/compendium_corrections.py --stamp {name}"
    try:
        current = sources_digest(name, body)
    except (OSError, ValueError) as error:
        return f"its sources do not read: {error}"
    if data["sources_sha256"] != current:
        return STALE
    if data["built_sha256"] != built_sha256(name, body) or data["built_edits"] != data["edits"]:
        return UNHELD
    if not data["edits"]:
        return "it holds no edits. Remove it in the tab Animation of the editor"
    return None


def entries(folder, body=None):
    if body:
        return [(body, folder, name) for name in names(folder)]
    found = [(clips.HUMAN, folder, name) for name in names(folder)]
    for child in sorted(folder.glob("*")):
        if child.is_dir():
            found.extend((child.name, child, name) for name in names(child))
    return found


def guidance(body, name, wrong):
    if body != clips.HUMAN and wrong == UNHELD:
        return (f"the built clip does not hold it. Build {name} with --creature {body}, then review "
                f"the candidate pair and its matching correction before installation")
    return wrong


def faults():
    errors = []
    for body, folder, name in entries(CORRECTIONS):
        wrong = fault(name, folder, body)
        if wrong:
            errors.append(f"{folder.relative_to(clips.ASSETS.parent)}/{name}.json: {guidance(body, name, wrong)}")
    return errors


def listing(folder, body=None):
    found = entries(folder, body)
    if not found:
        print("no corrections")
        return 0
    bad = 0
    for body, path, name in found:
        wrong = fault(name, path, body)
        bad += wrong is not None
        print(name if body == clips.HUMAN else f"{body}/{name}", "current" if wrong is None else "stale" if wrong == STALE else "waiting" if wrong == UNHELD else "invalid", guidance(body, name, wrong) or "")
    return int(bool(bad))


def stamp(name, folder, body=clips.HUMAN):
    path = folder / f"{name}.json"
    if name not in clips.compendium_names(body) or not path.is_file():
        print(f"{name}: there is no correction of a measured clip with this name")
        return 1
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or set(data) != KEYS:
        print(f"{name}: it needs exactly the keys {', '.join(sorted(KEYS))}")
        return 1
    current = sources_digest(name, body)
    if data["sources_sha256"] not in ("", current):
        print(f"{name}: only a person keeps a stale correction. Open the tab Animation of the editor, choose {name} and press Keep this correction on the new sources")
        return 1
    if data["built_sha256"] == "":
        if data["built_edits"] != []:
            print(f"{name}: built_edits needs the built_sha256 of the clip that holds them")
            return 1
        data["built_sha256"] = built_sha256(name, body)
    data["sources_sha256"] = current
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(name, current)
    return 0


def worst(table):
    found = {}
    with table.open(newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            key = (row["motion"], row["gate"])
            found[key] = max(found.get(key, 0), RANK.get(row["result"], 3))
    return found


def measure(args, folder, files):
    # docs/compendium.md, "Dwar production checks": native playback, every quarter interval and the hand skin.
    if clips.ASSETS == clips.ROOT / "assets":
        checker = [str(clips.ROOT / "tools/compendium.py"), "--production", "--skin"]
    else:
        # Use the same project table for the checks as for Studio playback.
        checker = [str(clips.ROOT / "tools/project_animations.py"), str(clips.ASSETS.parent), "measure"]
    command = [sys.executable, "-B", *checker, "--studio", str(args.studio.resolve()),
               "--jobs", str(args.jobs), "--out", str(folder)]
    if args.runner:
        command.extend(["--runner", str(args.runner.resolve())])
    result = subprocess.run(command + [str(file) for file in files], cwd=clips.ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (folder.parent / (folder.name + ".log")).write_text(result.stdout)
    lines = result.stdout.splitlines()
    if result.returncode not in (0, 1) or not lines or not Path(lines[0]).is_dir():
        print(f"{folder.name}: the gate did not finish, see {folder.name}.log")
        return None
    return Path(lines[0])


def gate(args):
    chosen = args.names or names(args.corrections)
    if not chosen:
        print("no corrections")
        return 0
    for name in chosen:
        wrong = fault(name, args.corrections)
        if wrong not in (None, UNHELD):
            print(name, wrong)
            return 1
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    build = out / "build"
    prefix = [str(args.runner.resolve())] if args.runner else []
    with (out / "build.log").open("w") as log:
        result = subprocess.run([*prefix, str(args.studio.resolve()), "build", *chosen, "--out", str(build)],
                                cwd=clips.ROOT / "samples/studio", stdout=log, stderr=subprocess.STDOUT)
        if result.returncode == 0:
            result = subprocess.run([str(args.tool.resolve()), "apply", str(build), *chosen, "--assets", str(clips.ASSETS), "--corrections", str(args.corrections.resolve())],
                                    cwd=clips.ROOT, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print("the build or the correction returned", result.returncode, "see", out / "build.log")
        return 1
    for name in chosen:
        if not (build / f"{name}.sources").read_text().endswith(" solved\n"):
            print(name, "the corrected clip is open, see", out / "build.log")
            return 1
    base = measure(args, out / "gate-base", [build / "base" / f"{name}.clip" for name in chosen])
    corrected = measure(args, out / "gate-corrected", [build / f"{name}.clip" for name in chosen])
    if base is None or corrected is None:
        return 1
    failed = False
    with (out / "corrections.tsv").open("w", newline="") as report:
        writer = csv.writer(report, delimiter="\t")
        writer.writerow(["clip", "pass", "gate", "base", "corrected", "verdict"])
        for label, inner in (("native", ""), ("dense", "dense")):
            before = worst(base / inner / "gates.tsv")
            after = worst(corrected / inner / "gates.tsv")
            for key in sorted(set(before) | set(after)):
                old, new = before.get(key, 0), after.get(key, 0)
                verdict = "same" if new == old else "better" if new < old else "worse"
                writer.writerow([key[0], label, key[1], WORDS[old], WORDS[new], verdict])
                if verdict == "worse":
                    print(key[0], label, key[1], WORDS[old], "->", WORDS[new])
                    failed = failed or new >= 2
    print("FAIL" if failed else "PASS", f"{len(chosen)} corrected clips compared with their base clips, see", out / "corrections.tsv")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stamp", metavar="NAME", help="Write the present sources digest into a correction whose stamp is empty")
    parser.add_argument("--gate", action="store_true", help="Start the studio: build and correct the clips, then compare their gates with those of the base clips")
    parser.add_argument("--out", type=Path, help="A new folder for --gate")
    parser.add_argument("--corrections", type=Path, default=CORRECTIONS, help="The folder of the correction files")
    parser.add_argument("--studio", type=Path, default=clips.ROOT / "samples/studio/out/studio", help="Built studio executable")
    parser.add_argument("--tool", type=Path, default=TOOL, help="Built data tool of tools/correct_clips")
    parser.add_argument("--runner", type=Path, help="Run the studio through a local command scheduler")
    # docs/compendium.md, "Dwar production checks", runs the gate with two jobs.
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("names", nargs="*", help="Corrected clips for --gate. Default: all corrections")
    args = parser.parse_args()
    if args.stamp:
        return stamp(args.stamp, args.corrections)
    if args.gate:
        if not args.out:
            parser.error("--gate needs --out")
        return gate(args)
    return listing(args.corrections)


if __name__ == "__main__":
    sys.exit(main())
