"""Compare the actual seat, pedal and palm sites at every playback sample."""
import argparse
import json
import math
from pathlib import Path


def targets(vehicles, name):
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
        palms = [relative(p) for p in row['grips']]
    return height, feet, palms


def check(name, motion, trace, vehicles):
    seat, feet, palms = targets(vehicles, name)
    frames = motion['frames']
    period = round(motion['fps'] * 60 / 16)
    if len(trace) != len(frames) or not motion['loop'] or len(frames) != 3 * period:
        raise ValueError('UPPER-6: expected three complete breath cycles')
    errors = [0.] * 4
    for k, (frame, row) in enumerate(zip(frames, trace)):
        root, left_sole, left_palm, right_sole, right_palm = row[:3], row[3:6], row[6:9], row[9:12], row[12:15]
        errors[0] = max(errors[0], math.dist(root, (0, seat, 0)))
        for i, (sole, palm) in enumerate(((left_sole, left_palm), (right_sole, right_palm))):
            errors[1] = max(errors[1], math.dist(sole, feet[i]))
            errors[2] = max(errors[2], math.dist(palm, palms[i]))
        for key in frame:
            errors[3] = max(errors[3], math.dist(frame[key], frames[k % period][key]))
    limits = (.001, .005, .002, .001)
    if any(err > lim for err, lim in zip(errors, limits)):
        raise ValueError(f'USE-9: seat, ball, palm, seam errors {errors}')
    print(f'{name}, {len(trace)} samples. Max errors in mm: seat {1000*errors[0]:.3f}, ball {1000*errors[1]:.3f}, palm {1000*errors[2]:.3f}, cycle {1000*errors[3]:.3f}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vehicles', type=Path)
    parser.add_argument('motion', type=Path)
    args = parser.parse_args()
    check(args.motion.stem, json.loads(args.motion.read_bytes()), json.loads(args.motion.with_suffix('.seat.json').read_bytes()), json.loads(args.vehicles.read_bytes()))


if __name__ == '__main__':
    main()
