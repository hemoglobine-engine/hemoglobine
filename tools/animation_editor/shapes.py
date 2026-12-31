"""The capsules of a body, measured from its skin as `armature/measure.blood` and `body_measure` do it, and the touches between them."""
import hashlib
import json
import math
from pathlib import Path
import struct

from .rig import add, cross, dot, length, lerp, mirrored, scale, sub, turned, unit

ROUNDS, DAMPING, MOST_DAMPING, SETTLED = 100, 1e-3, 1e6, 1e-4  # body_measure/capsule_fit.blood
REST_ROUNDS, REST_TOUCH, SOLE_GIVES = 16, 1e-5, 0.003  # armature/measure.blood
VERSION = 2


class Capsule:
    __slots__ = ("bone", "layer", "a", "b", "ra", "rb", "number")

    def __init__(self, bone, layer, a=(0, 0, 0), b=(0, 0, 0), ra=0.0, rb=0.0, number=0):
        self.bone, self.layer, self.a, self.b, self.ra, self.rb, self.number = bone, layer, tuple(a), tuple(b), ra, rb, number

    def row(self):
        return [self.bone, self.layer, *self.a, *self.b, self.ra, self.rb]


def closest(a0, a1, b0, b1):
    d1, d2, r = sub(a1, a0), sub(b1, b0), sub(a0, b0)
    a, e, f = dot(d1, d1), dot(d2, d2), dot(d2, r)
    clamp = lambda x: 0.0 if x < 0.0 else 1.0 if x > 1.0 else x
    if a < 1e-10 and e < 1e-10:
        return 0.0, 0.0
    if a < 1e-10:
        return 0.0, clamp(f / e)
    c = dot(d1, r)
    if e < 1e-10:
        return clamp(-c / a), 0.0
    b = dot(d1, d2)
    whole = a * e - b * b
    s = clamp((b * f - c * e) / whole) if whole > 1e-10 else 0.5
    t = (b * s + f) / e
    if t < 0.0:
        return clamp(-c / a), 0.0
    if t > 1.0:
        return clamp((b - c) / a), 1.0
    return s, t


def _nearest(fit, p):
    a, b, ra, rb = fit
    line = sub(b, a)
    long = dot(line, line)
    share = min(max(dot(sub(p, a), line) / long, 0.0), 1.0) if long > 1e-10 else 0.0
    out = sub(p, add(a, scale(line, share)))
    far = length(out)
    return share, (scale(out, 1.0 / far) if far > 1e-9 else (0.0, 0.0, 0.0)), far - (ra + (rb - ra) * share)


def _miss(fit, skin):
    return sum(_nearest(fit, p)[2] ** 2 * area for p, area in skin)


def _solve(h, x):
    n = 8
    for k in range(n):
        if h[k][k] <= 1e-12:
            return None
        pivot = math.sqrt(h[k][k])
        for j in range(k, n):
            h[k][j] /= pivot
        for i in range(k + 1, n):
            share = h[k][i]
            for j in range(i, n):
                h[i][j] -= share * h[k][j]
    for i in range(n):
        x[i] /= h[i][i]
        for j in range(i + 1, n):
            x[j] -= h[i][j] * x[i]
    for i in reversed(range(n)):
        x[i] = (x[i] - sum(h[i][j] * x[j] for j in range(i + 1, n))) / h[i][i]
    return x


def _step(fit, skin, damping):
    h, x = [[0.0] * 8 for _ in range(8)], [0.0] * 8
    for p, area in skin:
        share, out, miss = _nearest(fit, p)
        row = (out[0] * (1 - share), out[1] * (1 - share), out[2] * (1 - share), out[0] * share, out[1] * share, out[2] * share, 1 - share, share)
        for i in range(8):
            own = row[i] * area
            if own:
                x[i] += own * miss
                line = h[i]
                for k in range(i, 8):
                    line[k] += own * row[k]
    for i in range(8):
        h[i][i] += damping * (h[i][i] + 1e-6)
    x = _solve(h, x)
    return x and (add(fit[0], x[0:3]), add(fit[1], x[3:6]), fit[2] + x[6], fit[3] + x[7])


