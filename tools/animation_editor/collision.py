"""Rows C: the pairs, the drags that must stop at a contact, the crossings between two frames, slides, twists and frozen limbs."""
import json
import math
import re
import time

from . import plant, shapes
from .bench import EDITOR, INDEPENDENT, MIXED, Wrong, brief, fault_named, python, row
from .replay import SLIDE, SOLVED, TWIST, YAW_DRIFT, Prop, Replay, box_sticks, held_props
from .rig import Skeleton, back, length, lerp, mirrored, scale, sub, turned, unit
from .session import ROOT, Broken, Refused

THROUGH = 0.10  # metres, plan 28 row C2
BOOK_BODY = 0.01  # of the height, GATE-14: what the book accepts between body parts of a clip that no solver made
PROP_GROUND = 0.005  # metres, animation_check/motion.blood prop_ground
# animation_check/fault_words.blood WORDS: what the editor calls a layer in a sentence for a person.
WORDS = {"torso": "trunk", "neck": "neck", "head": "head", "upperarm": "upper arm", "lowerarm": "forearm", "hand": "hand", "fingers": "fingers", "thumb": "thumb", "thigh": "thigh", "calf": "shin", "foot": "foot"}


def kind_of(layer):
    return layer[:-2] if layer[-2:] in ("_l", "_r") else layer


def names_layer(text, layer):
    """Whether a sentence names a layer, with its side. `left` alone is not enough: "The left hand touches the right thigh" does not name the right hand."""
    side = {"_l": "left ", "_r": "right "}.get(layer[-2:], "")
    return re.search(rf"\b{side}{WORDS[kind_of(layer)]}\b", text.lower()) is not None


def is_crossing_of(fault, pair):
    """A fault names its two layers as the skeleton file does, so nothing but these names counts."""
    return fault["kind"] == "crossing" and {fault["what"], fault["with"]} == set(pair)


@row("C1", "pairs", INDEPENDENT)
def pair_matrix(bench):
    rig = bench.rig()
    if not rig.capsules:
        raise Broken("no capsules for this body. Give the table of the preview program with --capsules")
    pose = rig.pose(rig.rest_angles())
    ends = [(c, shapes.ends(rig, c, pose)) for c in rig.capsules]
    pairs = {frozenset(pair) for pair in rig.collide}
    # The shapes of the baseline, measured by the same program from the skeleton file of `80438a32`.
    lines, bad = [], []
    for i, a in enumerate(rig.layers):
        for b in rig.layers[:i]:
            deep = max(shapes.depth(p, pe, q, qe) for p, pe in ends if p.layer == a for q, qe in ends if q.layer == b)
            state = "collide" if frozenset((a, b)) in pairs else "adjacent" if rig.adjacent(a, b) else "overlaps at rest" if deep > shapes.REST_TOUCH else "MISSING"
            lines.append(f"{a:12} {b:12} {state:17} {deep * 1000:8.1f} mm at rest")
            if state == "MISSING":
                bad.append(f"{a} with {b} collides nowhere, {-deep * 1000:.0f} mm apart at rest")
    bad += [f"{a} with {b} has no mirror" for a, b in rig.collide if frozenset((mirrored(a), mirrored(b))) not in pairs]
    (bench.out / "pairs.txt").write_text("\n".join(lines) + "\n")
    miss = 0.0
    if bench.options.old_skeleton:
        old = Skeleton(bench.options.old_skeleton)
        shapes.load(old, bench.cache)
        miss = max(abs(x - y) for p, q in zip(old.capsules, rig.capsules) for x, y in zip(p.row()[2:], q.row()[2:]))
        gone = [pair for pair in old.collide if frozenset(pair) not in pairs]
        if len(old.capsules) != len(rig.capsules) or miss > 1e-6 or gone:
            bad.append(f"the shapes of the old pairs changed by {miss * 1000:.3f} mm, lost pairs {gone}")
    else:
        bench.note("shapes not compared with the baseline: give --old-skeleton")
    if bad:
        raise Wrong(f"{len(bad)} faults of {len(lines)} pairs. " + " | ".join(bad[:12]))
    return f"{len(lines)} pairs of {len(rig.layers)} layers: {sum(' collide ' in l for l in lines)} collide, {sum(' adjacent ' in l for l in lines)} adjacent, {sum('overlaps' in l for l in lines)} overlap at rest. Shapes moved by {miss * 1000:.3f} mm", "one state for every pair, left and right mirror, old shapes equal"


ARM, LEG = ("upperarm", "lowerarm", "hand", "fingers", "thumb"), ("thigh", "calf", "foot")
CLEAR = 0.012  # metres between any two shapes where a drag starts: three times the 4 mm that the solver keeps (`margin` of ik.Problem). No source


