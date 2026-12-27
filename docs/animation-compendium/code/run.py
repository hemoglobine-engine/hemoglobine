"""Reference run of chapter 07, 2.2 to 5 m/s, straight or curved path.
Contact: the foot turns over its heel, its ball, then the tip of its toe, and none of them slides. Air: free fall.
Swing leg: recorded joint angles. Body height during a contact: the force of the ground is one half sine (usual simplification, no source opened).
Recorded in running: hip, knee, ankle, contact share, cadence, width. Taken from the fastest recorded walk: how the ball lifts and the toes bend,
because no source gives it for a run."""
import math
from measure import *
from ik import two_bone, MIN_KNEE, MAX_REACH
from walk import TABLES, G, LEFT, UP, FWD, TOE_LENGTH_mL, CLEARANCE, FIXED_FROM, Root, smooth, lerp
ROWS = ["run_25", "run_35", "run_45"]; SPEED = [2.5, 3.5, 4.5]
STEPS_PER_S = [2.693, 2.857, 3.057]                     # Fukuchi 2017: 80.8, 85.7, 91.7 strides per minute
WIDTH = [0.10, 0.09, 0.08]                              # m, same source
PELVIS_YAW = 8.25                                       # degrees to each side: middle of the 5 to 28 degrees of range in Folland 2017
WALK = TABLES["walk_5"]; WALK_DUTY = WALK["scalars"]["duty_factor"]["mean"]
def hip_yaw(p): return -PELVIS_YAW*math.cos(2*math.pi*p)  # the hip of the landing leg is in front
def row(r, name, p): q = (p % 1.0)*100; i = min(99, int(q)); c = TABLES[r]["curves"][name]["mean"]; return lerp(c[i], c[i+1], q-i)
def sole_of(f): return f("hip_flexion") - f("knee_flexion") + f("ankle_dorsiflexion")          # angle of the foot from the three joint angles
WALK_FLAT = min(sole_of(lambda n: row("walk_5", n, p/100)) for p in range(12, 31))
def walk_foot(w):
    """From the fast walk at phase w: error of the foot angle that is computed from joint angles (the foot bends in its middle, so with the heel up
    the computed angle is up to 17 degrees too steep), height of the ball / length of the toes, bend of the toes."""
    pitch = row("walk_5", "foot_pitch", w); up = row("walk_5", "ball_up_mL", w); toe = math.degrees(math.asin(max(-.99, min(.99, (row("walk_5", "toe_up_mL", w)-up)/TOE_LENGTH_mL))))
    return sole_of(lambda n: row("walk_5", n, w)) - WALK_FLAT - pitch, max(0.0, up)/TOE_LENGTH_mL if 0.3 < w <= WALK_DUTY else 0.0, toe-pitch

