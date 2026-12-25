import json, math, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'assets/clothes'
PI, TAU = math.pi, 2 * math.pi

def load(level=1):
    f = (ROOT / 'assets/bodies/human.mesh').read_bytes()
    n = struct.unpack('<I', f[4:8])[0]
    h = json.loads(f[8:8 + n]); at = (8 + n + 3) // 4 * 4
    for i, l in enumerate(h['levels']):
        p, t = l['points'], l['triangles']
        if i == level:
            P = struct.unpack_from(f'<{p*3}f', f, at)
            I = f[at + p*24: at + p*28]; W = f[at + p*28: at + p*32]
            T = struct.unpack_from(f'<{t*3}I', f, at + p*36)
            pts = [(P[k*3]*1000, -P[k*3+2]*1000, P[k*3+1]*1000) for k in range(p)]
            main = [h['bones'][I[k*4 + max(range(4), key=lambda j: W[k*4+j])]] for k in range(p)]
            return pts, main, [T[k:k+3] for k in range(0, t*3, 3)], l['parts']
        at += p*36 + t*12
PTS, MAIN, TRI, PARTS = load(1)
def group(b):
    b = b.replace('_l', '').replace('_r', '')
    for k, v in dict(upperarm='upperarm', lowerarm='lowerarm', thigh='thigh', calf='calf', foot='foot', ball='foot', hand='hand', clavicle='clavicle', pelvis='pelvis', spine='spine', neck='neck', head='head', index='index', middle='middle', ring='ring', pinky='pinky', thumb='thumb').items():
        if b.startswith(k): return ('meta' if 'metacarpal' in b else v)
    return b
GR = [group(b) for b in MAIN]
def tris(groups, right=False):
    return [t for t in TRI if all(GR[i] in groups for i in t) and (not right or sum(PTS[i][0] for i in t) > 0)]

dot = lambda a, b: a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
sub = lambda a, b: (a[0]-b[0], a[1]-b[1], a[2]-b[2])
add = lambda a, b, k=1: (a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k)
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def unit(a):
    l = math.sqrt(dot(a, a)) or 1; return (a[0]/l, a[1]/l, a[2]/l)
def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1); return t*t*(3-2*t)
def lerp(table, x):
    if x <= table[0][0]: return table[0][1]
    for (a, p), (b, q) in zip(table, table[1:]):
        if x <= b:
            t = (x-a)/(b-a); t = t*t*(3-2*t); return p + (q-p)*t
    return table[-1][1]

N = 96
def slice_(ts, o, X, Y, Z, z):
    pts = {}
    c = add(o, Z, z); k0 = dot(c, Z); segs = []
    for t in ts:
        d = [dot(PTS[i], Z) - k0 for i in t]
        if min(d) >= 0 or max(d) < 0: continue
        q = []
        for i in range(3):
            a, b = d[i], d[(i+1) % 3]
            if (a >= 0) != (b >= 0):
                p, r = PTS[t[i]], PTS[t[(i+1) % 3]]; k = a/(a-b)
                v = sub(add(p, sub(r, p), k), c); q.append((dot(v, X), dot(v, Y)))
        if len(q) == 2: segs.append(q)
    return segs
def rays(segs, cx=0, cy=0, n=N):
    out = []
    for k in range(n):
        a = TAU*k/n; dx, dy = math.sin(a), math.cos(a); best = None
        for (x0, y0), (x1, y1) in segs:
            x0 -= cx; y0 -= cy; ex, ey = x1-cx-x0, y1-cy-y0
            det = dx*ey - dy*ex
            if abs(det) < 1e-12: continue
            r = (x0*ey - y0*ex)/det; s = (x0*dy - y0*dx)/det
            if -1e-9 <= s <= 1+1e-9 and r > 0 and (best is None or r > best): best = r
        out.append(best)
    if all(r is None for r in out): return None
    good = [k for k in range(n) if out[k] is not None]
    for k in range(n):
        if out[k] is None:
            i = max((g for g in good if g < k), default=good[-1]-n); j = min((g for g in good if g > k), default=good[0]+n)
            out[k] = out[i % n] + (out[j % n]-out[i % n])*(k-i)/(j-i)
    return out
def hull(rs):
    n = len(rs)
    p = sorted((rs[k]*math.sin(TAU*k/n), rs[k]*math.cos(TAU*k/n)) for k in range(n))
    def half(p):
        h = []
        for q in p:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(q[1]-h[-2][1]) - (h[-1][1]-h[-2][1])*(q[0]-h[-2][0]) <= 0: h.pop()
            h.append(q)
        return h
    h = half(p)[:-1] + half(p[::-1])[:-1]
    return rays([(h[i], h[(i+1) % len(h)]) for i in range(len(h))], n=n)
