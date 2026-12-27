"""Measure final carries, weapon controls and reload handoffs. Check the player camera on first-person clips."""
import argparse
import itertools
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import DIGITS, clip_info, unpack


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def components(p, basis):
    return tuple(dot(p, axis) for axis in basis)


def samples(frame):
    for side in "lr":
        hand = frame[side]
        yield hand["elbow"]
        yield hand["wrist"]
        for digit in DIGITS:
            yield from hand[digit]
    for name, shape in frame["things"].items():
        if "capsule" in shape:
            a, b, _ = shape["capsule"]
            yield a
            yield b
        elif "box" in shape:
            center, *axes, half = shape["box"]
            yield center
            for signs in itertools.product((-1, 1), repeat=3):
                yield tuple(center[i] + sum(axis[i] * h * sign for axis, h, sign in zip(axes, half, signs))
                            for i in range(3))
        else:
            raise ValueError(f"VIEW-6: unmeasured prop {name}")


def camera_points(frame, points):
    camera = frame["camera"]
    if camera["forward"] != [0, 0, -1] or camera["up"] != [0, 1, 0]:
        raise ValueError("Expected studio eye axes")
    for point in points:
        x, y, z = sub(point, camera["pos"])
        yield x, y, -z


def project(view, camera, p, pitch=0):
    # VIEW-7. In first-person space the weapon and arms are children of
    # the camera. Rotate both into the world before projecting on its axes.
    x, y, z = p
    c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    world = x, c*y + s*z, -s*y + c*z
    local = components(world, ((1, 0, 0), (0, c, -s), (0, s, c)))
    on = view.screen(local, camera["fov"], camera["aspect"])
    return on is not None and max(map(abs, on)) <= 1


def aim_clear(frame, motion, index):
    # GATE-43 traces five rays on alternating frames. Run the book's
    # geometry and distances on every frame, including the guards.
    from hand import Box, Capsule
    from measure import add, mul, unit

    camera = motion["view"]
    origin = frame["camera"]["pos"]
    solids = []
    for name in camera["own"]:
        kind, dimensions = next(iter(frame["things"][name].items()))
        solids.append((name, {"box": Box, "capsule": Capsule}[kind](*dimensions)))
    for side in "lr":
        hand = frame[side]
        solids.append((side + " arm", Capsule(hand["elbow"], hand["wrist"], 0.04)))
        for digit in DIGITS:
            points = hand[digit]
            for a, b in zip(points, points[1:]):
                solids.append((side + " " + digit, Capsule(a, b, motion["finger_radius"])))
    k = math.tan(math.radians(camera["free"]))
    for x, y in ((0, 0), (0, k), (0, -k), (k, 0), (-k, 0)):
        ray = unit((x, y, -1))
        depth = camera["near"]
        while depth < 2:
            point = add(origin, mul(ray, depth))
            gap, name = min((shape.gap(point), name) for name, shape in solids)
            if gap < 0.001:
                raise ValueError(f"VIEW-4: {name} in the aim cone at frame {index}")
            depth += max(gap, 0.002)


def reach_report(frames):
    for side in "lr":
        reaches = []
        for frame in frames:
            hand = frame[side]
            upper = math.dist(hand["shoulder"], hand["elbow"])
            fore = math.dist(hand["elbow"], hand["wrist"])
            if min(upper, fore) <= 0:
                raise ValueError("UPPER-1: missing limb length")
            reaches.append(math.dist(hand["shoulder"], hand["wrist"]) / (upper + fore))
        peak = max(reaches)
        print(f"UPPER-1: longest {side} wrist reach {100*peak:.3f}% at frame {reaches.index(peak)}.")
        if not all(0 <= value <= 0.98 for value in reaches):
            raise ValueError(f"UPPER-1: {side} wrist exceeds 98% of measured arm length")


def camera_report(motion, view, args):
    camera = motion["view"]
    print(f'VIEW-5: {view.vertical_fov(camera["fov"], camera["aspect"]):.2f} degrees vertical, '
          f'{camera["fov"]:.2f} horizontal. Camera-relative pitch sweep {args.pitch}.')
    if motion["axes"]["units_per_metre"] != 1:
        raise ValueError("Expected metres")
    seen = []
    nearest = (math.inf, None)
    room = args.room
    far = 0
    sets = []
    for i, frame in enumerate(motion["frames"]):
        for side in "lr":
            point, = camera_points(frame, [frame[side]["shoulder"]])
            for pitch in (0, *args.pitch):
                if project(view, camera, point, pitch):
                    seen.append((i, side, pitch))
        aim_clear(frame, motion, i)
        points = list(camera_points(frame, samples(frame)))
        far = max(far, *(math.hypot(*p) for p in points))
        visible = [p for p in points if project(view, camera, p)]
        if not visible:
            raise ValueError(f"No first-person samples in view at frame {i}")
        nearest = min(nearest, (min(p[2] for p in visible), i))
        sets.append(points)
    print(f"VIEW-4: five aim rays clear in all {len(sets)} poses.")
    print(f"VIEW-5: shoulder visible {len(seen)} times, first {seen[:1]}.")
    print(f"VIEW-6: {len(sets)} frames, arm and finger joints, capsule ends, box centres and corners. "
          f"Nearest on screen {nearest[0]*1000:.2f} mm at frame {nearest[1]}, farthest {far*1000:.2f} mm.")
    if seen:
        raise ValueError("VIEW-5: visible shoulder")
    for near in sorted({camera["near"], args.near}):
        # view.py considers *every* sample ahead of the camera for shrink,
        # including samples outside the field of view. Keep that result.
        failed = 0
        for points in sets:
            try:
                view.shrink(points, near, room)
            except ValueError:
                failed += 1
        print(f"VIEW-6: at {near*1000:.1f} mm near, {room*1000:.1f} mm room, "
              f"single depth range infeasible in {failed}/{len(sets)} frames.")
        if nearest[0] <= near + motion["finger_radius"]:
            raise ValueError("VIEW-6: on-screen sample cut by near plane")
    # view.py specifies a second depth range when the shared one cannot
    # shrink. Scale that near plane with the viewmodel, preserving its
    # original clipping and projection. Only on-screen points can be cut.
    factor = min(1, room/far)
    own_near = camera["near"] * factor
    for points in sets:
        visible = [p for p in points if project(view, camera, p)]
        if view.shrink(visible, own_near, room) < factor:
            raise ValueError("VIEW-6: visible samples exceed wall room")
    print(f"VIEW-6: for these samples a separate arm depth range can use scale {factor:.6f}, "
          f"near {own_near*1000:.2f} mm to retain studio clipping. Offline projection only.")


def handoffs(frames, fps, spans):
    # HAND-9 requests GATE-41 on the object too. check_hands.py only
    # applies it to arm and digit points. Measure each magazine separately.
    worst = 0
    for name, changes in (("magazine_old_0", spans[0:3:2]), ("magazine_new_0", (spans[3], spans[-1]))):
        centers = [frame["things"][name]["box"][0] for frame in frames]
        delta = [math.dist(sub(a, b), sub(b, c)) * fps for a, b, c in zip(centers, centers[1:], centers[2:])]
        for i in range(2, len(delta) - 2):
            near = max(delta[max(0, i-6):i-1] + delta[i+2:i+7] + [0.02])
            if delta[i] > 5 * near and delta[i] > 0.5:
                raise ValueError(f"HAND-9: {name} centre pops at frame {i+1} by {delta[i]:.3f} m/s")
        for t in changes:
            # Compare the sample on either side of a change to the
            # midpoint of its two neighbours (TIME-4 second difference).
            i = math.floor(t * fps)
            if i < 1 or i >= len(centers) - 2:
                raise ValueError("HAND-9: missing frames around parent switch")
            worst = max(worst, max(delta[i-1:i+1]) / (2 * fps))
    print(f"HAND-9: no GATE-41 pops in the magazine centres. "
          f"Worst handoff midpoint error {worst*1000:.3f} mm.")
    if worst > 0.002:
        raise ValueError("HAND-9: magazine handoff moved more than two millimetres")


def slot_report(motion, clip):
    events = clip["events"]
    times = {event["name"]: event["time"] for event in events}
    if len(events) != len(times):
        raise ValueError("VIEW-10: ambiguous event times")
    if not math.isclose((clip["count"] - 1) * clip["step"], (len(motion["frames"]) - 1) / motion["fps"], rel_tol=1e-6):
        raise ValueError("CHECK-7: clip length differs from export")
    push, click = times["magazine_push"], times["magazine_in"]
    order = ("out", "at_opening", "stored", "taken", "clear", "push", "in")
    spans = [times["magazine_" + name] for name in order]
    if any(a >= b for a, b in zip(spans, spans[1:])):
        raise ValueError("VIEW-10: unordered magazine events")
    weapon = "pistol" if clip["name"] == "reload_pistol" else "rifle"
    gun, = [h for h in clip["held"] if h["prop"] == weapon]
    parents = [h for h in clip["held"] if h["prop"] == "magazine"]
    switches = [(gun["from"], spans[0]), (spans[0], spans[2]), (spans[3], click), (click, gun["to"])]
    if [(h["from"], h["to"]) for h in parents] != switches:
        raise ValueError("VIEW-10: magazine handoffs do not match clip events")
    if [h["hand"] == gun["hand"] for h in parents] != [True, False, False, True]:
        raise ValueError("VIEW-10: wrong magazine parent")
    frames = motion["frames"]
    fps = motion["fps"]
    if not 0 < push < click < (len(frames) - 1)/fps:
        raise ValueError("VIEW-10: no complete push")
    if not all(f["things"].keys() == frames[0]["things"].keys() for f in frames):
        raise ValueError("VIEW-10: missing prop shapes")

    handoffs(frames, fps, spans)

    def relative(frame):
        weapon, *basis, _ = frame["things"]["weapon_0"]["box"]
        magazine, *axes, _ = frame["things"]["magazine_new_0"]["box"]
        return components(sub(magazine, weapon), basis), [components(axis, basis) for axis in axes]

    seat, seated_axes = relative(frames[-1])
    samples = [relative(frame) for i, frame in enumerate(frames) if push <= i/fps < click]
    if not samples:
        raise ValueError("VIEW-10: no frames of the push")
    error = max(math.degrees(math.acos(min(1, max(-1, dot(a, b)))))
                for _, axes in samples for a, b in zip(axes, seated_axes))
    travel = math.dist(samples[0][0], seat)
    print(f"VIEW-10: {len(samples)} samples from push to click at {click:.4f} s, "
          f"{travel*1000:.3f} mm to seat, worst box axis deviation {error:.4f} degrees.")
    if error >= 2 or abs(travel - 0.05) > 0.002:
        raise ValueError("VIEW-10: final push outside angle or HAND-9 position tolerance")


