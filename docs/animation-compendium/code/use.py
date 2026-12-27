"""Doors, steering wheels, buttons (chapter 16). The THING moves first, the hand is its child, the arm follows the hand, the body stands where the arm can reach.
Metres, degrees in names that end in _deg, book axes: x left, y up, z forward."""
import math
from measure import sub, add, mul, dot, cross, length, unit, rotate
from ik import two_bone
from hand import Capsule, Ring, Box, frame, world, power_grip, in_hand, seat, slant, min_jerk, wrist_angles
UP = (0, 1, 0)
def grip_on(hand, middle, along, fingers, radius, pivot_deg=0.0):
    """Hand frame that holds a round bar. middle: point of the bar's axis in the middle of the hand. along: direction of the bar on the THUMB side.
    fingers: where the straight fingers would point (made perpendicular to the bar). pivot_deg: turn of the hand on the bar about the palm, + toward the thumb, counted from the natural slant of the bar."""
    t = unit(along); f = unit(sub(fingers, mul(t, dot(fingers, t)))); p = cross(t, f) if hand.side == "r" else cross(f, t); a = math.radians(slant(hand)+pivot_deg)
    F = frame(hand.side, (0, 0, 0), add(mul(f, math.cos(a)), mul(t, math.sin(a))), p); F["pos"] = sub(middle, world(F, seat(hand, 2*radius))); return F
def bar_grip(hand, radius, half=.2, pivot_deg=0.0):     # fingers and thumb closed round the bar, in the hand. Once for each bar, not in each frame
    c = seat(hand, 2*radius); a = math.radians(slant(hand)+pivot_deg); d = (half*math.sin(a), 0, half*math.cos(a)); return power_grip(hand, Capsule(sub(c, d), add(c, d), radius), 2*radius)[0]
SAFE = {"flex": 70, "ulnar": 30, "radial": 20, "prone": 80, "supine": 88}                      # wrist and forearm, table of RIG-5
def strain(flex, dev, roll): return (flex/SAFE["flex"])**4+(dev/(SAFE["radial"] if dev > 0 else SAFE["ulnar"]))**4+(roll/(SAFE["prone"] if roll > 0 else SAFE["supine"]))**4
def spring(x, dx, goal, w, dt): d = x-goal; b = dx+w*d; e = math.exp(-w*dt); return goal+(d+b*dt)*e, (dx-w*b*dt)*e          # TIME-3: never overshoots, any dt
def arm(shoulder, make, upper, fore, side, back=(0, 0, -1), out=None, swing=75, pivot=0, last=None, dt=1/60):
    """make(pivot_deg) gives the hand frame. The elbow may swing round the line shoulder to wrist and the hand may pivot on the bar. Takes the pair that keeps
    wrist and forearm farthest from their limits (rule USE-3). last: what the call for the frame before returned as the last value. The elbow then
    goes to the new pair with a spring, else it jumps from one good place to another. Returns (hand frame, elbow, error, wrist angles, state)."""
    out = out or ((1, 0, 0) if side == "l" else (-1, 0, 0)); b = add(mul(back, .5), add((0, -.7, 0), mul(out, .5))); sign = 1 if side == "r" else -1
    def at(q, v):
        F = make(v); n = unit(sub(F["pos"], shoulder)); e, _, err = two_bone(shoulder, F["pos"], upper, fore, rotate(sub(b, mul(n, dot(b, n))), n, math.radians(q*sign))); w = wrist_angles(shoulder, e, F)
        return strain(*w)+(q/90)**4+(v/30)**4, F, e, err, w
    near = lambda c, s, n, m: [max(-m, min(m, c+k*s)) for k in range(-n, n+1)]; q = v = 0.0; s, z = swing/3, pivot/2; old = (lambda a: .1*((a-last[0])/45)**2) if last else (lambda a: 0.0)      # of two equal places the nearer one
    for turn in range(7):                                                                       # coarse search first, then finer round the best
        q, v = min(((a, c) for a in near(q, s, 1 if turn else 3, swing) for c in (near(v, z, 1 if turn else 2, pivot) if pivot else (0.0,))), key=lambda x: at(*x)[0]+old(x[0])); s /= 2; z /= 2
    if last: (q, dq), (v, dv) = spring(last[0], last[2], q, 45, dt), spring(last[1], last[3], v, 45, dt)        # half of the way in 0.04 s: no source
    else: dq = dv = 0.0
    return at(q, v)[1:]+((q, v, dq, dv),)

