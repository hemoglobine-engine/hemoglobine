"""Audit logical sources, generated speed variants and stored provenance separately."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import built_clips as clips


def sources(creature):
    folder = clips.folder_of(creature)
    names = {path.stem: [path.stem] for path in (folder / "clips").glob("*.json")}
    names.update({name: [name] for name in clips.names_in(folder / "steps.json", "steps")})
    gaits = folder / "gaits.json"
    if gaits.exists():
        for gait in json.loads(gaits.read_bytes())["gaits"]:
            names[gait["name"]] = clips.gait_clips(gait)
    # A state may normally mirror a left gait. Once a dedicated
    # right-side clip exists, audit it alongside the authored direction.
    if creature == clips.HUMAN:
        state = json.loads((folder/"humanoid.states.json").read_bytes())
        direct = clips.compendium_names()
        for space in state["spaces"]:
            for sample in space["samples"]:
                name = sample.get("gait", "")
                if name.endswith("_r") and name in direct and name not in names:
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
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    total = registered = stored = 0
    with args.out.open("w", newline="") as file:
        writer = csv.writer(file, delimiter="\t")
        writer.writerow(["skeleton", "source", "clip", "build"])
        for creature in clips.creatures():
            names = sources(creature)
            counts = Counter()
            for key, variants in sorted(names.items()):
                complete = True
                for variant in variants:
                    status = state(creature, variant)
                    writer.writerow([creature, key, variant, status])
                    counts[status] += 1
                    complete &= status == "candidate"
                registered += int(complete)
            total += len(names)
            stored += sum(counts.values())
            print(creature, len(names), "sources", dict(sorted(counts.items())))
        extras = clips.compendium_names() - {name for group in sources(clips.HUMAN).values() for name in group}
        for name in sorted(extras):
            writer.writerow([clips.HUMAN, "(example)", name, state(clips.HUMAN, name)])
    print(f"{registered}/{total} sources have current candidate records for all variants, {stored} clips, {len(extras)} separate examples")
    print("This inventory does not establish playback, contact, visual or game acceptance.")
    return 0 if registered == total else 1


if __name__ == "__main__":
    sys.exit(main())
