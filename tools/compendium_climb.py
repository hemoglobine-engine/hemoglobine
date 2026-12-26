"""Independently check VIEW-11 and FEET-1 in world-space studio playback."""
import argparse
import json
import math
from pathlib import Path

from compendium import ANIMATION


def check_idle(source, motion):
    frames, fps = motion["frames"], motion["fps"]
    period = round(fps * 60 / 16)
    if source["speed"] != 0 or not motion["loop"] or len(frames) != 3 * period:
        raise ValueError("UPPER-6: expected three complete breath cycles at rest")
    base = source["anchor"] % source["spacing"] + source["diameter"] / 2
    first = frames[0]
    print_error, hand_error, chest_travel, longest = 0, 0, 0, 0
    for i, f in enumerate(frames):
        if f != frames[i % period]:
            raise ValueError(f"TIME-6: discontinuous ladder loop at frame {i}")
        chest_travel = max(chest_travel, math.dist(f["chest"], first["chest"]))
        for j, s in enumerate(("_l", "_r")):
            ball = f["ball" + s]
            y = base + j * source["spacing"]
            if abs(ball[0]) > source["span"] / 2:
                raise ValueError(f"FEET-1: print outside the rung at frame {i}")
            print_error = max(print_error, math.hypot(ball[2] + source["reach"], ball[1] - y))
            shoulder, elbow, wrist = (f[k + s] for k in ("shoulder", "elbow", "wrist"))
            hand_error = max(hand_error, math.dist(wrist, first["wrist" + s]))
            reach = math.dist(shoulder, elbow) + math.dist(elbow, wrist)
            longest = max(longest, math.dist(shoulder, wrist) / reach)
    if print_error > .005 or hand_error > .002 or longest > .980001 or chest_travel <= hand_error:
        raise ValueError(f"VIEW-11: print {print_error}, wrist {hand_error}, reach {longest}, chest {chest_travel}")
    print(f"{len(frames)} samples, ball error {1000 * print_error:.4f} mm, wrist drift {1000 * hand_error:.4f} mm, "
          f"arm reach {100 * longest:.5f}%, chest travel {1000 * chest_travel:.4f} mm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motion", type=Path)
    args = parser.parse_args()
    source = json.loads((ANIMATION / "compendium" / "climb_idle.json").read_bytes())
    if source["kind"] != "ladder" or source["action"] != "climb_idle":
        parser.error("missing ladder source")
    check_idle(source, json.loads(args.motion.read_bytes()))


if __name__ == "__main__":
    main()
