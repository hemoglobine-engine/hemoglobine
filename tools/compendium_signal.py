"""Check the stationary signals on the final FK hands and feet. Keep the raw gate results."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import clip_info, coverage, chord_report, skin_report, unpack
from compendium_view import action_balance, check_digit_mesh, wrist_strain


def posture(clip, motion, body):
    from measure import unit, dot, cross, sub, mul, angle_deg
    name = clip["name"]
    if name not in ("hands_up", "stop_signal", "guard_fists"):
        raise ValueError(f"Unknown signal {name}")
    if not clip["loops"] or clip["held"] or motion["holds"]:
        raise ValueError("Expected the full empty-handed hold")
    sides = "l" if name == "stop_signal" else "lr"
    worst = strain = miss = reach = lifted = 0
    origin = body["frames"][0]
    rest = body["rest"]
    for i, frame in enumerate(motion["frames"]):
        for side in sides:
            h = frame[side]
            arm = math.dist(h["shoulder"], h["elbow"])
            fore = math.dist(h["elbow"], h["wrist"])
            d = sub(h["wrist"], h["shoulder"])
            reach = max(reach, math.hypot(*d) / (arm + fore))
            strain = max(strain, wrist_strain(frame, side))
            # UPPER-6. The target is measured before the arm solve,
            # which can lift either clavicle. Reconstruct that original
            # shoulder frame and carry only the pelvis translation.
            shoulder = [c + (s - b) + (p - q) for c, s, b, p, q in
                        zip(origin["chest"], rest[f"shoulder_{side}"], rest["chest"],
                            body["frames"][i]["pelvis"], origin["pelvis"])]
            lifted = max(lifted, math.dist(shoulder, h["shoulder"]))
            target = sub(h["wrist"], shoulder)
            miss = max(miss, abs(math.hypot(target[0], target[2]) - arm))
            if name != "guard_fists":
                miss = max(miss, abs(target[1] - fore))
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
    print(f"UPPER-6: shoulder motion relative to unraised stance {1000*lifted:.5f} mm.")
    print(f"{name} UPPER-1: signal reach {100*reach:.3f}%, wrist error {1000*miss:.5f} mm. "
          f"USE-3: peak strain {strain:.5f}. HAND-1: wrist direction error {worst:.4f} degrees.")
    if reach > .98 or miss > .001 or strain > 1 or worst > 2:
        raise ValueError("Signal outside UPPER-1, USE-3 or HAND-8 bounds")


def point(clip, motion):
    from measure import angle_deg, sub
    from compendium_view import carry_speed, reach_report
    if clip["loops"] or clip["held"] or motion["holds"]:
        raise ValueError("Expected one free gesture without holds")
    frames, fps = motion["frames"], motion["fps"]
    rate, remainder = divmod(len(frames) - 1, clip["count"] - 1)
    if not rate or remainder or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6):
        raise ValueError("WORK-5: incomplete gesture playback")
    reach_report(frames)
    events = {e["name"]: e["time"] for e in clip["events"]}
    pistol = clip["name"] == "finger_pistol"
    if pistol:
        start = events["bang"] - .75
        end = events["bang"] + .38 + .75
    else:
        start, end = events["point"], events["drop"]
    for i, t in enumerate((start - 1.10, end)):
        a, b = (round(u / clip["step"]) for u in (t, t + 1.10))
        result = carry_speed(frames, fps, rate, a, b, i, reach=True)
        print(f"UPPER-8: trip {i+1} wrist speed peaks {result}.")
    hands = [f["r"] for f in frames[math.ceil(fps*start):math.floor(fps*end)+1]]
    error = max(angle_deg(sub(h["index"][3], h["index"][0]), (0, 0, -1)) for h in hands)
    peak = max(wrist_strain(frame, "r") for frame in frames)
    print(f"POSE-2: index off forward by at most {error:.4f} degrees. USE-3: peak strain {peak:.5f}.")
    if error > 2 or peak > 1:
        raise ValueError("Missing straight forward index or excess wrist strain")
    if pistol:
        def thumb(t):
            hand = frames[round(t*fps)]["r"]
            return sub(hand["thumb"][3], hand["thumb"][0])
        a, b = thumb(events["bang"]), thumb(events["bang"] + .38)
        print(f"HAND-11: raised thumb returns {(a[1]-b[1])*1000:.3f} mm after bang.")
        if a[1] <= 0 or a[1] <= b[1]:
            raise ValueError("Missing thumb gesture")


def gaze(clip, motion):
    from compendium_view import head_report
    from measure import angle_deg, sub, rotate
    if not clip["loops"] or clip["held"] or motion["holds"]:
        raise ValueError("Expected a planted search cycle")
    head_report(motion)
    worst = peak = 0
    for i, frame in enumerate(motion["frames"]):
        ray = sub(frame["look"]["at"], frame["look"]["eye"])
        t = (i / motion["fps"]) % 7.5
        part = int(t / 1.875)
        gap = t - part * 1.875
        if gap >= 1.875 / 3:
            turn = math.radians((38, 0, -38, 0)[part])
            worst = max(worst, angle_deg(ray, rotate((0, 0, -1), (0, 1, 0), turn)))
        if i:
            peak = max(peak, angle_deg(previous, ray) * motion["fps"])
        previous = ray
    print(f"UPPER-4: settled head error {worst:.4f} degrees. Eye lock and eyelids unavailable on this skeleton.")
    if worst > 2 or peak > 3*38:
        raise ValueError("UPPER-4/5: wrong scan angle or speed")


def blade(clip, motion):
    from compendium_view import reach_report
    from measure import sub
    held = clip["held"]
    if not clip["loops"] or len(held) != 1 or held[0]["prop"] != "knife":
        raise ValueError("Expected a continuous right knife guard")
    frames = motion["frames"]
    hold = motion["holds"]
    if len(hold) != 1 or hold[0]["hand"] != "r" or (hold[0]["from"], hold[0]["to"]) != (0, len(frames) - 1):
        raise ValueError("HAND-8: missing a played knife hold")
    reach_report(frames)
    worst = 0
    forward = math.inf
    for i, frame in enumerate(frames):
        marks = frame["marks"]
        direction = sub(marks["tip"], marks["center"])
        if direction[2] >= 0 or direction[1] < 0:
            raise ValueError(f"Blade turns behind the guard at {i}")
        forward = min(forward, -direction[2])
        if frame["l"]["wrist"][2] >= frame["l"]["shoulder"][2]:
            raise ValueError(f"POSE-9: guard arm behind body at {i}")
        worst = max(worst, *(wrist_strain(frame, side) for side in "lr"))
    print(f"USE-3: peak wrist strain {worst:.4f}. Blade tip ahead of handle by at least {forward*1000:.3f} mm.")
    if worst > 1 or motion["mesh_overlaps"]["prop"]["failed"]:
        raise ValueError("USE-3 or HAND-5: knife guard")


def sites(clip, motion):
    from compendium_view import head_report, carry_speed, reach_report
    from measure import sub, dot, angle_deg, unit
    name = clip["name"]
    sides = {"adjust_belt": "lr", "adjust_strap": "r", "shout": "l", "scratch_neck": "r"}[name]
    scratch = name == "scratch_neck"
    if clip["loops"] or clip["held"] or motion["holds"] or motion["site_action"] != name:
        raise ValueError("Expected continuous point contact on the named body")
    events = {event["name"]: event["time"] for event in clip["events"]}
    frames, fps = motion["frames"], motion["fps"]
    rate, rem = divmod(len(frames) - 1, clip["count"] - 1)
    if rem or not rate or not math.isclose(rate / fps, clip["step"], rel_tol=1.e-6):
        raise ValueError("WORK-5: incomplete site playback")
    head_report(motion)
    reach_report(frames)
    if scratch:
        start, end = events["scratch"] - .1, events["scratch_end"] + .1
    else:
        start, end = (events["shout"], events["shout_end"]) if name == "shout" else (events["grip"], events["release"])
    first, last = (round(t/clip["step"])*rate for t in (start, end))
    for side in sides:
        errors, heights, turns = [], [], []
        for i in range(first, last+1):
            frame = frames[i]
            mark = frame["marks"]
            hand = frame[side]
            target = mark[f"target_{side}"]
            if frame["things"] or len(frame["trunk"]) != 3:
                raise ValueError("GATE-42: expected trunk and no external solids")
            at = hand["middle"][3] if scratch else mark[f"palm_{side}"]
            errors.append(math.dist(at, target))
            heights.append(dot(sub(hand["wrist"], target), unit(mark[f"up_{side}"])))
            palm = sub(hand["middle"][0], hand["wrist"])
            turns.append(unit(palm))
        peak = max(wrist_strain(frame, side) for frame in frames)
        print(f"HAND-8: {side} site over {len(errors)} contact frames, "
              f"maximum drift {1000*max(errors):.5f} mm, peak strain {peak:.5f}.")
        if max(errors) > .002 or peak > 1:
            raise ValueError("HAND-8 or USE-3: palm left site or wrist strain")
        if scratch:
            travel = []
            for frame in frames[first:last+1]:
                marks = frame["marks"]
                up = unit(marks["up_r"])
                delta = sub(frame["r"]["middle"][3], marks["neck"])
                travel.append(dot(delta, up))
                if math.dist(delta, [x*travel[-1] for x in up]) > .002:
                    raise ValueError("HAND-8: scratch left the measured neck line")
            passes = sum(a*b < 0 for a, b in zip(travel, travel[1:]))
            print(f"HAND-2: {passes} passes, {1000*(max(travel)-min(travel)):.4f} mm along the neck.")
            if not passes:
                raise ValueError("No middle tip movement over neck")
        elif name != "shout":
            mid = round(events["pull"] * fps) - first
            rise = heights[mid] - heights[0]
            turn = angle_deg(turns[0], turns[mid])
            print(f"USE-4: {side} wrist travel along site up {1000*rise:.4f} mm, turn {turn:.3f} degrees.")
            if not (0 < mid < last-first and (rise > 0 if name == "adjust_belt" else rise < 0)):
                raise ValueError("Missing adjustment after palm contact")
        for i, t in enumerate((start - 1.10, end)):
            a, b = (round(u/clip["step"]) for u in (t, t + 1.10))
            result = carry_speed(frames, fps, rate, a, b, i, hand=side, reach=True)
            print(f"UPPER-8: {side} trip {i+1}, speed peaks {result}")


def speech(clip, motion):
    from measure import unit, cross, sub
    from compendium_view import carry_speed, reach_report
    frames, fps = motion["frames"], motion["fps"]
    spans, rem = divmod(len(frames), 3)
    rate, knots = divmod(spans, clip["count"] - 1)
    if (not clip["loops"] or rem or knots or not rate or clip["held"] or motion["holds"]
            or not math.isclose(rate / fps, clip["step"], rel_tol=1.e-6)):
        raise ValueError("WORK-5: incomplete empty-handed speech cycle")
    reach_report(frames)
    beat = 60 / 16
    if len(clip["events"]) != math.ceil(20 / beat):
        raise ValueError("Incomplete speaking cycle")
    worst = 0
    least = math.inf
    for i, frame in enumerate(frames):
        for side in "lr":
            h = frame[side]
            forward = unit(sub(h["middle"][0], h["wrist"]))
            across = unit(sub(h["index"][0], h["little"][0]))
            normal = unit(cross(across, forward) if side == "r" else cross(forward, across))
            least = min(least, normal[1])
            worst = max(worst, wrist_strain(frame, side))
            if forward[2] >= 0 or h["wrist"][2] >= h["shoulder"][2]:
                raise ValueError(f"POSE-2: missing forward offer at frame {i}")
    print(f"HAND-1: minimum upward palm component {least:.4f}. USE-3: peak strain {worst:.5f}.")
    if least <= 0 or worst > 1:
        raise ValueError("HAND-1 or USE-3: palm pointing down or excess wrist strain")
    for repeat in range(3):
        for i, event in enumerate(clip["events"]):
            side = "rl"[i % 2]
            other = "lr"[i % 2]
            peak = round(event["time"] / clip["step"])
            start = math.ceil((i + .41) * beat / clip["step"])
            duration = math.ceil(.63 / clip["step"])
            if event["name"] != f"stress_{1+i%2}" or peak != start + duration:
                raise ValueError("POSE-1: missing stress on exhale")
            a = repeat * spans // rate + peak
            b = a + round(.75 / clip["step"])
            sample = frames[a*rate]
            height = sample[side]["wrist"][1] - sample[other]["wrist"][1]
            if height <= 0:
                raise ValueError("POSE-2: wrong hand raised on stress")
            bottom = frames[(a-duration)*rate][side]
            reach = math.dist(bottom["middle"][3], bottom["wrist"])
            if math.dist(sample[side]["middle"][3], sample[side]["wrist"]) <= reach:
                raise ValueError("HAND-11: offered hand failed to open")
            for j, edge in enumerate((a - duration, b)):
                speed = carry_speed(frames, fps, rate, edge, edge + duration, j, hand=side, reach=True)
                if not repeat:
                    print(f"UPPER-8: accent {i+1} hand {side}, trip {j+1} speed peaks {speed}, lift {height*1000:.3f} mm.")


def cuff(clip, motion):
    from compendium_view import head_report, reach_report
    from measure import dot, sub, unit
    frames, fps = motion["frames"], motion["fps"]
    if (not clip["loops"] or clip["held"] or motion["holds"]
            or motion["site_action"] != clip["name"] or len(clip["events"]) != 6):
        raise ValueError("Expected three cuff checks with two tugs each")
    if not math.isclose(len(frames) / fps, 3 * 22.5, rel_tol=1e-6):
        raise ValueError("WORK-5: incomplete cuff playback")
    head_report(motion)
    reach_report(frames)
    depths, errors, drifts, travels = [], [], [], []
    worst = 0
    for i, frame in enumerate(frames):
        marks = frame["marks"]
        if frame["things"] or len(frame["trunk"]) != 3:
            raise ValueError("GATE-42: expected trunk and no external solids")
        worst = max(worst, *(wrist_strain(frame, side) for side in "lr"))
        depths.append(frame["wrist_depth"])
        delta = sub(marks["index_pad"], marks["wrist_site"])
        travels.append(dot(delta, unit(marks["toward_elbow"])))
        phase = i % round(fps * 7.5)
        if round(.65 * fps) <= phase <= round(2.35 * fps):
            errors.append(math.dist(marks["index_pad"], marks["target_r"]))
            drifts.append(math.dist(marks["target_r"], marks["wrist_site"]))
    print(f"USE-10: wrist contact {len(errors)} samples, maximum index pad drift {1000*max(errors):.4f} mm."
          f" HAND-5: maximum depth {1000*max(depths):.4f} mm. USE-3: peak strain {worst:.5f}.")
    print(f"HAND-2: surface offset from wrist site including pull, {1000*max(drifts):.4f} mm. No garment.")
    if not all(math.isfinite(x) and abs(x) <= .002 for x in errors + depths) or worst > 1:
        raise ValueError("USE-10, USE-3 or HAND-5: failed wrist contact")
    pulls = []
    for loop in range(3):
        for j, event in enumerate(clip["events"]):
            expected = 7.5 * (j // 2) + .65 + .1 + .85 * (j % 2) + .75 / 2
            if not math.isclose(event["time"], expected, abs_tol=1.e-5) or event["name"] != f"tug_{j%2+1}":
                raise ValueError("POSE-1: incorrect cuff event")
            a, b, c = (round((loop*22.5 + event["time"] + dt) * fps) for dt in (-.375, 0, .375))
            if travels[b] <= max(travels[a], travels[c]) or abs(travels[a] - travels[c]) > .002:
                raise ValueError(f"USE-4: missed pull at frame {b}")
            pulls.append(travels[b] - travels[a])
    print(f"USE-4: {len(pulls)} tugs toward elbow, minimum travel {1000*min(pulls):.4f} mm.")


def smoking(clip, motion):
    from compendium_view import head_report, reach_report, carry_speed
    frames, fps = motion["frames"], motion["fps"]
    rate, rem = divmod(len(frames)-1, clip["count"]-1)
    if (clip["loops"] or rem or not rate or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)
            or len(clip["held"]) != 1 or clip["held"][0]["prop"] != "cigarette"):
        raise ValueError("WORK-5: expected one complete cigarette carry")
    holds = motion["holds"]
    if (len(holds) != 1 or holds[0]["hand"] != "r" or holds[0]["thing"] != "cigarette_0"
            or (holds[0]["from"], holds[0]["to"]) != (0, len(frames)-1)):
        raise ValueError("HAND-8: missing a played cigarette hold")
    head_report(motion)
    reach_report(frames)
    events = {event["name"]: event["time"] for event in clip["events"]}
    start, end = events["inhale"], events["exhale"]
    if not math.isclose(end - start, .41 * 60 / 16, abs_tol=1.e-5):
        raise ValueError("UPPER-6: wrong resting inhale duration")
    worst = max(wrist_strain(frame, "r") for frame in frames)
    gaps = [max(math.dist(f["marks"][f"finger_{k}"], f["marks"][f"contact_{k}"]) for f in frames) for k in range(2)]
    gap = max(math.dist(f["marks"]["mouth_end"], f["marks"]["mouth"]) for f in frames[round(start*fps):math.floor(end*fps)+1])
    print(f"USE-3: peak wrist strain {worst:.5f}. HAND-6: index/middle side errors {1000*gaps[0]:.4f}/{1000*gaps[1]:.4f} mm. "
          f"HAND-8: cigarette to mouth error {1000*gap:.4f} mm over inhale.")
    if worst > 1 or max(*gaps, gap) > .002 or motion["mesh_overlaps"]["prop"]["failed"]:
        raise ValueError("USE-3, HAND-5/6 or HAND-8: cigarette contact")
    wait = round(.5 / clip["step"])
    trip = round(start / clip["step"]) - wait
    for j, a in enumerate((wait, clip["count"]-1-wait-trip)):
        points = [f["r"]["wrist"] for f in frames[a*rate:(a+trip)*rate+1]]
        speeds = [math.dist(p, q)*fps for p, q in zip(points, points[1:])]
        length = sum(speeds)/fps
        if length < .6:
            print("UPPER-8:", carry_speed(frames, fps, rate, a, a+trip, j))
            continue
        knots = points[::rate]
        source = [math.dist(p, q)*fps/rate for p, q in zip(knots, knots[1:])]
        peaks = sum(a < b >= c for a, b, c in zip(source, source[1:], source[2:]))
        peak = max(speeds)
        t = (speeds.index(peak) + .5)/len(speeds)
        dt = trip*clip["step"]
        print(f"HAND-9: trip {j+1}, {length:.4f} m in {dt:.3f} s, {peaks} peaks, highest {peak:.4f} m/s at {t:.1%}.")
        if (not 1 <= peaks <= 2 or not .21 <= t <= .46
                or length <= 1.07 and not (1.32 <= dt <= 1.68 and .90 <= peak <= 1.47)):
            raise ValueError("HAND-9: carry timing or speed")


def drinking(clip, motion, paths):
    import measure
    from compendium_recovery import balance
    from compendium_view import head_report, reach_report
    body = json.loads(paths.body.read_bytes())
    rows = json.loads(paths.clip.with_suffix(".support.json").read_bytes())
    frames, fps = motion["frames"], motion["fps"]
    rate, remainder = divmod(len(frames) - 1, clip["count"] - 1)
    if (not rate or remainder or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6)
            or clip["loops"] or clip["held"] or motion["holds"] or motion["site_action"] != "drink"
            or body["kind"] != "action" or body["loop"] or body["axes"] != motion["axes"]
            or body["fps"] != fps or len(body["frames"]) != len(frames)):
        raise ValueError("WORK-5: expected a complete kneeling drink")
    # UPPER-16. Unlike a standing signal this is a knee, toe and
    # open-hand support polygon, checked on every interpolated pose.
    balance(measure, "drink", rows, body["frames"])
    head_report(motion)
    reach_report(frames)
    required = {f"{part}_{side}" for part in ("hand", "calf_corrective", "ball") for side in "lr"}
    reach = strain = clearance = 0.
    heights = []
    for i, (frame, fk, row) in enumerate(zip(frames, body["frames"], rows)):
        if not required <= set(row["bones"]):
            raise ValueError(f"UPPER-16: missing support at frame {i}")
        if frame["things"] or len(frame["trunk"]) != 3:
            raise ValueError(f"GATE-42: expected trunk and no external solids at frame {i}")
        marks = frame["marks"]
        heights.append(marks["mouth"][1])
        for side in "lr":
            if any(math.dist(fk[f"{part}_{side}"], frame[side][part]) > .001
                   for part in ("shoulder", "elbow", "wrist")):
                raise ValueError(f"UPPER-1: different hand and body samples at frame {i}")
            strain = max(strain, wrist_strain(frame, side))
            point = marks["palm_" + side]
            target = marks["target_" + side]
            if target != frames[0]["marks"]["target_" + side]:
                raise ValueError("HAND-8: moving ground mark")
            reach = max(reach, math.dist(point, target))
            clearance = max(clearance, abs(point[1] - target[1]))
    if strain > 1 or reach > .002 or min(heights) < 0:
        raise ValueError("USE-3 or HAND-2: failed drink support or lip below floor")
    if [e["name"] for e in clip["events"]] != ["drink", "breath", "drink_again"]:
        raise ValueError("POSE-1: missing drink or breath")
    first, breath, second = (e["time"] for e in clip["events"])
    if not all(math.isclose(x, y, abs_tol=1e-5) for x, y in
               ((first, .3 + .76), (breath - first, .75 + .84), (second - breath, .41 * 60 / 16 + .76))):
        raise ValueError("UPPER-6/7/15: mistimed drink, inhale or repeat")
    down = [heights[round(t * fps)] for t in (first, second)]
    if max(down) >= min(heights[0], heights[round(breath * fps)], heights[-1]):
        raise ValueError("POSE-1: missing lowering or recovery")
    print(f"USE-3: peak wrist strain {strain:.5f}. HAND-2: 3D ground marks drift {1000 * reach:.4f} mm. "
          f"Skin on floor, palm height differs from scene reference by at most {1000 * clearance:.4f} mm.")
    print(f"POSE-1: two lowerings to {1000 * down[0]:.3f} and {1000 * down[1]:.3f} mm above ground. "
          "No fluid surface or animated jaw supplied.")


def loading(clip, motion, body):
    from use import press
    from compendium_view import head_report, reach_report, carry_speed
    frames, fps = motion["frames"], motion["fps"]
    rate, rem = divmod(len(frames) - 1, clip["count"] - 1)
    if clip["loops"] or not rate or rem or not math.isclose(rate / fps, clip["step"], rel_tol=1e-6):
        raise ValueError("WORK-5: expected the complete round loading action")
    # UPPER-3. Retain GATE-14's radii, coordinate system and
    # tolerance, but also measure the full segment between its probes.
    from check_hands import segments
    rest = body["rest"]
    height = rest["head"][1] - min(rest[key][1] for key in ("heel_l", "ball_l", "toe_l"))
    combined = body["radii"]["trunk"] + body["radii"]["forearm"]
    depth, frame, side = max(
        (combined - segments(f["pelvis"], f["chest"], f["elbow_" + s], f["wrist_" + s]), i, s)
        for i, f in enumerate(body["frames"]) for s in "lr")
    print(f"UPPER-3: full forearm depth {1000*depth:.3f} mm at {frame} {side}, tolerance {10*height:.3f} mm.")
    if depth > .01 * height:
        raise ValueError("UPPER-3: forearm enters trunk between GATE-14 probes")
    rifle = clip["name"] == "load_rounds_rifle"
    if len(clip["held"]) != 1 or clip["held"][0]["prop"] != ("rifle" if rifle else "pistol"):
        raise ValueError("HAND-8: missing trigger parent")
    trigger, = [h for h in motion["holds"] if h["hand"] == "r"]
    grips = [h for h in motion["holds"] if h["hand"] == "l"]
    if len(grips) != (2 if rifle else 0):
        raise ValueError("HAND-8: missing or additional left holds")
    if trigger["hand"] != "r" or trigger["from"] != 0 or trigger["to"] != len(frames) - 1:
        raise ValueError("HAND-8: incomplete trigger hold")
    reach_report(frames)
    head_report(motion)
    reach = round((.63 + 1.10) * .5 / clip["step"]) * clip["step"]
    depart = .5 + (.25 if rifle else 0)
    take = depart + reach
    start = take + .1 + reach
    finish = start + 3 * .45
    home = (len(frames) - 1) / fps - .5
    if rifle:
        first, last = grips
        if (first["thing"] != last["thing"] or first["from"] != 0 or last["to"] != len(frames) - 1
                or abs(first["to"] / fps - .5) > 1 / fps or abs(last["from"] / fps - home) > 1 / fps):
            raise ValueError("HAND-8/9: incorrect support retention")
        # HAND-7. Recover the measured fore-end width and wrist
        # travel independently from the played weapon and hand.
        from hand import reach_time
        half = frames[0]["things"][first["thing"]]["box"][4]
        width = 2 * min(half)
        length = math.dist(frames[round(finish * fps)]["l"]["wrist"], frames[-1]["l"]["wrist"])
        required = reach_time(length, width)
        if abs(home - finish - required) > .5 * clip["step"] + 1e-5:
            raise ValueError("HAND-7: wrong return time for the measured grip")
        print(f"HAND-7: {1000*length:.3f} mm to the {1000*width:.3f} mm fore-end in {home - finish:.5f} s.")
    elif abs(home - finish - reach) > 1e-5:
        raise ValueError("UPPER-8: inaccurate pistol return")
    events = [(e["name"], e["time"]) for e in clip["events"]]
    expected = [("rounds_taken", take)] + [(f"round_{i+1}", start + .45*i + .75*.30) for i in range(3)]
    if len(events) != len(expected) or any(n != m or not math.isclose(t, u, abs_tol=1e-6)
                                          for (n, t), (m, u) in zip(events, expected)):
        raise ValueError("USE-10: missing or mistimed round loading marks")
    peak = load = gap = fixed = 0.
    for i, frame in enumerate(frames):
        marks = frame["marks"]
        t = i / fps
        fixed = max(fixed, math.dist(marks["control"], frames[0]["marks"]["control"]))
        load = max(load, *(wrist_strain(frame, side) for side in "lr"))
        if not rifle and (t <= .5 or t >= home):
            gap = max(gap, math.dist(marks["palm_l"], marks["belly"]))
        if take <= t <= take + .1:
            gap = max(gap, math.dist(marks["palm_l"], marks["pocket_l"]))
        if start <= t <= finish:
            phase = (t - start) % .45
            u = (phase if phase <= .30 else .45 - phase) / .30
            point, _ = press(marks["control"], marks["inward"], 0, u)
            peak = max(peak, math.dist(marks["index_pad"], point))
    print(f"USE-3: peak wrist strain {load:.5f}. HAND-8: stationary control drift {1000*fixed:.4f} mm. "
          f"USE-4: palm error {1000*gap:.4f} mm. USE-10: three index touches, worst path error {1000*peak:.4f} mm.")
    if load > 1 or max(fixed, gap, peak) > .002 or motion["mesh_overlaps"]["prop"]["failed"]:
        raise ValueError("HAND-5/8 or USE-3/4/10: loading contact failed")
    for i, (t, end) in enumerate(((depart, take), (take + .1, start), (finish, home))):
        a, b = (round(u / clip["step"]) for u in (t, end))
        if rifle and i == 2:
            # HAND-7 (hand.py reach). Wrist movement ends at 0.30+0.62.
            # Check the stationary closing portion separately, including
            # every interpolated sample. Count speed peaks during travel.
            stop = a + math.ceil((.30 + .62) * (b - a))
            drift = max(math.dist(f["l"]["wrist"], frames[b * rate]["l"]["wrist"])
                        for f in frames[stop * rate:b * rate + 1])
            if drift > .001:
                raise ValueError("HAND-7: wrist moves during the final closing phase")
            goal = frames[-1]["marks"][last["thing"]]
            from measure import angle_deg, sub
            gaze = max(angle_deg(sub(f["look"]["at"], f["look"]["eye"]), sub(goal, f["look"]["eye"]))
                       for f in frames)
            print(f"HAND-7: final closure drift {drift*1000:.5f} mm. USE-1: stationary fore-end, gaze within {gaze:.3f} degrees.")
            if gaze > 2:
                raise ValueError("UPPER-4: fore-end outside the held gaze")
            b = stop
        print(f"UPPER-8: trip {i+1}, {carry_speed(frames, fps, rate, a, b, i, hand='l', reach=True)}.")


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
        if clip["name"] != "drink":
            body = action_balance(motion, args.body, standing=clip["loops"])
        if clip["name"] in ("adjust_belt", "adjust_strap", "shout", "scratch_neck"):
            sites(clip, motion)
        elif clip["name"] in ("guard_knife", "creep_knife"):
            blade(clip, motion)
        elif clip["name"] in ("load_rounds_pistol", "load_rounds_rifle"):
            loading(clip, motion, body)
        elif clip["name"] == "drink":
            drinking(clip, motion, args)
        elif clip["name"] == "smoke":
            smoking(clip, motion)
        elif clip["name"] == "check_cuff":
            cuff(clip, motion)
        elif clip["name"] == "talk":
            speech(clip, motion)
        elif clip["name"] == "look_about":
            gaze(clip, motion)
        elif clip["name"] in ("point", "finger_pistol"):
            point(clip, motion)
        else:
            posture(clip, motion, body)
        for row in [*skin_report(motion), *chord_report(motion)]:
            print(*row)
        check_digit_mesh(motion)


if __name__ == "__main__":
    main()
