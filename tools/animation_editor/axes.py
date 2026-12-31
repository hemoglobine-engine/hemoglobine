"""Rows A: the selection, the axes in two spaces, and what a move and a turn write."""
import json
import math

from .bench import EDITOR, HUMAN, INDEPENDENT, MIXED, Wrong, degrees_between, near, row, value_of
from .rig import about, add, dot, length, mirrored, scale, sub, times, turned, turned_frame, unit
from .session import Refused

WORLD = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
STEP = 0.05  # metres, no source: far more than the resolution of a field and small enough for every limb
FIELD = 0.001  # metres, authoring/edit.blood `listed` and `rounded` keep three digits of a place
ANGLE_FIELD = 0.1  # degrees, authoring/edit.blood keeps one digit of an angle
LOOK_LEVER = 0.25  # metres, authoring/edit.blood
EYE_MOVES = 0.005  # metres. No source: how far the eye may go while the solver turns the head after a pull at the look
FREE_LOOK = (0.0, 1.62, -12.0)  # metres, authoring/edit.blood: where the eyes go while no key names a target
# An arm that touches nothing keeps angles. Each of its seven big joint axes is written to 0.1 degrees, so the place of the palm is known to
# half of that at 0.6 m, and the axes add up like independent errors.
ARM_SLACK = math.radians(ANGLE_FIELD / 2) * 0.6 * math.sqrt(7)
TURN_SLACK = 0.1  # degrees, plan 28 row A6
CONTROLS = {"hand": "hand_l", "elbow": "lowerarm_l", "foot": "foot_r", "hips": "pelvis", "look": "look"}


def key_goal(source, kind, posture, at=1):
    """The numbers of the goal that a control writes, as they count at a key: the last key up to it that names them."""
    found = {}
    if kind == "foot":  # a foot that no key names stands where the posture of the style puts it
        x, z = next(own["at"] for own in posture["feet"] if own["foot"] == "r")
        found = {"x": x, "z": z, "y": 0.0}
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


def arms_out(bench, name):
    """Both arms away from the legs, at both keys, so that a hand has room on every side and lowered hips do not bring the thighs to the thumbs."""
    for key in (1, 2):
        bench.key(name, key)
        for text in ("upperarm_l.side=30", "upperarm_r.side=30", "lowerarm_l.flex=30", "lowerarm_r.flex=30"):
            bench.do("animation_joint", name, text)
            bench.settle()


def site_place(rig, pose, name):
    """The place of a site and the turn of its bone. The file names the left ones only."""
    right = name.endswith("_r")
    site = next(own for own in rig.data["sites"] if own["name"] == (name[:-1] + "l" if right else name))
    at = (-site["at"][0], *site["at"][1:]) if right else tuple(site["at"])
    i = rig.index[mirrored(site["bone"]) if right else site["bone"]]
    # The places of the file are those of the standing body.
    return add(pose[0][i], turned(pose[1][i], sub(at, rig.bones[i].rest))), pose[1][i]


