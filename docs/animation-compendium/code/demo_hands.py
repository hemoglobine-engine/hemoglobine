"""Five motions of hands. Usage: python3 demo_hands.py cup|pull|push|wheel|wheel2|gun out.json      then: python3 check_hands.py out.json
Only the arms and the trunk are here. The legs come from walk.py: feet step so that the pelvis can be where these programs put it (FEET-10)."""
import json, math, sys
from measure import *
from hand import *
from use import Door, Wheel, arm, best_hold, grip_on, way_through, wheel_hands
from view import Lag, bob, idle, kick, total
UPPER, FORE, HALF, FPS = .325, .255, .166, 60           # the example body of demo.py
SIDE = {"l": 1, "r": -1}
def shoulders(p, facing, y): left = cross((0, 1, 0), facing); return {s: add((p[0], y, p[2]), mul(left, SIDE[s]*HALF)) for s in "lr"}
def record(H, F, pose, sh, el): return {"shoulder": sh, "elbow": el, "wrist": F["pos"], **fingers_of(H, F, pose)}
def spec(s): return {"capsule": [s.a, s.b, s.r]} if isinstance(s, Capsule) else {"sphere": [s.c, s.r]} if isinstance(s, Sphere) else {"ring": [s.c, s.n, s.R, s.r]} if isinstance(s, Ring) else {"box": [s.c, *s.ax, s.h]}
def pack(frames, holds, **more): return {"fps": FPS, "axes": {"left": [1, 0, 0], "up": [0, 1, 0], "forward": [0, 0, 1], "units_per_metre": 1}, "finger_radius": .008, "palm_skin": .012, "frames": frames, "holds": holds, **more}
def relaxed(H, sh, facing=(0, 0, 1)):                   # elbow bent, thumb up, hand beside the belly
    out = mul(cross((0, 1, 0), facing), SIDE[H.side]); return frame(H.side, add(sh, add(mul(out, .08), add((0, -.36, 0), mul(facing, .08)))), add(facing, (0, -.1, 0)), mul(out, -1))
def leave(H, F, rest, grip, wide, P0, width, u, solid=None): return reach(H, rest, F, P0, grip, width, 1-u, None, solid)[0], mix_pose(wide, P0, min_jerk((u-.45)/.55))      # the way in, backwards. The fingers are open already

def cup():
    H = Hand("r"); sh = shoulders((0, 0, 0), (0, 0, 1), 1.40); r = .0315; rest = relaxed(H, sh["r"]); eye = (0, 1.62, .08); P0 = rest_pose(H); out = []; table = 1.0
    tilt = [0.0]; place = lambda m: grip_on(H, m, (0, 1, 0), sub(m, sh["r"]), r, tilt[0]); body = lambda m: Capsule((m[0], m[1]-.06+r, m[2]), (m[0], m[1]+.04-r, m[2]), r)
    A, C = (-.16, table+.06, .36), (.12, table+.06, .34); tilt[0] = best_hold([lambda _, v, m=m: grip_on(H, m, (0, 1, 0), sub(m, sh["r"]), r, v) for m in (A, C)], [sh["r"]]*2, UPPER, FORE, "r")[1]; FA, FC = place(A), place(C); grip, _ = power_grip(H, in_hand(FA, body(A)), 2*r); T = reach_time(length(sub(FA["pos"], rest["pos"])), 2*r); wide = way_in(H, grip, 2*r, seat(H, 2*r))[0]; carry, let = 1.32, .25      # carry time [U14]. Letting go as long as closing: no source
    last = [None]
    def add_frame(F, pose, m, look):
        G, e, err, w, last[0] = arm(sh["r"], lambda v: F, UPPER, FORE, "r", last=last[0]); out.append({"r": record(H, G, pose, sh["r"], e), "things": {"cup": spec(body(m)), "table": {"box": [(0, table-.02, .50), (1, 0, 0), (0, 1, 0), (0, 0, 1), (.6, .02, .20)]}}, "marks": {"cup": m}, "look": {"eye": eye, "at": look}})
    for i in range(round(.2*FPS)): add_frame(rest, P0, A, A)
    n = round(T*FPS)
    for i in range(1, n+1): add_frame(*reach(H, rest, FA, P0, grip, 2*r, i/n), A, A)
    a = len(out)-1; n = round(carry*FPS)
    for i in range(1, n+1): s = min_jerk((i/n)**.8); m = add(add(A, mul(sub(C, A), s)), (0, .06*16*s*s*(1-s)**2, 0)); add_frame(place(m), grip, m, A if i/FPS < .11 else C)      # the eyes leave 0.11 s after the start of the carry [H15]
    b = len(out)-1; n = round(let*FPS)
    for i in range(1, n+1): add_frame(FC, mix_pose(grip, wide, min_jerk(i/n)), C, C)
    n = round(T*FPS)
    for i in range(1, n+1): add_frame(*leave(H, FC, rest, grip, wide, P0, 2*r, i/n), C, (0, 1.5, 3))
    return pack(out, [{"hand": "r", "thing": "cup", "from": a, "to": b}])

