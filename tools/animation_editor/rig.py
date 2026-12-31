"""The skeleton file and the clip file in Python, so that the driver judges a motion without the engine.

The order of the bones and of the joint angles, the meaning of flex, side and twist, and the way a clip is played
follow `armature/skeleton.blood`, `armature/pose.blood` and `animation/clip.blood`. Angles are radians, lengths metres.
"""
import json
import math
from pathlib import Path
import struct

AXES = ("flex", "side", "twist")
REPLAY = 240.0  # animation_check/check.blood PLAYBACK_RATE
IDENTITY = (0.0, 0.0, 0.0, 1.0)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def scale(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def unit(a):
    far = length(a)
    return scale(a, 1.0 / far) if far > 1e-12 else (0.0, 0.0, 0.0)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def times(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def back(q):
    return (-q[0], -q[1], -q[2], q[3])


def turned(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2.0 * (y * vz - z * vy), 2.0 * (z * vx - x * vz), 2.0 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)


def about(axis, angle):
    s = math.sin(angle * 0.5)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(angle * 0.5))


def from_vector(v):
    angle = length(v)
    return about(scale(v, 1.0 / angle), angle) if angle > 1e-9 else IDENTITY


def to_vector(q):
    if q[3] < 0.0:
        q = (-q[0], -q[1], -q[2], -q[3])
    s = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2])
    if s < 1e-9:
        return scale(q, 2.0)
    return scale(q, 2.0 * math.atan2(s, q[3]) / s)


def twist_angle(q, axis):
    angle = 2.0 * math.atan2(dot(q, axis), q[3])
    return angle - 2.0 * math.pi if angle > math.pi else angle + 2.0 * math.pi if angle < -math.pi else angle


def slerp(b, t):
    """From no turn to `b` by the shorter way."""
    return from_vector(scale(to_vector(b), t))


def mirrored(name):
    head, dot_, tail = name.partition(".")
    if head.endswith("_l"):
        head = head[:-1] + "r"
    elif head.endswith("_r"):
        head = head[:-1] + "l"
    return head + dot_ + tail


class Bone:
    __slots__ = ("name", "parent", "rest", "offset", "end", "flex", "side", "aim", "dofs", "twist_first", "twist_of", "bend_of", "share", "group", "local_dofs")


