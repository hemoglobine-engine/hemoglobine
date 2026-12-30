"""Rows A: the selection, the axes in two spaces, and what a move and a turn write."""
import json
import math

from .bench import EDITOR, HUMAN, INDEPENDENT, MIXED, Wrong, degrees_between, near, row, value_of
from .rig import about, add, dot, length, scale, sub, times, turned, unit
from .session import Refused

WORLD = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
STEP = 0.05  # metres, no source: far more than the resolution of a field and small enough for every limb
FIELD = 0.001  # metres, authoring/edit.blood `listed` and `rounded` keep three digits of a place
ANGLE_FIELD = 0.1  # degrees, authoring/edit.blood keeps one digit of an angle
LOOK_LEVER = 0.25  # metres, authoring/edit.blood
FREE_LOOK = (0.0, 1.62, -12.0)  # metres, authoring/edit.blood: where the eyes go while no key names a target
# An arm that touches nothing keeps angles. Each of its seven big joint axes is written to 0.1 degrees, so the place of the palm is known to
# half of that at 0.6 m, and the axes add up like independent errors.
ARM_SLACK = math.radians(ANGLE_FIELD / 2) * 0.6 * math.sqrt(7)
TURN_SLACK = 0.1  # degrees, plan 28 row A6
CONTROLS = {"hand": "hand_l", "elbow": "lowerarm_l", "foot": "foot_r", "hips": "pelvis", "look": "look"}


def key_goal(source, kind, at=1):
    """The numbers of the goal that a control writes, as they count at a key: the last key up to it that names them."""
    found = {}
    for key in source["keys"][:at + 1]:
        if kind == "look" and key.get("look"):
            found = dict(zip("xyz", key["look"]["at"]))
        for own in key.get("feet", []) if kind == "foot" else []:
            if own["foot"] == "r":
                if own.get("at"):
                    found["x"], found["z"] = own["at"]
                found["y"] = own.get("lift", 0.0)
        if kind == "hips":
            found.update({name: value for name, value in (key.get("body") or {}).items() if value is not None})
        for own in key.get("hands", []) if kind in ("hand", "elbow") else []:
            if own["hand"] == "l":
                found = dict(zip("xyz", own["at"])) if own.get("at") else {}
    return found


def limb_place(bench, name, kind, moment):
    """Where a control is in the clip that the game would get."""
    rig, clip = bench.rig(), bench.solved(name)
    pose = places, turns = rig.pose(*clip.at(moment))
    if kind == "look":
        return eye_place(rig, pose)
    i = rig.index[{"hand": "hand_l", "elbow": "lowerarm_l", "foot": "foot_r", "hips": "pelvis"}[kind]]
    return places[i], turns[i]


@row("A1", "axes", EDITOR)
def selection_stays(bench):
    name = bench.add("a1")
    bench.select(name, "hand_l", "turn")
    seen = []
    for action, text in (("animation_key", "1"), ("animation_key", "2"), ("animation_value", "bend=4"), ("animation_time", "0.1"), ("animation_view", "side"), ("animation_space", "local"), ("animation_handle", "move"), ("animation_undo", "")):
        bench.do(action, "side" if action == "animation_view" else name, "" if action == "animation_view" else text)
        seen.append((action, bench.settle()["selected"]))
    lost = [action for action, own in seen if own != "hand_l"]
    after = bench.do("animation_select", name, "")["selected"]
    if lost or after:
        raise Wrong(f"selected was lost after {lost}, and after Escape it is '{after}'")
    return f"selected stays hand_l through {len(seen)} actions, then ''", "hand_l until Escape, then empty"


@row("A2", "axes", INDEPENDENT)
def handles_of_the_rig(bench):
    bench.editor.open_animation(HUMAN)
    own, wanted = bench.editor.animation()["joints"], bench.rig().handles()
    if sorted(own) != sorted(wanted):
        raise Wrong(f"{len(own)} joints, the skeleton file gives {len(wanted)}. Missing {sorted(set(wanted) - set(own))}, too many {sorted(set(own) - set(wanted))}")
    if own.count("spine") != 1 or own.count("neck") != 1:
        raise Wrong("spine and neck are not one handle each")
    return f"{len(own)} joints, spine and neck once each", f"{len(wanted)} from the skeleton file"