def door(kind):
    H = Hand("r"); pull = kind == "pull"; D = Door((.43, 0, 0), (-1, 0, 0), (0, 0, -1 if pull else 1), 1 if pull else -1); y = 1.40; P0 = rest_pose(H); out = []; last = [None]
    way, full = way_through(D, 60, H, UPPER+FORE, HALF, y, .12, (-.1, 0, -.6)); p0, f0 = way(0); p1, f1 = way(full); right = lambda f: cross(f, (0, 1, 0)); S = lambda a: shoulders(*way(a), y)["r"]
    hold = best_hold([lambda _, v, q=q: D.hand(H, *q, v) for q in ((0, 0), (0, 45), (full/2, 0), (full, 0))], [S(0), S(0), S(full/2), S(full)], UPPER, FORE, "r")[1]
    def add_frame(p, f, turn, a, F=None, pose=None):
        sh = shoulders(p, f, y)["r"]; F = F or D.hand(H, a, turn, hold); G, e, err, w, last[0] = arm(sh, lambda v: F, UPPER, FORE, "r", mul(f, -1), right(f), last=last[0]); m = D.middle(a, turn)
        out.append({"r": record(H, G, pose or grip, sh, e), "things": {k: spec(v) for k, v in D.things(a, turn).items()}, "marks": {"lever": m}, "look": {"eye": add(p, (0, 1.62, 0)), "at": m if len(out) < look else (0, 1.5, 3)}, "trunk": add(p, (0, 1.0, 0))})
    F1 = D.hand(H, 0, 0, hold); grip = power_grip(H, in_hand(F1, D.things(0, 0)["lever"]), 2*D.bar)[0]; r0 = relaxed(H, S(0), f0); T = reach_time(length(sub(F1["pos"], r0["pos"])), 2*D.bar); n = round(T*FPS); k = round(.2*FPS); look = k+n+7
    for i in range(k): add_frame(p0, f0, 0, 0, r0, P0)
    for i in range(1, n+1): F, pose = reach(H, r0, F1, P0, grip, 2*D.bar, i/n, None, in_hand(F1, D.things(0, 0)["leaf"])); add_frame(p0, f0, 0, 0, F, pose)
    a0 = len(out)-1; n = round(.5*FPS)                                                                        # turning a handle one way: 0.5 +- 0.2 s [H16]
    for i in range(1, n+1): add_frame(p0, f0, 45*min_jerk(i/n), 0)                                            # 45 degrees of a lever: measure your model
    n = round(1.5*FPS)                                                                                        # hand way 0.8 m: carry time for 0.6 to 1.07 m is 1.32 to 1.68 s [U14]
    for i in range(1, n+1): s = min_jerk(i/n); add_frame(*way(full*s), 45*(1-min_jerk((full*s-5)/20)), full*s)
    b0 = len(out)-1; G = D.hand(H, full, 0, hold); leaf = in_hand(G, D.things(full, 0)["leaf"]); wide = way_in(H, grip, 2*D.bar, seat(H, 2*D.bar), leaf)[0]; n = round(.25*FPS)      # the leaf counts on the way out too
    for i in range(1, n+1): add_frame(p1, f1, 0, full, G, mix_pose(grip, wide, min_jerk(i/n)))
    r1 = relaxed(H, S(full), f1); n = round(T*FPS)
    for i in range(1, n+1): add_frame(p1, f1, 0, full, *leave(H, G, r1, grip, wide, P0, 2*D.bar, i/n, leaf))
    return pack(out, [{"hand": "r", "thing": "lever", "from": a0, "to": b0}], trunk_radius=.12)

