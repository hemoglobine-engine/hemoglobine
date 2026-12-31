"""Rows U: undo, redo, saving and loading."""
import json
import os
import stat
import time

from .bench import EDITOR, Wrong, row, value_of
from .session import Broken, Refused


def three_edits(bench, name, body, edits):
    """The bytes after no edit and after each one. Every edit is one step."""
    seen, steps = [bench.bytes(name, body)], [bench.settle()["undo_steps"]]
    for edit in edits:
        edit()
        seen.append(bench.bytes(name, body))
        steps.append(bench.settle()["undo_steps"])
    if len(set(seen)) != len(seen):
        raise Wrong(f"an edit changed no byte, {len(set(seen))} different files after {len(edits)} edits")
    if [b - a for a, b in zip(steps, steps[1:])] != [1] * len(edits):
        raise Wrong(f"undo steps are {steps}, one for each edit is wanted")
    return seen


def back_and_forth(bench, name, body, seen, redo_edit):
    for k in reversed(range(len(seen) - 1)):
        bench.undo(name)
        if bench.bytes(name, body) != seen[k]:
            raise Wrong(f"undo to state {k} gives other bytes")
    for k in range(1, len(seen)):
        bench.do("animation_redo", name)
        if bench.bytes(name, body) != seen[k]:
            raise Wrong(f"redo to state {k} gives other bytes")
    bench.undo(name)
    redo_edit()
    left = bench.settle()["redo_steps"]
    if left or not bench.editor.refusal("animation_redo", name):
        raise Wrong(f"a new edit after an undo leaves {left} redo steps")


@row("U1", "history", EDITOR)
def three_and_three(bench):
    name = bench.add("u1")
    def move():
        bench.select(name, "hand_l", "move", "world")
        bench.move(name, "z=-0.06")
    def turn():
        bench.select(name, "upperarm_r", "turn", "local")
        bench.turn(name, "side=12")
    def hips():
        bench.select(name, "pelvis", "move", "world")
        bench.move(name, "y=-0.03")
    seen = three_edits(bench, name, "humanoid", (move, turn, hips))
    back_and_forth(bench, name, "humanoid", seen, turn)
    return "3 edits, 3 undos, 3 redos with the same bytes, a new edit cuts the redo", "one step for each drag, bytes exact"


@row("U2", "history", EDITOR)
def no_step_for_a_blocked_pull(bench):
    name = bench.add("u2")
    told = []
    # The neck: nothing is near the head on this way, so the end of the range comes before any contact.
    bench.select(name, "neck", "turn", "local")
    bench.turn(name, "twist=200")
    before, steps = bench.bytes(name), bench.settle()["undo_steps"]
    state = bench.turn(name, "twist=10")
    if state["blocked_by"] != "limit" or state["undo_steps"] != steps or bench.bytes(name) != before:
        raise Wrong(f"at the limit: blocked by '{state['blocked_by']}', {state['undo_steps'] - steps} new steps, {'the same' if bench.bytes(name) == before else 'other'} bytes")
    told.append(f"limit: '{state['blocked_reason']}'")
    bench.do("animation_joint", name, "lowerarm_l.flex=70")
    bench.settle()
    bench.select(name, "hand_l", "move", "world")
    bench.move(name, "x=0.4")
    before, steps = bench.bytes(name), bench.settle()["undo_steps"]
    state = bench.move(name, "x=0.2")
    if state["blocked_by"] != "contact" or state["undo_steps"] != steps or bench.bytes(name) != before:
        raise Wrong(f"at a contact: blocked by '{state['blocked_by']}', {state['undo_steps'] - steps} new steps, {'the same' if bench.bytes(name) == before else 'other'} bytes")
    told.append(f"contact: '{state['blocked_reason']}'")
    return "no step and the same bytes. " + ", ".join(told), "no step"


