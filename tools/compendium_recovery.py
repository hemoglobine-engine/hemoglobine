"""R35 floor supports and UPPER-6 in studio build --trace and motion --kind action."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack


def support_margin(points, center):
    """Monotone chain of the measured skin contacts, in engine XZ."""
    points = sorted(set((x, z) for x, _, z in points))

    def side(a, b, p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

    def chain(order):
        edge = []
        for point in order:
            while len(edge) > 1 and side(edge[-2], edge[-1], point) <= 0:
                edge.pop()
            edge.append(point)
        return edge[:-1]

    hull = chain(points) + chain(reversed(points))
    if len(hull) < 3:
        raise ValueError("JUMP-9: no supporting area")
    horizontal = (center[0], center[2])
    return min(side(a, b, horizontal) / math.dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1]))


def balance(m, name, rows, frames):
    if len(rows) != len(frames):
        raise ValueError(f"{name}: incomplete skin check")
    margins, rounded, lowest = [], [], []
    for i, (row, f) in enumerate(zip(rows, frames)):
        contacts = row["contacts"]
        if len(contacts) != len(row["bones"]) or any(abs(p[1]) > .005 for p in contacts):
            raise ValueError(f"{name}: invalid ground contact at frame {i}")
        margin = support_margin(contacts, row["center"])
        if margin < 0 or abs(row["margin"] - margin) > 1e-6:
            raise ValueError(f"{name}: fitted support margin {margin:.6g} m at frame {i}")
        # Compare RIG-10's rounded, joint-based column separately from
        # the studio's unrounded de Leva column with crown and knuckles.
        center = m.add(m.mul(f["head"], .069), m.mul(m.add(f["pelvis"], f["chest"]), .435 / 2))
        for suffix in ("_l", "_r"):
            for a, b, share, weight in (("hip", "knee", .41, .142), ("knee", "ankle", .44, .043),
                                        ("shoulder", "elbow", .58, .027), ("elbow", "wrist", .46, .016)):
                at = m.add(m.mul(f[a + suffix], 1 - share), m.mul(f[b + suffix], share))
                center = m.add(center, m.mul(at, weight))
            center = m.add(center, m.add(m.mul(f["ankle" + suffix], .014), m.mul(f["wrist" + suffix], .006)))
        alternative = support_margin(contacts, center)
        if alternative < 0:
            raise ValueError(f"{name}: RIG-10 support margin {alternative:.6g} m at frame {i}")
        margins.append(margin)
        rounded.append(alternative)
        lowest.append(min(p[1] for p in contacts))
    print(f"{name}: {len(rows)} samples, UPPER-16 minimum de Leva and RIG-10 margins "
          f"{1000 * min(margins):.3f}, {1000 * min(rounded):.3f} mm, lowest support {1000 * min(lowest):.4f} mm")


def seated(m, motion, rows):
    frames = motion["frames"]
    fps = motion["fps"]
    spans = round(fps * 60 / 16)
    if not motion["loop"] or len(frames) != 3 * spans:
        raise ValueError("TIME-6: expected three complete breaths")
    for i, (f, row) in enumerate(zip(frames, rows)):
        if f != frames[i % spans]:
            raise ValueError(f"TIME-6: irregular loop at frame {i}")
        bones = set(row["bones"])
        if not {"foot_l", "foot_r"} <= bones or not any(k.startswith(("thigh", "pelvis")) for k in bones):
            raise ValueError(f"JUMP-9: missing seat or heels at frame {i}")
        _, up, fwd = m.pelvis_frame(f["hip_l"], f["hip_r"], f["pelvis"], f["chest"])
        for side in ("_l", "_r"):
            angle = m.hip_flexion_deg(f["hip" + side], f["knee" + side], up, fwd)
            if not 89 <= angle <= 97:
                raise ValueError(f"R35: seated hip {angle:.3g} degrees at frame {i}")
    still = ("hip_l", "hip_r", "heel_l", "heel_r", "head", "wrist_l", "wrist_r")
    drift = max(math.dist(f[j], frames[0][j]) for f in frames for j in still)
    travel = max(math.dist(f["chest"], frames[0]["chest"]) for f in frames)
    if drift > 1e-5 or travel <= drift:
        raise ValueError("UPPER-6: head, wrists, heels or chest compensation")
    print(f"  {spans / fps:.5f} s period, identical through both seams, compensated drift {1000 * drift:.5f} mm")


def sit_up(m, motion, seat):
    frames, fps = motion["frames"], motion["fps"]
    if motion["loop"] or not math.isclose((len(frames) - 1) / fps, .63 + 1.6, abs_tol=1e-6):
        raise ValueError("JUMP-9: expected the first support transfer")
    # POSE-1. The seated loop and the end of the transfer have
    # different origins. Compare the two poses from the same print.
    endpoint = frames[-1]
    worst = max(math.dist(m.sub(endpoint[j], endpoint["heel_l"]), m.sub(seat[j], seat["heel_l"]))
                for j in seat)
    if worst >= .020:
        raise ValueError(f"POSE-1: end differs from seat by {worst * 1000:.4f} mm")
    print(f"  POSE-1 maximum end landmark error {1000 * worst:.4f} mm")
    floor_reach(frames, fps, "lr")


def floor_reach(frames, fps, planted):
    for side in planted:
        heel = f"heel_{side}"
        drift = max(math.dist(f[heel], frames[0][heel]) for f in frames)
        if drift > .005:
            raise ValueError(f"FEET-1: sliding {heel}")
        print(f"  {heel} drift {1000 * drift:.4f} mm")
    for wrist in ("wrist_l", "wrist_r"):
        peak, when = max((math.dist(a[wrist], b[wrist]) * fps, (i + .5) / (.63 * fps))
                         for i, (a, b) in enumerate(zip(frames, frames[1:])) if i + .5 < .63 * fps)
        if not .25 <= when <= .44 or not .82 <= peak <= 1.47:
            raise ValueError(f"UPPER-8: {wrist} {peak:.3f} m/s at {100 * when:.2f}%")
        print(f"  {wrist} peak {peak:.3f} m/s at {100 * when:.2f}%")


def tuck(m, motion, rows, *, timing=1e-6):
    frames, fps = motion["frames"], motion["fps"]
    if motion["loop"] or not math.isclose((len(frames) - 1) / fps, 2 * .63, abs_tol=timing):
        raise ValueError("JUMP-9: expected the rear brace and front heel transfer")
    floor_reach(frames, fps, "r")
    for i, (f, row) in enumerate(zip(frames, rows)):
        bones = set(row["bones"])
        if "heel_r" not in bones or not any(k.startswith(("thigh", "pelvis")) for k in bones):
            raise ValueError(f"JUMP-9: lost seat or trailing heel at frame {i}")
        if i / fps >= .63 and not {"middle_03_l", "middle_03_r"} <= bones:
            raise ValueError(f"JUMP-9: missing rear support at frame {i}")
        _, up, fwd = m.pelvis_frame(f["hip_l"], f["hip_r"], f["pelvis"], f["chest"])
        if not 89 <= m.hip_flexion_deg(f["hip_l"], f["knee_l"], up, fwd) <= 97:
            raise ValueError(f"R35: front hip outside seated range at frame {i}")
    knee = m.knee_flexion_deg(frames[-1]["hip_l"], frames[-1]["knee_l"], frames[-1]["ankle_l"])
    if not 118 <= knee <= 129 or not {"heel_l", "toe_l"} <= set(rows[-1]["bones"]):
        raise ValueError("R35: incomplete front knee tuck or flat support")
    print(f"  R35 front knee {knee:.3f}°")


def bridge(m, motion, rows, *, timing=1e-6):
    frames, fps = motion["frames"], motion["fps"]
    if motion["loop"] or not math.isclose((len(frames) - 1) / fps, .76 + .63, abs_tol=timing):
        raise ValueError("JUMP-9: expected the lift and rear toe placement")
    rear = []
    for i, (f, row) in enumerate(zip(frames, rows)):
        if not {"middle_03_l", "middle_03_r", "heel_l", "toe_l"} <= set(row["bones"]):
            raise ValueError(f"JUMP-9: missing loaded hand or front print at frame {i}")
        for s in ("_l", "_r"):
            a, b, c = (f[j + s] for j in ("shoulder", "elbow", "wrist"))
            if math.dist(a, c) > .98 * (math.dist(a, b) + math.dist(b, c)) + 1e-6:
                raise ValueError(f"UPPER-1: overreached brace at frame {i}")
        rear.append(m.knee_flexion_deg(f["hip_r"], f["knee_r"], f["ankle_r"]))
    if not 118 <= max(rear) <= 129.0001 or "toe_r" not in rows[-1]["bones"]:
        raise ValueError("R35: rear knee or trailing toe support")
    front = max(math.dist(f[j], frames[0][j]) for j in ("heel_l", "ball_l", "toe_l") for f in frames)
    if front > .005:
        raise ValueError(f"FEET-1: drift at the front print {front}")
    print(f"  R35 rear knee {max(rear):.3f}°, front print drift {1000 * front:.4f} mm")


def stand_up(m, motion, rows, *, timing=1e-6):
    frames, fps = motion["frames"], motion["fps"]
    if motion["loop"] or not math.isclose((len(frames) - 1) / fps, .76 + .84 + .3, abs_tol=timing):
        raise ValueError("JUMP-9: expected a rise from one knee, followed by settling")
    if not any(b.startswith("calf") and b.endswith("_r") for b in rows[0]["bones"]):
        raise ValueError("JUMP-9: knee missed the floor")
    lean, flex, knee = [], [], []
    for i, f in enumerate(frames):
        _, up, fwd = m.pelvis_frame(f["hip_l"], f["hip_r"], f["pelvis"], f["chest"])
        lean.append((math.degrees(math.atan2(-up[2], up[1])), i / fps))
        for s in ("_l", "_r"):
            hip, j, a, h, b = (f[k + s] for k in ("hip", "knee", "ankle", "heel", "ball"))
            knee.append(m.knee_flexion_deg(hip, j, a))
            # Heel to ball gives the shoe angle without toe flexion.
            pitch = math.atan2(b[1] - h[1], h[2] - b[2])
            shin = math.atan2(j[2] - a[2], j[1] - a[1])
            flex.append(math.degrees(pitch - shin))
            if m.hip_flexion_deg(hip, j, up, fwd) > 97:
                raise ValueError(f"R35: inconsistent leg at frame {i}")
    if not 118 <= max(knee) <= 129 or round(max(flex)) != 30 or min(flex) < -33:
        raise ValueError(f"R35: knee {max(knee):.3f}°, ankle {min(flex):.3f} to {max(flex):.3f}°")
    tilt, at = max(lean)
    if abs(at - .76) > 1.5 / fps or round(tilt) != 38:
        raise ValueError(f"UPPER-15: trunk peak {tilt:.3f}° at {at:.3f} s")
    front = max(math.dist(f[j], frames[0][j]) for f in frames for j in ("heel_l", "ball_l", "toe_l"))
    rear = max(math.dist(f["toe_r"], frames[0]["toe_r"]) for i, f in enumerate(frames) if i / fps < .76)
    if max(front, rear) > .005:
        raise ValueError(f"FEET-1: drift at a loaded foot {front}, {rear}")
    print(f"  knee {max(knee):.3f}°, ankle {min(flex):.3f} to {max(flex):.3f}°, "
          f"trunk {tilt:.3f}° at {at:.3f} s, front/rear drift {1000 * front:.4f}/{1000 * rear:.4f} mm")


def get_up(m, motion, rows, keys):
    frames, fps = motion["frames"], motion["fps"]
    duration = (len(frames) - 1) / fps
    if motion["loop"] or not 4.4 <= duration <= 8.4:
        raise ValueError(f"JUMP-9: R35 duration {duration:.4f} s")
    # Independently reconstruct the section boundaries from the
    # TIME-11 speed limit and U14/U27 intervals used for each load.
    seconds = (.63 + 1.6, 2 * .63, .76 + .63, 1.5 * 48 / 181 + .76, 1.9)
    count = 0
    expected = []
    for time in seconds:
        count += math.ceil(time * 60)
        expected.append(count)
    if keys != expected or (len(frames) - 1) % count or not math.isclose(duration, sum(seconds), abs_tol=2e-6):
        raise ValueError("POSE-1: incorrect key poses or grid")
    samples = (len(frames) - 1) // count
    seated_at, flat, toe, kneel, last = [i * samples for i in keys]
    if not {"head", "heel_l", "heel_r"} <= set(rows[0]["bones"]) or not any(
            k.startswith("spine") for k in rows[0]["bones"]):
        raise ValueError("JUMP-9: incomplete supine support")
    if not {"heel_l", "heel_r", "toe_l", "toe_r"} <= set(rows[last]["bones"]):
        raise ValueError("JUMP-9: incomplete standing support")
    # Keep the actual playback clock, allowing a subdivision for the
    # phase boundaries quantized on the shared grid.
    floor_reach(frames[:seated_at + 1], fps, "lr")
    for check, a, b in ((tuck, seated_at, flat), (bridge, flat, toe), (stand_up, kneel, last)):
        check(m, dict(motion, frames=frames[a:b + 1]), rows[a:b + 1], timing=1 / fps)
    twist, ankle, knee, hip = [], [], [], []
    for i, f in enumerate(frames):
        left, up, fwd = m.pelvis_frame(f["hip_l"], f["hip_r"], f["pelvis"], f["chest"])
        if toe <= i <= kneel:
            line = m.sub(f["shoulder_l"], f["shoulder_r"])
            twist.append(math.degrees(math.atan2(-m.dot(line, fwd), m.dot(line, left))))
        for s in ("_l", "_r"):
            h, k, a, heel, ball = [f[j + s] for j in ("hip", "knee", "ankle", "heel", "ball")]
            hip.append(m.hip_flexion_deg(h, k, up, fwd))
            knee.append(m.knee_flexion_deg(h, k, a))
            pitch = math.atan2(ball[1] - heel[1], heel[2] - ball[2])
            shin = math.atan2(k[2] - a[2], k[1] - a[1])
            ankle.append(math.degrees(pitch - shin))
    if not 89 <= max(hip) <= 97 or not 118 <= max(knee) <= 129.0001:
        raise ValueError(f"R35: hip {max(hip):.4f}, knee {max(knee):.4f}")
    if round(max(ankle)) != 30 or not 27 <= -min(ankle) <= 33:
        raise ValueError(f"R35: ankle {min(ankle):.4f} to {max(ankle):.4f}")
    if round(max(twist)) != 30 or not any(b.startswith("calf") and b.endswith("_r") for b in rows[kneel]["bones"]):
        raise ValueError(f"JUMP-9: side turn {max(twist):.4f}° or missing knee support")
    print(f"  JUMP-9 {duration:.4f} s, turn {max(twist):.3f}°, hip {max(hip):.3f}°, "
          f"knee {max(knee):.3f}°, ankle {min(ankle):.3f} to {max(ankle):.3f}°")


def prone_rise(m, motion, rows, keys):
    # R35's measured duration and seated joint peaks describe a
    # supine start. The prone route starts on the forearms. Check
    # each loaded region before reusing the common standing audit.
    frames, fps = motion["frames"], motion["fps"]
    pushed, upright, kneel, last = keys
    parts, remainder = divmod(len(frames) - 1, last)
    if motion["loop"] or remainder or not parts or not 0 < pushed < upright < kneel < last:
        raise ValueError("POSE-1: incorrect prone keys or grid")
    grid = fps / parts
    reach, odd = divmod(upright - pushed - round(.76 * grid) - round(.84 * grid), 2)
    if odd or not .63 <= reach / grid <= 1.10:
        raise ValueError("UPPER-8: unexpected wrist transfer duration")
    if pushed != round((.76 + 2 * .84) * grid) or kneel - upright != round((.76 * 2 + .84) * grid):
        raise ValueError("UPPER-15: incorrect shift or extension clock")
    pushed, upright, kneel, reach = (i * parts for i in (pushed, upright, kneel, reach))
    for j, side in enumerate(("l", "r")):
        if not {f"lowerarm_{side}", f"toe_{side}"} <= set(rows[0]["bones"]):
            raise ValueError(f"JUMP-9: missing forearm or toe on {side}")
        for i in (pushed, upright):
            if not {f"calf_corrective_{side}", f"toe_{side}"} <= set(rows[i]["bones"]):
                raise ValueError(f"JUMP-9: incomplete kneeling support at {i}")
        wrist = "wrist_" + side
        start = pushed + j * reach
        stop = start + reach
        release = upright - parts * round(.84 * grid)
        drift = max(math.dist(frames[a][wrist], frames[i][wrist])
                    for a, b in ((0, start), (stop, release)) for i in range(a, b + 1))
        if drift > .005 or f"middle_03_{side}" not in rows[release]["bones"]:
            raise ValueError(f"JUMP-9: {wrist} brace missing or moving")
        peak, when = max((fps * math.dist(frames[i][wrist], frames[i+1][wrist]), (i-start+.5) / reach)
                         for i in range(start, stop))
        if not .25 <= when <= .44 or not .82 <= peak <= 1.47:
            raise ValueError(f"UPPER-8: {wrist} {peak:.3f} m/s at {100 * when:.2f}%")
        print(f"  {wrist} peak {peak:.3f} m/s at {100 * when:.2f}%, brace drift {1000 * drift:.4f} mm")
    stand_up(m, dict(motion, frames=frames[kneel:]), rows[kneel:], timing=1 / fps)


def knee_crouch(motion, rows):
    frames, fps = motion["frames"], motion["fps"]
    duration = (len(frames) - 1) / fps
    # First shift and extend from the knee. Transfer again before
    # the spacing and toe angle change to the F22 quiet crouch.
    shift, land, lift = .76, .76 + .84, .76 * 2 + .84
    down = duration - .3
    if motion["loop"] or not math.isclose(down - lift, (1 - .62) * 2 / 1.45, abs_tol=1e-6):
        raise ValueError("FEET-10: incorrect final print duration")
    if not {"heel_l", "toe_r", "calf_corrective_r"} <= set(rows[0]["bones"]):
        raise ValueError("JUMP-9: incomplete one-knee support")
    if not {"heel_l", "toe_l", "heel_r", "toe_r"} <= set(rows[-1]["bones"]):
        raise ValueError("JUMP-9: missing crouch support")
    worst = 0.
    for i, row in enumerate(rows):
        t = i / fps
        if t <= lift and not {"heel_l", "toe_l"} <= set(row["bones"]):
            raise ValueError(f"FEET-1: lost front support at {i}")
        if t >= land and not {"heel_r", "toe_r"} <= set(row["bones"]):
            raise ValueError(f"FEET-1: lost rear support at {i}")
        for side, contact, free in (("r", shift, land), ("l", lift, down)):
            if contact < t < free:
                continue
            source = frames[0] if t <= contact else frames[-1]
            marks = ["toe"] if t <= shift and side == "r" else ["toe", "heel", "ball"]
            for mark in marks:
                label = f"{mark}_{side}"
                worst = max(worst, math.dist(frames[i][label], source[label]))
    height = frames[round((lift + down) * fps / 2)]["toe_l"][1]
    if worst > .005 or not .013 <= height <= .020:
        raise ValueError(f"FEET-1/10: drift {1000 * worst:.3f} mm, toe lift {1000 * height:.3f} mm")
    print(f"  JUMP-9 knee to crouch {duration:.6f} s, maximum drift {1000 * worst:.3f} mm, "
          f"final toe lift {1000 * height:.3f} mm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("folder", type=Path)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        sys.path.insert(0, str(unpack(args.book, Path(folder))))
        import measure
        for name in args.names:
            key = "sit_ground" if name in ("sit_ground_rise", "sit_ground_stand", "sit_ground_tuck", "sit_ground_bridge") else name
            source = json.loads((ANIMATION / "compendium" / f"{key}.json").read_bytes())
            kind = "knee_crouch" if name == "lie_down_crouch" else "recovery"
            if source != {"kind": kind, "action": key}:
                parser.error(f"{name}: expected a recovery source")
            motion = json.loads((args.folder / f"{name}.json").read_bytes())
            rows = json.loads((args.folder / f"{name}.support.json").read_bytes())
            balance(measure, name, rows, motion["frames"])
            if name == "sit_ground":
                seated(measure, motion, rows)
            if name == "sit_ground_rise":
                seat = json.loads((args.folder / "sit_ground.json").read_bytes())["frames"][0]
                sit_up(measure, motion, seat)
            if name == "sit_ground_stand":
                stand_up(measure, motion, rows)
            if name == "sit_ground_tuck":
                tuck(measure, motion, rows)
            if name == "sit_ground_bridge":
                bridge(measure, motion, rows)
            if name == "lie_down_crouch":
                knee_crouch(motion, rows)
            if name == "lie_down":
                prone_rise(measure, motion, rows, json.loads((args.folder / "lie_down.keys.json").read_bytes()))
            if name == "get_up":
                get_up(measure, motion, rows, json.loads((args.folder / "get_up.keys.json").read_bytes()))


if __name__ == "__main__":
    main()
