"""Hands (chapter 15): frames, fingers that close until they touch, pinch, hold, reach. Metres, book axes (x left, y up, z forward).
A hand frame is a dict: pos (wrist), fingers (wrist to middle knuckle), palm (out of the palm, the side to which fingers close), thumb (to the
thumb side, across the palm). Right hand: thumb = cross(fingers, palm). Left hand: thumb = cross(palm, fingers)."""
import math
from measure import sub, add, mul, dot, cross, length, unit, rotate
FINGERS = ("index", "middle", "ring", "little"); DIGITS = ("thumb",) + FINGERS
BONES = {"thumb": (.0449, .0298, .0209), "index": (.0392, .0213, .0153), "middle": (.0436, .0258, .0162), "ring": (.0410, .0245, .0166), "little": (.0319, .0171, .0149)}   # [H2]. Thumb metacarpal: computed from [H3]
REST = {"index": (40, 50, 35), "middle": (42, 50, 38), "ring": (42, 50, 38), "little": (29, 42, 40)}                                                          # relaxed hand, table of UPPER-9 [U18]
THUMB_RATE = (28, 36, 24)                                                                                                                                  # relaxed thumb: CMC, MCP, IP [U18]
LIMIT = {"finger": (90, 110, 80), "thumb": (90, 61, 81)}       # largest flexion: fingers [H4] [H7], thumb MCP and IP [H4]. Thumb base 90: no source, it is the whole way from open to closed
GRIP = {10: {"index": (65.6, 105.5, 48.2), "middle": (75.9, 104.8, 64.8), "ring": (76.6, 110.5, 57.2), "little": (64.1, 93.0, 65.8)},                        # table 15-2 [H1]: base, middle, last joint
        60: {"index": (39.7, 48.0, 35.2), "middle": (46.3, 48.1, 34.5), "ring": (38.7, 48.7, 27.1), "little": (35.2, 32.8, 30.0)},
        120: {"index": (32.2, 24.2, 18.9), "middle": (22.9, 25.9, 20.0), "ring": (15.1, 24.7, 16.1), "little": (12.6, 15.2, 11.9)}}

class Hand:
    """Take every number from YOUR rig. The defaults are the example hand of this book: 186 mm long, 82 mm wide [H5]."""
    def __init__(self, side, bones=BONES, width=.0816, knuckle=.100, radius=.008, palm=.012):      # knuckle: wrist to middle knuckle = 186 mm minus the three bones [H2] [H5]. radius of a finger, palm = knuckle joint to skin: no source, measure your mesh
        self.seats, self.ways = {}, {}                  # found once: seats of round bars, ways into the hand
        self.side, self.bones, self.radius, self.palm_skin = side, bones, radius, palm; w = width/4
        self.base = {"index": (knuckle-.004, 0, 1.5*w), "middle": (knuckle, 0, .5*w), "ring": (knuckle-.006, 0, -.5*w), "little": (knuckle-.016, 0, -1.5*w), "thumb": (.028, .010, .026)}   # along fingers, palm, thumb. Thumb base level with the base of the index metacarpal, 67.8 mm behind its knuckle [H3]. The rest: no source, read it from the rig

def frame(side, pos, fingers, palm):                    # makes three clean axes. fingers wins, palm is made perpendicular
    f = unit(fingers); p = unit(sub(palm, mul(f, dot(palm, f)))); return {"pos": pos, "fingers": f, "palm": p, "thumb": cross(f, p) if side == "r" else cross(p, f)}
def world(F, q): return add(F["pos"], add(mul(F["fingers"], q[0]), add(mul(F["palm"], q[1]), mul(F["thumb"], q[2]))))            # point given in the hand
def local(F, p): d = sub(p, F["pos"]); return (dot(d, F["fingers"]), dot(d, F["palm"]), dot(d, F["thumb"]))

# ---- things to hold: gap(p) = distance of a point to the surface, negative inside
class Capsule:                                          # handle, stick, rim, bar. ends a and b
    def __init__(s, a, b, r): s.a, s.b, s.r = a, b, r
    def near(s, p): d = sub(s.b, s.a); t = min(1, max(0, dot(sub(p, s.a), d)/max(1e-12, dot(d, d)))); return add(s.a, mul(d, t))
    def gap(s, p): return length(sub(p, s.near(p)))-s.r
