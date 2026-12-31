"""What the editor could do before plan 28, as files that a later editor is compared with (rows A11, R1, R2, R5, R6)."""
import json
from pathlib import Path
import time

from .session import Broken, Refused, is_drawn

# What follows the clock, the load of the machine or the scripts beside this one, and says nothing about a clip.
VOLATILE = {"message", "preview_ready", "to_check", "list_offset", "list_area", "is_playing", "clip_names", "clips", "partner_seconds", "body", "bodies_drawn", "wall_shapes", "problem"}
SETTLED_SECONDS = 0.35  # clip_editor.SAVE_DELAY is 0.3 s
UNDO_SECONDS = 1.1  # clip_editor.SAME_CHANGE_SECONDS is 1 s: a later change of the same value is a step of its own

VIEWS = [
    ("animation_add", "NAME", ""), ("animation_add", "NAME", ""), ("animation_add", "Bad Name", ""), ("animation_view", "front", ""), ("animation_view", "side", ""), ("animation_view", "back", ""),
    ("animation_view", "eye", ""), ("animation_view", "quarter", ""), ("animation_view", "nothing", ""), ("animation_clothes", "", ""), ("animation_clothes", "", ""), ("animation_controls", "", ""), ("animation_controls", "", ""),
    ("animation_wall_shapes", "", ""), ("animation_wall_shapes", "", ""), ("animation_fall_marks", "", ""), ("animation_fall_marks", "", ""), ("animation_partner", "", ""), ("animation_bind", "", ""), ("animation_game", "", ""),
    ("animation_speed", "NAME", "0.25"), ("animation_speed", "NAME", "1"), ("animation_frame", "NAME", "1"), ("animation_reverse", "NAME", ""), ("animation_reverse", "NAME", ""), ("animation_time", "NAME", "0"), ("animation_joint", "NAME", "x.y"),
    ("animation_publish", "NAME", ""), ("animation_game", "", ""), ("animation_correction", "NAME", "add=upperarm_l.flex"), ("animation_gait", "NAME", "1.2"), ("animation_goal", "NAME", "seconds=1"), ("animation_apply_correction", "NAME", ""),
    ("animation_rebuild", "NAME", ""), ("animation_discard", "NAME", ""), ("animation", "nothing", ""),
]
VALUES = [
    ("animation_add", "NAME", ""), ("animation_key", "NAME", "2"), ("animation_value", "NAME", "bend=12"), ("animation_value", "NAME", "side=-6"), ("animation_value", "NAME", "twist=9"), ("animation_value", "NAME", "turn=15"), ("animation_value", "NAME", "crouch=0.2"),
    ("animation_value", "NAME", "weight=0.1"), ("animation_value", "NAME", "time=0.4"), ("animation_value", "NAME", "hold=0.2"), ("animation_value", "NAME", "bend=999"), ("animation_undo", "NAME", ""), ("animation_undo", "NAME", ""), ("animation_redo", "NAME", ""),
]
TARGETS = [
    ("animation_add", "NAME", ""), ("animation_key", "NAME", "2"), ("animation_targets", "NAME", '{"right":{"pose":"raised","gesture":"point"}}'), ("animation_targets", "NAME", '{"left":{"pose":"fists"}}'), ("animation_targets", "NAME", '{"left":{"free":true}}'),
    ("animation_targets", "NAME", '{"left":{"site":"hip_l"}}'), ("animation_targets", "NAME", '{"look":[0.4,1.2,-2]}'), ("animation_targets", "NAME", '{"look":[1]}'), ("animation_targets", "NAME", '{"none":1}'),
]
TIMES = [
    ("animation_add", "NAME", ""), ("animation_key", "NAME", "2"), ("animation_value", "NAME", "bend=10"), ("animation_key", "NAME", "extend"), ("animation_value", "NAME", "bend=0"), ("animation_time", "NAME", "0.8"), ("animation_key", "NAME", "insert"),
    ("animation_key", "NAME", "pass"), ("animation_key", "NAME", "clear"), ("animation_key", "NAME", "2"), ("animation_key", "NAME", "delete"), ("animation_key", "NAME", "1"), ("animation_key", "NAME", "delete"), ("animation_key", "NAME", "loop"), ("animation_key", "NAME", "once"), ("animation_key", "NAME", "9"),
]
CONTROLS = ("left_hand", "right_hand", "left_elbow", "right_elbow", "left_foot", "right_foot", "hips", "look")
OFFSETS = ((0.05, 0, 0), (0, 0.04, 0), (0, 0, -0.06), (0.03, 0.02, -0.04), (-0.4, 0.3, 0.2))
JOINTS = [
    ("animation_creature", "dog", ""), ("animation_add", "NAME", ""), ("animation_joint", "NAME", "AXIS4"), ("animation_joint", "NAME", "AXIS4=5"), ("animation_joint", "NAME", "AXIS5=-4"), ("animation_joint", "NAME", "AXIS0=0.05"), ("animation_joint", "NAME", "AXIS4=9999"),
    ("animation_time", "NAME", "0.5"), ("animation_joint", "NAME", "AXIS6=3"), ("animation_key", "NAME", "loop"), ("animation_key", "NAME", "once"), ("animation_key", "NAME", "extend"), ("animation_key", "NAME", "insert"), ("animation_key", "NAME", "delete"),
    ("animation_undo", "NAME", ""), ("animation_undo", "NAME", ""), ("animation_redo", "NAME", ""), ("animation_publish", "NAME", ""), ("animation_controls", "", ""), ("animation_wall_shapes", "", ""), ("animation_clothes", "", ""), ("animation_view", "side", ""),
]
RESTS = [
    ("animation_add", "idle", "rest"), ("animation_rebuild", "idle", ""), ("animation_discard", "idle", ""), ("animation_publish", "idle", ""), ("animation_correction", "idle", "add=upperarm_l.flex"),
    ("animation_correction", "idle", "degrees=3"), ("animation_correction", "idle", "from_frame=2"), ("animation_correction", "idle", "select=1"), ("animation_correction", "idle", "delete"),
    ("animation", "carry", ""), ("animation_partner", "", ""), ("animation_partner", "", ""), ("animation_time", "carry", "0.3"),
]
PLANS = [("animation_add", "crouch_idle", "rest"), ("animation_goal", "crouch_idle", "GOAL0=LESS"), ("animation_goal", "crouch_idle", "GOAL0=9999"), ("animation_rebuild", "crouch_idle", ""), ("animation_discard", "crouch_idle", "")]
GAITS = [("animation_add", "walk_f", "gait"), ("animation_gait", "walk_f", "1.2"), ("animation_publish", "walk_f", "")]
# Only a body with hooves has a gait whose speed can be set.
HOOVES = [
    ("animation_creature", "deer", ""), ("animation", "walk_f", ""), ("animation_gait", "walk_f", "FASTER"), ("animation_gait", "walk_f", "99"), ("animation_undo", "walk_f", ""), ("animation_redo", "walk_f", ""), ("animation_publish", "walk_f", ""),
]