def nearest_pairs(rig, frame):
    """The depth of every pair of the matrix in one pose, the deepest first."""
    pose = rig.pose(frame)
    ends = {}
    for c in rig.capsules:
        ends.setdefault(c.layer, []).append((c, shapes.ends(rig, c, pose)))
    return sorted(((max(shapes.depth(p, pe, q, qe) for p, pe in ends[a] for q, qe in ends[b]), (a, b)) for a, b in rig.collide), reverse=True)


def start_before(rig, frame, pair):
    """A pose in which nothing touches and from which a straight way of the joints leads one layer through the other, or None when no legal pose brings them together."""
    best, reach = None, -math.inf
    for seed in range(1, 6):
        target, depth = plant.cross_pose(rig, frame, pair, plant.DEEP, seed)
        reach = max(reach, depth)
        if depth <= SOLVED:
            if seed == 2:  # twelve searches from other angles found no way, so the ranges and the lengths of the bones keep them apart
                break
            continue
        # A pair that touches already where the body stands says nothing about this way.
        standing = {own for deep, own in nearest_pairs(rig, frame) if deep > -CLEAR}
        low, first = 0.0, None
        for step in range(1, 41):
            now = [x + (y - x) * step / 40 for x, y in zip(frame, target)]
            touching = [own for deep, own in nearest_pairs(rig, now) if deep > -CLEAR and own not in standing]
            if touching:
                first = touching
                break
            low = step / 40
        found = ([x + (y - x) * low for x, y in zip(frame, target)], target, first)
        if first and pair in first:
            return found, reach
        best = best or found
    return best, reach


def write_pose(rig, frame, key):
    """A pose as the fields of a key: the arms by their angles, the trunk by its sums, and all other joints by name."""
    value = lambda name: round(math.degrees(frame[rig.dof[name]]), 1)
    key["hands"] = [{"hand": side, "angles": [{"dof": f"{bone}.{axis}", "degrees": value(f"{bone}_{side}.{axis}")} for bone in ("clavicle", "upperarm", "lowerarm", "hand") for axis in ("flex", "side", "twist") if f"{bone}_{side}.{axis}" in rig.dof]} for side in "lr"]
    total = lambda axis: round(sum(math.degrees(frame[rig.bones[b].dofs[axis]]) for b in rig.handle_bones("spine")), 1)
    key["body"] = {"bend": total(0), "side": total(1), "twist": total(2)}
    joints = [name for name in rig.dof_names if name.split(".")[0].rsplit("_", 1)[0] in ("neck", "head", "thigh", "calf") or name.startswith("head.")]
    key["joints"] = [{"dof": name, "degrees": value(name)} for name in joints if abs(value(name)) >= 0.1]
    legs = [side for side in "lr" if any(abs(value(f"{bone}_{side}.flex")) > 1 for bone in ("thigh", "calf"))]
    if legs:
        key["feet"] = [{"foot": side, "free": True} for side in legs[:1]]  # the other foot carries the body


def drag_pair(bench, name, pair, clean):
    """Starts beside the contact and pulls the first layer 10 cm through the other: by the handle of its limb, and else by the joint that has the longest way to go."""
    rig, tried = bench.rig(), []
    found, reach = start_before(rig, clean.frames[-1], pair)
    base = bench.settle()["undo_steps"]
    if not found:
        return None, f"out of reach, {-reach * 1000:.0f} mm apart at best", base, reach
    start, target, _ = found
    bench.rewrite(name, lambda data: write_pose(rig, start, data["keys"][-1]))
    state = bench.settle()
    bench.key(name, 2)
    if state["error"]:
        return None, f"the start does not solve: {state['error']}", base, reach
    a, b = pair if kind_of(pair[0]) in ARM + LEG else pair[::-1]
    pulls = []
    for layer, other in ((a, b), (b, a)):
        if kind_of(layer) not in ARM + LEG:
            continue
        control = {"hand": "hand", "fingers": "hand", "thumb": "hand", "lowerarm": "lowerarm", "upperarm": "lowerarm"}.get(kind_of(layer), "foot") + layer[-2:]
        old, new = (layer_middle(rig, rig.pose(frame), layer) for frame in (start, target))
        way = sub(new, old)
        if length(way) > 0.001:
            offset = scale(unit(way), length(way) + THROUGH)
            pulls.append((control, "animation_move", "xyz=" + ",".join(f"{x:.4f}" for x in offset)))
    changes = sorted(((abs(target[d] - start[d]), d) for d in range(6, len(rig.dofs))), reverse=True)
    for change, d in changes[:6]:
        bone, axis = rig.dof_names[d].split(".")
        handle = "spine" if bone.startswith("spine") else "neck" if bone.startswith("neck") else bone
        # The way of the joint and 30 degrees more, which moves the end of a hand's length by 10 cm (0.19 m, hand and fingers).
        if change > math.radians(0.5):
            pulls.append((handle, "animation_turn", f"{axis}={math.degrees(target[d] - start[d]) + math.copysign(30.0, target[d] - start[d]):.1f}"))
    for handle, action, text in pulls:
        reply = stop(bench, name, handle, action, text, pair, tried)
        if reply:
            return reply, f"{handle} {text}", base, reach
    return None, "; ".join(tried[-6:]), base, reach