class Skeleton:
    def __init__(self, path):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text())
        self.height = self.data["height"]
        self.bones, self.index, self.dofs, self.dof_names = [], {}, [], []
        for right in (False, True):
            for data in self.data["bones"]:
                if not right or data["name"].endswith("_l"):
                    self._add(data, right)
        for bone in self.bones:
            for key in ("twist_of", "bend_of"):
                name = getattr(bone, key)
                setattr(bone, key, self.index[name] if name else -1)
        self.dof = {name: i for i, name in enumerate(self.dof_names)}
        self.layers, self.collide = [], []
        shapes = [(mirrored(s["layer"]) if right else s["layer"]) for right in (False, True) for s in (self.data.get("shapes") or self.data.get("capsules", []))
                  if not right or s["bone"].endswith("_l")]
        for layer in shapes:
            if layer not in self.layers:
                self.layers.append(layer)
        for right in (False, True):
            for pair in self.data.get("collide", []):
                a, b = (mirrored(name) if right else name for name in pair)
                if (a, b) not in self.collide and (b, a) not in self.collide:
                    self.collide.append((a, b))
        self.capsules = []

    def _add(self, data, right):
        name = mirrored(data["name"]) if right else data["name"]
        point = (lambda p: (-p[0], p[1], p[2])) if right else tuple
        axis = (lambda a: (a[0], -a[1], -a[2])) if right else tuple
        at = tuple(data["at"])
        end = tuple(data["end"]) if data.get("end") else None
        derived = data.get("twist_of") or data.get("bend_of")
        if end is None:
            end = next((tuple(child["at"]) for child in self.data["bones"] if child.get("parent") == data["name"] and not child.get("twist_of") and not child.get("bend_of")), at)
            if derived:
                up = next(bone for bone in self.data["bones"] if bone["name"] == data["parent"])
                if up.get("end"):
                    end = add(at, sub(up["end"], up["at"]))
                else:
                    end = at
        aim = unit(sub(end, at))
        given = tuple(data.get("flex_axis") or (1.0, 0.0, 0.0))
        flex = unit(sub(given, scale(aim, dot(given, aim))))
        across = cross(aim, flex)
        if data.get("side_axis") and dot(data["side_axis"], across) < 0.0:
            across = scale(across, -1.0)
        bone = Bone()
        bone.name, bone.group = name, data.get("group", "")
        parent = data.get("parent", "")
        bone.parent = self.index[mirrored(parent) if right else parent] if parent else -1
        bone.rest = point(at)
        bone.offset = sub(bone.rest, self.bones[bone.parent].rest) if parent else bone.rest
        bone.end = sub(point(end), bone.rest)
        bone.flex, bone.side, bone.aim = axis(flex), axis(across), axis(aim)
        bone.twist_first = data.get("twist_first", False)
        bone.twist_of = (mirrored(data["twist_of"]) if right else data["twist_of"]) if data.get("twist_of") else ""
        bone.bend_of = (mirrored(data["bend_of"]) if right else data["bend_of"]) if data.get("bend_of") else ""
        bone.share = data.get("share", 0.0)
        bone.dofs = [-1, -1, -1]
        self.index[name] = len(self.bones)
        if not parent:
            for letter in "xyz":
                self.dofs.append((len(self.bones), letter, -1e6, 1e6))
                self.dof_names.append(f"{name}.{letter}")
        for k, kind in enumerate(AXES):
            limits = data.get(kind) or []
            if len(limits) == 2:
                bone.dofs[k] = len(self.dofs)
                self.dofs.append((len(self.bones), kind, math.radians(limits[0]), math.radians(limits[1])))
                self.dof_names.append(f"{name}.{kind}")
        self.bones.append(bone)

    def rest_angles(self):
        out = [0.0] * len(self.dofs)
        out[0:3] = self.bones[0].rest
        return out

    def turn(self, bone, angles):
        f, s, t = (angles[d] if d >= 0 else 0.0 for d in bone.dofs)
        swing = from_vector(add(scale(bone.flex, f), scale(bone.side, s))) if f or s else IDENTITY
        if not t:
            return swing
        own = about(bone.aim, t)
        return times(own, swing) if bone.twist_first else times(swing, own)

    def pose(self, angles, root=(0.0, 0.0, 0.0)):
        """The place and the turn of every bone in the world, as two lists. `root` is x, z and yaw of the clip."""
        places, turns, local = [], [], []
        for bone in self.bones:
            q = IDENTITY if bone.twist_of >= 0 or bone.bend_of >= 0 else self.turn(bone, angles)
            local.append(q)
        x, z, yaw = root
        for i, bone in enumerate(self.bones):
            if bone.twist_of >= 0:
                source = self.bones[bone.twist_of]
                local[i] = about(bone.aim, twist_angle(local[bone.twist_of], source.aim) * bone.share)
            elif bone.bend_of >= 0:
                local[i] = slerp(local[bone.bend_of], bone.share)
            if bone.parent < 0:
                own = about((0.0, 1.0, 0.0), yaw)
                places.append(add((x, 0.0, z), turned(own, tuple(angles[0:3]))))
                turns.append(times(own, local[i]))
            else:
                places.append(add(places[bone.parent], turned(turns[bone.parent], bone.offset)))
                turns.append(times(turns[bone.parent], local[i]))
        return places, turns

    def joint_angles(self, bone, q):
        """Flex, side and twist of a turn against the parent, as `Bone.angles` reads them."""
        twist = twist_angle(q, bone.aim)
        undo = about(bone.aim, -twist)
        v = to_vector(times(undo, q) if bone.twist_first else times(q, undo))
        return dot(v, bone.flex), dot(v, bone.side), twist

    def mirror(self, angles):
        """The same pose with left and right exchanged, as `Skeleton.mirror_angles` does it."""
        out = list(angles)
        out[0] = -angles[0]
        for bone in self.bones:
            other = self.bones[self.index[mirrored(bone.name)]]
            for k in range(3):
                if bone.dofs[k] >= 0 and other.dofs[k] >= 0:
                    out[bone.dofs[k]] = -angles[other.dofs[k]] if other is bone and k > 0 else angles[other.dofs[k]]
        return out

    def swing_share(self, bone, angles):
        """1 is the edge of the cone of a joint with flex and side."""
        total = 0.0
        for d in bone.dofs[:2]:
            if d < 0:
                return 0.0
            _, _, lo, hi = self.dofs[d]
            most = hi if angles[d] >= 0 else -lo
            if most <= 0:
                return 0.0
            total += (angles[d] / most) ** 2
        return math.sqrt(total)

    def above(self, names):
        """The bones that carry these, and themselves, from the hips outwards."""
        out = set()
        for name in names:
            i = self.index[name]
            while i >= 0 and i not in out:
                out.add(i)
                i = self.bones[i].parent
        return sorted(out)

    def part_pose(self, angles, bones):
        """`pose` for a few bones from `above`, all others None. None of them may follow another bone."""
        places, turns = [None] * len(self.bones), [None] * len(self.bones)
        for i in bones:
            bone = self.bones[i]
            q = self.turn(bone, angles)
            if bone.parent < 0:
                places[i], turns[i] = tuple(angles[0:3]), q
            else:
                places[i] = add(places[bone.parent], turned(turns[bone.parent], bone.offset))
                turns[i] = times(turns[bone.parent], q)
        return places, turns

    def handles(self):
        """Every bone with a range that does not follow another bone. A chain whose three axes are coupled to one bone is one handle with the name of its group."""
        joints = [i for i, bone in enumerate(self.bones) if any(d >= 0 for d in bone.dofs) and bone.twist_of < 0 and bone.bend_of < 0]
        follows = {}
        for own in self.data.get("couplings", []):
            for right in (False, True):
                a, b = (mirrored(own[key]) if right else own[key] for key in ("dof", "of"))
                follows.setdefault(a.split(".")[0], {})[a.split(".")[1]] = b.split(".")[0]
        chains, out = {}, []
        for i in joints:
            bone = self.bones[i]
            led = follows.get(bone.name, {})
            leader = led.get("flex")
            whole = leader and all(led.get(axis) == leader for axis in AXES) and self.bones[self.index[leader]].group == bone.group
            if whole:
                chains.setdefault(leader, [leader]).append(bone.name)
        members = {name: leader for leader, names in chains.items() for name in names}
        for i in joints:
            name = self.bones[i].name
            if name in members:
                group = self.bones[i].group
                if group not in out:
                    out.append(group)
            else:
                out.append(name)
        return out

    def handle_bones(self, name):
        if name in self.index:
            return [self.index[name]]
        return [i for i, bone in enumerate(self.bones) if bone.group == name and any(d >= 0 for d in bone.dofs)]

    def handle_range(self, name, axis):
        """Low and high in degrees. A chain gives the sum of its bones."""
        k = AXES.index(axis)
        found = [self.dofs[self.bones[i].dofs[k]] for i in self.handle_bones(name) if self.bones[i].dofs[k] >= 0]
        return (math.degrees(sum(d[2] for d in found)), math.degrees(sum(d[3] for d in found))) if found else None

    def chain_shares(self, name, axis):
        """The joint angles that turn with a handle, each with its part of the turn: the spine shares it as the couplings of the file say."""
        k, couplings = AXES.index(axis), {own["dof"]: own for own in self.data.get("couplings", [])}
        own = [(self.bones[i].dofs[k], couplings.get(f"{self.bones[i].name}.{axis}", {}).get("share", 1.0)) for i in self.handle_bones(name) if self.bones[i].dofs[k] >= 0]
        whole = sum(share for _, share in own) if len(own) > 1 else 1.0
        return [(d, share / whole if len(own) > 1 else 1.0) for d, share in own]

    def handle_axes(self, name):
        return [axis for axis in AXES if self.handle_range(name, axis)]

    def adjacent(self, a, b):
        """Two layers whose bones are joined by one joint, or that are parts of one bone."""
        def bones_of(layer):
            out = set()
            for right in (False, True):
                for shape in self.data.get("shapes") or self.data.get("capsules", []):
                    if (mirrored(shape["layer"]) if right else shape["layer"]) == layer and (not right or shape["bone"].endswith("_l")):
                        out.add(self.index[mirrored(shape["bone"]) if right else shape["bone"]])
            return out

        first, second = bones_of(a), bones_of(b)
        if first & second:
            return True

        def above(i, others):
            """The next bone above that carries a shape. A bone without one, such as the collarbone, is passed over."""
            i = self.bones[i].parent
            while i >= 0 and i not in self.shaped:
                i = self.bones[i].parent
            return i in others

        return any(above(i, second) for i in first) or any(above(i, first) for i in second)

    @property
    def shaped(self):
        if not hasattr(self, "_shaped"):
            self._shaped = {self.index[mirrored(s["bone"]) if right else s["bone"]] for right in (False, True) for s in (self.data.get("shapes") or self.data.get("capsules", []))
                            if not right or s["bone"].endswith("_l")}
        return self._shaped


