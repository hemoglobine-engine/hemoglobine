"""Check the stationary signals on the final FK hands and feet. Keep the raw gate results."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import clip_info, coverage, chord_report, skin_report, unpack
from compendium_view import action_balance, check_digit_mesh, wrist_strain


def posture(clip, motion):
    from measure import unit, dot, cross, sub, mul, angle_deg
    name = clip["name"]
    if name not in ("hands_up", "stop_signal", "guard_fists"):
        raise ValueError(f"Unknown signal {name}")
    if not clip["loops"] or clip["held"] or motion["holds"]:
        raise ValueError("Expected the full empty-handed hold")
    sides = "l" if name == "stop_signal" else "lr"
    worst = strain = miss = reach = 0
    for i, frame in enumerate(motion["frames"]):
        for side in sides:
            h = frame[side]
            arm = math.dist(h["shoulder"], h["elbow"])
            fore = math.dist(h["elbow"], h["wrist"])
            d = sub(h["wrist"], h["shoulder"])
            reach = max(reach, math.hypot(*d) / (arm + fore))
            strain = max(strain, wrist_strain(frame, side))
            miss = max(miss, abs(math.hypot(d[0], d[2]) - arm))
            if name != "guard_fists":
                miss = max(miss, abs(d[1] - fore))
            if d[1] <= 0 or (name != "hands_up" and d[2] >= 0):
                raise ValueError(f"POSE-2: missing raised or forward wrist at frame {i}")
            # HAND-1. Reconstruct the actual palm from the knuckles.
            f = unit(sub(h["middle"][0], h["wrist"]))
            t = sub(h["index"][0], h["little"][0])
            t = unit(sub(t, mul(f, dot(t, f))))
            p = cross(t, f) if side == "r" else cross(f, t)
            normal = (1 if side == "l" else -1, 0, 0) if name == "guard_fists" else (0, 0, -1)
            worst = max(worst, angle_deg(f, (0, 1, 0)), angle_deg(p, normal))
            for key in ("index", "middle", "ring", "little"):
                a, b, c, _ = h[key]
                bend = angle_deg(sub(b, a), sub(c, b))
                if (name == "guard_fists") != (bend > 10):
                    raise ValueError(f"HAND-11: incorrect open or closed {side} {key}, frame {i}")
    print(f"{name} UPPER-1: signal reach {100*reach:.3f}%, wrist error {1000*miss:.5f} mm. "
          f"USE-3: peak strain {strain:.5f}. HAND-1: wrist direction error {worst:.4f} degrees.")
    if reach > .98 or miss > .001 or strain > 1 or worst > 2:
        raise ValueError("Signal outside UPPER-1, USE-3 or HAND-8 bounds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", required=True, type=Path)
    parser.add_argument("clip", type=Path)
    parser.add_argument("body", type=Path)
    parser.add_argument("hands", type=Path)
    args = parser.parse_args()
    clip = clip_info(args.clip)
    motion = json.loads(args.hands.read_bytes())
    coverage(motion, True)
    with tempfile.TemporaryDirectory() as folder:
        sys.path.insert(0, str(unpack(args.book, Path(folder))))
        action_balance(motion, args.body, standing=clip["loops"])
        posture(clip, motion)
        for row in [*skin_report(motion), *chord_report(motion)]:
            print(*row)
        check_digit_mesh(motion)


if __name__ == "__main__":
    main()