def box_turns(motion, expected=5):
    # HAND-8. check_hands.py measures rotation for capsules. For a box,
    # the full orientation is known. Use its three axes in the same
    # hand basis as GATE-37 and the trace of the relative rotation.
    from measure import cross, mul, unit

    def orientation(frame, hold):
        hand = frame[hold["hand"]]
        forward = unit(sub(hand["middle"][0], hand["wrist"]))
        across = sub(hand["index"][0], hand["little"][0])
        thumb = unit(sub(across, mul(forward, dot(across, forward))))
        palm = cross(thumb, forward) if hold["hand"] == "r" else cross(forward, thumb)
        box = frame["things"][hold["thing"]]["box"]
        return [components(unit(axis), (forward, palm, thumb)) for axis in box[1:4]]

    if len(motion["holds"]) != expected:
        raise ValueError(f"HAND-8: expected {expected} weapon and magazine holds")
    spans = list(motion["holds"])
    if "support" in motion:
        # The supporting hand clasps the hand carrying the rigid box.
        # It must share that orientation even without a second shaft.
        spans.append({**motion["support"], "thing": spans[0]["thing"]})
    worst = (0, 0, "")
    for hold in spans:
        start, end = hold["from"], hold["to"]
        if not 0 <= start <= end < len(motion["frames"]):
            raise ValueError("HAND-8: invalid hold interval")
        initial = orientation(motion["frames"][start], hold)
        for i in range(start, end + 1):
            now = orientation(motion["frames"][i], hold)
            trace = sum(dot(a, b) for a, b in zip(initial, now))
            if not math.isfinite(trace):
                raise ValueError("HAND-8: invalid box orientation")
            angle = math.degrees(math.acos(min(1, max(-1, (trace - 1) / 2))))
            worst = max(worst, (angle, i, hold["thing"]))
    print(f"HAND-8: {len(spans)} hand-to-box orientations, largest turn {worst[0]:.4f} degrees "
          f"on {worst[2]} at frame {worst[1]}.")
    if worst[0] > 2:
        raise ValueError("HAND-8: box turned more than two degrees in the hand")


def pistol_transfer(motion, clip):
    """Plate, clasp, seated and withdrawn geometry in the actual played frames."""
    frames, fps = motion["frames"], motion["fps"]
    count = len(frames)
    rate, left = divmod(count - 1, clip["count"] - 1)
    if left or not rate or clip["loops"] or fps < 60 - 1.e-4:
        raise ValueError("WORK-5: expected every source key and all intervening samples")
    timeline = {event["name"]: round(event["time"] * fps) for event in clip["events"]}
    exits, stows, takes, seats = [timeline["magazine_" + event] for event in ("out", "stored", "taken", "in")]
    if not frames[0]["supporting"] or not frames[-1]["supporting"]:
        raise ValueError("HAND-8: expected the same clasp before and after reload")
    first = next(i for i, f in enumerate(frames) if not f["supporting"])
    last = max(i for i, f in enumerate(frames) if not f["supporting"])
    if not first < exits < seats < last or any(f["supporting"] for f in frames[first:last+1]):
        raise ValueError("HAND-8: unexpected support phases")
    for samples in (frames[:first], frames[last+1:]):
        clasp_report({"frames": samples, "support": {"hand": "l", "on": "r", "from": 0, "to": len(samples) - 1}})
    if any(not 0 <= f["clasp"]["depth"] <= .002 for f in frames):
        raise ValueError("HAND-5: inter-hand depth over 2 mm")
    holds = motion["holds"]
    if (len(holds) != 3 or holds[0]["from"] or holds[0]["to"] != count - 1 or holds[0]["hand"] != "r"
            or not holds[0]["thing"].startswith("weapon_")):
        raise ValueError("HAND-8: expected one continuous trigger grip and two magazine grips")
    for phase, hold, start, end in (("old", holds[1], exits, stows), ("new", holds[2], takes, seats)):
        if (hold["hand"] != "l" or hold["thing"] != f"magazine_{phase}_0" or hold["from"] != start
                or not end <= hold["to"] <= end + rate):
            raise ValueError(f"HAND-9: incomplete {phase} contact at handoff")
        error = drift = 0
        for f in frames[start:hold["to"] + 1]:
            pinch = f["pinch"]
            width = 2 * f["things"][hold["thing"]]["box"][-1][2]
            if not (0 <= pinch["index"] <= 45 and 0 <= pinch["thumb"] <= 45 and 0 <= pinch["facing"] <= 50
                    and abs(pinch["gap"] - width) <= .002):
                raise ValueError(f"HAND-10: {phase} pinch is not opposed on the plate")
            error = max(error, abs(pinch["gap"] - width))
            drift = max(drift, math.dist(pinch["center"], f["marks"][hold["thing"]]))
        print(f"HAND-10: {phase} worst width error {1000*error:.3f} mm, pad centre miss {1000*drift:.3f} mm.")
        if drift > .002:
            raise ValueError(f"HAND-10: {phase} pinch centre left the plate")
    worst = 0
    for i, f in enumerate(frames):
        m = f["marks"]
        if i <= exits or i >= seats:
            actual = m["base_old" if i <= exits else "base_new"]
            worst = max(worst, math.dist(actual, m["seat"]))
        if timeline["magazine_push"] <= i <= seats:
            delta = sub(m["base_new"], m["seat"])
            axis = m["slot_axis"]
            parallel = dot(axis, delta)
            miss = math.dist(delta, [v * parallel for v in axis])
            worst = max(worst, miss)
    print(f"VIEW-10: maximum seated or lateral error {1000 * worst:.4f} mm.")
    if worst > .002:
        raise ValueError("VIEW-10: plate not in the well or off axis during the final push")


    pistol_speeds(frames, fps, rate, first - 1, exits, stows, takes, seats, holds[2]["to"], last + 1)


def pistol_speeds(frames, fps, rate, start, exits, stows, takes, seats, release, end):
    """UPPER-8, HAND-7/9. Measure the wrist between each actual handoff."""
    # HAND-9 opens in place for the book's 0.25 s before moving.
    # USE-4 pauses for 0.1 s on taking before each carry.
    opening, pause = [rate * round(t * fps / rate) for t in (.25, .1)]
    trips = [(start + opening, exits), (exits + pause, stows), (stows + opening, takes),
             (takes + pause, seats), (release + opening, end)]
    for side in ("l", "r"):
        for i, (a, b) in enumerate(trips):
            if side == "r" and i not in (0, 4):
                continue
            if a % rate or b % rate or a >= b:
                raise ValueError("HAND-9: expected handoffs on source frames")
            points = [f[side]["wrist"] for f in frames[a:b + 1]]
            speeds = [math.dist(x, y) * fps for x, y in zip(points, points[1:])]
            keys = points[::rate]
            raw = [math.dist(x, y) * fps / rate for x, y in zip(keys, keys[1:])]
            # HAND-7 finishes the straight-in stroke at .30+.62. The
            # rest of the reach closes the digits at a stationary wrist.
            # The pistol reaches its high mark one POSE-5 lead earlier.
            # On return it travels to the last sample, driving both hands.
            stop = (b - a) / fps
            if i in (0, 2):
                straight = stop * (1 - (1 - .30 - .62) / (2 - .62))
                if side == "r":
                    stop -= .06
                elif i == 0:
                    stop = max(straight, stop - .06)
                else:
                    stop = straight
            last = math.ceil(stop * fps / rate)
            tops = [j + 1 for j, (x, y, z) in enumerate(zip(raw, raw[1:], raw[2:])) if x < y >= z]
            moving = [j for j in tops if j < last]
            residual = max((1000 * math.dist(x, keys[-1]) for x in keys[last:]), default=0)
            peak, distance, span = max(speeds), sum(speeds) / fps, (b - a) / fps
            share = (speeds.index(peak) + .5) / len(speeds)
            print(f"UPPER-8: {side} trip {i+1}: {distance:.3f} m in {span:.3f} s, "
                  f"{peak:.3f} m/s at {share:.1%}, peaks {len(moving)} in travel, "
                  f"{len(tops)} total, closing drift {residual:.4f} mm.")
            if residual > 2 or not 1 <= len(moving) <= 2:
                raise ValueError("HAND-7: extra wrist peaks or wrist moving during closure")
            if i in (1, 3):
                if not (.21 <= share <= .46 and .60 <= distance <= 1.07 and 1.32 <= span <= 1.68 and .90 <= peak <= 1.47):
                    raise ValueError("HAND-9: magazine carry outside duration or speed bounds")
            elif not .25 <= share <= .44 or .38 <= distance <= .85 and not (.63 <= span <= 1.10 and .82 <= peak <= 1.47):
                raise ValueError("UPPER-8: reach outside duration or speed bounds")


