"""Cross-check the jump, stationary palm and swept edge in an exported vault."""
import argparse
import json
import math
from pathlib import Path

from compendium import ANIMATION


def flex(point, side):
    hip, knee, ankle = [point[j + "_" + side] for j in ("hip", "knee", "ankle")]
    upper, lower = ([b - a for a, b in zip(p, q)] for p, q in ((hip, knee), (knee, ankle)))
    dot = sum(x * y for x, y in zip(upper, lower))
    return math.degrees(math.acos(max(-1, min(1, dot / (math.hypot(*upper) * math.hypot(*lower))))))


def check(source, motion, plan, edge):
    frames = motion["frames"]
    fps = motion["fps"]
    gravity = source["gravity"]
    leave = .577 + .286
    duration = 2 * plan["speed"] / gravity
    landing = leave + duration
    vx = 2 * source["station"] / duration
    if (len(frames) != len(edge) or motion["kind"] != "jump" or motion["loop"] or
            not math.isclose(motion["gravity"], gravity, abs_tol=1e-5)):
        raise ValueError("JUMP-1: expected a complete jump with the requested gravity")
    for key in ("left", "station", "height", "gravity"):
        if source[key] != plan[key]:
            raise ValueError(f"VIEW-11: wrong wall {key}")
    if abs(plan["air"] - duration) > 1e-6 or abs(plan["horizontal"] - vx) > 1e-6:
        raise ValueError("JUMP-1: inconsistent flight time or horizontal speed")
    # A constant vertical launch offset is unknown to the checker.
    # Recover that offset at the apex and check the whole arc.
    apex = round((leave + duration / 2) * fps)
    reference = frames[apex]["pelvis"]
    center = apex / fps - leave
    drift, hit, travel = 0, 0, 0
    held, initial = 0, None
    for i, (point, row) in enumerate(zip(frames, edge)):
        elapsed = i / fps - leave
        time, wrist_error, clearance, vertex = row
        if abs(time - elapsed) > 1e-6:
            raise ValueError(f"TIME-1: wrong edge sample at {i}")
        if clearance < -.002:
            raise ValueError(f"UPPER-3: crossed obstacle at {i}, vertex {vertex}, depth {-clearance}")
        if 0 <= elapsed <= plan["hold"]:
            held += 1
            wrist = point["wrist_l"]
            initial = initial or wrist
            drift = max(drift, wrist_error, math.dist(initial, wrist))
        if 0 <= elapsed <= duration:
            y = reference[1] + (elapsed - center) * (plan["speed"] - .5 * gravity * (elapsed + center))
            z = reference[2] - (elapsed - center) * vx
            hit = max(hit, math.dist((reference[0], y, z), point["pelvis"]))
            travel = max(travel, abs(point["pelvis"][2] - z))
    if hit > .001 or travel > .001:
        raise ValueError(f"JUMP-1: pelvis deviated from parabola by {hit} m")
    if held < int(fps * .1) or drift > .002:
        raise ValueError(f"VIEW-11: {held} samples, wrist drift {drift} m")
    for side in "lr":
        stretch = flex(frames[round((landing - .055) * fps)], side)
        touch = flex(frames[round(landing * fps)], side)
        if not 6 <= stretch <= 8 or not 9 <= touch <= 32:
            raise ValueError(f"JUMP-4: {side} knee at stretch {stretch}, contact {touch}")
    k = round(landing * fps)
    previous, current, following = (frames[j]["pelvis"] for j in (k - 1, k, k + 1))
    change = abs(math.dist(current, following) / math.dist(previous, current) - 1)
    if change >= .2:
        raise ValueError(f"JUMP-5: landing speed change {100 * change}%")
    print(f"{source['action']}, {len(frames)} samples, arc error {1000 * hit:.3f} mm, "
          f"{held} support samples, wrist drift {1000 * drift:.3f} mm, landing speed change {100 * change:.2f}%")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motion", type=Path)
    args = parser.parse_args()
    path = args.motion
    if path.stem not in ("vault_low", "vault_high"):
        parser.error("expected vault_low.json or vault_high.json")
    source = json.loads((ANIMATION / "compendium" / path.name).read_bytes())
    check(source, json.loads(path.read_bytes()), json.loads(path.with_suffix(".plan.json").read_bytes()),
          json.loads(path.with_suffix(".edge.json").read_bytes()))


if __name__ == "__main__":
    main()