class RunGait:
    def __init__(self, v, rig):
        if not 2.2 <= v <= 5.0: raise ValueError("no recording for this speed. Below 2.2 m/s: walk. Above 5: chapter 07, table 7-1")
        i = 0 if v < 3.5 else 1; self.a, self.b, self.w = ROWS[i], ROWS[i+1], v-SPEED[i]; mix = lambda L: lerp(L[i], L[i+1], self.w)
        self.v, self.rig, self.width = v, rig, mix(WIDTH); self.period = 2/mix(STEPS_PER_S); self.stride = v*self.period
        self.duty = mix([TABLES[r]["scalars"]["stance_end_percent"]["mean"]/100 for r in ROWS])
        self.contact = self.duty*self.period; self.flight = self.period/2 - self.contact
        self.flat = min(sole_of(lambda n: self.curve(n, p/100)) for p in range(12, 21))       # the angle that the flat foot has in these joint angles
        # The hip point at both ends of the contact: both knees are recorded, the travel between them is speed * time, the height is the same (free fall).
        l0, l1 = self.leg(0.0), self.leg(self.duty); (f0, u0), (f1, u1) = self.ankle(0.0), self.ankle(self.duty)
        y0, y1 = (-math.sin(math.radians(hip_yaw(p)))*rig.hip_half for p in (0.0, self.duty)); self.back = f1 - f0 - v*self.contact       # ankle at the end against ankle at the start, seen from the body
        gap = lambda a: (u0 + math.sqrt(max(0, l0*l0-(a-y0)**2))) - (u1 + math.sqrt(max(0, l1*l1-(a+self.back-y1)**2)))
        lo, hi = 0.0, l0
        for _ in range(50): m = (lo+hi)/2; lo, hi = (m, hi) if gap(m) > 0 else (lo, m)
        self.ahead = lo; self.height0 = u0 + math.sqrt(max(0, l0*l0-(lo-y0)**2))  # ankle ahead of the hips and hip height at the contact
        self.e0 = self.thigh(self.duty, lo+self.back-y1) - self.curve("hip_flexion", self.duty); self.e1 = self.thigh(0.0, lo-y0) - self.curve("hip_flexion", 0.0)
        # rule FEET-10: in the middle of the swing the toe clears the ground by CLEARANCE (from the walk, no source gives it for a run). Where the angles alone do not give it, the foot is lifted
        self.lift = 0.0; self.lift = max(0.0, max((CLEARANCE - self.swing_leg(self.duty+(1-self.duty)*s/40)[2])/math.sin(math.pi*s/40)**2 for s in range(12, 35)))
    def swing_leg(self, p):                             # of a swinging leg at leg phase p: ankle ahead of the hip and above the ground, toe tip above the ground, pitch, toe pitch
        R = self.rig; s = (p-self.duty)/(1-self.duty); k = smooth(s); th = math.radians(self.curve("hip_flexion", p) + lerp(self.e0, self.e1, k)); kn = th - math.radians(max(MIN_KNEE, self.curve("knee_flexion", p)))
        d = math.sin(th)*R.thigh + math.sin(kn)*R.shank; y = self.height(p*2) - math.cos(th)*R.thigh - math.cos(kn)*R.shank + self.lift*math.sin(math.pi*s)**2
        pitch, _, bend = self.foot(p); a, _, b = self.foot(self.duty+1e-6); toe = pitch + bend + lerp(self.stance(self.duty)[3]-a-b, 0.0, k); w = math.radians(pitch)
        return d, y, y + (R.ball_fwd-R.ankle_fwd)*math.sin(w) - R.ankle_up*math.cos(w) + (R.toe_fwd-R.ball_fwd)*math.sin(math.radians(toe)), pitch, toe
    def thigh(self, p, d):                              # angle of the thigh from the vertical when the ankle is d in front of the hip
        k = math.radians(max(MIN_KNEE, self.curve("knee_flexion", p))); l = self.leg(p); return math.degrees(math.asin(max(-1, min(1, d/l))) + math.asin(self.rig.shank*math.sin(k)/l))
    def curve(self, name, p): return lerp(row(self.a, name, p), row(self.b, name, p), self.w)
    def leg(self, p): k = max(MIN_KNEE, self.curve("knee_flexion", p)); R = self.rig; return math.sqrt(R.thigh**2+R.shank**2+2*R.thigh*R.shank*math.cos(math.radians(k)))
    def foot(self, p):                                  # pitch of the sole, lift of the ball / toe length, bend of the toes against the sole
        w = p/self.duty*WALK_DUTY if p <= self.duty else WALK_DUTY + (p-self.duty)/(1-self.duty)*(1-WALK_DUTY)*0.999999
        error, up, bend = walk_foot(w); return sole_of(lambda n: self.curve(n, p)) - self.flat - error, up, bend
    def stance(self, p):                                # ball forward of the heel print, ball height, pitch, toe pitch
        R = self.rig; pitch, up, bend = self.foot(p); f2 = R.toe_fwd-R.ball_fwd
        if pitch > 0: r = math.radians(pitch); return R.ball_fwd*math.cos(r), R.ball_fwd*math.sin(r), pitch, max(0.0, pitch+bend)
        t = math.asin(min(0.99, up)); return R.ball_fwd + f2*(1-math.cos(t)), f2*math.sin(t), pitch, -math.degrees(t)
    def ankle(self, p):                                 # ankle of the standing foot, forward of the heel print and up
        f, u, pitch, _ = self.stance(p); r = math.radians(pitch); R = self.rig; b = R.ball_fwd-R.ankle_fwd
        return f - b*math.cos(r) - R.ankle_up*math.sin(r), u - b*math.sin(r) + R.ankle_up*math.cos(r)
    def height(self, step_phase):                       # hip height in one step: contact first, then air. The speed is continuous at both ends
        t = (step_phase % 1.0)*self.period/2; c, f = self.contact, self.flight
        if t < c: return self.height0 - G*f/2*t - G*t*t/2 + G*(c+f)/2*(t - c/math.pi*math.sin(math.pi*t/c))
        t -= c; return self.height0 + G*f/2*t - G*t*t/2