def _bounded(fit, skin, symmetric):
    a, b, ra, rb = fit
    line = sub(b, a)
    long = dot(line, line)
    if long >= 1e-12:
        shares = [dot(sub(p, a), line) / long for p, _ in skin]
        low, high = min(shares), max(shares)
        start, stop = (min(max(x, low), high) for x in (0.0, 1.0))
        a, b, ra, rb = lerp(a, b, start), lerp(a, b, stop), ra + (rb - ra) * start, ra + (rb - ra) * stop
    if symmetric:
        flip = lambda p: (-p[0], p[1], p[2])
        line = sub(b, a)
        other = (flip(b), flip(a), rb, ra) if line[0] ** 2 > line[1] ** 2 + line[2] ** 2 else (flip(a), flip(b), ra, rb)
        a, b, ra, rb = lerp(a, other[0], 0.5), lerp(b, other[1], 0.5), (ra + other[2]) / 2, (rb + other[3]) / 2
    return a, b, ra, rb


def _fit(skin, aim, starts, symmetric):
    whole = sum(area for _, area in skin)
    skin = [(p, area / whole) for p, area in skin]
    middle = (0.0, 0.0, 0.0)
    for p, area in skin:
        middle = add(middle, scale(p, area))
    best, least = None, math.inf
    for axis in starts:
        along = [dot(sub(p, middle), axis) for p, _ in skin]
        radius = sum(length(sub(sub(p, middle), scale(axis, x))) * area for (p, area), x in zip(skin, along))
        fit = _bounded((add(middle, scale(axis, min(along))), add(middle, scale(axis, max(along))), radius, radius), skin, symmetric)
        miss, damping = _miss(fit, skin), DAMPING
        for _ in range(ROUNDS):
            moved = _step(fit, skin, damping)
            moved = _bounded(moved, skin, symmetric) if moved else fit
            left = _miss(moved, skin) if moved[2] > 0 and moved[3] > 0 else math.inf
            if left < miss:
                done = miss - left < SETTLED * miss
                fit, miss, damping = moved, left, damping * 0.1
                if done:
                    break
            else:
                damping *= 10.0
                if damping > MOST_DAMPING:
                    break
        if miss < least:
            least, best = miss, fit
    a, b, ra, rb = best
    return best if dot(sub(b, a), aim) >= 0 else (b, a, rb, ra)


def _skins(rig, path):
    data = Path(path).read_bytes()
    if data[:4] != b"BDM1":
        raise ValueError(f"{path} is no body mesh")
    size = struct.unpack_from("<I", data, 4)[0]
    head = json.loads(data[8:8 + size])
    at = (8 + size + 3) // 4 * 4
    level = head["levels"][0]
    n = level["points"]
    flat = struct.unpack_from(f"<{n * 3}f", data, at)
    points = [flat[i * 3:i * 3 + 3] for i in range(n)]
    ids, shares, corners = at + n * 24, at + n * 28, at + n * 36
    corner = struct.unpack_from(f"<{level['triangles'] * 3}I", data, corners)
    areas = [0.0] * n
    for part in level["parts"]:
        if part.get("material") == "eye":
            continue
        for t in range(part["first"], part["first"] + part["count"]):
            a, b, c = corner[t * 3:t * 3 + 3]
            own = length(cross(sub(points[b], points[a]), sub(points[c], points[a]))) / 6.0
            areas[a] += own
            areas[b] += own
            areas[c] += own
    bones = [rig.index[name] for name in head["bones"]]

    def carriers(i, share):
        bone = rig.bones[i]
        if bone.bend_of >= 0:
            return carriers(bone.bend_of, share * bone.share) + carriers(bone.parent, share * (1 - bone.share))
        if bone.twist_of >= 0:
            return carriers(bone.parent, share)
        return [(i, share)]

    carried = [carriers(i, 1.0) for i in range(len(rig.bones))]
    out = [[] for _ in rig.bones]
    for i in range(n):
        if areas[i] <= 0:
            continue
        loads = {}
        for k in range(4):
            share = data[shares + i * 4 + k]
            if share:
                for bone, part in carried[bones[data[ids + i * 4 + k]]]:
                    loads[bone] = loads.get(bone, 0.0) + share / 255.0 * part
        out[max(loads, key=lambda b: (loads[b], -b))].append((points[i], areas[i]))
    return out


