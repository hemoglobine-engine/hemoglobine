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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vehicles', type=Path)
    parser.add_argument('motion', type=Path)
    args = parser.parse_args()
    if args.motion.stem.startswith('seat_aim_'):
        check_aim(args.motion.stem, json.loads(args.motion.with_suffix('.hands.json').read_bytes()))
        return
    check(args.motion.stem, json.loads(args.motion.read_bytes()), json.loads(args.motion.with_suffix('.seat.json').read_bytes()), json.loads(args.vehicles.read_bytes()))
    if args.motion.stem == 'seat_drive':
        check_wheel(json.loads(args.motion.with_suffix('.hands.json').read_bytes()))


if __name__ == '__main__':
    main()
