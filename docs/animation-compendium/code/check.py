"""The gate. Usage:  python3 check.py motion.json        Exit code 0: every gate passed. 1: at least one FAIL. 2: the file is not usable.

motion.json (positions in ENGINE axes, any unit):
{ "kind": "walk" | "run" | "stand" | "jump" | "action",
  "fps": 60, "loop": false,
  "axes": {"left": [1,0,0], "up": [0,1,0], "forward": [0,0,1], "units_per_metre": 1},     # chapter 01, table 1.2
  "travel": "forward" | "backward" | "side" | "none",                                       # optional, default forward for walk and run
  "ground": 0.0,                         # height of a flat floor in book metres, or a list per frame {"heel_l": 0.0, ...} for other ground
  "radii": {"trunk": 0.13, "forearm": 0.04, "shank": 0.05},                                 # optional, metres: turns on gate 14
  "rest":   {joint: [x,y,z], ...},       # rest pose
  "frames": [{joint: [x,y,z], ...}, ...] }
Joints: pelvis spine chest head, and with _l and _r: hip knee ankle heel ball toe shoulder elbow wrist. heel, ball, toe are points on the SOLE.
"pelvis" is the point between the hip joints. Left is the character's own left."""
import json, math, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import *
SIDES = [a+"_"+s for s in "lr" for a in ("hip", "knee", "ankle", "heel", "ball", "toe", "shoulder", "elbow", "wrist")]
JOINTS = ["pelvis", "spine", "chest", "head"] + SIDES
TOUCH = 0.005      # m. A sole point this close to the ground counts as touching (5 mm: tolerance of PhysDiff)
SLIP = 0.005       # m. Largest travel of a touching point in one contact. Recorded feet: ball 0.9 to 2.3 mm, heel 3.3 to 6.6 mm. Visible: below 21 mm
G = 9.81
TABLES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tables", "human.json")))

class Report:
    def __init__(self): self.rows = []
    def add(self, gate, name, ok, value, limit, rule, warn=False): self.rows.append((gate, name, "PASS" if ok else "WARN" if warn else "FAIL", value, limit, rule))
    def show(self):
        for g, n, r, v, l, rule in self.rows: print(f"{r}  {g}  {n}: {v}   must be: {l}" + ("" if r == "PASS" else f"   -> read rule {rule}"))
        bad = sum(r[2] == "FAIL" for r in self.rows); print(f"{len(self.rows)} gates, {bad} FAIL, {sum(r[2] == 'WARN' for r in self.rows)} WARN"); return 1 if bad else 0

def runs(flags):                                        # [(first, last)] of each run of True
    out, start = [], None
    for i, f in enumerate(list(flags)+[False]):
        if f and start is None: start = i
        if not f and start is not None: out.append((start, i-1)); start = None
    return out

def contacts(h):
    """[(first, last)] of each contact of one sole point. h: height above the ground per frame. The point touches while it is within TOUCH of the
    ground. The frames in which it still comes down or already lifts off (more than 1 mm above its lowest height of this contact) do not count."""
    out = []
    for a, b in runs([x <= TOUCH for x in h]):
        low = max(0.0, min(h[a:b+1]))+0.001
        while h[a] > low: a += 1
        while h[b] > low: b -= 1
        out.append((a, b))
    return out

