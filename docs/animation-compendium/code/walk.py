"""Reference walk of chapter 06. Every number comes from tables/human.json (averages of recorded people) or from the rig.
Order of work in one frame: phase, footprints, feet, pelvis, legs by IK, trunk, arms, head.
Lengths of the tables are shares of L, the straight leg: thigh + shank + height of the ankle above the sole."""
import copy, json, math, os
from measure import *
from ik import two_bone, MIN_KNEE, MAX_REACH
TABLES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tables", "human.json")))
ROWS = ["walk_1", "walk_2", "walk_3", "walk_4", "walk_5"]
G = 9.81
NO_STEP = 0.02                                          # m. A foot that is closer than this to its next print stays on the ground
TURN_PER_STEP = math.radians(75)                        # turn on the spot: 73 to 79 degrees per step, Khobkhun 2021
HEAD_LEAD = 0.23                                        # s. The head already looks where the body will face then. From the same study: 18.5 degrees at 81 degrees/s
CLEARANCE = 0.0141                                      # m. Lowest toe in the swing, table 6-1, walk_3
TOE_LENGTH_mL = 101.8     # ball marker to toe marker of the recorded people, thousandths of L
LEFT, UP, FWD = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
def smooth(x): x = min(1.0, max(0.0, x)); return x*x*(3-2*x)
def lerp(a, b, t): return a + (b-a)*t

class Rig:
    """Metres, measured in the REST pose (rig sheet, chapter 04). ankle_fwd, ball_fwd, toe_fwd: forward distance from the back of the heel,
    on the sole. arm_hang_out: degrees between the hanging upper arm and the vertical, so that the arm clears the body."""
    def __init__(self, hip_half, thigh, shank, ankle_up, ankle_fwd, ball_fwd, toe_fwd, spine, shoulder_half, upper_arm, forearm, neck_head, arm_hang_out):
        self.__dict__.update(locals()); del self.__dict__["self"]; self.L = thigh + shank + ankle_up

class Gait:
    """All curves and numbers for one speed. Between two rows of the table: linear in v_hat = v / sqrt(g L)."""
    def __init__(self, v, L, turn=0.0):
        self.v_hat = v / math.sqrt(G*L); self.L, self.v = L, v
        x = [TABLES[r]["scalars"]["speed_hat"]["mean"] for r in ROWS]
        if self.v_hat > 0.75: raise ValueError("too fast for a walk: use a run (chapter 07)")
        i = max(0, min(len(x)-2, sum(self.v_hat > a for a in x) - 1)); self.a, self.b = ROWS[i], ROWS[i+1]
        self.w = min(1.0, max(0.0, (self.v_hat-x[i])/(x[i+1]-x[i])))
        self.slow = min(1.0, self.v_hat/x[0])           # below the slowest row: same rhythm, everything smaller by one factor
        self.period = self.num("stride_length_L")*L / max(v, x[0]*math.sqrt(G*L))   # seconds of one stride. The speed is exact by construction
        if turn: self.period = min(self.period, TURN_PER_STEP/abs(turn))            # rule MOVE-4: no foot turns by more than this in one step
        self.stride = v*self.period
        self.duty = self.num("duty_factor"); self.width = self.num("step_width_L")*L
    def num(self, n): return lerp(TABLES[self.a]["scalars"][n]["mean"], TABLES[self.b]["scalars"][n]["mean"], self.w)
    def mean(self, name): return lerp(*(sum(TABLES[r]["curves"][name]["mean"][:100])/100 for r in (self.a, self.b)), self.w)
    def curve(self, name, phase, end=False):            # linear between the 101 samples. end: the value at the very end of the cycle
        p = 100.0 if end else (phase % 1.0)*100; i = min(99, int(p)); f = p-i
        g = lambda row: lerp(TABLES[row]["curves"][name]["mean"][i], TABLES[row]["curves"][name]["mean"][i+1], f)
        return lerp(g(self.a), g(self.b), self.w)