def move_grid(bench, local):
    """Moves each control along each axis of one space, and compares what the source holds afterwards."""
    name = bench.add("a4" if local else "a3")
    # One foot is off the ground and the hips are lowered, so that every control can go both ways.
    bench.do("animation_value", name, "crouch=0.15")
    bench.settle()
    moment = bench.editor.animation()["key_times"][1]
    bad, done = [], 0
    for kind, joint in CONTROLS.items():
        for axis in "xyz":
            bench.key(name, 2)
            bench.select(name, joint, "move", "local" if local else "world")
            before = bench.source(name)
            old = key_goal(before, kind)
            place = limb_place(bench, name, kind, moment)
            old = old or (dict(zip("xyz", FREE_LOOK)) if kind == "look" else old)
            bench.key(name, 2)
            bench.select(name, joint, "move", "local" if local else "world")
            way = turned(place[1], WORLD[axis]) if local else WORLD[axis]
            # A foot on the ground can only go up.
            amount = STEP
            try:
                reply = bench.move(name, f"{axis}={amount}")
            except Refused as problem:
                bad.append(f"{kind} {axis}: refused, {problem}")
                continue
            done += 1
            blocked = reply["blocked_by"]
            told = reply["applied"]
            wanted = [c * amount for c in way]
            goal = key_goal(bench.source(name), kind)
            miss = ""
            if blocked:
                miss = f"blocked by {blocked}: {reply['blocked_reason']}"
            elif kind == "look":
                miss = look_miss(place[0], old, goal, wanted)
            else:
                if max(abs(a - b) for a, b in zip(told, wanted)) > FIELD:
                    miss = f"applied {[round(x, 4) for x in told]} and not {[round(x, 4) for x in wanted]}"
                elif kind == "foot":
                    moved = [goal.get(c, 0.0) - old.get(c, 0.0) for c in "xyz"]
                    if max(abs(a - b) for a, b in zip(moved, wanted)) > FIELD:
                        miss = f"feet.at and lift changed by {[round(x, 4) for x in moved]} and not {[round(x, 4) for x in wanted]}"
                else:
                    now = limb_place(bench, name, kind, moment)[0]
                    moved = sub(now, place[0])
                    slack = ARM_SLACK if kind != "hips" else hips_slack()
                    if max(abs(a - b) for a, b in zip(moved, wanted)) > slack:
                        miss = f"the clip moves it by {[round(x, 4) for x in moved]} and not {[round(x, 4) for x in wanted]}, slack {slack * 1000:.1f} mm"
            if miss:
                bad.append(f"{kind} {axis}: {miss}")
            bench.undo(name)
    if bad:
        raise Wrong(f"{len(bad)} of {len(CONTROLS) * 3} moves are wrong. " + " | ".join(bad))
    return f"{done} of {len(CONTROLS) * 3} moves of {STEP * 100:.0f} cm change that axis only", "every control and axis, to the resolution of its field"


def hips_slack():
    # The crouch is written to 0.001 of the travel of a leg and the weight to 0.01 of half the way between the feet: at most 1 mm each.
    return 0.002


def eye_place(rig, pose):
    """The eye of the rig, and the turn of the head that it sits on."""
    site = next(own for own in rig.data["sites"] if own["name"] == rig.data.get("eye", "eye"))
    i = rig.index[site["bone"]]
    return add(pose[0][i], turned(pose[1][i], sub(site["at"], rig.bones[i].rest))), pose[1][i]


def look_miss(eye, old, goal, wanted):
    """The look target keeps its distance. The pull turns the way of the eyes, as if it held a stick of `LOOK_LEVER` in front of them, so what counts
    is how far the end of that stick goes along the axis and beside it."""
    if not old or not goal:
        return "the key names no look target"
    before, after = (scale(unit(sub([own[c] for c in "xyz"], eye)), LOOK_LEVER) for own in (old, goal))
    reached = scale(unit(add(before, wanted)), LOOK_LEVER)
    miss = length(sub(after, reached))
    # The target is written to 1 cm at some metres, and the head follows the eyes while the clip is solved, which moves the eye by a few millimetres.
    slack = 0.003  # no source
    return "" if miss <= slack else f"the end of the look lies {miss * 1000:.1f} mm beside its place, for a pull of {length(wanted) * 100:.0f} cm"


@row("A3", "axes", INDEPENDENT)
def move_in_the_world(bench):
    return move_grid(bench, False)


@row("A4", "axes", INDEPENDENT)
def move_along_the_bone(bench):
    return move_grid(bench, True)


