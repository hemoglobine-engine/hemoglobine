"""Rows L: every range comes from the skeleton file, and no pose outside of it is shown, saved, replayed or given to the game."""
import json
import math
import re
import time

from . import plant, shapes
from .axes import TURN_SLACK, expected_turn
from .bench import EDITOR, INDEPENDENT, MIXED, Wrong, brief, fault_named, near, row, value_of
from .replay import KNEE_OUT, Replay
from .rig import AXES
from .session import ROOT, Broken, Refused

# The lines of `80438a32` that typed a range of a joint a second time (plan 28, "Current state", Typed duplicates).
TYPED = {
    "apps/game_editor/panels/animation/draw.blood": [r"\.Bend, title: \"Spine bend\", min: -60\.0, max: 90\.0", r"\.Twist, title: \"Twist\", min: -60\.0, max: 60\.0", r"\.Side, title: \"Side bend\", min: -45\.0, max: 45\.0"],
    "modules/characters/authoring/edit.blood": [r"clamp\(value, -60\.0, 90\.0\)", r"\.Twist => .*clamp\(value, -60\.0, 60\.0\)", r"\.Side => .*clamp\(value, -45\.0, 45\.0\)"],
    "modules/characters/locomotion/crawl.blood": [r"MAX_THIGH_FLEX: f32 = 125", r"MIN_THIGH_FLEX: f32 = -25", r"MAX_THIGH_SIDE: f32 = 45"],
    "modules/characters/locomotion/limb_ik.blood": [r"MAX_FOOT_OUT: f32 = 30", r"MAX_FOOT_IN: f32 = 20"],
}
STAYS = "MAX_KNEE_OUT 52 (no rig field), the wrist strain of USE-3 (compendium_hand/wrist.blood), animation_check/motion.blood, gaze.blood"


@row("L1", "limits", INDEPENDENT)
def nothing_typed(bench):
    found = []
    for file, patterns in TYPED.items():
        text = (ROOT / file).read_text()
        found += [f"{file}:{text[:match.start()].count(chr(10)) + 1}" for pattern in patterns for match in re.finditer(pattern, text)]
    bench.add("l1")
    shown = {own["key"]: (own["min"], own["max"]) for own in bench.editor.animation()["values"]}
    wanted = {"bend": bench.rig().handle_range("spine", "flex"), "side": bench.rig().handle_range("spine", "side"), "twist": bench.rig().handle_range("spine", "twist")}
    wrong = [f"{key} {shown.get(key)} and not {own}" for key, own in wanted.items() if key not in shown or max(abs(a - b) for a, b in zip(shown[key], own)) > 0.01]
    if found or wrong:
        raise Wrong(f"typed ranges at {', '.join(found) or 'no place'}. Sliders: {', '.join(wrong) or 'right'}")
    bench.note(f"Stays typed: {STAYS}")
    return "no typed range in " + f"{len(TYPED)} files, sliders " + ", ".join(f"{key} {low:g}..{high:g}" for key, (low, high) in shown.items() if key in wanted), "the sums of the spine: -32..64, +-35, +-35"


def clear_arm(bench, name, joint):
    """An arm away from the trunk and a leg off the ground, so that a joint can reach its end before the body touches itself. Only with typed angles."""
    side = joint[-1] if joint[-2:] in ("_l", "_r") else ""
    if side and bench.rig().bones[bench.rig().index[joint]].group in ("hand", "fingers", "lower_arm"):
        for text in (f"upperarm_{side}.side=60", f"lowerarm_{side}.flex=40"):
            if not joint.startswith(text.split(".")[0]):
                bench.do("animation_joint", name, text)
                bench.settle()