def turned_frame(rig, frame, dofs, by):
    """The frame with some joint angles turned, inside of the ranges and the cones. A joint angle can stand with its share of the turn."""
    out = list(frame)
    for own in dofs:
        d, share = own if isinstance(own, tuple) else (own, 1.0)
        out[d] = min(max(out[d] + by * share, rig.dofs[d][2]), rig.dofs[d][3])
        bone = rig.bones[rig.dofs[d][0]]
        share = rig.swing_share(bone, out)
        if share > 1.0:
            for own in bone.dofs[:2]:
                out[own] /= share
    return out


class Clip:
    def __init__(self, path=None, data=None):
        data = Path(path).read_bytes() if data is None else data
        if data[:4] != b"CLP1":
            raise ValueError(f"{path} is no clip")
        size = struct.unpack_from("<I", data, 4)[0]
        self.head = json.loads(data[8:8 + size])
        at = (8 + size + 3) // 4 * 4
        self.width, self.count, self.step, self.loops = (self.head[key] for key in ("width", "count", "step", "loops"))
        values = struct.unpack_from(f"<{self.width * self.count + 3 * self.count}f", data, at)
        self.frames = [list(values[f * self.width:(f + 1) * self.width]) for f in range(self.count)]
        rest = values[self.width * self.count:]
        self.roots = [tuple(rest[f * 3:f * 3 + 3]) for f in range(self.count)]

    @classmethod
    def of(cls, rig, frames, step):
        """A clip that stands at its place, from poses in even steps."""
        own = cls.__new__(cls)
        own.width, own.count, own.step, own.loops = len(rig.dofs), len(frames), step, False
        own.frames, own.roots = [list(frame) for frame in frames], [(0.0, 0.0, 0.0)] * len(frames)
        own.head = {"name": "", "width": own.width, "count": own.count, "step": step, "loops": False, "events": [], "contacts": [], "held": []}
        return own

    def encode(self):
        """The same bytes as `Clip.encode` for the numbers. The head is written again only when it was changed."""
        head = json.dumps(self.head, separators=(",", ":"), ensure_ascii=False).encode()
        out = b"CLP1" + struct.pack("<I", len(head)) + head
        out += b" " * (-len(out) % 4)
        for frame in self.frames:
            out += struct.pack(f"<{self.width}f", *frame)
        for root in self.roots:
            out += struct.pack("<3f", *root)
        return out

    @property
    def duration(self):
        return self.step * (max(self.count, 2) - 1)

    def at(self, time):
        """The angles and the root at a time, between two frames as the game takes them."""
        if self.count == 1:
            return self.frames[0], self.roots[0]
        t = time % self.duration if self.loops else min(max(time, 0.0), self.duration)
        x = t / self.step
        i = min(int(x), self.count - 2)
        share = min(max(x - i, 0.0), 1.0)
        a, b = self.frames[i], self.frames[i + 1]
        ra, rb = self.roots[i], self.roots[i + 1]
        way = (rb[2] - ra[2] + math.pi) % (2 * math.pi) - math.pi
        return [p + (q - p) * share for p, q in zip(a, b)], (ra[0] + (rb[0] - ra[0]) * share, ra[1] + (rb[1] - ra[1]) * share, ra[2] + way * share)

    def times(self, rate=REPLAY):
        spans = max(round(self.duration * rate), 1)
        return [self.duration * k / spans for k in range(spans + 1)]
