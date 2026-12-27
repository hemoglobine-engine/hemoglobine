"""Evaluate paired offline Dwar goose strides, including graze entry and exit.

Use studio goose-blends GRAPH.json CAPTURE.json --speed 0.375 --blend 0.25.
Both takes must pass the same support, timing, ground and continuity checks.
The grazing take additionally has a ground target and Q26 head path.
"""
import argparse
import copy
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ROOT, unpack
from compendium_beast import slide, time_checks


def supports(take, sites, first, end, book):
    """Run the book contact reader on all eight sole sites, including toe peel."""
    prints = take["planted"][first:end]
    frames = take["frames"][first:end]
    slip = error = drift = 0
    for side, suffix in enumerate(("_l", "_r")):
        ids = [sites.index(p + suffix) for p in ("heel", "toe_in", "toe_out", "toe")]
        stance = book.runs([row[side] > .5 for row in prints])
        measured = book.contacts([min(f["sites"][j][1] for j in ids) for f in frames])
        if not stance or not measured:
            raise ValueError("Missing a support phase")
        # Both lists are clipped to the layer interval. Match each edge
        # in both directions. A contact cut short by onset or exit may
        # overlap the window by just the measured timing difference.
        for a, b in ((stance, measured), (measured, stance)):
            for u, v in a:
                delta = min(max(abs(m-u), abs(n-v)) for m, n in b)
                if u == 0 or v == len(frames)-1:
                    delta = min(delta, v-u+1)
                error = max(error, delta)
        for j in ids:
            points = [f["sites"][j] for f in frames]
            for a, b in book.contacts([p[1] for p in points]):
                slip = max(slip, slide(points, a, b))
            for a, b in stance:
                drift = max(drift, slide(points, a, b))
    return slip, error, drift