@row("L3", "ends", MIXED, parts=3)
def stop_at_every_end(bench):
    name = bench.add("l3")
    bad, reached, contacts, told, unmeasured = [], 0, [], [], 0
    for joint in bench.mine(bench.rig().handles()):
        if joint == "pelvis":
            bench.note("pelvis: its range is no limit of a joint, 170 degrees and more")
            continue
        steps = bench.editor.animation()["undo_steps"]
        clear_arm(bench, name, joint)
        for axis in bench.rig().handle_axes(joint):
            for end in (0, 1):
                state = bench.select(name, joint, "turn", "local")
                edge = bench.rig().handle_range(joint, axis)
                by = edge[end] - value_of(state, axis) + (10.0 if end else -10.0)
                wanted, _, _ = expected_turn(bench, joint, state, axis, by)
                try:
                    after = bench.turn(name, f"{axis}={by:.3f}")
                except Refused as problem:
                    bad.append(f"{joint}.{axis}: refused, {problem}")
                    continue
                got = value_of(after, axis)
                if after["blocked_by"] == "contact":
                    contacts.append(f"{joint}.{axis} at {got:.1f}: {after['blocked_reason']}")
                    touching = is_touching(bench, name)
                    unmeasured += touching is None
                    if not edge[0] - TURN_SLACK <= got <= edge[1] + TURN_SLACK or touching is False:
                        bad.append(f"{joint}.{axis} says contact at {got:.1f}, and no shapes touch")
                elif not near(got, wanted, TURN_SLACK) or after["blocked_by"] != "limit":
                    bad.append(f"{joint}.{axis}: {got:.2f} and not {wanted:.2f}, blocked by '{after['blocked_by']}'")
                else:
                    reached += 1
                    if joint in ("foot_l", "calf_l", "lowerarm_l"):
                        told.append(f"{joint}.{axis} {got:.1f}")
                if after["undo_steps"] > state["undo_steps"]:
                    bench.undo(name)
        now = bench.editor.animation()["undo_steps"]
        if now > steps:
            bench.undo(name, now - steps)
    for own in contacts:
        bench.note("stopped by a contact first: " + own)
    if bad:
        raise Wrong(f"{len(bad)} ends are wrong, {reached} right. " + " | ".join(bad[:12]))
    return f"{reached} ends reached, {len(contacts)} stopped at a contact first ({unmeasured} of them only by the word of the engine). {', '.join(told)}", "the end of the range +- 0.1, blocked_by limit"


def is_touching(bench, name, slack=0.006):
    """Whether two capsules of the present key lie nearer than the distance that the solver keeps (4 mm, `margin` of ik.Problem) and 2 mm for the
    write resolution. None when nobody but the engine can say it: a body without a table of its shapes, or a clip that has no solved file."""
    if not bench.has_shapes():
        return None
    state = bench.settle()
    try:
        clip = bench.solved(name)
    except (Broken, Refused):
        return None
    rig = bench.rig()
    pose = rig.pose(*clip.at(state["seconds"]))
    ends = [(c.layer, c, shapes.ends(rig, c, pose)) for c in rig.capsules]
    pairs = {frozenset(pair) for pair in rig.collide}
    # The ground is no row of the matrix. A foot that turns at its ankle meets it before anything else.
    if re.search(r"\bground\b", state["blocked_reason"]) and min(min(p[1] - r for p, r in zip(own, (c.ra, c.rb))) for _, c, own in ends) < slack:
        return True
    return any(shapes.depth(a[1], a[2], b[1], b[2]) > -slack for i, a in enumerate(ends) for b in ends[:i] if a[0] != b[0] and frozenset((a[0], b[0])) in pairs)


@row("L4", "limits", MIXED)
def inside_the_cone(bench):
    name = bench.add("l4")
    rig, worst, bad, count = bench.rig(), (0.0, ""), [], 0
    joints = [j for j in rig.handles() if {"flex", "side"} <= set(rig.handle_axes(j)) and j != "pelvis" and not j.endswith("_r")]
    for joint in joints:
        for ends in ((1, 1), (0, 0)):
            steps = bench.editor.animation()["undo_steps"]
            for axis, end in zip(("flex", "side"), ends):
                state = bench.select(name, joint, "turn", "local")
                edge = rig.handle_range(joint, axis)
                bench.turn(name, f"{axis}={edge[end] - value_of(state, axis) + (10.0 if end else -10.0):.3f}")
            state = bench.settle()
            share = 0.0
            for axis in ("flex", "side"):
                low, high = rig.handle_range(joint, axis)
                x = value_of(state, axis)
                share += (x / (high if x >= 0 else -low)) ** 2 if (high if x >= 0 else -low) > 0 else 0.0
            count += 1
            worst = max(worst, (share, joint))
            # The fields hold 0.1 degrees, and half of that at the edge is this much of the smallest swing of the joint.
            smallest = min(abs(e) for axis in ("flex", "side") for e in rig.handle_range(joint, axis) if abs(e) > 0)
            if share > 1.0 + 2 * 0.05 / smallest:
                bad.append(f"{joint} {share:.4f}")
            if state["undo_steps"] > steps:
                bench.undo(name, state["undo_steps"] - steps)
    if bad:
        raise Wrong(f"{len(bad)} of {count} corners lie outside: {', '.join(bad)}")
    return f"{count} corners of {len(joints)} joints, the farthest is {worst[0]:.4f} at {worst[1]}", "at most 1, and half of the write resolution"


