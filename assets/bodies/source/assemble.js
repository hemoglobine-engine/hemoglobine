import bpy from 'bpy';
import { add, sub, mul, dot, cross, unit, length } from './field.js';
import { body } from './body.js';
import { cuts, put, LEVELS } from './build.js';

const D = bpy.data, C = bpy.context;
const flip = p => [-p[0], p[1], p[2]];

export function decimated(bulk, name, triangles) {
  const ob = D.objects.get(name);
  const old = ob.modifiers.get('less');
  if (old) ob.modifiers.remove(old);
  const total = ob.data.loops.length - 2 * ob.data.polygons.length;
  const m = ob.modifiers.new('less', 'DECIMATE');
  m.decimate_type = 'COLLAPSE'; m.ratio = Math.min(1, triangles / total); m.use_collapse_triangulate = true;
  C.view_layer.update();
  const r = bulk.mesh_read({ object: name, normals: false }), tris = [];
  for (let f = 0, at = 0; f < r.face_sizes.length; at += r.face_sizes[f++]) for (let k = 2; k < r.face_sizes[f]; k++) tris.push(r.face_vertices[at], r.face_vertices[at + k - 1], r.face_vertices[at + k]);
  return { pos: Array.from(r.positions, v => v * 1000), tris };
}

function loops(tris) {
  const next = new Map(), seen = new Set();
  const key = (a, b) => a * 4194304 + b;
  for (let i = 0; i < tris.length; i += 3) for (let k = 0; k < 3; k++) seen.add(key(tris[i + k], tris[i + (k + 1) % 3]));
  for (let i = 0; i < tris.length; i += 3) for (let k = 0; k < 3; k++) { const a = tris[i + k], b = tris[i + (k + 1) % 3]; if (!seen.has(key(b, a))) next.set(a, b); }
  const out = [];
  while (next.size) {
    const first = next.keys().next().value, loop = [];
    let at = first;
    while (next.has(at)) { loop.push(at); const to = next.get(at); next.delete(at); at = to; }
    if (loop.length > 2) out.push(loop);
  }
  return out;
}

// Closes the gap between two open edges that run in opposite directions.
function zip(pos, a, b) {
  const p = i => [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]], far = (i, j) => length(sub(p(i), p(j))), out = [];
  b = b.slice().reverse();
  let best = 1e9, start = 0;
  b.forEach((v, i) => { const d = far(a[0], v); if (d < best) { best = d; start = i; } });
  b = b.slice(start).concat(b.slice(0, start));
  let i = 0, j = 0;
  const n = a.length, m = b.length;
  while (i < n || j < m) {
    const a0 = a[i % n], a1 = a[(i + 1) % n], b0 = b[j % m], b1 = b[(j + 1) % m];
    if (j >= m || i < n && far(a1, b0) <= far(a0, b1)) { out.push(a1, a0, b0); i++; } else { out.push(a0, b0, b1); j++; }
  }
  return out;
}

export function sphere(center, radius, rings) {
  const pos = [], tris = [], n = rings * 2;
  for (let i = 0; i <= rings; i++) for (let k = 0; k < n; k++) {
    const u = Math.PI * i / rings, v = 2 * Math.PI * k / n;
    pos.push(center[0] + radius * Math.sin(u) * Math.cos(v), center[1] + radius * Math.sin(u) * Math.sin(v), center[2] - radius * Math.cos(u));
  }
  for (let i = 0; i < rings; i++) for (let k = 0; k < n; k++) {
    const a = i * n + k, b = i * n + (k + 1) % n, c = a + n, d = b + n;
    if (i > 0) tris.push(a, b, c);
    if (i + 1 < rings) tris.push(b, d, c);
  }
  return { pos, tris };
}

const EYES = [[-32, 1667.6, -72.5], [32, 1667.6, -72.5]];
const FLUSH = [
  [[0, 1590, -100], 20, 46], [[0, 1634, -112], 16, 20], [[80, 1655, 8], 26, 22], [[98, 1332, -98], 11, 60], [[95, 505, -52], 34, 14], [[36, 1625, -84], 24, 10],
];