def best_hold(tries, shoulder_of, upper, fore, side, pivot=30, rolls=(0,), **k):
    """One hold for a whole way: tries = list of functions (roll_deg, pivot_deg) -> hand frame, one for each important moment, shoulder_of = its shoulders.
    Returns (roll, pivot) with the smallest strain in the worst moment. For a cup, a lever, a weapon: things in which the hand does not slide (rule USE-3)."""
    def worst(r, v): return max(strain(*arm(s, lambda _: f(r, v), upper, fore, side, **k)[3]) for f, s in zip(tries, shoulder_of))
    return min(((r, v) for r in rolls for v in range(-pivot, pivot+1, 10)), key=lambda x: worst(*x)+(x[1]/30)**4)

class Door:
    """hinge: point of the hinge axis on the floor. latch: horizontal direction from the hinge to the latch edge when the door is SHUT.
    toward: horizontal direction in which the leaf OPENS. Lever on the side `face`: +1 = the side to which it opens (you PULL), -1 = the other side (you PUSH)."""
    def __init__(d, hinge, latch, toward, face, width=.86, height=1.0, setback=.07, lever=.12, bar=.010, out=.07, thick=.04):   # width: clear 0.81 m [H17]. handle height 0.86 to 1.22 [H17]. setback, lever, bar, out (axis of the lever to the middle of the leaf), thick: measure your model
        d.hinge, d.latch, d.toward, d.face = hinge, unit(latch), unit(toward), face; d.width, d.height, d.setback, d.lever, d.bar, d.out, d.thick = width, height, setback, lever, bar, out, thick
        d.axis = unit(cross(d.latch, d.toward))         # + angle turns the latch edge toward `toward`
    def leaf(d, open_deg): return rotate(d.latch, d.axis, math.radians(open_deg)), rotate(d.toward, d.axis, math.radians(open_deg))     # along the leaf, normal of the leaf
    def edge(d, open_deg): return add(d.hinge, mul(d.leaf(open_deg)[0], d.width))
    def handle(d, open_deg, turn_deg):                  # (pivot, tip) of the lever. turn_deg: 0 level, + pressed down
        a, n = d.leaf(open_deg); n = mul(n, d.face); pivot = add(add(d.hinge, mul(a, d.width-d.setback)), add(mul(UP, d.height), mul(n, d.out)))
        w = cross(mul(a, -1), UP); s = -1 if dot(w, n) > 0 else 1; return pivot, add(pivot, mul(rotate(mul(a, -1), n, s*math.radians(turn_deg)), d.lever))
    def things(d, open_deg, turn_deg):                  # what the hand and the body must not enter
        a, n = d.leaf(open_deg); return {"lever": Capsule(*d.handle(open_deg, turn_deg), d.bar), "leaf": Box(add(d.hinge, add(mul(a, d.width/2), (0, 1, 0))), a, UP, n, (d.width/2, 1, d.thick/2))}
    def middle(d, open_deg, turn_deg): p, q = d.handle(open_deg, turn_deg); return add(p, mul(sub(q, p), .55))
    def hand(d, H, open_deg, turn_deg, pivot_deg=0.0):  # hand on the lever: over the top, fingers toward the leaf
        p, q = d.handle(open_deg, turn_deg); n = mul(d.leaf(open_deg)[1], d.face); m = d.middle(open_deg, turn_deg); along = sub(q, p) if thumb_side(H, sub(q, p), mul(n, -1)) else sub(p, q)
        return grip_on(H, m, along, mul(n, -1), d.bar, pivot_deg)
    def clearance(d, open_deg, point):                  # horizontal distance of a point from the leaf
        a = d.leaf(open_deg)[0]; v = (point[0]-d.hinge[0], 0, point[2]-d.hinge[2]); t = min(d.width, max(0, dot(v, a))); return length(sub(v, mul(a, t)))
