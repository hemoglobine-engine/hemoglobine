"""The capsules of a body and the touches between them.

The engine measures the capsules from the skin and writes them with `samples/studio/run.sh rig --capsules FILE`. Only these numbers come from it:
where a capsule is in a pose and what it touches is computed here.
"""
import hashlib
import json
import math
from pathlib import Path
import subprocess

from .rig import add, dot, length, lerp, sub, turned
from .session import ROOT, Broken

REST_TOUCH = 1e-5  # metres, armature/measure.blood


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


def table_of(skeleton, cache, studio):
    """The file with the shapes of a skeleton file of the engine. The studio writes it once for each state of the skeleton and of the skin."""
    skeleton = Path(skeleton).resolve()
    data = json.loads(skeleton.read_text())
    if not data.get("body"):
        return None
    skin = (skeleton.parent / data["body"]).resolve()
    file = Path(cache).resolve() / f"shapes-{hashlib.sha256(skeleton.read_bytes() + skin.read_bytes()).hexdigest()[:16]}.json"
    if not file.exists():
        if not Path(studio).is_file():
            raise Broken(f"no program at {studio} that measures the shapes. Build samples/studio, or give --studio or --capsules")
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_suffix(".part")
        done = subprocess.run([str(Path(studio).resolve()), "rig", "--capsules", str(part), "--assets", str(skeleton.parent.parent)], cwd=ROOT / "samples/studio", capture_output=True, text=True)
        if done.returncode or not part.exists():
            raise Broken(f"the studio wrote no shapes: {(done.stderr or done.stdout).strip()[-200:]}")
        part.replace(file)
    return file


def load(rig, table):
    """Takes the shapes of a table into the rig: {"capsules": [[bone, layer, ax, ay, az, bx, by, bz, ra, rb], ...] with the ends in the frame of the bone,
    "bones": {name: [x, y, z]} with the place of each joint at rest, "soles": {name: [bone, x, y, z]} in the frame of the bone}. All in metres.
    The places of the joints matter for a body that is not built as the skeleton file says, such as the one that DWAR draws."""
    rig.capsules, rig.soles = [], {}
    if table is None:
        return []
    data = json.loads(Path(table).read_text())
    for name, at in data.get("bones", {}).items():
        rig.bones[rig.index[name]].rest = tuple(at)
    for bone in rig.bones:
        bone.offset = sub(bone.rest, rig.bones[bone.parent].rest) if bone.parent >= 0 else bone.rest
    rig.capsules = [Capsule(r[0], r[1], r[2:5], r[5:8], r[8], r[9], i) for i, r in enumerate(data["capsules"])]
    rig.soles = {name: (rig.index[r[0]], tuple(r[1:4])) for name, r in data.get("soles", {}).items()}
    return rig.capsules


def ends(rig, capsule, pose):
    i = rig.index[capsule.bone]
    place, turn = pose[0][i], pose[1][i]
    return add(place, turned(turn, capsule.a)), add(place, turned(turn, capsule.b))


def axis_depth(a, a_ends, b, b_ends):
    """How deep two capsules lie in each other at the nearest points of their axes. A capsule that is thicker at one end can lie deeper at another
    place, so this is never more than `depth`. The search for a crossing takes it, because it is quick."""
    s, t = closest(*a_ends, *b_ends)
    return a.ra + (a.rb - a.ra) * s + b.ra + (b.rb - b.ra) * t - length(sub(lerp(*a_ends, s), lerp(*b_ends, t)))


def _to_point(p, start, end, ra, rb):
    """The depth of a point in a capsule and the way from the capsule to it: the deepest ball of the capsule for this point, in closed form."""
    line = sub(end, start)
    long = length(line)
    if long <= max(abs(rb - ra), 1e-9):
        share = 1.0 if rb > ra else 0.0
    else:
        off = sub(p, start)
        along = dot(off, line) / long
        aside = math.sqrt(max(dot(off, off) - along * along, 0.0))
        slope = (rb - ra) / long
        share = min(max((along + slope * aside / math.sqrt(1.0 - slope * slope)) / long, 0.0), 1.0)
    return ra + (rb - ra) * share - length(sub(p, lerp(start, end, share)))


def depth(a, a_ends, b, b_ends, far=-0.03, rounds=24):
    """How deep two capsules lie in each other, in metres. Below zero is the gap between them.

    A capsule is a row of balls. The gap from a ball of `a` to the whole of `b` has one lowest place along `a`, because both are convex, and thirds find
    it. Two shapes that are farther apart than `far` anyway give a gap that is at most too small, so no touch is missed."""
    s, t = closest(*a_ends, *b_ends)
    most = max(a.ra, a.rb) + max(b.ra, b.rb) - length(sub(lerp(*a_ends, s), lerp(*b_ends, t)))
    if most < far:
        return most
    if a.ra == a.rb and b.ra == b.rb:
        return most  # without a thick end the nearest points of the axes are the answer
    ball = lambda x: _to_point(lerp(*a_ends, x), *b_ends, b.ra, b.rb) + a.ra + (a.rb - a.ra) * x
    low, high = 0.0, 1.0
    for _ in range(rounds):  # 24 leave (2/3)^24 of the length, less than 0.1 mm of an arm, where the depth is flat
        first, second = low + (high - low) / 3, high - (high - low) / 3
        if ball(first) < ball(second):
            low = first
        else:
            high = second
    return max(ball((low + high) / 2), ball(0.0), ball(1.0))