def clasp_report(motion):
    # CHECK-7 has no rigid shape for a clasp on another hand. Measure
    # its opposed skin contacts and the grip position in the left hand.
    from measure import unit, cross, mul
    frames = motion["frames"]
    if motion["support"] != {"hand": "l", "on": "r", "from": 0, "to": len(frames) - 1}:
        raise ValueError("HAND-8: incomplete left clasp")
    depth = drift = 0
    initial = None
    for i, frame in enumerate(frames):
        clasp = frame["clasp"]
        if clasp["parts"] < 2 or not clasp["opposed"]:
            raise ValueError(f"HAND-6: left clasp loses opposition at frame {i}")
        if not math.isfinite(clasp["depth"]):
            raise ValueError("HAND-5: invalid inter-hand depth")
        depth = max(depth, clasp["depth"])
        hand = frame["l"]
        forward = unit(sub(hand["middle"][0], hand["wrist"]))
        across = sub(hand["index"][0], hand["little"][0])
        thumb = unit(sub(across, mul(forward, dot(across, forward))))
        mark = sub(frame["marks"]["clasp"], hand["wrist"])
        at = components(mark, (forward, cross(forward, thumb), thumb))
        initial = initial or at
        drift = max(drift, math.dist(at, initial))
    print(f"HAND-6/8: clasp opposed in all {len(frames)} frames, inter-hand "
          f"depth {depth*1000:.3f} mm, slip {drift*1000:.3f} mm.")
    if depth > .002 or drift > .002:
        raise ValueError("HAND-5/8: clasp exceeds 2 mm")


def press_report(motion, clip, components=None):
    # USE-10. Recompute the control path from the two moving gun marks
    # independently of the pad. Both are measured in the same FK frame.
    from use import press
    from measure import unit

    frames, fps = motion["frames"], motion["fps"]
    if clip["loops"] or not math.isclose((clip["count"] - 1) * clip["step"],
                                          (len(frames) - 1) / fps, rel_tol=1e-6):
        raise ValueError("WORK-5: expected the full non-looping action")
    event, = clip["events"]
    if event["name"] != "bolt" or not math.isclose(event["time"], .5 + .75 * .3, abs_tol=1e-6):
        raise ValueError("USE-10: bolt event must mark the open position")
    held = clip["held"]
    props = {"pistol"} if clip["name"] == "clear_jam_pistol" else {"rifle", "magazine"}
    if len(held) != len(props) or {h["prop"] for h in held} != props or len({h["hand"] for h in held}) != 1:
        raise ValueError("HAND-8: incorrect held props or parents")
    hold, = motion["holds"]
    if hold["hand"] != "r" or hold["from"] != 0 or hold["to"] != len(frames) - 1 or "support" in motion:
        raise ValueError("HAND-8: expected one continuous trigger hold")
    modeled = clip["name"] == "clear_jam_rifle"
    if components is not None and (not modeled or len(components) != len(frames)):
        raise ValueError("USE-10: moving part sample count or source mismatch")
    worst, miss, lead, off, lag = 0, 0, 0, 0, 0
    for i, frame in enumerate(frames):
        if "camera" in frame:
            raise ValueError("Unexpected player camera in world action")
        data = frame["press"]
        button, opened = (frame["marks"][k] for k in ("control", "opened"))
        pad, cap = data["pad"], data["cap"]
        if modeled != (data["triangles"] > 0):
            raise ValueError(f"USE-10: wrong moving component at frame {i}")
        offset = math.dist(frame["marks"]["landmark"], button)
        if not math.isclose(offset, data["offset"], abs_tol=1e-6):
            raise ValueError(f"USE-10: guide surface moved off its landmark at frame {i}")
        if components is not None:
            part = components[i]
            if (part["vertices"] <= 0 or part["stationary"] <= 0 or not 0 <= part["error"] <= 1e-6
                    or not math.isclose(part["travel"], data["travel"], abs_tol=1e-6)):
                raise ValueError(f"USE-10: rendered geometry differs from cap at frame {i}")
        u = min(1, max(0, (i / fps - .5) / .3))
        depth = math.dist(opened, button)
        if not all(math.isfinite(x) for x in (*pad, *cap, *button, *opened, data["u"], data["travel"], data["wanted"])):
            raise ValueError(f"USE-10: invalid press data at frame {i}")
        if depth <= 0 or abs(u - data["u"]) > 1e-6:
            raise ValueError(f"USE-10: invalid stroke or timing at frame {i}")
        axis = unit(sub(opened, button))
        target, travel = press(button, axis, depth, u)
        pushed = max(0, dot(sub(pad, button), axis))
        constrained = min(depth, pushed) if data["u"] >= .5 else 0
        if abs(data["wanted"] - travel) > 1e-6 or abs(data["travel"] - constrained) > 1e-6:
            raise ValueError(f"USE-10: inconsistent intended or actual travel at frame {i}")
        lag = max(lag, travel - pushed)
        expected = tuple(x + y * data["travel"] for x, y in zip(button, axis))
        if math.dist(cap, expected) > 1e-6 or not 0 <= data["travel"] <= depth + 1e-6:
            raise ValueError(f"USE-10: cap left its guide at frame {i}")
        worst = max(worst, math.dist(pad, target))
        off = max(off, abs(data["travel"] - travel))
        lead = max(lead, data["travel"] - pushed)
        if u >= .5:
            miss = max(miss, math.dist(pad, cap))
    if modeled:
        print(f'USE-10: {data["triangles"]} bolt triangles. Landmark to surface {offset * 1000:.3f} mm.')
        if components is not None:
            print(f'USE-10: {part["vertices"]} moving vertices and {part["stationary"]} stationary vertices '
                  f'verified in {len(components)} rendered poses.')
    else:
        print("USE-10: pistol model has no separate slide. Point cap only.")
    print(f"USE-10: {depth * 1000:.3f} mm stroke. Worst pad path error {worst * 1000:.3f} mm, "
          f"raw finger lag {lag * 1000:.3f} mm, cap travel error {off * 1000:.3f} mm, "
          f"contact gap {miss * 1000:.3f} mm, lead {lead * 1000:.5f} mm.")
    if max(miss, worst, off) > .002 or lead > 1e-6:
        raise ValueError("USE-10: pad missed by over 2 mm or cap led the finger")


def disarm_report(motion, clip):
    """HAND-8. Require the clasp up to the exchange and both hands free afterwards."""
    frames = motion["frames"]
    if clip["loops"] or not math.isclose((len(frames) - 1) / motion["fps"], 1, abs_tol=1e-6):
        raise ValueError("WORK-5: expected the complete one-second disarm")
    if clip["events"] != [{"name": "release", "time": .5}]:
        raise ValueError("HAND-8: incorrect exchange clock")
    if [(p["prop"], p["hand"], p["from"], p["to"]) for p in clip["held"]] != [("pistol", 1, 0., .5)]:
        raise ValueError("HAND-8: incorrect firearm or ownership")
    exchange = round(.5 * motion["fps"])
    if [(h["hand"], h["from"], h["to"]) for h in motion["holds"]] != [("r", 0, exchange - 1)]:
        raise ValueError("HAND-8: wrong trigger interval")
    for i, frame in enumerate(frames):
        holding = i < exchange
        if any(present != holding for present in (bool(frame.get("things", {})), "clasp" in frame,
                                                   "clasp" in frame.get("marks", {}))):
            raise ValueError(f"HAND-8: incorrect possession at frame {i}")
    clasp_report({**motion, "frames": frames[:exchange]})
    box_turns(motion, 1)
    print(f"HAND-8: exchange at frame {exchange}, {len(frames) - exchange} free frames.")


def weapon_report(motion, clip):
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete cycles")
    held = {(h["prop"], h["hand"]) for h in clip["held"]}
    clasp = clip["name"] in ("pistol_ready", "pistol_aim", "down_pistol")
    props = {"pistol"} if clasp else {"rifle", "magazine"}
    if {name for name, _ in held} != props or len({hand for _, hand in held}) != 1:
        raise ValueError("HAND-8: incorrect held props or parents")
    sides = {"r"} if clasp else {"l", "r"}
    if {h["hand"] for h in motion["holds"]} != sides or any(
            h["from"] != 0 or h["to"] != len(frames) - 1 for h in motion["holds"]):
        raise ValueError("HAND-8: incomplete paired hold")
    if clasp:
        clasp_report(motion)
    if clip["name"] not in ("rifle_aim", "pistol_aim"):
        return
    if clasp:
        print("VIEW-8: the pistol has one named sight. Its axis at the muzzle is geometric, not a second sight.")
    marks = ("sight", "sight_axis_at_muzzle") if clasp else ("rear_sight", "front_sight")
    for name in marks:
        largest = (0, 0)
        for i, f in enumerate(frames):
            origin = f["look"]["eye"]
            aim = sub(f["look"]["at"], origin)
            delta = sub(f["marks"][name], origin)
            if not math.isfinite(dot(aim, delta)) or dot(aim, delta) <= 0:
                raise ValueError("VIEW-8: sight missing in front of the eye")
            cosine = dot(aim, delta) / (math.hypot(*aim) * math.hypot(*delta))
            largest = max(largest, (math.degrees(math.acos(min(1, max(-1, cosine)))), i))
        print(f"VIEW-8: {name} worst deviation {largest[0]:.5f} degrees at frame {largest[1]}.")
        if largest[0] > .05:
            raise ValueError("VIEW-8: sight outside 0.05 degrees")