def thumb_side(H, along, fingers):                      # is the palm DOWN when the thumb points along `along`?
    t = unit(along); f = unit(fingers); return dot(cross(t, f) if H.side == "r" else cross(f, t), UP) < 0
def stand(door, open_deg, turn_deg, H, arm_length, half_shoulder, shoulder_y, trunk, near, share=(.80, .90), bend=40):
    """Where the pelvis stands: the place nearest to `near` from which the shoulder of the working hand reaches the handle with share[0] to share[1] of the arm, sees it
    at most `bend` degrees beside the direction of the fingers (else the wrist breaks), and keeps the trunk off leaf and lever. Returns (place, direction of the chest) or None:
    then the hand must let go (rule USE-6). bend and share: no source, the wrist gate decides."""
    G = door.hand(H, open_deg, turn_deg); w = G["pos"]; best = None; s = 1 if H.side == "l" else -1; lever = door.things(open_deg, turn_deg)["lever"]; n = mul(door.leaf(open_deg)[1], door.face)
    for i in range(72):
        for k in range(5, 31):
            r = k*.03; p = (w[0]+r*math.sin(i*math.pi/36), 0, w[2]+r*math.cos(i*math.pi/36)); f = unit(sub((w[0], 0, w[2]), p)); left = cross(UP, f); sh = add(add(p, mul(left, s*half_shoulder)), (0, shoulder_y, 0)); q = length(sub(w, sh))/arm_length
            if not share[0] <= q <= share[1] or door.clearance(open_deg, p) < trunk+.05 or lever.gap((p[0], door.height, p[2])) < trunk+.03: continue
            d = sub(w, sh)
            if math.degrees(math.acos(max(-1, min(1, dot(unit((d[0], 0, d[2])), unit((G["fingers"][0], 0, G["fingers"][2]))))))) > bend: continue
            c = length(sub(p, near)); best = min(best or (9e9,), (c, p, f))
    return best and (best[1], best[2])
def way_through(door, full_deg, H, arm_length, half_shoulder, shoulder_y, trunk, near, step=5):
    """Places of the pelvis while the door opens: one for each `step` degrees, each the nearest to the one before, then rounded off.
    Returns (f(open_deg) -> (place, direction of the chest), angle at which the hand lets go)."""
    P = [stand(door, 0, 0, H, arm_length, half_shoulder, shoulder_y, trunk, near)]
    if not P[0]: raise ValueError("no place to stand: check height of the handle, arm length, side of the door")
    for a in range(step, full_deg+1, step):
        q = stand(door, a, 0, H, arm_length, half_shoulder, shoulder_y, trunk, P[-1][0])
        if not q: break
        P.append(q)
    end = (len(P)-1)*step
    def at(a):
        s = 0.0; p = f = (0, 0, 0)
        for k in range(-24, 25): i = min(len(P)-1.0001, max(0.0, a/step+k/8)); j = int(i); w = 1+math.cos(k*math.pi/25); s += w; p = add(p, mul(add(mul(P[j][0], 1-i+j), mul(P[j+1][0], i-j)), w)); f = add(f, mul(add(mul(P[j][1], 1-i+j), mul(P[j+1][1], i-j)), w))
        return mul(p, 1/s), unit(f)
    return at, end