def limb_place(bench, name, kind, moment):
    """Where the thing that a control pulls is in the clip that the game would get, and the turn of the bone that it sits on. The control of a hand is its palm."""
    rig, clip = bench.rig(), bench.solved(name)
    pose = places, turns = rig.pose(*clip.at(moment))
    if kind in ("hand", "look"):
        return site_place(rig, pose, "palm_l" if kind == "hand" else rig.data.get("eye", "eye"))
    i = rig.index[CONTROLS[kind]]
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
    """Moves each control along each axis of one space, and compares what the source or the clip holds afterwards."""
    name = bench.add("a4" if local else "a3")
    arms_out(bench, name)
    posture = json.loads((bench.assets / "animation/style.json").read_text())["postures"][0]
    moment = bench.editor.animation()["key_times"][1]
    rig, bad, done = bench.rig(), [], 0
    space = "local" if local else "world"
    for kind, joint in CONTROLS.items():
        for axis in "xyz":
            bench.key(name, 2)
            clip = bench.solved(name)
            old, place = key_goal(bench.source(name), kind, posture), limb_place(bench, name, kind, moment)
            old = old or (dict(zip("xyz", FREE_LOOK)) if kind == "look" else old)
            bench.select(name, joint, "move", space)
            way = turned(place[1], WORLD[axis]) if local else WORLD[axis]
            # The legs of a standing body are nearly straight, so its hips go down and its feet go up, whatever way the axis points.
            amount = STEP
            if kind == "hips" and way[1] > 0.5 or kind == "foot" and way[1] < -0.5:
                amount = -STEP
            wanted = scale(way, amount)
            try:
                reply = bench.move(name, f"{axis}={amount}")
            except Refused as problem:
                bad.append(f"{kind} {axis}: refused, {problem}")
                continue
            done += 1
            told = reply["applied"]
            miss = ""
            now = None
            if kind in ("hand", "elbow"):
                now = sub(limb_place(bench, name, kind, moment)[0], place[0])
            reach = farthest_elbow(rig, clip.at(moment)[0], wanted) if kind == "elbow" else wanted
            if kind == "elbow" and off(reach, wanted) > FIELD:
                # Decision of the coordinator, 2026-12-31: a place that no pose of the arm reaches gives the farthest one on the axis, and the pull says why it stops.
                if off(now, reach) > ARM_SLACK or off(told, now) > ARM_SLACK or not reply["blocked_by"] or not reply["blocked_reason"]:
                    miss = f"out of reach: the bones allow {millimetres(reach)} mm of {millimetres(wanted)} on this axis, the clip goes {millimetres(now)}, the reply says {millimetres(told)}, blocked by '{reply['blocked_by']}' {reply['blocked_reason']}"
                else:
                    bench.note(f"{kind} {axis}: {millimetres(reach)} of {millimetres(wanted)} mm is as far as the bones allow: '{reply['blocked_reason']}'")
            elif reply["blocked_by"]:
                miss = f"blocked by {reply['blocked_by']} after {[round(x * 100, 1) for x in told]} of {[round(x * 100, 1) for x in wanted]} cm: {reply['blocked_reason']}"
            elif kind == "look":
                miss = look_miss(place[0], old, key_goal(bench.source(name), kind, posture), wanted, told)
            elif kind == "foot":
                goal = key_goal(bench.source(name), kind, posture)
                moved = [goal.get(c, 0.0) - old.get(c, 0.0) for c in "xyz"]
                if off(told, wanted) > FIELD or off(moved, wanted) > FIELD:
                    miss = f"feet.at and lift changed by {millimetres(moved)} mm, the reply says {millimetres(told)}, wanted {millimetres(wanted)}"
            elif kind == "hips":
                miss = hips_miss(bench, name, old, key_goal(bench.source(name), kind, posture), posture, wanted, told)
                after = sub(limb_place(bench, name, kind, moment)[0], place[0]) if bench.settle()["status"] == "Solved" else None
                bench.note(f"hips {axis}: the goal is {millimetres(wanted)} mm, the solved clip moves the hips by {millimetres(after) if after else 'nothing, it is open'}")
            elif off(told, now) > ARM_SLACK or off(now, wanted) > ARM_SLACK:
                miss = f"the clip moves it by {millimetres(now)} mm, the reply says {millimetres(told)}, wanted {millimetres(wanted)}, slack {ARM_SLACK * 1000:.1f}"
            if miss:
                bad.append(f"{kind} {axis}: {miss}")
            if reply["undo_steps"]:
                bench.undo(name)
    if bad:
        raise Wrong(f"{len(CONTROLS) * 3 - len(bad)} of {len(CONTROLS) * 3} moves are right. " + " | ".join(bad))
    return f"{done} of {len(CONTROLS) * 3} moves of {STEP * 100:.0f} cm change that axis only", "every control and axis, to the resolution of its field"