def layer_middle(rig, pose, layer):
    places = [lerp(*shapes.ends(rig, c, pose), 0.5) for c in rig.capsules if c.layer == layer]
    return scale([sum(p[i] for p in places) for i in range(3)], 1.0 / len(places))


def stop(bench, name, handle, action, text, pair, tried):
    state = bench.settle()
    try:
        bench.select(name, handle, "move" if action == "animation_move" else "turn", "world" if action == "animation_move" else "local")
        reply = bench.do(action, name, text)
    except Refused as problem:
        tried.append(f"{handle}: {problem}")
        return None
    if reply["blocked_by"] == "contact" and all(names_layer(reply["blocked_reason"], layer) for layer in pair):
        return dict(reply, handle=handle, text=text)
    tried.append(f"{handle} {text}: {reply['blocked_by'] or 'free'} {reply['blocked_reason']}")
    after = bench.settle()
    if after["undo_steps"] > state["undo_steps"]:
        bench.undo(name, after["undo_steps"] - state["undo_steps"])
    return None


def pose_clip(bench, name):
    try:
        return bench.solved(name)
    except (Broken, Refused):
        return None


@row("C2", "drags", MIXED, parts=16)
def every_pair(bench):
    """One drag for each pair of the matrix, and the same crossing planted into a copy of the clip file."""
    rig = bench.rig()
    if not rig.capsules:
        raise Broken("no capsules for this body. Give the table of the preview program with --capsules")
    pairs, limit = bench.mine(rig.collide), BOOK_BODY * rig.height
    name, bad, good, deepest, apart = bench.add("c2"), [], 0, 0.0, []
    clean = bench.solved(name)
    for number, pair in enumerate(pairs):
        label, problem = " with ".join(pair), ""
        bench.do("animation", name)
        bench.key(name, 2)
        found, how, base, reach = drag_pair(bench, name, pair, clean)
        if reach <= SOLVED:
            apart.append(f"{label} ({-reach * 1000:.0f} mm)")
        elif not found:
            problem = f"no pull ended at this pair. {how}"
        else:
            state = bench.settle()
            clip = pose_clip(bench, name)
            if clip:
                deep = Replay(rig, clip).crossings(rig.collide, SOLVED)
                deepest = max([deepest, *(own["value"] for own in deep)])
                if deep:
                    problem = f"the clip crosses: {brief(deep)}"
            elif not state["issues"] and not state["faults"]:
                problem = f"the clip is {state['status']} and names nothing"
            else:
                # The pull stopped and named the pair, but nobody has measured how deep the shapes lie, so the row does not hold yet.
                problem = f"depth not measured, the clip is open: {(state['issues'] or [f['text'] for f in state['faults']])[0]}"
        now = bench.settle()["undo_steps"]
        if now > base:
            bench.undo(name, now - base)
        copy = plant.copy_of(clean)
        _, _, at, depth = plant.crossing(rig, copy, pair)
        if depth <= limit:
            bench.note(f"{label}: not planted. The deepest legal pose that the driver finds is {depth * 1000:.1f} mm, and the gate of a clip without a source starts at {limit * 1000:.1f} (GATE-14)")
        else:
            state = bench.judge(copy, f"c2x{number}")
            own = [f for f in state["faults"] if f["kind"] == "crossing"]
            if not any(is_crossing_of(f, pair) and f["from"] - 0.02 <= at <= f["to"] + 0.02 for f in own):
                problem += f" Planted {depth * 1000:.0f} mm at {at:.2f} s, the gate says {brief(own)}"
        good += not problem
        bench.note(f"{label}: {'FAIL ' + problem if problem else 'out of reach' if reach <= SOLVED else 'PASS ' + how}")
        if problem:
            bad.append(f"{label}: {problem}")
    ends = f"{len(pairs)} pairs of this part, {len(rig.collide)} in all, none skipped" + (f", {len(apart)} that no legal pose brings together: {', '.join(apart)}" if apart else "")
    if bad:
        raise Wrong(f"{good} hold of {ends}. " + " | ".join(bad[:6]))
    return f"{ends}. Deepest {deepest * 1000:.2f} mm over the limit of 0.5", "the pull stops with the pair named, at most 0.5 mm at every pose and between them, and the planted crossing is a FAIL"


