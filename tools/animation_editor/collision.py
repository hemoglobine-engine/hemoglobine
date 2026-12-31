"""Rows C: the pairs, the drags that must stop at a contact, the crossings between two frames, slides, twists and frozen limbs."""
from copy import copy as like
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import time

from . import pictures, plant, shapes
from .bench import EDITOR, HUMAN, INDEPENDENT, MIXED, Wrong, brief, fault_named, python, row
from .replay import BOOK_BODY, SLIDE, SOLVED, TWIST, YAW_DRIFT, Prop, Replay
from .rig import Clip, Skeleton, add, back, cross, length, lerp, mirrored, scale, sub, turned, turned_frame, unit
from .session import ROOT, Broken, Refused

THROUGH = 0.10  # metres, plan 28 row C2
PROP_GROUND = 0.005  # metres, animation_check/motion.blood prop_ground
# animation_check/fault_words.blood WORDS: what the editor calls a layer in a sentence for a person.
WORDS = {"torso": "trunk", "neck": "neck", "head": "head", "upperarm": "upper arm", "lowerarm": "forearm", "hand": "hand", "fingers": "fingers", "thumb": "thumb", "thigh": "thigh", "calf": "shin", "foot": "foot", "floor": "ground"}


def kind_of(layer):
    return layer[:-2] if layer[-2:] in ("_l", "_r") else layer


def names_layer(text, layer):
    """Whether a sentence names a layer, with its side. `left` alone is not enough: "The left hand touches the right thigh" does not name the right hand."""
    side = {"_l": "left ", "_r": "right "}.get(layer[-2:], "")
    # A layer that only one skeleton has, such as `pack`, keeps its name and loses its underscores, as `part_words` says it.
    word = WORDS.get(kind_of(layer)) or kind_of(layer).replace("_", " ")
    return re.search(rf"\b{side}{word}\b", text.lower()) is not None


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
    if bench.options.old_skeleton and bench.options.old_capsules:
        old = Skeleton(bench.options.old_skeleton)
        shapes.load(old, bench.options.old_capsules)
        # Either end of a capsule can come first.
        miss = max(min(max(abs(x - y) for x, y in zip(a, b)) for b in (q.row()[2:], [*q.b, *q.a, q.rb, q.ra])) for p, q in zip(old.capsules, rig.capsules) for a in [p.row()[2:]])
        gone = [pair for pair in old.collide if frozenset(pair) not in pairs]
        if len(old.capsules) != len(rig.capsules) or miss > 1e-6 or gone:
            bad.append(f"the shapes of the old pairs changed by {miss * 1000:.3f} mm, lost pairs {gone}")
    else:
        bench.note("shapes not compared with the baseline: give --old-skeleton and --old-capsules")
    if bad:
        raise Wrong(f"{len(bad)} faults of {len(lines)} pairs. " + " | ".join(bad[:12]))
    return f"{len(lines)} pairs of {len(rig.layers)} layers: {sum(' collide ' in l for l in lines)} collide, {sum(' adjacent ' in l for l in lines)} adjacent, {sum('overlaps' in l for l in lines)} overlap at rest. Shapes moved by {miss * 1000:.3f} mm", "one state for every pair, left and right mirror, old shapes equal"


# `shoulder` and `upper_thigh` are layers of clothes that John of DWAR wears on these limbs.
ARM, LEG = ("shoulder", "upperarm", "lowerarm", "hand", "fingers", "thumb"), ("upper_thigh", "thigh", "calf", "foot")
SOLVER_MARGIN = 0.004  # metres, `margin` of ik.Problem
CLEAR = 0.005  # metres that all other shapes keep where a pull starts and where it meets its pair: 1 mm more than the solver keeps. No source


def nearest_pairs(rig, frame, bones=None, far=-0.03, rounds=24):
    """The depth of every pair of the matrix in one pose, the deepest first. Below zero is a gap, and a wide gap may be told too small but never too wide."""
    pose = rig.part_pose(frame, bones) if bones else rig.pose(frame)
    ends, balls = {}, {}
    for c in rig.capsules:
        ends.setdefault(c.layer, []).append((c, shapes.ends(rig, c, pose)))
    for layer, own in ends.items():
        points = [p for _, two in own for p in two]
        middle = scale([sum(p[i] for p in points) for i in range(3)], 1.0 / len(points))
        balls[layer] = (middle, max(length(sub(p, middle)) + max(c.ra, c.rb) for c, two in own for p in two))
    out = []
    for a, b in rig.collide:
        # A ball around each layer answers for most of the pairs.
        gap = length(sub(balls[a][0], balls[b][0])) - balls[a][1] - balls[b][1]
        out.append((-gap if gap > -far else max(shapes.depth(p, pe, q, qe, far, rounds) for p, pe in ends[a] for q, qe in ends[b]), (a, b)))
    return sorted(out, reverse=True)


TRIES = 3000  # random poses for one pair. No source
BACK, ON = 0.012, 30.0  # metres that a pull starts before the contact, and degrees that it goes on behind it: 10 cm at the end of a hand (0.19 m). No source


def coordinates(rig, pair):
    """The joint angles that a search turns for a pair, alone or together: those of both limbs, the spine, and the fingers of a hand as one, since a palm
    or a forearm only gets to a place when the fingers are out of the way."""
    out = [(d,) for d in dict.fromkeys(plant.limb_dofs(rig, pair[0]) + plant.limb_dofs(rig, pair[1]))]
    fixed_ones = [layer for layer in pair if layer not in rig.layers]
    if not out or any(kind_of(layer) in LEG for layer in pair) or fixed_ones and any(layer == "torso" for layer in pair):
        out += [tuple(rig.chain_shares("spine", axis)) for axis in ("flex", "side", "twist")]
    for side in {layer[-1] for layer in pair if kind_of(layer) in ("hand", "thumb", "lowerarm", "fingers")}:
        digits = [bone for bone in rig.bones if bone.group == "fingers" and bone.name.endswith(f"_{side}") and bone.twist_of < 0 and bone.bend_of < 0]
        out = [own for own in out if isinstance(own[0], tuple) or rig.bones[rig.dofs[own[0]][0]].group != "fingers"]
        out.append(tuple(bone.dofs[0] for bone in digits if not bone.name.startswith("thumb") and bone.dofs[0] >= 0))
        out += [(d,) for bone in digits if bone.name.startswith("thumb_01") for d in bone.dofs if d >= 0]
    return out


def pair_depth(rig, frame, pair, measure=shapes.depth):
    sides = [[c for c in rig.capsules if c.layer == layer] for layer in pair]
    pose = rig.part_pose(frame, rig.above({c.bone for side in sides for c in side if c.bone != shapes.WORLD}))
    own = [[(c, shapes.ends(rig, c, pose)) for c in side] for side in sides]
    return max(measure(p, pe, q, qe) for p, pe in own[0] for q, qe in own[1])


def touches(rig, pair, frame, groups, seed, target=None):
    """Poses in which this pair just touches, whatever else meets there: the limbs go to a random pose and from there the shortest way to a touch of the
    pair. Each try takes some milliseconds, so there can be many."""
    choice = random.Random(f"{seed}{pair}")
    for number in range(TRIES):
        # Every second try begins on the way to the deepest pose, a little beside it. A foot and an upper arm meet in few poses, and chance alone finds none.
        near, share = target is not None and number % 2 == 1, choice.uniform(0.3, 1.0)
        own = [x + (y - x) * share for x, y in zip(frame, target)] if near else list(frame)
        for group in groups:
            chain = isinstance(group[0], tuple)
            low, high = (sum(rig.dofs[d][k] for d, _ in group) for k in (2, 3)) if chain else rig.dofs[group[0]][2:]
            now = sum(own[d] for d, _ in group) if chain else own[group[0]]
            own = turned_frame(rig, own, group, (high - low) * choice.gauss(0.0, 0.08) if near else low + (high - low) * choice.random() - now)
        # The search turns the limbs and leaves the spine as it is, which has only one way to share a turn among its bones.
        touching, depth = plant.cross_pose(rig, own, pair, 0.002, seed, tries=1, spine_turns=False)
        if depth < 0.0:
            continue
        # The search goes in wide steps and ends somewhere in the other shape. The way back is halved until the two only touch.
        low, high = 0.0, 1.0
        if pair_depth(rig, own, pair, shapes.axis_depth) < 0.0:
            for _ in range(12):
                middle = (low + high) / 2
                deep = pair_depth(rig, [x + (y - x) * middle for x, y in zip(own, touching)], pair, shapes.axis_depth)
                low, high = (low, middle) if deep > 0.001 else (middle, high)
            touching = [x + (y - x) * high for x, y in zip(own, touching)]
        elif depth > 0.01:
            continue
        yield touching


