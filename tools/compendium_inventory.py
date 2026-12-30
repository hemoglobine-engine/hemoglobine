"""Audit logical sources, generated speed variants and stored provenance separately."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import built_clips as clips
from compendium import clip_info


EXAMPLES = {"run_compendium", "rifle_reload_first_person"}
# The original game table explicitly marked these aliases as stand-ins.
REPLACEMENTS = {"climb_slope", "talk_kneeling", "snared", "fish_fight", "heal",
                "unroll_bedroll", "downed_rifle", "reload_pistol", "lie_down"}
TRANSFERS = REPLACEMENTS | {"lie_down_crouch"}


def check_game(root, target):
    rows = json.loads((root / "assets/person_motions.json").read_bytes())["motions"]
    motions = {row["motion"] for row in rows}
    if len(motions) != len(rows) or not TRANSFERS <= motions:
        raise ValueError("Duplicate requests or missing motions in the Dwar table")
    current = 0
    with target.open("w", newline="") as output:
        writer = csv.writer(output, delimiter="\t")
        writer.writerow(["request", "clip", "build", "mapping"])
        for row in rows:
            name, motion = row["clip"], row["motion"]
            build = state(clips.HUMAN, name)
            problems = []
            if row.get("stand_in") or (motion in TRANSFERS and name != motion):
                problems.append("stand-in")
            path = clips.folder_of(clips.HUMAN) / "built" / (name + ".clip")
            if path.exists():
                clip = clip_info(path)
                if clip["name"] != name or clip["skeleton"] != clips.HUMAN:
                    problems.append("wrong clip or skeleton")
                if row.get("loops", False) != clip["loops"]:
                    problems.append("loop mismatch")
                events = {x["name"] for x in clip["events"]}
                needed = {x.get("event") for x in row.get("points", [])}
                needed.add(row.get("impact"))
                needed.update(x.get(k) for x in row.get("contacts", []) for k in ("from", "to"))
                windows = {x["name"] for x in clip.get("warp_windows", [])}
                warps = {x["window"] for x in row.get("warps", [])}
                problems.extend("event " + x for x in sorted(needed - events - {None, ""}))
                problems.extend("window " + x for x in sorted(warps - windows))
            else:
                problems.append("missing")
            if problems and problems != ["stand-in"]:
                print(motion, *problems)
            current += int(build == "candidate" and not problems)
            writer.writerow([motion, name, build, ", ".join(problems) or "resolved"])
    print(f"{current}/{len(rows)} Dwar human requests have current clips and resolved mappings")
    return current == len(rows)


def check_installed(root, outputs):
    engine = root / "out/engine"
    pin = (root / "tools/engine.version").read_text().strip()
    marker = engine / ".commit"
    if not marker.is_file() or marker.read_text().strip() != pin:
        print("Dwar has not unpacked its selected engine revision")
        return False
    identical = 0
    for creature, name in sorted(outputs):
        folder = clips.folder_of(creature) / "built"
        paths = [folder / (name + suffix) for suffix in (".clip", ".sources")]
        if all(original.is_file() and (remote := engine / original.relative_to(clips.ROOT)).is_file()
               and original.read_bytes() == remote.read_bytes() for original in paths):
            identical += 1
        else:
            print(creature, name, "missing or different in Dwar")
    print(f"{identical}/{len(outputs)} production clip and source pairs match Dwar's installed engine {pin[:8]}")
    return identical == len(outputs)


def sources(creature):
    folder = clips.folder_of(creature)
    names = {path.stem: [path.stem] for path in (folder / "clips").glob("*.json")}
    names.update({name: [name] for name in clips.names_in(folder / "steps.json", "steps")})
    gaits = folder / "gaits.json"
    if gaits.exists():
        for gait in json.loads(gaits.read_bytes())["gaits"]:
            names[gait["name"]] = clips.gait_clips(gait)
    # A native right-hand start, turn or stride is a second output
    # of its logical source, even when selected outside the blend space.
    for name in sorted(clips.compendium_names(creature)):
        if name.endswith("_r") and name not in names:
            left = name[:-1]+"l"
            if left in names and name not in names[left]:
                names[left].append(name)
    return names


def state(creature, name):
    folder = clips.folder_of(creature)
    source = folder / "compendium" / (name + ".json")
    clip = folder / "built" / (name + ".clip")
    record = clip.with_suffix(".sources")
    if not source.exists():
        return "legacy" if clip.exists() else "unbuilt"
    if not clip.exists() or not record.exists():
        return "source only"
    dependencies = clips.source_files(creature, name)
    if source.relative_to(clips.ASSETS).as_posix() not in dependencies:
        return "unregistered"
    for verdict in ("solved", "open"):
        if record.read_text() == clips.record(creature, name, clip.read_bytes(), verdict):
            return "candidate" if verdict == "solved" else "open"
    return "stale"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=clips.ROOT / "out/compendium-inventory.tsv")
    parser.add_argument("--dwar", type=Path, help="Cross-check the human motion table of this game checkout")
    parser.add_argument("--installed", action="store_true", help="Also compare production files against Dwar's unpacked engine")
    args = parser.parse_args()
    if args.installed and not args.dwar:
        parser.error("--installed requires --dwar")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    total = registered = stored = 0
    outputs = set()
    with args.out.open("w", newline="") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerow(["skeleton", "source", "clip", "build"])
        for creature in clips.creatures():
            names = sources(creature)
            counts = Counter()
            for key, variants in sorted(names.items()):
                complete = True
                for variant in variants:
                    outputs.add((creature, variant))
                    status = state(creature, variant)
                    writer.writerow([creature, key, variant, status])
                    counts[status] += 1
                    complete &= status == "candidate"
                registered += int(complete)
            total += len(names)
            stored += sum(counts.values())
            print(creature, len(names), "sources", dict(sorted(counts.items())))
        extras = clips.compendium_names() - {name for group in sources(clips.HUMAN).values() for name in group}
        complete_extras = True
        for name in sorted(extras | TRANSFERS):
            group = "(example)" if name in EXAMPLES else "(Dwar)" if name in TRANSFERS else "(extra)"
            status = state(clips.HUMAN, name)
            writer.writerow([clips.HUMAN, group, name, status])
            if name not in EXAMPLES:
                outputs.add((clips.HUMAN, name))
                complete_extras &= status == "candidate"
    print(f"{registered}/{total} sources have current candidate records for all variants, {stored} clips, {len(extras & EXAMPLES)} separate examples")
    print("This inventory does not establish playback, contact, visual or game acceptance.")
    game = args.dwar is None or check_game(args.dwar, args.out.with_suffix(".dwar.tsv"))
    installed = not args.installed or check_installed(args.dwar, outputs)
    return 0 if registered == total and complete_extras and game and installed else 1


if __name__ == "__main__":
    sys.exit(main())