@row("C3", "between", MIXED)
def through_the_trunk(bench):
    """Two frames that are clean, with the left hand in front of the trunk and behind it."""
    rig = bench.rig()
    name = bench.add("c3")
    clean = bench.solved(name)
    front, behind = side_poses(rig, clean.frames[0])
    copy = plant.copy_of(clean)
    cut = copy.count // 2
    for f in range(copy.count):
        copy.frames[f] = list(front if f < cut else behind)
    replay = Replay(rig, copy)
    stored = [own for f in (0, cut) for own in poses_cross(rig, copy.frames[f])]
    seen = replay.crossings(rig.collide, SOLVED)
    if stored or not seen:
        raise Broken(f"the driver has no such file: stored frames cross {stored[:2]}, between them {brief(seen)}")
    state = bench.judge(copy, "c3planted")
    hit = next((f for f in state["faults"] if f["kind"] == "crossing" and f["from"] <= cut * copy.step and f["to"] >= (cut - 1) * copy.step), None)
    if not hit:
        raise Wrong(f"the planted file passes. Python finds {brief(seen)}, the gate {brief(state['faults'])}")
    # The same as keys: the solver must hold the trunk, or say what it could not hold.
    def keys(data):
        angles = lambda frame: [{"dof": f"{bone}.{axis}", "degrees": round(math.degrees(frame[rig.dof[f"{bone}_l.{axis}"]]), 1)} for bone in ("clavicle", "upperarm", "lowerarm", "hand") for axis in ("flex", "side", "twist") if f"{bone}_l.{axis}" in rig.dof]
        data["keys"] = [{"time": 0.0, "hands": [{"hand": "l", "angles": angles(front)}]}, {"time": 0.1, "hands": [{"hand": "l", "angles": angles(behind)}]}, {"time": 0.6}]
    bench.do("animation", name)
    bench.rewrite(name, keys)
    state = bench.settle()
    clip = pose_clip(bench, name) if state["status"] == "Solved" else None
    crossed = Replay(rig, clip).crossings(rig.collide, SOLVED) if clip else []
    if crossed or not clip and not state["issues"] and not state["faults"]:
        raise Wrong(f"{state['status']} with {brief(crossed)}, issues {state['issues'][:2]}")
    return f"planted: {brief([hit])}. Keys: {state['status']}, {'no crossing at any moment' if clip else (state['issues'] or [f['text'] for f in state['faults']])[0]}", "the planted file fails, and the solver holds the trunk or names the lost hold"


def poses_cross(rig, frame, above=SOLVED):
    pose = rig.pose(frame)
    ends = [(c, shapes.ends(rig, c, pose)) for c in rig.capsules]
    pairs = {frozenset(pair) for pair in rig.collide}
    return [(a[0].layer, b[0].layer) for i, a in enumerate(ends) for b in ends[:i] if frozenset((a[0].layer, b[0].layer)) in pairs and a[0].layer != b[0].layer and shapes.depth(*a, *b) > above]


def side_poses(rig, frame):
    """The left hand in front of the belly and behind the back, both clear of the body, found by turning the arm in steps of 10 degrees."""
    dofs = [rig.dof[own] for own in ("upperarm_l.flex", "upperarm_l.side", "upperarm_l.twist", "lowerarm_l.flex")]
    hand, best = rig.index["hand_l"], {}
    grid = [[math.radians(x) for x in own] for own in (range(-60, 90, 15), range(-60, 45, 15), range(-75, 80, 25), range(20, 130, 20))]
    for a in grid[0]:
        for b in grid[1]:
            for c in grid[2]:
                for d in grid[3]:
                    own = list(frame)
                    for k, x in zip(dofs, (a, b, c, d)):
                        own[k] = x
                    if any(rig.swing_share(rig.bones[rig.index[n]], own) > 1 for n in ("upperarm_l",)):
                        continue
                    at = rig.pose(own)[0][hand]
                    for key, sign in (("front", -1), ("behind", 1)):
                        # Near the middle line at the height of the belly, a hand's width in front of the skin or behind it.
                        miss = abs(at[0] + 0.05) + abs(at[1] - 1.1) + abs(at[2] * sign - 0.2)
                        if (key not in best or miss < best[key][0]) and not poses_cross(rig, own):
                            best[key] = (miss, own)
    return best["front"][1], best["behind"][1]