class Runner:
    """Drive it with step(speed, dt, turn rate in radians per second, + left), or give a path like in walk.py."""
    def __init__(self, rig, path=None, lean_deg=10.0, arm_range_deg=34.0): self.rig, self.root, self.phase, self.prints, self.lift, self.goes_on, self.lean, self.arm = rig, Root(path), 0.0, {}, {}, {}, lean_deg, arm_range_deg; self.used = self.from_v = None; self.air = False; self.peel = {}
    def place(self, g, side, t):                        # heel print of a foot that lands t seconds from now
        x, z, yaw = self.root.at(t); f = g.ahead - g.ankle(0.0)[0]; a = side*g.width/2
        return (x + a*math.cos(yaw) + f*math.sin(yaw), z - a*math.sin(yaw) + f*math.cos(yaw), yaw, x, z)
    def speed(self, v):                                 # rule JUMP-1: nothing pushes the body in the air. The speed changes only while a foot is on the ground
        if self.used is None: self.used = self.from_v = v
        share = (self.phase*2 % 1.0)/(2*RunGait(self.used, self.rig).duty); air = share >= 1.0
        if self.air and not air: self.from_v = self.used
        self.air = air
        if not air: self.used = lerp(self.from_v, v, smooth(share))
        return self.used
    def peel_off(self, hip, old, a, f, u, pitch, toe):  # rule FEET-7: the leg is too short because the body speeds up or brakes. The foot rolls further over its heel (front) or its ball (rear), it does not slide
        R = self.rig; full = R.thigh+R.shank; sign = 1 if pitch > 0 else -1
        def ankle(e):
            r = math.radians(pitch+sign*e); b = (R.ball_fwd*math.cos(r), R.ball_fwd*math.sin(r)) if sign > 0 else (f, u); w = R.ball_fwd-R.ankle_fwd; q = b[0] - w*math.cos(r) - R.ankle_up*math.sin(r)
            return (old[0]+a[0]*q, b[1] - w*math.sin(r) + R.ankle_up*math.cos(r), old[1]+a[2]*q), b
        lo, hi = 0.0, 40.0
        if length(sub(ankle(0.0)[0], hip)) <= MAX_REACH*full: return f, u, pitch, toe, 0.0
        for _ in range(30): m = (lo+hi)/2; lo, hi = (m, hi) if length(sub(ankle(m)[0], hip)) > MAX_REACH*full else (lo, m)
        b = ankle(hi)[1]; return b[0], b[1], pitch+sign*hi, (max(toe, 0.0) if sign > 0 else toe), sign*hi
    def step(self, v, dt, turn=0.0):
        v = self.speed(v); R = self.rig; g = RunGait(v, R); J = {}; self.root.advance(v, turn, dt); self.phase += dt/g.period; q = self.phase
        x, z, yaw = self.root.x, self.root.z, self.root.yaw; ahead = (math.sin(yaw), 0.0, math.cos(yaw)); aside = cross(UP, ahead); f2 = R.toe_fwd-R.ball_fwd
        bank = self.root.lean(); h = g.height(q*2); P = J["pelvis"] = (x + aside[0]*h*math.sin(bank), h*math.cos(bank) - g.width/2*abs(math.sin(bank)), z + aside[2]*h*math.sin(bank))      # rule MOVE-7
        tip = lambda w: rotate(w, ahead, -bank); hip_axis = tip(rotate(aside, UP, math.radians(hip_yaw(q))))
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):
            t = q+shift; i = math.floor(t); p = t-i
            if (n, i) not in self.prints: self.prints[n, i] = self.place(g, side, -p*g.period)
            hip = J["hip_"+n] = add(P, mul(hip_axis, side*R.hip_half)); old = self.prints[n, i]; left_s = (1-p)*g.period      # seconds until the landing
            if (n, i) in self.goes_on: p0, q0 = self.goes_on[n, i]; p = lerp(q0, 1.0, (p-p0)/(1-p0))      # rule MOVE-6: a swing that began in the other gait
            if p < g.duty: fy = old[2]; a = (math.sin(fy), 0.0, math.cos(fy)); f, u, pitch, toe, self.peel[n, old] = self.peel_off(hip, old, a, *g.stance(p)); ball = (old[0]+a[0]*f, u, old[1]+a[2]*f)
            else:                                       # recorded angles, seen from the body (rule MOVE-3). Both ends join the contact exactly
                s = (p-g.duty)/(1-g.duty); k = smooth(s); new = self.prints[n, i+1] if p >= FIXED_FROM and (n, i+1) in self.prints else self.place(g, side, left_s); self.prints[n, i+1] = new
                fy = lerp(old[2], new[2], k); a = (math.sin(fy), 0.0, math.cos(fy)); d, y, _, pitch, toe = g.swing_leg(p); point = lambda q, w: (q[0]+math.sin(q[2])*g.ankle(w)[0], q[1]+math.cos(q[2])*g.ankle(w)[0])
                if (n, old) not in self.lift: self.lift[n, old] = self.root.seen(point(old, g.duty), self.root.at((g.duty-p)*g.period))
                d0, d1 = g.swing_leg(g.duty)[0], g.swing_leg(0.9999999)[0]; share = (d-d0)/(d1-d0); (a0, f0), (a1, f1) = self.lift[n, old], self.root.seen(point(new, 0.0), self.root.at(left_s))
                left = lerp(a0, a1, k); other = J.get("ankle_l") or self.root.back(-g.width/2*side, 0.0); gap = side*(left - self.root.seen((other[0], other[2]), (x, z, yaw))[0])
                left += side*max(0.0, g.width-gap)*math.sin(math.pi*s)**2; q2 = self.root.back(left, lerp(f0, f1, share)); ankle = (q2[0], y, q2[2])      # rule UPPER-3: pass beside the other foot
                pitch += self.peel.get((n, old), 0.0)*(1-smooth(2*s)) if s < 0.5 else 0.0
                r = math.radians(pitch); d = sub(ankle, hip); far = length(d) - MAX_REACH*(R.thigh+R.shank)
                if far > 0: ankle = sub(ankle, mul(unit(d), far))                       # rule FEET-7: a foot in the air follows its hip
                ball = add(ankle, add(mul(a, (R.ball_fwd-R.ankle_fwd)*math.cos(r) + R.ankle_up*math.sin(r)), mul(UP, (R.ball_fwd-R.ankle_fwd)*math.sin(r) - R.ankle_up*math.cos(r))))
            r = math.radians(pitch); tr = math.radians(toe); along = add(mul(a, math.cos(r)), mul(UP, math.sin(r))); normal = add(mul(a, -math.sin(r)), mul(UP, math.cos(r)))
            J["ball_"+n] = ball; heel = J["heel_"+n] = sub(ball, mul(along, R.ball_fwd)); J["toe_"+n] = add(ball, add(mul(a, f2*math.cos(tr)), mul(UP, f2*math.sin(tr))))
            ankle = add(heel, add(mul(along, R.ankle_fwd), mul(normal, R.ankle_up))); J["knee_"+n], J["ankle_"+n], J["miss_"+n] = two_bone(hip, ankle, R.thigh, R.shank, add(ahead, a)); J["foot_forward_"+n] = a
        lean = math.radians(self.lean); axis = add(mul(UP, math.cos(lean)), mul(ahead, math.sin(lean))); axis = unit(add(axis, mul(aside, math.tan(bank)))); J["spine"], J["chest"] = add(P, mul(axis, R.spine*0.3)), add(P, mul(axis, R.spine))
        for n, side, shift in (("l", 1, 0.0), ("r", -1, 0.5)):                 # arm: furthest back when the foot of its own side lands
            fl = math.radians(-13.0 - self.arm/2*math.cos(2*math.pi*(q+shift))); el = math.radians(107 + 13*math.cos(2*math.pi*(q+shift-0.35))); ou = math.radians(R.arm_hang_out)      # elbow: recorded. -13 degrees (centre of the swing) and arm_range_deg: no source
            u = add(add(mul(UP, -math.cos(fl)*math.cos(ou)), mul(ahead, math.sin(fl)*math.cos(ou))), mul(aside, side*math.sin(ou)))
            S = J["shoulder_"+n] = add(J["chest"], mul(tip(rotate(aside, UP, -math.radians(hip_yaw(q)))), side*R.shoulder_half)); E = J["elbow_"+n] = add(S, mul(u, R.upper_arm)); J["wrist_"+n] = add(E, mul(rotate(u, unit(cross(u, ahead)), el), R.forearm))
        J["head"] = add(J["chest"], mul(UP, R.neck_head)); J["head_forward"] = ahead; J["root"] = (x, 0.0, z); J["root_forward"] = ahead; return J, g