def light_touches(rig, pair, frame, apart, groups, seed, target=None):
    """The touches in which every other pair keeps its distance."""
    bones = rig.above({c.bone for c in rig.capsules})
    for touching in touches(rig, pair, frame, groups, seed, target):
        if all(deep < -apart[other] for deep, other in nearest_pairs(rig, touching, bones, -CLEAR - 0.001, 8) if other != pair):
            yield touching


def way_in(rig, pair, frame, apart, through=()):
    """The turn of one joint that leads into the pair the fastest, and how far back it has to start so that nothing touches there. None when each of them
    meets something else on its way. The pairs of `through` may be met on the way, but not where it starts."""
    joints = {}
    for d in range(6, len(rig.dofs)):
        bone, axis = rig.dof_names[d].split(".")
        handle = "spine" if bone.startswith("spine") else bone
        if handle.startswith("neck"):  # its two bones turn together, and only `joints` holds them one by one
            continue
        joints.setdefault((handle, axis), rig.chain_shares(handle, axis))
    small, ways = math.radians(2.0), []
    here = pair_depth(rig, frame, pair, shapes.axis_depth)
    for (handle, axis), dofs in joints.items():
        for sign in (1.0, -1.0):
            # A handle shares its turn among the bones of a chain as the couplings do. Even shares are near enough for a start.
            gain = pair_depth(rig, turned_frame(rig, frame, dofs, sign * small), pair, shapes.axis_depth) - here
            if gain > 0.0005:
                ways.append((gain, handle, axis, dofs, sign))
    for gain, handle, axis, dofs, sign in sorted(ways, key=lambda own: -own[0])[:8]:
        for tenth in range(1, 46 if through else 25):
            by = sign * math.radians(2.0) * tenth
            start = turned_frame(rig, frame, dofs, -by)
            depths = nearest_pairs(rig, start, far=-CLEAR - 0.001)
            if any(deep > -apart[other] + 0.0005 for deep, other in depths if other != pair and other not in through):
                break
            if all(deep < -BACK for deep, other in depths if other == pair or other in through):
                # The joint must be free to go on well into the other shape, or it ends at its limit just before the touch.
                if pair_depth(rig, turned_frame(rig, start, dofs, by + sign * math.radians(8.0)), pair) < 0.005:
                    break
                return {"start": start, "handle": handle, "axis": axis, "degrees": math.degrees(by) + sign * ON}
    return None


ENCLOSED = 0.9  # of the axis of an inner shape lies in the outer one. No source: the collar and the upper thigh of John hold all of it
COVER_POSES = 400  # touches that are looked at before a pair counts as covered. No source


def outer_layers(rig, a, b):
    """The layers around `b` that the matrix pairs with `a`: clothes that hold the whole inner shape at rest, such as a collar around a neck."""
    pose = rig.pose(rig.rest_angles())
    ends = [(c, shapes.ends(rig, c, pose)) for c in rig.capsules]
    points = [lerp(*own, k / 20) for c, own in ends if c.layer == b for k in range(21)]
    found = []
    for layer in dict.fromkeys(other for own in rig.collide if a in own for other in own if other not in (a, b)):
        cover = [(c, own) for c, own in ends if c.layer == layer]
        inside = sum(any(shapes.depth(shapes.Capsule("", "", at, at), (at, at), c, own) > 0.0 for c, own in cover) for at in points)
        if points and inside >= ENCLOSED * len(points):
            found.append(layer)
    return found


def row_of(rig, a, b):
    return next(pair for pair in rig.collide if set(pair) == {a, b})


def cover_of(rig, pair, cache, frame=None):
    """Whether an outer layer covers a pair, so that no pull can end at it: in every touch of the search the one layer already lies more than 0.5 mm deep in
    an outer layer of the other. Then also the start of a pull that leads through that outer layer to the inner shape. Kept on the disk beside the starts."""
    own = starts_before(rig, pair, cache, frame)
    text = json.dumps([rig.data["bones"], [c.row() for c in rig.capsules], rig.collide, COVER_POSES, ENCLOSED], sort_keys=True)
    file = Path(cache) / f"covers-{hashlib.sha256(text.encode()).hexdigest()[:16]}" / f"{pair[0]}-{pair[1]}.json"
    if file.exists():
        return json.loads(file.read_text())
    first, groups, out = frame or open_pose(rig), coordinates(rig, pair), {"covered": False, "why": "no layer of clothes lies around either of the two"}
    apart = {other: min(CLEAR, -deep) for deep, other in nearest_pairs(rig, first)}
    for a, b in (pair, pair[::-1]):
        outer = outer_layers(rig, a, b)
        if not outer:
            continue
        count, by, way, bare = 0, {}, None, None
        for seed in (1, 2, 3):
            for touching in touches(rig, pair, first, groups, seed, own["target"]):
                deep = {layer: pair_depth(rig, touching, row_of(rig, a, layer)) for layer in outer}
                met = [layer for layer, depth in deep.items() if depth > SOLVED]
                if not met:
                    bare = {layer: round(depth * 1000, 2) for layer, depth in deep.items()}
                    break
                count += 1
                for layer in met:
                    by[layer] = by.get(layer, 0) + 1
                way = way or way_in(rig, pair, touching, apart, [row_of(rig, a, layer) for layer in outer])
                if count >= COVER_POSES and way:
                    break
            if bare or count >= COVER_POSES and way:
                break
        why = f"{a} touches {b} in a pose where its depth in the outer layer is only {bare} mm" if bare else "the search finds no touch of the two" if not count else "" if way else f"no turn of one joint leads through {', '.join(outer)} to {b}"
        out = {"covered": not why, "why": why, "mover": a, "inner": b, "by": by, "poses": count, "way": way}
        if out["covered"]:
            break
    return keep_starts(file, out)


def starts_before(rig, pair, cache=None, frame=None, pulls=True):
    """The start of a pull that meets this pair before any other, a pose in which the two layers lie deep in each other, and how deep a legal pose brings
    them. The depth is below zero when no pose of the search brings them together.

    A search takes from seconds to minutes, so its answer stays on the disk for this rig and these shapes. Without `pulls` it ends with the deepest pose,
    which is enough to plant a crossing, and that is not kept."""
    if tuple(pair) not in {tuple(own) for own in rig.collide}:
        raise Broken(f"{pair} is no row of the matrix, or its two layers stand in the other order")  # the search would then find itself in the way
    text = json.dumps([rig.data["bones"], [c.row() for c in rig.capsules], rig.collide, "chain", TRIES, CLEAR, BACK, ON, plant.DEEP, *([frame] if frame else [])], sort_keys=True)
    file = cache and Path(cache) / f"starts-{hashlib.sha256(text.encode()).hexdigest()[:16]}" / f"{pair[0]}-{pair[1]}.json"
    if file and file.exists():
        return json.loads(file.read_text())
    first = frame or open_pose(rig)
    apart = {own: min(CLEAR, -deep) for deep, own in nearest_pairs(rig, first)}
    groups, out = coordinates(rig, pair), {"target": None, "reach": -math.inf, "way": None}
    twin = file and file.with_name(f"{mirrored(pair[0])}-{mirrored(pair[1])}.json")
    if twin and twin.exists() and not frame:
        # The other side of the body, measured again on this side: the two halves of a skin are not quite equal.
        own = json.loads(twin.read_text())
        if own["target"] is None:
            return keep_starts(file, own)
        out["target"] = rig.mirror(own["target"])
        out["reach"] = pair_depth(rig, out["target"], pair)
        if own["way"]:
            start = rig.mirror(own["way"]["start"])
            if all(deep < -apart[other] + 0.0005 for deep, other in nearest_pairs(rig, start)):
                middle = own["way"]["handle"] in ("spine", "neck", "head", "pelvis")
                sign = -1.0 if middle and own["way"]["axis"] != "flex" else 1.0
                out["way"] = {"start": start, "handle": mirrored(own["way"]["handle"]), "axis": own["way"]["axis"], "degrees": sign * own["way"]["degrees"]}
        if out["way"]:
            return keep_starts(file, out)
    for seed in range(1, 4):  # nine searches from other angles. When they find no way, the ranges and the lengths of the bones keep the two apart
        target, depth = plant.cross_pose(rig, first, pair, plant.DEEP, seed, tries=3)
        if depth > out["reach"]:
            out["reach"], out["target"] = depth, target if depth > SOLVED else None
        if out["target"]:
            break
    if not pulls:
        return out
    if out["target"]:
        for seed in (1, 2, 3):  # other random poses when the first ones give no way
            for touching in light_touches(rig, pair, first, apart, groups, seed, out["target"]):
                out["way"] = way_in(rig, pair, touching, apart)
                if out["way"]:
                    return keep_starts(file, out) if file else out
    return keep_starts(file, out) if file else out