@row("C4", "between", EDITOR)
def while_it_solves(bench):
    rig = bench.rig()
    name = bench.add("c4", extend=6)
    # The palm in the middle of the trunk, which the draft cannot hold out.
    middle = rig.pose(rig.rest_angles())[0][rig.index["spine_03"]]

    def inside(data):
        for key in data["keys"][1:]:
            key["hands"] = [{"hand": "l", "at": [round(x, 3) for x in middle]}]
    bench.settle()
    before = bench.editor.animation()["undo_steps"]
    data = json.loads(bench.path(name).read_text())
    inside(data)
    bench.path(name).write_text(json.dumps(data) + "\n")
    seen, publish, end = [], [], time.monotonic() + 40
    while time.monotonic() < end:
        state = bench.editor.animation()
        if state["undo_steps"] > before:
            if state["status"] != "Checking":
                break
            if not publish:
                bench.do("animation_key", name, "3")  # a time is refused until the solve ends, a key is not
                publish.append(bench.editor.refusal("animation_publish", name))
            seen.append((state["can_publish"], [f for f in state["faults"] if f["kind"] == "crossing"], state["waits_for_game"]))
        time.sleep(0.02)
    if not seen:
        raise Broken("the solve ended before the first state, so nothing was pending")
    marked = [own for own in seen if own[1]]
    if any(own[0] for own in seen) or not publish[0] or not marked:
        raise Wrong(f"{len(seen)} states while it solves: can_publish {any(own[0] for own in seen)}, publish says '{publish[0] or 'done'}', {len(marked)} with a marked crossing")
    return f"{len(seen)} states while it solves, {len(marked)} mark {brief(marked[-1][1], 1)}, publish: '{publish[0]}'", "draft crossings are marked, and the game waits"


def held_fixture(bench, prop):
    """A clip with a prop in the right hand. No action takes a prop into a hand, so the driver writes that field, as another program would."""
    tag = f"c5{prop}"
    name = bench.add(tag)
    grips = json.loads((bench.assets / "props" / f"{prop}.json").read_text())["grips"]
    grip = next(own["name"] for own in grips if own.get("hand", "r") == "r")
    bench.rewrite(name, lambda data: data.update(held=[{"prop": prop, "hand": "r", "grip": grip}], keys=[
        dict(key, hands=[{"hand": "r", "angles": [{"dof": "upperarm.flex", "degrees": 40}, {"dof": "upperarm.side", "degrees": 25}, {"dof": "lowerarm.flex", "degrees": 70}]}]) for key in data["keys"]]))
    state = bench.settle()
    bench.key(name, 2)
    if state["error"]:
        raise Broken(f"{prop} in the right hand: {state['error']}")
    return name


def push(bench, name, prop_or_thing, layers, props, extra_pairs, solids=None):
    """Pulls the right hand towards each target and measures what the clip then does with the prop or the thing."""
    rig, bad, told = bench.rig(), [], []
    for label, target in layers:
        bench.key(name, 2)
        base = bench.settle()["undo_steps"]
        clip = pose_clip(bench, name)
        if not clip:
            raise Broken(f"the start of {name} is open: {bench.settle()['issues'][:2]}")
        pose = rig.pose(*clip.at(bench.settle()["seconds"]))
        goal = target(pose)
        hand = pose[0][rig.index["hand_r"]]
        far = length(sub(goal, hand)) + THROUGH
        offset = scale(unit(sub(goal, hand)), far)
        bench.select(name, "hand_r", "move", "world")
        try:
            reply = bench.move(name, "xyz=" + ",".join(f"{x:.4f}" for x in offset))
        except Refused as problem:
            bad.append(f"{label}: refused, {problem}")
            continue
        after = pose_clip(bench, name)
        if after:
            replay = Replay(rig, after)
            extra = held_props(rig, after, props) if props else None
            shapes_at = (lambda pose, time: (extra(pose, time) if extra else []) + (solids or []))
            found = replay.crossings(extra_pairs, SOLVED, shapes_at)
            if props:
                low = min((min(e[1] for e in ends) - max(c.ra, c.rb) for p, t in zip(replay.poses, replay.times) for _, c, ends in extra(p, t)), default=0.0)
                if low < -PROP_GROUND - 0.0005:
                    found.append(dict(kind="crossing", what=prop_or_thing, **{"with": "floor"}, value=-low, limit=PROP_GROUND, time=0.0))
            if found:
                bad.append(f"{label}: {brief(found)}")
            elif reply["blocked_by"] != "contact" and length(sub(reply["applied"], offset)) < 0.01:
                bad.append(f"{label}: the pull went {far * 100:.0f} cm through it and nothing stopped it")
            else:
                told.append(f"{label} {reply['blocked_by'] or 'held by the solver'} after {length(reply['applied']) * 100:.0f} of {far * 100:.0f} cm")
        else:
            state = bench.settle()
            bad.append(f"{label}: depth not measured, the clip is open: {(state['issues'] or [f['text'] for f in state['faults']] or ['without a word'])[0]}")
        now = bench.settle()["undo_steps"]
        if now > base:
            bench.undo(name, now - base)
    return bad, told


