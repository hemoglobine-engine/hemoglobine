"""The gates of plan 28 in Python, over the clip file as the game plays it: 240 poses a second, and between them for crossings.

Nothing here comes from `animation_check`. So a green engine gate and a green result here are two answers and not one.
"""
import json
import math
from pathlib import Path

from . import shapes
from .rig import add, back, cross, dot, length, lerp, scale, sub, times, turned, twist_angle, unit

ANGLE_SLACK = 0.1  # degrees, animation_check/playback.blood HINGE_SLACK
SOLVED = 0.0005  # metres, ik.SOLVED
BOOK_BODY = 0.01  # of the height, GATE-14: what the book accepts between two parts of a body that no solver holds apart


def in_one_hand(a, b):
    """Two layers of the same hand. The gesture places its fingers, and `ik.Solver` leaves these pairs out ("The grip places the fingers of a hand"), so by
    Design 3 of plan 28 they are no lost hold of a solver and have the limit of the book, in solved clips too."""
    return a[-2:] == b[-2:] and all(own[:-2] in ("hand", "fingers", "thumb") for own in (a, b))
SLIDE = 0.005  # metres, FEET-1, docs/animation-compendium/code/check.py SLIP
TOUCH = 0.005  # metres, check.py TOUCH
YAW_ARM, YAW_DRIFT = 0.1, 0.0005  # plan 28 row C8: 0.5 mm at 10 cm
TWIST = 60.0  # degrees, RIG-7
KNEE_OUT = 55.0  # degrees, animation_check/motion.blood knee_twist
BENT_KNEE = 15.0  # degrees, animation_check/motion.blood BENT_KNEE
FINEST = 1.0 / 3840.0  # seconds, a sixteenth of a replay pose. No source


class Found(dict):
    """One fault: kind, what, with, from, to, time, value, limit."""


def note(out, kind, what, time, value, limit, step, other=""):
    """Faults of the same thing that follow each other are one, with its worst moment."""
    for own in reversed(out):
        if own["kind"] == kind and own["what"] == what and own["with"] == other:
            if time - own["to"] <= step * 1.5:
                own["to"] = time
                if abs(value) > abs(own["value"]):
                    own["value"], own["time"] = value, time
                return
            break
    out.append(Found(kind=kind, what=what, **{"with": other}, **{"from": time, "to": time}, time=time, value=value, limit=limit))