class Sphere:
    def __init__(s, c, r): s.c, s.r = c, r
    def gap(s, p): return length(sub(p, s.c))-s.r
class Box:                                              # c centre, x y z unit axes, half sizes
    def __init__(s, c, x, y, z, half): s.c, s.ax, s.h = c, (x, y, z), half
    def gap(s, p):
        d = sub(p, s.c); q = [abs(dot(d, a))-h for a, h in zip(s.ax, s.h)]; return math.sqrt(sum(max(x, 0)**2 for x in q))+min(max(q), 0)
class Ring:                                             # steering wheel, hoop: c centre, n axis, R to the middle of the tube, r half thickness of the tube
    def __init__(s, c, n, R, r): s.c, s.n, s.R, s.r = c, n, R, r
    def gap(s, p): d = sub(p, s.c); h = dot(d, s.n); return math.hypot(length(sub(d, mul(s.n, h)))-s.R, h)-s.r
def in_hand(F, s):                                      # a thing of the world, seen from the hand
    q = lambda p: local(F, p); v = lambda a: (dot(a, F["fingers"]), dot(a, F["palm"]), dot(a, F["thumb"]))
    return Capsule(q(s.a), q(s.b), s.r) if isinstance(s, Capsule) else Sphere(q(s.c), s.r) if isinstance(s, Sphere) else Ring(q(s.c), v(s.n), s.R, s.r) if isinstance(s, Ring) else Box(q(s.c), *map(v, s.ax), s.h)
def normal(shape, p, e=1e-5):                           # direction away from the surface at p
    return unit(tuple(shape.gap(add(p, d))-shape.gap(sub(p, d)) for d in ((e, 0, 0), (0, e, 0), (0, 0, e))))

def grip_angles(diameter_mm):                           # table 15-2, straight lines between the three measured diameters. Never used outside 10 to 120 mm
    d = min(120, max(10, diameter_mm)); a, b = (10, 60) if d <= 60 else (60, 120); t = (d-a)/(b-a)
    return {f: tuple(x+(y-x)*t for x, y in zip(GRIP[a][f], GRIP[b][f])) for f in FINGERS}

def chain(base, u, v, bones, angles):                   # four points of a digit. u: direction at angle 0, v: direction to which it closes
    p, a, out = base, 0.0, [base]
    for l, x in zip(bones, angles): a += math.radians(x); p = add(p, mul(add(mul(u, math.cos(a)), mul(v, math.sin(a))), l)); out.append(p)
    return out
def close_digit(base, u, v, bones, r, rate, limit, gap, start=(0, 0, 0), step=1.0):
    """All joints close together in the proportion `rate` until a bone touches. The joints before that bone stop, the others go on.
    gap(p): distance of a point to everything that can be touched. Returns (angles, touching bones). Rule HAND-5."""
    A = list(start); free = [0, 1, 2]; hit = []; top = max(rate)
    def clear(ang, bones_):
        P = chain(base, u, v, bones, ang); return min(gap(add(P[k], mul(sub(P[k+1], P[k]), s)))-r for k in bones_ for s in (.2, .4, .6, .8, 1.0))
    if clear(A, (0, 1, 2)) < 0: return A, None          # already inside: move the thing or open more
    while free:
        moved = lambda t: [min(limit[k], A[k]+rate[k]/top*t) if k in free else A[k] for k in range(3)]; t = 0.0
        while clear(moved(t+step), free) >= 0 and any(moved(t)[k] < limit[k] for k in free): t += step
        if all(moved(t)[k] >= limit[k] for k in free): A = moved(t); break
        lo, hi = t, t+step
        for _ in range(30): m = (lo+hi)/2; lo, hi = (m, hi) if clear(moved(m), free) >= 0 else (lo, m)
        A = moved(lo); k = min(free, key=lambda k: clear(moved(hi), (k,))); hit.append(k); free = [j for j in free if j > k]
    return A, hit

def spread_axis(F, deg): a = math.radians(deg); return add(mul(F["fingers"], math.cos(a)), mul(F["thumb"], math.sin(a)))      # + toward the thumb
def fingers_of(hand, F, pose):                          # pose: {digit: angles}, "thumb_uv": (u, v) in the hand, optional "spread": {finger: degrees}. Returns {digit: 4 world points}
    out = {f: chain(world(F, hand.base[f]), spread_axis(F, pose.get("spread", {}).get(f, 0)), F["palm"], hand.bones[f], pose[f]) for f in FINGERS}
    turn = lambda q: add(mul(F["fingers"], q[0]), add(mul(F["palm"], q[1]), mul(F["thumb"], q[2]))); u, v = pose["thumb_uv"]
    out["thumb"] = chain(world(F, hand.base["thumb"]), turn(u), turn(v), hand.bones["thumb"], pose["thumb"]); return out
