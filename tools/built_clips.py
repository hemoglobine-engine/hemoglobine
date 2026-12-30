"""Finds built clips that do not fit to their records, and names those that are open, earlier or not built. modules.py runs it."""
import hashlib
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
HUMAN = "humanoid"


def names_in(file, kind):
    return {own["name"] for own in json.loads(file.read_text())[kind]} if file.exists() else set()


def compendium_names(creature=HUMAN):
    return {path.stem for path in (folder_of(creature) / "compendium").glob("*.json") if path.name != "human.json"}


def compendium_files(path, creature=HUMAN):
    source = json.loads(path.read_text())
    kinds = json.loads((ASSETS / "animation/compendium.json").read_text())
    kind = source.get("kind") if isinstance(source, dict) else None
    if not isinstance(kind, str) or kind not in kinds:
        raise ValueError(f"{path}: unknown compendium kind {kind!r}")
    entry = kinds[kind]
    props = entry.get("props", [])
    names = entry.get("names", []) + props
    numbers = entry.get("numbers", [])
    for key in source:
        if key not in ["kind", *names, *numbers] and not key.startswith("_"):
            raise ValueError(f"{path}: unknown key {key}")
    for key in names:
        if not isinstance(source.get(key), str) or not source[key].strip():
            raise ValueError(f"{path}: {key} needs a name")
        if key in props and ("/" in source[key] or "\\" in source[key]):
            raise ValueError(f"{path}: {key} must name a prop")
    for key in numbers:
        if type(source.get(key)) not in (int, float) or not math.isfinite(source[key]):
            raise ValueError(f"{path}: {key} needs a number")
    files = [path.relative_to(ASSETS).as_posix()]
    if table := entry.get("table"):
        files.append(table)
    files.extend(entry.get("files", []))
    files.extend(f"props/{source[key]}.json" for key in props)
    blocking = path.parent.parent / "clips" / path.name
    if (entry["compiler"] == "compendium_idle" or kind == "crouch" and path.stem == "crouch_idle") and blocking.exists():
        files.append(blocking.relative_to(ASSETS).as_posix())
    skeleton = f"skeletons/{creature}.json"
    files.append(skeleton)
    if body := json.loads((ASSETS / skeleton).read_text()).get("body"):
        files.append(f"skeletons/{body}")
    return files


# Must match source_files in modules/characters/clip_editor/source_record.blood.
def source_files(creature, name):
    folder = "animation" if creature == HUMAN else f"animation/{creature}"
    if name != "human" and (path := ASSETS / f"{folder}/compendium/{name}.json").exists():
        return compendium_files(path, creature)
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


# For a clip that stays although its sources have changed since.
def earlier_record(clip):
    return f"{hashlib.sha256(clip).hexdigest()} earlier\n"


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
        compendium = compendium_names(creature)
        invalid = set()
        for name in sorted(compendium):
            try:
                for file in source_files(creature, name):
                    if not (ASSETS / file).is_file():
                        raise ValueError(f"missing source {file}")
            except (OSError, ValueError) as error:
                out.append(f"{name}: {error}")
                invalid.add(name)
        if creature in unknown:
            continue
        folder = folder_of(creature)
        sources = sources_of(creature)
        built = {path.stem for path in (folder / "built").glob("*.clip")}
        option = "" if creature == HUMAN else f" --creature {creature}"
        for name in sorted(sources | built):
            where = f"{(folder / 'built' / name).relative_to(ROOT)}.clip"
            if name not in sources:
                out.append(f"{where}: it has no source")
            elif name in built and name not in invalid:
                clip = folder / "built" / f"{name}.clip"
                stored = clip.with_suffix(".sources")
                data = clip.read_bytes()
                records = [record(creature, name, data, verdict) for verdict in ("solved", "open")]
                if name not in compendium:
                    records.append(earlier_record(data))
                if not stored.exists() or stored.read_text() not in records:
                    out.append(f"{where}: it is not made from its present sources. Run samples/studio/run.sh build {name}{option}, then copy {name}.clip and {name}.sources")
    return out


def sources_of(creature):
    folder = folder_of(creature)
    gaits = folder / "gaits.json"
    out = {path.stem for path in (folder / "clips").glob("*.json")} | names_in(folder / "steps.json", "steps")
    out.update(compendium_names(creature))
    return out | ({name for gait in json.loads(gaits.read_text())["gaits"] for name in gait_clips(gait)} if gaits.exists() else set())


# "open": the build measured a hold that the body misses. "earlier": the clip is older than its sources.
def clips_with(verdict):
    return [f"{creature} {path.stem}" for creature in creatures() for path in sorted((folder_of(creature) / "built").glob("*.sources")) if path.read_text().endswith(f" {verdict}\n")]


def not_built():
    return [f"{creature} {name}" for creature in creatures() for name in sorted(sources_of(creature)) if not (folder_of(creature) / "built" / f"{name}.clip").exists()]