@row("A5", "axes", INDEPENDENT)
def move_in_a_plane(bench):
    name = bench.add("a5")
    bench.do("animation_value", name, "crouch=0.15")
    bench.settle()
    moment, bad, done = bench.editor.animation()["key_times"][1], [], 0
    for space in ("world", "local"):
        for kind in ("hand", "foot"):
            for plane, normal in (("xy", "z"), ("yz", "x"), ("xz", "y")):
                bench.key(name, 2)
                bench.select(name, CONTROLS[kind], "move", space)
                before = limb_place(bench, name, kind, moment)
                reply = bench.move(name, f"{plane}=0.04,0.03")
                after = limb_place(bench, name, kind, moment)
                across = turned(before[1], WORLD[normal]) if space == "local" else WORLD[normal]
                out, moved = dot(sub(after[0], before[0]), across), length(sub(after[0], before[0]))
                told = dot(reply["applied"], across)
                done += 1
                if abs(out) > ARM_SLACK or abs(told) > FIELD or moved < 0.01 and not reply["blocked_by"]:
                    bad.append(f"{kind} {space} {plane}: {out * 1000:.2f} mm along {normal}, reply {told * 1000:.2f} mm, moved {moved * 1000:.1f} mm")
                bench.undo(name)
    if bad:
        raise Wrong(f"{len(bad)} of {done} planes. " + " | ".join(bad))
    return f"{done} moves in planes, none leaves its plane by more than {ARM_SLACK * 1000:.1f} mm", "no change along the normal"


def expected_turn(bench, joint, state, axis, by):
    """Where a turn ends by the skeleton file: the range of the axis, and the cone with the other swing axis as it stands."""
    low, high = bench.rig().handle_range(joint, axis)
    value = value_of(state, axis)
    if axis != "twist" and bench.rig().handle_range(joint, "side" if axis == "flex" else "flex"):
        other = "side" if axis == "flex" else "flex"
        lo, hi = bench.rig().handle_range(joint, other)
        x = value_of(state, other)
        most = hi if x >= 0 else -lo
        room = math.sqrt(max(1.0 - (x / most) ** 2, 0.0)) if most > 0 else 0.0
        low, high = low * room, high * room
    return min(max(value + by, min(low, value)), max(high, value)), low, high


@row("A6", "turns", MIXED, parts=3)
def turn_every_axis(bench):
    name = bench.add("a6")
    joints = bench.mine(bench.rig().handles())
    from .limits import is_touching  # that file takes the turns of this one
    bad, done, at_contact, unmeasured = [], 0, 0, 0
    for joint in joints:
        axes = bench.rig().handle_axes(joint)
        state = bench.select(name, joint, "turn", "local")
        shown = [own["axis"] for own in state["joint"]["axes"]]
        if shown != axes:
            bad.append(f"{joint}: rings {shown}, the file has {axes}")
            continue
        if state["joint"]["refusal"]:
            bad.append(f"{joint}: {state['joint']['refusal']}")
            continue
        for axis in axes:
            for by in (5.0, -5.0):
                before = {own: value_of(state, own) for own in axes}
                wanted, _, _ = expected_turn(bench, joint, state, axis, by)
                try:
                    after = bench.turn(name, f"{axis}={by}")
                except Refused as problem:
                    bad.append(f"{joint}.{axis} {by:+.0f}: refused, {problem}")
                    continue
                done += 1
                got = {own: value_of(after, own) for own in axes}
                if after["blocked_by"] == "contact":
                    at_contact += 1
                    touching = is_touching(bench, name)
                    unmeasured += touching is None
                    if touching is False:
                        bad.append(f"{joint}.{axis} {by:+.0f} says contact, and no shapes touch")
                    bench.note(f"{joint}.{axis} {by:+.0f} stops at a contact: {after['blocked_reason']}")
                elif not near(got[axis], wanted, TURN_SLACK) or any(not near(got[own], before[own], TURN_SLACK) for own in axes if own != axis):
                    bad.append(f"{joint}.{axis} {by:+.0f}: {got[axis]:.2f}, wanted {wanted:.2f}, others {[round(got[o] - before[o], 2) for o in axes if o != axis]}")
                if after["undo_steps"] > state["undo_steps"]:
                    bench.undo(name)
                state = bench.select(name, joint, "turn", "local")
    if bad:
        raise Wrong(f"{len(bad)} of {done} turns are wrong. " + " | ".join(bad[:12]))
    return f"{len(joints)} joints, {done} turns of 5 degrees within {TURN_SLACK}, {at_contact} of them stopped at a contact ({unmeasured} only by the word of the engine)", "that axis by 5 +- 0.1 (or to its range), the others by at most 0.1"


def bone_turn(bench, name, joint, moment):
    clip = bench.solved(name)
    return bench.rig().pose(*clip.at(moment))[1][bench.rig().index[joint]]


