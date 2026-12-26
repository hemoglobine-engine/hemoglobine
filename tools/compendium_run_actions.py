"""Check MOVE-2/6, RUN-9 launch and MOVE-8 braking traces from studio build --trace.

The supplied Runner has no braking pose or block launch. Integrate the
published pressure and flight rows here independently of the studio solver.
Use the unchanged code/check.py on the studio motion export separately.
"""
import argparse
import json
import math
from pathlib import Path
import tempfile

from compendium import ANIMATION, unpack
from compendium_walk import xyz

CONTACT = (0.175, 0.171, 0.138, 0.136)
FLIGHT = (0.044, 0.058, 0.063, 0.072)
LEAN = ((48.2, 45.7), (34.3, 33.0))


def mass(frame):
    """RIG-10, projected onto the book's forward axis."""
    z = 0.069 * frame["head"]["z"] + 0.435 * (frame["pelvis"]["z"] + frame["chest"]["z"]) / 2
    for leg in frame["legs"]:
        h, k, a = (leg[key]["z"] for key in ("hip", "knee", "ankle"))
        z += 0.142 * (0.59 * h + 0.41 * k) + 0.043 * (0.56 * k + 0.44 * a) + 0.014 * a
    for arm in frame["arms"]:
        s, e, w = (arm[key]["z"] for key in ("shoulder", "elbow", "wrist"))
        z += 0.027 * (0.42 * s + 0.58 * e) + 0.016 * (0.54 * e + 0.46 * w) + 0.006 * w
    return z


def knee(leg):
    h, k, a = map(xyz, (leg["hip"], leg["knee"], leg["ankle"]))
    first, second = math.dist(h, k), math.dist(k, a)
    value = (math.dist(h, a) ** 2 - first ** 2 - second ** 2) / (2 * first * second)
    return math.degrees(math.acos(max(-1, min(1, value))))


def equal(label, observed, expected):
    if not math.isclose(observed, expected, abs_tol=1e-8):
        raise ValueError(f"{label} {observed:.10g}, expected {expected:.10g}")


def brake(speed, n, contact):
    """R19. Partition the total time so the mean is −4.4 m/s²."""
    duration = speed / 4.4
    change = duration * (6.0 - 4.4) / (6.0 - 3.9)
    distance = 0
    interval = duration / n
    previous = speed
    for i in range(n):
        end = interval * (i + 1)
        leaving = max(0, speed - 3.9 * min(change, end) - 6 * max(0, end - change))
        peak = (previous - leaving) / 8.5
        stance = interval if i == n - 1 else min(interval, max(contact, peak))
        if i == 0 and speed > 5:
            stance = peak
        distance += (previous + leaving) * stance / 2 + leaving * (interval - stance)
        previous = leaving
        yield leaving, stance, interval - stance, distance


def projected(frame, facing):
    axis, direction = {
        "ahead": (2, -1), "left": (0, -1), "right": (0, 1),
        "back": (2, 1), "back_right": (2, 1),
    }[facing]

    def point(name):
        x, y, z = frame[name]
        return {"x": direction * (x if axis == 2 else -z), "y": y, "z": direction * frame[name][axis]}

    def limb(side, names):
        return {key: point(f"{key}_{side}") for key in names}

    return {
        "pelvis": point("pelvis"), "chest": point("chest"), "head": point("head"),
        "legs": [limb(side, ("hip", "knee", "ankle")) for side in "lr"],
        "arms": [limb(side, ("shoulder", "elbow", "wrist")) for side in "lr"]
    }