def measure(rig):
    """The capsules of the body that the skeleton file names, in the order of the file, as they fit the skin. This takes minutes."""
    mesh = (rig.path.resolve().parent / rig.data["body"]).resolve()
    skins = _skins(rig, mesh)
    capsules = []
    for right in (False, True):
        for shape in rig.data["shapes"]:
            if right and not shape["bone"].endswith("_l"):
                continue
            side = mirrored if right else str
            bone = rig.bones[rig.index[side(shape["bone"])]]
            skin = [p for name in (shape.get("of") or [shape["bone"]]) for p in skins[rig.index[side(name)]]]
            middle = mirrored(bone.name) == bone.name
            a, b, ra, rb = _fit(skin, bone.aim, [bone.aim, bone.flex, bone.side], middle)
            capsules.append(Capsule(bone.name, side(shape["layer"]), sub(a, bone.rest), sub(b, bone.rest), ra, rb, len(capsules)))
    return capsules, _soles(rig, skins)


def _soles(rig, skins):
    """Heel, inner and outer ball and toe of each foot, as (bone, place in the bone)."""
    out = {}
    for right in (False, True):
        for foot in rig.data.get("feet", []):
            side = mirrored if right else str
            bone, toe = rig.index[side(foot["bone"])], rig.index[side(foot.get("toe") or foot["bone"])]
            low = min(p[1] for i in (bone, toe) for p, _ in skins[i])
            limit = low + rig.height * SOLE_GIVES
            under = {i: [p for p, _ in skins[i] if p[1] <= limit] for i in (bone, toe)}
            foot_skin, toe_skin = under[bone] or under[toe], under[toe] or under[bone]
            foot_bone, toe_bone = bone if under[bone] else toe, toe if under[toe] else bone
            found = (max(foot_skin, key=lambda p: p[2]), min(foot_skin, key=lambda p: abs(p[0])), max(foot_skin, key=lambda p: abs(p[0])), min(toe_skin, key=lambda p: p[2]))
            for k, name in enumerate(foot["points"]):
                own = toe_bone if k == 3 else foot_bone
                out[side(name)] = (own, low, sub((found[k][0], low, found[k][2]), rig.bones[own].rest))
    return out


def _part_at_rest(rig, capsules, ground):
    rest = {bone.name: bone.rest for bone in rig.bones}
    pairs = {frozenset(pair) for pair in rig.collide}
    for right in (False, True):
        for foot in rig.data.get("feet", []):
            if not foot.get("toe"):
                continue
            name, toe = (mirrored(foot[key]) if right else foot[key] for key in ("bone", "toe"))
            at = sub(rest[toe], rest[name])
            height = max(rest[toe][1] - ground, 0.0)
            for own in capsules:
                if own.bone != name:
                    continue
                if length(sub(own.a, at)) < length(sub(own.b, at)):
                    own.a, own.ra = at, min(own.ra, height)
                else:
                    own.b, own.rb = at, min(own.rb, height)
    for _ in range(REST_ROUNDS):
        deepest = 0.0
        for own in capsules:
            up = rest[own.bone][1]
            low_a, low_b = max(ground - up - own.a[1] + own.ra, 0.0), max(ground - up - own.b[1] + own.rb, 0.0)
            deepest = max(deepest, low_a, low_b)
            own.a, own.ra = (own.a[0], own.a[1] + low_a / 2, own.a[2]), own.ra - low_a / 2
            own.b, own.rb = (own.b[0], own.b[1] + low_b / 2, own.b[2]), own.rb - low_b / 2
        for i, a in enumerate(capsules):
            for b in capsules[:i]:
                if frozenset((a.layer, b.layer)) not in pairs or a.layer == b.layer:
                    continue
                pa, pb = rest[a.bone], rest[b.bone]
                a0, a1, b0, b1 = add(pa, a.a), add(pa, a.b), add(pb, b.a), add(pb, b.b)
                s, t = closest(a0, a1, b0, b1)
                way = sub(lerp(a0, a1, s), lerp(b0, b1, t))
                depth = a.ra + (a.rb - a.ra) * s + b.ra + (b.rb - b.ra) * t - length(way)
                if depth <= REST_TOUCH:
                    continue
                deepest = max(deepest, depth)
                out = unit(way)
                for own, share, way_out in ((a, s, out), (b, t, scale(out, -1.0))):
                    whole = (1 - share) ** 2 + share ** 2
                    start, stop = depth * 0.25 * (1 - share) / whole, depth * 0.25 * share / whole
                    own.a, own.b, own.ra, own.rb = add(own.a, scale(way_out, start)), add(own.b, scale(way_out, stop)), own.ra - start, own.rb - stop
        if deepest <= REST_TOUCH:
            return