def settled(editor, work=60.0):
    """The state when nothing works on the clip any more and two reads agree. It fails after so many seconds of work of the editor, see `Bench.settle`."""
    before, used, looked = None, editor.cpu_seconds(), time.monotonic()
    while True:
        state = editor.animation()
        gait = state.get("gait") or {}
        busy = state.get("status") in ("Checking", "Reading") or state.get("kind") in ("reading", "") or gait.get("is_solving") or gait and not gait.get("is_saved") or state.get("correction") == "saving" or not is_drawn(state)
        # The clip of an animal plays as soon as it is chosen, and the camera goes along with it.
        kept = {key: value for key, value in state.items() if key not in VOLATILE and not (state.get("is_playing") and key in ("seconds", "chosen_keyframe", "joint", "camera"))}
        if not busy and kept == before:
            return kept
        if time.monotonic() > looked + 2.0:
            looked = time.monotonic()
            if editor.cpu_seconds() - used > work:
                raise Broken(f"the editor did not settle in {work:.0f} s of work: {state.get('status')} {state.get('error')}")
        before = kept
        time.sleep(SETTLED_SECONDS if not busy else 0.1)


def sources(assets):
    """Every clip that the editor can write, as text. The files that the stage copied are the tables and one pair."""
    from .session import PAIR
    found, given = {}, {"human", *PAIR}
    for folder in ("animation/clips", "animation/compendium", "animation/dog/clips", "animation/deer/compendium", "clip_corrections"):
        for path in sorted((assets / folder).glob("*.json")) if (assets / folder).is_dir() else []:
            if path.stem not in given:
                found[f"{folder}/{path.name}"] = path.read_text()
    return found


def written(assets, seconds=1.0):
    """Waits until no file of a clip has changed for a while. The old editor does not say when it has saved, and it saves 0.3 s after a change."""
    before, since = sources(assets), time.monotonic()
    while time.monotonic() - since < seconds:  # no source, three times the delay of the save
        time.sleep(0.1)
        now = sources(assets)
        if now != before:
            before, since = now, time.monotonic()


