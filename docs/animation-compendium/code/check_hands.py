"""The gate for hands. Usage: python3 check_hands.py hands.json      Exit code 0: no FAIL. 1: FAIL. 2: file not usable. The file: rule CHECK-7.
{ "fps": 60, "axes": {...as in check.py}, "finger_radius": 0.008, "palm_skin": 0.012,
  "frames": [ { "r": {"shoulder","elbow","wrist": [x,y,z], "thumb","index","middle","ring","little": [4 points: base, middle joint, last joint, tip]}, "l": {...},
                "things": {name: {"capsule": [a, b, r]} | {"sphere": [c, r]} | {"ring": [c, axis, R, r]} | {"box": [c, x, y, z, [hx, hy, hz]]}}, "marks": {name: [x,y,z]},
                "look": {"eye": [..], "at": [..]}, "trunk": [x,y,z], "camera": {"pos","forward","up"} }, ... ],
  "holds": [ {"hand": "r", "thing": "cup", "from": 40, "to": 160, "pivot": false} ],      frames, both included. marks[thing]: a point that is FIXED to the thing, in the middle of the grip
  "trunk_radius": 0.12, "view": {"fov": 90, "aspect": 1.78, "near": 0.05, "free": 2.0, "own": ["grip", "body"]} }      own: names of the things that belong to the weapon"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import *
from check import Report
from hand import Capsule, Sphere, Ring, Box, FINGERS, DIGITS, normal, wrist_angles
from view import screen
SKIN = .002                                             # m. Largest gap of a touch, largest swim of a grip, deepest finger in a thing (rule UPPER-9)
BEND = ((-26, 106), (-14, 114), (-6, 90))               # base, middle, last joint: extension [H7], flexion average + 2 SD [H4]
def segments(p1, q1, p2, q2):                           # distance of two line pieces
    best = 9e9
    a, b = p1, q1
    for _ in range(12):
        def near(p, u, v): d = sub(v, u); t = min(1, max(0, dot(sub(p, u), d)/max(1e-12, dot(d, d)))); return add(u, mul(d, t))
        x = mul(add(a, b), .5) if _ == 0 else x; y = near(x, p2, q2); x = near(y, p1, q1); best = min(best, length(sub(x, y)))
    return best
def check(M):
    R = Report(); ax = M["axes"]; c = lambda p: to_book(p, ax["left"], ax["up"], ax["forward"], ax["units_per_metre"]); d = lambda v: tuple(dot(v, ax[k]) for k in ("left", "up", "forward")); r = M["finger_radius"]; fps = M["fps"]; F = []; U = ax["units_per_metre"]
    def shape(s): k, v = next(iter(s.items())); return Capsule(c(v[0]), c(v[1]), v[2]) if k == "capsule" else Sphere(c(v[0]), v[1]) if k == "sphere" else Ring(c(v[0]), d(v[1]), v[2], v[3]) if k == "ring" else Box(c(v[0]), d(v[1]), d(v[2]), d(v[3]), v[4])
    try:
        for f in M["frames"]:
            F.append({"hands": {s: {**{k: c(f[s][k]) for k in ("shoulder", "elbow", "wrist")}, **{k: [c(p) for p in f[s][k]] for k in DIGITS}} for s in "lr" if s in f}, "things": {n: shape(s) for n, s in f.get("things", {}).items()}, "marks": {n: c(p) for n, p in f.get("marks", {}).items()}, "f": f})
        assert len(F) >= 5 and all(F[0]["hands"].keys() == x["hands"].keys() for x in F)
    except Exception as e: print("NOT USABLE:", type(e).__name__, e); return 2
    S = list(F[0]["hands"]); n = len(F); flat = lambda h: [h["elbow"], h["wrist"]]+[p for k in DIGITS for p in h[k]]
    bad = [i for i, f in enumerate(F) for s in S for p in flat(f["hands"][s]) if not all(math.isfinite(x) for x in p)]; R.add("GATE-31", "all numbers finite", not bad, f"{len(bad)} bad", "0", "TIME-1")
    if bad: return R.show()
    def axes(h, s): f = unit(sub(h["middle"][0], h["wrist"])); t = sub(h["index"][0], h["little"][0]); t = unit(sub(t, mul(f, dot(t, f)))); return f, cross(t, f) if s == "r" else cross(f, t), t
    A = [{s: axes(f["hands"][s], s) for s in S} for f in F]
    bones = lambda h: [length(sub(h["wrist"], h["elbow"])), length(sub(h["elbow"], h["shoulder"]))]+[length(sub(h[k][j+1], h[k][j])) for k in DIGITS for j in range(3)]+[length(sub(h[k][0], h["wrist"])) for k in DIGITS]
    w = max((abs(a/b-1), i, s) for s in S for i, f in enumerate(F) for a, b in zip(bones(f["hands"][s]), bones(F[0]["hands"][s]))); R.add("GATE-32", "bones of arm and hand keep their length", w[0] <= .01, f"{w[0]*100:.2f} % at frame {w[1]} {w[2]}", "<= 1 %", "RIG-3")
    worst = [(0, "ok")]; side = (0, 0, "-")
    for i, f in enumerate(F):
        for s in S:
            h = f["hands"][s]; fw, p, t = A[i][s]; n_ = cross(fw, p)
            for k in DIGITS:
                b = [unit(sub(h[k][j+1], h[k][j])) for j in range(3)]
                if k == "thumb": q = [angle_deg(b[0], b[1]), angle_deg(b[1], b[2])]; over = max(q[0]-89, q[1]-83); worst.append((over, f"frame {i} {s} thumb {q[0]:.0f}/{q[1]:.0f}")); continue
                q = [math.degrees(math.atan2(dot(b[0], p), dot(b[0], fw)))]+[math.copysign(angle_deg(b[j], b[j+1]), dot(cross(b[j], b[j+1]), n_)) for j in (0, 1)]
                worst.append((max(max(lo-x, x-hi) for x, (lo, hi) in zip(q, BEND)), f"frame {i} {s} {k} {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f}")); pl = cross(b[0], b[1])
                if length(pl) > .1: side = max(side, (abs(90-angle_deg(b[2], pl)), i, s+" "+k))
    w = max(worst); R.add("GATE-33", "fingers bend to the palm and inside their limits", w[0] <= .5, f"{max(0, w[0]):.0f} deg outside, {w[1]}" if w[0] > .5 else "inside", "base -26..106, middle -14..114, last -6..90, thumb 0..89 / 0..83", "HAND-3")
    R.add("GATE-33", "middle and last joint are hinges in one plane", side[0] <= 5, f"{side[0]:.1f} deg out of the plane, frame {side[1]} {side[2]}", "<= 5 deg", "HAND-3")
    deep = (0, 0, "-"); rub = (0, 0, "-")
    for i, f in enumerate(F):
        for s in S:
            h = f["hands"][s]; L = [(k, j, h[k][j], h[k][j+1]) for k in DIGITS for j in range(3)]
            for nm, T in f["things"].items():
                for k, j, a, b in L: deep = max(deep, (max(r-T.gap(add(a, mul(sub(b, a), x))) for x in (.25, .5, .75, 1)), i, f"{s} {k} bone {j+1} in {nm}"))
            for x in range(len(L)):
                for y in range(x+1, len(L)):
                    if L[x][0] != L[y][0] and not (L[x][0] == "thumb" and L[x][1] == 0): rub = max(rub, (2*r-segments(L[x][2], L[x][3], L[y][2], L[y][3]), i, f"{s} {L[x][0]} and {L[y][0]}"))
    R.add("GATE-34", "no finger inside a thing", deep[0] <= SKIN, f"{deep[0]*1000:.1f} mm, frame {deep[1]} {deep[2]}", "<= 2 mm", "HAND-5"); R.add("GATE-35", "fingers do not pass through each other", rub[0] <= SKIN, f"{rub[0]*1000:.1f} mm, frame {rub[1]} {rub[2]}", "<= 2 mm", "HAND-5")
    for H in M.get("holds", []):
        s, nm = H["hand"], H["thing"]; few = []; swim = (0, 0); lost = None; turn = 0; q0 = None
        for i in range(H["from"], H["to"]+1):
            h = F[i]["hands"][s]; T = F[i]["things"][nm]; who = set(); N = []
            for k in DIGITS:
                for j in range(3):
                    for x in (.25, .5, .75, 1):
                        p = add(h[k][j], mul(sub(h[k][j+1], h[k][j]), x))
                        if T.gap(p)-r <= SKIN: who.add(k); N.append(normal(T, p))
            for k in FINGERS:
                for x in (.6, .7, .8, .9, 1):
                    p = add(h["wrist"], mul(sub(h[k][0], h["wrist"]), x))
                    if T.gap(p)-M.get("palm_skin", .012) <= SKIN: who.add("palm"); N.append(normal(T, p))
            round_ = max([angle_deg(a, b) for a in N for b in N] or [0])
            if len(who) < 2 or round_ < 90: few.append((i, sorted(who), round(round_)))
            fw, p, t = A[i][s]; m = sub(F[i]["marks"][nm], h["wrist"]); q = (dot(m, fw), dot(m, p), dot(m, t)); q0 = q0 or q; swim = max(swim, (length(sub(q, q0)), i))
            if isinstance(T, Capsule): b = unit(sub(T.b, T.a)); b = (dot(b, fw), dot(b, p), dot(b, t)); lost = lost or b; turn = max(turn, min(angle_deg(b, lost), 180-angle_deg(b, lost)))
        R.add("GATE-36", f"{s} is closed round {nm}", not few, f"{len(few)} frames without" + (f", first {few[0]}" if few else ""), "two of palm and digits touch and push against each other: directions 90 deg apart or more", "HAND-6")
        R.add("GATE-37", f"{nm} does not swim in {s}", swim[0] <= SKIN and turn <= (60 if H.get("pivot") else 2), f"{swim[0]*1000:.1f} mm at frame {swim[1]}, turned {turn:.0f} deg", "<= 2 mm, <= 2 deg (60 when the hand may pivot on a bar)", "HAND-8")
        a = H["from"]; look = next((k for k in range(a, -1, -1) if "look" in F[k]["f"] and angle_deg(sub(c(F[k]["f"]["look"]["at"]), c(F[k]["f"]["look"]["eye"])), sub(F[k]["marks"][nm], c(F[k]["f"]["look"]["eye"]))) > 5), -1 if "look" in F[a]["f"] else None)
        if look is not None and a > 0: R.add("GATE-39", f"eyes are on {nm} before {s} takes it", (a-look-1)/fps >= .2, f"{(a-look-1)/fps:.2f} s before", ">= 0.2 s (people: 0.42)", "USE-1", warn=True)
        if a > .3*fps and not H.get("slides"): o = [length(sub(F[k]["hands"][s]["thumb"][3], F[k]["hands"][s]["index"][3])) for k in range(max(0, a-round(.7*fps)), a+1)]; R.add("GATE-40", f"{s} opens before it takes {nm}", max(o)-o[-1] >= .01, f"{(max(o)-o[-1])*1000:.0f} mm wider than at the touch", ">= 10 mm (people: 46 for small things)", "HAND-7", warn=True)
    lim = [(0, "ok")]; roll = [(0, 0, 0, "-")]
    for i, f in enumerate(F):
        for s in S:
            h = f["hands"][s]; fw, p, t = A[i][s]; x = wrist_angles(h["shoulder"], h["elbow"], {"pos": h["wrist"], "fingers": fw, "palm": p, "thumb": t}); e = angle_deg(sub(h["elbow"], h["shoulder"]), sub(h["wrist"], h["elbow"]))
            if e > 15: roll.append((max(x[2]-80, -88-x[2]), x[2], i, s))
            lim.append((max(x[0]-80, -70-x[0], x[1]-20, -30-x[1], x[2]-108 if e > 15 else 0, -131-x[2] if e > 15 else 0, e-166), f"frame {i} {s}: to the palm {x[0]:.0f}, to the thumb {x[1]:.0f}, palm down {x[2]:.0f}, elbow {e:.0f}"))
    w = max(lim); R.add("GATE-38", "wrist, forearm and elbow inside their limits", w[0] <= 5, w[1] if w[0] > 0 else "inside", "palm -70..80, thumb -30..20, palm down -131..108 (single persons), elbow 0..166, 5 deg allowed", "USE-3"); w = max(roll)
    R.add("GATE-38", "forearm does not twist farther than most people can", w[0] <= 5, f"palm down {w[1]:.0f}, frame {w[2]} {w[3]}", "-88..80, 5 deg allowed", "USE-3", warn=True)
    pop = (0, 0, "-")
    for s in S:
        nms = ["elbow", "wrist"]+[k+str(j+1) for k in DIGITS for j in range(4)]; Q = [flat(f["hands"][s]) for f in F]
        for j, nm in enumerate(nms):
            a = [length(sub(add(Q[i-1][j], Q[i+1][j]), mul(Q[i][j], 2)))*fps for i in range(1, n-1)]
            for i in range(2, len(a)-2):
                near = max(a[max(0, i-6):i-1]+a[i+2:i+7]+[.02])
                if a[i] > 5*near and a[i] > .5: pop = max(pop, (a[i], i+1, s+" "+nm))
    R.add("GATE-41", "no pops in arm and fingers", pop[0] == 0, f"{pop[0]:.1f} m/s in one frame, frame {pop[1]} {pop[2]}" if pop[0] else "none", "no speed change above 0.5 m/s in one frame that is 5 times larger than around it", "TIME-4")
    if any("trunk" in f["f"] for f in F):
        w = min((T.gap(c(f["f"]["trunk"]))-M["trunk_radius"], i, nm) for i, f in enumerate(F) if "trunk" in f["f"] for nm, T in f["things"].items()); R.add("GATE-42", "the body is not inside a thing", w[0] >= -SKIN, f"{w[0]*1000:.0f} mm away, frame {w[1]} {w[2]}", ">= 0", "USE-5")
    if "view" in M:
        V = M["view"]; cover = None; near = (9e9, 0, "-"); root = (0, 0, "-"); seen = 0
        for i, f in enumerate(F):
            K = f["f"]["camera"]; e, z, y = c(K["pos"]), d(K["forward"]), d(K["up"]); x = cross(z, y); to = lambda p: (dot(sub(p, e), x), dot(sub(p, e), y), dot(sub(p, e), z)); pts = [(s, p) for s in S for p in flat(f["hands"][s])]
            for nm, T in f["things"].items(): pts += [(nm, p) for p in ([T.a, T.b] if isinstance(T, Capsule) else [T.c])]
            hit = False
            for nm, p in pts:
                q = to(p); on = screen(q, V["fov"], V["aspect"])
                if on and max(map(abs, on)) <= 1: near = min(near, (q[2], i, nm)); hit = hit or nm in S
            seen += hit
            if not cover and i % 2 == 0 and not V.get("aiming"):                                        # five rays: the middle of the picture and four beside it
                own = [(nm, T) for nm, T in f["things"].items() if nm in V["own"]]+[(s+" "+k, Capsule(h[k][j], h[k][j+1], r)) for s, h in f["hands"].items() for k in DIGITS for j in range(3)]+[(s+" arm", Capsule(h["elbow"], h["wrist"], .04)) for s, h in f["hands"].items()]
                for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    k = math.tan(math.radians(V["free"])); ray = unit(add(z, add(mul(x, a*k), mul(y, b*k)))); go = V["near"]
                    while go < 2 and not cover:
                        g, nm = min((T.gap(add(e, mul(ray, go))), nm) for nm, T in own)
                        if g < .001: cover = (i, nm)
                        go += max(g, .002)
            for s in S: on = screen(to(f["hands"][s]["shoulder"]), V["fov"], V["aspect"]); root = max(root, (int(bool(on) and max(map(abs, on)) <= 1), i, s))
        if not V.get("aiming"): R.add("GATE-43", "nothing covers the aim point", not cover, "covered at frame %d by %s" % cover if cover else "free", f"free up to {V['free']} deg from the centre", "VIEW-4")
        R.add("GATE-44", "the near plane cuts nothing", near[0] > V["near"]+r, f"{near[0]*1000:.0f} mm, frame {near[1]} {near[2]}", f"> {1000*(V['near']+r):.0f} mm", "VIEW-6"); R.add("GATE-45", "the end of the arm is never seen", root[0] == 0, "seen at frame %d %s" % root[1:] if root[0] else "never", "never", "VIEW-5")
    return R.show()
if __name__ == "__main__": sys.exit(check(json.load(open(sys.argv[1]))))
