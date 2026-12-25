from fit import *
import os, sys, tempfile
XA, YA, ZA = (1,0,0), (0,1,0), (0,0,1)
TORSO = tris({'spine','pelvis','clavicle','neck','thigh'})
WHOLE = tris({'spine','pelvis','clavicle','neck','thigh','upperarm'})
def shoulder(s, z):
    m = lerp([(1290, 190), (1370, 188), (1430, 184), (1500, 176)], z); out = []
    for (x0, y0), (x1, y1) in s:
        if abs(x0) > abs(x1): x0, y0, x1, y1 = x1, y1, x0, y0
        if abs(x0) > m: continue
        if abs(x1) > m:
            k = (m-abs(x0))/(abs(x1)-abs(x0)); x1, y1 = x0+(x1-x0)*k, y0+(y1-y0)*k
        out.append([(x0, y0), (x1, y1)])
    return out
body = table(WHOLE, (0,0,0), XA, YA, ZA, 780, 1580, 10, clip=shoulder).soft(1, 1)
CX, CY = 94, -4
legall = tris({'spine','pelvis','clavicle','thigh','calf','foot'})
legone = tris({'thigh','calf','foot','pelvis'}, True)
J = 0
AX, AY, AZ, AO = (.766044,0,.642788), (0,1,0), (-.642788,0,.766044), (182,-12,1440)
lefts = [t for t in tris({'thigh','calf','foot','pelvis'}) if sum(PTS[i][0] for i in t) < 0]
def armmask(s, z):
    if z < -75: return s
    return [q for q in s if not (min(p[0] for p in q) < -8 - max(0, -z-20)*0.5 and True)] or s
arm = table(tris({'upperarm','lowerarm','clavicle'}, True), AO, AX, AY, AZ, -560, 50, 10, clip=armmask).soft(1, 1)

def solidof(name, sf, zs, n, segs, end=None): return loft([(z, [(sf.cx + sf.r(z, TAU*k/n)*math.sin(TAU*k/n), sf.cy + sf.r(z, TAU*k/n)*math.cos(TAU*k/n)) for k in range(n)]) for z in zs], segs)
def band(sf, z0, z1, off, t, n=72, rows=3): return sheet([[sf.at(z, TAU*k/n, off) for k in range(n)] for z in [z0+(z1-z0)*i/rows for i in range(rows+1)]], t, True)
def patch(sf, z0, z1, a0, a1, off, t, m=8, n=8, puff=0, skew=0, tip=0):
    rows = []
    for i in range(n+1):
        v = i/n; row = []
        for j in range(m+1):
            u = j/m; z = z0+(z1-z0)*v + skew*(u-.5) - tip*(1-abs(2*u-1))*(1-v)
            row.append(sf.at(z, a0+(a1-a0)*u, off + puff*(math.sin(PI*u)*math.sin(PI*min(v*1.2, 1)))**.5 if puff else off))
        rows.append(row)
    return sheet(rows, t)
def strip(sf, path, half, off, t, n=2):
    rows = []
    for i, (z, a) in enumerate(path):
        p = sf.at(z, a, off); q = sf.at(*path[min(i+1, len(path)-1)], off); o = sf.at(*path[max(i-1, 0)], off)
        s = unit(cross(sub(q, o), sf.normal(z, a)))
        rows.append([add(p, s, half*(2*j/n-1)) for j in range(n+1)])
    return sheet(rows, t)
def line(path, per=6): return [(a+(c-a)*i/per, b+(d-b)*i/per) for (a,b),(c,d) in zip(path, path[1:]) for i in range(per)] + [path[-1]]
def smax(a, b, p=14): return (a**p + b**p)**(1/p)
def smin(a, b, p=30): return (a**-p + b**-p)**(-1/p)