def thumb_plane(hand, aim, open_deg):
    """The thumb closes in the plane through its base, the point `aim` (the pads that it opposes) and the direction out of the palm.
    open_deg: angle between the open thumb and the line to `aim`. All in the hand: (fingers, palm, thumb)."""
    w = unit(sub(aim, hand.base["thumb"])); e = unit(sub((0, 1, 0), mul(w, w[1]))); a = math.radians(open_deg)
    return add(mul(w, math.cos(a)), mul(e, math.sin(a))), sub(mul(w, math.sin(a)), mul(e, math.cos(a)))
def slant(hand): a, b = hand.base["index"], hand.base["little"]; return math.degrees(math.atan2(a[0]-b[0], a[2]-b[2]))      # a bar lies along the row of the knuckles, not square to the fingers
def seat(hand, diameter):
    """Centre of a round bar in the hand: the place where the fingers, bent like the measured ones of table 15-2, touch it best with all their bones
    (least squares) and the palm does not enter it. Computed once for each diameter."""
    key = round(diameter, 4)
    if key in hand.seats: return hand.seats[key]
    g = grip_angles(diameter*1000); R = diameter/2; k = math.tan(math.radians(slant(hand))); P = {f: chain(hand.base[f], (1, 0, 0), (0, 1, 0), hand.bones[f], g[f]) for f in FINGERS}
    def miss(x, y):
        s = 9*max(0, R+hand.palm_skin-y)**2
        for f in FINGERS:
            z = hand.base[f][2]; c = (x+k*z, y, z)
            for b in range(3): s += (Capsule(P[f][b], P[f][b+1], hand.radius).gap(c)-R)**2
        return s
    x, y, h = .085, R+hand.palm_skin, .016
    while h > 1e-5:
        n = min(((x+a*h, y+b*h) for a in (-1, 0, 1) for b in (-1, 0, 1)), key=lambda q: miss(*q)); h = h/2 if n == (x, y) else h; x, y = n
    hand.seats[key] = (x, y, 0.0); return hand.seats[key]
def power_grip(hand, shape, diameter, thumb_uv=None):
    """shape in HAND coordinates. Returns (pose, report). Fingers first, then the thumb against the thing and the fingers.
    thumb_uv: pose["thumb_uv"] of the first frame when the grip is solved again in later frames, so that the thumb keeps its plane."""
    rate = grip_angles(diameter*1000); pose = {}; touch = {}; r = hand.radius
    for f in FINGERS: pose[f], touch[f] = close_digit(hand.base[f], (1, 0, 0), (0, 1, 0), hand.bones[f], r, rate[f], LIMIT["finger"], shape.gap)
    P = {f: chain(hand.base[f], (1, 0, 0), (0, 1, 0), hand.bones[f], pose[f]) for f in FINGERS}
    links = [Capsule(P[f][k], P[f][k+1], r) for f in FINGERS for k in range(3)]; both = lambda p: min([shape.gap(p)]+[c.gap(p) for c in links])
    if thumb_uv: a, touch["thumb"] = close_digit(hand.base["thumb"], *thumb_uv, hand.bones["thumb"], r, THUMB_RATE, LIMIT["thumb"], both, start=(-40, 0, 0)); pose["thumb"], pose["thumb_uv"] = a, thumb_uv; return pose, touch
    return power_grip(hand, shape, diameter, thumb_on(hand, mul(add(P["index"][3], P["middle"][3]), .5), both)[1])
def thumb_on(hand, aim, gap):
    """Of all openings of the thumb takes the one whose closed tip comes nearest to `aim`. Nothing here is tuned: it is a search for a minimum."""
    best = None
    for o in range(20, 125, 5):
        u, v = thumb_plane(hand, aim, o); a, t = close_digit(hand.base["thumb"], u, v, hand.bones["thumb"], hand.radius, THUMB_RATE, LIMIT["thumb"], gap)
        if t: d = length(sub(chain(hand.base["thumb"], u, v, hand.bones["thumb"], a)[3], aim)); best = min(best or (9e9,), (d+any(x >= m for x, m in zip(a, LIMIT["thumb"])), a, (u, v), t))     # a joint at its limit is the last choice
    if not best: raise ValueError("the thumb finds nothing to touch: the thing is too large, too far from the palm, or not where you think")
    return best[1], best[2], best[3]
