"""Faults for the gates (WORK-12), each planted into a copy of a clip file. The original is never written.

Every function takes a `Clip`, changes it and gives back what a gate must say: the kind of the fault, the names that must be in it, and the time.
"""
import copy
import math
from pathlib import Path
import random

from . import shapes
from .rig import Clip

ANKLE, KNEE_OUT, SLIDE, TWIST = 35.5, 61.8, 0.008, 61.0  # plan 28, Context and rows L5, L10, C8, C9
YAW = 0.001  # metres at 10 cm, twice the 0.5 mm of row C8
LIFT = 0.012  # metres, more than check.py TOUCH of 5 mm, so the foot is off the ground. No source
DEEP = 0.03  # metres, more than 0.01 H, the overlap that GATE-14 accepts for a body of 1.78 m. No source


def middle(clip):
    return clip.count // 2


def ankle(rig, clip, side="l"):
    """The ankle at 35.5 degrees toes up for one frame, where 32 is the limit."""
    f = middle(clip)
    clip.frames[f][rig.dof[f"foot_{side}.flex"]] = math.radians(ANKLE)
    bone = rig.bones[rig.index[f"foot_{side}"]]
    for d in bone.dofs[1:]:
        clip.frames[f][d] = 0.0
    return "limit", [f"foot_{side}"], f * clip.step, ANKLE


def past(rig, clip, name, by=5.0):
    """One joint axis past the high end of its range for one frame."""
    f = middle(clip)
    d = rig.dof[name]
    clip.frames[f][d] = rig.dofs[d][3] + math.radians(by)
    return "limit", [name.split(".")[0]], f * clip.step, math.degrees(clip.frames[f][d])


def cone(rig, clip, bone, share=0.9):
    """Flex and side inside of their own ranges, and together outside of the cone."""
    f = middle(clip)
    for d in rig.bones[rig.index[bone]].dofs[:2]:
        clip.frames[f][d] = rig.dofs[d][3] * share
    return "limit", [bone], f * clip.step, share * math.sqrt(2)


def knee(rig, clip, side="l"):
    """The knee turned 61.8 degrees from the front of the hips, with a bent knee so that it has a direction. The twist of the thigh is found by halves."""
    from .replay import knee_out
    f = middle(clip)
    names = [rig.index[f"{name}_{side}"] for name in ("thigh", "calf", "foot")]
    thigh = rig.bones[names[0]]
    frame = clip.frames[f]
    frame[thigh.dofs[0]], frame[thigh.dofs[1]] = math.radians(20.0), 0.0
    frame[rig.dof[f"calf_{side}.flex"]] = math.radians(60.0)
    low, high = 0.0, math.radians(120.0)
    for _ in range(40):
        frame[thigh.dofs[2]] = (low + high) / 2
        places, turns = rig.pose(frame, clip.roots[f])
        out = knee_out(*(places[i] for i in names), turns[0])
        low, high = (frame[thigh.dofs[2]], high) if (out or 0.0) < KNEE_OUT else (low, frame[thigh.dofs[2]])
    return "knee", [f"_{side}"], f * clip.step, KNEE_OUT


def _slide(clip, ways, lifts=None):
    """Moves the whole body over the ground, so every foot that stands slides by the same way."""
    for f, way in enumerate(ways):
        x, z, yaw = clip.roots[f]
        clip.roots[f] = (x, z + way, yaw)
        if lifts:
            clip.frames[f][1] += lifts[f]


def slide_ramp(rig, clip):
    """0 to 8 mm over the contact."""
    last = clip.count - 1
    _slide(clip, [SLIDE * f / last for f in range(clip.count)])
    return "slide", ["foot"], 0.0, SLIDE