class Replay:
    def __init__(self, rig, clip, rate=240.0):
        self.rig, self.clip = rig, clip
        self.times = clip.times(rate)
        self.step = self.times[1] - self.times[0] if len(self.times) > 1 else 0.0
        self.angles = [clip.at(t) for t in self.times]
        if clip.loops:
            self.angles[-1] = (clip.frames[-1], clip.roots[-1])
        self._poses = None

    @property
    def poses(self):
        if self._poses is None:
            self._poses = [self.rig.pose(*own) for own in self.angles]
        return self._poses

    def limits(self):
        """Every joint angle against its range, and flex with side against the cone."""
        out, rig = [], self.rig
        for time, (angles, _) in zip(self.times, self.angles):
            for d in range(3, len(rig.dofs)):
                _, _, lo, hi = rig.dofs[d]
                over = max(angles[d] - hi, lo - angles[d])
                if math.degrees(over) > ANGLE_SLACK:
                    note(out, "limit", rig.dof_names[d], time, math.degrees(angles[d]), math.degrees(hi if angles[d] > hi else lo), self.step)
            for bone in rig.bones:
                if bone.dofs[0] < 0 or bone.dofs[1] < 0:
                    continue
                share = rig.swing_share(bone, angles)
                swing = math.degrees(math.hypot(angles[bone.dofs[0]], angles[bone.dofs[1]]))
                if share > 1.0 and swing - swing / share > ANGLE_SLACK and all(rig.dofs[d][2] - 0.002 <= angles[d] <= rig.dofs[d][3] + 0.002 for d in bone.dofs[:2]):
                    note(out, "limit", bone.name + ".swing", time, swing, swing / share, self.step)
        return out

    def farthest_swing(self):
        """The largest share of a cone in the replay, and its joint. 1 is the edge."""
        return max(((self.rig.swing_share(bone, angles), bone.name) for angles, _ in self.angles for bone in self.rig.bones), default=(0.0, ""))

    def crossings(self, pairs, above=SOLVED):
        """Every pair of layers that lie deeper than `above` in each other, at a replay pose or between two of them.

        Between two poses each pair that could have met there is looked at again in halves: a shape cannot go farther than its two ends go."""
        rig, out, sets = self.rig, [], []
        by_hand = max(above, BOOK_BODY * rig.height)
        most = lambda a, b: by_hand if in_one_hand(a, b) else above
        wanted = {}
        for a, b in pairs:
            wanted.setdefault(a, set()).add(b)
            wanted.setdefault(b, set()).add(a)
        solid = [c for c in rig.capsules if c.layer in wanted]

        def at(k):
            return [(c.layer, c, shapes.ends(rig, c, self.poses[k])) for c in solid]

        def between(time):
            own = self.clip.at(time)
            pose = rig.pose(*own)
            return [(c.layer, c, shapes.ends(rig, c, pose)) for c in solid]

        # A pair is measured again only when its two shapes can have closed the gap that it had: what the ends of both have gone since then is less
        # than the gap. So every pair counts at every pose, and most of them cost nothing.
        room, old, old_time = {}, None, 0.0
        for k, time in enumerate(self.times):
            now = at(k)
            if old is None or len(old) != len(now):
                sets = [(i, j) for i in range(len(now)) for j in range(i) if now[j][0] in wanted.get(now[i][0], ())]
                room = {pair: 0.0 for pair in sets}
                went = [0.0] * len(now)
            else:
                went = [max(length(sub(a[2][e], b[2][e])) for e in (0, 1)) for a, b in zip(now, old)]
            near = []
            for pair in sets:
                i, j = pair
                way = went[i] + went[j]
                left = room[pair] - way
                if left > 0.0 and old is not None:
                    room[pair] = left
                    continue
                a, b = now[i], now[j]
                deep = shapes.depth(a[1], a[2], b[1], b[2])
                limit = most(a[0], b[0])
                if deep > limit:
                    note(out, "crossing", a[0], time, deep, limit, self.step, b[0])
                elif old is not None and self._can_meet(way, room[pair], -deep, limit):
                    near.append((pair, room[pair], -deep, limit))
                room[pair] = -deep
            if old is not None and near:
                self._between(between, (old_time, old), (time, now), near, out)
            old, old_time = now, time
        return out

    @staticmethod
    def _can_meet(way, before, after, above):
        """Between two moments two shapes lie deepest when they first close the gap from before and then open the one after it."""
        return (way - before - after) / 2 > above

    def _between(self, between, start, end, near, out):
        (start_time, first), (end_time, last) = start, end
        if end_time - start_time < 2 * FINEST:
            return
        middle_time = (start_time + end_time) / 2
        middle = between(middle_time)
        gone = lambda i, a, b: max(length(sub(a[i][2][e], b[i][2][e])) for e in (0, 1))
        left, right = [], []
        for (i, j), before, after, limit in near:
            deep = shapes.depth(middle[i][1], middle[i][2], middle[j][1], middle[j][2])
            if deep > limit:
                note(out, "crossing", middle[i][0], middle_time, deep, limit, self.step, middle[j][0])
                continue
            if self._can_meet(gone(i, first, middle) + gone(j, first, middle), before, -deep, limit):
                left.append(((i, j), before, -deep, limit))
            if self._can_meet(gone(i, middle, last) + gone(j, middle, last), -deep, after, limit):
                right.append(((i, j), -deep, after, limit))
        if left:
            self._between(between, start, (middle_time, middle), left, out)
        if right:
            self._between(between, (middle_time, middle), end, right, out)

    def slides(self):
        """The widest way of each sole point over each whole declared contact, peak to peak, and how far the foot turns in it."""
        rig, out = self.rig, []
        names = [foot[key] if side == "l" else foot[key][:-1] + "r" for side in "lr" for foot in rig.data.get("feet", []) for key in ("bone",)]
        points = [[(p if side == "l" else p[:-1] + "r") for p in foot["points"]] for side in "lr" for foot in rig.data.get("feet", [])]
        for contact in self.clip.head.get("contacts", []):
            foot = names[contact["foot"]]
            inside = [k for k, t in enumerate(self.times) if contact["from"] - 1e-6 <= t <= contact["to"] + 1e-6]
            worst = 0.0
            for name in points[contact["foot"]]:
                if name not in rig.soles:
                    continue
                bone, local = rig.soles[name]
                way = [add(self.poses[k][0][bone], turned(self.poses[k][1][bone], local)) for k in inside]
                low = max(min((p[1] for p in way), default=0.0), 0.0)
                # As `check.py` counts a contact: a point still comes down or already lifts off while it is more than 1 mm above its lowest place.
                while way and way[0][1] > low + 0.001:
                    way.pop(0)
                while way and way[-1][1] > low + 0.001:
                    way.pop()
                down = [p for p in way if p[1] <= low + TOUCH]
                worst = max(worst, max((math.hypot(p[0] - q[0], p[2] - q[2]) for p in down for q in down[::4]), default=0.0))
            i = rig.index[foot]
            turns = []
            for k in inside:
                front = turned(self.poses[k][1][i], (0.0, 0.0, -1.0))
                turns.append(math.atan2(-front[0], -front[2]))
            out.append({"foot": foot, "from": contact["from"], "to": contact["to"], "slide": worst, "yaw": (max(turns) - min(turns)) * YAW_ARM if turns else 0.0})
        return out

    def twists(self):
        """The largest twist about a limb between two bones that share skin (RIG-7), as degrees and their names."""
        rig, worst = self.rig, (0.0, "", "")
        for joint in ("upperarm", "lowerarm", "thigh"):
            for side in "lr":
                i = rig.index.get(f"{joint}_{side}")
                if i is None:
                    continue
                bone = rig.bones[i]
                chain = sorted((b for b in range(len(rig.bones)) if rig.bones[b].parent == i and rig.bones[b].twist_of >= 0), key=lambda b: dot(rig.bones[b].offset, bone.aim))
                own = [b for b in chain if rig.bones[b].twist_of == i]
                order = own + [i] + [b for b in chain if rig.bones[b].twist_of != i]
                if len(order) > len(own) + 1:
                    order.append(rig.bones[order[-1]].twist_of)
                for _, turns in self.poses:
                    for a, b in zip(order, order[1:]):
                        angle = abs(math.degrees(twist_angle(times(back(turns[a]), turns[b]), rig.bones[b].aim)))
                        if angle > worst[0]:
                            worst = (angle, rig.bones[a].name, rig.bones[b].name)
        return worst

    def flips(self):
        """Joints whose angle jumps by more than half a turn between two stored frames, or whose turns lie on opposite sides (TIME-5)."""
        out, rig, clip = [], self.rig, self.clip
        for f in range(1, clip.count):
            for bone in rig.bones:
                if bone.twist_of >= 0 or bone.bend_of >= 0 or all(d < 0 for d in bone.dofs):
                    continue
                by = max(abs(clip.frames[f][d] - clip.frames[f - 1][d]) for d in bone.dofs if d >= 0)
                if by > math.pi or by > 1.0 and sum(x * y for x, y in zip(rig.turn(bone, clip.frames[f]), rig.turn(bone, clip.frames[f - 1]))) < 0:
                    out.append((bone.name, f * clip.step, math.degrees(by)))
        return out

    def limb_ranges(self):
        """How far the joint of a limb that turns most turns in the clip, in degrees."""
        rig, out = self.rig, {}
        for side in "lr":
            for limb in rig.data.get("limbs", []):
                name, root, end = ((limb[key] if side == "l" else limb[key][:-1] + "r") for key in ("name", "root", "end"))
                i, stop, bones = rig.index[end], rig.index[root], []
                while True:
                    bones.append(i)
                    if i == stop:
                        break
                    i = rig.bones[i].parent
                dofs = [d for b in bones for d in rig.bones[b].dofs if d >= 0]
                out[name] = max(math.degrees(max(f[d] for f in self.clip.frames) - min(f[d] for f in self.clip.frames)) for d in dofs)
        return out

    def knees_out(self):
        """The largest angle between the way that a bent knee points and the front of the hips, seen along the thigh."""
        rig, worst = self.rig, {}
        for side in "lr":
            hip, knee, ankle = (rig.index[f"{name}_{side}"] for name in ("thigh", "calf", "foot"))
            worst[side] = (0.0, 0.0)
            for time, (places, turns) in zip(self.times, self.poses):
                angle = knee_out(places[hip], places[knee], places[ankle], turns[0])
                if angle is not None and angle > worst[side][0]:
                    worst[side] = (angle, time)
        return worst