def keep_starts(file, out):
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(f".{os.getpid()}.part")
    part.write_text(json.dumps(out))
    part.replace(file)
    return out


HANGS = 0.2  # metres that the hanging body is lifted. A pointed foot reaches 0.12 m lower than a standing one, so no leg meets the ground. No source


def open_pose(rig):
    """The rest pose with its arms and legs a little apart, so that no two shapes of the matrix are near each other. The thighs of this
    body come no farther apart than 12 mm in any pose of a standing person."""
    frame = rig.rest_angles()
    for name, degrees in (("upperarm_l.side", 25), ("upperarm_r.side", 25), ("lowerarm_l.flex", 15), ("lowerarm_r.flex", 15), ("thigh_l.side", -4), ("thigh_r.side", -4), ("thigh_l.flex", 30), ("thigh_r.flex", -10)):
        frame[rig.dof[name]] = math.radians(degrees)
    near = [(round(deep * 1000, 1), pair) for deep, pair in nearest_pairs(rig, frame) if deep > -SOLVER_MARGIN]
    if near:
        raise Broken(f"the open pose of the driver is not open: {near[:4]}")
    return frame


def write_pose(rig, frame, data, holding=""):
    """A pose as both keys of a clip that stands still. The body rests on its hips where it stands, as on a seat, so both legs are free and no balance
    is needed: every joint keeps the angle that the driver gives it, and the solver has nothing to look for."""
    # Towards zero, so that a joint at the edge of its cone is not written a little outside of it.
    value = lambda name: math.trunc(math.degrees(frame[rig.dof[name]]) * 10.0) / 10.0
    named = lambda side, bones: [{"dof": f"{bone}.{axis}", "degrees": value(f"{bone}_{side}.{axis}")} for bone in bones for axis in ("flex", "side", "twist") if f"{bone}_{side}.{axis}" in rig.dof]
    digits = [bone.name[:-2] for bone in rig.bones if bone.group in ("fingers", "hand") and bone.name.endswith("_l") and bone.name != "hand_l" and any(d >= 0 for d in bone.dofs)]
    total = lambda axis: round(sum(math.degrees(frame[rig.bones[b].dofs[axis]]) for b in rig.handle_bones("spine")), 1)
    pose = rig.pose(frame)
    rests = []
    for side in "lr":
        site = next(own for own in rig.data["sites"] if own["name"] == "hip_l")
        at = tuple(-x if side == "r" and i == 0 else x for i, x in enumerate(site["at"]))
        capsule = next(c for c in rig.capsules if c.bone == site["bone"] and c.layer in rig.layers)
        i = rig.index[capsule.bone]
        local = sub(at, rig.bones[i].rest)
        share, _ = shapes.closest(local, local, capsule.a, capsule.b)[::-1]
        centre = lerp(capsule.a, capsule.b, share)
        place = add(pose[0][i], turned(pose[1][i], centre))
        rests.append({"part": f"hip_{side}", "at": [round(place[0], 3), round(place[1] + HANGS - capsule.ra - (capsule.rb - capsule.ra) * share, 3), round(place[2], 3)]})
    joints = [name for name in rig.dof_names if name.split(".")[0].rsplit("_", 1)[0] in ("neck", "thigh", "calf", "foot", "ball") or name.startswith("head.")]
    key = {"body": {"bend": total(0), "side": -total(1), "twist": total(2)}, "rests": rests, "feet": [{"foot": side, "free": True} for side in "lr"],
           # The grip gives a hand that holds something its fingers.
           "hands": [{"hand": side, "angles": named(side, ("clavicle", "upperarm", "lowerarm", "hand", *(() if side == holding else digits)))} for side in "lr"],
           "joints": [{"dof": name, "degrees": value(name)} for name in joints]}
    data["keys"] = [dict(key, time=0.0), dict(key, time=0.5)]


def plant_pair(bench, clip, pair):
    """The crossing of a pair in a copy of a clip, from the pose that the search for the pulls has found."""
    own = starts_before(bench.rig(), pair, bench.cache, pulls=False)
    return plant.crossing(bench.rig(), clip, pair, known=(own["target"], own["reach"]) if own["target"] else (clip.frames[0], own["reach"]))


def pulls_of(rig, own, pair, moves_first):
    """The turn that leads into the pair, and the pull of the handle of the limb that goes the same way and 10 cm on."""
    way, pulls = own["way"], []
    turn = (way["handle"], "animation_turn", f"{way['axis']}={way['degrees']:.1f}")
    # Where the two touch: the pull goes on from there by 10 cm, and not so far that the limb comes out on the other side.
    on = turned_frame(rig, way["start"], rig.chain_shares(way["handle"], way["axis"]), math.radians(way["degrees"] - math.copysign(ON, way["degrees"])))
    for layer in pair:
        control = {"hand": "hand", "fingers": "hand", "thumb": "hand", "lowerarm": "lowerarm", "upperarm": "lowerarm"}.get(kind_of(layer))
        # The handle of a foot puts it on the ground, and the body of these clips hangs. So a leg is pulled by its joints.
        if control and layer in rig.layers:
            old, new = (layer_middle(rig, rig.pose(frame), layer) for frame in (way["start"], on))
            if length(sub(new, old)) > 0.003:
                offset = scale(unit(sub(new, old)), length(sub(new, old)) + THROUGH)
                pulls.append((control + layer[-2:], "animation_move", "xyz=" + ",".join(f"{x:.4f}" for x in offset)))
    return pulls + [turn] if moves_first else [turn] + pulls


def drag_pair(bench, name, pair, rig=None, frame=None, holding="", moves_first=False):
    """Starts beside the contact, where nothing else is near, and pulls until the editor stops at this pair."""
    rig, tried = rig or bench.rig(), []
    own = starts_before(rig, pair, bench.cache, frame)
    if own["target"] is None:
        return None, f"out of reach, {-own['reach'] * 1000:.0f} mm apart at best", own["reach"]
    if own["way"] is None:
        return None, "the driver finds no pull that meets this pair before another one", own["reach"]
    bench.do("animation", name)
    for handle, action, text in pulls_of(rig, own, pair, moves_first):
        # Every pull begins from the start pose as the file gives it, so an earlier one leaves nothing behind.
        bench.rewrite(name, lambda data: write_pose(rig, own["way"]["start"], data, holding))
        problem = show_start(bench, name, rig, own["way"]["start"], handle, "move" if action == "animation_move" else "turn")
        if problem:
            return None, problem, own["reach"]
        try:
            reply = bench.do(action, name, text)
        except Refused as said:
            tried.append(f"{handle}: {said}")
            continue
        if reply["blocked_by"] == "contact" and all(names_layer(reply["blocked_reason"], layer) for layer in pair):
            return dict(reply, handle=handle, text=text), "; ".join([*tried, f"{handle} {text}: '{reply['blocked_reason']}'"]), own["reach"]
        tried.append(f"{handle} {text}: {reply['blocked_by'] or 'free'} {reply['blocked_reason']} after {[round(x, 3) for x in reply['applied']]}")
    return None, "; ".join(tried), own["reach"]


def covered_pair(bench, name, pair):
    """A pair that lies under clothes: what is wrong, and what covers it. A pull toward the inner shape has to stop at the outer layer and to name it."""
    rig = bench.rig()
    cover = cover_of(rig, pair, bench.cache)
    if not cover["covered"]:
        return f"and it is not covered either: {cover['why']}", ""
    way, mover = cover["way"], cover["mover"]
    text = f"{way['axis']}={way['degrees']:.1f}"
    said = f"{mover} lies in {' or '.join(f'{layer} ({often})' for layer, often in cover['by'].items())} in all {cover['poses']} touches of {cover['inner']}"
    bench.do("animation", name)
    bench.rewrite(name, lambda data: write_pose(rig, way["start"], data, ""))
    problem = show_start(bench, name, rig, way["start"], way["handle"], "turn")
    if problem:
        return problem, said
    reply = bench.do("animation_turn", name, text)
    named = [layer for layer in cover["by"] if reply["blocked_by"] == "contact" and names_layer(reply["blocked_reason"], mover) and names_layer(reply["blocked_reason"], layer)]
    said += f". {way['handle']} {text} toward it: {reply['blocked_by'] or 'free'} '{reply['blocked_reason']}'"
    if not named:
        return f"the pull does not end at {' or '.join(cover['by'])}", said
    clip = pose_clip(bench, name)
    if not clip:
        state = bench.editor.animation()
        return f"depth not measured, the clip is open: {(state['issues'] or [own['text'] for own in state['faults']] or ['without a word'])[0]}", said
    deep = Replay(rig, clip).crossings(rig.collide, SOLVED)
    near, true = both_depths(rig, clip, row_of(rig, mover, named[0]))
    said += f", {near:.2f} mm deep by ik.touch and {true:.2f} mm truly"
    return f"the clip crosses: {'; '.join(told_depths(rig, clip, deep)[:3])}" if deep else "", said