def slide_both_ways(rig, clip):
    """From the start to -4 mm and then to +4 mm. Counted from the first frame this is 4 mm, and peak to peak it is 8."""
    last, turn = clip.count - 1, max((clip.count - 1) // 3, 1)
    half = SLIDE / 2
    _slide(clip, [-half * f / turn if f <= turn else -half + SLIDE * (f - turn) / (last - turn) for f in range(clip.count)])
    return "slide", ["foot"], 0.0, SLIDE


def slide_split(rig, clip):
    """4 mm, then the feet leave the ground for three frames while the clip says that they stand, then 4 mm more."""
    last, cut = clip.count - 1, clip.count // 2
    half = SLIDE / 2
    lifts = [LIFT if abs(f - cut) <= 1 else 0.0 for f in range(clip.count)]
    ways = [half * min(f / max(cut - 2, 1), 1.0) if f <= cut else half + half * max(f - cut - 1, 0) / max(last - cut - 1, 1) for f in range(clip.count)]
    _slide(clip, ways, lifts)
    return "slide", ["foot"], 0.0, SLIDE


def twist(rig, clip, side="l"):
    """61 degrees between two bones that share the skin of the forearm. The hand gives them their twist by its own share, so the hand itself
    turns by 152.5 degrees and is past its range too: a gate names both."""
    chain = sorted(bone.share for bone in rig.bones if bone.twist_of == rig.index[f"hand_{side}"])
    widest = max(b - a for a, b in zip([0.0, *chain], [*chain, 1.0]))
    for f in range(clip.count):
        frame = clip.frames[f]
        way = min(1.0, 4.0 * min(f, clip.count - 1 - f) / max(clip.count - 1, 1))
        frame[rig.dof[f"hand_{side}.twist"]] = math.radians(TWIST / widest) * way
        frame[rig.dof[f"hand_{side}.flex"]] *= 1.0 - way
        frame[rig.dof[f"hand_{side}.side"]] *= 1.0 - way
    return "twist", [f"_{side}"], middle(clip) * clip.step, TWIST


def twist_thigh(rig, clip, side="l"):
    """The same at the hip: the bone near the socket turns back by its share, and the rest lies between it and the thigh."""
    back_share = max(-bone.share for bone in rig.bones if bone.twist_of == rig.index[f"thigh_{side}"])
    d = rig.dof[f"thigh_{side}.twist"]
    for f, frame in enumerate(clip.frames):
        way = min(1.0, 4.0 * min(f, clip.count - 1 - f) / max(clip.count - 1, 1))
        frame[d] = math.radians(TWIST / max(back_share, 1.0 - back_share)) * way
    return "twist", [f"_{side}"], middle(clip) * clip.step, TWIST


def yaw_drift(rig, clip, side="l"):
    """The body turns about its left ankle by 1 mm at 10 cm, twice what MOVE-4 leaves. No point of a sole goes 5 mm, so only the turn is a fault."""
    ankle_at = rig.pose(clip.frames[0], clip.roots[0])[0][rig.index[f"foot_{side}"]]
    last = max(clip.count - 1, 1)
    for f, (x, z, yaw) in enumerate(clip.roots):
        turn = YAW / 0.1 * f / last
        s, c = math.sin(turn), math.cos(turn)
        dx, dz = x - ankle_at[0], z - ankle_at[2]
        clip.roots[f] = (ankle_at[0] + c * dx + s * dz, ankle_at[2] - s * dx + c * dz, yaw + turn)
    return "slide", ["foot", "at 10 cm"], 0.0, YAW


def flip(rig, clip):
    """The hips stand where they stood, but their angle is a whole turn further. The game goes through all of it in one frame."""
    d = rig.dof["pelvis.twist"] if "pelvis.twist" in rig.dof else next(i for i, own in enumerate(rig.dofs) if own[0] == 0 and own[1] == "twist")
    f = middle(clip)
    for own in range(f, clip.count):
        clip.frames[own][d] += 2.0 * math.pi
    return "flip", [rig.bones[0].name], f * clip.step, 360.0


def frozen(rig, clip, limb="arm_l"):
    """The left arm as it is in the first frame, for the whole clip."""
    data = rig.data["limbs"]
    side = limb[-1]
    own = next(row for row in data if row["name"][:-1] + side == limb)
    i, stop = rig.index[own["end"][:-1] + side], rig.index[own["root"][:-1] + side]
    while True:
        for d in rig.bones[i].dofs:
            if d >= 0:
                for frame in clip.frames:
                    frame[d] = clip.frames[0][d]
        if i == stop:
            break
        i = rig.bones[i].parent
    return "frozen", [limb], 0.0, 0.0


def limb_dofs(rig, layer):
    """The joint angles that move a layer against the trunk, from the trunk outwards."""
    chain, seen = [], {c.bone for c in rig.capsules if c.layer == layer}
    i = max(rig.index[name] for name in seen)
    if layer in ("torso", "neck", "head"):
        return [d for bone in rig.bones if bone.group in ("neck", "head") for d in bone.dofs if d >= 0] if layer != "torso" else []
    while i > 0 and rig.bones[i].group != "spine":
        chain.append(i)
        i = rig.bones[i].parent
    return [d for i in reversed(chain) for d in rig.bones[i].dofs if d >= 0]


def cross_pose(rig, frame, pair, deep=DEEP, seed=1, tries=6, spine_turns=True):
    """A legal pose near `frame` in which the two layers lie `deep` in each other, or the nearest that was found, and its depth.

    It turns the joints of both layers one after the other by smaller and smaller steps, and starts again from other angles when that ends too early."""
    a = [c for c in rig.capsules if c.layer == pair[0]]
    b = [c for c in rig.capsules if c.layer == pair[1]]
    # The search looks at one finger of the four, which is enough to bring a hand to a place. The depth at the end is that of all shapes.
    few = lambda own: [c for c in own if c.bone.startswith("middle")] if len(own) > 6 and any(c.bone.startswith("middle") for c in own) else own
    all_a, all_b, a, b = a, b, few(a), few(b)
    dofs = list(dict.fromkeys(limb_dofs(rig, pair[0]) + limb_dofs(rig, pair[1])))
    spine = [d for bone in rig.bones if bone.group == "spine" for d in bone.dofs[:1] if d >= 0]
    if spine_turns and any("calf" in name or "foot" in name or "thigh" in name for name in pair):
        dofs += spine
    if not dofs and spine_turns:  # the trunk against a thing of the world: only the spine moves
        dofs = [d for bone in rig.bones if bone.group == "spine" for d in bone.dofs if d >= 0]
    choice = random.Random(f"{seed}{pair}")
    carriers = rig.above({c.bone for c in all_a + all_b})
    joints = [bone for bone in rig.bones if any(d in dofs for d in bone.dofs)]

    def depth_of(angles):
        pose = rig.part_pose(angles, carriers)
        ends_b = [(c, shapes.ends(rig, c, pose)) for c in b]
        return max(shapes.axis_depth(c, own, other, ends) for c in a for own in [shapes.ends(rig, c, pose)] for other, ends in ends_b)

    def legal(angles):
        out = list(angles)
        for bone in joints:
            for d in bone.dofs:
                if d in dofs:
                    out[d] = min(max(out[d], rig.dofs[d][2]), rig.dofs[d][3])
            share = rig.swing_share(bone, out)
            if share > 1.0:
                for d in bone.dofs[:2]:
                    if d in dofs:
                        out[d] /= share
        return out

    best, best_depth = legal(frame), depth_of(legal(frame))
    for attempt in range(tries):
        angles = best if attempt == 0 else legal([choice.uniform(rig.dofs[d][2], rig.dofs[d][3]) if d in dofs else x for d, x in enumerate(frame)])
        depth, step = depth_of(angles), math.radians(30.0)
        while step > math.radians(0.5) and depth < deep:
            better = False
            for d in dofs:
                for way in (step, -step):
                    moved = list(angles)
                    moved[d] += way
                    moved = legal(moved)
                    own = depth_of(moved)
                    if own > depth + 1e-6:
                        angles, depth, better = moved, own, True
                        break
                if depth >= deep:
                    break
            if not better:
                step /= 2
        if depth > best_depth:
            best, best_depth = angles, depth
        if best_depth >= deep:
            break
    pose = rig.part_pose(best, carriers)
    return best, max(shapes.depth(p, shapes.ends(rig, p, pose), q, shapes.ends(rig, q, pose)) for p in all_a for q in all_b)


def crossing(rig, clip, pair, deep=DEEP, known=None):
    """The two layers in each other from a third to two thirds of the clip, with a straight way there and back. `known` is a pose with its depth from an earlier search."""
    pose, depth = known or cross_pose(rig, clip.frames[middle(clip)], pair, deep)
    first, last = clip.count // 3, clip.count - 1 - clip.count // 3
    for f in range(clip.count):
        share = 1.0 if first <= f <= last else f / first if f < first else (clip.count - 1 - f) / max(clip.count - 1 - last, 1)
        clip.frames[f] = [x + (y - x) * share for x, y in zip(clip.frames[f], pose)]
    return "crossing", list(pair), middle(clip) * clip.step, depth


PLANTS = {"ankle": ankle, "knee": knee, "slide_ramp": slide_ramp, "slide_both_ways": slide_both_ways, "slide_split": slide_split, "yaw_drift": yaw_drift, "twist": twist, "twist_thigh": twist_thigh, "flip": flip, "frozen": frozen}


def pair_classes(rig):
    """One pair for each class: the same two kinds of layers on any sides count as one, so left with left and left with right are two."""
    out = {}
    for a, b in rig.collide:
        kind = tuple(sorted((a.rsplit("_", 1)[0] if a[-2:] in ("_l", "_r") else a, b.rsplit("_", 1)[0] if b[-2:] in ("_l", "_r") else b)))
        same = a[-2:] == b[-2:] if a[-2:] in ("_l", "_r") and b[-2:] in ("_l", "_r") else None
        out.setdefault((kind, same), (a, b))
    return list(out.values())


def copy_of(clip):
    return copy.deepcopy(clip)


def write(clip, folder, name):
    """A copy with a name of its own. The name stands in the head too, since the editor refuses a clip whose name is another."""
    clip.head = dict(clip.head, name=name)
    path = Path(folder) / f"{name}.clip"
    path.write_bytes(clip.encode())
    return path


def read(path):
    return Clip(path)