export function level(bulk, made, index) {
  const { field, j, nail_at } = made, want = LEVELS[index], c = cuts(j);
  const pos = [], groups = [];
  const join = (name, m, mirror) => {
    const base = pos.length / 3;
    for (let i = 0; i < m.pos.length; i += 3) pos.push(mirror ? -m.pos[i] : m.pos[i], m.pos[i + 1], m.pos[i + 2]);
    const tris = [];
    for (let i = 0; i < m.tris.length; i += 3) mirror ? tris.push(base + m.tris[i], base + m.tris[i + 2], base + m.tris[i + 1]) : tris.push(base + m.tris[i], base + m.tris[i + 1], base + m.tris[i + 2]);
    groups.push({ name, tris, edges: loops(tris) });
    return groups[groups.length - 1];
  };
  const trunk = join('body', decimated(bulk, 'trunk', want.trunk)), hand = decimated(bulk, 'hand', want.hand), foot = decimated(bulk, 'foot', want.foot);
  const parts = [join('hand_l', hand), join('hand_r', hand, true), join('head', decimated(bulk, 'head', want.head)), join('foot_l', foot), join('foot_r', foot, true)];
  const middle = loop => mul(loop.reduce((s, v) => add(s, [pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]]), [0, 0, 0]), 1 / loop.length);
  const holes = trunk.edges.length;
  for (const part of parts) {
    const own = part.edges.sort((a, b) => b.length - a.length)[0], at = middle(own);
    const other = trunk.edges.sort((a, b) => length(sub(middle(a), at)) - length(sub(middle(b), at)))[0];
    part.tris.push(...zip(pos, own, other));
  }
  for (const n of ['foot_l', 'foot_r']) { const g = groups.find(g => g.name === n); trunk.tris.push(...g.tris); groups.splice(groups.indexOf(g), 1); }

  const n = pos.length / 3, normals = new Float32Array(n * 3), tones = new Uint8Array(n * 4), cells = new Map(), h = [0.35, 0.9, 2.2, 5][index];
  for (let i = 0; i < n; i++) {
    const p = [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]], q = p.map(v => Math.floor(v / 24)), key = q.join();
    if (!cells.has(key)) cells.set(key, field.near((q[0] + 0.5) * 24, (q[1] + 0.5) * 24, (q[2] + 0.5) * 24, 45));
    const near = cells.get(key), g = near.normal(p[0], p[1], p[2], h);
    let open = 0;
    for (const [r, w] of [[3, 0.4], [9, 0.35], [24, 0.25]]) open += w * Math.min(1, Math.max(0, near.at(p[0] + g[0] * r, p[1] + g[1] * r, p[2] + g[2] * r) / r));
    let tone = 128 + 5 * Math.sin(p[0] * 0.05 + 2 * Math.sin(p[1] * 0.031)) * Math.sin(p[1] * 0.043 + p[2] * 0.06);
    for (const [at, r, by] of FLUSH) { const d = length(sub([Math.abs(p[0]), p[1], p[2]], at)) / r; tone += by * Math.exp(-(d ** 4)); }
    normals.set(g, i * 3); tones.set([Math.max(0, Math.min(255, Math.round(tone))), Math.round(255 * open), 0, 0], i * 4);
  }
  const out = [];
  for (const g of groups) {
    const skin = [], nails = [];
    for (let i = 0; i < g.tris.length; i += 3) {
      const [a, b, c2] = [g.tris[i], g.tris[i + 1], g.tris[i + 2]], m = [0, 1, 2].map(k => (pos[a * 3 + k] + pos[b * 3 + k] + pos[c2 * 3 + k]) / 3);
      (index < 2 && g.name !== 'head' && nail_at(...m) ? nails : skin).push(a, b, c2);
    }
    out.push({ name: g.name, material: 'skin', tris: skin });
    if (nails.length) out.push({ name: g.name === 'body' ? 'body' : g.name, material: 'nail', tris: nails });
  }
  return { pos, normals: Array.from(normals), tones: Array.from(tones), parts: out, holes, skin_points: n };
}

export function with_eyes(l, index) {
  const rings = LEVELS[index].eye;
  if (!rings) return l;
  const tris = [];
  for (const c of EYES) {
    const e = sphere(c, 12, rings), base = l.pos.length / 3;
    for (let i = 0; i < e.pos.length; i += 3) {
      const n = unit(sub([e.pos[i], e.pos[i + 1], e.pos[i + 2]], c)), turn = Math.acos(Math.min(1, -n[2]));
      l.normals.push(...n); l.tones.push(turn < 0.2 ? 5 : turn < 0.46 ? 38 : 128, 255, 0, 0);
    }
    l.pos.push(...e.pos); tris.push(...e.tris.map(v => v + base));
  }
  l.parts.push({ name: 'eyes', material: 'eye', tris });
  return l;
}
