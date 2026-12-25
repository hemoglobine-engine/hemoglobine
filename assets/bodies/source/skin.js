import bpy from 'bpy';
import { add, sub, mul, dot, length } from './field.js';

const D = bpy.data, C = bpy.context;
const flip = p => [-p[0], p[1], p[2]], other = n => n.replace(/_l$/, '_r');

// All bones of both sides in millimetres.
export function skeleton_of(rig) {
  const derived = b => b.twist_of || b.bend_of, out = [];
  const end = b => b.end ?? rig.bones.find(c => c.parent === b.name && !derived(c))?.at ?? (derived(b) ? b.at : null);
  for (const right of [false, true]) for (const b of rig.bones) {
    const side = b.name.endsWith('_l');
    if (right && !side) continue;
    const turn = n => n && right ? other(n) : n, place = p => mul(right ? flip(p) : p, 1000);
    out.push({ name: turn(b.name), parent: turn(b.parent), at: place(b.at), end: place(end(b)), twist_of: turn(b.twist_of), bend_of: turn(b.bend_of) });
  }
  return out;
}

export function heat_weights(bulk, bones, points, tris) {
  for (const n of ['heat', 'rig']) { const o = D.objects.get(n); if (o) D.objects.remove(o); }
  const S = 0.01, ob = D.objects.new('heat', D.meshes.new('heat')), arm = D.objects.new('rig', D.armatures.new('rig'));
  C.scene.collection.objects.link(ob); C.scene.collection.objects.link(arm);
  bulk.mesh_upload({ object: 'heat', positions: new Float32Array(points.map(v => v * S)), face_vertices: new Int32Array(tris), face_sizes: new Int32Array(tris.length / 3).fill(3) });
  for (const o of Array.from(D.objects)) o.select_set(false);
  arm.select_set(true); C.view_layer.objects.active = arm;
  bpy.ops.object.mode_set({ mode: 'EDIT' });
  for (const b of bones) {
    if (b.twist_of || b.bend_of) continue;
    const e = arm.data.edit_bones.new(b.name);
    e.head = mul(b.at, S); e.tail = mul(b.end, S);
  }
  bpy.ops.object.mode_set({ mode: 'OBJECT' });
  ob.select_set(true); C.view_layer.objects.active = arm;
  bpy.ops.object.parent_set({ type: 'ARMATURE_AUTO' });
  const read = bulk.vertex_group_weights({ object: 'heat' }), n = points.length / 3, out = [];
  let bare = 0;
  for (let i = 0; i < n; i++) {
    const w = new Map();
    let sum = 0;
    for (const g of read.groups) if (g.weights[i] > 0.004) { w.set(g.name, g.weights[i]); sum += g.weights[i]; }
    if (sum <= 0) bare++;
    for (const [k, v] of w) w.set(k, v / sum);
    out.push(w);
  }
  return { weights: out, bare };
}

export function finder(points, normals) {
  const cell = 14, grid = new Map(), key = (a, b, c) => (a + 512) * 1048576 + (b + 512) * 1024 + c + 512;
  const n = points.length / 3;
  for (let i = 0; i < n; i++) {
    const k = key(Math.floor(points[i * 3] / cell), Math.floor(points[i * 3 + 1] / cell), Math.floor(points[i * 3 + 2] / cell));
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(i);
  }
  return (p, normal) => {
    const q = p.map(v => Math.floor(v / cell));
    for (const [r, least] of [[1, 0.35], [2, 0.1], [4, -2]]) {
      const found = [];
      for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) for (let c = -r; c <= r; c++) for (const i of grid.get(key(q[0] + a, q[1] + b, q[2] + c)) ?? []) {
        if (normals[i * 3] * normal[0] + normals[i * 3 + 1] * normal[1] + normals[i * 3 + 2] * normal[2] < least) continue;
        found.push([(points[i * 3] - p[0]) ** 2 + (points[i * 3 + 1] - p[1]) ** 2 + (points[i * 3 + 2] - p[2]) ** 2, i]);
      }
      if (found.length >= 4) return found.sort((x, y) => x[0] - y[0]).slice(0, 5).map(([d, i]) => [i, 1 / (d + 0.05)]);
    }
    return [];
  };
}

