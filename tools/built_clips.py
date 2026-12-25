"""Finds built clips that are not made from their present sources, and counts those with an open hold. modules.py runs it."""
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
HUMAN = "humanoid"


def names_in(file, kind):
    return {own["name"] for own in json.loads(file.read_text())[kind]} if file.exists() else set()


# Must match source_files in samples/studio/clip_sources.blood.
def source_files(creature, name):
    folder = "animation" if creature == HUMAN else f"animation/{creature}"
    keyed = f"{folder}/clips/{name}.json"
    is_keyed = (ASSETS / keyed).exists()
    has_steps = not is_keyed and name in names_in(ASSETS / folder / "steps.json", "steps")
    files = [f"{folder}/steps.json"] if has_steps else []
    files += [keyed if is_keyed else f"{folder}/gaits.json", f"{folder}/style.json", "gestures.json", f"skeletons/{creature}.json"]
    if body := json.loads((ASSETS / f"skeletons/{creature}.json").read_text()).get("body"):
        files.append(f"skeletons/{body}")
    if creature != HUMAN or not is_keyed:
        return files
    lesson = f"animation/lessons/{name}.json"
    if (ASSETS / lesson).exists():
        files.append(lesson)
    text = (ASSETS / keyed).read_text()
    if '"pose"' in text:
        files.append("animation/arm_poses.json")
    props = sorted(path.stem for path in (ASSETS / "props").glob("*.json"))
    held = [f"props/{prop}.json" for prop in props if f'"{prop}"' in text or f'"{prop}.' in text]
    has_butt = any('"kind": "butt"' in (ASSETS / prop).read_text() for prop in held)
    return files + held + ([f"skeletons/{creature}.sites.json"] if has_butt else [])


# Must match speed_name in modules/characters/authoring/gait_speeds.blood.
def speed_name(gait, speed):
    return f"{gait}_{float(speed)!r}".removesuffix(".0").replace(".", "_")


def gait_clips(gait):
    speeds = gait.get("speeds", [])
    return [gait["name"], *(speed_name(gait["name"], speed) for speed in speeds[1:])]


def record(creature, name, clip, verdict):
    whole = hashlib.sha256()
    for file in source_files(creature, name):
        whole.update(file.encode() + hashlib.sha256((ASSETS / file).read_bytes()).digest())
    return f"{whole.hexdigest()} {hashlib.sha256(clip).hexdigest()} {verdict}\n"


def folder_of(creature):
    return ASSETS / "animation" if creature == HUMAN else ASSETS / "animation" / creature


def creatures():
    return [HUMAN] + sorted(path.parent.name for path in ASSETS.glob("animation/*/style.json"))


def without_records():
    return [creature for creature in creatures() if not any((folder_of(creature) / "built").glob("*.sources"))]


def faults():
    out = []
    unknown = without_records()
    for creature in creatures():
        if creature in unknown:
            continue
        folder = folder_of(creature)
        sources = {path.stem for path in (folder / "clips").glob("*.json")}
        gaits = folder / "gaits.json"
        if gaits.exists():
            sources |= {name for gait in json.loads(gaits.read_text())["gaits"] for name in gait_clips(gait)}
        sources |= names_in(folder / "steps.json", "steps")
        built = {path.stem for path in (folder / "built").glob("*.clip")}
        option = "" if creature == HUMAN else f" --creature {creature}"
        for name in sorted(sources | built):
            where = f"{(folder / 'built' / name).relative_to(ROOT)}.clip"
            if name not in sources:
                out.append(f"{where}: it has no source")
            elif name not in built:
                out.append(f"{where}: it was never built. samples/studio/run.sh build {name}{option}")
            else:
                clip = folder / "built" / f"{name}.clip"
                stored = clip.with_suffix(".sources")
                if not stored.exists() or stored.read_text() not in [record(creature, name, clip.read_bytes(), verdict) for verdict in ("solved", "open")]:
                    out.append(f"{where}: it is not made from its present sources. Run samples/studio/run.sh build {name}{option}, then copy {name}.clip and {name}.sources")
    return out


# The clips that miss a hold: the build measured it and wrote it into the record.
def open_clips():
    return [f"{creature} {path.stem}" for creature in creatures() for path in sorted((folder_of(creature) / "built").glob("*.sources")) if path.read_text().endswith(" open\n")]