def body_targets(rig):
    at = lambda bone: (lambda pose: pose[0][rig.index[bone]])
    floor = lambda pose: (pose[0][rig.index["hand_r"]][0], -0.1, pose[0][rig.index["hand_r"]][2])
    return [("trunk", at("spine_04")), ("head", at("head")), ("legs", at("calf_l")), ("other arm", at("lowerarm_l")), ("floor", floor)]


@row("C5", "things", MIXED)
def held_things(bench):
    rig, bad, told = bench.rig(), [], []
    for prop in ("rifle", "shovel"):
        name = held_fixture(bench, prop)
        own = Prop(bench.assets / "props" / f"{prop}.json")
        # The hand that holds it, its fingers and its thumb are left out, and the forearm behind it.
        layers = [layer for layer in rig.layers if layer not in ("hand_r", "fingers_r", "thumb_r", "lowerarm_r")]
        wrong, right = push(bench, name, prop, body_targets(rig), {prop: own}, [(prop, layer) for layer in layers])
        bad += [f"{prop}: {x}" for x in wrong]
        told += [f"{prop} {x}" for x in right]
        clip = pose_clip(bench, name)
        if clip:
            copy = plant.copy_of(clip)
            placed = plant_prop(rig, copy, own, prop)
            state = bench.judge(copy, f"c5{prop}x")
            if not any(f["kind"] == "crossing" and prop in (f["what"], f["with"]) for f in state["faults"]):
                bad.append(f"{prop} planted {placed}: the gate says {brief(state['faults'])}")
    if bad:
        raise Wrong(" | ".join(bad))
    return "; ".join(told), "a pull stops or the clip names it, at most 0.5 mm, a prop at most 5 mm in the ground, and the planted crossing is a FAIL"


def plant_prop(rig, clip, prop, name):
    """The held prop moved against its hand so that it lies in the chest. The clip file holds that place, and no joint moves."""
    f = clip.count // 2
    places, turns = rig.pose(clip.frames[f], clip.roots[f])
    held = clip.head["held"][0]
    i = rig.index["hand_r"]
    way = sub(places[rig.index["spine_04"]], places[i])
    held["at"] = list(turned(back(turns[i]), way))
    return "in the chest"


@row("C6", "things", MIXED)
def things_of_the_scene(bench):
    rig, bad, told = bench.rig(), [], []
    # A box and a bar in front of the right hand. A box of the scene has the form of a flat part of a prop.
    box = {"from": [0.0, 0.0, 0.1], "to": [0.0, 0.0, -0.1], "radius": 0.15, "flat": [0.0, 0.1, 0.0]}
    bar = {"from": [-0.3, 0.0, 0.0], "to": [0.3, 0.0, 0.0], "radius": 0.02}
    for thing, shape, at in (("box", box, [0.25, 1.05, -0.45]), ("bar", bar, [0.25, 1.05, -0.45])):
        name = bench.add(f"c6{thing}")
        bench.rewrite(name, lambda data: data.update(scene=[{"name": thing, "at": at, "points": [], "shapes": [shape]}]))
        state = bench.settle()
        if state["error"]:
            raise Broken(f"a scene with a {thing}: {state['error']}")
        parts = Prop.__new__(Prop)
        parts.parts = box_sticks(shape) if shape.get("flat") else [(tuple(shape["from"]), tuple(shape["to"]), shape["radius"])]
        solids = parts.placed(tuple(at), (0.0, 0.0, 0.0, 1.0), thing)
        wrong, right = push(bench, name, thing, [("hand", lambda pose: tuple(at))], None, [(thing, layer) for layer in rig.layers], solids)
        bad += [f"{thing}: {x}" for x in wrong]
        told += [f"{thing} {x}" for x in right]
        # The trunk: the hips bend forward into it.
        bench.key(name, 2)
        base = bench.settle()["undo_steps"]
        bench.select(name, "spine", "turn", "local")
        reply = bench.turn(name, "flex=60")
        after = pose_clip(bench, name)
        if after:
            found = Replay(rig, after).crossings([(thing, layer) for layer in rig.layers], SOLVED, lambda pose, time: solids)
            if found:
                bad.append(f"{thing} with the trunk: {brief(found)}")
            told.append(f"{thing} trunk {reply['blocked_by'] or 'free'}")
        else:
            state = bench.settle()
            bad.append(f"{thing} with the trunk: depth not measured, the clip is open: {(state['issues'] or ['without a word'])[0]}")
        now = bench.settle()["undo_steps"]
        if now > base:
            bench.undo(name, now - base)
    if bad:
        raise Wrong(" | ".join(bad))
    return "; ".join(told), "as C2, against a box and a bar"