def wheel(style, rate=180, turn=420):                   # 180 degrees per second: measured for hand over hand [H19]
    H = {s: Hand(s) for s in "lr"}; W = Wheel((0, 1.20, .46)); sh = shoulders((0, 0, 0), (0, 0, 1), 1.40); ring = W.ring(); uv = {}; soft = {}; last = {}; out_of = {}; out = []; hold = []; now = {}; ang = 0.0; t = 0.0; up = .4; T = turn/rate+up
    speed = lambda t: rate*min_jerk(t/up)*min_jerk((T-t)/up)
    while t < T+.2:
        m = wheel_hands(ang, style, W.r); f = {"things": {"rim": spec(ring)}, "marks": {}}; i = len(out)
        for s in "lr":
            clock, holds, u = m[s]; h = H[s]; loose = min_jerk(u/.2) if u < .5 else min_jerk((1-u)/.2); off = min_jerk((u-.12)/.3) if u < .5 else min_jerk((.88-u)/.3)
            over = style == "hand_over_hand"
            def make(v): G = W.hand(h, clock, sh[s], v); return dict(G, pos=sub(G["pos"], mul(add(mul(G["fingers"], out_of[s][1][0]), mul(G["palm"], out_of[s][1][1])), out_of[s][2]*off))) if over and off > 0 else G
            G, e, err, w, last[s] = arm(sh[s], make, UPPER, FORE, s, pivot=30, last=last.get(s)); pose, _ = power_grip(h, in_hand(W.hand(h, clock, sh[s], last[s][1]), ring), 2*W.tube, uv.get(s)); uv.setdefault(s, pose["thumb_uv"]); pose = follow(soft.setdefault(s, {}), follow(soft[s], pose, 1/FPS, 90, FINGERS), 1/FPS)
            if s not in out_of: out_of[s] = way_in(h, pose, 2*W.tube, seat(h, 2*W.tube))
            if u: pose = mix_pose(pose, out_of[s][0] if over else open_pose(h, pose, opening(h, pose)+.012), loose)      # hand to hand the fingers only loosen and slide on the rim
            f[s] = record(h, G, pose, sh[s], e)
            if holds and s not in now: now[s] = i
            if not holds and s in now: hold.append({"hand": s, "from": now.pop(s), "to": i-1})
            f["marks"]["rim_"+s] = W.rim(clock)[0]; f["things"]["rim_"+s] = f["things"]["rim"]
        out.append(f); ang += speed(t)/FPS; t += 1/FPS
    hold += [{"hand": s, "from": a, "to": len(out)-1} for s, a in now.items()]
    return pack(out, [dict(h, thing="rim_"+h["hand"], pivot=True, slides=True) for h in hold if h["to"] > h["from"]])

