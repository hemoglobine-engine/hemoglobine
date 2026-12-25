// Makes human.mesh, the body with its levels, weights and tones: ./make.sh. The regions take minutes, then they stay in the work folder.
import { put, region } from './build.js';
import { body } from './body.js';
import { level, with_eyes } from './assemble.js';
import { skeleton_of, heat_weights, finder, spread, pack, encode } from './skin.js';
for (const o of Array.from(D.objects)) D.objects.remove(o);
const rig = JSON.parse(fs.read('humanoid.json'));
const get = (name, T) => { const b = fs.read_bytes(name); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const info = {};
for (const n of ['trunk', 'hand', 'head', 'foot']) {
  if (!fs.exists(`region_${n}.pos`)) {
    const net = region(rig, n);
    fs.write_bytes(`region_${n}.pos`, new Float32Array(net.pos)); fs.write_bytes(`region_${n}.idx`, new Uint32Array(net.idx));
  }
  const pos = get(`region_${n}.pos`, Float32Array), idx = get(`region_${n}.idx`, Uint32Array);
  put(bulk, n, pos.map(v => v * 0.001), new Int32Array(idx), new Int32Array(idx.length / 4).fill(4)).hide_render = true;
}
const made = body(rig), levels = [0, 1, 2, 3].map(i => level(bulk, made, i));
const bones = skeleton_of(rig), names = bones.map(b => b.name), one = levels[1];
let t = Date.now();
const heat = heat_weights(bulk, bones, one.pos, one.parts.flatMap(p => p.tris));
info.bare = heat.bare; info.heat_ms = Date.now() - t; t = Date.now();
const find = finder(one.pos, one.normals);
levels.forEach((l, i) => {
  l.ids = []; l.shares = [];
  for (let v = 0; v < l.pos.length / 3; v++) {
    const p = [l.pos[v * 3], l.pos[v * 3 + 1], l.pos[v * 3 + 2]], near = i === 1 ? [[v, 1]] : find(p, [l.normals[v * 3], l.normals[v * 3 + 1], l.normals[v * 3 + 2]]);
    const w = new Map(); let sum = 0;
    for (const [j, s] of near) { sum += s; for (const [n, x] of heat.weights[j]) w.set(n, (w.get(n) ?? 0) + x * s); }
    for (const [n, x] of w) w.set(n, x / sum);
    const [ids, shares] = pack(names, spread(bones, p, w));
    l.ids.push(...ids); l.shares.push(...shares);
  }
  with_eyes(l, i);
  while (l.ids.length < l.pos.length / 3 * 4) { l.ids.push(names.indexOf('head'), 0, 0, 0); l.shares.push(255, 0, 0, 0); }
});
info.spread_ms = Date.now() - t;
fs.write_bytes('human.mesh', encode(names, levels));
info.levels = levels.map(l => [l.pos.length / 3, l.parts.map(p => `${p.name}/${p.material} ${p.tris.length / 3}`).join(', ')]);
return info;