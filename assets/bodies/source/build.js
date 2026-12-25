import bpy from 'bpy';
import { add, sub, mul, dot, cross, unit, length, surface } from './field.js';
import { body } from './body.js';

const D = bpy.data, C = bpy.context;
export const LEVELS = [
  { hand: 21000, head: 13000, foot: 4500, trunk: 24000, eye: 16 },
  { hand: 3600, head: 3600, foot: 1000, trunk: 7600, eye: 10 },
  { hand: 720, head: 900, foot: 260, trunk: 2300, eye: 6 },
  { hand: 280, head: 300, foot: 90, trunk: 700, eye: 0 },
];
const NECK = 1546, ANKLE = 135, WRIST = -38, GAP = 5;

export function cuts(j) {
  const wrist = add(mul(j.wrist, 1000), mul(j.y, WRIST)), out = j.y;
  return {
    hand: { at: wrist, out }, head: { at: [0, NECK, 0], out: [0, 1, 0] }, foot: { at: [-97, ANKLE, 14], out: [0, -1, 0] },
  };
}
const side = (cut, x, y, z) => (x - cut.at[0]) * cut.out[0] + (y - cut.at[1]) * cut.out[1] + (z - cut.at[2]) * cut.out[2];

// The region of the net where every keep(p) > 0, with its open edge put onto the planes.
function clip(field, net, planes) {
  const n = net.pos.length / 3, far = new Float64Array(n).fill(1e9), on = new Int32Array(n).fill(-1);
  for (let i = 0; i < n; i++) planes.forEach((p, k) => {
    if (p.near && !p.near(net.pos[i * 3])) return;
    const d = side(p, net.pos[i * 3], net.pos[i * 3 + 1], net.pos[i * 3 + 2]) * p.sign - p.gap;
    if (d < far[i]) { far[i] = d; on[i] = k; }
  });
  const used = new Int32Array(n).fill(-1), pos = [], idx = [], edge = new Map();
  for (let f = 0; f < net.idx.length; f += 4) {
    const q = [0, 1, 2, 3].map(k => net.idx[f + k]);
    if (q.some(v => far[v] < 0)) continue;
    for (const v of q) if (used[v] < 0) { used[v] = pos.length / 3; pos.push(net.pos[v * 3], net.pos[v * 3 + 1], net.pos[v * 3 + 2]); }
    const m = q.map(v => used[v]);
    idx.push(...m);
    for (let k = 0; k < 4; k++) { const a = m[k], b = m[(k + 1) % 4], key = Math.min(a, b) * 4194304 + Math.max(a, b); edge.set(key, (edge.get(key) ?? 0) + 1); }
  }
  const plane = new Int32Array(pos.length / 3).fill(-1);
  for (let v = 0; v < n; v++) if (used[v] >= 0) plane[used[v]] = on[v];
  const open = new Set();
  for (const [key, c] of edge) if (c === 1) { open.add(Math.floor(key / 4194304)); open.add(key % 4194304); }
  for (const v of open) {
    const p = planes[plane[v]];
    let q = [pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]];
    for (let i = 0; i < 5; i++) {
      q = sub(q, mul(p.out, (side(p, ...q) * p.sign - p.gap) * p.sign));
      let g = field.normal(...q);
      g = unit(sub(g, mul(p.out, dot(g, p.out))));
      q = sub(q, mul(g, field.at(...q) * 0.9));
    }
    pos[v * 3] = q[0]; pos[v * 3 + 1] = q[1]; pos[v * 3 + 2] = q[2];
  }
  return { pos, idx };
}

export function put(bulk, name, positions, faces, sizes) {
  const old = D.objects.get(name);
  if (old) D.objects.remove(old);
  const ob = D.objects.new(name, D.meshes.new(name));
  C.scene.collection.objects.link(ob);
  bulk.mesh_upload({ object: name, positions: new Float32Array(positions), face_vertices: new Int32Array(faces), face_sizes: new Int32Array(sizes) });
  return ob;
}

const CELLS = { trunk: 3, head: 1.5, hand: 0.75, foot: 1.6 };

export function region(rig, name) {
  const { field, j } = body(rig), c = cuts(j), other = { at: [-c.hand.at[0], c.hand.at[1], c.hand.at[2]], out: [-c.hand.out[0], c.hand.out[1], c.hand.out[2]] };
  const lo = [-720, -12, -240], hi = [720, 1804, 170], left = x => x < -400, right = x => x > 400;
  const jobs = {
    hand: [[-700, 845, -100], [-480, 1080, 80], CELLS.hand, [{ ...c.hand, sign: 1, gap: 0 }]],
    foot: [[-170, -12, -230], [-20, 160, 90], CELLS.foot, [{ ...c.foot, sign: 1, gap: 0 }]],
    head: [[-110, 1520, -150], [110, 1804, 130], CELLS.head, [{ ...c.head, sign: 1, gap: 0 }]],
    trunk: [lo, hi, CELLS.trunk, [{ ...c.hand, sign: -1, gap: GAP, near: left }, { ...other, sign: -1, gap: GAP, near: right }, { ...c.head, sign: -1, gap: GAP }, { ...c.foot, sign: -1, gap: GAP }]],
  };
  const [a, b, cell, planes] = jobs[name];
  const inside = (x, y, z, half) => planes.every(p => p.near && !p.near(x) || side(p, x, y, z) * p.sign - p.gap > -half - 8);
  return clip(field, surface(field, a, b, cell, inside), planes);
}
