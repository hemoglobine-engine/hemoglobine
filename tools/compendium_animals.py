"""Capture the animal playback inventory consumed by compendium_coverage.py."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import built_clips as clips
from compendium import STUDIO, clip_info
from compendium_coverage import digest, production, require, samples


def capture(studio, runner, out, rig, name):
    folder = out / rig
    folder.mkdir(exist_ok=True)
    clip = folder / (name + ".clip")
    source = clips.folder_of(rig) / "built" / clip.name
    data = source.read_bytes()
    require(clips.record(rig, name, data, "solved").encode() == source.with_suffix(".sources").read_bytes(),
            f"Open or stale build for {rig}/{name}")
    clip.write_bytes(data)
    info = clip_info(clip)
    trace = clip.with_suffix(".json")
    subprocess.run([runner, studio, "animal-motion", clip, trace, "--creature", rig, "--fps", "60"],
                   cwd=STUDIO, check=True)
    raw = trace.read_bytes()
    motion = json.loads(raw)
    count = samples(motion, info, f"{rig}/{name}")
    require((motion["creature"], motion["clip"]) == (rig, name) and motion["limits"] is True
            and motion["loop"] == info["loops"] and all(frame["joints"] for frame in motion["frames"]),
            f"Incomplete playback or joint limit failure for {rig}/{name}")
    return [f"{rig}/{name}", digest(data), clip, trace, count, motion["fps"], info["count"],
            motion["limits"], digest(raw)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory for clips, traces and animals.tsv")
    parser.add_argument("--runner", required=True, type=Path, help="Local command scheduler")
    parser.add_argument("--studio", type=Path, default=STUDIO / "out/studio")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        studio = shutil.copy2(args.studio, Path(tmp) / "studio")
        for rig, name in sorted(production()):
            if rig != clips.HUMAN:
                rows.append(capture(studio, args.runner.resolve(), out, rig, name))
    with (out / "animals.tsv").open("x", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow("motion clip_sha256 archive_clip archive frames fps stored_keys limits trace_sha256".split())
        writer.writerows(rows)
    print(f"{len(rows)} animal clips, {sum(r[4] for r in rows)} poses. Run the chapter 12 checks separately.")


if __name__ == "__main__":
    main()