def toe_pitch(g, p, end=False):                         # pitch of the toes against the floor, from the heights of toe and ball
    return math.degrees(math.asin(max(-0.99, min(0.99, (g.curve("toe_up_mL", p, end)-g.curve("ball_up_mL", p, end))/TOE_LENGTH_mL))))*g.slow
def stance_foot(rig, g, p):
    """Foot on the ground at leg phase p. Returns ball forward of the heel print, ball height, foot pitch, toe pitch (degrees).
    The touching point never moves. Toes up: the heel touches. Toes down: the ball touches. Ball lifted: the tip of the toe touches."""
    pitch = g.curve("foot_pitch", p)*g.slow; f1, f2 = rig.ball_fwd, rig.toe_fwd-rig.ball_fwd
    if pitch > 0: r = math.radians(pitch); return f1*math.cos(r), f1*math.sin(r), pitch, max(0.0, toe_pitch(g, p))
    up = max(0.0, g.curve("ball_up_mL", p))*g.L/1000*g.slow if p > 0.3 else 0.0
    toe = math.asin(min(0.99, up/f2))
    return f1 + f2*(1-math.cos(toe)), f2*math.sin(toe), pitch, -math.degrees(toe)

def low_point(rig, y, pitch, toe): return min(y, y-rig.ball_fwd*math.sin(math.radians(pitch)), y+(rig.toe_fwd-rig.ball_fwd)*math.sin(math.radians(toe)))   # heel, ball, tip of the toe
def swing_foot(rig, g, p, travel, turned=0.0, slow0=None):
    """Foot in the air at leg phase p. travel: distance between the old and the new print. turned: its turn in radians. slow0: g.slow when the foot left
    the ground, 0 if it stood flat. Both ends join the stance exactly.
    A short step lifts the foot less: the size of the step, not the present speed, sets the height. So a foot does not drag while the body stops.
    Returns ball forward of the old heel print, ball height, foot pitch, toe pitch."""
    T = g.num("stride_length_L")*g.L; way = travel + abs(turned)*rig.toe_fwd; size = max(g.slow, min(1.0, way/T))
    slow0 = g.slow if slow0 is None else slow0; full = copy.copy(g); full.slow = 1.0
    def foot(size, travel, slow0, slow1):               # the movement of the recording, times a factor that goes slow0 (lift-off), size (middle), slow1 (landing)
        a, b = copy.copy(g), copy.copy(g); a.slow, b.slow = slow0, slow1; flat = g.curve("ball_fwd_stride", 0.25); factor = lambda s: lerp(slow0, size, smooth(2*s)) if s < 0.5 else lerp(size, slow1, smooth(2*s-1))
        f0, u0, _, toe0 = stance_foot(rig, a, g.duty); f1, u1, _, _ = stance_foot(rig, b, 0.0)
        raw = lambda p, z, e=False: (rig.ball_fwd + (g.curve("ball_fwd_stride", p, e)-flat)*travel, g.curve("ball_up_mL", p, e)*g.L/1000*z); (g0, h0), (g1, h1) = raw(g.duty, slow0), raw(1.0, slow1, True)
        def at(p):
            s = (p-g.duty)/(1-g.duty); k = smooth(s); z = factor(s); f, u = raw(p, z)
            return f + lerp(f0-g0, f1+travel-g1, k), u + lerp(u0-h0, u1-h1, k), g.curve("foot_pitch", p)*z, toe_pitch(full, p)*z + lerp(toe0-toe_pitch(full, g.duty)*slow0, 0.0, k)
        return at
    arch = lambda s: math.sin(math.pi*s)*math.sin(math.pi*s/2)                       # rises gently, so the knee does not snap when the foot leaves the ground
    clear = lambda at: min(low_point(rig, *at(lerp(g.duty, 1.0, i/20))[1:])/arch(i/20) for i in range(4, 20))
    at = foot(size, travel, slow0, g.slow); f, u, pitch, toe = at(p)
    if size < 1.0 or g.slow < 1.0:                                                  # rule MOVE-3: also in a small step no part of the foot may touch before the landing. The clearance is that of the full step
        u += max(0.0, clear(foot(1.0, T, 1.0, 1.0)) - clear(at))*arch((p-g.duty)/(1-g.duty))
    return f, u, pitch, toe