@row("C7", "repeat", MIXED)
def a_blocked_pull(bench):
    name = bench.add("c7")
    bench.do("animation_joint", name, "lowerarm_l.flex=70")
    start = bench.bytes(name)
    bench.select(name, "hand_l", "move", "world")
    first = bench.move(name, "x=0.4")
    if first["blocked_by"] != "contact":
        raise Wrong(f"the hand goes 40 cm to the right through the body: blocked by '{first['blocked_by']}', applied {first['applied']}")
    held, place, other = bench.bytes(name), bench.editor.animation()["joint"]["position"], 0
    clock = []
    for _ in range(100):
        begin = time.monotonic()
        reply = bench.do("animation_move", name, "x=0.4")
        clock.append(time.monotonic() - begin)
        other += reply["blocked_by"] != "contact"
    state = bench.settle()
    miss = max(abs(a - b) for a, b in zip(state["joint"]["position"], place))
    if bench.bytes(name) != held or miss > 1e-6 or other or state["undo_steps"] != first["undo_steps"]:
        raise Wrong(f"after 100 more pulls the source has {'the same' if bench.bytes(name) == held else 'other'} bytes, the hand moved by {miss * 1000:.4f} mm, {other} replies were no contact, {state['undo_steps'] - first['undo_steps']} new steps")
    bench.move(name, f"x={-first['applied'][0]:.6f}")
    back = bench.bytes(name)
    bench.undo(name, bench.editor.animation()["undo_steps"] - first["undo_steps"] + 1)
    undone = bench.bytes(name)
    if undone != start:
        raise Wrong("undo does not give the start bytes")
    if back != start:
        bench.note("the pull back by the applied way gives other digits than the start: each action begins a drag of its own from a rounded pose. Within one drag of the mouse the way counts from its beginning (row A10, MOUSE)")
        raise Wrong(f"100 repeats are identical, and the pull back by {-first['applied'][0]:.4f} m does not return the start bytes. Undo does")
    gates = book_gates(bench, name)
    return f"100 repeats identical, back to the start bytes, {gates}", "identical, back to the start, GATE-10, GATE-11 and GATE-41 pass"


def book_gates(bench, name, wanted=("GATE-10", "GATE-11", "GATE-41")):
    file = bench.export(name)
    code, text = python(["code/check.py", file], ROOT / "docs/animation-compendium", bench.out / f"{name}.check.log")
    rows = [line.split(maxsplit=2) for line in text.splitlines() if line.startswith(("PASS", "WARN", "FAIL"))]
    own = {gate: verdict for verdict, gate, _ in rows if gate in wanted}
    missing = [gate for gate in wanted if gate not in own]
    wrong = [line for line in text.splitlines() if line.startswith("FAIL") and any(gate in line for gate in wanted)]
    if wrong:
        raise Wrong(f"{name}: " + " | ".join(wrong)[:500])
    if missing:
        bench.note(f"{name}: check.py prints no row for {', '.join(missing)}. GATE-41 belongs to check_hands.py, rows P1")
    return " ".join(f"{gate} {verdict}" for gate, verdict in own.items())


def fixtures(bench, row_name):
    """A few clips of different kinds, made with actions: at rest, an arm that moves, a deep bend, a step."""
    made = {}
    for tag, texts in (("rest", ()), ("arm", ("upperarm_l.side=40", "lowerarm_l.flex=80")), ("bend", ("spine.flex=12", "spine.twist=9"))):
        name = bench.add(row_name + tag)
        for text in texts:
            bench.do("animation_joint", name, text)
            bench.settle()
        made[tag] = name
    return made