def start_miss(rig, clip, frame, handle, slack=1.5):
    """The joint that differs most between the pulled key and the pose that the driver wrote for it, apart from the limb that was pulled. A larger
    difference means that all that the driver knows about the start is about another pose. The spine of the solver differs by up to a degree from even shares."""
    limb = rig.index[handle] if handle in rig.index else None
    while limb and rig.bones[limb].parent > 0 and mirrored(rig.bones[rig.bones[limb].parent].name) != rig.bones[rig.bones[limb].parent].name:
        limb = rig.bones[limb].parent
    pulled = {i for i in range(len(rig.bones)) if limb is not None and limb in rig.above([rig.bones[i].name])}
    pulled |= {i for i in rig.handle_bones(handle)}
    far, d = max((abs(math.degrees(x - y)), d) for d, (x, y) in enumerate(zip(clip.frames[-1], frame)) if d > 5 and rig.dofs[d][0] not in pulled)
    return f"{rig.dof_names[d]} is {math.degrees(clip.frames[-1][d]):.1f} and not {math.degrees(frame[d]):.1f}" if far > slack else ""


def show_start(bench, name, rig, frame, handle, mode, seconds=60.0):
    """Waits until the stage shows the start: a pull begins from the pose that is drawn. The solve of this start proves nothing, so nobody waits for it."""
    bench.do("animation_key", name, "2")
    bench.do("animation_select", name, handle)
    bench.do("animation_handle", name, mode)
    bench.do("animation_space", name, "world" if mode == "move" else "local")
    end, wanted = time.monotonic() + seconds, {}
    for k, axis in enumerate(("flex", "side", "twist")):
        dofs = [rig.bones[i].dofs[k] for i in rig.handle_bones(handle) if rig.bones[i].dofs[k] >= 0]
        if dofs:
            wanted[axis] = math.degrees(sum(frame[d] for d in dofs))
    while True:
        state = bench.editor.animation()
        shown = {own["axis"]: own["value"] for own in (state.get("joint") or {}).get("axes", [])}
        if state["error"]:
            return f"the start has an error: {state['error']}"
        # Every bone is written to 0.1 degrees. The solver shares the turn of the spine among its five bones in its own way, by some degrees in all: this
        # only waits until the stage has the new pose, and what the pull ends at judges the start.
        if shown and all(abs(shown.get(axis, 1e9) - value) < (4.0 if len(rig.handle_bones(handle)) > 1 else 0.6) for axis, value in wanted.items()):
            return ""
        if time.monotonic() > end:
            return f"the stage does not show the start: {handle} is {shown} and not { {axis: round(value, 1) for axis, value in wanted.items()} }"
        time.sleep(0.03)


def both_depths(rig, clip, pair):
    """The deepest that a pair lies in each other at any pose of the replay, in mm: as `ik.touch` counts it, which the solver holds, and truly."""
    replay, near, true = Replay(rig, clip), -math.inf, -math.inf
    for pose in replay.poses:
        ends = [(c.layer, c, shapes.ends(rig, c, pose)) for c in rig.capsules if c.layer in pair]
        for i, a in enumerate(ends):
            for b in ends[:i]:
                if a[0] != b[0]:
                    near = max(near, shapes.axis_depth(a[1], a[2], b[1], b[2]))
                    true = max(true, shapes.depth(a[1], a[2], b[1], b[2], far=-0.5))
    return near * 1000, true * 1000


def told_depths(rig, clip, crossings):
    """Each crossing with both numbers. One that only the true distance sees comes from the formula of the solver at a shape with a thick end."""
    out = []
    for own in crossings:
        near, true = both_depths(rig, clip, (own["what"], own["with"]))
        out.append(f"{own['what']} with {own['with']} {near:.2f} mm by ik.touch, {true:.2f} mm truly at {own['time']:.3f} s{' (ONLY BY THE TRUE DISTANCE)' if near <= SOLVED * 1000 else ''}")
    return out


def layer_middle(rig, pose, layer):
    places = [lerp(*shapes.ends(rig, c, pose), 0.5) for c in rig.capsules if c.layer == layer]
    return scale([sum(p[i] for p in places) for i in range(3)], 1.0 / len(places))


def pose_clip(bench, name):
    try:
        return bench.solved(name)
    except (Broken, Refused):
        return None


def value_of_key(state, name):
    return next((own["value"] for own in state["values"] if own["key"] == name), None)


def standing_pull(bench, pair):
    """The same pair once on a body that stands, where the solver also moves the hips to keep the balance. What has to hold there is the clip: no
    shapes in each other at any moment. Another contact may well come first, so the name of the pair is only told."""
    rig, tag = bench.rig(), f"plan28_{bench.group}_{bench.part[0]}_c2stands"
    if tag not in bench.names:
        # All at once: step by step the hands would hang in the thighs of the bent legs for a while, and the solver works long on that.
        arm = {"upperarm.flex": 60, "upperarm.side": 20, "upperarm.twist": 0, "lowerarm.flex": 20, "clavicle.flex": 0, "clavicle.side": 0, "hand.flex": 0, "hand.side": 0, "hand.twist": 0}
        key = {"body": {"crouch": 0.45, "bend": 40}, "hands": [{"hand": side, "angles": [{"dof": dof, "degrees": value} for dof, value in arm.items()]} for side in "lr"]}
        bench.rewrite(bench.add("c2stands", extend=1), lambda data: [own.update(json.loads(json.dumps(key))) for own in data["keys"][1:]])
    name = tag
    bench.do("animation", name)
    # The weight goes over the other foot first, as a person does it. Without that a lifted foot throws the body over, and the solver looks in vain for a
    # pose for ten seconds of work and more.
    foot = next(layer for layer in pair if kind_of(layer) == "foot")
    weight = 1.0 if foot.endswith("_l") else -1.0
    if value_of_key(bench.settle(), "weight") != weight:
        for key in (2, 3):
            bench.key(name, key)
            bench.do("animation_value", name, f"weight={weight:g}")
            bench.settle()
    state = bench.key(name, 3)
    clip = pose_clip(bench, name)
    if not clip:
        return "", f"the start is open, so nothing was pulled: {(state['issues'] or [f['text'] for f in state['faults']] or ['without a word'])[0]}"
    a, b = pair if kind_of(pair[0]) == "foot" else pair[::-1]
    mover, other = (b, a) if kind_of(b) in ARM else (a, b)
    pose = rig.pose(*clip.at(state["seconds"]))
    way = sub(layer_middle(rig, pose, other), layer_middle(rig, pose, mover))
    offset = scale(unit(way), length(way) + THROUGH)
    control = ("hand" if kind_of(mover) in ("hand", "fingers", "thumb") else "lowerarm" if kind_of(mover) in ARM else "foot") + mover[-2:]
    base = state["undo_steps"]
    bench.select(name, control, "move", "world")
    try:
        reply = bench.do("animation_move", name, "xyz=" + ",".join(f"{x:.4f}" for x in offset))
    except Refused as problem:
        return "", f"{control}: {problem}"
    try:
        state = bench.settle()
    except Broken as problem:
        # The pull is answered, and the solver still looks for a pose of the whole body. The editor starts again, or every pair after this one would wait.
        while bench.editor.animation()["undo_steps"] > base:
            bench.do("animation_undo", name)
        bench.editor.wait(lambda s: not s["unsaved"], "writing of the undone clip", 60.0)
        bench.editor.quit()
        bench.editor.start()
        bench.editor.open_animation(HUMAN)
        return "", f"{control} {length(reply['applied']) * 100:.0f} of {length(offset) * 100:.0f} cm, {reply['blocked_by'] or 'free'} {reply['blocked_reason']}. NO SOLVED CLIP: {problem}"
    after = pose_clip(bench, name)
    said = f"{control} {length(reply['applied']) * 100:.0f} of {length(offset) * 100:.0f} cm, {reply['blocked_by'] or 'free'} {reply['blocked_reason']}"
    wrong = ""
    if after:
        deep = Replay(rig, after).crossings(rig.collide, SOLVED)
        if deep:
            wrong = "; ".join(told_depths(rig, after, deep)[:3])
        said += f", solved, {'crosses' if deep else 'no crossing'}"
    else:
        said += f", open: {(state['issues'] or [f['text'] for f in state['faults']] or ['without a word'])[0]}"
        if not state["issues"] and not state["faults"]:
            wrong = "open without a word"
    if state["undo_steps"] > base:
        bench.undo(name, state["undo_steps"] - base)
    return wrong, said