def carry_speed(frames, fps, rate, start, end, i, hand="r", reach=False):
    # UPPER-8. Count local maxima at the actual source knots. Also
    # measure the largest speed across *all* playback subdivisions.
    points = [f[hand]["wrist"] for f in frames[start * rate:end * rate + 1]]
    knots = points[::rate]
    speeds = [math.dist(a, b) * fps / rate for a, b in zip(knots, knots[1:])]
    peaks = sum(a < b >= c for a, b, c in zip(speeds, speeds[1:], speeds[2:]))
    played = [math.dist(a, b) * fps for a, b in zip(points, points[1:])]
    peak = max(played)
    path_length = sum(played) / fps
    if reach:
        # The whole reach occupies an integer number of source intervals.
        # At 240 Hz stored as an f32 step, 264 intervals read 1.100000024 s.
        everyday = math.ceil(.63 * fps) <= len(played) <= round(1.10 * fps)
    else:
        everyday = .63 <= len(played) / fps <= 1.10
    if .38 <= path_length <= .85 and not (everyday and .82 <= peak <= 1.47):
        raise ValueError(f"UPPER-8: trip {i + 1} outside everyday reach time or speed for {path_length:.3f} m")
    top = (played.index(peak) + .5) / len(played)
    low, high = (.25, .44) if reach else (.21, .46)
    if not 1 <= peaks <= 2 or not low <= top <= high:
        raise ValueError(f"UPPER-8: trip {i + 1} has {peaks} speed peaks, top at {top:.1%}")
    return f"{peaks} at {top:.1%}, {peak:.3f} m/s"


def draw_thrust(trace, tip, target, normal, peak, stop):
    # UPPER-12. Plot every measured tip in the plane spanned by the
    # target normal and the played follow-through. One unit per mm.
    from measure import unit, mul
    x = unit(mul(normal, -1))
    end = sub(tip[stop], target)
    y = unit(sub(end, mul(x, dot(end, x))))
    points = [(1000 * dot(sub(t, target), x), -1000 * dot(sub(t, target), y)) for t in tip]
    lo_x, lo_y = (min(a) - 4 for a in zip(*points))
    w, h = (max(a) - min(a) + 8 for a in zip(*points))
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{lo_x} {lo_y} {w} {h}">',
           f'<rect x="{lo_x}" y="{lo_y}" width="{w}" height="{h}" fill="white"/>',
           '<polyline fill="none" stroke="#666" stroke-width=".25" points="' +
           ' '.join(f'{u:.5f},{v:.5f}' for u, v in points) + '"/>']
    for i, (u, v) in enumerate(points):
        svg.append(f'<circle cx="{u:.5f}" cy="{v:.5f}" r=".32" fill="#134862"><title>Frame {i}</title></circle>')
    u, v = points[peak]
    svg.extend([f'<circle cx="{u}" cy="{v}" r="1.5" fill="#ad5911"><title>Peak speed</title></circle>',
                '<circle cx="0" cy="0" r="1.5" fill="#922"><title>Target</title></circle>', '</svg>'])
    with trace.open("x", encoding="utf-8") as file:
        print(*svg, sep="\n", file=file)


def wrist_rotation(frame, hand):
    from hand import wrist_angles
    from measure import unit, cross, mul
    h = frame[hand]
    fingers = unit(sub(h["middle"][0], h["wrist"]))
    thumb = sub(h["index"][0], h["little"][0])
    thumb = unit(sub(thumb, mul(fingers, dot(thumb, fingers))))
    palm = cross(thumb, fingers) if hand == "r" else cross(fingers, thumb)
    axes = dict(pos=h["wrist"], fingers=fingers, thumb=thumb, palm=palm)
    return wrist_angles(h["shoulder"], h["elbow"], axes)


def wrist_strain(frame, hand):
    from use import strain
    return strain(*wrist_rotation(frame, hand))


def cover_report(frames, fps, rate, event, start, end):
    from measure import angle_deg, cross, mul
    if event["name"] != "mouth_covered" or round(event["time"] * fps) != start:
        raise ValueError("USE-4: missing start of the secondary contact")
    worst, side, index = max((wrist_strain(f, side), side, i)
                             for i, f in enumerate(frames) for side in "lr")
    print(f"USE-3: peak strain {worst:.5f} at frame {index} {side}.")
    if worst > 1:
        raise ValueError("USE-3: wrist beyond the hold limits")
    site = frames[0]["marks"]["mouth"]
    normal = frames[0]["marks"]["mouth_out"]
    gap = facing = 0
    for i, frame in enumerate(frames):
        marks, hand = frame["marks"], frame["l"]
        if marks["mouth"] != site or marks["mouth_out"] != normal:
            raise ValueError("HAND-8: moving secondary contact")
        if start <= i <= end:
            # HAND-1. Rebuild palm direction from the played left knuckles.
            fingers = sub(hand["middle"][0], hand["wrist"])
            across = sub(hand["index"][0], hand["little"][0])
            facing = max(facing, angle_deg(cross(fingers, across), mul(normal, -1)))
            gap = max(gap, math.dist(marks["cover"], site))
    print(f"HAND-8: secondary palm, {end - start + 1} poses, "
          f"worst gap {gap*1000:.5f} mm and turn {facing:.4f} degrees.")
    if gap > .002 or facing > 2:
        raise ValueError("HAND-8: palm moved off the secondary contact")
    rest = round(.5 * fps)
    for i, (a, b) in enumerate(((rest, start), (end, len(frames) - 1 - rest))):
        if a % rate or b % rate:
            raise ValueError("WORK-5: incomplete approach")
        speed = carry_speed(frames, fps, rate, a // rate, b // rate, i, "l", reach=True)
        print(f"UPPER-8: left wrist, {(b-a)/fps:.3f} s, peaks {speed}.")


def support_margin(frame, ground):
    # RIG-10. Use the same conventions as Moment.mass_ahead for the
    # unmeasured parts, projected in both horizontal directions.
    def centre(axis):
        def at(name):
            return frame[name][axis]
        total = .069 * at("head") + .435 * (at("pelvis") + at("chest")) / 2
        for side in "lr":
            def joint(name):
                return at(f"{name}_{side}")
            total += .014 * joint("ankle") + .006 * joint("wrist")
            for mass, fraction, a, b in (
                    (.142, .41, "hip", "knee"), (.043, .44, "knee", "ankle"),
                    (.027, .58, "shoulder", "elbow"), (.016, .46, "elbow", "wrist")):
                total += mass * ((1 - fraction) * joint(a) + fraction * joint(b))
        return total

    # UPPER-16, FEET-3. A conservative outline from the heel, ball and
    # toe marks in contact. A lifted heel cannot enlarge this outline.
    def area(a, b, p):
        return (b[0]-a[0]) * (p[1]-a[1]) - (b[1]-a[1]) * (p[0]-a[0])

    points = []
    for side in "lr":
        foot = [frame[f"{name}_{side}"] for name in ("heel", "ball", "toe")]
        contacts = [(x, z) for x, y, z in foot if abs(y - ground) <= .005]
        if not contacts:
            raise ValueError(f"FEET-3: missing planned {side} foot contact")
        points.extend(contacts)
    points = sorted(set(points))
    outline = []
    for vertices in (points, points[::-1]):
        half = []
        for vertex in vertices:
            while len(half) > 1 and area(half[-2], half[-1], vertex) <= 0:
                half.pop()
            half.append(vertex)
        outline.extend(half[:-1])
    if len(outline) < 3:
        raise ValueError("UPPER-16: contact marks do not span an area")
    c = (centre(0), centre(2))
    return min(area(a, b, c) / math.dist(a, b)
               for a, b in zip(outline, outline[1:] + outline[:1]))


def action_balance(motion, path, standing=False):
    body = json.loads(path.read_text())
    if (body["kind"] != ("stand" if standing else "action") or body["loop"] != standing or body["axes"] != motion["axes"]
            or body["fps"] != motion["fps"] or len(body["frames"]) != len(motion["frames"])):
        raise ValueError("WORK-5: body and hands do not describe the same playback")
    for frame, hands in zip(body["frames"], motion["frames"]):
        if any(math.dist(frame[f"{name}_{side}"], hands[side][name]) > .001
               for side in "lr" for name in ("shoulder", "elbow", "wrist")):
            raise ValueError("UPPER-1: different body and arm measurements")
    gap, index = min((support_margin(f, body["ground"]), i) for i, f in enumerate(body["frames"]))
    print(f"UPPER-16: least body mass margin inside sole contacts {1000*gap:.3f} mm at frame {index}.")
    if gap < 0:
        raise ValueError("UPPER-16: body mass outside the measured contacts")
    return body


def thrust_report(motion, clip, trace=None):
    # UPPER-12/13. Use the played FK tip, including every interpolation
    # sample. Skip only a reversal itself or the still impact plateau.
    from measure import angle_deg, mul
    frames, fps = motion["frames"], motion["fps"]
    rate, remainder = divmod(len(frames) - 1, clip["count"] - 1)
    if (clip["loops"] or not rate or remainder
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)):
        raise ValueError("WORK-5: incomplete thrust playback")
    tool, = clip["held"]
    hold, = motion["holds"]
    if (tool["prop"] != "knife" or hold["thing"] != "knife_0" or hold["hand"] != "r"
            or hold["from"] != 0 or hold["to"] != len(frames) - 1):
        raise ValueError("HAND-8: expected one uninterrupted knife hold")
    if clip["name"] in ("stab_behind", "stab_behind_low"):
        cover, event = clip["events"]
        margin = round(1.60 * fps)
        cover_report(frames, fps, rate, cover, margin, len(frames) - 1 - margin)
    else:
        event, = clip["events"]
        margin = round(.5 * fps)
    if event["name"] != "strike":
        raise ValueError("UPPER-13: missing strike event")
    wind = round(.2 * fps)
    swing = round(.4 * fps)
    pause = round(fps / 30)
    release = margin + wind
    contact = round(event["time"] * fps)
    stop = release + swing + pause
    end = len(frames) - 1 - margin
    if (not release < contact < stop - pause or (contact - margin) / fps < .34
            or not .7 <= (end - margin) / fps <= 1.2 + 1e-6):
        raise ValueError("UPPER-13: light timing or warning interval outside the book")
    tip = [f["marks"]["tip"] for f in frames]
    target = frames[0]["marks"]["target"]
    normal = frames[0]["marks"]["target_out"]
    for frame in frames:
        marks = frame["marks"]
        if (marks["target"] != target or marks["target_out"] != normal
                or set(frame["things"]) != {"knife_0", "knife_1", "knife_2"}):
            raise ValueError("HAND-5: moving target or missing knife geometry")
    miss = max(math.dist(target, t) for t in tip[contact:contact + pause + 1])
    direction = angle_deg(mul(normal, -1), frames[contact]["marks"]["tip_out"])
    if miss > .002 or direction > 2:
        raise ValueError(f"UPPER-12: contact missed by {miss * 1000:.4f} mm or {direction:.3f} degrees")
    if dot(sub(tip[release], tip[margin]), sub(target, tip[release])) >= 0:
        raise ValueError("POSE-3: warning no longer opposes the stroke")
    delta = [sub(b, a) for a, b in zip(tip, tip[1:])]
    distances = [math.hypot(*v) for v in delta]
    peak = max(range(release, stop), key=distances.__getitem__)
    along = (sum(distances[release:peak]) + .5 * distances[peak]) / sum(distances[release:stop])
    worst = max((angle_deg(delta[i - 1], delta[i]), i) for a, b in (
        (margin, release), (release, contact), (contact + pause, stop), (stop, end))
                for i in range(a + 1, b) if min(distances[i - 1], distances[i]) > 0)
    def top(points):
        return max(range(release, stop), key=lambda i: math.dist(points[i], points[i + 1]))
    arm = top([f["r"]["wrist"] for f in frames])
    legs = top([f["marks"]["pelvis"] for f in frames])
    lag = (legs - arm) / fps
    print(f"UPPER-12: peak speeds of right wrist at frame {arm}, pelvis at {legs} ({1000*lag:.1f} ms later).")
    if not .04 <= lag <= .08:
        raise ValueError("POSE-5: thrust load does not follow the right arm after 40–80 ms")
    if trace:
        draw_thrust(trace, tip, target, normal, peak, stop)
    travel = sum(distances[release:contact])
    after = sum(distances[contact + pause:stop])
    # Check actual angular sweep independently from chord and arc length.
    follow = 2 * angle_deg(mul(normal, -1), sub(tip[stop], target))
    print(f"UPPER-13: wind {wind / fps:.3f} s, swing {swing / fps:.3f} s, freeze {pause / fps:.3f} s, "
          f"return {(end - stop) / fps:.3f} s. Contact error {miss * 1000:.5f} mm.")
    print(f"UPPER-12: tip {travel * 1000:.2f} mm to contact + {after * 1000:.2f} mm, "
          f"peak {along:.2%}, follow-through {follow:.4f} degrees, "
          f"largest neighbour angle {worst[0]:.4f} at frame {worst[1]}.")
    if not .6 <= along <= .7 or not 30 <= follow <= 60 or worst[0] > 30:
        raise ValueError("UPPER-12: tip arc, spacing or follow-through outside the book")
    box_turns(motion, 1)
    check_digit_mesh(motion)