def rest_pose(hand):                                    # the relaxed hand [U18]
    P = [chain(hand.base[f], (1, 0, 0), (0, 1, 0), hand.bones[f], REST[f])[3] for f in ("index", "middle")]
    return dict(REST, thumb=THUMB_RATE, thumb_uv=thumb_plane(hand, mul(add(*P), .5), 42+28))                       # thumb 42 out of the palm, 28 closed
PAD = .5                                                # the pad of a finger tip: middle of the last bone
def pad(base, u, v, bones, angles):                     # (point on the bone behind the pad, direction out of the pad)
    P = chain(base, u, v, bones, angles); a = math.radians(sum(angles)); return add(P[2], mul(sub(P[3], P[2]), PAD)), add(mul(u, -math.sin(a)), mul(v, math.cos(a)))
def pinch(hand, width):
    """Thumb pad against index pad with a thing of `width` metres between them. Each pad may touch up to 45 degrees beside its middle (no source).
    Of all poses that do that it takes the one that leaves the relaxed hand and the middle of the pads least (smallest sum of squared degrees).
    Returns (pose, centre of the thing in the hand, direction index to thumb). Takes about 0.3 s: do it once for each thing, not in each frame."""
    best = None; B = hand.bones["thumb"]; root = hand.base["thumb"]; k = THUMB_RATE[2]/THUMB_RATE[1]
    bent = [(length(p), math.atan2(p[1], p[0]), m) for m in range(62) for p in [pad((0, 0, 0), (1, 0, 0), (0, 1, 0), B, (0, m, m*k))[0]]]      # the thumb alone: distance of its pad for each angle of its middle joint, at most 61 [H4]
    for a in range(0, 91, 3):
        for b in range(0, 106, 3):
            I = (a, b, .52*b); q, n = pad(hand.base["index"], (1, 0, 0), (0, 1, 0), hand.bones["index"], I)         # last joint 0.52 of the middle one [S13]
            for side in range(-45, 46, 9):
                g = rotate(n, (0, 0, 1), math.radians(side)); d = sub(add(q, mul(g, width+2*hand.radius)), root); D = length(d)
                if not bent[-1][0] <= D <= bent[0][0]: continue
                x = next(i for i in range(61) if bent[i+1][0] <= D); s = (bent[x][0]-D)/(bent[x][0]-bent[x+1][0]); m = x+s; t = bent[x][1]+(bent[x+1][1]-bent[x][1])*s
                w = mul(d, 1/D); e = sub(mul(g, -1), mul(w, -dot(g, w)))
                if length(e) < .05: continue
                e = unit(e); u = sub(mul(w, math.cos(t)), mul(e, math.sin(t))); v = add(mul(w, math.sin(t)), mul(e, math.cos(t)))
                face = angle_between(pad(root, u, v, B, (0, m, m*k))[1], mul(g, -1))
                if face > 45: continue
                cost = sum((x-y)**2 for x, y in zip(I+(m, m*k), REST["index"]+THUMB_RATE[1:]))+face**2+side**2
                if best is None or cost < best[0]: best = (cost, I, (0, m, m*k), (u, v), add(q, mul(g, width/2+hand.radius)), g, face, side)
    if best is None: raise ValueError("no pinch for this width")
    return dict({f: REST[f] for f in FINGERS}, index=best[1], thumb=best[2], thumb_uv=best[3]), best[4], best[5]
