export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const length = a => Math.hypot(a[0], a[1], a[2]);
export const unit = a => mul(a, 1 / length(a));
export const mix = (a, b, t) => add(a, mul(sub(b, a), t));

const smooth_min = (a, b, k) => {
  const h = k - Math.abs(a - b);
  return h > 0 ? Math.min(a, b) - h * h / (4 * k) : Math.min(a, b);
};

// All shapes work in millimetres. `side` and `back` are the axes across a shape.
export function cone(a, b, ra, rb, { side = null, back = null, flat = 1, k = 4 } = {}) {
  const d = sub(b, a), n = 1 / Math.max(dot(d, d), 1e-9);
  const near = Math.min(1, flat), v = back ?? [0, 0, 1], f = 1 / flat - 1;
  return {
    k, at(x, y, z) {
      let px = x - a[0], py = y - a[1], pz = z - a[2];
      let h = (px * d[0] + py * d[1] + pz * d[2]) * n;
      h = h < 0 ? 0 : h > 1 ? 1 : h;
      px -= d[0] * h; py -= d[1] * h; pz -= d[2] * h;
      const s = (px * v[0] + py * v[1] + pz * v[2]) * f;
      px += v[0] * s; py += v[1] * s; pz += v[2] * s;
      return (Math.sqrt(px * px + py * py + pz * pz) - (ra + (rb - ra) * h)) * near;
    },
  };
}

export function ellipsoid(c, r, { x = [1, 0, 0], y = [0, 1, 0], z = null, k = 4 } = {}) {
  const w = z ?? cross(x, y);
  return {
    k, at(px, py, pz) {
      px -= c[0]; py -= c[1]; pz -= c[2];
      const u = (px * x[0] + py * x[1] + pz * x[2]) / r[0], v = (px * y[0] + py * y[1] + pz * y[2]) / r[1], t = (px * w[0] + py * w[1] + pz * w[2]) / r[2];
      const k0 = Math.sqrt(u * u + v * v + t * t);
      const a = u / r[0], b = v / r[1], e = t / r[2], k1 = Math.sqrt(a * a + b * b + e * e);
      return k1 < 1e-9 ? -Math.min(...r) : k0 * (k0 - 1) / k1;
    },
  };
}

export function box(c, half, round, { x = [1, 0, 0], y = [0, 1, 0], k = 6 } = {}) {
  const w = cross(x, y);
  return {
    k, at(px, py, pz) {
      px -= c[0]; py -= c[1]; pz -= c[2];
      const u = Math.abs(px * x[0] + py * x[1] + pz * x[2]) - half[0], v = Math.abs(px * y[0] + py * y[1] + pz * y[2]) - half[1], t = Math.abs(px * w[0] + py * w[1] + pz * w[2]) - half[2];
      const a = Math.max(u, 0), b = Math.max(v, 0), e = Math.max(t, 0);
      return Math.sqrt(a * a + b * b + e * e) + Math.min(Math.max(u, v, t), 0) - round;
    },
  };
}

export function sheet(a, b, c, round, { k = 8 } = {}) {
  const ab = sub(b, a), bc = sub(c, b), ca = sub(a, c), n = cross(ab, sub(c, a)), nn = dot(n, n);
  const e1 = cross(ab, n), e2 = cross(bc, n), e3 = cross(ca, n);
  const edge = (p, d) => { const h = Math.min(Math.max(dot(p, d) / dot(d, d), 0), 1); const q = sub(p, mul(d, h)); return dot(q, q); };
  return {
    k, at(x, y, z) {
      const p = [x, y, z], pa = sub(p, a), pb = sub(p, b), pc = sub(p, c);
      const inside = Math.sign(dot(e1, pa)) + Math.sign(dot(e2, pb)) + Math.sign(dot(e3, pc));
      const far = inside > -2 ? Math.min(edge(pa, ab), edge(pb, bc), edge(pc, ca)) : dot(n, pa) ** 2 / nn;
      return Math.sqrt(far) - round;
    },
  };
}

