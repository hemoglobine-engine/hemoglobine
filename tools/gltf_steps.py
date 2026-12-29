# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "meshoptimizer", "shapely", "pillow"]
# ///
"""Keeps the STEP keys of a glTF skin (glTF 2.0, 3.11) in its .character, with the times and values of the file. tools/models.sh runs it.

  gltf_steps.py FILE            names the bones that switch, one line for each clip, and prints nothing for a file without them
  gltf_steps.py FILE CHARACTER  adds the keys to the character that levels.py made of this file, and prints the import report

This is a pass of its own, because a model without step keys must keep its bytes. The hash in a .body names the tools that made it,
and tools/models.sh counts this one only for a file that has such keys. docs/model_format.md, "Step keys", says how they are stored.
"""
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np

# With `python -I` the folder of the script is not on the path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import gltf_model
import model_import
from gltf_character import array, check, rest, sample

PATHS = {"translation": "position", "rotation": "rotation"}


def skeleton(f, scale):
    """The nodes that are bones, in the order of gltf_character.build, and for each the scale that its position takes there."""
    parents, wanted = {}, set()

    def visit(k, parent):
        check(k not in parents, "cycle or repeated node")
        parents[k] = parent
        for child in f.entry("nodes", k, "scene").get("children", []):
            visit(child, k)
    for top in f.entry("scenes", f.j.get("scene", 0), "character")["nodes"]:
        visit(top, None)
    for node in (f.j["nodes"][k] for k in parents):
        for k in f.entry("skins", node["skin"], "mesh")["joints"] if "skin" in node and "mesh" in node else []:
            while k is not None and k not in wanted:
                check(k in parents, "skin joint outside selected scene")
                wanted.add(k)
                k = parents[k]
    order, sizes, places = [k for k in parents if k in wanted], {None: scale}, {}
    for k in order:
        places[k] = sizes.get(parents[k], scale)
        sizes[k] = places[k] * np.mean(rest(f.j["nodes"][k])[2])
    return order, places


def step_clips(f, order, places):
    """For each clip of the character the bones that switch: (number of the bone, path, times, values)."""
    bones = {k: i for i, k in enumerate(order, 1)}  # Bone 0 is the root that turns the axes.
    clips = []
    for action in f.j.get("animations", []):
        channels = [c for c in action["channels"] if c["target"].get("node") in bones and c["target"]["path"] != "weights"]
        if not channels:
            continue  # As in gltf_character.bake: no clip.
        tracks = []
        for channel in channels:
            k, path = channel["target"]["node"], channel["target"]["path"]
            sampler = action["samplers"][channel["sampler"]]
            if path not in PATHS or sampler.get("interpolation") != "STEP":
                continue
            times = array(f, sampler["input"], "SCALAR")[:, 0].astype(float)
            check(times[0] >= 0 and np.all(np.diff(times) > 0), "invalid animation times")
            # A sample at its own key time is the key itself.
            values = sample(f, sampler, path, times, times)
            if path == "translation":
                values = values * places[k]
            else:  # TIME-5: signs continuous from key to key.
                values[1:] *= np.cumprod(np.where(np.sum(values[1:] * values[:-1], axis=1) < 0, -1, 1))[:, None]
            values = values.astype("<f4")
            check(np.isfinite(values).all(), "non-finite animation")
            # Blender writes a channel that never changes as STEP too. The poses hold it exactly, so it is no switch.
            if (values != values[0]).any():
                tracks.append((bones[k], PATHS[path], times.astype("<f4"), values))
        clips.append(sorted(tracks, key=lambda track: track[:2]))
    return clips


def cut(data, magic):
    """The JSON head after a magic of four letters, and where it ends."""
    check(data[:4] == magic, f"no {magic.decode()} block")
    end = 8 + struct.unpack_from("<I", data, 4)[0]
    return json.loads(data[8:end]), end


def add(character, clips, order, f):
    """The character with the keys after the poses of its rig, where an engine without step keys does not look."""
    head, start = cut(character, b"BCH1")
    rig, rest_of_file = character[start:start + head["rig_bytes"]], character[start + head["rig_bytes"]:]
    rig_head, end = cut(rig, b"BDC2")
    names = [f.j["nodes"][k].get("name") or f"Node {k}" for k in order]
    check([bone["name"] for bone in rig_head["bones"][1:]] == names and len(rig_head["clips"]) == len(clips), "the character comes from another file")
    check(not any("steps" in clip for clip in rig_head["clips"]), "the character has step keys already")
    keys = rig[(end + 3) // 4 * 4:]
    for clip, tracks in zip(rig_head["clips"], clips):
        if tracks:
            clip["steps"] = [dict(joint=bone, path=path, keys=len(times)) for bone, path, times, _ in tracks]
            keys += b"".join(times.tobytes() + values.tobytes() for _, _, times, values in tracks)
    text = json.dumps(rig_head, allow_nan=False).encode()
    rig = struct.pack("<4sI", b"BDC2", len(text)) + text + bytes(-len(text) % 4) + keys
    text = json.dumps(dict(head, rig_bytes=len(rig)), allow_nan=False).encode()
    report = [f"{clip['name']}: " + ", ".join(f"{rig_head['bones'][s['joint']]['name']} {s['path']} ({s['keys']} keys)" for s in clip["steps"])
              for clip in rig_head["clips"] if "steps" in clip]
    return struct.pack("<4sI", b"BCH1", len(text)) + text + rig + rest_of_file, report


def main(source, character=None):
    path = Path(source)
    f = gltf_model.File(path, path.stem)
    try:
        order, places = skeleton(f, model_import.options(model_import.read_import(path))["scale"])
        clips = step_clips(f, order, places)
        if character is None:
            for number, tracks in enumerate(clips, 1):
                if tracks:
                    print(f"{number}: " + ", ".join(f"{f.j['nodes'][order[bone - 1]].get('name')} {kind}" for bone, kind, _, _ in tracks))
            return
        out = Path(character)
        data, report = add(out.read_bytes(), clips, order, f)
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, RecursionError) as error:
        gltf_model.stop(f.model, f"invalid step keys: {error}")
    # One move, so that a stop in the middle leaves the character of levels.py.
    half = out.with_suffix(".steps")
    half.write_bytes(data)
    os.replace(half, out)
    # The import report. The editor shows it beside the files that a person reviews.
    for line in report:
        print(f"{f.model}: step keys in {line}")


main(*sys.argv[1:])
