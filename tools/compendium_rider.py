"""Compare the actual seat, pedal and palm sites at every playback sample."""
import argparse
import json
import math
from pathlib import Path


def targets(vehicles, name, turn=0.0):
    model = 'sedan' if name.startswith('seat_') else 'bicycle' if name == 'ride_bicycle' else 'motorbike'
    row = vehicles[model]
    if model == 'sedan' and name != 'seat_drive':
        # app/vehicle_views.blood seat_layout, front passenger
        height = row['crew'][0][2]
        feet = [[x * .11, max(.1, height - .5), -.46] for x in (-1, 1)]
        palms = [[x * .13, height + .16, -.34] for x in (-1, 1)]
    else:
        ahead, left, height = row['seat']
        def relative(point):
            x, y, z = point
            return [left - y, z, ahead - x]
        feet = [relative(p) for p in row.get('feet', [])]
        if model == 'bicycle':
            # rider_pose.blood measures crank angle from the right pedal.
            x, y, z = relative(row['crank']['at'])
            fwd, half, up = row['crank']['pedal']
            radius = math.hypot(fwd, up)
            feet = [[x + side * half, y - side * radius * math.sin(turn), z - side * radius * math.cos(turn)]
                    for side in (-1, 1)]
        palms = [relative(p) for p in row['grips']]
    return height, feet, palms


def check(name, motion, trace, vehicles):
    seat, feet, palms = targets(vehicles, name)
    frames = motion['frames']
    period = round(motion['fps'] * 60 / 16)
    if name == 'ride_bicycle':
        bike = vehicles['bicycle']
        wheel, = (w for w in bike['wheels'] if w['driven'])
        chainring, cog = bike['crank']['teeth']
        # Preview road speed is 4 m/s. Dwar clocks the actual animation
        # by crank angle, including stops, rather than elapsed time.
        seconds = math.tau * wheel['r'] * chainring / cog / 4
        period = round(seconds * motion['fps'])
        if abs(period / motion['fps'] - seconds) > 1e-6:
            raise ValueError('TIME-7: period inconsistent with crank gearing')
    rising = name == 'ride_motorbike_air'
    if rising:
        x = v = 0.
        ticks = 0
        while x < 1:
            v += (81 * (1 - x) - 14.4 * v) / 120
            x += v / 120
            ticks += 1
        period = len(frames) - 1
        if motion['loop'] or len(trace) != len(frames) or abs(period / motion['fps'] - ticks / 120) > 1e-6:
            raise ValueError('TIME-7: wrong air_weight clock')
        if trace[-1][1] <= seat or trace[-1][2] >= 0:
            raise ValueError('UPPER-15: never rises from the seat')
        print(f'UPPER-15: shift {trace[-1][2]:.6f} m, lift {trace[-1][1]-seat:.6f} m in {ticks} suspension ticks')
    elif len(trace) != len(frames) or not motion['loop'] or len(frames) != 3 * period:
        raise ValueError('TIME-6: expected three complete cycles')
    errors = [0.] * 4
    for k, (frame, row) in enumerate(zip(frames, trace)):
        if name == 'ride_bicycle':
            _, feet, _ = targets(vehicles, name, math.tau * (k % period) / period)
        root, left_sole, left_palm, right_sole, right_palm = row[:3], row[3:6], row[6:9], row[9:12], row[12:15]
        origin = [0, seat, 0]
        if rising:
            u = max(0, min(1, (k / period * 1.6 - .76) / .84))
            share = u**3 * (10 - 15*u + 6*u**2)
            origin = [a + (b-a)*share for a, b in zip(origin, trace[-1])]
        errors[0] = max(errors[0], math.dist(root, origin))
        for i, (sole, palm) in enumerate(((left_sole, left_palm), (right_sole, right_palm))):
            errors[1] = max(errors[1], math.dist(sole, feet[i]))
            errors[2] = max(errors[2], math.dist(palm, palms[i]))
        if not rising:
            for key in frame:
                errors[3] = max(errors[3], math.dist(frame[key], frames[k % period][key]))
    limits = (.001, .005, .002, .001)
    if any(err > lim for err, lim in zip(errors, limits)):
        raise ValueError(f'USE-9: seat, ball, palm, seam errors {errors}')
    print(f'{name}, {len(trace)} samples. Max errors in mm: seat {1000*errors[0]:.3f}, ball {1000*errors[1]:.3f}, palm {1000*errors[2]:.3f}, cycle {1000*errors[3]:.3f}')