// A line on the surface: depth > 0 is a groove, depth < 0 a ridge.
export function line(points, depth, width, facing = null) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], far = width * 2.6;
  for (const p of points) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], p[i] - far); hi[i] = Math.max(hi[i], p[i] + far); }
  const n = points.length - 1;
  return {
    reach: far, lo, hi, at(x, y, z) {
      if (x < lo[0] || y < lo[1] || z < lo[2] || x > hi[0] || y > hi[1] || z > hi[2]) return 0;
      let best = 1e9, share = 0;
      for (let i = 0; i < n; i++) {
        const a = points[i], b = points[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
        const px = x - a[0], py = y - a[1], pz = z - a[2];
        let h = (px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz);
        h = h < 0 ? 0 : h > 1 ? 1 : h;
        let ex = px - dx * h, ey = py - dy * h, ez = pz - dz * h;
        if (facing) { const s = 0.75 * (ex * facing[0] + ey * facing[1] + ez * facing[2]); ex -= facing[0] * s; ey -= facing[1] * s; ez -= facing[2] * s; }
        const q = ex * ex + ey * ey + ez * ez;
        if (q < best) { best = q; share = (i + h) / n; }
      }
      const fade = Math.min(1, Math.min(share, 1 - share) * 7 + 0.12);
      return depth * fade * Math.exp(-best / (width * width));
    },
  };
}

export const carve = shape => ({ ...shape, carve: true });

// A part melts into its parent, never into its neighbours: { k, shapes, parts }.
function value(part, x, y, z) {
  const shapes = part.shapes;
  let base = 1e6;
  for (let i = 0; i < shapes.length; i++) {
    const s = shapes[i], d = s.at(x, y, z);
    base = s.carve ? -smooth_min(-base, d, s.k) : smooth_min(base, d, s.k);
  }
  let all = base;
  for (let i = 0; i < part.parts.length; i++) all = Math.min(all, smooth_min(base, value(part.parts[i], x, y, z), part.parts[i].k));
  return all;
}

function least(part, x, y, z) {
  let d = 1e6;
  for (const s of part.shapes) if (!s.carve) d = Math.min(d, s.at(x, y, z));
  for (const p of part.parts) d = Math.min(d, least(p, x, y, z));
  return d;
}

function near(part, limit, k, x, y, z) {
  return {
    k: part.k, shapes: part.shapes.filter(s => s.at(x, y, z) < limit + s.k + part.k + k),
    parts: part.parts.map(p => near(p, limit, k + part.k, x, y, z)).filter(p => p.shapes.length + p.parts.length > 0),
  };
}

export class Field {
  constructor(root, marks = []) { this.root = root; this.marks = marks; }
  at(x, y, z) {
    let d = value(this.root, x, y, z);
    for (let i = 0; i < this.marks.length; i++) d += this.marks[i].at(x, y, z);
    return d;
  }
  near(x, y, z, far) {
    const depth = least(this.root, x, y, z);
    const out = new Field(near(this.root, depth + 2 * far + 4, 0, x, y, z), this.marks.filter(m => x > m.lo[0] - far && y > m.lo[1] - far && z > m.lo[2] - far && x < m.hi[0] + far && y < m.hi[1] + far && z < m.hi[2] + far));
    out.depth = depth;
    return out;
  }
  normal(x, y, z, h = 0.3) {
    return unit([this.at(x + h, y, z) - this.at(x - h, y, z), this.at(x, y + h, z) - this.at(x, y - h, z), this.at(x, y, z + h) - this.at(x, y, z - h)]);
  }
}