@row("L5", "gates", MIXED)
def limit_gate(bench):
    rig = bench.rig()
    name = bench.add("l5")
    clean = bench.solved(name)
    state = bench.judge(plant.copy_of(clean), "l5clean")
    own = Replay(rig, clean).limits()
    if own or [f for f in state["faults"] if f["kind"] == "limit"]:
        raise Wrong(f"the clean clip has faults. Python: {brief(own)}. Engine: {brief(state['faults'])}")
    cases = {"ankle": lambda c: plant.ankle(rig, c), "hinge": lambda c: plant.past(rig, c, "lowerarm_l.flex"), "twist": lambda c: plant.past(rig, c, "upperarm_l.twist"), "cone": lambda c: plant.cone(rig, c, "clavicle_l"), "cone_twist": lambda c: plant.cone(rig, c, "thigh_l")}
    bad, told = [], []
    for case, fault in cases.items():
        copy = plant.copy_of(clean)
        kind, names, at, value = fault(copy)
        seen = Replay(rig, copy).limits()
        state = bench.judge(copy, f"l5{case}")
        found = fault_named(state["faults"], kind, names, at)
        if not fault_named(seen, kind, names, at):
            bad.append(f"{case}: the driver did not plant it")
        elif not found:
            bad.append(f"{case}: the gate says {brief(state['faults'])}")
        else:
            told.append(f"{case} {found['what']} {found['value']:.1f}/{found['limit']:.1f} at {found['time']:.3f} s")
            if case == "ankle" and not (near(found["value"] - found["limit"], 3.5, 0.05) and "foot_l.flex" in found["what"]):
                bad.append(f"ankle: {found['what']} is {found['value'] - found['limit']:.2f} over and not foot_l.flex by 3.5")
    if bad:
        raise Wrong(" | ".join(bad))
    return "clean 0 faults, " + ", ".join(told), "clean 0, each planted excess FAIL with its joint and time, foot_l.flex by 3.5"


@row("L6", "limits", INDEPENDENT)
def between_two_corners(bench):
    name = bench.add("l6")
    rig, told = bench.rig(), []
    for joint in ("upperarm_l", "hand_l"):
        for key, end in ((1, 1), (2, 0)):
            bench.key(name, key)
            for axis in ("flex", "side"):
                state = bench.select(name, joint, "turn", "local")
                bench.turn(name, f"{axis}={(rig.handle_range(joint, axis)[end] - value_of(state, axis)) * 0.95:.3f}")
        replay = Replay(rig, bench.solved(name))
        faults, (share, bone) = replay.limits(), replay.farthest_swing()
        if faults:
            raise Wrong(f"{joint}: {brief(faults)}")
        told.append(f"{joint}: {len(replay.times)} poses, farthest swing {share:.4f} of a cone at {bone}")
    return "; ".join(told), "every pose of the 240 Hz replay is legal"


@row("L7", "preview", INDEPENDENT)
def preview_is_the_game(bench):
    name = bench.add("l7")
    for text in ("upperarm_l.side=35", "lowerarm_l.flex=70", "spine.twist=12"):
        bench.do("animation_joint", name, text)
        bench.settle()
    clip = bench.solved(name)
    rig, worst = bench.rig(), (0.0, "", 0.0)
    joints = [j for j in rig.handles() if j not in ("pelvis",) and not re.search(r"(index|middle|ring|pinky)", j)]
    for i in range(100):
        joint, moment = joints[i % len(joints)], round(clip.duration * i / 99, 5)
        bench.do("animation_time", name, str(moment))
        bench.do("animation_select", name, joint)
        end = time.monotonic() + 10
        while True:
            state = bench.editor.animation()
            angles, _ = clip.at(state["seconds"])
            miss = 0.0
            for own in state["joint"]["axes"]:
                k = AXES.index(own["axis"])
                wanted = sum(angles[rig.bones[b].dofs[k]] for b in rig.handle_bones(joint) if rig.bones[b].dofs[k] >= 0)
                miss = max(miss, abs(math.radians(own["value"]) - wanted))
            # The pose follows the time with the next frame of the window, so a miss counts only when it stays.
            if miss <= 1e-4 or time.monotonic() > end:
                break
            time.sleep(0.05)
        worst = max(worst, (miss, joint, moment))
    if worst[0] > 1e-4:
        raise Wrong(f"{worst[0]:.6f} rad at {worst[1]}, {worst[2]} s")
    return f"100 times, at most {worst[0]:.2e} rad ({worst[1]} at {worst[2]} s)", "within 1e-4 rad"