def palm_error(frame, side):
    from measure import angle_deg, cross
    hand, marks = frame[side], frame["marks"]
    fingers = sub(hand["middle"][0], hand["wrist"])
    thumb = sub(hand["index"][0], hand["little"][0])
    palm = cross(thumb, fingers) if side == "r" else cross(fingers, thumb)
    gap = math.dist(marks[f"palm_{side}"], marks[f"target_{side}"])
    return gap, angle_deg(palm, marks[f"inward_{side}"])


def shove_report(motion, clip, path):
    fps, frames = motion["fps"], motion["frames"]
    rate, extra = divmod(len(frames) - 1, clip["count"] - 1)
    if (clip["loops"] or extra or not rate or fps < 60 - 1e-4
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)):
        raise ValueError("WORK-5: expected every frame from first reach through return")
    if clip["held"] or motion["holds"] or any(f.get("things") for f in frames):
        raise ValueError("HAND-8: unexpected object grip during shove")
    if [e["name"] for e in clip["events"]] != ["contact", "release"]:
        raise ValueError("USE-4: missing contact or release")
    start, end = (round(e["time"] * fps) for e in clip["events"])
    if (not 0 < start <= end < len(frames) - 1 or start % rate or end % rate
            or end - start > round(.1 * fps)):
        raise ValueError("USE-4: invalid contact interval")
    fixed = frames[0]["marks"]
    gap = turn = extension = worst = 0
    shortest, longest = 1, 0
    for i, frame in enumerate(frames):
        for side in "lr":
            for key in ("inward", "target"):
                name = f"{key}_{side}"
                if frame["marks"][name] != fixed[name]:
                    raise ValueError("USE-2: moving chest site")
            h = frame[side]
            worst = max(worst, wrist_strain(frame, side))
            if start <= i <= end:
                miss, angle = palm_error(frame, side)
                gap = max(gap, miss)
                turn = max(turn, angle)
                span = math.dist(h["shoulder"], h["elbow"]) + math.dist(h["elbow"], h["wrist"])
                share = math.dist(h["shoulder"], h["wrist"]) / span
                shortest, longest = min(shortest, share), max(longest, share)
                extension = max(extension, -wrist_rotation(frame, side)[0])
    print(f"USE-7: {end-start+1} poses with both palms, {1000*gap:.5f} mm, {turn:.5f} degrees. "
          f"Extension {extension:.2f} degrees. USE-3: peak strain {worst:.5f}.")
    print(f"USE-5: contact reach {shortest:.2%} to {longest:.2%}. Scene points only.")
    if gap > .002 or turn > 2 or worst > 1 or extension > 70 or shortest < .8 or longest > .90:
        raise ValueError("USE-7: lost palm contact or arm outside the working range")
    for side in "lr":
        for i, (a, b) in enumerate(((0, start), (end, len(frames) - 1))):
            speed = carry_speed(frames, fps, rate, a // rate, b // rate, i, side, reach=True)
            print(f"UPPER-8: {side} trip {i+1}, {(b-a)/fps:.3f} s, peaks {speed}.")
    body = action_balance(motion, path)
    forward = body["axes"]["forward"]
    ahead = min(dot(f["pelvis"], forward) - min(dot(f[f"ankle_{s}"], forward) for s in "lr")
                for f in body["frames"][start:end+1])
    print(f"USE-7: pelvis {1000*ahead:.2f} mm ahead of rear ankle or more.")
    if ahead <= 0:
        raise ValueError("USE-7: pelvis behind the rear ankle during contact")
    check_digit_mesh(motion)


def bound_report(motion, clip, path):
    # HAND-8: the left hand follows loin. The right follows the left
    # palm, seated on the measured skin at a fixed USE-3 pivot.
    from measure import angle_deg, mul
    frames = motion["frames"]
    if clip["name"] == "bound_tug":
        if clip["loops"] or not math.isclose((clip["count"] - 1) * clip["step"],
                                              (len(frames) - 1) / motion["fps"], rel_tol=1e-6):
            raise ValueError("WORK-5: expected one restrained pull, including both endpoints")
    elif not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                                len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete restrained cycles")
    if clip["held"] or motion["holds"] or any(f.get("things") for f in frames):
        raise ValueError("HAND-8: unexpected rigid object attached to the wrists")
    initial = frames[0]["marks"]
    offset = dot(sub(initial["target_r"], initial["back_r"]), initial["inward_r"])
    pivot = angle_deg(initial["normal_r"], initial["inward_r"])
    worst = gap = turn = skin = depth = 0
    for frame in frames:
        marks = frame["marks"]
        if marks["palm_l"] != marks["target_r"]:
            raise ValueError("HAND-8: right hand disconnected from the left palm")
        goal = sub(marks["target_r"], mul(marks["inward_r"], offset))
        gap = max(gap, math.dist(marks["back_l"], marks["target_l"]),
                  math.dist(marks["back_r"], goal))
        turn = max(turn, angle_deg(marks["normal_l"], marks["inward_l"]),
                   angle_deg(marks["normal_r"], initial["normal_r"]))
        for side in "lr":
            worst = max(worst, wrist_strain(frame, side))
            hand = frame[side]
            fingers = sub(hand["middle"][0], hand["wrist"])
            start = frames[0][side]
            turn = max(turn, angle_deg(fingers, sub(start["middle"][0], start["wrist"])))
        pair = frame["back_skin"]
        skin = max(skin, abs(pair["gap"]))
        depth = max(depth, pair["depth"])
    print(f"HAND-5: right mark {offset*1000:.5f} mm along normal, skin gap {skin*1000:.5f} mm, "
          f"maximum inter-hand penetration {depth*1000:.5f} mm.")
    print(f"HAND-8: seated drift {gap*1000:.5f} mm, turn {turn:.5f} degrees. "
          f"USE-3: pivot {pivot:.3f} degrees, peak strain {worst:.5f}.")
    if offset < 0 or pivot > 30 or max(gap, skin, depth) > .002 or turn > 2 or worst > 1:
        raise ValueError("HAND-8: restraint shifted, missed contact or strained the wrist")
    if path:
        action_balance(motion, path, standing=clip["loops"])
    check_digit_mesh(motion)


def akimbo_report(motion, clip):
    fps, frames = motion["fps"], motion["frames"]
    rate, extra = divmod(len(frames), 3 * (clip["count"] - 1))
    if (not clip["loops"] or extra or not rate or fps < 60 - 1e-4
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)
            or not math.isclose(len(frames) / fps, 3 * 60, rel_tol=1e-6)):
        raise ValueError("WORK-5: expected three full standing cycles of the hands-on-hips pose")
    if clip["held"] or motion["holds"] or any(f.get("things") for f in frames):
        raise ValueError("HAND-8: unexpected object grip in akimbo")
    gap = turn = worst = 0
    for frame in frames:
        for side in "lr":
            miss, angle = palm_error(frame, side)
            gap = max(gap, miss)
            turn = max(turn, angle)
            worst = max(worst, wrist_strain(frame, side))
    print(f"HAND-8: two palms to rig hip sites {1000*gap:.5f} mm, {turn:.5f} degrees. "
          f"USE-3: peak strain {worst:.5f}.")
    if gap > .002 or turn > 2 or worst > 1:
        raise ValueError("HAND-8: palm off the hip site or wrist beyond its limits")
    for part in ("l", "r", "head"):
        track = [f[part]["wrist"] if part != "head" else f["look"]["eye"] for f in frames]
        peak = still = dead = 0
        for a, b in zip(track, track[1:]):
            peak = max(peak, math.dist(a, b) * fps)
            still = still + 1 if a == b else 0
            dead = max(still, dead)
        print(f"UPPER-7: {part} peak {peak:.5f} m/s, longest still span {dead/fps:.4f} s.")
        if peak > .1 or dead / fps > .5:
            raise ValueError("UPPER-7: excessive speed or stillness")
    check_digit_mesh(motion)