def leg_length(rig, knee_deg):                          # distance hip to ankle for a knee flexion
    return math.sqrt(rig.thigh**2 + rig.shank**2 + 2*rig.thigh*rig.shank*math.cos(math.radians(knee_deg)))
STAND_REACH = 0.9937                                    # people stand with this share of thigh + shank between hip and ankle: Lencioni 2019, standing trial
STAND_KNEE = math.degrees(2*math.acos(STAND_REACH))     # 12.9 degrees
FIXED_FROM = 0.9                                        # leg phase. From here the recorded heel is less than 12 mm above the ground: the landing print stays where it is
def soft_reach(x):                                      # rule FEET-7. x: wanted leg length / (thigh + shank). Slows down before the leg is straight, so the knee never snaps. Formula: Toolchefs, softIkSolver
    s = MAX_REACH - STAND_REACH; return x if x <= STAND_REACH else STAND_REACH + s*(1-math.exp(-(x-STAND_REACH)/s))
def knee_of(g, p): return max(MIN_KNEE, lerp(STAND_KNEE, g.curve("knee_flexion", p), g.slow))
def ankle_from_heel_print(rig, g, p):                   # (forward, up) of the ankle of a standing foot against its heel print
    f, u, pitch, _ = stance_foot(rig, g, p); r = math.radians(pitch); b = rig.ball_fwd-rig.ankle_fwd
    return f - b*math.cos(r) - rig.ankle_up*math.sin(r), u - b*math.sin(r) + rig.ankle_up*math.cos(r)
def ankle_ahead_at_contact(rig, g):
    """At the contact both feet stand, both knee angles are recorded and the step length is known. So the hip point is where two circles meet:
    one around each ankle, with the leg length as radius. Returns how far the front ankle is ahead of the point between the hips."""
    f0, u0 = ankle_from_heel_print(rig, g, 0.0); f5, u5 = ankle_from_heel_print(rig, g, 0.5)
    l0, l5 = leg_length(rig, knee_of(g, 0.0)), leg_length(rig, knee_of(g, 0.5))
    y = -math.sin(math.radians(g.curve("pelvis_yaw", 0.0)*g.slow))*rig.hip_half; h = math.sin(math.radians(g.curve("pelvis_roll", 0.0)*g.slow))*rig.hip_half
    def gap(a):                                         # height of the hip point from the front leg minus the same from the rear leg
        back = a - f0 + f5 - g.stride/2
        return (u0 + math.sqrt(max(0, l0*l0-(a-y)**2)) - h) - (u5 + math.sqrt(max(0, l5*l5-(back+y)**2)) + h)
    lo, hi = 0.0, l0
    for _ in range(50): m = (lo+hi)/2; lo, hi = (m, hi) if gap(m) > 0 else (lo, m)
    return lo

class Root:
    """Where the body is and where it will be. With a path: path(s) gives (x, z, yaw) after s metres. Without one: driven by speed and turn rate."""
    def __init__(self, path=None): self.path, self.s, self.v, self.turn = path, 0.0, 0.0, 0.0; self.x = self.z = self.yaw = 0.0
    def advance(self, v, turn, dt): self.v, self.turn = v, turn; self.s += v*dt; self.x, self.z, self.yaw = self.path(self.s) if self.path else self.at(dt)
    def lean(self): return math.atan(self.v*(self.at(0.01)[2]-self.at(0.0)[2])/0.01/G)      # rule MOVE-7: into the curve, + left. Balance of weight and centrifugal force
    def seen(self, q, pose): x, z, h = pose; a, b = q[0]-x, q[1]-z; return a*math.cos(h)-b*math.sin(h), a*math.sin(h)+b*math.cos(h)     # ground point -> (left, forward) of the body
    def back(self, a, f): return self.x + a*math.cos(self.yaw) + f*math.sin(self.yaw), 0.0, self.z - a*math.sin(self.yaw) + f*math.cos(self.yaw)       # the way back
    def at(self, t):                                    # t seconds from now, if speed and turn rate stay as they are
        if self.path: return self.path(self.s + self.v*t)
        a, b = self.yaw, self.yaw + self.turn*t
        if abs(b-a) < 1e-6: return self.x + self.v*t*math.sin(a), self.z + self.v*t*math.cos(a), b
        r = self.v/self.turn; return self.x + r*(math.cos(a)-math.cos(b)), self.z + r*(math.sin(b)-math.sin(a)), b