def knee_out(hip, knee, ankle, hips_turn):
    """Plan 28 row L10. The bend of the knee points forward when the shin goes backward from the line of the thigh."""
    thigh, shin = unit(sub(knee, hip)), unit(sub(ankle, knee))
    if math.degrees(math.acos(max(-1.0, min(1.0, dot(thigh, shin))))) <= BENT_KNEE:
        return None
    ahead = scale(sub(shin, scale(thigh, dot(shin, thigh))), -1.0)
    # `front_of_leg`: the front of the hips, swung as the thigh swings from hanging straight down.
    along = turned(back(hips_turn), thigh)
    down = (0.0, -1.0, 0.0)
    axis, share = cross(down, along), dot(down, along)
    q = (*axis, 1.0 + share)
    size = math.sqrt(sum(x * x for x in q))
    front = turned(tuple(x / size for x in q), (0.0, 0.0, -1.0)) if size > 1e-6 else (0.0, 0.0, 1.0)
    way = turned(hips_turn, front)
    way = sub(way, scale(thigh, dot(way, thigh)))
    if length(way) < 1e-6 or length(ahead) < 1e-6:
        return None
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(unit(ahead), unit(way))))))


class Prop:
    """The solid parts of a prop file as capsules in the frame of its grip. A flat part becomes a row of sticks along its longest side."""

    def __init__(self, path):
        data = json.loads(Path(path).read_text())
        self.name, self.parts = data["name"], []
        for shape in data.get("shapes", []):
            if shape.get("flat"):
                self.parts += box_sticks(shape)
            else:
                self.parts.append((tuple(shape["from"]), tuple(shape["to"]), shape["radius"]))

    def placed(self, place, turn, layer):
        out = []
        for a, b, r in self.parts:
            own = shapes.Capsule("", layer, a, b, r, r)
            out.append((layer, own, (add(place, turned(turn, a)), add(place, turned(turn, b)))))
        return out


def box_sticks(shape):
    """`grip.shape_of`: a box from `from` to `to`, `radius` wide to each side and as thick as `flat` is long. Sticks fill it from inside, so what they touch the box touches."""
    a, b, flat = tuple(shape["from"]), tuple(shape["to"]), tuple(shape["flat"])
    along, thick = unit(sub(b, a)), length(flat)
    across = unit(cross(flat, along))
    wide, deep, way = (shape["radius"], thick, across) if shape["radius"] >= thick else (thick, shape["radius"], unit(sub(flat, scale(along, dot(flat, along)))))
    inset = min(deep, length(sub(b, a)) / 2)
    a, b = add(a, scale(along, inset)), sub(b, scale(along, inset))
    count = max(int(math.ceil((wide - deep) / max(deep, 1e-4))), 0)
    offsets = [0.0] if count == 0 else [(wide - deep) * (2.0 * i / count - 1.0) for i in range(count + 1)]
    return [(add(a, scale(way, x)), add(b, scale(way, x)), deep) for x in offsets]

