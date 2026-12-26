"""Compare the grounded bird's stride to Q26, Q28, Q29 and the archived swing_foot."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile

from compendium import ANIMATION, unpack
from compendium_beast import time_checks


def reference(data, speed, walk):
    # Only dimensions used by walk.py's foot functions are needed.
    from types import SimpleNamespace
    b, s, rest = data["bones"], data["sites"], data["rest"]
    h,k,p = [rest["joints"][b.index(k+"_l")] for k in ("thigh","calf","foot")]
    heel, ball, toe = [rest["sites"][s.index(k+"_l")] for k in ("heel","toe_in","toe")]
    length = math.dist(h,k)+math.dist(k,p)+p[1]
    rig = SimpleNamespace(ball_fwd=heel[2]-ball[2],toe_fwd=heel[2]-toe[2])
    limit = walk.TABLES["walk_5"]["scalars"]["speed_hat"]["mean"]*math.sqrt(9.81*length)
    g = walk.Gait(min(speed,limit),length)
    stride = length*g.num("stride_length_L")
    d = g.duty
    first = math.floor(100*d)/100
    def adjust(p, end):
        rate = (g.curve("ball_fwd_stride",p+.01,end)-g.curve("ball_fwd_stride",p)) * 100
        return -1-(rate-1)*(1-d)/d

    def raw(t):
        phase = d+t*(1-d)
        f,y,angle,digit = walk.swing_foot(rig,g,phase,stride,slow0=1)
        f0 = walk.stance_foot(rig,g,d)[0]
        f1 = walk.stance_foot(rig,g,0)[0]
        f -= walk.lerp(f0,f1,walk.smooth(t))
        u = 1-(phase-f/stride)/d
        u += adjust(first,False)*t*(1-t)**2 + adjust(.99,True)*t*t*(t-1)
        y = walk.low_point(rig,y,angle,digit)*walk.smooth(min(2*t,2-2*t))
        return u,y
    def arch(t):
        return math.sin(math.pi*t)*math.sin(math.pi*t/2)
    target = g.num("toe_clearance_mm")/1000
    lift = max(0,max(target-raw(i/20)[1]/arch(i/20) for i in range(4,20)))
    factor = min(.020,target)/(raw(.5)[1]+lift*arch(.5))

    def at(t):
        u,y = raw(t)
        return stride/2*u, factor*(y+lift*arch(t))
    if data["clip"] == "take_off":
        length = speed*2/14
        def fitted(t):
            u, y = at(t)
            return u*length/stride, y
        return length, fitted
    return stride, at


def swimming(data, book, walk):
    """Q8 phase and Q29 hock excursion in the floating body's frame."""
    n, frames, bones = data["spans"],data["frames"],data["bones"]
    if n%2 or len(frames)!=3*n or data["creature"]!="goose" or not data["loop"]:
        raise ValueError("Need three cycles of goose paddle")
    speed = json.loads((ANIMATION/"goose/compendium/swim.json").read_bytes())["speed"]
    stride, swing = reference(data,speed,walk)
    half, distance = n//2, stride/2
    errors = []
    def check(rule,ok,detail):
        print("PASS" if ok else "FAIL",rule,detail)
        if not ok:
            errors.append(rule)

    rest = data["rest"]["joints"]
    time_checks(check,frames,bones,rest[0][1],data["fps"],book)
    check("FEET-15",math.dist((0,-stride,0),data["travel"])<.0001 and
          abs(stride*data["fps"]/n-speed)<.0001,f"{stride:.7f} m at {speed} m/s")
    check("RIG-5",data["limits"],f"{len(frames)} poses")
    check("Q8",not data["contacts"] and len(data["active"])==len(frames)
          and not any(map(any,data["active"])),"no ground plants")
    pairs = data["proximity"]
    check("UPPER-3",len(pairs)==len(frames) and all(x["tested"] and x["gap"]>=0 for x in pairs),
          f'{1000*min(x["gap"] for x in pairs):.4f} mm')
    for side,shift in zip("lr",(0,half)):
        hip,hock,foot = [bones.index(k+"_"+side) for k in ("thigh","calf","foot")]
        a,b = math.dist(rest[hip],rest[hock]),math.dist(rest[hock],rest[foot])
        dx = rest[foot][0]-rest[hip][0]
        def squared(deg):
            return a*a+b*b-dx*dx-2*a*b*math.cos(math.radians(deg))
        end = squared(112)
        lead = (distance**2+squared(125)-end)/(2*distance)
        y0 = math.sqrt(squared(125)-lead*lead)
        knots = [(0,y0),(.15,math.sqrt(end-(lead-.15*distance)**2)),
                 (lead/distance,math.sqrt(end)),(1,y0)]
        miss = angle = 0
        for i,f in enumerate(frames):
            j = (i+shift)%n
            t = (j%half)/half
            (u,x),(v,y) = next((p,q) for p,q in zip(knots,knots[1:]) if p[0]<=t<=q[0])
            h = walk.lerp(x,y,walk.smooth((t-u)/(v-u)))
            z,lift = (distance*(1-t),0.) if j<half else swing(t)
            at = f["joints"]
            target = book.add(at[hip],(dx,lift-h,distance-lead-z))
            miss = max(miss,math.dist(target,at[foot]))
            if j in (0,round(.15*half),half):
                inside = book.angle_deg(book.sub(at[hip],at[hock]),book.sub(at[foot],at[hock]))
                angle = max(angle,abs(inside-(125 if j==0 else 112)))
        check("Q8/MOVE-3",miss<.0001,f"{side} stroke and return {miss*1000:.6f} mm")
        check("Q29",angle<.01,f"{side} hock error {angle:.5f} degrees")
        arm = bones.index("upperarm_"+side)
        tip = data["sites"].index("wing_tip_"+side)
        span = math.dist(rest[arm],data["rest"]["sites"][tip])
        spans = [math.dist(f["joints"][arm],f["sites"][tip])/span for f in frames]
        check("BEAST-11",min(spans)>=.3-1e-6 and max(spans)<=.4+1e-6,f"{side} fold {max(spans):.6f}")
    fixed = [j for j,b in enumerate(bones) if not b.startswith(("foot_","thigh_","calf_"))]
    delta = max(math.dist(p,book.add(frames[0][key][j],(0,0,-stride*i/n)))
                for i,f in enumerate(frames) for key in ("joints","tips")
                for j,p in enumerate(f[key]) if j in fixed)
    check("TIME-6",delta<.0001,f"trunk, neck, head and wings {1000*delta:.6f} mm")
    return errors