def gun(speed=1.3, stride=1.36):
    """Weapon in the camera: walk, turn the view, land, shoot twice. The weapon moves, both hands are its children."""
    H = {s: Hand(s) for s in "lr"}; g, fo = .018, .022; base = (.11, -.22, .34); out = []; lag = Lag(); eye = (0.0, 1.62, 0.0); sh = shoulders((0, 0, -.06), unit((-math.sin(math.radians(35)), 0, math.cos(math.radians(35)))), 1.40); pose = {}; Z = {}; last = {}
    R = lambda p, y, x, z: rotate(rotate(rotate(p, (0, 0, 1), math.radians(z)), (1, 0, 0), math.radians(-x)), (0, 1, 0), math.radians(-y))      # roll, pitch up, yaw to the right
    parts = {"grip": ((0, .035, -.01), (0, -.075, -.045), g), "fore": ((0, .02, .17), (0, -.09, .15), fo)}
    for i in range(round(3.5*FPS)):
        t = i/FPS; yaw = 60*min_jerk((t-1.0)/.6); fwd = (math.sin(math.radians(yaw)), 0, math.cos(math.radians(yaw))); o = total(bob(speed, t*speed/stride), idle(t, speed), lag.step(fwd, (fwd[2], 0, -fwd[0]), (0, 1, 0), 0, 1/FPS))
        k = kick(t-2.2, 1)+kick(t-2.4, 1); o = total(o, {"forward": -.02*k, "pitch": 2*k})                    # 20 mm back, 2 degrees up: choice of the designer, no source
        C = add(eye, (-(base[0]+o["right"]), base[1]+o["up"], base[2]+o["forward"])); W = lambda p: add(C, R(p, o["yaw"], o["pitch"], o["roll"])); things = {k_: Capsule(W(a), W(b), r) for k_, (a, b, r) in parts.items()}
        things["body"] = Box(W((0, .065, .06)), R((1, 0, 0), o["yaw"], o["pitch"], o["roll"]), R((0, 1, 0), o["yaw"], o["pitch"], o["roll"]), R((0, 0, 1), o["yaw"], o["pitch"], o["roll"]), (.018, .028, .07)); f = {"things": {k_: spec(s) for k_, s in things.items()}, "marks": {}, "camera": {"pos": eye, "forward": (0, 0, 1), "up": (0, 1, 0)}}
        for s, nm, along, fingers in (("r", "grip", (0, .11, .035), (0, -.25, 1)), ("l", "fore", (0, .11, .02), (-.5, 0, 1))):
            q = add(mul(parts[nm][0], .5), mul(parts[nm][1], .5)); m = W(q); r = parts[nm][2]; al = R(along, o["yaw"], o["pitch"], o["roll"]); fi = R(fingers, o["yaw"], o["pitch"], o["roll"]); make = lambda a, v: grip_on(H[s], m, al, rotate(fi, unit(al), math.radians(a)), r, v)
            if s not in Z: Z[s] = best_hold([make], [sh[s]], UPPER, FORE, s, pivot=30, rolls=range(-90, 91, 15) if s == "l" else (0,))        # chosen once and then kept: a held weapon does not turn in the hand
            G, e, err, w, last[s] = arm(sh[s], lambda v: make(*Z[s]), UPPER, FORE, s, last=last.get(s))
            if s not in pose:
                pose[s], _ = power_grip(H[s], in_hand(G, things[nm]), 2*r)
                if s == "r": pose[s]["index"] = tuple(close_digit(H[s].base["index"], (1, 0, 0), (0, 1, 0), H[s].bones["index"], .008, (1, 1, .52), LIMIT["finger"], in_hand(G, things["body"]).gap, start=(-20, 0, 0))[0])      # finger straight beside the trigger, on the body of the weapon
            f[s] = record(H[s], G, pose[s], sh[s], e); f["marks"][nm] = m
        out.append(f)
    return pack(out, [{"hand": s, "thing": n, "from": 0, "to": len(out)-1} for s, n in (("r", "grip"), ("l", "fore"))], view={"fov": 90, "aspect": 16/9, "near": .05, "free": 2.0, "own": ["grip", "fore", "body"]})
KINDS = {"cup": cup, "pull": lambda: door("pull"), "push": lambda: door("push"), "wheel": lambda: wheel("hand_to_hand"), "wheel2": lambda: wheel("hand_over_hand"), "gun": gun}
if __name__ == "__main__": json.dump(KINDS[sys.argv[1]](), open(sys.argv[2], "w"))