def measured(actions, source, name, marks, native, rate, stopping):
    # The rendered solver observes the pressure in discrete samples. Report
    # the first planted sample and last before lift, including the prefix
    # turn and measured spine, alongside the exact source time values.
    motion = json.loads((actions / f"{name}.json").read_bytes())
    frames, fps = motion["frames"], motion["fps"]
    prefix = (len(frames) - 1) / fps - (native - int(stopping)) / rate
    if prefix < -1e-5:
        raise ValueError(f"{name}: playback shorter than the pressure clock")
    for i, contact in enumerate(marks):
        if not stopping and i not in (1, 2, 3, 4, 5):
            continue
        first = math.ceil((prefix + contact["time"]) * fps - 1e-4)
        last = math.floor((prefix + contact["time"] + contact["contact"]) * fps + 1e-4)
        side = i % 2
        start, end = [projected(frames[j], source["facing"]) for j in (first, last)]
        on, off = (knee(f["legs"][side]) for f in (start, end))
        lead = start["legs"][side]["ankle"]["z"] - mass(start)
        # The playback vertices are f32, whereas the plan uses metres in f64.
        if stopping and not 0.39 - 1e-5 <= lead <= 0.44 + 1e-5:
            raise ValueError(f"{name}: measured braking COM lead {lead:.8f} m at {first}")
        if not stopping and ((i <= 4 and lead > 1e-5) or (i > 4 and lead <= 0)):
            raise ValueError(f"{name}: measured sprint COM lead {lead:.8f} m at {first}")
        if stopping and start["legs"][side]["ankle"]["z"] <= start["pelvis"]["z"]:
            raise ValueError(f"{name}: braking ankle behind pelvis at {first}")
        def lean(f):
            return math.degrees(math.atan2(f["chest"]["z"] - f["pelvis"]["z"],
                                           f["chest"]["y"] - f["pelvis"]["y"]))
        print(f"  posed contact {i} frames {first}–{last}, COM lead {lead:.3f} m, "
              f"knee {on:.1f}→{off:.1f}°, trunk {lean(start):.1f}→{lean(end):.1f}°")


def run_change(actions, source, name, playback):
    """Audit the requested straight segment after the separately traced MOVE-4 turn."""
    targets = json.loads((actions / f"{name}.plan.json").read_bytes())
    rig = json.loads((actions / f"{name}.rig.json").read_bytes())
    rate = 60
    segments = (("legs", "hip", "knee", "thigh"), ("legs", "knee", "ankle", "shank"),
                ("arms", "shoulder", "elbow", "upper_arm"), ("arms", "elbow", "wrist", "forearm"))
    loads = []
    first_air = None
    speeds = []
    prior = [True, True]
    z = 0
    for i, target in enumerate(targets):
        for pair, a, b, length in segments:
            for limb in target[pair]:
                equal(f"Frame {i} {length}", math.dist(xyz(limb[a]), xyz(limb[b])), rig[length])
        for side, leg in enumerate(target["legs"]):
            equal(f"Frame {i} reach", leg["miss"], 0)
            if leg["stands"] and not prior[side]:
                if loads and loads[-1][1] == side:
                    raise ValueError(f"{name}: load {i} did not alternate")
                loads.append((i, side))
            prior[side] = leg["stands"]
        if not any(prior) and first_air is None:
            first_air = i
        forward = target["root"]["z"]
        speeds.append((forward - z) * rate)
        z = forward
    if first_air is None:
        raise ValueError(f"{name}: RUN-2 missing flight")
    steps = [(i, side) for i, side in loads if i < first_air]
    if not 4 <= len(steps) <= 6:
        raise ValueError(f"{name}: MOVE-2 expected 5 ± 1 steps before running")
    change, side = steps[-1]
    equal("RUN-1 loaded speed", round(speeds[change], 1), 2.0)
    equal("RUN-1 change speed", round(speeds[change + 1], 1), 2.4)
    equal("Final speed", round(speeds[-1], 1), source["speed"])
    equal("Final load", loads[-1][0], len(targets) - 1)
    if not all(t["legs"][side]["stands"] for t in targets[change:first_air]):
        raise ValueError(f"{name}: MOVE-6 change foot left before the first flight")
    print(f"{name}: {len(targets)} frames, {len(steps)} walking steps, frame {change} transfer, "
          f"first flight {first_air}, final {speeds[-1]:.4f} m/s")
    if playback:
        # Targets precede TIME-9 pose offsets, FEET-7 and UPPER-3. These
        # corrections preserve planar pelvis travel at every native key.
        prefix = 1 if source["facing"] == "ahead" else len(json.loads(
            (actions / f"{name}_turn.plan.json").read_bytes()))
        motion = json.loads((actions / f"{name}.json").read_bytes())
        samples = round(motion["fps"] / rate)
        if samples < 1 or not math.isclose(motion["fps"], samples * rate, rel_tol=1e-6):
            raise ValueError(f"{name}: export must include native keys")
        equal("Playback keys", len(motion["frames"]), samples * (prefix + len(targets) - 1) + 1)
        worst = 0
        for i, target in enumerate(targets):
            frame = projected(motion["frames"][samples * (prefix + i)], source["facing"])
            for axis in ("x", "z"):
                diff = abs(frame["pelvis"][axis] - target["pelvis"][axis])
                if diff > 1e-5:
                    raise ValueError(f"{name}: frame {i} posed {axis} travel error {diff:.8g} m")
                worst = max(worst, diff)
        print(f"  posed planar pelvis, max error {worst * 1000:.5f} mm")