def check(M):
    R = Report(); ax = M["axes"]; conv = lambda p: to_book(p, ax["left"], ax["up"], ax["forward"], ax["units_per_metre"])
    missing = [j for j in JOINTS if j not in M["rest"] or any(j not in f for f in M["frames"])]
    if missing or len(M["frames"]) < 5: print("NOT USABLE. missing joints:", missing, " frames:", len(M["frames"])); return 2
    F = [{j: conv(f[j]) for j in JOINTS} for f in M["frames"]]; Z = {j: conv(M["rest"][j]) for j in JOINTS}; n = len(F); fps = M["fps"]; kind = M["kind"]
    bad = [(i, j) for i, f in enumerate(F) for j in JOINTS if not all(math.isfinite(x) for x in f[j])]
    R.add("GATE-01", "all numbers finite", not bad, f"{len(bad)} bad" + (f", first: frame {bad[0][0]} {bad[0][1]}" if bad else ""), "0 bad", "TIME-1")
    if bad: return R.show()
    H = Z["head"][1]-min(Z[j][1] for j in ("heel_l", "ball_l", "toe_l")); L = sum(length(sub(Z["hip_"+s], Z["knee_"+s]))+length(sub(Z["knee_"+s], Z["ankle_"+s]))+Z["ankle_"+s][1]-Z["heel_"+s][1] for s in "lr")/2
    ground = lambda i, j: (M.get("ground", 0.0) if not isinstance(M.get("ground", 0.0), list) else M["ground"][i][j])
    # GATE-02 axes and sides, rest pose
    c = [("head above ankles", Z["head"][1]-Z["ankle_l"][1] > 0), ("left hand on the left", Z["wrist_l"][0]-Z["wrist_r"][0] > 0), ("toes in front of heels", Z["toe_l"][2]-Z["heel_l"][2] > 0), ("height 0.5 to 3 m", 0.5 < H < 3)]
    R.add("GATE-02", "axes, sides, units", all(k for _, k in c), "ok" if all(k for _, k in c) else "wrong: "+", ".join(t for t, k in c if not k), "all true", "AXES-1 to AXES-4")
    # GATE-03 rigid bones
    worst = max(((abs(length(sub(f[a], f[b]))/length(sub(Z[a], Z[b]))-1), i, a+"-"+b) for i, f in enumerate(F) for s in "lr" for a, b in (("hip_"+s, "knee_"+s), ("knee_"+s, "ankle_"+s), ("shoulder_"+s, "elbow_"+s), ("elbow_"+s, "wrist_"+s), ("ankle_"+s, "ball_"+s), ("heel_"+s, "ball_"+s))))
    R.add("GATE-03", "bones keep their length", worst[0] <= 0.01, f"{worst[0]*100:.2f} % at frame {worst[1]} {worst[2]}", "<= 1 %", "RIG-3")
    # GATE-04 ground
    low = min((f[k+"_"+s][1]-ground(i, k+"_"+s), i, k+"_"+s) for i, f in enumerate(F) for s in "lr" for k in ("heel", "ball", "toe"))
    R.add("GATE-04", "sole not under the ground", low[0] >= -0.01*H, f"{low[0]*1000:.1f} mm at frame {low[1]} {low[2]}", f">= {-10*H:.1f} mm", "FEET-4")
    # GATE-05 slip of every touching sole point
    # the last 5 % of the stride of a toe contact is the peel-off: recorded toes travel up to 30 mm there while they are less than 2 mm up
    slip = (0.0, 0, "-"); peel = (0.0, 0, "-"); touch = {}; first = {s: [a for a, b in contacts([min(f[k+"_"+s][1]-ground(i, k+"_"+s) for k in ("heel", "ball", "toe")) for i, f in enumerate(F)])] for s in "lr"}
    strides = [b-a for s in "lr" for a, b in zip(first[s], first[s][1:])]; cut = math.ceil(0.05*(st.mean(strides) if strides else fps))
    for s in "lr":
        for k in ("heel", "ball", "toe"):
            j = k+"_"+s; C = contacts([f[j][1]-ground(i, j) for i, f in enumerate(F)]); touch[j] = [any(a <= i <= b for a, b in C) for i in range(n)]
            for a, b in C:
                e = max(a, b-cut) if k == "toe" and b < n-1 else b; go = lambda i: math.hypot(F[i][j][0]-F[a][j][0], F[i][j][2]-F[a][j][2])
                slip = max(slip, (max(go(i) for i in range(a, e+1)), a, j)); peel = max(peel, (max(go(i) for i in range(a, b+1)), a, j))
    if kind != "action" or M.get("feet_planted", True): R.add("GATE-05", "touching foot does not slide", slip[0] <= SLIP, f"{slip[0]*1000:.1f} mm, contact from frame {slip[1]}, {slip[2]}", "<= 5 mm", "FEET-1"); far = max(0.030, 0.03*math.hypot(F[-1]["pelvis"][0]-F[0]["pelvis"][0], F[-1]["pelvis"][2]-F[0]["pelvis"][2])/(n-1)*st.mean(strides)) if strides else 0.030
    if kind != "action" or M.get("feet_planted", True): R.add("GATE-05", "toe peel-off is short", peel[0] <= far, f"{peel[0]*1000:.1f} mm, contact from frame {peel[1]}, {peel[2]}", f"<= {far*1000:.0f} mm (3 % of the stride)", "FEET-1")
    down = {s: [any(touch[k+"_"+s][i] for k in ("heel", "ball", "toe")) for i in range(n)] for s in "lr"}; air = [not(down["l"][i] or down["r"][i]) for i in range(n)]
    # GATE-06 support or free fall
    if kind in ("walk", "stand"): R.add("GATE-06", "a foot is always on the ground", sum(air)/n <= 0.02, f"{100*sum(air)/n:.1f} % of frames in the air", "<= 2 %", "FEET-5")
    else:
        errs = []
        for a, b in runs(air):
            if b-a >= 3:
                t = [(i-(a+b)/2)/fps for i in range(a, b+1)]; y = [F[i]["pelvis"][1] for i in range(a, b+1)]; m2 = st.mean(x*x for x in t); m4 = st.mean(x**4 for x in t); errs.append(2*(st.mean(x*x*v for x, v in zip(t, y))-m2*st.mean(y))/(m4-m2*m2))
        if errs: g = M.get("gravity", G); w = max(errs, key=lambda e: abs(e+g)); R.add("GATE-06", "the body falls freely in the air", abs(w+g) <= 0.1*g, f"{w:.2f} m/s^2", f"-{g} +- 10 %", "JUMP-1")
        elif kind in ("run", "jump"): R.add("GATE-06", "time in the air is long enough to test free fall", False, f"{100*sum(air)/n:.0f} % of frames in the air, never 4 in a row", "at least 4 frames in a row. Record at a higher fps. If it never leaves the ground it is no run and no jump", "JUMP-1")
    # GATE-07 knees and elbows
    kn = []; el = []; frames_ = [pelvis_frame(f["hip_l"], f["hip_r"], f["pelvis"], f["chest"]) for f in F]
    for i, f in enumerate(F):
        for s in "lr":
            k = knee_flexion_deg(f["hip_"+s], f["knee_"+s], f["ankle_"+s]); foot = unit(sub(f["toe_"+s], f["heel_"+s])); side = knee_side(f["hip_"+s], f["knee_"+s], f["ankle_"+s], unit(add(frames_[i][2], mul(foot, 0.5))))
            kn.append((k if side >= 0 or k < 5 else -k, i, s)); e = angle_deg(sub(f["elbow_"+s], f["shoulder_"+s]), sub(f["wrist_"+s], f["elbow_"+s])); u = unit(sub(f["elbow_"+s], f["shoulder_"+s])); w = sub(f["wrist_"+s], f["elbow_"+s])
            hang = dot(u, frames_[i][1]) < -0.5; el.append((-e if hang and e > 5 and dot(sub(w, mul(u, dot(w, u))), frames_[i][2]) < 0 else e, i, s))
    a, b = min(kn), max(kn); R.add("GATE-07", "knees bend the right way", a[0] >= -5 and b[0] <= 164, f"{a[0]:.0f} to {b[0]:.0f} deg (frame {a[1]} {a[2]}, frame {b[1]} {b[2]})", "0 to 164 deg", "FEET-9")
    a, b = min(el), max(el); R.add("GATE-08", "elbows bend the right way", a[0] >= -5 and b[0] <= 166, f"{a[0]:.0f} to {b[0]:.0f} deg (frame {a[1]} {a[2]}, frame {b[1]} {b[2]})", "0 to 166 deg", "UPPER-2")
    # GATE-09 joint limits
    hp = [(hip_flexion_deg(f["hip_"+s], f["knee_"+s], frames_[i][1], frames_[i][2]), i, s) for i, f in enumerate(F) for s in "lr" if angle_deg(sub(f["knee_"+s], f["hip_"+s]), frames_[i][1]) > 20]
    a, b = min(hp), max(hp); R.add("GATE-09", "hip angle", a[0] >= -42 and b[0] <= 159, f"{a[0]:.0f} to {b[0]:.0f} deg", "-42 to 159 deg", "RIG-5")
    # GATE-10 jumps in time
    jump = max((length(sub(sub(F[i][j], F[i]["pelvis"]), sub(F[i-1][j], F[i-1]["pelvis"]))), i, j) for i in range(1, n) for j in JOINTS); root = max((length(sub(F[i]["pelvis"], F[i-1]["pelvis"])), i) for i in range(1, n))
    R.add("GATE-10", "root does not jump", root[0] <= 0.2*L, f"{root[0]*1000:.0f} mm at frame {root[1]}", f"<= {200*L:.0f} mm in one frame", "TIME-4")
    pop = []; fast = [length(sub(F[min(n-1, i+3)]["pelvis"], F[max(0, i-3)]["pelvis"]))*fps/(min(n-1, i+3)-max(0, i-3)) for i in range(n)]; jolt = lambda i: max(4.5 if kind == "jump" else 2.5, 1.5*fast[i])      # m/s of speed change in one frame. Limit of this book: the reference walk and run stay below
    for j in JOINTS:
        q = [sub(F[i][j], F[i]["pelvis"]) if j != "pelvis" else F[i][j] for i in range(n)]; A = [length(sub(add(q[i-1], q[i+1]), mul(q[i], 2)))*fps*fps for i in range(1, n-1)]
        for i in range(2, len(A)-2):
            near = max(A[max(0, i-6):i-1]+A[i+2:i+7]+[1.0])
            if A[i] > 5*near and A[i]/fps > jolt(i+1): pop.append((A[i]/fps, i+1, j))
    R.add("GATE-11", "no pops", not pop, f"{len(pop)} pops" + (f", worst {max(pop)[0]:.1f} m/s at frame {max(pop)[1]} {max(pop)[2]}" if pop else ""), f"0 pops (speed of a joint changes in one frame by more than 1.5 times the speed of the body, at least 2.5 m/s, in a jump 4.5, and 5 times more than in the frames around it)", "TIME-4")
    if M.get("loop"):
        rel = lambda i, j: sub(F[i][j], F[i]["pelvis"]) if j != "pelvis" else (0.0, F[i][j][1], 0.0); worst = (0, "-")
        for j in JOINTS:
            v = [mul(sub(rel(i+1, j), rel(i, j)), fps) for i in range(n-1)]; seam = mul(sub(rel(0, j), rel(n-1, j)), fps); inner = max(length(sub(v[i+1], v[i])) for i in range(n-2)); d = max(length(sub(seam, v[-1])), length(sub(v[0], seam))); worst = max(worst, (d/max(inner, 0.05), j))
        R.add("GATE-12", "loop closes in place and speed", worst[0] <= 1.5, f"{worst[0]:.2f} times the largest change inside the loop, {worst[1]}", "<= 1.5 (frames 0 to n-1, frame n equals frame 0 and is left out)", "TIME-6")
    # gait gates
    if kind in ("walk", "run"):
        way = M.get("travel", "forward"); v = [mul(sub(F[min(n-1, i+1)]["pelvis"], F[max(0, i-1)]["pelvis"]), fps/(min(n-1, i+1)-max(0, i-1))) for i in range(n)]; fw = st.mean(dot(v[i], frames_[i][2]) for i in range(n)); speed = st.mean(math.hypot(x[0], x[2]) for x in v)
        if way in ("forward", "backward"): R.add("GATE-13", "travels where the chest points", fw*(1 if way == "forward" else -1) > 0.8*speed, f"{fw:.2f} m/s along the chest, {speed:.2f} m/s in all", way+", at least 80 % of the speed", "WALK-1")
        starts = {s: [a for a, b in runs(down[s]) if a > 0] for s in "lr"}; per = [(b-a)/fps for s in "lr" for a, b in zip(starts[s], starts[s][1:])]
        if not per: R.add("GATE-15", "two contacts of the same foot found", False, "none", "send at least two strides", "WALK-1")
        else:
            T = st.mean(per); duty = st.mean((b-a+1)/fps/T for s in "lr" for a, b in runs(down[s]) if a > 0 and b < n-1); shift = [((r-l)/fps/T) % 1 for l in starts["l"] for r in starts["r"] if 0 <= r-l < T*fps]
            R.add("GATE-15", "legs alternate", bool(shift) and all(abs(x-0.5) <= 0.05 for x in shift), "right contact at " + ", ".join(f"{x:.2f}" for x in shift[:4]) + " of the left cycle", "0.45 to 0.55", "WALK-2")
            R.add("GATE-16", "share of the cycle on the ground", duty > 0.5 if kind == "walk" else duty < 0.5, f"{duty:.2f}", "> 0.5 for a walk, < 0.5 for a run", "WALK-2")
            arm = [dot(sub(F[i]["wrist_"+o], F[i]["wrist_"+s]), frames_[i][2]) for s, o in ("lr", "rl") for i in starts[s]]
            if speed > 0.8 and way == "forward": R.add("GATE-17", "arms swing against the legs", min(arm) > 0, f"opposite wrist {min(arm)*100:.0f} cm in front at the contact (worst)", "> 0 cm", "WALK-9")
            lead = [dot(sub(F[i]["ankle_"+s], F[i]["ankle_"+o]), frames_[i][2]) for s, o in ("lr", "rl") for i in starts[s]]
            if way == "forward": R.add("GATE-18", "the landing foot lands in front", min(lead) > 0, f"{min(lead)*100:.0f} cm (worst)", "> 0 cm", "WALK-1")
            y = [f["pelvis"][1] for f in F]; at = lambda i, p: y[min(n-1, round(i+p*T*fps))]; d = [at(i, 0.28)-at(i, 0.02) for s in "lr" for i in starts[s] if i+0.3*T*fps < n] if kind == "walk" else [at(i, duty)-min(y[i:min(n, i+max(2, round(duty*T*fps)))]) for s in "lr" for i in starts[s] if i+duty*T*fps < n]
            if d: R.add("GATE-19", "body rises and falls at the right time", min(d) > 0, f"{min(d)*1000:.0f} mm (worst)", "> 0: walk highest in the middle of the stance, run lowest there", "WALK-6" if kind == "walk" else "RUN-4")
            if kind == "walk":
                vh = speed/math.sqrt(G*L); row = min(["walk_1", "walk_2", "walk_3", "walk_4", "walk_5"], key=lambda r: abs(TABLES[r]["scalars"]["speed_hat"]["mean"]-vh)); S = TABLES[row]["scalars"]
                for nm, val, k in (("stride length / L", speed*T/L, "stride_length_L"), ("duty factor", duty, "duty_factor")):
                    m, sd = S[k]["mean"], S[k]["sd"]; val -= 0.02*(k == "duty_factor")     # a sole point within 1 mm counts 0.02 longer than a force plate does
                    R.add("GATE-20", nm+" like recorded people", abs(val-m) <= 2*sd, f"{val:.3f}", f"{m-2*sd:.3f} to {m+2*sd:.3f} ({row})", "WALK-3", warn=True)
                for nm, val, k in (("vertical travel of the pelvis, mm", (max(y)-min(y))*1000, "pelvis_up_mL"),):
                    q = TABLES[row]["curves"][k]["mean"]; m = (max(q)-min(q))*L; R.add("GATE-21", nm, 0.5*m <= val <= 1.5*m, f"{val:.0f}", f"{0.5*m:.0f} to {1.5*m:.0f} ({row}: {m:.0f})", "WALK-6", warn=True)
                for s in "lr":
                    k = [x[0] for x in kn if x[2] == s]; m = max(TABLES[row]["curves"]["knee_flexion"]["mean"]); R.add("GATE-22", f"swing knee {s}", abs(max(k)-m) <= 15, f"{max(k):.0f} deg", f"{m-15:.0f} to {m+15:.0f} deg ({row})", "WALK-7", warn=True)
    # GATE-14 limbs inside the body
    if M.get("radii"):
        r = M["radii"]
        def seg(p, a, b): d = sub(b, a); t = min(1, max(0, dot(sub(p, a), d)/max(1e-9, dot(d, d)))); return length(sub(p, add(a, mul(d, t))))
        deep = max((r["trunk"]+r["forearm"]-min(seg(f["wrist_"+s], f["pelvis"], f["chest"]), seg(mul(add(f["wrist_"+s], f["elbow_"+s]), 0.5), f["pelvis"], f["chest"])), i, "forearm_"+s) for i, f in enumerate(F) for s in "lr"); legs = max((2*r["shank"]-min(seg(f["ankle_l"], f["knee_r"], f["ankle_r"]), seg(f["ankle_r"], f["knee_l"], f["ankle_l"])), i, "shanks") for i, f in enumerate(F)); w = max(deep, legs)
        R.add("GATE-14", "limbs do not pass through the body", w[0] <= 0.01*H, f"{max(0, w[0])*1000:.0f} mm at frame {w[1]} {w[2]}", f"<= {10*H:.0f} mm", "UPPER-3")
    return R.show()
if __name__ == "__main__": sys.exit(check(json.load(open(sys.argv[1]))))
