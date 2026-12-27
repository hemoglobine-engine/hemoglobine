"""Verify every water pose in three CHECK-2 cycles against the host and UPPER-6/8/16."""
import argparse
import json
import math
import re
from pathlib import Path


def measured(path, key):
    value, = re.findall(rf'\bconst\s+{key}:\s*f32\s*=\s*([.0-9]+(?:\s*/\s*[.0-9]+)?)', path.read_text())
    a, *b = map(float, value.split('/'))
    return a / (b[0] if b else 1.)


def projected_margin(joints, level, center):
    def area(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    def half(points):
        hull = []
        for p in points:
            while len(hull) > 1 and area(hull[-2], hull[-1], p) <= 0:
                hull.pop()
            hull.append(p)
        return hull[:-1]

    keys = ('hip', 'knee', 'ankle', 'shoulder', 'elbow', 'wrist')
    points = sorted({(x,z) for j in keys for s in 'lr' for x,y,z in [joints[j+'_'+s]] if y <= level})
    hull = half(points) + half(reversed(points))
    if len(hull) < 3:
        raise ValueError('UPPER-16: insufficient wet supports')
    return min(area(a,b,center)/math.dist(a,b) for a,b in zip(hull,hull[1:]+hull[:1]))


def check(path, game):
    body = json.loads(path.read_bytes())
    frames = body['frames']
    trace = json.loads(path.with_suffix('.water.json').read_bytes())
    raw = path.with_suffix('.clip').read_bytes()
    header = json.loads(raw[8:8+int.from_bytes(raw[4:8], 'little')])
    if header['contacts'] or header['events'] != [{'name': 'stroke', 'time': 0.}] or not header['loops']:
        raise ValueError('TIME-7: expected an uninterrupted stroke with no planted shoes')
    n = len(trace)
    if n*3 != len(frames) or n%2 or abs(n/body['fps'] - 60/31) > 1e-6:
        raise ValueError('UPPER-6: expected three complete medium-effort breath cycles')
    level = measured(game/'game/stance.blood', 'SWIM_DEPTH') + measured(game/'character/character_body.blood', 'SWIM_CLIP_DROP')
    ripple = measured(game/'app/movement_effects.blood', 'HAND_REACH')
    if max(abs((trace[0][9+i]+trace[0][12+i])*.5 - v)
           for i, v in enumerate((0., level, -ripple))) > .002:
        raise ValueError('USE-1: stroke does not meet the splash')
    worst = 0.
    for k, f in enumerate(frames):
        t = trace[k%n]
        if not all(map(math.isfinite, t)):
            raise ValueError(f'CHECK-2: invalid support data at {k}')
        if t[0] <= 0 or t[1] <= 0 or t[4] >= level or t[15] <= 0:
            raise ValueError(f'UPPER-16: invalid immersed volume or support margin at {k}')
        if abs(projected_margin(f, level, (t[6], t[8]))-t[15]) > .0001:
            raise ValueError(f'UPPER-16: projected support differs at {k}')
        # The head keeps an upright world orientation. Its pivot
        # and the measured mouth site differ by 13 mm in height.
        if (abs(t[2] - (f['head'][1]-.013)) > .0001 or t[2] <= level
                or math.dist(f['head'], frames[0]['head']) > .0001):
            raise ValueError(f'UPPER-6: mouth clearance at {k}')
        if any(f[p+'_'+s][1] < .005 for s in 'lr' for p in ('heel', 'ball', 'toe')):
            raise ValueError(f'FEET-10: shoe near the floor at {k}')
        for i, s in enumerate('lr'):
            hand = t[9+3*i:12+3*i]
            if hand[1] > level+.002 or (hand[0] < 0) != (s == 'l'):
                raise ValueError(f'UPPER-8: palm out of water or on wrong side at {k}')
            shoulder, elbow, wrist = [f[j+'_'+s] for j in ('shoulder', 'elbow', 'wrist')]
            if math.dist(shoulder, wrist) > .98*(math.dist(shoulder, elbow)+math.dist(elbow, wrist)):
                raise ValueError(f'UPPER-1: elbow too straight at {k}')
        worst = max(worst, *(math.dist(value, frames[k%n][key]) for key, value in f.items()))
    if worst > .0001:
        raise ValueError(f'TIME-6: inconsistent cycle, {worst} m')
    # RIG-10 specifies mass fractions only. Preserve the measured
    # displacement. Neither water density nor swimmer mass is supplied.
    low, high = [op(t[0] for t in trace)*1000 for op in (min, max)]
    offset = max(math.hypot(t[3]-t[6], t[5]-t[8]) for t in trace)
    mouth = min(t[2] for t in trace)-level
    margin = min(t[15] for t in trace)
    print(f'{path.stem}: {len(frames)} frames, mouth clear by {1000*mouth:.2f} mm, submerged volume {low:.3f}..{high:.3f} litres')
    print(f'UPPER-16: projected margin {1000*margin:.2f} mm, maximum centre of buoyancy to mass horizontal distance {1000*offset:.2f} mm')
    for col, sign, amplitude, offset in [(17, -1, .005, 0), (18, 1, .002, .08), (19, -1, .002, .08)]:
        err = 0.
        for k, row in enumerate(trace):
            phase = (k/n - offset * 31/60) % 1
            u = 2*min(phase, 1-phase)
            delta = sign * amplitude * 2.4 * (u*u*(3-2*u)-.5)
            err = max(err, abs(row[col]-body_breath_origin(trace,col)-delta))
        if err > .0001:
            raise ValueError(f'UPPER-6: {1000*err:.3f} mm breath error on channel {col}')
    print('UPPER-6: 31 breaths/min, 50% inhalation, measured belly and chest travel')
    for side in 'lr':
        for start in (0,n//2):
            p = [f['wrist_'+side] for f in frames[start:start+n//2+1]]
            speed = [math.dist(a,b)*body['fps'] for a,b in zip(p,p[1:])]
            duration = (len(p)-1)/body['fps']
            top = max(speed)
            time = (speed.index(top)+.5)/len(speed)
            reach = math.dist(p[0], p[-1])
            print(f'UPPER-8 {side} at {start}: {reach:.3f} m in {duration:.3f} s, {top:.3f} m/s at {time:.1%}')
            if not (.38 <= reach <= .85 and .63 <= duration <= 1.1 and .82 <= top <= 1.47 and .25 <= time <= .44):
                raise ValueError('UPPER-8: wrist reach outside the table')


def body_breath_origin(trace, col):
    return (trace[0][col]+trace[len(trace)//2][col])*.5


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', type=Path)
    parser.add_argument('motion', type=Path, nargs='+')
    args = parser.parse_args()
    for motion in args.motion:
        check(motion, args.game)