@row("C8", "contact", MIXED)
def slides(bench):
    rig, told, bad = bench.rig(), [], []
    made = fixtures(bench, "c8")
    clips = {tag: bench.solved(name) for tag, name in made.items()}
    for tag, clip in clips.items():
        own = Replay(rig, clip).slides()
        if not own:
            raise Broken(f"{tag} has no planted foot")
        worst, yaw = max(x["slide"] for x in own), max(x["yaw"] for x in own)
        told.append(f"{tag} {worst * 1000:.2f} mm, yaw {yaw * 1000:.3f} mm")
        if worst > SLIDE or yaw > YAW_DRIFT:
            bad.append(told[-1])
        state = bench.judge(plant.copy_of(clip), f"c8{tag}")
        if any(f["kind"] == "slide" for f in state["faults"]):
            bad.append(f"{tag}: the gate says {brief(state['faults'])}")
    for case in ("slide_ramp", "slide_both_ways", "slide_split", "yaw_drift"):
        copy = plant.copy_of(clips["rest"])
        _, names, _, _ = plant.PLANTS[case](rig, copy)
        key, limit = ("yaw", YAW_DRIFT) if case == "yaw_drift" else ("slide", SLIDE)
        seen = max(x[key] for x in Replay(rig, copy).slides())
        state = bench.judge(copy, f"c8{case.replace('_', '')}")
        hit = fault_named(state["faults"], "slide", names)
        if seen <= limit or not hit:
            bad.append(f"{case} planted {seen * 1000:.1f} mm: the gate says {brief(state['faults'])}")
        else:
            told.append(f"{case} FAIL {hit['value']:.4g} {hit['unit']}")
    if bad:
        raise Wrong(" | ".join(bad))
    return "; ".join(told), "clean at most 5 mm and 0.5 mm of yaw at 10 cm, each planted 8 mm and 1 mm of yaw FAIL"


@row("C9", "contact", MIXED)
def twists(bench):
    rig, told, bad = bench.rig(), [], []
    name = bench.add("c9")
    for text in ("upperarm_l.twist=60", "hand_l.twist=60"):
        bench.do("animation_joint", name, text)
        bench.settle()
    clip = bench.solved(name)
    angle, a, b = Replay(rig, clip).twists()
    if angle > TWIST or Replay(rig, clip).flips():
        bad.append(f"the clean clip twists {angle:.1f} degrees between {a} and {b}")
    state = bench.judge(plant.copy_of(clip), "c9clean")
    if any(f["kind"] in ("twist", "flip") for f in state["faults"]):
        bad.append(f"clean, and the gate says {brief(state['faults'])}")
    told.append(f"clean {angle:.1f} degrees at most between {a} and {b}")
    for case, kind in (("twist", "twist"), ("twist_thigh", "twist"), ("flip", "flip")):
        copy = plant.copy_of(clip)
        plant.PLANTS[case](rig, copy)
        replay = Replay(rig, copy)
        seen = replay.twists()[0] if kind == "twist" else (replay.flips() or [("", 0, 0)])[0][2]
        state = bench.judge(copy, f"c9{case}")
        hit = fault_named(state["faults"], kind, [])
        if not hit:
            bad.append(f"{case} planted {seen:.0f} degrees: the gate says {brief(state['faults'])}")
        else:
            told.append(f"{case} FAIL {hit['what']} {hit['value']:.0f}")
    if bad:
        raise Wrong(" | ".join(bad))
    return "; ".join(told), "clean passes, 61 degrees between neighbours and a flipped turn FAIL"


@row("C10", "contact", MIXED)
def a_frozen_arm(bench):
    rig = bench.rig()
    made = fixtures(bench, "c10")
    ranges, bad = [], []
    for tag, name in made.items():
        clip = bench.solved(name)
        own = Replay(rig, clip).limb_ranges()
        bench.do("animation", name)
        bench.do("animation_check", name)
        told = {x["limb"]: x["degrees"] for x in bench.settle()["limb_ranges"]}
        ranges.append(f"{tag} " + " ".join(f"{limb} {value:.1f}" for limb, value in own.items()))
        if set(told) != set(own) or any(abs(told[limb] - own[limb]) > 0.1 for limb in own):
            bad.append(f"{tag}: state.limb_ranges {told}, Python {own}")
    # A clip in which the trunk and both arms move, and a copy in which the left arm stands still.
    name = bench.add("c10all")
    for text in ("spine.flex=25", "upperarm_l.side=30", "upperarm_r.flex=30", "lowerarm_l.flex=60", "lowerarm_r.flex=50"):
        bench.do("animation_joint", name, text)
        bench.settle()
    clip = bench.solved(name)
    state = bench.judge(plant.copy_of(clip), "c10clean")
    if any(f["kind"] == "frozen" and "arm" in f["what"] for f in state["faults"]):
        bad.append(f"the clean clip: {brief(state['faults'])}")
    copy = plant.copy_of(clip)
    kind, names, _, _ = plant.frozen(rig, copy)
    state = bench.judge(copy, "c10frozen")
    hit = fault_named(state["faults"], kind, names)
    if not hit:
        bad.append(f"a frozen left arm: the gate says {brief(state['faults'])}")
    if bad:
        raise Wrong(" | ".join(bad))
    return f"{hit['kind']} {hit['what']}. " + "; ".join(ranges), "FAIL names arm_l, and every fixture prints the range of each limb"