def nearest_elbow(rig, frame, goal):
    """How near the left elbow comes to a place: the collarbone and the shoulder are turned inside of their ranges until nothing brings it nearer."""
    bones, elbow = rig.above(["lowerarm_l"]), rig.index["lowerarm_l"]
    far_from = lambda own: length(sub(rig.part_pose(own, bones)[0][elbow], goal))
    dofs = [rig.dof[own] for own in ("clavicle_l.flex", "clavicle_l.side", "upperarm_l.flex", "upperarm_l.side")]
    best, step = far_from(frame), math.radians(10.0)
    while step > 1e-5:
        better = False
        for d in dofs:
            for way in (step, -step):
                moved = turned_frame(rig, frame, (d,), way)
                far = far_from(moved)
                if far < best - 1e-9:
                    frame, best, better = moved, far, True
        if not better:
            step /= 2
    return best


def farthest_elbow(rig, frame, wanted):
    """The farthest place on the way of a pull that a pose of the arm reaches, to the write resolution of a place."""
    start = rig.part_pose(frame, rig.above(["lowerarm_l"]))[0][rig.index["lowerarm_l"]]
    reaches = lambda share: nearest_elbow(rig, frame, add(start, scale(wanted, share))) < FIELD / 2
    if reaches(1.0):
        return wanted
    low, high = 0.0, 1.0
    while (high - low) * length(wanted) > FIELD / 2:
        middle = (low + high) / 2
        low, high = (middle, high) if reaches(middle) else (low, middle)
    return scale(wanted, low)


def leg_travel(rig):
    """How far the hips can go down over a foot: the reach of a straight leg less that of a folded one, as `leg_of` in authoring/hips.blood finds it."""
    thigh, calf, foot = (rig.bones[rig.index[name]] for name in ("thigh_l", "calf_l", "foot_l"))
    _, _, low, high = rig.dofs[calf.dofs[0]]
    way, shin = sub(calf.rest, thigh.rest), sub(foot.rest, calf.rest)
    reach = [length(add(way, turned(about(calf.flex, low + (high - low) * k / 256), shin))) for k in range(257)]
    return max(reach) - min(reach)


def hips_miss(bench, name, old, new, posture, wanted, told):
    """The goals of the hips: `crouch` as a share of the travel of the legs, `weight` as a share of half the way from one foot to the other, and `forward` in
    metres square to that way, to the front (authoring/stance.blood). The solver keeps the balance, so the hips of the clip also go where the body needs them,
    and only the goals are judged here."""
    travel = leg_travel(bench.rig())
    left, right = (next(own["at"] for own in posture["feet"] if own["foot"] == side) for side in "lr")
    line = (right[0] - left[0], 0.0, right[1] - left[1])
    half = length(line) / 2
    down = -(new.get("crouch", 0.0) - old.get("crouch", 0.0)) * travel
    across = (new.get("weight", 0.0) - old.get("weight", 0.0)) * half
    along = scale(unit(line), across)
    # Square to the line of the feet. The body looks along -Z, as `FREE_LOOK` says.
    square = unit((line[2], 0.0, -line[0]))
    front = scale(square, 1.0 if square[2] < 0.0 else -1.0)
    ahead = scale(front, new.get("forward", 0.0) - old.get("forward", 0.0))
    moved = (along[0] + ahead[0], down, along[2] + ahead[2])
    others = {key for key in new if new.get(key) != old.get(key)} - {"crouch", "weight", "forward"}
    slack = max(0.0005 * travel, 0.005 * half) + FIELD  # crouch is written to 0.001 and weight to 0.01
    if off(moved, wanted) > slack:
        return f"crouch, weight and forward move the goal by {millimetres(moved)} mm, the reply says {millimetres(told)}, wanted {millimetres(wanted)}" + (f", {sorted(others)} changed too" if others else "")
    return ""