// The twist and corrective bones take their share from the bones that they follow.
export function spread(bones, p, weights) {
  const at = n => bones.find(b => b.name === n), w = new Map(weights), get = n => w.get(n) ?? 0;
  const give = (n, v) => { if (v > 0) w.set(n, get(n) + v); };
  for (const b of bones) {
    if (!b.bend_of) continue;
    const own = get(b.bend_of), up = at(b.bend_of).parent;
    if (own <= 0) continue;
    const above = [up, ...(up.startsWith('clavicle') ? ['spine_05', 'spine_04'] : up.includes('metacarpal') ? [at(up).parent] : [])], sum = above.reduce((s, n) => s + get(n), 0);
    const half = Math.min(own, sum);
    if (half <= 0) continue;
    w.set(b.bend_of, own - half);
    for (const n of above) if (get(n) > 0) w.set(n, get(n) * (1 - half / sum));
    give(b.name, half * 2);
  }
  const share = (n, p) => { const b = at(n), d = sub(b.end, b.at); return dot(sub(p, b.at), d) / dot(d, d); };
  const blend = (name, stops) => {
    const own = get(name);
    if (own <= 0) return;
    const t = Math.max(stops[0][0], Math.min(stops[stops.length - 1][0], share(name, p)));
    w.delete(name);
    for (let i = 0; i + 1 < stops.length; i++) {
      const [t0, a] = stops[i], [t1, b] = stops[i + 1];
      if (t < t0 || t > t1) continue;
      const u = (t - t0) / (t1 - t0);
      give(a, own * (1 - u)); give(b, own * u);
      break;
    }
  };
  for (const s of ['_l', '_r']) {
    blend('upperarm' + s, [[0.0, 'upperarm_twist_01' + s], [0.17, 'upperarm_twist_01' + s], [0.58, 'upperarm_twist_02' + s], [0.95, 'upperarm' + s]]);
    blend('lowerarm' + s, [[0.05, 'lowerarm' + s], [0.35, 'lowerarm_twist_02' + s], [0.74, 'lowerarm_twist_01' + s], [1.0, 'lowerarm_twist_01' + s]]);
    blend('thigh' + s, [[0.0, 'thigh_twist_01' + s], [0.19, 'thigh_twist_01' + s], [0.7, 'thigh' + s]]);
  }
  return w;
}

export function pack(names, w) {
  const best = Array.from(w).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).slice(0, 4), sum = best.reduce((s, [, v]) => s + v, 0);
  const ids = [0, 0, 0, 0], shares = [0, 0, 0, 0];
  best.forEach(([n, v], i) => { ids[i] = names.indexOf(n); shares[i] = Math.round(255 * v / sum); });
  shares[0] += 255 - shares.reduce((s, v) => s + v, 0);
  return [ids, shares];
}

export function encode(names, levels) {
  const header = { bones: names, levels: levels.map(l => {
    let first = 0;
    return { points: l.pos.length / 3, triangles: l.parts.reduce((s, p) => s + p.tris.length / 3, 0), parts: l.parts.map(p => { const at = first; first += p.tris.length / 3; return { name: p.name, material: p.material, first: at, count: p.tris.length / 3 }; }) };
  }) };
  let text = JSON.stringify(header);
  while (text.length % 4) text += ' ';
  const blobs = [];
  for (const l of levels) blobs.push(new Float32Array(l.pos.map(v => v * 0.001)), new Float32Array(l.normals), new Uint8Array(l.ids), new Uint8Array(l.shares), new Uint8Array(l.tones), new Uint32Array(l.parts.flatMap(p => p.tris)));
  const size = 8 + text.length + blobs.reduce((s, b) => s + b.byteLength, 0), out = new Uint8Array(size);
  out.set([66, 68, 77, 49]); new DataView(out.buffer).setUint32(4, text.length, true);
  for (let i = 0; i < text.length; i++) out[8 + i] = text.charCodeAt(i);
  let at = 8 + text.length;
  for (const b of blobs) { out.set(new Uint8Array(b.buffer, b.byteOffset, b.byteLength), at); at += b.byteLength; }
  return out;
}