@row("L8", "gates", EDITOR)
def no_fault_for_the_game(bench):
    """The neck leans 30 degrees to the side in the file, where 18 is the limit. No foot moves by that and nothing touches. Both arms swing a little, or
    the gate of the frozen limbs would name them first."""
    name = bench.add("l8")
    bench.rewrite(name, lambda data: data["keys"][-1].update(joints=[{"dof": dof, "degrees": degrees} for dof, degrees in (("neck_01.side", 30), ("upperarm_l.flex", 12), ("upperarm_r.flex", 12))]))
    state = bench.settle()
    refused = bench.editor.refusal("animation_publish", name)
    given = bench.built(name).exists()
    if not refused or given or state["can_publish"]:
        raise Wrong(f"publish says '{refused or 'done'}', can_publish is {state['can_publish']}, the file of the game is {'there' if given else 'not there'}")
    if not (re.search(r"neck", refused, re.I) and re.search(r"limit|range|past", refused, re.I)):
        raise Wrong(f"the refusal does not name the neck and its limit: '{refused}'. The state says {[state['error'], *state['issues'], *(f['text'] for f in state['faults'])][:4]}")
    return f"refused: '{refused}'", "refused, with the fault in the sentence"


@row("L9", "gates", MIXED)
def illegal_file(bench):
    name = bench.add("l9")
    bench.rewrite(name, lambda data: data["keys"][-1].update(joints=[{"dof": "foot_l.flex", "degrees": plant.ANKLE}]))
    bench.settle()
    bench.key(name, 2)
    state = bench.select(name, "foot_l", "turn", "local")
    shown = value_of(state, "flex")
    lines = [state["error"], *state["issues"], *(f["text"] for f in state["faults"])]
    # The ankle by either name together with its limit. That a toe misses its place because of the ankle says nothing about the file.
    named = [line for line in lines if re.search(r"foot_l\.flex|left ankle", line, re.I) and re.search(r"limit|range", line, re.I)]
    if shown > bench.rig().handle_range("foot_l", "flex")[1] + TURN_SLACK:
        raise Wrong(f"the stage shows {shown:.1f} degrees")
    if not named:
        raise Wrong(f"it shows {shown:.1f} degrees, and Problems does not say that the ankle of the file is past its limit: {lines[:3]}")
    return f"shows {shown:.1f} degrees, Problems: '{named[0]}'", "a legal pose and a line in Problems"


@row("L10", "gates", MIXED)
def knees(bench):
    rig = bench.rig()
    name = bench.add("l10")
    clean = bench.solved(name)
    copy = plant.copy_of(clean)
    kind, names, at, value = plant.knee(rig, copy)
    out = Replay(rig, copy).knees_out()["l"]
    state = bench.judge(copy, "l10knee")
    found = fault_named(state["faults"], kind, names, at)
    if not near(out[0], plant.KNEE_OUT, 0.1) or not found or not near(found["value"], out[0], 0.5):
        raise Wrong(f"planted {out[0]:.1f} degrees, the gate says {brief(state['faults'])}")
    for bend in stance(bench, name):
        bench.note(bend)
    return f"{found['what']} {found['value']:.1f}/{found['limit']:.0f} at {found['time']:.3f} s. Stance bend: {'; '.join(bench.notes)}", f"FAIL above {KNEE_OUT:.0f} degrees, and the bend of each contact beside the gait table"


def stance(bench, name):
    """The bend of the knee over each contact, beside the row of the walk in tables/human.json."""
    clip = bench.solved(name)
    replay, rig = Replay(bench.rig(), clip), bench.rig()
    table = json.loads((ROOT / "docs/animation-compendium/tables/human.json").read_text())
    curve = table["walk_1"]["curves"]["knee_flexion"]["mean"]
    stands = curve[:int(len(curve) * 0.6)]  # GAIT table: a foot stands for about 60 % of the cycle
    walk = f"walk_1 {min(stands):.0f}..{max(stands):.0f}"
    for contact in clip.head["contacts"]:
        d = rig.dof[f"calf_{'lr'[contact['foot']]}.flex"]
        own = [math.degrees(a[d]) for t, (a, _) in zip(replay.times, replay.angles) if contact["from"] <= t <= contact["to"]]
        yield f"foot_{'lr'[contact['foot']]} {contact['from']:.2f}..{contact['to']:.2f} s {min(own):.1f}..{max(own):.1f} degrees, book {walk}"