def check_wheel(hands):
    frames = hands['frames']
    hub, axis, radius, tube = frames[0]['things']['rim_l']['ring']
    tilt = math.degrees(math.acos(axis[1]))
    if not (69 <= tilt <= 78 and radius == .19 and tube == .015):
        raise ValueError('USE-8: wrong rim dimensions or tilt')
    for side in 'lr':
        if not any(h['hand'] == side and h['thing'] == f'rim_{side}' and h['from'] == 0
                   and h['to'] == len(frames) - 1 for h in hands['holds']):
            raise ValueError('USE-8: incomplete hold')
    for i, f in enumerate(frames):
        for side in 'lr':
            if f['things'][f'rim_{side}']['ring'] != [hub, axis, radius, tube]:
                raise ValueError(f'USE-8: ring moved at frame {i}')
            _, y, z = f[side]['shoulder']
            if not (.46 <= z - hub[2] <= .56 and y > hub[1]):
                raise ValueError(f'USE-8: hub outside the driver reach at frame {i}')
        eye, at = f['look']['eye'], f['look']['at']
        if (eye[2] - at[2]) / math.dist(eye, at) < math.cos(math.radians(5)):
            raise ValueError(f'USE-9: looking off road at frame {i}')
    print(f'USE-8/9: {len(frames)} driver samples, {tilt:.2f} degree wheel, both grips held, eyes ahead')


def check_aim(name, hands):
    frames = hands['frames']
    left = name == 'seat_aim_left'
    trigger, support = ('r', 'l') if left else ('l', 'r')
    for side in [trigger, support]:
        if not any(h['hand'] == side and h['thing'].startswith('weapon_') and h['from'] == 0
                   and h['to'] == len(frames) - 1 for h in hands['holds']):
            raise ValueError(f'HAND-8: missing hold for {side}')
    worst = 0.
    for i, f in enumerate(frames):
        eye, at = f['look']['eye'], f['look']['at']
        gaze = [(b-a)/math.dist(eye, at) for a, b in zip(eye, at)]
        if gaze[0] * (-1 if left else 1) < math.cos(math.radians(5)):
            raise ValueError(f'UPPER-4: missed side of vehicle at frame {i}')
        if f'cheek_{trigger}' not in f['marks']:
            raise ValueError(f'VIEW-8: missing stock side at frame {i}')
        for mark in ('front_sight', 'rear_sight'):
            site = f['marks'][mark]
            angle = math.degrees(math.acos(min(1., sum(v*(b-a) for v, a, b in zip(gaze, eye, site))/math.dist(eye, site))))
            if angle > .05:
                raise ValueError(f'VIEW-8: {mark} {angle} degrees at frame {i}')
            worst = max(worst, angle)
    print(f'{name}, {len(frames)} passenger samples, {worst:.5f} degrees worst sight error')