def forearm_report(motion, clip):
    # GATE-37 checks the axis of a capsule. For a stationary hold,
    # also measure rotation about the axis using the HAND-1 knuckles.
    from measure import angle_deg, cross, unit
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three full captive hold cycles")
    pairs = (("l", "captor_0"), ("r", "captor_1"))
    if (clip["held"] or [(h["hand"], h["thing"]) for h in motion["holds"]] != list(pairs)
            or any(h["from"] != 0 or h["to"] != len(frames) - 1 or h["pivot"] or h["slides"]
                   for h in motion["holds"])):
        raise ValueError("HAND-8: expected two fixed scene holds for every frame")
    first = frames[0]
    if set(first["things"]) != {name for _, name in pairs}:
        raise ValueError("HAND-4: missing scene forearm")
    turn = worst = drift = 0
    for side, name in pairs:
        a, b, radius = first["things"][name]["capsule"]
        centre = [(u + v) / 2 for u, v in zip(a, b)]
        if (not 0 < radius or math.dist(first["marks"][name], centre) > .002
                or not math.isclose(math.dist(a, b), .4, rel_tol=1e-6)):
            raise ValueError("HAND-4: incorrect forearm mark or use.py bar_grip span")
        initial = None
        for frame in frames:
            if (frame["things"] != first["things"] or frame["marks"] != first["marks"]
                    or "trunk" not in frame):
                raise ValueError("HAND-8: moving scene or missing torso")
            hand = frame[side]
            fingers = unit(sub(hand["middle"][0], hand["wrist"]))
            palm = unit(cross(fingers, sub(hand["index"][0], hand["little"][0])))
            if initial is None:
                initial = (fingers, palm)
            turn = max(turn, angle_deg(initial[0], fingers), angle_deg(initial[1], palm))
            drift = max(drift, math.dist(first[side]["wrist"], hand["wrist"]))
            worst = max(worst, wrist_strain(frame, side))
        print(f"HAND-4: {side} forearm contact {2000*radius:.3f} mm across. "
              "Local span 400 mm from use.py bar_grip. No full arm mesh.")
    print(f"HAND-8: maximum wrist drift {1000*drift:.5f} mm, turn {turn:.5f} degrees. "
          f"USE-3: peak strain {worst:.5f}.")
    if drift > .002 or turn > 2 or worst > 1:
        raise ValueError("HAND-8: moving forearm grip or excessive wrist strain")
    check_digit_mesh(motion)


def shield_report(motion, clip):
    from measure import angle_deg, cross, mul
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete shield hold cycles")
    item, = clip["held"]
    grip, = motion["holds"]
    if (item["prop"] != "pistol" or grip["hand"] != "r" or grip["thing"] != "pistol_1"
            or grip["from"] != 0 or grip["to"] != len(frames) - 1):
        raise ValueError("HAND-8: expected the pistol grip throughout the hold")
    fixed = frames[0]["marks"]
    target = support = angle = facing = worst = 0
    beyond = []
    for frame in frames:
        marks = frame["marks"]
        if (set(frame["things"]) != {"pistol_0", "pistol_1", "pistol_2"}
                or any(marks[k] != fixed[k] for k in ("target", "inward", "support", "support_in"))):
            raise ValueError("USE-2: moving scene site or missing pistol geometry")
        target = max(target, math.dist(marks["muzzle"], marks["target"]))
        support = max(support, math.dist(marks["palm"], marks["support"]))
        barrel = frame["things"]["pistol_0"]["box"]
        delta = sub(marks["muzzle"], barrel[0])
        # grip.shape_of maps the long axis from the back (+Z) toward
        # the front (-Z). Keep a signed landmark-to-face displacement.
        forward = mul(barrel[3], -1)
        beyond.append(dot(delta, forward) - barrel[4][2])
        angle = max(angle, angle_deg(marks["axis"], marks["inward"]),
                    angle_deg(marks["axis"], forward))
        left = frame["l"]
        fingers = sub(left["middle"][0], left["wrist"])
        across = sub(left["index"][0], left["little"][0])
        facing = max(facing, angle_deg(cross(fingers, across), marks["support_in"]))
        worst = max(worst, wrist_strain(frame, "l"), wrist_strain(frame, "r"))
    print(f"HAND-8: muzzle landmark error {1000*target:.5f} mm, axis {angle:.5f} degrees. "
          f"Left palm gap {1000*support:.5f} mm, turn {facing:.5f} degrees.")
    print(f"USE-3: peak strain {worst:.5f}. Named muzzle is {1000*min(beyond):.4f} to "
          f"{1000*max(beyond):.4f} mm beyond the slide box. Scene points only.")
    if max(target, support) > .002 or max(angle, facing) > 2 or worst > 1:
        raise ValueError("HAND-8: lost stationary alignment, palm contact or wrist clearance")
    box_turns(motion, 1)
    check_digit_mesh(motion)


def radio_report(motion, clip):
    from measure import angle_deg
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete handset cycles")
    item, = clip["held"]
    grip, = motion["holds"]
    if (item["prop"] != "handset" or grip["hand"] != "r" or grip["thing"] != "handset_0"
            or grip["from"] != 0 or grip["to"] != len(frames) - 1):
        raise ValueError("HAND-8: expected a continuous right handset grip")
    chest = pocket = direction = worst = face = 0
    for frame in frames:
        marks = frame["marks"]
        if set(frame["things"]) != {"handset_0"}:
            raise ValueError("HAND-5: missing handset solid")
        box = frame["things"]["handset_0"]["box"]
        mic = marks["microphone"]
        delta = sub(mic, box[0])
        surface = max(abs(dot(axis, delta)) - half for axis, half in zip(box[1:4], box[4]))
        face = max(face, abs(surface))
        chest = max(chest, math.dist(mic, marks["target"]))
        pocket = max(pocket, math.dist(marks["palm"], marks["pocket"]))
        direction = max(direction, angle_deg(marks["axis"], sub(marks["mouth"], mic)))
        worst = max(worst, wrist_strain(frame, "l"), wrist_strain(frame, "r"))
    print(f"HAND-8: microphone to chest {1000*chest:.5f} mm, to handset surface {1000*face:.5f} mm. "
          f"Mouth direction {direction:.5f} degrees. Left palm to pocket {1000*pocket:.5f} mm.")
    print(f"USE-3: peak wrist strain {worst:.5f}.")
    if max(chest, face, pocket) > .002 or direction > 2 or worst > 1:
        raise ValueError("HAND-8: lost handset alignment, pocket contact or wrist clearance")
    box_turns(motion, 1)
    check_digit_mesh(motion)