@row("C2", "drags", MIXED, parts=16)
def every_pair(bench):
    """One drag for each pair of the matrix, and the same crossing planted into a copy of the clip file."""
    rig = bench.rig()
    if not rig.capsules:
        raise Broken("no capsules for this body. Give the table of the preview program with --capsules")
    wanted = [pair for pair in rig.collide if not (bench.options.without_legs and any(kind_of(layer) in LEG for layer in pair))]
    pairs, limit = bench.mine(wanted), BOOK_BODY * rig.height
    name, bad, apart, covered, planted, lines = bench.add("c2"), {}, [], [], {}, []
    clean, folder = bench.solved(name), bench.out / f"c2-{bench.part[0]}"
    folder.mkdir(exist_ok=True)

    def tell(text):
        """One line for each pair as soon as it is known, so that a long run shows where it is."""
        lines.append(text)
        (folder / "pairs.txt").write_text("\n".join(lines) + "\n")

    for number, pair in enumerate(pairs):
        label, problem, begin, is_covered = " with ".join(pair), "", time.monotonic(), False
        found, how, reach = drag_pair(bench, name, pair, moves_first=number % 2 == 1)
        if reach <= SOLVED:
            apart.append(f"{label} ({-reach * 1000:.0f} mm)")
        elif not found and starts_before(rig, pair, bench.cache)["way"] is None:
            problem, how = covered_pair(bench, name, pair)
            is_covered = not problem
            problem = problem and f"no pull ended at this pair, {problem}. {how}"
        elif not found:
            problem = f"no pull ended at this pair. {how}"
        else:
            clip = pose_clip(bench, name)
            state = bench.editor.animation()
            other = clip and start_miss(rig, clip, starts_before(rig, pair, bench.cache)["way"]["start"], found["handle"])
            if other:
                problem = f"cannot be judged, the pulled key does not hold the pose of the driver: {other}"
            elif clip:
                near, true = both_depths(rig, clip, pair)
                how += f". The pair is {near:.2f} mm deep by ik.touch and {true:.2f} mm truly"
                deep = Replay(rig, clip).crossings(rig.collide, SOLVED)
                at_key = max(shapes.depth(a, shapes.ends(rig, a, last), b, shapes.ends(rig, b, last)) for last in [rig.pose(*clip.at(clip.duration))] for a in rig.capsules if a.layer == pair[0] for b in rig.capsules if b.layer == pair[1])
                if deep:
                    problem = f"the clip crosses: {'; '.join(told_depths(rig, clip, deep)[:3])}"
                elif at_key > SOLVED:
                    # Only a pair of one hand gets here. Between the keys it has the limit of the book, but the pull itself stops at 0.5 mm.
                    problem = f"the pull went {at_key * 1000:.2f} mm deep at its key"
            else:
                # The pull stopped and named the pair, but nobody has measured how deep the shapes lie, so the row does not hold yet.
                problem = f"depth not measured, the clip is open: {(state['issues'] or [f['text'] for f in state['faults']] or ['without a word'])[0]}"
        if any(kind_of(layer) == "foot" for layer in pair) and reach > SOLVED:
            standing, said = standing_pull(bench, pair)
            tell(f"      {label}, standing: {said}")
            if standing:
                problem += f" Standing: {standing}"
        copy = plant.copy_of(clean)
        _, _, at, depth = plant_pair(bench, copy, pair)
        if depth > limit:
            planted[plant.write(copy, folder, f"c2_{pair[0]}_{pair[1]}")] = (label, pair, at, depth)
        else:
            if is_covered:
                problem, is_covered = f"covered, but no crossing of it can be planted, so nobody has shown that the gate sees it. {how}", False
            tell(f"      {label}: not planted. The deepest legal pose that the driver finds is {depth * 1000:.1f} mm, and the gate of a clip without a source starts at {limit * 1000:.1f} (GATE-14)")
        if problem:
            bad[label] = problem
        if is_covered:
            covered.append(label)
        tell(f"{'FAIL' if problem else 'APART' if reach <= SOLVED else 'COVERED' if is_covered else 'PASS'} {label}, {time.monotonic() - begin:.0f} s: {problem or how}")
    # The same gate as in the editor, on all copies at once. Row P3 lets the editor itself judge one pair of every class.
    said = gates_say(bench, list(planted))
    for path, (label, pair, at, depth) in planted.items():
        if not any(own["kind"] == "crossing" and {own["what"], own["with"]} == set(pair) and own["from"] - 0.02 <= at <= own["to"] + 0.02 for own in said[path.stem]):
            bad[label] = bad.get(label, "") + f" Planted {depth * 1000:.0f} mm at {at:.2f} s, and the gate says {brief(said[path.stem])}"
    covered = [label for label in covered if label not in bad]
    good = len(pairs) - len(bad) - len(covered)
    tell(f"{len(planted)} planted copies judged by `gates`")
    for text in lines:
        bench.note(text)
    ends = f"{len(pairs)} pairs of this part, {len(rig.collide)} in all, " + (f"{len(rig.collide) - len(wanted)} WITH A LEG LEFT OUT by --without-legs" if len(wanted) < len(rig.collide) else "none skipped") + (f", {len(apart)} that no legal pose brings together: {', '.join(apart)}" if apart else "")
    if covered:
        ends += f", {len(covered)} COVERED, neither held nor failed: {', '.join(covered)}. In every touch of such a pair the clothes around it are met first, a pull stops at them, and the planted crossing of the inner pair is a FAIL"
    if bad:
        raise Wrong(f"{good} hold of {ends}. " + " | ".join(f"{label}: {text}" for label, text in list(bad.items())[:8]))
    return f"{ends}. No replay of a pulled clip crosses by more than 0.5 mm", "the pull stops with the pair named, at most 0.5 mm at every pose and between them, and the planted crossing is a FAIL"