def check_boarding(name, motion, trace, vehicles, hands):
    vehicle = vehicles['motorbike' if name == 'mount_bike' else 'sedan']
    action = 'ride_motorbike' if name == 'mount_bike' else 'seat_drive'
    seat, feet, palms = targets(vehicles, action)
    seconds = vehicle['getOut' if name == 'get_out' else 'getIn']
    frames = motion['frames']
    if motion['loop'] or len(trace) != len(frames) or abs((len(frames)-1)/motion['fps'] - seconds) > 1e-6:
        raise ValueError('TIME-7: unsupported boarding clock')
    if name == 'get_out':
        trace.reverse()
        frames.reverse()
    x, y, _ = vehicle['seat']
    dx, dy = vehicle['exit']
    if abs(trace[0][0] - (y - dy)) > .005 or abs(trace[0][2] - (x - dx)) > .2:
        raise ValueError('USE-4: first pose outside door')
    last = trace[-1]
    for i in range(2):
        if math.dist(last[3+6*i:6+6*i], feet[i]) > .005 or math.dist(last[6+6*i:9+6*i], palms[i]) > .002:
            raise ValueError('USE-9: wrong measured seating controls')
    if math.dist(last[:3], (0, seat, 0)) > .001:
        raise ValueError('USE-9: misses seat')
    bike = name == 'mount_bike'
    # UPPER-15: .84 / 1.60 = 21/40. Each approach step takes
    # one third of this. Use exact integer comparisons at contacts.
    transfer = 33 if bike else 21
    spans = len(frames)-1
    hip_support = 0
    max_slip = 0.
    def verify_contact(side, first, last, target=None):
        nonlocal max_slip
        start = 3 + 6*side
        for i, sample in enumerate(trace):
            if first*spans <= 40*i <= last*spans:
                actual = sample[start:start+3]
                if target is None:
                    target = [actual[0], 0., actual[2]]
                max_slip = max(max_slip, math.dist(actual, target))
    verify_contact(0, 0, 7)
    verify_contact(1, 7, 14)
    verify_contact(0, 14, 40 if bike else 21, feet[0] if bike else None)
    verify_contact(1, 33 if bike else 37, 40, feet[1])
    if max_slip > .005:
        raise ValueError(f'FEET-1: road or control slip {max_slip} m')
    gap = 0.
    margin = float('inf')
    under = float('inf')
    # UPPER-16: as seen from the side while stepping. The line
    # through the two hip joints defines the viewing direction.
    for k, (row, frame) in enumerate(zip(trace, frames)):
        # In CHECK-2 pelvis is the midpoint of the two hip joints.
        gap = max(gap, abs(math.dist(row[:3], frame['pelvis']) - .045))
        u = k / (len(trace)-1)
        if 40*k >= transfer*spans:
            if abs(row[1] - seat) > .001 or row[0] < (0 if bike else y - .895) - .001 or abs(row[2]) > .001:
                raise ValueError(f'UPPER-15: misses seat height at frame {k}')
            if not bike and transfer*spans < 40*k < 37*spans:
                hip_support += 1
        else:
            l, r = frame['hip_l'], frame['hip_r']
            axis = (l[2]-r[2], r[0]-l[0])
            length = math.hypot(*axis)
            points = [row[j:j+3] for j in range(19,43,3) if (j-19)//3%4 != 1]
            directions = [(axis[0]*(a-row[15])+axis[1]*(b-row[17])) / length for a, _, b in points]
            here = min(max(directions), -min(directions))
            if abs(here-row[18]) > .0001:
                raise ValueError(f'UPPER-16: support projection mismatch at {k}')
            margin = min(margin, here)
        if (1-u)*seconds <= .08:
            for j, target in enumerate(palms):
                if math.dist(row[6+6*j:9+6*j], target) > .002:
                    raise ValueError(f'HAND-8: grip {j} missed at frame {k}')
        for j in range(2):
            suffix = 'lr'[j]
            for part, site in (('heel', 0), ('toe', 3)):
                m = 19 + 12*j + 3*site
                if math.dist(frame[part+'_'+suffix], row[m:m+3]) > .0001:
                    raise ValueError(f'FEET-1: {part}_{suffix} disagrees with playback at frame {k}')
    # Dwar tools/models/motorbike.forma saddle x[-.92,-.22],
    # y[-.13,.13], z<=.88. sedan.forma low_front y=.895,
    # open door sill z=.39. Compare the crossings of each sole site.
    if bike:
        for row in trace:
            for j in range(31,43,3):
                lateral, up, aft = row[j:j+3]
                if abs(lateral) <= .13:
                    if aft < x + .92 and up < .88:
                        raise ValueError('FEET-13: shoe in saddle')
                    under = min(under, max(up-.88, aft-x-.92))
    else:
        edge = y - .895
        for j in range(19,43,3):
            # sedan.forma door_hole. Below window level, the forward
            # coordinate of the opening runs from -.23 to .89 m.
            crossings = []
            for a, b in zip(trace, trace[1:]):
                if (a[j] < edge) == (b[j] < edge):
                    continue
                t = (edge - a[j]) / (b[j] - a[j])
                height = a[j+1] + (b[j+1]-a[j+1])*t
                ahead = x - (a[j+2] + (b[j+2]-a[j+2])*t)
                crossings.append((height, ahead))
                under = min(under, height-.39, ahead+.23, .89-ahead)
            if len(crossings) != 1 or under <= 0 or crossings[0][0] >= .95:
                raise ValueError(f'FEET-13: invalid door crossings at {(j-19)//3}: {crossings}')
    # USE-1 explicitly sends the driver's gaze to the road (USE-9).
    # A fixed handlebar is also a familiar control. Keep GATE-39 in
    # the original report and check the actual roadway direction here.
    if len(hands['frames']) != len(frames):
        raise ValueError('TIME-7: hands and body clocks disagree')
    gaze = 0.
    for f in hands['frames']:
        eye, aim = f['look']['eye'], f['look']['at']
        gaze = max(gaze, math.degrees(math.acos(min(1., (eye[2]-aim[2])/math.dist(eye, aim)))))
    if gaze > 5.:
        raise ValueError(f'USE-9: driver facing {gaze:.2f} degrees from road')
    print(f'USE-9 road gaze within {gaze:.5f} degrees')
    print(f'FEET-1 worst planted ball error {max_slip*1000:.3f} mm, UPPER-15 seat alone supports {hip_support} samples')
    if margin < 0:
        raise ValueError(f'UPPER-16: mass passes support by {-margin*1000:.2f} mm')
    if gap > .001:
        raise ValueError(f'RIG-3: mount to hip midpoint changed by {gap} m')
    print(f'{name}, {len(frames)} samples in {seconds} s, door and controls matched, max pelvis offset error {gap*1000:.3f} mm')
    print(f'FEET-13 clearance {under*1000:.2f} mm, UPPER-16 support margin {margin*1000:.2f} mm')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vehicles', type=Path)
    parser.add_argument('motion', type=Path)
    args = parser.parse_args()
    if args.motion.stem.startswith('seat_aim_'):
        check_aim(args.motion.stem, json.loads(args.motion.with_suffix('.hands.json').read_bytes()))
        return
    if args.motion.stem in {'get_in', 'get_out', 'mount_bike'}:
        check_boarding(args.motion.stem, json.loads(args.motion.read_bytes()),
                       json.loads(args.motion.with_suffix('.seat.json').read_bytes()),
                       json.loads(args.vehicles.read_bytes()),
                       json.loads(args.motion.with_suffix('.hands.json').read_bytes()))
        return
    check(args.motion.stem, json.loads(args.motion.read_bytes()), json.loads(args.motion.with_suffix('.seat.json').read_bytes()), json.loads(args.vehicles.read_bytes()))
    if args.motion.stem == 'seat_drive':
        check_wheel(json.loads(args.motion.with_suffix('.hands.json').read_bytes()))


if __name__ == '__main__':
    main()