def optical_report(motion, clip):
    from measure import angle_deg
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete binocular scans")
    prop, = clip["held"]
    holds = motion["holds"]
    if (prop["prop"] != "binoculars" or len(holds) != 2
            or {(h["hand"], h["thing"]) for h in holds} != {("r", "optics_1"), ("l", "optics_0")}
            or any(h["from"] != 0 or h["to"] != len(frames) - 1 for h in holds)):
        raise ValueError("HAND-8: missing barrel contacts")
    sites = frames[0]["marks"]
    period = len(frames) // 3
    miss = at_rest = over = 0
    for i, frame in enumerate(frames):
        marks = frame["marks"]
        if (set(frame["things"]) != {"optics_0", "optics_1", "optics_2"}
                or any(marks[k] != sites[k] for k in ("start", "end"))):
            raise ValueError("HAND-5: moving target or missing barrels or bridge")
        eye, rear = frame["look"]["eye"], marks["eyepiece"]
        axis = sub(marks["front"], rear)
        if math.dist(eye, marks["eye"]) > 1e-6 or not math.hypot(*axis) > 0:
            raise ValueError("Invalid optical axis or eye site")
        a = sub(sites["start"], eye)
        b = sub(sites["end"], eye)
        miss = max(miss, math.dist(eye, rear))
        # The sum of the two angular distances equals the sweep angle
        # exactly for a ray on the great-circle segment between targets.
        over = max(over, angle_deg(a, axis) + angle_deg(b, axis) - angle_deg(a, b))
        if i % period == 0:
            at_rest = max(at_rest, angle_deg(a, axis))
        if i % period == period // 2:
            at_rest = max(at_rest, angle_deg(b, axis))
    print(f"HAND-8: eyepiece miss {miss * 1000:.4f} mm. Optical axis misses an endpoint by "
          f"{at_rest:.4f} degrees, sweep excess {over:.4f} degrees. No animated eye joints.")
    if miss > .002 or at_rest > 2 or over > 2:
        raise ValueError("HAND-8: eyepiece or optical direction outside the targets")
    # UPPER-8. The longer of the two wrist travels sets the shared time.
    half = (clip["count"] - 1) // 2
    rate = round(motion["fps"] * clip["step"])
    # Remove the eye translation due to breathing before measuring the arc.
    distance = max(math.dist(sub(frames[0][h]["wrist"], frames[0]["marks"]["eye"]),
                             sub(frames[half * rate][h]["wrist"], frames[half * rate]["marks"]["eye"])) for h in "lr")
    width = 2 * frames[0]["things"]["optics_1"]["capsule"][2]
    count = math.ceil(1.75 * (-.306 + .297 * math.log10(distance * 1000) + .65 * width) / clip["step"])
    wait = (half - count) // 2
    for hand in "lr":
        tops = []
        for i in range(6):
            start = (i // 2) * (clip["count"] - 1) + (i % 2) * half + wait
            tops.append(carry_speed(frames, motion["fps"], rate, start, start + count, i, hand))
        print(f"UPPER-8: six scans of {hand} verified. First cycle " + " | ".join(tops[:2]))
    check_digit_mesh(motion)


def wrench_report(motion, clip):
    from measure import unit, cross, mul

    frames, fps = motion["frames"], motion["fps"]
    intervals = clip["count"] - 1
    rate, extra = divmod(len(frames), 3 * intervals)
    if not clip["loops"] or not rate or extra or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete cycles of the wrench")
    tool, = clip["held"]
    holds = motion["holds"]
    if (tool["prop"] != "wrench" or len(holds) != 2
            or {(h["hand"], h["thing"]) for h in holds} != {("r", "wrench_0"), ("l", "pipe_0")}
            or any(h["from"] != 0 or h["to"] != len(frames) - 1 for h in holds)):
        raise ValueError("HAND-8: missing wrench or stationary pipe contact")
    ref = frames[0]["marks"]
    pipe = frames[0]["things"]["pipe_0"]
    width = frames[0]["things"]["wrench_0"]["capsule"][2] * 2
    period = round(60 / (25 * clip["step"]))
    if intervals != 2 * period or [e["name"] for e in clip["events"]] != ["turn", "turn"]:
        raise ValueError("UPPER-6: expected two turns in two light effort breaths")
    # Infer stroke time from the played arc and actual tool handle.
    half = period * rate // 2
    knots = [f["r"]["wrist"] for f in frames[:half + 1:rate]]
    path = sum(math.dist(a, b) for a, b in zip(knots, knots[1:]))
    stroke = math.ceil(1.75 * (-.306 + .297 * math.log10(path * 1000) + .65 * width) / clip["step"])
    wait = (period - 2 * stroke) // 2
    if wait < 0 or stroke <= 0:
        raise ValueError("UPPER-8: strokes no longer fit the breath period")
    # USE-5 tests the place at which this turn starts.
    start = frames[0]["r"]
    shoulder, elbow, wrist = start["shoulder"], start["elbow"], start["wrist"]
    length = math.dist(shoulder, elbow) + math.dist(elbow, wrist)
    extent = math.dist(shoulder, wrist) / length
    forward = sub(start["middle"][0], wrist)
    reach = sub(wrist, shoulder)
    cosine = dot(unit((reach[0], 0, reach[2])), unit((forward[0], 0, forward[2])))
    bend = math.degrees(math.acos(max(-1, min(1, cosine))))
    if not .8 <= extent <= .9 or bend > 40:
        raise ValueError(f"USE-5: initial wrist at {extent:.1%} of arm length, fingers {bend:.1f} degrees across")
    print(f"USE-5: initial wrist at {extent:.3%} of arm length, fingers {bend:.2f} degrees across.")
    a, b = ref["low"], ref["high"]
    turn = math.acos(max(-1, min(1, dot(a, b))))
    side = unit(sub(b, mul(a, dot(a, b))))
    miss = deviation = worst = 0
    events = []
    for i, frame in enumerate(frames):
        marks = frame["marks"]
        if (set(frame["things"]) != {"wrench_0", "wrench_1", "pipe_0"}
                or frame["things"]["pipe_0"] != pipe or any(marks[k] != ref[k] for k in ("low", "high", "nut"))):
            raise ValueError("HAND-8: moving scene or incomplete guard solids")
        miss = max(miss, math.dist(marks["jaw"], ref["nut"]))
        phase = (i / rate) % period
        t = min(2, max(0, (phase - wait) / stroke))
        u = (t if t <= 1 else t - 1) ** .8
        jerk = 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
        share = jerk if t <= 1 else 1 - jerk
        if i % rate == 0 and i < intervals * rate and t <= 1 and share >= .5 and len(events) <= i // (period * rate):
            events.append(i / fps)
        angle = turn * share
        aim = tuple(-math.cos(angle) * x - math.sin(angle) * y for x, y in zip(a, side))
        deviation = max(deviation, math.degrees(math.acos(max(-1, min(1, dot(aim, unit(marks["jaw_out"])))))))
        for hand in ("l", "r"):
            worst = max(worst, wrist_strain(frame, hand))
    if len(events) != 2 or any(not math.isclose(t, e["time"], abs_tol=1e-6)
                               for t, e in zip(events, clip["events"])):
        raise ValueError("USE-2: turn events no longer mark the middle of each working stroke")
    print(f"USE-2/3: jaw miss {miss * 1000:.4f} mm, deviation {deviation:.4f} degrees, peak strain {worst:.4f}.")
    if miss > .002 or deviation > 2 or worst > 1:
        raise ValueError("USE-2/3: tool or wrist beyond the hold limits")
    tops = []
    for i in range(12):
        start = (i // 2) * period + wait + i % 2 * stroke
        tops.append(carry_speed(frames, fps, rate, start, start + stroke, i))
    print("UPPER-8: all twelve strokes across three cycles verified. First cycle " + " | ".join(tops[:4]))
    check_digit_mesh(motion)


def pour_report(motion, clip):
    frames = motion["frames"]
    if not clip["loops"] or not math.isclose(3 * (clip["count"] - 1) * clip["step"],
                                              len(frames) / motion["fps"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected three complete cycles of the pour")
    held, = clip["held"]
    holds = motion["holds"]
    if (held["prop"] != "can" or len(holds) != 2
            or {(h["hand"], h["thing"]) for h in holds} != {("r", "can_0"), ("l", "can_3")}
            or any(h["from"] != 0 or h["to"] != len(frames) - 1 for h in holds)):
        raise ValueError("HAND-4/6: expected both can holds for the whole pour")
    # The task supplies one site on the bowl and its outward normal.
    # Compare the played spout against the fixed site, never an inferred
    # target following the can.
    place = frames[0]["marks"]["target"]
    normal = frames[0]["marks"]["target_out"]
    if not math.isclose(math.hypot(*normal), 1, abs_tol=1e-6):
        raise ValueError("HAND-8: invalid bowl normal")
    miss = angle = 0
    for frame in frames:
        marks = frame["marks"]
        if set(frame["things"]) != {f"can_{i}" for i in range(5)}:
            raise ValueError("HAND-5: missing can solids")
        if marks["target"] != place or marks["target_out"] != normal:
            raise ValueError("HAND-8: the bowl site moved")
        out = marks["spout_out"]
        error = math.dist(marks["spout"], place)
        if not math.isclose(math.hypot(*out), 1, abs_tol=1e-6) or not error <= .002:
            raise ValueError("HAND-8: spout misses bowl site")
        miss = max(miss, error)
        angle = max(angle, math.degrees(math.acos(max(-1, min(1, -dot(normal, out))))))
    if angle > 2:
        raise ValueError("HAND-8: spout no longer follows the bowl direction")
    print(f"HAND-8: spout misses bowl.above by at most {miss * 1000:.5f} mm, {angle:.4f} degrees.")
    check_digit_mesh(motion)


def check_digit_mesh(motion):
    frames = motion["frames"]
    if "skin_crossings" not in motion:
        raise ValueError("RIG-8: use --hands --skin for digit clearance")
    mesh = motion["skin_crossings"]
    if (len(mesh["frames"]) != len(frames) or mesh["triangles"] <= 0
            or any(f["distinct_digits"] != 0 for f in mesh["frames"])):
        raise ValueError("RIG-8: missing hand faces or distinct digits crossing in playback")
    print(f"RIG-8: no distinct digit crossings in all {len(frames)} frames.")


def carry_report(motion, clip):
    # HAND-10 measures the actual pads. CHECK-7 separately verifies
    # closure, opposition, retained contact and rotation of the capsule.
    frames, fps = motion["frames"], motion["fps"]
    count = clip["count"] - 1
    rate, remainder = divmod(len(frames) - 1, count)
    if (clip["loops"] or not rate or remainder or fps < 60 - 1e-4
            or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)):
        raise ValueError("WORK-5: expected all samples of the non-looping carry")
    hold, = motion["holds"]
    prop, = clip["held"]
    expected = {"hand": "r", "thing": "food_0", "pivot": False, "slides": False,
                "from": 0, "to": len(frames) - 1}
    if prop["prop"] != "food" or hold != expected:
        raise ValueError("HAND-8: expected one right-hand food hold")
    gap = facing = offset = 0
    for frame in frames:
        pinch = frame["pinch"]
        radius = frame["things"]["food_0"]["capsule"][2]
        if (not math.isclose(pinch["width"], radius * 2, rel_tol=1e-6) or not radius > 0
                or not 0 <= pinch["index"] <= 45 or not 0 <= pinch["thumb"] <= 45
                or not 0 <= pinch["facing"] <= 50 or not abs(pinch["gap"] - radius * 2) <= .002):
            raise ValueError("HAND-10: invalid pad separation or pad opposition")
        gap = max(gap, abs(pinch["gap"] - radius * 2))
        facing = max(facing, pinch["facing"])
        offset = max(offset, pinch["thumb"], pinch["index"])
    print(f"HAND-10: pad gap error at most {gap * 1000:.3f} mm, facing at most {facing:.3f} degrees, "
          f"individual pad offset at most {offset:.3f} degrees.")
    check_digit_mesh(motion)
    margin = round(.5 / clip["step"])
    travel, extra = divmod(count - 2 * margin, 6)
    if extra or travel < 3 or [e["name"] for e in clip["events"]] != ["bite_1", "bite_2", "bite_3"]:
        raise ValueError("WORK-5: three out-and-return trips with half-second margins required")
    contacts = []
    tops = []
    for i in range(6):
        start = margin + i * travel
        end = start + travel
        if i % 2 == 0:
            event = clip["events"][i // 2]
            if not math.isclose(event["time"], end * clip["step"], abs_tol=1e-6):
                raise ValueError(f"WORK-5: wrong time for {event['name']}")
            marks = frames[end * rate]["marks"]
            miss = math.dist(marks["bite"], marks["mouth"])
            if not miss <= .002:
                raise ValueError(f"HAND-10: missed {event['name']} by {miss * 1000:.3f} mm")
            contacts.append(round(miss * 1000, 5))
        tops.append(carry_speed(frames, fps, rate, start, end, i))
    print(f"WORK-5: bite to mouth distances in mm {contacts}.")
    print("UPPER-8: " + " | ".join(tops))


def head_report(motion):
    # UPPER-4 and UPPER-5. This rig has no animated eyeballs. GATE-39
    # uses the head's real direction, even with the familiar pouch.
    if "view" in motion or any("camera" in f for f in motion["frames"]):
        raise ValueError("World reload unexpectedly contains a player camera")
    ahead = (0, 0, -1)
    directions = []
    for frame in motion["frames"]:
        look = frame["look"]
        ray = sub(look["at"], look["eye"])
        size = math.hypot(*ray)
        if not math.isfinite(size) or size <= 0:
            raise ValueError("UPPER-4: missing head direction")
        directions.append(tuple(v / size for v in ray))

    def angle(a, b):
        return math.degrees(math.acos(min(1, max(-1, dot(a, b)))))

    peak = max(angle(ahead, d) for d in directions)
    speed = max(angle(a, b) * motion["fps"] for a, b in zip(directions, directions[1:]))
    print(f"UPPER-4/5: head turned {peak:.3f} degrees from forward at most, "
          f"peak speed {speed:.3f} degrees/s. Eye site fixed on head.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path)
    parser.add_argument("hands", type=Path)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--body", type=Path, help="Matching CHECK-1 action dump for balance")
    parser.add_argument("--trace", type=Path, help="New SVG path for UPPER-12 tip positions")
    parser.add_argument("--components", type=Path, help="Eye depth export for the moving rifle bolt")
    parser.add_argument("--room", type=float, help="Eye-to-wall clearance in metres")
    parser.add_argument("--near", type=float, help="Engine near plane in metres")
    parser.add_argument("--pitch", type=float, nargs=2, help="Minimum and maximum camera pitch")
    args = parser.parse_args()
    clip = clip_info(args.clip)
    weapon = clip["name"] in ("downed_rifle", "rifle_ready", "rifle_aim", "pistol_ready", "pistol_aim", "down_pistol")
    action = clip["name"] in ("clear_jam_pistol", "clear_jam_rifle")
    carry = clip["name"] == "eat"
    pour = clip["name"] == "pour"
    wrench = clip["name"] == "wrench"
    optics = clip["name"] == "binoculars"
    thrust = clip["name"] in ("stab", "stab_low", "stab_behind", "stab_behind_low")
    radio = clip["name"] == "radio_talk"
    shield = clip["name"] == "shield_hold"
    akimbo = clip["name"] == "akimbo"
    shove = clip["name"] == "shove"
    forearm = clip["name"] == "shield_held"
    bound = clip["name"] in {"bound", "bound_tug"}
    world = clip["name"] == "disarmed" or bound or forearm or shove or akimbo or shield or radio or thrust or optics or wrench or pour or carry or action or weapon or clip["name"] in ("rifle_reload", "reload_pistol")
    if args.body and not (thrust or shove or bound):
        parser.error("--body requires a thrust, restrained or shove clip")
    if shove and not args.body:
        parser.error("USE-7: supply --body to check the planted shove")
    if args.trace and not thrust:
        parser.error("--trace requires a thrust clip")
    if args.components and clip["name"] != "clear_jam_rifle":
        parser.error("Only clear_jam_rifle has moving components")
    if not world:
        if args.pitch is None or args.near is None or args.room is None:
            parser.error("The player camera requires --pitch, --near and --room")
        if not all(map(math.isfinite, [args.room, args.near, *args.pitch])) or min(args.room, args.near) <= 0:
            parser.error("Expected finite angles and positive distances")
    elif any(value is not None for value in (args.pitch, args.near, args.room)):
        parser.error("The world reload has no player camera")
    motion = json.loads(args.hands.read_bytes())
    with tempfile.TemporaryDirectory() as folder:
        code = unpack(args.book, Path(folder))
        sys.path.insert(0, str(code))
        import view
        if thrust:
            thrust_report(motion, clip, args.trace)
            if args.body:
                action_balance(motion, args.body)
        elif shove:
            shove_report(motion, clip, args.body)
        elif bound:
            bound_report(motion, clip, args.body)
        elif akimbo:
            akimbo_report(motion, clip)
        elif forearm:
            forearm_report(motion, clip)
        elif shield:
            shield_report(motion, clip)
        elif radio:
            radio_report(motion, clip)
        elif optics:
            optical_report(motion, clip)
        elif wrench:
            wrench_report(motion, clip)
        elif pour:
            pour_report(motion, clip)
        elif carry:
            carry_report(motion, clip)
        elif action:
            components = json.loads(args.components.read_bytes())["components"] if args.components else None
            press_report(motion, clip, components)
            box_turns(motion, 1)
        elif clip["name"] == "disarmed":
            disarm_report(motion, clip)
        elif weapon:
            weapon_report(motion, clip)
            if clip["name"] == "downed_rifle":
                check_digit_mesh(motion)
                offsets = [math.dist(f["marks"]["stock_toe"], f["marks"]["shoulder_r"])
                           for f in motion["frames"]]
                if any(not math.isfinite(d) or d > .002 for d in offsets):
                    raise ValueError("HAND-8: stock toe left its shoulder contact")
                print(f"HAND-8: maximum stock toe to right shoulder {max(offsets) * 1000:.5f} mm.")
            box_turns(motion, 1 if clip["name"].startswith("pistol_") or clip["name"] == "down_pistol" else 2)
        else:
            slot_report(motion, clip)
            if clip["name"] == "reload_pistol":
                pistol_transfer(motion, clip)
                box_turns(motion, 3)
                check_digit_mesh(motion)
            else:
                box_turns(motion)
        if world:
            head_report(motion)
        else:
            camera_report(motion, view, args)
        reach_report(motion["frames"])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        sys.exit(f"Action measurements incomplete: {exc}")