def load(rig, cache, table=None):
    """The capsules of a rig. The skin of the skeleton file is measured once and kept. `table` is a file for a body that only its own program can measure,
    such as the one that DWAR draws: {"capsules": [[bone, layer, ax, ay, az, bx, by, bz, ra, rb], ...] with the ends in the frame of the bone,
    "bones": {name: [x, y, z]} with the place of each joint at rest, "soles": {name: [bone, x, y, z]} in the frame of the bone}. All in metres."""
    if table:
        data = json.loads(Path(table).read_text())
        for name, at in data.get("bones", {}).items():
            bone = rig.bones[rig.index[name]]
            bone.rest = tuple(at)
        for bone in rig.bones:
            bone.offset = sub(bone.rest, rig.bones[bone.parent].rest) if bone.parent >= 0 else bone.rest
        rig.capsules = [Capsule(r[0], r[1], r[2:5], r[5:8], r[8], r[9], i) for i, r in enumerate(data["capsules"])]
        rig.soles = {name: (rig.index[r[0]], 0.0, tuple(r[1:4])) for name, r in data.get("soles", {}).items()}
        return rig.capsules
    if not rig.data.get("body"):
        rig.capsules, rig.soles = [], {}
        return []
    mesh = (rig.path.resolve().parent / rig.data["body"]).resolve()
    # The pairs do not change how a capsule fits the skin. They only part the capsules that touch at rest, and that is quick.
    parts = json.dumps([rig.data.get(name) for name in ("bones", "shapes", "feet", "height")], sort_keys=True)
    key = hashlib.sha256(parts.encode() + mesh.read_bytes() + bytes([VERSION])).hexdigest()[:16]
    file = Path(cache) / f"capsules-{key}.json"
    if not file.exists():
        capsules, soles = measure(rig)
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(f".{id(capsules)}.part")
        part.write_text(json.dumps({"skeleton": str(rig.path), "capsules": [c.row() for c in capsules], "soles": soles}))
        part.replace(file)
    data = json.loads(file.read_text())
    rig.capsules = [Capsule(r[0], r[1], r[2:5], r[5:8], r[8], r[9], i) for i, r in enumerate(data["capsules"])]
    rig.soles = {name: (bone, low, tuple(at)) for name, (bone, low, at) in data["soles"].items()}
    _part_at_rest(rig, rig.capsules, min((own[1] for own in rig.soles.values()), default=0.0))
    return rig.capsules


def ends(rig, capsule, pose):
    i = rig.index[capsule.bone]
    place, turn = pose[0][i], pose[1][i]
    return add(place, turned(turn, capsule.a)), add(place, turned(turn, capsule.b))


def depth(a, a_ends, b, b_ends):
    """How deep two capsules lie in each other, in metres. Below zero is the gap between them."""
    s, t = closest(*a_ends, *b_ends)
    return a.ra + (a.rb - a.ra) * s + b.ra + (b.rb - b.ra) * t - length(sub(lerp(*a_ends, s), lerp(*b_ends, t)))