def finger_to(hand, finger, point):
    """Angles and spread that put the skin of the finger pad on `point` (in the hand): trigger, button, key, string. The last joint follows with 0.52 [S13].
    Returns (angles, spread_deg, error): error = metres between the skin of the pad and the point. More than 0.002: too far, too near or too far to the side, move the hand."""
    b = hand.base[finger]; d = sub(point, b); a = max(-20, min(20, math.degrees(math.atan2(d[2], d[0])))); s = math.radians(a); u = (math.cos(s), 0, math.sin(s)); x, y = dot(d, u), d[1]; best = None      # 20 degrees of spread: no source
    for m in range(0, 221):
        m = m/2; q, n = pad((0, 0, 0), (1, 0, 0), (0, 1, 0), hand.bones[finger], (0, m, .52*m)); q = add(q, mul(n, hand.radius)); k = max(-26, min(LIMIT["finger"][0], math.degrees(math.atan2(y, x)-math.atan2(q[1], q[0]))))
        q, n = pad(b, u, (0, 1, 0), hand.bones[finger], (k, m, .52*m)); e = length(sub(add(q, mul(n, hand.radius)), point))
        if best is None or e < best[0]: best = (e, m, k)
    return (best[2], best[1], .52*best[1]), a, best[0]
def angle_between(a, b): return math.degrees(math.atan2(length(cross(a, b)), dot(a, b)))

# ---- time
def follow(state, pose, dt, w=45.0, digits=("thumb",)):                    # when a grip is solved again in each frame its angles go to the new ones with a spring (TIME-3). state: {} at the start. w: no source
    for d in digits:
        for k in range(3):
            x, dx = state.get((d, k), (pose[d][k], 0.0)); a = x-pose[d][k]; b = dx+w*a; e = math.exp(-w*dt); state[d, k] = (pose[d][k]+(a+b*dt)*e, (dx-w*b*dt)*e)
    return dict(pose, **{d: tuple(state[d, k][0] for k in range(3)) for d in digits})
def min_jerk(u): u = min(1.0, max(0.0, u)); return u*u*u*(10-15*u+6*u*u)
def mix_pose(a, b, s):
    out = {f: tuple(x+(y-x)*s for x, y in zip(a[f], b[f])) for f in DIGITS}; u = unit(add(mul(a["thumb_uv"][0], 1-s), mul(b["thumb_uv"][0], s))); v = add(mul(a["thumb_uv"][1], 1-s), mul(b["thumb_uv"][1], s))
    out["thumb_uv"] = (u, unit(sub(v, mul(u, dot(u, v))))); return out
def mix_frame(side, A, B, s):                           # one turn about one axis, never through the three axes one by one
    ax = ("fingers", "palm", "thumb"); w = (0.0, 0.0, 0.0)
    for k in ax: w = add(w, cross(A[k], B[k]))
    c = (sum(dot(A[k], B[k]) for k in ax)-1)/2; a = math.atan2(length(w)/2, c); q = unit(w) if length(w) > 1e-9 else (0, 1, 0)
    return frame(side, add(mul(A["pos"], 1-s), mul(B["pos"], s)), rotate(A["fingers"], q, a*s), rotate(A["palm"], q, a*s))
def opening(hand, pose):                                # distance between the skin of thumb tip and index tip
    u, v = pose["thumb_uv"]; return length(sub(chain(hand.base["thumb"], u, v, hand.bones["thumb"], pose["thumb"])[3], chain(hand.base["index"], (1, 0, 0), (0, 1, 0), hand.bones["index"], pose["index"])[3]))-2*hand.radius
def open_pose(hand, pose, wide):
    """The hand before the grasp: the same pose with every joint opened in the same proportion until the opening is `wide`."""
    top = {f: max(max(pose[f]), 1) for f in DIGITS}
    def at(x): return dict({f: tuple(max(-20 if k == 0 else 0, a-x*max(a, .3*top[f])/top[f]) for k, a in enumerate(pose[f])) for f in FINGERS}, thumb=tuple(max(-60 if k == 0 else 0, a-x*r/36) for k, (a, r) in enumerate(zip(pose["thumb"], THUMB_RATE))), thumb_uv=pose["thumb_uv"])
    lo, hi = 0.0, 120.0
    if opening(hand, at(hi)) < wide: return at(hi)
    for _ in range(30): m = (lo+hi)/2; lo, hi = (m, hi) if opening(hand, at(m)) < wide else (lo, m)
    return at(hi)