// Surface Nets on the blocks that the surface goes through. `inside(x, y, z)` leaves out the rest of the space.
export function surface(field, lo, hi, cell, inside = null) {
  const B = 8, S = B + 1, size = B * cell;
  const count = [0, 1, 2].map(i => Math.ceil((hi[i] - lo[i]) / size));
  const vertex = new Map(), pos = [], idx = [], grids = [];
  const key = (i, j, k) => (i * 8192 + j) * 8192 + k;
  const v = new Float64Array(S * S * S);
  const visit = (field, n, bi, bj, bk) => {
    if (bi >= count[0] || bj >= count[1] || bk >= count[2]) return;
    const half = n * size * 0.87, cx = lo[0] + (bi + n / 2) * size, cy = lo[1] + (bj + n / 2) * size, cz = lo[2] + (bk + n / 2) * size;
    if (inside && !inside(cx, cy, cz, half)) return;
    const part = field.near(cx, cy, cz, half);
    if (part.depth > half * 1.3 + 12) return;
    if (n === 1) { if (Math.abs(part.at(cx, cy, cz)) < half * 1.7 + 2) block(part, bi, bj, bk); return; }
    const h = n / 2;
    for (let c = 0; c < 8; c++) visit(part, h, bi + (c & 1) * h, bj + ((c >> 1) & 1) * h, bk + (c >> 2) * h);
  };
  const block = (part, bi, bj, bk) => {
    let below = false, above = false;
    for (let i = 0; i < S; i++) for (let j = 0; j < S; j++) for (let k = 0; k < S; k++) {
      const d = part.at(lo[0] + (bi * B + i) * cell, lo[1] + (bj * B + j) * cell, lo[2] + (bk * B + k) * cell);
      v[(i * S + j) * S + k] = d;
      if (d < 0) below = true; else above = true;
    }
    if (!below || !above) return;
    for (let i = 0; i < B; i++) for (let j = 0; j < B; j++) for (let k = 0; k < B; k++) {
      let mask = 0, n = 0, x = 0, y = 0, z = 0;
      const at = (a, b, c) => v[((i + a) * S + j + b) * S + k + c];
      for (let c = 0; c < 8; c++) if (at(c & 1, (c >> 1) & 1, c >> 2) < 0) mask |= 1 << c;
      if (mask === 0 || mask === 255) continue;
      for (let c = 0; c < 8; c++) for (let e = 0; e < 3; e++) {
        if ((c >> e) & 1) continue;
        const o = c | (1 << e), da = at(c & 1, (c >> 1) & 1, c >> 2), db = at(o & 1, (o >> 1) & 1, o >> 2);
        if ((da < 0) === (db < 0)) continue;
        const t = da / (da - db);
        x += (c & 1) + (e === 0 ? t : 0); y += ((c >> 1) & 1) + (e === 1 ? t : 0); z += (c >> 2) + (e === 2 ? t : 0); n++;
      }
      const gi = bi * B + i, gj = bj * B + j, gk = bk * B + k;
      vertex.set(key(gi, gj, gk), pos.length / 3);
      pos.push(lo[0] + (gi + x / n) * cell, lo[1] + (gj + y / n) * cell, lo[2] + (gk + z / n) * cell);
      const a = at(0, 0, 0) < 0;
      if (a !== at(1, 0, 0) < 0) grids.push(0, gi, gj, gk, a ? 1 : 0);
      if (a !== at(0, 1, 0) < 0) grids.push(1, gi, gj, gk, a ? 1 : 0);
      if (a !== at(0, 0, 1) < 0) grids.push(2, gi, gj, gk, a ? 1 : 0);
    }
  };
  let top = 1;
  while (top < Math.max(...count)) top *= 2;
  visit(field, top, 0, 0, 0);
  for (let q = 0; q < grids.length; q += 5) {
    const [e, i, j, k, a] = [grids[q], grids[q + 1], grids[q + 2], grids[q + 3], grids[q + 4]];
    const u = e === 0 ? [0, 1, 0] : e === 1 ? [0, 0, 1] : [1, 0, 0], w = e === 0 ? [0, 0, 1] : e === 1 ? [1, 0, 0] : [0, 1, 0];
    const f = [vertex.get(key(i - u[0] - w[0], j - u[1] - w[1], k - u[2] - w[2])), vertex.get(key(i - w[0], j - w[1], k - w[2])), vertex.get(key(i, j, k)), vertex.get(key(i - u[0], j - u[1], k - u[2]))];
    if (f.some(x => x === undefined)) continue;
    if (a) idx.push(f[0], f[1], f[2], f[3]); else idx.push(f[3], f[2], f[1], f[0]);
  }
  return { pos, idx };
}