def compare(data, book, walk, verbose=True):
    bones, sites = data["bones"], data["sites"]
    fps, speed, stride = data["fps"], data["speed"], data["stride"]
    base, feed = data["takes"]
    onset, enter, release = data["onset"], data["enter"], data["release"]
    full, end = onset + enter, release + enter
    count = end + onset
    if (base["layer"] or not feed["layer"] or fps < 60 or speed <= 0 or stride <= 0 or
            enter <= 0 or onset < 1 or release-full != 3*onset or
            abs(onset-math.ceil(stride*fps/speed)) > 1):
        raise ValueError("Need paired, equal spans with three full feeding strides")
    for take in (base, feed):
        for key in ("frames", "phase", "limits", "gaps", "floor", "turns", "planted"):
            if len(take[key]) != count:
                raise ValueError(f"Incomplete {key} capture")
    failed = []

    def gate(rule, ok, detail):
        if verbose:
            print("PASS" if ok else "FAIL", rule, detail)
        if not ok:
            failed.append(rule)

    if verbose:
        print(f"Dwar {speed} m/s at {fps} Hz, {count} frames per take, "
              f"layer on {onset}..{release-1}, fade through {end-1}")
    rig = json.loads((ROOT/"assets/skeletons/goose.json").read_bytes())
    rest = {b["name"]: b["at"] for b in rig["bones"]}
    length = (math.dist(rest["thigh_l"], rest["calf_l"])
              + math.dist(rest["calf_l"], rest["foot_l"]) + rest["foot_l"][1])
    gate("WORK-5", base["frames"][:onset] == feed["frames"][:onset], "same lead-in")
    gate("TIME-7", base["phase"] == feed["phase"] and base["planted"] == feed["planted"],
         "same stride phase and support plan with and without the feeding layer")
    for label, take in (("base", base), ("feed", feed)):
        frames = take["frames"]
        finite = all(math.isfinite(v) for frame in frames for key in ("joints", "tips", "sites")
                     for xyz in frame[key] for v in xyz)
        gate("TIME-1", finite, f"{label} finite coordinates")
        time_checks(gate, frames[onset-1:], bones, length, fps, book)
        gap = min(take["gaps"][onset:])
        gate("UPPER-3", gap >= 0, f"{label} clearance {gap*1000:.6f} mm")
        cap = min(take["floor"][onset:])
        soles = [j for j, s in enumerate(sites) if s.startswith(("toe", "heel"))]
        low = min(f["sites"][j][1] for f in frames[onset:] for j in soles)
        gate("FEET-4", low >= -.01*rig["height"] and cap >= -.0001,
             f"{label} sole {low*1000:.6f} mm, capsule {cap*1000:.6f} mm, "
             f"lead-in capsule {min(take['floor'][:onset])*1000:.6f} mm")
        limit = max(take["limits"])
        gate("RIG-5", limit < 1e-5, f"{label} max clamp delta {limit:.8g} rad")
        slip, error, drift = supports(take, sites, onset, end, book)
        tolerance = .03 * stride * fps / speed
        gate("FEET-1", slip <= book.SLIP and drift < .0001,
             f"{label} GATE-05 {slip*1000:.5f} mm, plan drift {drift*1000:.5f} mm")
        gate("FEET-3", error <= tolerance,
             f"{label} edges {error} frames, limit {tolerance:.3f} frames")
        high = max(min(f["sites"][j][1] for j in soles) for f in frames[onset:end])
        gate("FEET-5/Q28", high <= book.TOUCH and all(any(row) for row in take["planted"][onset:end]),
             f"{label} highest supporting sole {high*1000:.6f} mm")
    head = bones.index("head")
    bill = sites.index("mouth")
    frames = feed["frames"]
    mouths = [f["sites"][bill] for f in frames]
    error = max(abs(p[1]) for p in mouths[full:release])
    gate("WORK-3", error < .0001 and min(p[1] for p in mouths) >= -.0001,
         f"bill at ground {error*1000:.6f} mm")
    gate("POSE-1", abs(mouths[-1][1]-base["frames"][-1]["sites"][bill][1]) < .0001,
         f"final bill height {mouths[-1][1]*1000:.5f} mm")
    # BEAST-8 Q26. Predict the entire head path from the requested speed
    # and one starting phase. Later phase readings cannot hide a bad hold.
    hold = max(0, .59 - .31*speed)
    phase = 2 * feed["phase"][full]
    per_step = stride/2

    def distance(frame):
        u = phase + frame*speed/(fps*per_step)
        if not hold:
            return u * per_step
        return (math.floor(u) + walk.smooth((u % 1)/(1-hold))) * per_step

    heads = [f["joints"][head] for f in frames[full:release]]
    deviation = max(math.dist(h, book.sub(heads[0], (0, 0, distance(i)-distance(0))))
                    for i, h in enumerate(heads))
    spans = book.runs([(phase+i*speed/(fps*per_step)) % 1 >= 1-hold for i in range(len(heads))])
    fixed = max((math.dist(heads[a], heads[i]) for a, b in spans
                 for i in range(a, b+1)), default=0)
    gate("Q26", deviation < .0001 and fixed < .00005 and (not hold or bool(spans)),
         f"trajectory {deviation*1000:.6f} mm, {len(spans)} holds {fixed*1000:.6f} mm")
    nod = max(book.angle_deg((0, -1, 0), book.sub(m, h))
              for m, h in zip(mouths[full:release], heads))
    gate("BEAST-8", nod < 2, f"bill off vertical {nod:.6f} degrees")
    pelvis = data["names"].index("pelvis.flex")
    plain = [math.degrees(row[pelvis]) for row in base["turns"][full:release]]
    loaded = [math.degrees(row[pelvis]) for row in feed["turns"][full:release]]
    gate("Q29", max(abs(x+10) for x in plain) < .01,
         f"base 10 degrees back, feeding trunk {min(loaded):.3f}..{max(loaded):.3f} forward")
    return failed


def verify(data, book, walk):
    failures = compare(data, book, walk)
    if failures:
        return False
    # WORK-12. Each deliberate fault is confined to its own copy.
    for target, rule in ((1, "WORK-3"), (1, "Q26"), (1, "FEET-1"), (1, "TIME-4"),
                         (0, "FEET-1"), (0, "FEET-3")):
        broken = copy.deepcopy(data)
        take = broken["takes"][target]
        i = data["release"]-data["onset"]
        frame = take["frames"][i]
        if rule == "WORK-3":
            frame["sites"][data["sites"].index("mouth")][1] += .01
        elif rule == "Q26":
            frame["joints"][data["bones"].index("head")][2] += .01
        elif rule == "FEET-1":
            side = "l" if take["planted"][i][0] else "r"
            frame["sites"][data["sites"].index("heel_"+side)][2] += .01
        elif rule == "FEET-3":
            for row in take["planted"]:
                row.reverse()
        else:
            frame["joints"][data["bones"].index("pelvis")][1] += .1
        found = rule in compare(broken, book, walk, False)
        print("PASS" if found else "FAIL", "WORK-12", "feed" if target else "base", rule, "fault detection")
        if not found:
            return False
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, nargs="+")
    parser.add_argument("--book", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0, str(unpack(args.book, Path(tmp))))
        import check
        import walk

        results = [verify(json.loads(path.read_bytes()), check, walk) for path in args.capture]
        sys.exit(not all(results))