@row("U3", "history", EDITOR)
def every_kind_of_edit(bench):
    told = []
    name = bench.add("u3")
    def turn(joint, text):
        def own():
            bench.select(name, joint, "turn", "local")
            bench.turn(name, text)
        return own
    # A turn of a joint, a joint that only `joints` holds, and the shape of a scene thing that another program wrote.
    edits = (turn("upperarm_l", "side=15"), turn("head", "side=6"), turn("clavicle_l", "side=8"))
    seen = three_edits(bench, name, "humanoid", edits)
    back_and_forth(bench, name, "humanoid", seen, edits[0])
    told.append("joint turns and `joints`" if b'"joints"' in seen[2] or b'"joints"' in seen[-1] else "joint turns (no edit wrote `joints`)")
    if '`joints`' not in told[0] or "no edit" in told[0]:
        bench.note("the head's side wrote no `joints` field: see the table of design 1")
    before = bench.source(name)
    bench.rewrite(name, lambda data: data.update(scene=[{"name": "bar", "at": [0.0, 1.0, -0.9], "points": [], "shapes": [{"from": [-0.3, 0, 0], "to": [0.3, 0, 0], "radius": 0.02}]}]))
    if not bench.source(name).get("scene"):
        raise Wrong("the scene shape is lost after the editor read the file")
    bench.undo(name)
    undone = bench.source(name)
    bench.do("animation_redo", name)
    redone = bench.source(name)
    if undone["keys"] != before["keys"] or redone["keys"] != before["keys"]:
        raise Wrong("undo or redo of a scene shape changes the keys")
    told.append(f"scene shape: undo leaves {len(undone.get('scene', []))}, redo {len(redone.get('scene', []))}")
    if undone.get("scene") or not redone.get("scene"):
        raise Wrong("the shape of a scene thing does not follow undo and redo: " + told[-1])
    dog = bench.add("u3dog", key=0, body="dog")
    joints = [j for j in bench.rig("dog").handles() if "flex" in bench.rig("dog").handle_axes(j) and j in bench.rig("dog").index][1:4]
    def dog_turn(joint):
        def own():
            state = bench.select(dog, joint, "turn", "local")
            low, high = bench.rig("dog").handle_range(joint, "flex")
            x = value_of(state, "flex")
            bench.turn(dog, f"flex={3 if x + 3 <= high else -3}")
        return own
    edits = [dog_turn(joint) for joint in joints]
    seen = three_edits(bench, dog, "dog", edits)
    back_and_forth(bench, dog, "dog", seen, edits[0])
    told.append(f"dog {', '.join(joints)}")
    return "; ".join(told), "as U1 for each"


@row("U4", "history", EDITOR)
def saved_is_what_is_shown(bench):
    name = bench.add("u4")
    bench.do("animation_value", name, "bend=7.5")
    end, waited = time.monotonic() + 20, False
    while time.monotonic() < end:
        state = bench.editor.animation()
        waited |= state["unsaved"]
        if not state["unsaved"]:
            break
        time.sleep(0.02)
    if state["unsaved"]:
        raise Wrong("unsaved stays true for 20 s")
    shown = next(own["value"] for own in state["values"] if own["key"] == "bend")
    bend = json.loads(bench.path(name).read_text())["keys"][1]["body"]["bend"]
    if bend != 7.5 or shown != 7.5:
        raise Wrong(f"the file has bend {bend}, the editor shows {shown}")
    if not waited:
        bench.note("unsaved was false in every state that was read: the file was written before the first read")
    return f"unsaved {'true, then ' if waited else ''}false, the file has bend {bend} as the editor", "the file equals the source in the editor"