class Tab:
    def __init__(s, zs, rows): s.zs, s.rows = zs, rows
    def __call__(s, z, a):
        zs = s.zs; z = min(max(z, zs[0]), zs[-1]); f = (z-zs[0])/(zs[1]-zs[0]); i = min(int(f), len(zs)-2); f -= i
        n = len(s.rows[0]); g = (a % TAU)/TAU*n; j = int(g); g -= j; j %= n; k = (j+1) % n
        p, q = s.rows[i], s.rows[i+1]
        return (p[j]*(1-g)+p[k]*g)*(1-f) + (q[j]*(1-g)+q[k]*g)*f
    def soft(s, up=1, round_=1):
        for _ in range(up):
            r = s.rows; s.rows = [[(r[max(i-1, 0)][k] + 2*r[i][k] + r[min(i+1, len(r)-1)][k])/4 for k in range(len(r[0]))] for i in range(len(r))]
        for _ in range(round_):
            s.rows = [[(r[k-1] + 2*r[k] + r[(k+1) % len(r)])/4 for k in range(len(r))] for r in s.rows]
        return s
def table(ts, o, X, Y, Z, z0, z1, step, hulls=True, clip=None):
    zs, rows = [], []
    z = z0
    while z <= z1 + 1e-6:
        s = slice_(ts, o, X, Y, Z, z)
        if clip: s = clip(s, z)
        r = rays(s) if s else None
        zs.append(z); rows.append(hull(r) if r and hulls else r); z += step
    good = [i for i, r in enumerate(rows) if r]
    for i in range(len(rows)):
        if not rows[i]: rows[i] = list(rows[min(good, key=lambda g: abs(g-i))])
    return Tab(zs, rows)
def fold(folds, z, a, R):
    v = 0
    for path, w, amp in folds:
        best = 1e9; at = 0; L = len(path)-1
        for i in range(L):
            (z0, a0), (z1, a1) = path[i], path[i+1]
            a1 = a0 + (a1-a0+PI) % TAU - PI
            m = (a0+a1)/2; da = (a - m + PI) % TAU - PI
            p = (z, da*R); q0, q1 = (z0, (a0-m)*R), (z1, (a1-m)*R)
            e = (q1[0]-q0[0], q1[1]-q0[1]); t = max(0, min(1, ((p[0]-q0[0])*e[0] + (p[1]-q0[1])*e[1])/(e[0]**2+e[1]**2)))
            d = math.hypot(p[0]-q0[0]-t*e[0], p[1]-q0[1]-t*e[1])
            if d < best: best, at = d, (i+t)/L
        if best < 3*w: v += amp*math.exp(-(best/w)**2)*(0.25+0.75*math.sin(PI*min(max(at, 0.0), 1)))
    return v

def num(v):
    s = f'{v:.1f}'.rstrip('0').rstrip('.'); return '0' if s in ('-0', '') else s
def P(p): return '(' + ','.join(num(q) for q in p) + ')'
def L(ps): return '[' + ','.join(P(p) for p in ps) + ']'
def loft(rows, segs): return 'loft([' + ',\n  '.join(f'({num(z)},{L(p)})' for z, p in rows) + f'], segs={segs})'
def sheet(rows, t, closed=False): return 'sheet([' + ',\n  '.join(L(r) for r in rows) + f'], t={num(t)}' + (', closed=true' if closed else '') + ')'
def tube(ps, r, segs=8): return f'tube({L(ps)}, r={num(r)}, segs={segs})'
def polar(r, z, n, cx=0, cy=0): return [(cx + r(z, TAU*k/n)*math.sin(TAU*k/n), cy + r(z, TAU*k/n)*math.cos(TAU*k/n)) for k in range(n)]
def span(a, b, step):
    n = max(1, round(abs(b-a)/step)); return [a + (b-a)*i/n for i in range(n+1)]
class Surf:
    def __init__(s, r, cx=0, cy=0, put=None): s.r, s.cx, s.cy, s.put = r, cx, cy, put or (lambda p: p)
    def raw(s, z, a):
        r = s.r(z, a); return s.put((s.cx + r*math.sin(a), s.cy + r*math.cos(a), z))
    def normal(s, z, a):
        u = sub(s.raw(z+3, a), s.raw(z-3, a)); v = sub(s.raw(z, a+0.03), s.raw(z, a-0.03)); n = unit(cross(u, v)); m = sub(s.raw(z, a), s.put((s.cx, s.cy, z)))
        return n if dot(n, m) > 0 else (-n[0], -n[1], -n[2])
    def at(s, z, a, off=0): return add(s.raw(z, a), s.normal(z, a), off)
    def x(s, z, x, back=False):
        lo, hi = (PI/2, PI) if back else (0, PI/2)
        for _ in range(40):
            m = (lo+hi)/2; v = s.cx + s.r(z, m)*math.sin(m)
            if (v < abs(x)) != back: lo = m
            else: hi = m
        return lo if x >= 0 else -lo
class Text:
    def __init__(s): s.t = ['units("mm")']
    THIN = {}
    def part(s, name, e, color, rough=0.9, metal=0): s.t.append(f'{name} = {e}{Text.THIN.get(name, "")} | mat("{name}", color=({color[0]},{color[1]},{color[2]}), roughness={rough}' + (f', metallic={metal}' if metal else '') + ')')
    def help(s, name, e): s.t.append(f'{name} = {e}')
    def write(s, name): (OUT / f'{name}.forma').write_text('\n'.join(s.t) + '\n')
def join(names): return names[0] + ''.join(f' | add({n})' for n in names[1:])