@row("A7", "axes", INDEPENDENT)
def turn_about_the_world(bench):
    name = bench.add("a7")
    moment = bench.editor.animation()["key_times"][1]
    # A bent arm away from the trunk has room about every axis.
    for text in ("upperarm_l.side=30", "upperarm_l.flex=20", "lowerarm_l.flex=60"):
        bench.do("animation_joint", name, text)
        bench.settle()
    bad, told = [], []
    for joint, kind in (("upperarm_l", "ball"), ("lowerarm_l", "hinge")):
        for axis, way in WORLD.items():
            bench.key(name, 2)
            state = bench.select(name, joint, "turn", "world")
            old, bytes_before = bone_turn(bench, name, joint, moment), bench.source(name)
            after = bench.turn(name, f"{axis}=10")
            new = bone_turn(bench, name, joint, moment)
            if kind == "ball":
                miss = degrees_between(new, times(about(way, math.radians(10.0)), old))
                if after["blocked_by"] not in ("", "limit") or not after["blocked_by"] and miss > 2 * TURN_SLACK:
                    bad.append(f"{joint} {axis}: {miss:.2f} degrees away, blocked by '{after['blocked_by']}'")
                told.append(f"ball {axis} {miss:.2f}")
            else:
                bone = bench.rig().bones[bench.rig().index[joint]]
                hinge = turned(old, bone.flex)
                wanted = 10.0 * dot(hinge, way)
                got = value_of(after, "flex") - value_of(state, "flex")
                rest = abs(dot(hinge, way)) < 0.999
                if not near(got, wanted, 2 * TURN_SLACK) or rest and after["blocked_by"] != "axis" and after["blocked_by"] != "limit" or rest and not after["blocked_reason"]:
                    bad.append(f"{joint} {axis}: flex by {got:.2f}, the part along the hinge is {wanted:.2f}, blocked by '{after['blocked_by']}' {after['blocked_reason']}")
                told.append(f"hinge {axis} {got:.2f}/{wanted:.2f}")
            if bench.source(name) != bytes_before:
                bench.undo(name)
    if bad:
        raise Wrong(" | ".join(bad))
    return ", ".join(told), "ball: about the axis of the world by 10 +- 0.1 for each field that is written. Hinge: only its own part, and the rest is named as blocked"


@row("A8", "axes", EDITOR)
def spaces_write_nothing(bench):
    name = bench.add("a8")
    bench.select(name, "hand_l", "turn", "world")
    before, seen = bench.bytes(name), []
    for space in ("local", "world", "local"):
        seen.append(bench.do("animation_space", name, space)["space"])
    if seen != ["local", "world", "local"] or bench.bytes(name) != before:
        raise Wrong(f"space is {seen}, the source has {'the same' if bench.bytes(name) == before else 'other'} bytes")
    return "space changes three times, the source keeps its bytes", "the same"


@row("A12", "bodies", EDITOR)
def handles_on_every_body(bench):
    missing, counts = [], []
    for body in bench.editor.open_animation()["bodies"]:
        if body == HUMAN:
            continue
        state = bench.editor.open_animation(body)
        wanted = bench.rig(body).handles()
        counts.append(f"{body} {len(state['joints'])}")
        if sorted(state["joints"]) != sorted(wanted):
            missing.append(f"{body}: {len(state['joints'])} joints, the file gives {len(wanted)}")
    if bench.is_dwar and not any(own.startswith("dog") for own in counts):
        raise Wrong(f"no dog among {counts}")
    ring, typed = bench.add("a12ring", key=0, body="dog"), None
    joint = next(name for name in bench.rig("dog").handles() if bench.rig("dog").handle_axes(name)[:1] == ["flex"] and name in bench.rig("dog").index and name != bench.rig("dog").bones[0].name)
    low, high = bench.rig("dog").handle_range(joint, "flex")
    state = bench.select(ring, joint, "turn", "local")
    start = value_of(state, "flex")
    by = 5.0 if start + 5.0 <= high else -5.0
    turned_state = bench.turn(ring, f"flex={by}")
    typed = bench.add("a12typed", key=0, body="dog")
    bench.do("animation_joint", typed, f"{joint}.flex={round(start + by, 4)}")
    bench.settle()
    a, b = (json.loads(bench.path(own, "dog").read_text())["joint_keys"] for own in (ring, typed))
    miss = max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p["values"], q["values"]))
    if missing or miss > math.radians(TURN_SLACK) or not near(value_of(turned_state, "flex"), start + by, TURN_SLACK):
        raise Wrong(f"{missing or 'every body has its handles'}. The ring on {joint} gives {value_of(turned_state, 'flex'):.3f} for {start + by:.3f}, files differ by {math.degrees(miss):.3f} degrees")
    return f"{', '.join(counts)}. {joint}.flex {by:+.0f}: ring and animation_joint differ by {math.degrees(miss):.4f} degrees", "handles on every body, the same value both ways"
