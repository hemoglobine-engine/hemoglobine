"""Writes TO/<name>.forma for each prop of the JSON files in FROM that has no text in OWN: its shapes as boxes and round bars."""
import json
import math
import sys
from pathlib import Path


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    size = math.sqrt(sum(x * x for x in a))
    return [x / size for x in a] if size > 1e-9 else None


def z_up(p):
    return [p[0], -p[2], p[1]]


def angles(along, up):
    """The angles that turn +Y to `along` and +Z as near as possible to `up`."""
    y = unit(z_up(along)) or [0, 1, 0]
    x = unit(cross(y, z_up(up))) or unit(cross(y, [0, 0, 1])) or [1, 0, 0]
    z = cross(x, y)
    turns = (math.atan2(y[2], z[2]), math.asin(max(-1, min(1, -x[2]))), math.atan2(x[1], x[0]))
    return ", ".join(f"{math.degrees(t):.4f}" for t in turns)


def shape(n, s):
    a, b, r, flat = s["from"], s["to"], s["radius"], s.get("flat", [])
    middle = z_up([(p + q) / 2 for p, q in zip(a, b)])
    along, long = sub(b, a), math.dist(a, b)
    if len(flat) == 3:
        solid = f"box({2 * r:.5f}, {long:.5f}, {2 * math.hypot(*flat):.5f})"
    else:
        flat = [0, 1, 0]
        arc = [math.radians(k * 15) for k in range(7)]
        low = [(r * math.sin(t), -long / 2 - r * math.cos(t)) for t in arc]
        side = [*low, *((x, -y) for x, y in reversed(low if long > 1e-5 else low[:-1]))]
        solid = f"revolve([{', '.join(f'({x:.5f}, {y:.5f})' for x, y in side)}], segs=20) | rot(-90, 0, 0)"
    at = ", ".join(f"{x:.5f}" for x in middle)
    return f'part_{n} = {solid} | rot({angles(along, flat)}) | move({at}) | smooth() | mat("steel", color=(0.13, 0.14, 0.16), roughness=0.5)'


source, own, to = map(Path, sys.argv[1:4])
for file in sorted(source.glob("*.json")):
    if (own / f"{file.stem}.forma").exists():
        continue
    rows = [shape(n, s) for n, s in enumerate(json.loads(file.read_text())["shapes"])]
    (to / f"{file.stem}.forma").write_text("\n".join(['units("m")', *rows]) + "\n")