def gates_say(bench, paths):
    """What `run.sh gates` says about clip files: the faults of each clip by its name."""
    if not paths:
        return {}
    studio = Path(bench.options.studio or ROOT / "samples/studio/out/studio").resolve()
    done = subprocess.run([str(studio), "gates", *(str(path.resolve()) for path in paths)], cwd=ROOT / "samples/studio", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    found, own = {}, None
    for line in done.stdout.splitlines():
        head = re.match(r"(\S+): (\d+) faults, ", line)
        if head:
            own = found.setdefault(head[1], [])
        elif own is not None and line.startswith("  ") and line.count("|") >= 4:
            kind, what, other, when, size, *_ = (part.strip() for part in line.split("|"))
            start, end, worst = map(float, re.match(r"(\S+) to (\S+) s, worst at (\S+) s", when).groups())
            value, most = map(float, re.match(r"(\S+) of (\S+)", size).groups())
            own.append({"kind": kind, "what": what, "with": other, "from": start, "to": end, "time": worst, "value": value, "limit": most})
    missing = [path.stem for path in paths if path.stem not in found]
    if missing:
        raise Broken(f"`gates` judged no {', '.join(missing[:4])}: {done.stdout.strip()[-200:]}")
    return found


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
    # The same as keys, a tenth of a second apart, on a body that hangs, so that no balance is lost beside it: the solver must hold the trunk or say
    # that it could not.
    front, behind = side_poses(rig, open_pose(rig))

    def keys(data):
        write_pose(rig, front, data)
        first = data["keys"][0]
        write_pose(rig, behind, data)
        second = data["keys"][1]
        data["keys"] = [dict(first, time=0.0), dict(second, time=0.1), dict(second, time=0.6)]
    bench.do("animation", name)
    bench.rewrite(name, keys)
    state = bench.settle()
    clip = pose_clip(bench, name) if state["status"] == "Solved" else None
    if clip:
        crossed = Replay(rig, clip).crossings(rig.collide, SOLVED)
        if crossed:
            raise Wrong(f"Solved, and the arm goes through the body: {brief(crossed)}")
        return f"planted: {brief([hit])}. Keys: Solved, no crossing at any of {len(Replay(rig, clip).times)} poses or between them", "the planted file fails, and the solver holds the trunk or names the lost hold"
    # The solver may lead the arm around the trunk and lose another hold on that way. What it lost must be named, with a shape of this arm in it.
    arm = ("upperarm_l", "lowerarm_l", "hand_l", "fingers_l", "thumb_l")
    named = [f["text"] for f in state["faults"] if f["kind"] == "crossing" and (f["what"] in arm or f["with"] in arm)]
    named += [line for line in state["issues"] if " is inside " in line and re.search(r"\b(upperarm|lowerarm|hand|index|middle|ring|pinky|thumb)_(\w+_)?l\b", line)]
    if not named:
        raise Wrong(f"{state['status']}, and nothing names what the arm went through: {state['issues'][:3]}, {[f['text'] for f in state['faults']][:2]}")
    return f"planted: {brief([hit])}. Keys: {state['status']}, '{named[0]}'", "the planted file fails, and the solver holds the trunk or names the lost hold"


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


@row("C4", "between", MIXED)
def while_it_solves(bench):
    """The left arm goes from in front of the trunk to behind it and back. A draft goes the straight way of the joints, and that way leads through the
    body: Python measures it on the same keys. The clip is long, so that the solve lasts."""
    rig, name = bench.rig(), bench.add("c4")
    front, behind = side_poses(rig, open_pose(rig))
    way = Clip.of(rig, [front, behind, front], 3.0)
    through = Replay(rig, way).crossings(rig.collide, BOOK_BODY * rig.height)
    if not through:
        raise Broken("the straight way of the joints does not lead through the body")

    def keys(data, shift=0.0):
        found = []
        for time_, frame in ((0.0, front), (3.0, behind), (6.0 + shift, front)):
            write_pose(rig, frame, data)
            found.append(dict(data["keys"][0], time=time_))
        data["keys"] = found
    bench.settle()
    data = json.loads(bench.path(name).read_text())
    seen, refused, asked = [], "", None
    # The first time the editor is only watched. The second time it is asked to judge the draft.
    for number, ask in enumerate((False, True)):
        before = bench.editor.animation()["undo_steps"]
        keys(data, number * 0.1)
        bench.path(name).write_text(json.dumps(data) + "\n")
        end, asked_now = time.monotonic() + 90, False
        while time.monotonic() < end:
            state = bench.editor.animation()
            if state["undo_steps"] > before:
                if state["status"] != "Checking":
                    break
                if ask and not asked_now and state["duration"] > 5:
                    asked_now, asked = True, [f for f in bench.do("animation_check", name)["faults"] if f["kind"] == "crossing"]
                if not ask:
                    refused = refused or bench.editor.refusal("animation_publish", name) or "done"
                    seen.append((state["can_publish"], [f for f in state["faults"] if f["kind"] == "crossing"]))
            time.sleep(0.02)
    if not seen:
        raise Broken("the solve ended before the first state, so nothing was pending")
    marked = [own for own in seen if own[1]]
    if any(own[0] for own in seen) or refused == "done":
        raise Wrong(f"{len(seen)} states while it solves: can_publish {any(own[0] for own in seen)}, publish says '{refused}'")
    if not marked:
        raise Wrong(f"{len(seen)} states while it solves, and none marks a crossing. The way of the draft crosses {brief(through, 2)}. `animation_check` on the draft says {brief(asked, 2) if asked is not None else 'nothing, it was never seen'}")
    return f"{len(seen)} states while it solves, {len(marked)} mark {brief(marked[-1][1], 1)}, publish: '{refused}'", "draft crossings are marked, and the game waits"


def with_shapes(rig, capsules, pairs, layers):
    """The rig with more shapes: a prop as shapes of the hand that holds it, and what stands in the world as shapes of the hips, which the hanging body
    never moves. So the search, the pulls and the replay treat them as they treat a limb."""
    out = like(rig)
    out.capsules = list(rig.capsules) + capsules
    out.collide = pairs
    out.layers = rig.layers
    out.others = layers
    return out


def in_world(rig):
    """The same rig with everything that stands around the body in the world itself, for a finished clip. The search ties it to the hips, but the file holds
    the place of the hips to 1 mm, so the solved ones stand up to half of that beside the place that the search means."""
    rest, out = add(rig.bones[0].rest, (0.0, HANGS, 0.0)), []
    for own in rig.capsules:
        if own.layer in rig.others and own.bone == rig.bones[0].name:
            moved = shapes.Capsule(shapes.WORLD, own.layer, add(own.a, rest), add(own.b, rest), own.ra, own.rb)
            moved.box = own.box
            own = moved
        out.append(own)
    found = with_shapes(rig, [], rig.collide, rig.others)
    found.capsules = out
    return found


def fixed(rig, layer, a, b, radius):
    """A stick of the world. Its place is given as if the body stood, since the whole scene hangs with it."""
    rest = rig.bones[0].rest
    return shapes.Capsule(rig.bones[0].name, layer, sub(a, rest), sub(b, rest), radius, radius)


def scene_shapes(rig, thing, shape, at, hangs=True):
    """The shape of a thing of a scene. It hangs with the hanging body, and beside a standing one it stands in the world."""
    a, b = add(at, tuple(shape["from"])), add(at, tuple(shape["to"]))
    if not hangs:
        moved, bone = (lambda p: p), shapes.WORLD
    else:
        moved, bone = (lambda p: sub(p, rig.bones[0].rest)), rig.bones[0].name
    if not shape.get("flat"):
        return shapes.Capsule(bone, thing, moved(a), moved(b), shape["radius"], shape["radius"])
    along, flat = sub(b, a), tuple(shape["flat"])
    across = scale(unit(cross(flat, along)), shape["radius"])
    return shapes.box(bone, thing, moved(lerp(a, b, 0.5)), [abs(x) / 2 + abs(y) + abs(z) for x, y, z in zip(along, flat, across)])


def ground(rig):
    """The flat ground as a ball of a kilometre, which is 0.5 mm lower a metre away from the body. It lies `HANGS` under the soles."""
    level = -HANGS
    return fixed(rig, "floor", (0.0, level - 1000.0, 0.0), (0.0, level - 1000.0, 0.0), 1000.0)


def prop_on_hand(bench, prop, frame):
    """Lets the editor put a prop into the right hand of a body that hangs, and takes from the clip where it is. No action gives a prop to a hand, so
    the driver writes that field, as another program would."""
    rig, name = bench.rig(), bench.add(f"c5{prop}")
    grips = json.loads((bench.assets / "props" / f"{prop}.json").read_text())["grips"]
    grip = next(own["name"] for own in grips if own.get("hand", "r") == "r")

    def change(data):
        write_pose(rig, frame, data, "r")
        data["held"] = [{"prop": prop, "hand": "r", "grip": grip}]
    bench.rewrite(name, change)
    clip = bench.solved(name)
    # A rifle brings its magazine along as a prop of its own.
    out = []
    for held in clip.head["held"]:
        turn, at = tuple(held["turn"]) if len(held["turn"]) == 4 else (0.0, 0.0, 0.0, 1.0), tuple(held["at"])
        out += [shapes.Capsule("hand_r", held["prop"], add(at, turned(turn, a)), add(at, turned(turn, b)), r, r) for a, b, r in Prop(bench.assets / "props" / f"{held['prop']}.json").parts]
    return name, clip, out


def closed_hand(rig, frame, clip):
    """The pose with the fingers of the right hand as the grip has closed them."""
    solved = clip.at(clip.duration)[0]
    return [solved[d] if rig.bones[bone].group == "fingers" and rig.bones[bone].name.endswith("_r") else frame[d] for d, (bone, *_) in enumerate(rig.dofs)]


def clear_hold(rig, frame):
    """The pose of the holding arm turned until what it holds lies free, for the stock of a rifle goes back along the forearm. The prop stays in the hand as
    the grip says."""
    dofs = [d for own in ("upperarm_r", "lowerarm_r", "hand_r") for d in rig.bones[rig.index[own]].dofs if d >= 0]
    worst = lambda own: max(deep for deep, _ in nearest_pairs(rig, own, far=-0.05))
    choice, best = random.Random(1), (worst(frame), frame)
    for _ in range(600):
        if best[0] < -2.0 * SOLVER_MARGIN:
            break
        # Half of the tries begin at the best pose so far and turn it a little.
        near_by, own = choice.random() < 0.5, list(frame)
        for d in dofs:
            low, high = rig.dofs[d][2:]
            own = turned_frame(rig, own, (d,), (best[1][d] + (high - low) * choice.gauss(0.0, 0.1) if near_by else low + (high - low) * choice.random()) - own[d])
        best = min(best, (worst(own), own))
    return best[1]


def pull_things(bench, name, rig, pairs, frame, holding, limit=None):
    """Every pair with a thing as in C2: the pull must stop with both named, and the clip must keep them apart."""
    bad, told, world = [], [], in_world(rig)
    for pair in pairs:
        label = " with ".join(pair)
        found, how, reach = drag_pair(bench, name, pair, rig, frame, holding)
        if reach <= SOLVED:
            told.append(f"{label} out of reach, {-reach * 1000:.0f} mm")
            continue
        if not found:
            bad.append(f"{label}: no pull ended at this pair. {how}")
            continue
        clip = pose_clip(bench, name)
        if not clip:
            state = bench.settle()
            bad.append(f"{label}: depth not measured, the clip is open: {(state['issues'] or [f['text'] for f in state['faults']] or ['without a word'])[0]}")
            continue
        near, true = both_depths(world, clip, pair)
        # A prop may go 5 mm into the ground, and nothing else more than the precision of the solver.
        deep = [own for own in Replay(world, clip).crossings(rig.collide, SOLVED) if not ("floor" in (own["what"], own["with"]) and own["value"] <= PROP_GROUND)]
        if deep:
            bad.append(f"{label}: {'; '.join(told_depths(world, clip, deep)[:3])}")
        else:
            told.append(f"{label} {near:.2f}/{true:.2f} mm")
    return bad, told


@row("C5", "held", MIXED, parts=2)
def held_things(bench):
    prop = ("rifle", "shovel")[bench.part[0] - 1]
    body, bad = bench.rig(), []
    frame = open_pose(body)
    for text, degrees in (("upperarm_r.flex", 45), ("upperarm_r.side", 30), ("lowerarm_r.flex", 80)):
        frame[body.dof[text]] = math.radians(degrees)
    name, clip, capsules = prop_on_hand(bench, prop, frame)
    # Only the hand that holds it is left out.
    layers = [layer for layer in body.layers if layer not in ("hand_r", "fingers_r", "thumb_r")] + ["floor"]
    parts = list(dict.fromkeys(own.layer for own in capsules))
    rig = with_shapes(body, [*capsules, ground(body)], [*body.collide, *((part, layer) for part in parts for layer in layers)], [*parts, "floor"])
    frame = clear_hold(rig, closed_hand(body, frame, clip))
    near = [(round(deep * 1000, 1), pair) for deep, pair in nearest_pairs(rig, frame) if deep > -SOLVER_MARGIN]
    if near:
        raise Broken(f"no pose of the right arm keeps the {prop} away from the body: {near[:4]}")
    bench.rewrite(name, lambda data: write_pose(rig, frame, data, "r"))
    clip = bench.solved(name)
    wrong, told = pull_things(bench, name, rig, [(prop, layer) for layer in ("torso", "head", "thigh_l", "calf_l", "thigh_r", "lowerarm_l", "hand_l", "floor")], frame, "r")
    bad += wrong
    copy = plant.copy_of(clip)
    placed = plant_prop(body, copy)
    state = bench.judge(copy, f"c5{prop}x")
    if not any(f["kind"] == "crossing" and {prop, "torso"} == {f["what"], f["with"]} for f in state["faults"]):
        bad.append(f"{prop} planted {placed}: the gate says {brief(state['faults'])}")
    if bad:
        raise Wrong(f"{prop}: {len(told)} hold. " + " | ".join(bad))
    return f"{prop}: " + ", ".join(told) + " (by ik.touch / truly). Planted in the chest: FAIL", "a pull stops with the pair named, at most 0.5 mm, a prop at most 5 mm in the ground, and the planted crossing is a FAIL"


def plant_prop(rig, clip):
    """The held prop moved against its hand so that it lies in the chest. The clip file holds that place, and no joint moves."""
    f = clip.count // 2
    places, turns = rig.pose(clip.frames[f], clip.roots[f])
    i = rig.index["hand_r"]
    clip.head["held"] = [dict(clip.head["held"][0], at=list(turned(back(turns[i]), sub(places[rig.index["spine_04"]], places[i]))))]
    return "in the chest"


@row("C6", "scene", MIXED, parts=3)
def things_of_the_scene(bench):
    """A box or a bar in front of the body. A box of a scene has the form of a flat part of a prop."""
    if bench.part[0] == 3:
        return hand_on_a_thing(bench)
    thing = ("box", "bar")[bench.part[0] - 1]
    shape = {"box": {"from": [0.0, 0.0, 0.1], "to": [0.0, 0.0, -0.1], "radius": 0.15, "flat": [0.0, 0.1, 0.0]}, "bar": {"from": [-0.3, 0.0, 0.0], "to": [0.3, 0.0, 0.0], "radius": 0.02}}[thing]
    at = {"box": (0.0, 1.3, -0.35), "bar": (0.0, 1.3, -0.25)}[thing]  # in front of the chest, where a bent trunk and both hands come first. No source
    body = bench.rig()
    capsules = [scene_shapes(body, thing, shape, at)]
    frame, bad, told = open_pose(body), [], []
    name = bench.add(f"c6{thing}")

    def scene(data):
        data["scene"] = [{"name": thing, "at": [at[0], round(at[1] + HANGS, 4), at[2]], "points": [], "shapes": [shape]}]
    bench.rewrite(name, scene)
    rig = with_shapes(body, capsules, [*body.collide, *((thing, layer) for layer in body.layers)], [thing])
    wrong, right = pull_things(bench, name, rig, [(thing, layer) for layer in ("fingers_r", "lowerarm_l", "torso", "head", "foot_l")], frame, "")
    bad, told = bad + wrong, told + right
    # A prop in the hand against the same thing.
    for text, degrees in (("upperarm_r.flex", 45), ("upperarm_r.side", 45), ("lowerarm_r.flex", 40)):
        frame[body.dof[text]] = math.radians(degrees)
    held, clip, prop = prop_on_hand(bench, "shovel", frame)
    frame = closed_hand(body, frame, clip)
    bench.rewrite(held, scene)
    rig = with_shapes(body, [*prop, *capsules], [*body.collide, *((thing, layer) for layer in body.layers), ("shovel", thing)], ["shovel", thing])
    if max(deep for deep, _ in nearest_pairs(rig, frame)) > 0:
        raise Broken(f"the shovel touches the {thing} where the pull starts")
    wrong, right = pull_things(bench, held, rig, [("shovel", thing)], frame, "r")
    bad, told = bad + wrong, told + right
    if bad:
        raise Wrong(f"{thing}: {len(told)} hold ({', '.join(told)}). " + " | ".join(bad))
    return f"{thing}: " + ", ".join(told) + " (by ik.touch / truly)", "as C2, against a box and a bar, with a hand, the trunk and a prop"


# What the right hand of a standing body holds. Its places lie in front of the right shoulder, no source. `at` and `out` of a point are those of the thing.
BAR = {"from": [-0.15, 0.0, 0.0], "to": [0.15, 0.0, 0.0], "radius": 0.016}
BOX = {"from": [0.0, 0.0, 0.05], "to": [0.0, 0.0, -0.05], "radius": 0.1, "flat": [0.0, 0.1, 0.0]}  # 0.2 m wide and high, 0.1 m deep
ROUND = {"name": "hold", "at": [0.0, 0.0, 0.0], "along": [1.0, 0.0, 0.0], "thickness": 0.032}
SIDE, TOP = {"name": "hold", "at": [0.0, 0.0, 0.05], "out": [0.0, 0.0, 1.0]}, {"name": "hold", "at": [0.0, 0.1, 0.0], "out": [0.0, 1.0, 0.0]}
# Case: the thing, its shape, its points, its place, and the keys of the right hand: a time and a point, or nothing for a free hand. The body passes the
# points beside the thing on the way there and back, and holds `hold`.
HOLDS = {
    "bar": ("bar", BAR, [ROUND], (0.25, 1.1, -0.42), ((0.0, ""), (0.8, "hold"), (1.4, "hold"), (2.2, ""))),
    "bar_stops": ("bar", BAR, [ROUND, {"name": "over", "at": [0.0, 0.10, 0.12]}, {"name": "back", "at": [0.05, -0.05, 0.25]}], (0.25, 1.1, -0.42),
                  ((0.0, ""), (0.8, "back"), (1.3, "over"), (1.9, "hold"), (2.5, "hold"), (3.1, "over"), (3.6, "back"), (4.4, ""))),
    "box_side": ("box", BOX, [SIDE, {"name": "front", "at": [0.05, -0.15, 0.3]}], (0.25, 1.2, -0.55), ((0.0, ""), (1.1, "front"), (1.8, "hold"), (2.4, "hold"), (3.1, "front"), (4.2, ""))),
    "box_top": ("box", BOX, [TOP, {"name": "front", "at": [0.0, 0.1, 0.3]}, {"name": "over", "at": [0.0, 0.24, 0.08]}], (0.25, 0.95, -0.42),
                ((0.0, ""), (0.8, "front"), (1.3, "over"), (1.9, "hold"), (2.5, "hold"), (3.1, "over"), (3.6, "front"), (4.4, ""))),
}


FINGER_IN_THING = 0.002  # metres, GATE-34


def keys_of_a_hold(thing, way):
    """The keys of the clip, and from when to when the hand holds the thing."""
    keys = []
    for moment, point in way:
        right = {"hand": "r", "to": f"{thing}.{point}", "elbow": [0.6, -0.8, 0.2]} if point else {"hand": "r", "free": True}
        # The left elbow bends a little while the right hand holds, or the gate of the frozen limbs keeps the clip out of the game for its still arm.
        bent = {"joints": [{"dof": "lowerarm_l.flex", "degrees": 35}]} if point == "hold" else {}
        keys.append({"time": moment, "hands": [right, {"hand": "l", "free": True}], **bent, **({"pass": True} if point not in ("", "hold") else {})})
    held = [moment for moment, point in way if point == "hold"]
    return keys, held[0], held[-1]


def picture_of_a_hold(bench, name, case, time):
    """The right hand on its thing from its own side, with the shapes of the body, for the eye of a person."""
    bench.editor.do("animation_view", "hand_r")  # this action takes the view as its name
    bench.do("animation_time", name, f"{time:g}")
    if not bench.editor.animation().get("shows_body_shapes"):
        bench.do("animation_wall_shapes", name, "body")
    pictures.ready(bench.editor)
    file = (bench.out / f"c6-hold-{case}.png").resolve()
    bench.editor.look(file)
    bench.note(f"PICTURE {case} at {time:g} s: {file}")


def hand_on_a_thing(bench):
    """A hand goes from the side of a standing body to a thing, stays on it and lets it go. The hand that holds the thing and its fingers lie at most 2 mm in
    it, in any frame, so also on the way there and back (GATE-34 and the decision of the coordinator, 2026-12-31). For the rest of the body it is 0.5 mm.
    A hand that goes straight at a bar goes through it, so that clip has to stay open, with a fault that names both."""
    body, bad, told = bench.rig(), [], []
    own_hand = {"hand_r", "fingers_r", "thumb_r"}
    for case, (thing, shape, points, at, way) in HOLDS.items():
        name = bench.add(f"c6hold{case}")
        keys, begin, end = keys_of_a_hold(thing, way)
        bench.rewrite(name, lambda data: data.update(scene=[{"name": thing, "at": list(at), "points": points, "shapes": [shape]}], keys=keys))
        state, clip = bench.settle(), pose_clip(bench, name)
        named = [own for own in state["faults"] if own["kind"] == "crossing" and thing in (own["what"], own["with"]) and {own["what"], own["with"]} & own_hand]
        if case == "bar":
            if clip or not named:
                bad.append(f"{case}: a hand that goes straight at a bar is {'called solved' if clip else 'open, and no fault names the bar and the hand'}: {brief(state['faults'])} {state['issues'][:2]}")
            else:
                told.append(f"{case}: open as it must be, {brief(named)}")
            continue
        if not clip:
            bad.append(f"{case}: the clip is open: {'; '.join([f['text'] for f in state['faults']][:3] or state['issues'][:3] or [state['error'] or 'without a word'])}")
            continue
        picture_of_a_hold(bench, name, case, (begin + end) / 2)
        rig = with_shapes(body, [scene_shapes(body, thing, shape, at, hangs=False)], [*body.collide, *((thing, layer) for layer in body.layers)], [thing])
        found = Replay(rig, clip).crossings(rig.collide, SOLVED)
        touch = [own for own in found if thing in (own["what"], own["with"]) and {own["what"], own["with"]} & own_hand]
        wrong = [own for own in found if own not in touch or own["value"] > FINGER_IN_THING]
        off = max(min(-pair_depth(rig, clip.at(time)[0], (thing, layer)) for layer in own_hand) for time in (begin, (begin + end) / 2, end))
        deep = max((own["value"] for own in touch), default=0.0)
        said = f"{case}: the hand is {max(off, 0) * 1000:.1f} mm from the {thing} while it holds it, and at most {deep * 1000:.1f} mm in it at any moment"
        if wrong:
            bad.append(f"{said}, and wrong: {brief(wrong)}")
        elif off > SOLVER_MARGIN + 0.001:
            bad.append(f"{said}, so it holds nothing")
        else:
            told.append(said)
    if bad:
        raise Wrong(f"{len(told)} hold ({'; '.join(told)}). " + " | ".join(bad))
    return "; ".join(told), "the hand reaches the thing by its stops, nothing goes into it at any moment, and the straight way through a bar stays open"


@row("C7", "repeat", MIXED)
def a_blocked_pull(bench):
    name = bench.add("c7")
    bench.do("animation_joint", name, "lowerarm_l.flex=70")
    start, told = bench.bytes(name), []
    # A move: the hand to the right through the body. A turn: the arm to the body about one axis.
    for joint, handle, space, action, text in (("hand_l", "move", "world", "animation_move", "x=0.4"), ("upperarm_l", "turn", "local", "animation_turn", "side=-60")):
        place_before = bench.select(name, joint, handle, space)["joint"]["position"]
        first = dict(bench.do(action, name, text))
        first["undo_steps"] = bench.settle()["undo_steps"]
        if first["blocked_by"] != "contact":
            raise Wrong(f"{action} {text}: blocked by '{first['blocked_by']}', applied {first['applied']}")
        held, place, other, clock = bench.bytes(name), bench.editor.animation()["joint"], 0, []
        for _ in range(100):
            begin = time.monotonic()
            reply = bench.do(action, name, text)
            clock.append((time.monotonic() - begin) * 1000)
            other += reply["blocked_by"] != "contact"
        state = bench.settle()
        miss = max(abs(a - b) for a, b in zip([*state["joint"]["position"], *(own["value"] for own in state["joint"]["axes"])], [*place["position"], *(own["value"] for own in place["axes"])]))
        same = bench.bytes(name) == held
        if not same or miss > 1e-6 or other or state["undo_steps"] != first["undo_steps"]:
            raise Wrong(f"after 100 more of {action} {text} the source has {'the same' if same else 'other'} bytes, the joint differs by {miss:.6f}, {other} replies were no contact, {state['undo_steps'] - first['undo_steps']} new steps")
        told.append(f"{action} {text}: 100 repeats identical, {sorted(clock)[50]:.0f} ms each (most {max(clock):.0f})")
        if action == "animation_turn":
            applied = first["applied"][1]
            bench.turn(name, f"side={-applied:.4f}")
            now = bench.bytes(name)
            if now != start:
                old, new = (json.dumps(json.loads(own)["keys"]) for own in (start, now))
                at = next((i for i, (x, y) in enumerate(zip(old, new)) if x != y), min(len(old), len(new)))
                raise Wrong(f"{told[-1]}, and the turn back by {-applied:.2f} degrees does not return the start bytes: …{old[max(at - 60, 0):at + 40]}… became …{new[max(at - 60, 0):at + 40]}…")
            told.append("the turn back gives the start bytes")
        else:
            # Seven joints have many poses for one place of the palm, and an action begins a drag of its own, so the way back leads to the place and
            # not to the numbers. Inside of one drag the way counts from its beginning, and only a mouse stays in one drag (row A10).
            back_state = bench.move(name, "xyz=" + ",".join(f"{-x:.6f}" for x in first["applied"]))
            far = length(sub(back_state["joint"]["position"], place_before))
            if far > 0.004:  # authoring/keys.blood REACH_REST: nearer than this a hand has reached its goal
                raise Wrong(f"{told[-1]}, and the pull back leaves the wrist {far * 1000:.1f} mm from its start")
            told.append(f"the pull back brings the wrist to {far * 1000:.2f} mm of its start")
        now = bench.editor.animation()["undo_steps"]
        while now and bench.bytes(name) != start:
            now = bench.undo(name)["undo_steps"]
        if bench.bytes(name) != start:
            raise Wrong("undo does not give the start bytes")
    gates = book_gates(bench, name)
    return f"{'; '.join(told)}; undo gives the start bytes; {gates}", "identical, back to the start, GATE-10, GATE-11 and GATE-41 pass"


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