class Walker:
    """Walking, starting, stopping, standing and turning on the spot. Drive it with step(speed, dt, turn rate in radians per second, + left),
    or give a path: path(s) returns (x, z, yaw) after s metres. A footprint never moves after it was planted."""
    def __init__(self, rig, path=None): self.rig, self.root, self.phase, self.prints, self.lift, self.stay, self.flat = rig, Root(path), 0.0, {}, {}, set(), set()
    def place(self, g, side, t):                        # heel print of a foot that lands t seconds from now
        R = self.rig; r = math.radians(g.curve("foot_pitch", 0.0)*g.slow); x, z, yaw = self.root.at(t)
        ankle_ahead = g.curve("pelvis_fwd_mL", 0.0)*g.L/1000*g.slow + ankle_ahead_at_contact(R, g)
        f = ankle_ahead - (R.ankle_fwd*math.cos(r) - R.ankle_up*math.sin(r)); a = side*g.width/2
        return (x + a*math.cos(yaw) + f*math.sin(yaw), z - a*math.sin(yaw) + f*math.cos(yaw), yaw, x, z)
    def swing_place(self, g, n, p, old, new, other, slow0):
        """Where the swinging foot is, seen from the BODY: it starts where it left the ground and goes to the place of the landing. The share of the
        way comes from the recordings. So the leg reaches its full length only at the landing, also while the body starts, stops or turns (rule MOVE-3)."""
        R, x, z, yaw = self.rig, self.root.x, self.root.z, self.root.yaw
        seen = self.root.seen
        if (n, old) not in self.lift: self.lift[n, old] = seen(old, self.root.at((g.duty-p)*g.period)) + (slow0,)
        T = g.num("stride_length_L")*g.L; share = 1 - (p - (swing_foot(R, g, p, T)[0]-R.ball_fwd)/T)/g.duty
        a0, f0, _ = self.lift[n, old]; a1, f1 = seen(new, self.root.at((1-p)*g.period)); a, f = lerp(a0, a1, share), lerp(f0, f1, share)
        side = 1 if n == "l" else -1; gap = side*(a - seen(other, (x, z, yaw))[0])  # rule UPPER-3: pass beside the standing foot, one step width away
        a += side*max(0.0, g.width-gap)*math.sin(math.pi*(p-g.duty)/(1-g.duty))**2
        out = self.root.back(a, f); return out[0], out[2]
    def way(self, old, new): return math.hypot(new[0]-old[0], new[1]-old[1]) + abs(new[2]-old[2])*self.rig.toe_fwd
    def standing(self, g):                              # both feet beside the body?
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):
            a = self.prints.get((n, math.floor(self.phase+shift))); b = self.place(g, side, 0.0)
            if (self.phase+shift) % 1.0 >= g.duty or not a or self.way(a, b) > NO_STEP: return False
        return True
    def step(self, v, dt, turn=0.0):
        R = self.rig; root = self.root
        if root.v == 0.0 and root.turn == 0.0 and self.prints and self.standing(Gait(0.0, R.L)):
            if v == 0.0 and turn == 0.0: self.phase -= dt/Gait(0.0, R.L).period      # rule MOVE-1: stand still, the clock of the legs stops
            else:                                       # rule MOVE-2: the first step starts now. Nothing jumps, because at speed 0 every curve is 0
                a, b = (self.prints[n, math.floor(self.phase+k)] for n, k in (("l", 0.0), ("r", 0.5)))
                if turn < 0: self.phase = Gait(v, R.L, turn).duty+0.5; self.prints = {("l", 1): a, ("r", 1): b}     # the foot on the side of the turn goes first
                else: self.phase = Gait(v, R.L, turn).duty; self.prints = {("l", 0): a, ("r", 1): b}
                self.stay.clear(); self.flat = {("r", 0) if turn < 0 else ("l", 0)}; self.lift = {}
        g = Gait(v, R.L, turn); J = {}; m = g.L/1000*g.slow
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):                      # a foot that stayed on the ground must step after all: it starts now
            i = math.floor(self.phase+shift); p = self.phase+shift-i
            if (n, i) in self.stay and p >= g.duty and self.way(self.prints[n, i], self.place(g, side, (1-p)*g.period)) > NO_STEP: self.stay.discard((n, i)); self.flat.add((n, i)); self.phase -= p-g.duty
        root.advance(v, turn, dt); self.phase += dt/g.period
        x, z, yaw = root.x, root.z, root.yaw; q = self.phase; c = lambda n, p=q: g.curve(n, p)
        ahead = (math.sin(yaw), 0.0, math.cos(yaw)); aside = cross(UP, ahead)
        # 1. feet: stance from the print, swing between two prints
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):
            t = q + shift; i = math.floor(t); p = t - i
            if (n, i) not in self.prints: self.prints[n, i] = self.place(g, side, -p*g.period)
            old = self.prints[n, i]
            if p >= g.duty and (n, old) not in self.lift and self.way(old, self.place(g, side, (1-p)*g.period)) <= NO_STEP: self.stay.add((n, i))
            if (n, i) in self.stay: self.prints[n, i+1] = old; (px, pz, fy), (fwd, up, pitch, toe) = old[:3], stance_foot(R, g, 0.25)
            elif p < g.duty: (px, pz, fy), (fwd, up, pitch, toe) = old[:3], stance_foot(R, g, p)
            else:                                       # the next print may move until the contact. The old one never moves
                new = self.prints[n, i+1] if p >= FIXED_FROM and (n, i+1) in self.prints else self.place(g, side, (1-p)*g.period); self.prints[n, i+1] = new
                slow0 = self.lift[n, old][2] if (n, old) in self.lift else 0.0 if (n, i) in self.flat else g.slow
                fwd, up, pitch, toe = swing_foot(R, g, p, math.hypot(new[0]-old[0], new[1]-old[1]), new[2]-old[2], slow0)
                other = self.prints.get(("r", math.floor(q+0.5)) if n == "l" else ("l", math.floor(q))) or self.place(g, -side, 0.0)
                (px, pz), fy, fwd = self.swing_place(g, n, p, old, new, other, slow0), lerp(old[2], new[2], smooth((p-g.duty)/(1-g.duty))), R.ball_fwd
            a = (math.sin(fy), 0.0, math.cos(fy)); r, rt = math.radians(pitch), math.radians(toe); f2 = R.toe_fwd-R.ball_fwd
            along = add(mul(a, math.cos(r)), mul(UP, math.sin(r))); out_of_sole = add(mul(a, -math.sin(r)), mul(UP, math.cos(r)))
            ball = J["ball_"+n] = (px + a[0]*fwd, up, pz + a[2]*fwd); heel = J["heel_"+n] = sub(ball, mul(along, R.ball_fwd))
            J["toe_"+n] = add(ball, add(mul(a, f2*math.cos(rt)), mul(UP, f2*math.sin(rt))))
            J["ankle_"+n] = add(heel, add(mul(along, R.ankle_fwd), mul(out_of_sole, R.ankle_up))); J["foot_forward_"+n] = a
        # 2. pelvis: the point between the two hip joints. Its height comes from the knee of the leg that carries, never the other way round
        P = add((x, 0.0, z), add(mul(aside, c("pelvis_side_mL")*m + R.L*math.sin(root.lean())), mul(ahead, c("pelvis_fwd_mL")*m)))
        def body(yaw_deg, roll_deg, tilt_deg):          # axes of a body part: roll, then tilt, then yaw
            f = lambda w: rotate(rotate(rotate(w, FWD, math.radians(roll_deg)), LEFT, math.radians(tilt_deg)), UP, yaw + math.radians(yaw_deg))
            return f(LEFT), f(UP), f(FWD)
        pl, pu, pf = body(c("pelvis_yaw")*g.slow, c("pelvis_roll")*g.slow, c("pelvis_tilt")*g.slow); half = {"l": R.hip_half, "r": -R.hip_half}
        def height(n, p, wanted=None):                  # hip point height that gives this leg its recorded knee. With wanted: the height that it can really reach
            d = sub(add(P, mul(pl, half[n])), J["ankle_"+n]); l = leg_length(R, knee_of(g, p)); flat = d[0]*d[0] + d[2]*d[2]
            if wanted is not None: full = R.thigh+R.shank; l = soft_reach(math.sqrt(flat + (wanted+d[1])**2)/full)*full
            return -d[1] + math.sqrt(max(0.0, l*l - flat))
        phases = {"l": q % 1.0, "r": (q+0.5) % 1.0}; front = "l" if phases["l"] < 0.5 else "r"; rear = "r" if front == "l" else "l"
        share = smooth(phases[front]/(g.duty-0.5))      # the load moves to the front leg while both feet stand
        rise = height(front, phases[front])*share + (height(rear, phases[rear])*(1-share) if share < 1 else 0.0)
        lowest = min(height("l", 0, rise), height("r", 0, rise)); J["lowered"] = max(0.0, rise-lowest)     # rule FEET-7: no leg may be too short
        P = J["pelvis"] = add(P, (0.0, lowest, 0.0))
        for n in "lr":                                  # 3. legs
            hip = J["hip_"+n] = add(P, mul(pl, half[n]))
            J["knee_"+n], J["ankle_"+n], J["miss_"+n] = two_bone(hip, J["ankle_"+n], R.thigh, R.shank, add(pf, J["foot_forward_"+n]))
        # 4. trunk, arms, head
        lean, tilt = math.radians(c("trunk_lean")*g.slow), math.radians(c("trunk_side")*g.slow) + root.lean()
        axis = unit(add(UP, add(mul(ahead, math.tan(lean)), mul(aside, math.tan(tilt)))))
        J["spine"], J["chest"] = add(P, mul(axis, R.spine*0.3)), add(P, mul(axis, R.spine)); tl, tu, tf = body(c("shoulder_yaw")*g.slow, c("shoulder_roll")*g.slow - math.degrees(root.lean()), 0.0)
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):
            fl = math.radians(c("upperarm_flex", q+shift)*g.slow); ou = math.radians(R.arm_hang_out + (c("upperarm_out", q+shift)-g.mean("upperarm_out"))*g.slow)
            u = add(add(mul(tu, -math.cos(fl)*math.cos(ou)), mul(tf, math.sin(fl)*math.cos(ou))), mul(tl, side*math.sin(ou)))
            S = J["shoulder_"+n] = add(J["chest"], mul(tl, side*R.shoulder_half)); E = J["elbow_"+n] = add(S, mul(u, R.upper_arm))
            J["wrist_"+n] = add(E, mul(rotate(u, unit(cross(u, tf)), math.radians(g.mean("elbow_flex") + (c("elbow_flex", q+shift)-g.mean("elbow_flex"))*g.slow)), R.forearm))
        lead = 0.0 if root.path else math.degrees(turn*HEAD_LEAD)          # rule MOVE-5
        hl, hu, hf = body(c("head_yaw")*g.slow + lead, c("head_roll")*g.slow, 0.0); J["head"] = add(J["chest"], mul(hu, R.neck_head)); J["head_forward"] = hf
        J["root"] = (x, 0.0, z); J["root_forward"] = ahead; return J, g