def trousers():
    crotch = 836
    def section(z):
        if z >= 846: return hull(rays(slice_(legall, (CX,CY,0), XA, YA, ZA, z)))
        r = rays(slice_(legone, (CX,CY,0), XA, YA, ZA, z)); l = rays(slice_(lefts, (-CX,CY,0), XA, YA, ZA, z))
        return hull([max(r[k], l[-k % N]) for k in range(N)])
    zs = [20 + 10*i for i in range(104)]
    skin = Tab(zs, [section(z) for z in zs])
    for i, z in enumerate(zs):
        lim = CX - lerp([(crotch-12, 3), (crotch+4, -14)], z)
        for k in range(N):
            s = math.sin(TAU*k/N)
            if s < -0.05: skin.rows[i][k] = min(skin.rows[i][k], lim/-s)
    skin.soft(2, 1)
    for i in range(len(zs)-2, -1, -1):
        if zs[i] > 480:
            for k in range(N): skin.rows[i][k] = max(skin.rows[i][k], skin.rows[i+1][k] - ((2.6 + 9*smooth(-.5, .6, -math.sin(TAU*k/N))) if zs[i] < 846 else 2.6 if zs[i] < 900 else 4))
    skin.soft(2, 0)
    ease = [(20, 11), (300, 11), (480, 12), (600, 10), (760, 8), (860, 7), (960, 6), (1010, 4), (1050, 4)]
    cut = [(20, 1.0), (300, .97), (480, .93), (640, .86), (800, .5)]
    folds = [
        ([(520, 2.5), (505, 3.1), (512, 3.9)], 7, 4), ([(488, 2.3), (478, 3.2), (492, 4.1)], 7, 4.5), ([(455, 2.6), (452, 3.3), (462, 3.9)], 7, 3),
        ([(545, 2.2), (512, 1.2), (500, .5)], 8, 3), ([(470, 1.6), (440, .9), (430, .2)], 8, 2.6), ([(540, 4.0), (508, 4.9), (500, 5.7)], 8, 3), ([(462, 4.6), (436, 5.4)], 8, 2.6),
        ([(150, 5.6), (138, .3), (150, 1.2)], 8, 4.5), ([(112, 5.0), (100, 5.9), (104, .7)], 8, 5), ([(78, .2), (72, 1.1), (84, 2.0)], 7, 4), ([(176, .8), (160, 1.7), (150, 2.5)], 8, 3.5),
        ([(130, 2.2), (112, 3.1), (120, 4.2)], 8, 4), ([(92, 2.7), (78, 3.6), (88, 4.7)], 7, 3.6), ([(205, 3.4), (186, 4.4), (176, 5.2)], 8, 3), ([(235, 5.8), (215, .5)], 9, 2.4),
        ([(838, 5.35), (800, 5.75), (772, .1)], 9, 3.2), ([(868, 5.6), (850, .1), (842, .6)], 9, 2.8), ([(812, 5.1), (760, 5.5), (715, 5.9)], 9, 2.4),
        ([(845, 4.0), (800, 3.6), (775, 3.0)], 9, 3.4), ([(820, 4.2), (765, 3.8), (725, 3.3)], 9, 2.8), ([(790, 3.4), (782, 2.8), (792, 2.2)], 9, 2.4),
    ]
    hem = 34
    low = lambda a: 53 + 19*math.cos(a)
    def base(z, a, off=0, xs=((crotch-14, 4), (crotch+4, -7))):
        r = skin(z, a) + lerp(ease, z)
        k = lerp(cut, z); c, s = math.cos(a), math.sin(a)
        e = k / math.sqrt((s/(74 if s > 0 else 68))**2 + (c/(84 if c > 0 else 82))**2)
        r = smax(r, e) - off
        lim = CX - lerp(xs, z)
        return smin(r, lim/-s) if s < -0.05 else r
    def outer(z, a):
        r = base(z, a); f = fold(folds, z, a, r)
        r += 1.2*(1 - smooth(low(a)+16, low(a)+27, z))
        g = r + f; s = math.sin(a); lim = CX - lerp([(crotch-14, 4), (crotch+4, -7)], z)
        return min(g, max(r, lim/-s)) if s < -0.05 else g
    zs = span(hem-6, 260, 7)+span(275, 420, 16)[0:]+span(430, 560, 8)+span(575, 700, 16)+span(710, crotch-14, 10)+span(crotch-8, crotch+8, 4)+span(crotch+16, 998, 13)
    o, i = Surf(outer, CX, CY), Surf(lambda z, a: base(z, a, 2.4 + .05*(J//2), ((crotch-14, 6.4), (crotch-3, 6.4), (crotch+6, -12))), CX, CY)
    t = Text()
    t.help('_leg', solidof('leg', o, zs, 96, 84))
    t.help('_room', solidof('room', i, [hem-18] + span(hem, 700, 26) + span(710, crotch-14, 10) + span(crotch-8, crotch+8, 4) + span(crotch+16, 1022, 13) + [1040], 96, 84))
    t.part('cloth', f'_leg | mirror(x) | cut(_room | mirror(x)) | cut(box(600,600,200) | move(0,0,-100) | rot(13.04,0,0) | move(0,-4,{53.2+.31*(J//2):.2f}))', (.30,.29,.25))
    hips = table(legall, (0,0,0), XA, YA, ZA, 850, 1050, 10).soft(2, 1)
    w = Surf(lambda z, a: hips(z, a) + lerp(ease, z))
    t.help('_band', band(w, 989 + .35*(J % 5), 1026, .1 + .08*(J % 7), 6.8, 88 - 4*(J % 3), 3))
    loops = []
    for n, a in enumerate((.42, 1.25, 2.35, PI, TAU-2.35, TAU-1.25, TAU-.42)):
        rows = [(980, 2.2), (984, 4.6), (992, 5.2), (1005, 5.2), (1018, 5.2), (1026, 4.6), (1030, 2.2)]
        h = 5/110
        o = w.normal(1005, a); t.help(f'_loop{n}', sheet([[add(w.raw(z, a+h*j), (o[0], o[1], 0), f) for j in (-1, 0, 1)] for z, f in rows], 2.2)); loops.append(f'_loop{n}')
    t.help('_fly', patch(w, 872, 984, -.02, .30, .5, 2.4, 6, 10, tip=0))
    welt = strip(w, line([(978, .62), (930, .95), (885, 1.22)], 5), 5, .5, 2.6)
    t.help('_welt', welt)
    t.help('_seat', patch(w, 862, 962, PI-.80, PI-.26, .5, 2.6, 9, 9, skew=6, tip=10))
    c = (.26,.25,.215)
    t.part('waistband', '_band', c); t.part('loops', join(loops), c); t.part('fly', '_fly', c)
    t.part('welts', '_welt | mirror(x)', c); t.part('pockets', '_seat | mirror(x)', c)
    p = w.at(1005, .10, 5)
    t.part('button', f'cyl(8.5, 4, segs=20, axis=y) | move({num(p[0])},{num(p[1])},{num(p[2])})', (.23,.20,.16), .5)
    t.write('trousers')

def meridian(sf, a, z, s):
    step = -1 if s > 0 else 1; go = 0; p = sf.raw(z, a)
    while go < abs(s):
        q = sf.raw(z+step, a); go += math.dist(p, q); p = q; z += step
        if not 780 < z < 1578: break
    return z
def neckline(sf, e, a):
    lo, hi = 1400, 1575
    for _ in range(30):
        m = (lo+hi)/2
        if sf.r(m, a) > e(a): lo = m
        else: hi = m
    return lo
def ell(f, b, w): return lambda a: 1/math.sqrt((math.sin(a)/w)**2 + (math.cos(a)/(f if math.cos(a) > 0 else b))**2)
def prism(e, z0, z1, n=56): return f'extrude2d({L([(e(TAU*k/n)*math.sin(TAU*k/n), e(TAU*k/n)*math.cos(TAU*k/n)) for k in range(n)][::-1])},{z0},{z1})'
PLACE = ' | rot(0,-40,0) | move(182,-12,1440)'
def onarm(p): return add(add(add(AO, AX, p[0]), AY, p[1]), AZ, p[2])

def upper(t, e_body, e_arm, hem, end, thick, drop, bf, af, neck, hemstep, wedge='', opening=0):
    b = Tab(body.zs, [list(r) for r in body.rows])
    for i in range(len(b.zs)-2, -1, -1):
        for k in range(N):
            if b.zs[i] < 1400: b.rows[i][k] = max(b.rows[i][k], b.rows[i+1][k] - drop)
    b.soft(1, 1)
    base = lambda z, a: b(z, a) + lerp(e_body, z)
    flat = base
    base = lambda z, a: max(flat(z, a), flat(z - 10*smooth(1410, 1450, z), a))
    open_ = lambda z, a: base(z, a) + smooth(.05, .35, abs((a+PI) % TAU - PI) if wedge else 1)*fold(bf, z, a, 140) + (1.1 if z < hem+hemstep else 0)
    necks = {}
    def outer(z, a):
        k = round(a % TAU, 4)
        if k not in necks: necks[k] = neckline(Surf(open_), neck, a)
        r = open_(z, a)
        return min(r, neck(a) - 3) if z > necks[k] + 12 else r
    abase = lambda z, a: smax((arm(z, a) + lerp(e_arm, -z) + 4*smooth(30, -10, -z))*lerp([(-62, .35), (-50, .72), (-34, .95), (-20, 1)], -z), opening*lerp([(200, 0), (380, 1)], -z) + .1)
    aouter = lambda z, a: abase(z, a) + fold(af, -z, a, 55) + (1.0 if -z > end-hemstep*.8 else 0)
    o, i = Surf(outer), Surf(lambda z, a: min(base(z, a), base(z + thick, a)) - thick)
    ao, ai = Surf(aouter, put=onarm), Surf(lambda z, a: abase(z, a) - thick, put=onarm)
    zs = [hem, hem+hemstep/2, hem+hemstep-1, hem+hemstep+1] + span(hem+hemstep+10, 1330, 13) + span(1342, 1540, 11)
    ts = [end, end-hemstep*.4, end-hemstep*.8+.8, end-hemstep*.8-1] + span(end-hemstep*.8-9, 30, 9) + span(21, -30, 8) + [-38, -46, -54, -61]
    t.help('_trunk', solidof('', o, zs, 96, 96)); t.help('_sleeve', solidof('', Surf(aouter), sorted(-x for x in ts), 64, 56) + PLACE)
    t.help('_inside', solidof('', i, [hem-12] + span(hem, 1330, 26) + span(1342, 1540, 11) + [1552], 96, 96))
    t.help('_armhole', solidof('', Surf(lambda z, a: abase(z, a) - thick), sorted(-x for x in [end+12, end] + [x for x in ts[4:] if x > -22 - 1.1*J]), 64, 56) + PLACE)
    t.help('_neck', prism(lambda a: neck(a) + .17*J, 1380, 1600))
    ops = ['add(_sleeve | mirror(x))', 'cut(_inside)', 'cut(_armhole | mirror(x))', 'cut(_neck)']
    if wedge: ops.insert((0, 4, 3, 2)[J % 4], wedge[3:])
    return '_trunk | ' + ' | '.join(ops), o, ao

def tshirt():
    t = Text()
    bf = [([(1080, 1.0), (1040, .4), (1020, 5.9)], 10, 3), ([(1000, 1.5), (975, .8), (968, .1)], 10, 3.2), ([(1040, 5.3), (1000, 5.8), (985, .2)], 10, 2.8), ([(940, 5.0), (925, 5.7)], 10, 2.6),
          ([(1335, 1.15), (1290, .85), (1250, .6)], 10, 3), ([(1335, TAU-1.15), (1290, TAU-.85), (1250, TAU-.6)], 10, 3), ([(1310, 1.4), (1240, 1.25), (1180, 1.2)], 11, 2.6), ([(1310, TAU-1.4), (1240, TAU-1.25), (1180, TAU-1.2)], 11, 2.6),
          ([(1080, 2.2), (1050, 2.9), (1045, 3.7)], 10, 3), ([(1010, 2.0), (1000, 2.8), (1015, 3.9)], 10, 3), ([(1330, 2.1), (1280, 2.5), (1240, 2.8)], 10, 2.6), ([(1330, TAU-2.1), (1280, TAU-2.5), (1240, TAU-2.8)], 10, 2.6)]
    af = [([(70, 5.0), (105, 5.7), (120, .4)], 8, 2.6), ([(75, 4.4), (115, 3.7), (130, 2.9)], 8, 2.6), ([(120, 5.0), (150, 5.6)], 8, 2)]
    neck = ell(66, 80, 92)
    e, o, ao = upper(t, [(840, 9), (1000, 8), (1200, 7), (1330, 8), (1450, 8), (1500, 4)], [(-40, 9), (20, 11), (60, 13), (110, 10), (190, 11)], 868, 196, 1.8, 1.3, bf, af, neck, 18)
    t.part('cloth', e, (.42,.43,.40), .95)
    n = 72; rows = []
    for s, f in ((-5, .5+.07*J), (-1, .7), (4, .9+.05*J), (10, .8), (15, .5)):
        rows.append([o.at(meridian(o, TAU*k/n, neckline(o, neck, TAU*k/n), s), TAU*k/n, f) for k in range(n)])
    t.part('collar', sheet(rows[::-1], 3, True), (.36,.37,.345), .95)
    t.write('tshirt')

def jacket():
    t = Text()
    bf = [([(1090, 1.3), (1060, .9), (1050, .55)], 12, 4), ([(1030, 1.5), (1000, 1.0), (985, .55)], 12, 4), ([(1080, TAU-1.4), (1045, TAU-.9), (1040, TAU-.55)], 12, 4), ([(1010, TAU-1.5), (985, TAU-.9)], 12, 4),
          ([(1330, 1.35), (1250, 1.2), (1170, 1.25)], 13, 4), ([(1330, TAU-1.35), (1250, TAU-1.2), (1170, TAU-1.25)], 13, 4), ([(1090, 2.0), (1055, 2.7), (1050, 3.5)], 12, 4.4), ([(1040, 1.9), (1010, 2.7), (1015, 3.6), (1035, 4.3)], 12, 4.4),
          ([(1340, 2.0), (1280, 2.35), (1210, 2.6)], 12, 4), ([(1340, TAU-2.0), (1280, TAU-2.35), (1210, TAU-2.6)], 12, 4), ([(930, 1.7), (905, 2.3)], 12, 3), ([(935, TAU-1.6), (905, TAU-2.2)], 12, 3)]
    af = [([(262, 5.2), (278, 6.1), (270, .9)], 8, 4.2), ([(300, 5.0), (308, 5.9), (296, .8)], 8, 4.4), ([(332, 5.4), (338, .1), (322, .9)], 8, 3.4), ([(240, 5.6), (250, .3)], 8, 3), ([(255, 1.4), (285, 2.2), (290, 3.1)], 9, 3.4), ([(320, 1.3), (312, 2.2), (322, 3.2)], 9, 3),
          ([(80, 4.9), (120, 5.6), (140, .3)], 10, 3.8), ([(85, 4.4), (130, 3.7), (150, 2.9)], 10, 3.8), ([(170, 5.0), (195, 5.8)], 10, 3), ([(420, 5.5), (432, .4), (424, 1.4)], 8, 2.8), ([(455, 3.6), (462, 4.6), (450, 5.6)], 8, 2.8), ([(395, 2.2), (405, 3.2)], 9, 2.6)]
    neck = ell(74, 88, 100)
    hem = 800
    wedge = f' | cut(extrude2d([({.7+.3*J},{1345.3+.7*J}),({62.3+.2*J},1475.2),({62.3+.2*J},1600),(-61.4,1600),(-61.4,1474.6)],-260,0) | rot(90,0,0))'
    e, o, ao = upper(t, [(790, 20), (900, 17), (1050, 17), (1200, 15), (1380, 12), (1550, 9)], [(-40, 11), (60, 14), (300, 15), (548, 12)], hem, 527, 2.8, 1.1, bf, af, neck, 24, wedge, 41)
    t.part('cloth', e, (.33,.35,.26))
    a0 = .50; n = 56; rows = []
    prof = [(-3, 0, .8), (8, -1.5, 0), (18, -1, 0), (26, 2, 0), (29, 6, 0), (26, 11, 0)]
    pts = []
    for j in range(n+1):
        a = a0 + (TAU-2*a0)*j/n; z = neckline(o, neck, a); p = o.raw(z, a); h = (math.sin(a), math.cos(a), 0)
        front = smooth(1.5, .5, min(a, TAU-a)) if min(a, TAU-a) < 1.5 else 0
        hi = 1 - .35*front
        col = [add(add(p, h, x), ZA, zz*hi) for zz, x, _ in prof]
        for s, f in ((16, 9 - 2*front), (30, 6.5), (44 + 16*front, 4.5)):
            col.append(o.at(meridian(o, a, z, s), a - math.copysign(.0 + .10*front*(s > 40), math.sin(a)), f))
        pts.append(col)
    t.help('_collar', sheet([[pts[j][i] for j in range(n+1)] for i in range(len(pts[0]))], 3.2))
    fr = [(z, o.x(z, 0)) for z in span(hem+3, 1342, 13)]
    t.help('_placket', sheet([[o.at(z, d/110, (1.0 if abs(d) > 10 else 1.5) + .09*J if abs(d) < 22 else .4) for d in (-23, -20, -8, 8, 20, 23)] for z, _ in fr], 3.8))
    t.help('_pocket', patch(o, 1168, 1296, o.x(1230, 34), o.x(1230, 128), .9, 3.8, 10, 10, puff=3.4))
    t.help('_flap', patch(o, 1272, 1316, o.x(1280, 31), o.x(1280, 131), 5.6, 3.6, 10, 5, tip=12))
    t.help('_cuff', band(Surf(ao.r, put=onarm), -550.5, -506-.4*J, .8+.05*J, 4.2, 48, 4))
    c = (.285,.305,.225)
    for k, e in dict(placket='_placket', collar='_collar', pockets='_pocket | mirror(x)', flaps='_flap | mirror(x)', cuffs='_cuff | mirror(x)').items(): t.part(k, e, (.315,.335,.247) if k == 'pockets' else c)
    bs = []
    for z in (1318, 1215, 1110, 1005, 900):
        p = o.at(z, 0, 4); bs.append(f'(cyl(7.5, 4, segs=16, axis=y) | move({P(p)[1:-1]}))')
    a = o.x(1270, 81); p, q = o.at(1270, a, 9), o.normal(1270, a)
    bs.append(f'(cyl(6.5, 4, segs=16, axis=y) | rot(0,0,{num(-math.degrees(math.atan2(q[0], q[1])))}) | move({P(p)[1:-1]}) | mirror(x))')
    t.part('button', join(bs), (.17,.16,.13), .5)
    t.write('field_jacket')
FX, FY, FZ = (1,0,0), (0,0,1), (0,-1,0)
def boots():
    cx, cz = 103, 36
    fts = tris({'foot','calf'}, True); only = tris({'foot'}, True); lft = [t for t in tris({'foot','calf'}) if PTS[t[0]][0] < 0]
    zs = [-190+10*i for i in range(27)]; rows = []
    for z in zs:
        y = -z; r = rays(slice_(fts if y > -12 else only, (cx,0,cz), FX, FY, FZ, z))
        lim = lerp([(-62, 34), (-30, 62), (25, 72), (60, 48), (110, 36), (200, 26)], y)
        rows.append(hull([min(r[k], lim/max(math.cos(TAU*k/N), .05)) if math.cos(TAU*k/N) > 0 else r[k] for k in range(N)]))
    foot = Tab(zs, rows).soft(1, 1)
    def upper(z, a, off=0):
        y = -z; c, s = math.cos(a), math.sin(a)
        r = foot(z, a) + 6.5
        e = 1/((abs(s)/(47 if s > 0 else 46))**3 + (abs(c)/(34*lerp([(110, 1), (195, .72)], y) if c > 0 else 34))**3)**(1/3)
        r = max(r, e*lerp([(-70, .5), (-40, .72), (0, .87), (60, .96), (150, 1), (200, .82)], y))
        k = 1
        if y > 176: k = math.sqrt(max(1-((y-176)/36)**2, .02))
        if y < -46: k = math.sqrt(max(1-((-46-y)/27)**2, .02))
        r = r*k - 3.5*smooth(14, -14, y)
        return min(r, 34/-c) if c < 0 and -c*r > 34 else r
    ys = [210.5, 208, 203, 196, 187] + span(176, -46, 9) + [-54, -62, -68, -72]
    f = Surf(upper, 0, 0)
    t = Text()
    t.help('_foot', loft([(-y, [(upper(-y, TAU*k/72)*math.sin(TAU*k/72), upper(-y, TAU*k/72)*math.cos(TAU*k/72)) for k in range(72)]) for y in ys], 64) + f' | rot(90,0,0) | move({cx},0,{cz})')
    lx, ly = 96, -10
    zs = [30+10*i for i in range(22)]; rows = []
    for z in zs:
        r = rays(slice_(fts, (lx,ly,0), XA, YA, ZA, z)); l = rays(slice_(lft, (-lx,ly,0), XA, YA, ZA, z))
        lim = lerp([(40, 88), (70, 74), (100, 60), (140, 60)], z)
        rows.append(hull([min(max(r[k], l[-k % N]), lim if math.cos(TAU*k/N) > 0 else 99) for k in range(N)]))
    leg = Tab(zs, rows).soft(2, 1)
    folds = [([(118, .9), (108, 1.6), (112, 2.4)], 6, 2), ([(118, -.9), (108, -1.6), (112, -2.4)], 6, 2), ([(96, 1.2), (88, 1.9)], 6, 1.6), ([(96, -1.2), (88, -1.9)], 6, 1.6)]
    top = 196
    shaft = lambda z, a: smax(leg(z, a) + 6.5, 45*lerp([(60, 0), (110, 1)], z)+.1) + fold(folds, z, a, 48) + (2.2*smooth(top-24, top-19, z))
    plain = shaft
    def shaft(z, a):
        r = plain(z, a); c, q = math.cos(a), math.sin(a)
        r += max(0, smax(r, 1/math.sqrt((q/43)**2 + (c/70)**2), 20) - r)*smooth(150, 62, z)*smooth(.75, -.1, c)
        return min(r, 60/max(c, .2)) if z < 36 else r
    s = Surf(shaft, lx, ly)
    zz = [12, 22, 33, 38, 46] + span(54, 172, 7) + [175, 178, 185, top-3, top]
    t.help('_shaft', solidof('', s, zz, 64, 56))
    room = Surf(lambda z, a: leg(z, a) + 6.5 - 4.2 if z < 110 else smax(leg(z, a) + 6.5, 45.1) - 4.2, lx, ly)
    t.help('_room', solidof('', room, [118, 135, 150, 165, 180, top+8], 40, 40))
    def outside(x, y, z):
        q = (x-cx, z-cz); r = math.hypot(*q); a = math.atan2(q[0], q[1])
        if -81 < y < 210 and r < upper(-y, a): return False
        q = (x-lx, y-ly); return not (34 < z < top and math.hypot(*q) < shaft(z, math.atan2(*q)))
    def front(th, x, off):
        o = (0, 0, 62); d = (0, math.cos(th), math.sin(th)); r = 160
        while r > 20 and outside(x, o[1]+d[1]*r, o[2]+d[2]*r): r -= .5
        return (x, o[1]+d[1]*(r+off), o[2]+d[2]*(r+off))
    c = (.165,.125,.095)
    t.part('upper', f'_foot | add(_shaft) | cut(_room) | mirror(x)', c, .6)
    out = []
    for y in span(-81, 209, 7):
        r = max(upper(-y, a) * math.sin(a) for a in (PI/2-.35, PI/2-.15, PI/2, PI/2+.2, PI/2+.4)); l = max(-upper(-y, a) * math.sin(a) for a in (-PI/2-.4, -PI/2-.2, -PI/2, -PI/2+.15, -PI/2+.35))
        out.append((y, r, l))
    edge = [(cx + r, y) for y, r, l in out if y > -40] + [(cx, 210)] + [(cx - l, y) for y, r, l in out[::-1] if y > -40]
    heel = [(lx + shaft(24, TAU*k/48)*math.sin(TAU*k/48), ly + shaft(24, TAU*k/48)*math.cos(TAU*k/48)) for k in range(48)]
    rim = rays([(q[i-1], q[i]) for q in (edge, heel) for i in range(len(q))], cx-3, 45, 72)
    rim = [(rim[i-1] + 2*rim[i] + rim[(i+1) % 72])/4 for i in range(72)]
    ring2 = lambda g: [(cx-3 + (rim[i]+g)*math.sin(TAU*i/72), 45 + (rim[i]+g)*math.cos(TAU*i/72)) for i in range(72)]
    t.help('_sole', loft([(-4, ring2(1.5)), (-1.5, ring2(4)), (12, ring2(4.4)), (15.5, ring2(2.6)), (17, ring2(-2))], 72))
    t.part('sole', f'_sole | cut(box(200,56,20) | move({cx},8,-10.2)) | mirror(x)', (.07,.065,.06), .85)
    ths = [.60, .80, 1.00, 1.17, 1.31]
    P0 = lambda i, x, off: front(ths[i], x, off)
    hi = [135, 150, 165, 179]
    pts = [(lambda x, off, th=th: front(th, x, off)) for th in ths] + [(lambda x, off, z=z: next((x, ly+r+off, z) for r in [90-.5*k for k in range(140)] if not outside(x, ly+r, z))) for z in hi]
    n = len(pts); bars = []
    for i, p in enumerate(pts): bars.append([p(lx-15, 1.2), p(lx-8, 2.6), p(lx, 3), p(lx+8, 2.6), p(lx+15, 1.2)])
    for i in range(n-1):
        bars.append([pts[i](lx-15, 1.2), add(tuple((u+v)/2 for u, v in zip(pts[i](lx-5, 0), pts[i+1](lx-5, 0))), unit(sub(pts[i](lx, 9), pts[i](lx, 0))), 4.4), pts[i+1](lx+15, 1.2)])
    e = pts[-1](lx, 3)
    for sg in (-1, 1):
        bars.append([e, add(e, (sg*10, 5, 5)), add(e, (sg*22, 5, 1)), add(e, (sg*24, 3, -9)), add(e, (sg*12, 3, -9)), add(e, (sg*2, 2, -2))])
        bars.append([e, add(e, (sg*7, 5, -10)), add(e, (sg*11, 4, -26))])
    t.part('laces', ' | '.join([f'{tube(bars[0], 1.7, 6)}'] + [f'add({tube(b, 1.7, 6)})' for b in bars[1:]]) + ' | mirror(x)', (.30,.27,.21), .95)
    eye = []
    for p in pts:
        for sg in (-1, 1):
            q, o = p(lx+sg*17, 0), p(lx+sg*17, 3); d = unit(sub(o, q)); eye.append(f'(torus(3.4, 1.2, segs=12) | rot({num(-math.degrees(math.atan2(d[1], d[2])))},0,0) | move({P(add(q, d, .8))[1:-1]}))')
    t.part('eyelets', join(eye) + ' | mirror(x)', (.42,.38,.30), .4, .8)
    cap = [[] for _ in range(3)]
    for a in span(-1.75, 1.75, .15):
        for i, (y, off) in enumerate(((139, .2), (142.5, 1.0), (146, .2))):
            yy = y - 10*math.cos(a)**2; r = upper(-yy, a) + off; cap[i].append((cx + r*math.sin(a), yy, cz + r*math.cos(a)))
    t.part('seams', sheet(cap, 1.8) + ' | mirror(x)', (.14,.105,.08), .6)
    t.write('boots')

def waist():
    ease = 7.2
    hips = table(tris({'spine','pelvis','clavicle','thigh'}), (0,0,0), XA, YA, ZA, 850, 1050, 10).soft(2, 1)
    return Surf(lambda z, a: hips(z, a) + ease)
def belt():
    w = waist(); t = Text(); m = 1005
    flat = Surf(lambda z, a: w.r(m, a)*.7 + w.r(z, a)*.3)
    t.part('strap', sheet([[flat.at(z, TAU*k/96, f) for k in range(96)] for z, f in ((986, .4), (988, 1.2), (m, 1.4), (1022, 1.2), (1024, .4))], 3.6, True), (.17,.115,.075), .55)
    t.part('tail', sheet([[flat.at(m-16+32*v, a, 4.6 + 1.2*math.sin(PI*min(max((a+.72)/.8, 0), 1))) for a in [(-.75 + .10*(2*v-1)**2) + (.91 - .10*(2*v-1)**2)*u/13 for u in range(14)]] for v in (0, .25, .5, .75, 1)], 3.4), (.17,.115,.075), .55)
    y = flat.r(m, 0)
    t.part('buckle', f'box(50,4.5,50) | bevel(all,1.4) | cut(box(34,20,37)) | add(box(19,3.4,4.4) | move(11,2.6,0)) | move(2,{num(y+8.4)},{m})', (.55,.52,.45), .35, .9)
    a = -.42
    t.part('keeper', sheet([[flat.at(m+z, a+d/115, f) for d in (-5, 0, 5)] for z, f in ((-22, 2), (-21.5, 7), (-18, 9.6), (0, 10.2), (18, 9.6), (21.5, 7), (22, 2))], 2.2), (.15,.10,.065), .55)
    t.write('belt')

def cap():
    hd = tris({'head','neck'}); y0 = 0
    skull = table(hd, (0,y0,0), XA, YA, ZA, 1600, 1780, 5)
    for i, z in enumerate(skull.zs):
        for k in range(N):
            c = math.cos(TAU*k/N)
            if z < 1700 and c < .2: skull.rows[i][k] = min(skull.rows[i][k], skull(1700, TAU*k/N) + 3)
    skull.soft(2, 2)
    low = lambda a: 1689 - 9*(1-math.cos(a))
    t = Text(); ribs = 44
    crown = lambda z, a: skull(z, a) + 6
    def shell(off, lift):
        def r(z, a):
            zz = z - lift*smooth(1700, 1760, z); f = min(1, math.sqrt(max(1781.5-zz, 0)/16.5))
            return max((skull(zz, a) if zz <= 1765 else skull(1765, a)*f) + off*min(1, f*1.6), 2)
        return r
    out = shell(7, 9); inn = shell(4.4, 5)
    rib = lambda a, amp: amp*abs(math.cos(ribs*a/2))
    zs = span(1700, 1762, 9) + [1768, 1774, 1779, 1783, 1786.5, 1788.6, 1789.8, 1790.4]
    o = lambda z, a: out(z, a) + rib(a, 1.1*smooth(1791, 1770, z)+.0)
    t.help('_crown', solidof('', Surf(o, 0, y0), zs, 176, 128))
    t.help('_head', solidof('', Surf(inn, 0, y0), [1690] + span(1702, 1762, 15) + [1770, 1777, 1782, 1785, 1786.3], 48, 48))
    t.part('crown', '_crown | cut(_head)', (.23,.25,.28), .98)
    s = Surf(lambda z, a: skull(min(z, 1745), a), 0, y0); rows = []
    for v, f in ((0, 5.2), (.06, 7.6), (.3, 9), (.6, 9.2), (.9, 8.6), (1, 6.6)):
        rows.append([add(s.raw(low(a) + 46*v, a), (math.sin(a), math.cos(a), 0), f + rib(a, 1.7)) for a in [TAU*k/176 for k in range(176)]])
    t.part('brim', sheet(rows, 4.2, True), (.20,.22,.25), .98)
    t.write('knit_cap')

def gloves():
    J = {b['name']: b for b in json.loads((ROOT/'assets/skeletons/humanoid.json').read_text())['bones']}
    at = lambda n, k='at': (-J[n][k][0]*1000, -J[n][k][2]*1000, J[n][k][1]*1000)
    right = lambda g: [t for t in tris(g) if PTS[t[0]][0] > 0]
    def frame(p, q, side):
        Z = unit(sub(q, p)); X = unit(sub(side, tuple(Z[i]*dot(side, Z) for i in range(3)))); return X, cross(Z, X), Z
    def euler(X, Y, Z):
        ry = math.asin(-max(-1, min(1, X[2]))); return tuple(num2(math.degrees(v)) for v in (math.atan2(Y[2], Z[2]), ry, math.atan2(X[1], X[0])))
    num2 = lambda v: f'{v:.3f}'
    t = Text(); names = []; tubes = []; gloves.tubes = tubes
    def put(F, p): return ' | rot(' + ','.join(euler(*F)) + f') | move({P(p)[1:-1]})'
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        p, q = at(f+'_01_l'), at(f+'_03_l', 'end'); m = at(f+'_02_l')
        F = frame(p, q, (0, 1, 0) if f != 'thumb' else (1, 0, 0)); L_ = math.dist(p, q)
        bs = right({f}); start = -14 if f != 'thumb' else 4
        rows = []; last = None
        for z in span(start, L_ + 16, 4):
            sl = slice_(bs, p, *F, z)
            if not sl: continue
            xs = [v for g in sl for v in g]; cx = (min(v[0] for v in xs)+max(v[0] for v in xs))/2; cy = (min(v[1] for v in xs)+max(v[1] for v in xs))/2
            r = rays(sl, cx, cy, 24)
            if not r: continue
            r = hull(r)
            if last and sum(r) < .35*sum(last[2]) and z < L_*.8: continue
            rows.append([z, (cx, cy), r]); last = rows[-1]
        while len(rows) > 6 and sum(rows[-1][2]) < (.66 if f != 'thumb' else .4)*max(sum(q[2]) for q in rows[-6:]): rows.pop()
        ex = 1.7
        ring = lambda c, r, g, k=1: [(c[0] + (r[i]+g)*k*math.sin(TAU*i/24), c[1] + (r[i]+g)*k*math.cos(TAU*i/24)) for i in range(24)]
        sec = [(z, ring(c, [(r[i-1]+2*r[i]+r[(i+1) % 24])/4 for i in range(24)], ex)) for z, c, r in rows]
        z, c, r = rows[-1]
        sec += [(z+3, ring(c, r, ex, .9)), (z+5.4, ring(c, r, ex, .68)), (z+6.8, ring(c, r, ex, .36))]
        if f != 'thumb' or True:
            z, c, r = rows[0]
            sec = ([(z-24, ring(c, r, 0, .8)), (z-13, ring(c, r, ex+.8))] if f != 'thumb' else [(z-20, ring(c, r, 0, .7)), (z-10, ring(c, r, ex, .95))]) + sec
        tubes.append((p, F, sec)); t.help('_'+f, loft(sec, 20) + put(F, p)); names.append('_'+f)
    p, q = at('hand_l'), at('middle_01_l'); d = unit(sub(q, p)); F = frame(p, q, (0, 1, 0))
    hs = [t_ for t_ in right({'hand','meta','lowerarm','thumb','index','middle','ring','pinky'})]
    F = frame(add(p, d, -10), q, (0, 1, 0)); LL = math.dist(p, q)
    zs = [-66+6*i for i in range(int((LL+66)/6)+2)]; rows = []
    every = right({'hand','meta','lowerarm','thumb','index','middle','ring','pinky'}); far = lambda w: [t for t in every if all(not any(x in MAIN[i] for x in w) for i in t)]; palmonly = far(('_02', '_03', 'thumb')) ; webbed = far(('_02_c', '_03', 'index_02', 'middle_02', 'ring_02', 'pinky_02', 'thumb_02'))
    for z in zs: 
        r = rays(slice_(webbed if z < 84 else palmonly, p, *F, z)); rows.append(hull(r) if r else None)
    good = [i for i, r in enumerate(rows) if r]; rows = [r or rows[min(good, key=lambda g: abs(g-i))] for i, r in enumerate(rows)]
    palm = Tab(zs, rows).soft(1, 1)
    o = Surf(lambda z, a: palm(z, a) + 2.4 + 7*math.exp(-((z-71)/13)**2 - (((a-2.0+PI) % TAU - PI)/.42)**2) + 1.5*smooth(-30, -52, z) + (.9 if z < -51 else 0))
    end = LL + 7
    pz = [-62, -57, -52, -50] + span(-45, end, 6)
    sec = [(z, polar(o.r, z, 48)) for z in pz] + [(end+4, [(x*.95, y*.86) for x, y in polar(o.r, end, 48)]), (end+8, [(x*.86, y*.6) for x, y in polar(o.r, end, 48)])]
    t.help('_palm', loft(sec, 40) + put(F, p))
    gloves.palm = (p, F, o, end)
    i_ = Surf(lambda z, a: palm(z, a) + .3 + 1.2*smooth(-30, -52, z))
    t.help('_wrist', solidof('', i_, [-70, -62, -50, -40, -28], 32, 32) + put(F, p))
    t.part('leather', f'_palm | cut(_wrist) | ' + ' | '.join(f'add({n})' for n in names) + ' | mirror(x)', (.21,.165,.12), .75)
    pf = Surf(o.r, put=lambda v: add(add(add(p, F[0], v[0]), F[1], v[1]), F[2], v[2]))
    t.part('strap', sheet([[pf.at(z, TAU*k/40, f) for k in range(40)] for z, f in ((-33, .2), (-31, .7), (-25, .7), (-23, .2))], 2.8, True) + ' | mirror(x)', (.17,.13,.095), .75)
    t.write('gloves')
MAKERS = dict(boots=boots, trousers=trousers, belt=belt, tshirt=tshirt, field_jacket=jacket, gloves=gloves, knit_cap=cap)
if __name__ == '__main__':
    import subprocess
    names = sys.argv[1:] or list(MAKERS)
    forma = os.environ.get('FORMA')
    if not forma or any(n not in MAKERS for n in names): sys.exit('usage: FORMA=PROGRAM make.py [NAME...]\nnames: ' + ', '.join(MAKERS))
    for n in names:
        for J in range(14):
            Text.THIN = {k: f' | decimate({(.62 if n == "field_jacket" else .42)+.012*J:.3f})' for k in ('cloth', 'upper', 'leather', 'crown', 'brim')}
            MAKERS[n]()
            with tempfile.TemporaryDirectory() as work:
                r = subprocess.run([forma, 'eval', '--no-strict', '--out', f'{work}/{n}.glb', str(OUT/f'{n}.forma')], capture_output=True, text=True)
            bad = [l[:160] for l in (r.stdout+r.stderr).split('\n') if l.startswith(('WARN', 'ERR:'))]
            if not bad: break
        print(n, 'ok' if not bad else bad, flush=True)