def inspect(data, book, walk):
    if data["clip"] == "swim":
        return swimming(data, book, walk)
    rest, frames = data["rest"],data["frames"]
    n, fps, bones, sites = data["spans"],data["fps"],data["bones"],data["sites"]
    if data["creature"] != "goose" or not data["loop"] or n%2 or len(frames)!=3*n:
        raise ValueError("Require three complete grounded strides")
    request = json.loads((ANIMATION/"goose/compendium"/(data["clip"]+".json")).read_bytes())
    speed = request["speed"]
    stride, swing = reference(data,speed,walk)
    errors = []
    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL",rule,detail)
        if not ok:
            errors.append(rule)

    check("RIG-5",data["limits"], f"{len(frames)} samples")
    time_checks(check,frames,bones,rest["joints"][0][1],fps,book)
    check("FEET-15",math.dist((0,-stride,0),data["travel"])<.0001 and
          abs(stride*fps/n-speed)<.0001,f"{stride:.7f} m at {speed} m/s")
    check("Q28",len(data["active"])==len(frames) and all(any(row) for row in data["active"]),
          "no unsupported sample")
    pairs = data["proximity"]
    check("UPPER-3",len(pairs)==len(frames) and all(x["tested"] and x["gap"]>=0 for x in pairs),
          f'{1000*min(x["gap"] for x in pairs):.4f} mm')
    half = n//2
    for sign,side in enumerate("lr"):
        idx = [sites.index(p) for p in data["feet"][sign]["points"]]
        hip,hock,foot = [bones.index(k+"_"+side) for k in ("thigh","calf","foot")]
        slip = arc = pitch = 0
        heights = []
        # The final right support and initial right swing meet
        # over the seam. Replay their displacement over all three loops.
        for start in range(sign*half, len(frames), n):
            first = frames[start]
            for i in range(half+1):
                index = start+i
                f = frames[index % len(frames)]
                wrap = (0,0,-3*stride if index>=len(frames) else 0)
                slip = max(slip,*(math.dist(first["sites"][j], book.add(f["sites"][j],wrap)) for j in idx))
            for fraction,desired in ((0,125),(.15,112),(1,112)):
                f = frames[(start+round(fraction*half))%len(frames)]["joints"]
                inside = book.angle_deg(book.sub(f[hip],f[hock]),book.sub(f[foot],f[hock]))
                pitch = max(pitch,abs(inside-desired))
            origin = first["joints"][foot]
            for j in range(1,half):
                index = start+half+j
                f = frames[index % len(frames)]
                dx,dy = swing(j/half)
                expected = book.add(origin,(0,dy,-dx-stride*j/n+(3*stride if index>=len(frames) else 0)))
                arc = max(arc,math.dist(f["joints"][foot],expected))
                if 2*j==half:
                    heights.append(min(f["sites"][k][1] for k in idx))
        check("FEET-1",slip<.00005,f"{side} max slip {1000*slip:.6f} mm")
        check("Q29",pitch<.01,f"{side} hock error {pitch:.5f} degrees")
        check("MOVE-3",arc<.0001,f"{side} recorded swing error {1000*arc:.6f} mm")
        check("FEET-10",all(.013-1e-6<=y<=.020+1e-6 for y in heights),f"{side} mid-swing {min(heights)*1000:.5f} mm")
    hold = max(0,.59-.31*speed)
    head = bones.index("head")
    pitch = max(abs(book.angle_deg((0,1,0),book.sub(f["tips"][0],f["joints"][0]))-10) for f in frames)
    check("Q29",pitch<.01,f"pelvis pitch error {pitch:.5f} degrees")
    view = book.sub(rest["tips"][head],rest["joints"][head])
    nod = max(book.angle_deg(view,book.sub(f["tips"][head],f["joints"][head])) for f in frames)
    check("BEAST-8",nod<2,f"head pitch change {nod:.5f} degrees")
    if hold:
        deviation = still = 0
        for i,f in enumerate(frames):
            local = (i%half)/half
            distance = stride/2*(i//half+walk.smooth(local/(1-hold)))
            target = book.sub(frames[0]["joints"][head],(0,0,distance))
            gap = math.dist(f["joints"][head],target)
            deviation = max(deviation,gap)
            if local>=1-hold:
                still = max(still,gap)
        check("Q26",deviation<.0001 and still<.00005,
              f"advances {deviation*1000:.6f} mm, fixed world hold {still*1000:.6f} mm")
    else:
        neck = bones.index("neck_1")
        length = sum(math.dist(rest["joints"][j],rest["joints"][j+1]) for j in range(neck,head))
        delta = max(abs(math.dist(f["joints"][neck],f["joints"][head])-length) for f in frames)
        check("Q26",delta<.0001,f"extension error {1000*delta:.6f} mm")
    return errors


def stroke(data, geometry, hands):
    from compendium_wings import wing_clearance
    rows = geometry["rest_and_samples"][1:]
    frames, beat = data["frames"], data["spans"]//2
    errors = []
    def check(rule, ok, detail):
        print("PASS" if ok else "FAIL",rule,detail)
        if not ok:
            errors.append(rule)
    check("BEAST-11",abs(data["fps"]/beat-14)<.0001 and all(
        frames[i+beat//2]["joints"][0][1]>frames[i]["joints"][0][1]
        for i in range(0,len(frames),beat)),"rise on each Q37 downstroke")
    for side in "lr":
        root = data["bones"].index("upperarm_"+side)
        tip = data["sites"].index("wing_tip_"+side)
        rest = data["rest"]
        span = math.dist(rest["joints"][root],rest["sites"][tip])
        shoulder = [f["joints"][root] for f in frames]
        ext = [math.dist(f["sites"][tip],s) for f,s in zip(frames,shoulder)]
        wrist = geometry["attached"].index("hand_"+side)
        cap = geometry["rest_and_samples"][0]["capsules"][wrist]
        tilt = max(0,37-math.degrees(math.asin(min(1,(min(s[1] for s in shoulder)-max(cap[3],cap[7]))/span))))
        worst = max(abs(math.degrees(math.asin((f["sites"][tip][1]-s[1])/r))
                    -tilt-37*math.cos(i*math.tau/beat))
                    for i,(f,s,r) in enumerate(zip(frames,shoulder,ext)))
        check("BEAST-11",worst<.01,f"{side} stroke centre {tilt:.5f}°, error {worst:.6f}°")
        down = max(abs(x/span-1) for i,x in enumerate(ext) if i%beat<=beat//2)
        up = [ext[i+3*beat//4]/span for i in range(0,len(frames),beat)]
        check("BEAST-11",down<1.e-5 and min(up)>=.3-1e-6 and max(up)<=.4+1e-6,
              f"{side} span error {down:.6f}, folded {max(up):.6f}")
        clear = min(min(c[1]-c[3],c[5]-c[7]) for r in rows for k,c in
                    zip(geometry["attached"],r["capsules"]) if k in
                    ("upperarm_"+side,"lowerarm_"+side,"hand_"+side))
        check("UPPER-3",clear>=0 and min(f["sites"][tip][1] for f in frames)>0,
              f"{side} lowest wing {1000*clear:.4f} mm")
        for bone in ("lowerarm_","hand_"):
            joint = geometry["names"].index(bone+side+".side")
            peak = rows[3*beat//4]["turns"][joint]
            error = max(abs(math.degrees(r["turns"][joint]-
                (0 if i%beat<=beat//2 else peak*(1-math.cos(2*math.tau*i/beat))/2)))
                for i,r in enumerate(rows))
            check("P16",error<.01,f"{bone}{side} max {error:.6f}°")
    space, where = wing_clearance(geometry,hands)
    check("UPPER-3",space>=0,f"minimum gap {1000*space:.6f} mm at {where}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book",required=True,type=Path)
    parser.add_argument("dumps",nargs="+",type=Path)
    parser.add_argument("--faults",action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0,str(unpack(args.book,Path(tmp))))
        import check
        import walk
        errors = []
        for p in args.dumps:
            print(p)
            data = json.loads(p.read_bytes())
            errors.extend(inspect(data,check,walk))
            if data["clip"] == "swim":
                if args.faults:
                    print("WORK-12 displaced recovery")
                    data["frames"][data["spans"]//4]["joints"][data["bones"].index("foot_r")][1] += .01
                    if "Q8/MOVE-3" not in inspect(data,check,walk):
                        raise ValueError("Missed paddle fault")
                continue
            if data["clip"] == "take_off":
                import check_hands
                g = json.loads(p.with_suffix(".json.geometry").read_bytes())
                errors.extend(stroke(data,g,check_hands))
                if args.faults:
                    print("WORK-12 displaced left wing tip")
                    pt = data["frames"][0]["sites"][data["sites"].index("wing_tip_l")]
                    pt[1] -= .01
                    if "BEAST-11" not in stroke(data,g,check_hands):
                        raise ValueError("Missed displaced wing tip")
                    pt[1] += .01
            if args.faults:
                print("WORK-12 displaced print, frozen swing and displaced head")
                mid = data["spans"]//4
                f = data["frames"][mid]
                f["sites"][data["sites"].index("heel_l")][2] += .01
                foot = data["bones"].index("foot_r")
                f["joints"][foot] = data["rest"]["joints"][foot]
                f["joints"][data["bones"].index("head")][1] += .01
                if not {"FEET-1","MOVE-3","Q26"}.issubset(inspect(data,check,walk)):
                    raise ValueError("Missed planted stride error")
        return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