def off(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def millimetres(way):
    return [round(x * 1000, 1) for x in way]


def look_miss(eye, old, goal, wanted, told):
    """Across the gaze the handle in front of the eyes moves by the pull, and it lies `LOOK_LEVER` away. Along the gaze the target moves nearer or farther by
    the metres of the pull, and never nearer than `NEAREST_LOOK`. `applied` tells the two ways added (decision of the coordinator, 2026-12-31)."""
    if not old or not goal:
        return "the key names no look target"
    before, after = (sub([own[c] for c in "xyz"], eye) for own in (old, goal))
    gaze = unit(before)
    along = dot(wanted, gaze)
    across = sub(wanted, scale(gaze, along))
    # Where the new way of the eyes meets the plane of the handle.
    way = unit(after)
    went = sub(scale(way, LOOK_LEVER / max(dot(way, gaze), 0.01)), scale(gaze, LOOK_LEVER))
    farther = length(after) - length(before)
    # The target is written to 1 mm. The head follows the eyes while the clip is solved, and moves the eye by a few millimetres: seen from the handle that
    # is a few millimetres times `LOOK_LEVER` over the distance of the target, and in the distance it is those millimetres.
    slack = FIELD + EYE_MOVES * LOOK_LEVER / length(before)
    if off(went, across) > slack or abs(farther - along) > FIELD + EYE_MOVES:
        return f"the handle went {millimetres(went)} mm across for {millimetres(across)}, and the target {farther * 100:.1f} cm away for {along * 100:.1f}"
    if off(told, wanted) > FIELD + EYE_MOVES:
        return f"the reply says {millimetres(told)} mm, wanted {millimetres(wanted)}"
    return ""


@row("A3", "axes", INDEPENDENT)
def move_in_the_world(bench):
    return move_grid(bench, False)


@row("A4", "axes", INDEPENDENT)
def move_along_the_bone(bench):
    return move_grid(bench, True)


@row("A5", "axes", INDEPENDENT)
def move_in_a_plane(bench):
    name = bench.add("a5")
    arms_out(bench, name)
    posture = json.loads((bench.assets / "animation/style.json").read_text())["postures"][0]
    moment, bad, done = bench.editor.animation()["key_times"][1], [], 0
    for space in ("world", "local"):
        for kind in ("hand", "foot"):
            for plane, normal in (("xy", "z"), ("yz", "x"), ("xz", "y")):
                bench.key(name, 2)
                before, old = limb_place(bench, name, kind, moment), key_goal(bench.source(name), kind, posture)
                bench.select(name, CONTROLS[kind], "move", space)
                reply = bench.move(name, f"{plane}=0.04,0.03")
                if kind == "foot":
                    goal = key_goal(bench.source(name), kind, posture)
                    moved, slack = [goal.get(c, 0.0) - old.get(c, 0.0) for c in "xyz"], FIELD
                else:
                    moved, slack = sub(limb_place(bench, name, kind, moment)[0], before[0]), ARM_SLACK
                across = turned(before[1], WORLD[normal]) if space == "local" else WORLD[normal]
                out, told = dot(moved, across), dot(reply["applied"], across)
                done += 1
                if abs(out) > slack or abs(told) > slack or length(moved) < 0.01 and not reply["blocked_by"]:
                    bad.append(f"{kind} {space} {plane}: {out * 1000:.2f} mm along {normal}, the reply says {told * 1000:.2f}, moved {millimetres(moved)}, blocked by '{reply['blocked_by']}'")
                elif reply["blocked_by"]:
                    bench.note(f"{kind} {space} {plane} blocked by {reply['blocked_by']} after {length(reply['applied']) * 100:.1f} of 5 cm: {reply['blocked_reason']}")
                if reply["undo_steps"]:
                    bench.undo(name)
    if bad:
        raise Wrong(f"{done - len(bad)} of {done} planes are right. " + " | ".join(bad))
    return f"{done} moves in planes, none leaves its plane by more than {ARM_SLACK * 1000:.1f} mm, {len(bench.notes)} of them stopped earlier", "no change along the normal"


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
