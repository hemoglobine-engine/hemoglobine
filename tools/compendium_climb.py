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


def check_steps(source, motion, hands):
    frames, fps = motion["frames"], motion["fps"]
    rope = source["kind"] == "rope"
    pitch = source["pitch"] / 2 if rope else source["spacing"]
    speed = source["speed"]
    direction = math.copysign(1, speed)
    duration = 2 * pitch / abs(speed)
    period = round(fps * duration)
    native = 2 * math.ceil(60 * duration)
    stride, remainder = divmod(period, native)
    if (not motion["loop"] or len(frames) != 3 * period or remainder or
            hands["fps"] != fps or len(hands["frames"]) != len(frames)):
        raise ValueError("TIME-7: expected three matched cycles")
    if rope:
        foot_zero = pitch - (source["top"] - source["bottom"]) / 2 + speed * (duration - min(.3, duration / 2))
    else:
        base = source["anchor"] % pitch + source["diameter"] / 2
        foot_zero = base + (pitch if speed > 0 else 0)
        hand_zero = source["anchor"] - (0 if speed > 0 else pitch)
    half = period // 2
    wrist_starts, ball_starts = {}, {}
    foot_error, hand_error, stretch = 0, 0, 0
    for i, f in enumerate(frames):
        if f != frames[i % period]:
            raise ValueError(f"TIME-6: discontinuous ladder loop at frame {i}")
        view = hands["frames"][i]
        lift = speed * i / fps
        loaded, grips = 0, 0
        for j, side in enumerate("lr"):
            turns, local = divmod(i + j * half, period)
            if local / fps <= duration - min(.3, duration / 2):
                loaded += 1
                y = foot_zero + direction * pitch * (2 * turns - j)
                ball = f["ball_" + side]
                if not rope and abs(ball[0]) > source["span"] / 2:
                    raise ValueError(f"FEET-1: {side} outside rung at frame {i}")
                x = ball_starts.setdefault((side, turns), ball[0])
                foot_error = max(foot_error, math.hypot(ball[0] - x, ball[2] + source["reach"], ball[1] + lift - y))
            shoulder, elbow, wrist = (f[k + "_" + side] for k in ("shoulder", "elbow", "wrist"))
            reach = math.dist(shoulder, elbow) + math.dist(elbow, wrist)
            stretch = max(stretch, math.dist(shoulder, wrist) / reach)
            world = (wrist[0], wrist[1] + lift, wrist[2])
            if math.dist(world, view[side]["wrist"]) > 1e-6:
                raise ValueError(f"VIEW-11: world and body disagree at frame {i}, {side}")
            turns, local = divmod(i + (1 - j) * half, period)
            active = [h["thing"] for h in hands["holds"] if h["hand"] == side and h["from"] <= i <= h["to"]]
            rung = 2 * turns + j - 1
            label = f"rope_{rung + 1}_0" if rope else f"rung_{rung + 2}_0"
            expected = [label] if local <= half + stride else []
            if active != expected:
                raise ValueError(f"HAND-9: {side}, frame {i}, holds {active}, expected {expected}")
            if active:
                grips += 1
                if rope:
                    mark = (0, source["top" if j else "bottom"] + turns * source["pitch"], -source["reach"])
                else:
                    mark = ((2 * j - 1) * source["span"] / 4, hand_zero + direction * pitch * rung, -source["reach"])
                if math.dist(mark, view["marks"][active[0]]) > 1e-6:
                    raise ValueError(f"HAND-8: rung moved at frame {i}")
                hand_error = max(hand_error, math.dist(world, wrist_starts.setdefault(rung, world)))
        if not loaded or not grips:
            raise ValueError(f"VIEW-11: no support at frame {i}")
    if foot_error > .005 or hand_error > .002 or stretch > .980001:
        raise ValueError(f"FEET-1: print {foot_error}, wrist {hand_error}, reach {stretch}")
    # HAND-7. Difference over a native interval, advancing by
    # one sample at a time so every interpolation phase is used.
    peaks = []
    for k in range(len(frames) // half - 1):
        opening = k * half + stride + .1 * fps
        closing = (k + 1) * half
        # hand.py finishes wrist entry at .92. The remaining
        # finger closure must keep the wrist on the grip.
        arrival = opening + .92 * (closing - opening)
        wrist_path = [frame["lr"[k % 2]]["wrist"] for frame in hands["frames"]]
        path = wrist_path[math.ceil(opening):math.floor(arrival) + 1]
        if any(math.dist(wrist_path[i], wrist_path[closing]) > .002 for i in range(math.ceil(arrival), closing)):
            raise ValueError(f"HAND-7: wrist moved during final closure of transfer {k}")
        velocity = [math.dist(a, b) * fps / stride for a, b in zip(path, path[stride:])]
        tops = [b for a, b, c in zip(velocity, velocity[1:], velocity[2:]) if a < b >= c]
        if not 1 <= len(tops) <= 2:
            raise ValueError(f"HAND-7: {len(tops)} wrist speed peaks in transfer {k}")
        peaks.extend(tops)
    print(f"{len(frames)} samples, {len(wrist_starts)} holds, ball error {1000 * foot_error:.4f} mm, "
          f"wrist drift {1000 * hand_error:.4f} mm, arm reach {100 * stretch:.5f}%, "
          f"top wrist speed {max(peaks):.3f} m/s")


def check_grab(source, motion, hands):
    frames, fps = motion["frames"], motion["fps"]
    if (source["speed"] or motion["loop"] or hands["fps"] != fps or
            len(hands["frames"]) != len(frames) or len(hands["holds"]) != 2):
        raise ValueError("HAND-8: expected one reach and two holds")
    stride = round(fps / 120)
    start = round(.2 * fps)
    stretch, drift, peaks = 0, 0, []
    for j, side in enumerate("lr"):
        hold = hands["holds"][j]
        tag = f"rope_{j}_0"
        stop = hold["from"]
        if hold["thing"] != tag or hold["hand"] != side or hold["to"] != len(frames) - 1 or stop <= start:
            raise ValueError(f"HAND-8: wrong {side} hand hold")
        mark = (0, source["top" if j else "bottom"], -source["reach"])
        path = [f["wrist_" + side] for f in frames]
        for i, (frame, view) in enumerate(zip(frames, hands["frames"])):
            if math.dist(view[side]["wrist"], path[i]) > 1e-6 or math.dist(mark, view["marks"][tag]) > 1e-6:
                raise ValueError(f"VIEW-11: {side} at frame {i} moved in world space")
            shoulder, elbow = frame["shoulder_" + side], frame["elbow_" + side]
            length = math.dist(shoulder, elbow) + math.dist(elbow, path[i])
            stretch = max(stretch, math.dist(shoulder, path[i]) / length)
            if i >= stop:
                drift = max(drift, math.dist(path[i], path[stop]))
        distance = math.dist(path[start], path[stop])
        seconds = 1.75 * (-.306 + .297 * math.log10(distance * 1000) + .65 * source["diameter"])
        if abs((stop - start) / fps - seconds) > stride / fps:
            raise ValueError(f"HAND-7: wrong reach duration for {side}")
        arrival = start + int(.92 * (stop - start))
        velocity = [math.dist(path[i], path[i + stride]) * fps / stride for i in range(start, arrival - stride + 1)]
        # Check each phase of the interpolation independently.
        # FK after angular interpolation has periodic truncation
        # error even when the exact wrist path is smooth.
        times = []
        for offset in range(stride):
            speeds = velocity[offset::stride]
            tops = [(v, offset + (i + 1.5) * stride)
                    for i, (a, v, c) in enumerate(zip(speeds, speeds[1:], speeds[2:])) if a < v >= c]
            if not 1 <= len(tops) <= 2 or not .25 <= max(tops)[1] / (stop - start) <= .44:
                raise ValueError(f"HAND-7: {side} wrist peaks {tops}")
            peaks.append(max(tops)[0])
            times.append(max(tops)[1])
        if max(times) - min(times) > stride:
            raise ValueError(f"HAND-7: {side} peak timing changes between interpolation phases")
        start = stop
    if drift > .002 or stretch > .980001:
        raise ValueError(f"HAND-8: wrist {drift}, reach {stretch}")
    print(f"{len(frames)} samples, 2 grips, drift {1000 * drift:.4f} mm, reach {100 * stretch:.5f}%, "
          f"top wrist speed {max(peaks):.3f} m/s")


def check_rock(source, motion, hands):
    fps = motion["fps"]
    frames = motion["frames"]
    pitch, speed = source["spacing"], source["speed"]
    period = round(fps*2*pitch/speed)
    key = round(period/(2*math.ceil(60*2*pitch/speed)))
    if (not motion["loop"] or hands["holds"] or len(frames)!=3*period or
            len(hands["frames"])!=len(frames) or hands["fps"]!=fps or period%2):
        raise ValueError("VIEW-11 needs three matched cycles of open palm support")
    half = period//2
    fixed = {}
    depths, toe_depth = {}, {}
    error = foot_error = reach = arc_error = 0
    peaks = []
    for i,(frame,view) in enumerate(zip(frames,hands["frames"])):
        if frame!=frames[i%period]:
            raise ValueError(f"TIME-6 non-repeating pose at {i}")
        if abs(view["things"]["slope_0"]["box"][0][2]+source["reach"])>1e-6:
            raise ValueError("HAND-8 surface moved")
        lift = i*speed/fps
        loaded = pressed = 0
        for j,side in enumerate("lr"):
            turns, local = divmod(i+j*half,period)
            if local/fps <= period/fps-min(.3,half/fps):
                loaded += 1
                toe = frame["toe_"+side]
                height = source["anchor"]%pitch + pitch*(1+2*turns-j)
                x = fixed.setdefault((side,turns),toe[0])
                # RIG-8 measures skin against rock in the engine. FEET-1
                # additionally checks the toe marker against its fixed print.
                depth = toe_depth.setdefault(side,toe[2])
                foot_error = max(foot_error,math.dist((toe[0],toe[1]+lift,toe[2]),(x,height,depth)))
            shoulder, elbow, wrist = (frame[k+"_"+side] for k in ("shoulder","elbow","wrist"))
            reach = max(reach,math.dist(shoulder,wrist)/(math.dist(shoulder,elbow)+math.dist(elbow,wrist)))
            world = view[side]["wrist"]
            if math.dist(world,(wrist[0],wrist[1]+lift,wrist[2]))>1e-6:
                raise ValueError(f"Different body and hand tracks at {i}")
            turns, local = divmod(i+(1-j)*half,period)
            depth = depths.setdefault(side,world[2])
            y = source["anchor"]+(2*turns-1+j)*pitch
            u = max(0,(local-half-key)/(half-key))**.8
            s = u**3*(10-15*u+6*u*u)
            target = ((2*j-1)*source["span"]/4,y+2*pitch*s,depth+.1*2*pitch*4*s*(1-s))
            gap = math.dist(world,target)
            arc_error = max(arc_error,gap)
            if local<=half+key:
                pressed += 1
                error = max(error,gap)
        if not loaded or not pressed:
            raise ValueError(f"VIEW-11 support lost at {i}")
    for k in range(5):
        start = k*half+key
        end = (k+1)*half
        path = [frame["lr"[k%2]]["wrist"] for frame in hands["frames"][start:end+1:key]]
        speeds = [math.dist(a,b)*fps/key for a,b in zip(path,path[1:])]
        peaks.append((speeds.index(max(speeds))+.5)/len(speeds))
    print(f"{len(frames)} poses, VIEW-11 wrist {error*1000:.4f} mm, FEET-1 toe {foot_error*1000:.4f} mm, "
          f"UPPER-1 reach {100*reach:.4f}%, POSE-7 arc {1000*arc_error:.4f} mm, "
          f"UPPER-8 peaks {100*min(peaks):.2f} to {100*max(peaks):.2f}%")
    if (error>.002 or foot_error>.005 or reach>.980001 or arc_error>.002 or
            min(peaks)<.25 or max(peaks)>.44):
        raise ValueError("Climb lost a contact or departed from its measured wrist path")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("motion", type=Path)
    actions = ("climb_idle", "climb_ladder", "climb_down", "climb_slope", "rope_grab", "climb_rope")
    parser.add_argument("--name", choices=actions)
    parser.add_argument("--hands", type=Path)
    args = parser.parse_args()
    name = args.name or (args.motion.stem if args.motion.stem in actions else "climb_idle")
    source = json.loads((ANIMATION / "compendium" / f"{name}.json").read_bytes())
    if source["kind"] != ("rock" if name == "climb_slope" else "rope" if "rope" in name else "ladder") or source["action"] != name:
        parser.error("missing climbing source")
    motion = json.loads(args.motion.read_bytes())
    if name == "climb_idle":
        check_idle(source, motion)
    else:
        hands = args.hands or args.motion.with_suffix(".hands.json")
        check = check_grab if name == "rope_grab" else check_rock if name == "climb_slope" else check_steps
        check(source, motion, json.loads(hands.read_bytes()))


if __name__ == "__main__":
    main()