WIDEST = .76                                            # share of the reach at which the hand is widest: 0.72 to 0.81 [U14]
EXTRA = .046                                            # m. Wider than the thing at that moment, quick grasp [U15]
def reach_time(way, width): return 1.75*(-.306+.297*math.log10(way*1000)+.00065*width*1000)      # s. Quick reach [U15] times 1.5 to 2 for calm people
def way_in(hand, grip, width, centre, solid=None):
    """How the thing gets into the open hand: straight, between thumb and finger tips. Tries all directions in steps of 5 degrees and takes the one with the most
    room. No room: the hand opens 10 mm more, then 10 mm less, and so on. solid: a second thing near the grip that the fingers must not hit (the leaf behind
    a lever), given in the hand at the held place. Returns (open pose, direction in the hand from the held place to the outside, length of the way)."""
    key = repr((sorted(grip.items()), round(width, 4), [round(c, 4) for c in centre], solid is not None))      # the first call decides: a way that changes during the reach is a jump
    if key in hand.ways: return hand.ways[key]
    r = width/2+hand.radius; top = None
    for more in (0, 1, -1, 2, -2, 3, -3, 4, 5, 6):
        wide = open_pose(hand, grip, width+EXTRA+.01*more); u, v = wide["thumb_uv"]; C = [chain(hand.base[f], (1, 0, 0), (0, 1, 0), hand.bones[f], wide[f]) for f in FINGERS]+[chain(hand.base["thumb"], u, v, hand.bones["thumb"], wide["thumb"])]
        links = [Capsule(q[k], q[k+1], r) for q in C for k in range(3)]; best = None
        for a in range(0, 181, 5):
            m = (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0); far = max(dot(sub(p, centre), m) for q in C for p in q)+r+hand.radius
            if far <= 0: continue
            way = [mul(m, far*x/12) for x in range(13)]; room = min(l.gap((centre[0]+w[0], centre[1]+w[1], min(max(centre[2], min(l.a[2], l.b[2])), max(l.a[2], l.b[2])))) for l in links for w in way)
            if solid and room > (best or (-9,))[0]: room = min(room, min(solid.gap(sub(p, w)) for q in C for p in q[1:] for w in way)-hand.radius)
            best = max(best or (-9,), (room, m, far))
        if top is None or best[0] > top[0]: top = best+(wide,)
        if best[0] >= .002: break
    hand.ways[key] = (top[3], top[1], top[2]); return hand.ways[key]
def reach(hand, start, end, pose0, grip, width, u, centre=None, solid=None):
    """u: share of the reach, 0 to 1. First beside the thing with the hand open, then in through the mouth of the hand (rule HAND-7).
    centre: centre of the thing in the hand when it is held (default: seat of a round bar). solid: see way_in. Returns (frame, pose)."""
    u = max(0.0, min(1.0, u)); wide, m, c = way_in(hand, grip, width, centre or seat(hand, width), solid); F = mix_frame(hand.side, start, end, min_jerk(min(1.0, u/.62)))     # 0.62 and 0.30: no source. They put the top of the speed where people have it [U14]
    beside = sub(end["pos"], mul(add(mul(end["fingers"], m[0]), mul(end["palm"], m[1])), c)); into = min_jerk((u-.30)/.62)
    F["pos"] = add(start["pos"], add(mul(sub(beside, start["pos"]), min_jerk(u/.62)), mul(sub(end["pos"], beside), into)))
    return F, mix_pose(pose0, wide, min_jerk(u/.45)) if u < WIDEST else mix_pose(wide, grip, min_jerk((u-WIDEST)/(1-WIDEST)))

# ---- the arm behind the hand
def wrist_angles(shoulder, elbow, F, bend=(0, -1, 0)):
    """(flexion: + to the palm, deviation: + to the thumb, forearm roll: 0 thumb up, + palm down). Degrees. Elbow bent 90 with the thumb toward the shoulder = 0."""
    d = unit(sub(F["pos"], elbow)); flex = math.degrees(math.atan2(-dot(d, F["palm"]), dot(d, F["fingers"])))
    dev = math.degrees(math.asin(max(-1, min(1, -dot(d, F["thumb"]))))); up = sub(shoulder, elbow); up = sub(up, mul(d, dot(up, d)))
    if length(up) < .02: up = mul(bend, -1); up = sub(up, mul(d, dot(up, d)))
    up = unit(up); t = unit(sub(F["thumb"], mul(d, dot(F["thumb"], d)))); inward = cross(up, d)                # up x forward = the character's left
    roll = math.degrees(math.atan2(dot(t, inward), dot(t, up))); return flex, dev, roll if F_is_right(F) else -roll
def F_is_right(F): return dot(cross(F["fingers"], F["palm"]), F["thumb"]) > 0