def play(editor, assets, steps, name, told=lambda row: None):
    """Does the steps and keeps after each one the refusal, the state and the bytes of the sources of this script."""
    rows, state = [], editor.animation()
    for action, wanted, text in steps:
        wanted = wanted.replace("NAME", name)
        for number in (0, 4, 5, 6):
            if f"AXIS{number}" in text:
                text = text.replace(f"AXIS{number}", state["axes"][number])
        if text == "FASTER":
            text = str(round((state["gait"]["speed"] + state["gait"]["most"]) / 2, 2)) if state.get("gait") else "1"
        if "GOAL0" in text:
            goals = state.get("motion_goals") or []
            # A tenth less than the plan has, so that the solve has a posture near to the one that it knows. No source.
            text = text.replace("GOAL0", goals[0]["key"] if goals else "none").replace("LESS", str(round(goals[0]["value"] * 0.9, 3)) if goals else "1")
        row = {"action": action, "name": wanted, "text": text}
        try:
            editor.do(action, wanted, text)
        except Refused as problem:
            row["refusal"] = str(problem)
        else:
            if action in ("animation_value", "animation_joint") and "=" in text:
                time.sleep(UNDO_SECONDS)
        state = settled(editor)
        written(assets)
        row["state"] = state
        # The deer has its own walk, and the script with the hooves changes it.
        own = {key: value for key, value in sources(assets).items() if name in key or Path(key).stem == wanted and ("/deer/" in key) == name.endswith("hooves")}
        row["sources"] = own
        rows.append(row)
        told(row)
    return rows


def drags(editor, assets, name, controls, told=lambda row: None):
    """Row A11: each control pulled through the camera plane, as `animation_targets` does it, from the same start."""
    editor.do("animation_add", name)
    settled(editor)
    rows = []
    for control in controls:
        for offset in OFFSETS:
            editor.do("animation_key", name, "2")
            settled(editor)
            text = json.dumps({"moves": [{"control": control, "by": list(offset)}]})
            row = {"action": "animation_targets", "name": name, "text": text}
            try:
                editor.do("animation_targets", name, text)
            except Refused as problem:
                row["refusal"] = str(problem)
                rows.append(row)
                continue
            state = settled(editor)
            written(assets)
            row["status"], row["issues"] = state["status"], state["issues"]
            row["sources"] = {key: value for key, value in sources(assets).items() if name in key}
            rows.append(row)
            told(row)
            editor.do("animation_undo", name)
            settled(editor)
    return rows


def farthest(a, b):
    """The largest difference of two numbers at the same place, and infinity when anything else differs."""
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b)
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return max((farthest(x, y) for x, y in zip(a, b)), default=0.0)
    return 0.0 if a == b else float("inf")


# Places of a solved body in metres. The solver holds a place to 0.5 mm (ik.SOLVED), so two solvers may differ by that much and no more.
SOLVED_PLACES = {"fall_marks": 0.0005}


def difference(before, after):
    """What a later editor answers to the same steps with another state, refusal or byte. New fields of the state do not count."""
    found = []
    for i, (old, new) in enumerate(zip(before, after)):
        step = f"step {i + 1} {old['action']} {old['name']} {old['text']}".strip()
        for key in ("refusal", "status", "issues"):
            if old.get(key) != new.get(key):
                found.append(f"{step}: {key} was {old.get(key)!r}, is {new.get(key)!r}")
        for key, value in old.get("state", {}).items():
            if new["state"].get(key) != value and farthest(value, new["state"].get(key)) > SOLVED_PLACES.get(key, 0.0):
                found.append(f"{step}: state {key} was {value!r}, is {new['state'].get(key)!r}")
        for file, text in old.get("sources", {}).items():
            if new["sources"].get(file) != text:
                found.append(f"{step}: {file} has other bytes")
        for file in set(new.get("sources", {})) - set(old.get("sources", {})):
            found.append(f"{step}: {file} is new")
    if len(before) != len(after):
        found.append(f"{len(before)} steps before, {len(after)} after")
    return found


# Each script has an editor of its own, so three can run at the same time.
SCRIPTS = {"views": VIEWS, "values": VALUES, "targets": TARGETS, "times": TIMES, "joints": JOINTS, "rests": RESTS, "plans": PLANS, "gaits": GAITS, "hooves": HOOVES}
DRAGS = {f"drags{i}": CONTROLS[i * 2:i * 2 + 2] for i in range(4)}


def record(editor, assets, script, told=lambda row: None):
    name = f"plan28_{script}"
    editor.warm()
    if script in DRAGS:
        return drags(editor, assets, name, DRAGS[script], told)
    return play(editor, assets, SCRIPTS[script], name, told)