@row("U5", "restart", EDITOR)
def a_new_editor(bench):
    name = bench.add("u5")
    bench.do("animation_joint", name, "upperarm_l.side=30")
    bench.settle()
    bench.select(name, "hand_l")
    before = bench.bytes(name)
    lessons = bench.assets / "animation/lessons"
    approved = {path.name: path.read_bytes() for path in lessons.glob("*.json")} if lessons.is_dir() else {}
    bench.editor.quit()
    bench.editor.start()
    bench.editor.open_animation("humanoid")
    bench.do("animation", name)
    state = bench.settle()
    after = {path.name: path.read_bytes() for path in lessons.glob("*.json")} if lessons.is_dir() else {}
    other = [own for own in approved if approved[own] != after.get(own)]
    if bench.path(name).read_bytes() != before or state["selected"] or state["chosen_keyframe"] or other or state["status"] == "Approved":
        raise Wrong(f"{'the same' if bench.path(name).read_bytes() == before else 'other'} bytes, selected '{state['selected']}', keyframe {state['chosen_keyframe']}, changed lessons {other}")
    return f"same bytes, nothing selected, {len(approved)} records of approvals untouched", "the same"


@row("U6", "restart", EDITOR)
def a_file_that_cannot_be_written(bench):
    name = bench.add("u6")
    path = bench.path(name)
    before, folder = path.read_bytes(), path.parent
    old_file, old_folder = stat.S_IMODE(path.stat().st_mode), stat.S_IMODE(folder.stat().st_mode)
    os.chmod(path, 0o444)
    os.chmod(folder, 0o555)  # the editor writes a new file and moves it into place, so the folder counts
    try:
        bench.do("animation_value", name, "bend=9")
        time.sleep(1.5)  # five times the 0.3 s after which it saves
        whole = bench.editor.state()
        state = whole["animation"]
        said = " ".join([str(whole.get("problems")), str(whole.get("notice")), str(state.get("save_problem")), state["message"]])
        shown = next(own["value"] for own in state["values"] if own["key"] == "bend")
        # Another folder would lose the edit. An editor without a window has nobody to ask, so it must refuse or name the question.
        try:
            bench.editor.ask("open_folder", folder=str(bench.root / "samples/room"))
            left = bench.editor.state()
            question, kept = left.get("question", ""), (left.get("animation") or {}).get("clip") == name
        except Refused as problem:
            question, kept = str(problem), True
    finally:
        os.chmod(folder, old_folder)
        os.chmod(path, old_file)
    if path.read_bytes() != before and not state["unsaved"]:
        raise Broken("the file could be written although it was read-only")
    if shown != 9 or not state["unsaved"] or name not in said:
        raise Wrong(f"bend is {shown}, unsaved {state['unsaved']}, and Problems says: {said[:200]}")
    if not question or not kept:
        raise Wrong("another folder opens without a question, and the edit is lost")
    bench.note("MOUSE: the question of a window that a person closes is part of the pointer rows")
    return f"the edit stays, '{(state.get('save_problem') or said).strip()[:120]}', the question: '{question}'", "the edit stays in memory, Problems says so, the window asks"


@row("U7", "history", EDITOR)
def an_old_file(bench):
    """A source as the engine has them, with none of the new fields, opened and left alone."""
    name = bench.add("u7")
    source = next(path for path in sorted((bench.assets if bench.is_dwar else bench.stage.engine).glob("animation/clips/*.json")) if '"keys"' in path.read_text() and "joints" not in path.read_text())
    text = source.read_text().replace(f'"name": "{source.stem}"', f'"name": "{name}"', 1)
    before = bench.settle()["undo_steps"]
    bench.path(name).write_text(text)
    bench.editor.wait(lambda s: s["undo_steps"] > before, "reading of the old file", 20.0)
    bench.settle()
    bench.key(name, 1)
    bench.select(name, "hand_l", "turn")
    bench.do("animation", name)
    time.sleep(1.0)  # three times the 0.3 s after which it saves
    if bench.path(name).read_text() != text:
        raise Wrong(f"the copy of {source.name} has other bytes after it was only opened")
    bench.do("animation_value", name, "bend=3")
    bench.undo(name)
    after = bench.path(name).read_text()
    if any(word in after for word in ('"joints"', '"shapes"')):
        raise Wrong("an edit and its undo write a new field that the file did not have")
    return f"a copy of {source.name} keeps its {len(text)} bytes" + ("" if after == text else ", an edit with its undo writes the key in the style of the editor"), "the same bytes"