class Wheel:
    """centre, radius of the rim (axis of the tube), tilt_deg between the wheel and the FLOOR, tube = half thickness of the rim. The driver looks along `forward`."""
    def __init__(w, centre, radius=.19, tilt_deg=73, tube=.015, forward=(0, 0, 1)):                # 0.38 m across: cars [H21]. tilt 69 to 78 [H19]. tube: measure your model
        w.c, w.r, w.tube = centre, radius, tube; t = math.radians(tilt_deg); w.right = unit(cross(forward, UP)); w.top = add(mul(UP, math.sin(t)), mul(forward, math.cos(t))); w.normal = sub(mul(UP, math.cos(t)), mul(forward, math.sin(t)))    # normal points to the driver
    def rim(w, clock_deg):                              # clock_deg: 0 top, 90 = 3 o'clock, seen by the driver
        a = math.radians(clock_deg); o = add(mul(w.top, math.cos(a)), mul(w.right, math.sin(a))); t = sub(mul(w.right, math.cos(a)), mul(w.top, math.sin(a))); return add(w.c, mul(o, w.r)), o, t        # point, outward, clockwise
    def hand(w, H, clock_deg, shoulder, pivot_deg=0.0):     # across the tube, fingers away from the forearm, palm on the outside of the rim
        p, o, t = w.rim(clock_deg); return grip_on(H, p, mul(t, -1) if H.side == "r" else t, sub(p, shoulder), w.tube, pivot_deg)
    def ring(w): return Ring(w.c, w.normal, w.r, w.tube)
STYLE = {"hand_to_hand": {"l": (225, None), "r": (135, None)},          # degrees of the clock at which a hand grips, for a turn to the RIGHT: 7:30 and 4:30 [H18]
         "hand_over_hand": {"l": (255, 390), "r": (-45, 105)}}          # left 8:30 over the top to 1:00, right reaches across, grips at 10:30, pulls to 3:30 [H18]
def wheel_hands(turn_deg, style, radius, hand_width=.0816, gap=.02):
    """turn_deg: angle of the wheel, + clockwise (a turn to the right). Returns {"l"/"r": (clock_deg, holds, lift share 0..1)}.
    It has no memory: the same angle of the wheel gives the same hands, so turning back is right by itself. At every angle at least one hand holds."""
    if turn_deg < 0: m = wheel_hands(-turn_deg, style, radius, hand_width, gap); return {"l": (-m["r"][0],)+m["r"][1:], "r": (-m["l"][0],)+m["l"][1:]}
    half = math.degrees(math.asin((hand_width+gap)/2/radius))                                      # so near to 12 or 6 o'clock can a hand come without touching the other
    if style == "hand_to_hand": L, R = (225, 360-half), (half, 135)
    else: L, R = STYLE[style]["l"], STYLE[style]["r"]
    sl, sr = L[1]-L[0], R[1]-R[0]; P = sl+sr; rest = 135 if style == "hand_to_hand" else 105; keep = 180-half-rest           # the right hand rides down with the wheel until it would leave its half
    def go(a, b, u, w0, w1): h = u*u*(3-2*u); return a+(b-a)*h+(u*(1-u)**2)*w0-(u*u*(1-u))*w1          # Hermite: leaves and arrives with the speed of the rim
    x = turn_deg % P; first = turn_deg < sl
    if x < sl:
        l = (L[0]+x, True, 0.0)
        if first and x <= keep: r = (rest+x, True, 0.0)
        elif first: u = (x-keep)/(sl-keep); r = (go(rest+keep, R[0], u, sl-keep, sl-keep), False, math.sin(math.pi*u)**2)
        else: u = x/sl; r = (go(R[1], R[0], u, sl, sl), False, math.sin(math.pi*u)**2)
    else: u = (x-sl)/sr; r = (R[0]+x-sl, True, 0.0); l = (go(L[1], L[0], u, sr, sr), False, math.sin(math.pi*u)**2)
    return {"l": l, "r": r}
def press(button, inward, depth, u):
    """Finger on a button: the tip moves on a line. button: point of its cap, inward: direction in which it goes. u 0 to 1: touch at 0.5, deepest at 0.75.
    Returns (place of the tip, travel of the cap). The cap never moves before the tip is on it."""
    down = depth*min_jerk((u-.5)/.25) if u < .75 else depth*(1-min_jerk((u-.75)/.25)); return add(button, mul(unit(inward), down if u >= .5 else -.05*(1-min_jerk(u/.5)))), max(0.0, down if u >= .5 else 0.0)