def compare(actions, source, name, playback):
    def read(what):
        return json.loads((actions / f"{name}.{what}.json").read_bytes())

    clock = read("contacts")
    marks = clock["contacts"]
    frames = read("plan")
    stopping = source["action"] == "stop"
    speed = source["speed"]
    if clock["braking"] != stopping:
        raise ValueError(f"{name}: action mismatch")
    controls = read("controls")
    rate = controls["rate"]
    contacts = controls["strikes"]
    releases = controls["releases"]
    if len(marks) != len(contacts) or len(marks) != len(releases):
        raise ValueError(f"{name}: incomplete contact trace")
    if stopping:
        count = round(2 * speed / 4.4 / controls["period"])
        equal("Braking steps", len(marks), count)
        comparison = list(brake(speed, count, controls["contact"]))
    else:
        if len(marks) < 6:
            raise ValueError("RUN-9: missing the transition from pressure 4 to 5")
        for i in range(4):
            equal("R10 flight", marks[i]["flight"], FLIGHT[i])
            equal("R10 contact", marks[i + 1]["contact"], CONTACT[i])
        for i, (strike, release) in enumerate(LEAN, 1):
            equal("R11 strike lean", marks[i]["lean"], strike)
            equal("R11 release lean", marks[i]["lean_off"], release)
    time, z, v = 0, 0, speed if stopping else 0
    for i, (m, strike, release) in enumerate(zip(marks, contacts, releases)):
        c, f = m["contact"], m["flight"]
        w = m["leaving"]
        equal("Pressure starts", m["time"], time)
        equal("Pressure position", m["z"], z)
        equal("Velocity continuity", m["speed"], v)
        distance = (v + w) / 2 * c + w * f
        if stopping:
            target, stance, air, total = comparison[i]
            equal("Braking speed", w, target)
            equal("Braking pressure", c, stance)
            equal("Braking flight", f, air)
            equal("Braking travel", z + distance, total)
            if max(0, (v - w) / c) > 8.5 + 1e-8 or m["lean"] >= 0:
                raise ValueError("MOVE-8: peak deceleration or trunk direction")
        elif w < v or w > speed:
            raise ValueError("RUN-9: launch did not gain speed")
        side = i % 2
        landing = strike["legs"][side]["ankle"]["z"] - mass(strike)
        if stopping and not 0.39 - 1e-8 <= landing <= 0.44 + 1e-8:
            raise ValueError(f"MOVE-8: print {i} at {landing:.5f} m ahead of the mass")
        if not stopping and i and ((i <= 4 and landing > 1e-8) or (i > 4 and landing <= 0)):
            raise ValueError(f"RUN-9: print {i} at {landing:.5f} m ahead of the mass")
        on = knee(strike["legs"][side])
        off = knee(release["legs"][side])
        print(f"  {i}  {v:.3f}→{w:.3f} m/s  contact {c:.3f} s  air {f:.3f} s  "
              f"COM lead {landing:.3f} m  knee {on:.1f}→{off:.1f}°")
        time, z, v = time + c + f, z + distance, w
        actual_lean = math.degrees(math.atan2(strike["trunk"]["z"], strike["trunk"]["y"]))
        equal("Trunk at strike", actual_lean, m["lean"])
        if not stopping and i in (1, 2):
            # The R11 knee rows are whole degrees. Preserve the raw
            # target values above and compare to their recorded precision.
            equal("R11 strike knee", round(on), (68, 58)[i - 1])
            equal("R11 release knee", round(off), (33, 29)[i - 1])

    # Reference pressure acceleration, then constant forward velocity
    # and free fall. Compare every native sample including the final one.
    start = 0 if stopping else 1
    index = 0
    for j, sample in enumerate(frames):
        t = (j + start) / rate
        while index + 1 < len(marks) and t >= marks[index + 1]["time"]:
            index += 1
        m = marks[index]
        local = min(t, time) - m["time"]
        p = min(local, m["contact"])
        a = (m["leaving"] - m["speed"]) / m["contact"]
        along = m["z"] + m["speed"] * p + 0.5 * a * p ** 2 + m["leaving"] * (local - p)
        equal(f"Frame {j} root", sample["root"]["z"], along)
        if t >= time:
            continue
        for k, leg in enumerate(sample["legs"]):
            loaded = k == index % 2 and local < m["contact"]
            if leg["stands"] != loaded:
                raise ValueError(f"Frame {j}: contact mismatch on leg {k}")
        if local >= m["contact"]:
            u = local - m["contact"]
            height = releases[index]["pelvis"]["y"] + 9.81 * u * (m["flight"] - u) / 2
            equal(f"Frame {j} free fall", sample["pelvis"]["y"], height)
    equal("Final root", frames[-1]["root"]["z"], z)
    if stopping:
        equal("Final speed", v, 0)
        if not all(leg["stands"] for leg in frames[-1]["legs"]):
            raise ValueError("MOVE-1: both feet must be down at rest")
    if playback:
        measured(actions, source, name, marks, len(frames), rate, stopping)
    print(f"{name}: {len(frames)} samples, {time:.4f} s through pressure sequence, {z:.4f} m")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--playback", action="store_true", help="Also compare matching studio motion NAME.json exports")
    parser.add_argument("folder", type=Path)
    parser.add_argument("actions", nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        unpack(args.book, Path(directory))
    # MOVE-8's ±25 % applies at a *matching* initial speed. Compare
    # the 7.35 m/s row independently of the requested 3.6 and 6.
    reference = 7.35
    period = 2 / (0.31 * reference + 1.58)
    count = round(2 * reference / 4.4 / period)
    example = list(brake(reference, count, 0.78 * reference ** -0.89))
    duration, distance = sum(c + f for _, c, f, _ in example), example[-1][3]
    if abs(duration / 1.5 - 1) > 0.25 or abs(distance / 6.9 - 1) > 0.25:
        raise ValueError("MOVE-8: R19 stopping distance or time outside the 7.35 m/s window")
    print(f"R19 model at 7.35 m/s: {duration:.3f} s and {distance:.3f} m")
    for name in args.actions:
        source = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())
        if source["kind"] != "run_action":
            parser.error(f"{name}: expected a running action")
        if source["action"] == "start" and source["speed"] <= 5:
            run_change(args.folder, source, name, args.playback)
        else:
            compare(args.folder, source, name, args.playback)


if __name__ == "__main__":
    main()
