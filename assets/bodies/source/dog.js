// Makes dog.mesh, the body with its levels, weights and tones: ./make.sh WORK dog.
import { unit, sub, length, cone, ellipsoid, sheet, Field, surface } from './field.js';
import { put } from './build.js';
import { decimated, sphere } from './assemble.js';
import { skeleton_of, heat_weights, finder, pack, encode } from './skin.js';

const TRIANGLES = [24000, 8000, 2400, 700], RINGS = [12, 8, 5, 0], EYE = [35, 700, -430], NOSE = [0, 655, -553];
const E = (at, r, k) => ellipsoid(at, r, { k });

function trunk() {
  return [
    E([0, 478, 215], [80, 82, 104], 40), E([0, 478, 105], [72, 78, 110], 45), E([0, 458, -20], [88, 106, 150], 45), E([0, 446, -135], [86, 114, 116], 45),
    E([0, 398, -212], [44, 50, 48], 40), E([0, 545, -130], [36, 42, 90], 36), cone([0, 512, 230], [0, 535, -130], 44, 46, { k: 40 }),
    cone([0, 502, -200], [0, 658, -335], 82, 56, { k: 44 }),
    E([0, 692, -382], [58, 53, 66], 26), cone([0, 664, -430], [0, 645, -532], 36, 25, { k: 26 }), cone([0, 638, -415], [0, 626, -512], 27, 17, { k: 12 }), E(NOSE, [16, 13, 12], 6),
    ...[1, -1].flatMap(m => [E([m * 30, 716, -420], [17, 10, 16], 12), sheet([m * 38, 734, -362], [m * 57, 722, -336], [m * 74, 650, -372], 5, { k: 12 })]),
  ];
}

const paw = (x, z) => [E([x, 21, z], [25, 21, 36], 10), ...[-18, -7, 7, 18].map(d => E([x + d, 13, z - (Math.abs(d) > 10 ? 22 : 31)], [8.5, 13, 16], 5))];

const front = m => ({ k: 30, parts: [], shapes: [
  cone([m * 50, 556, -150], [m * 70, 440, -235], 34, 46, { k: 30 }), cone([m * 70, 432, -240], [m * 68, 338, -156], 47, 32, { k: 24 }), E([m * 67, 340, -132], [17, 24, 20], 14),
  cone([m * 66, 335, -150], [m * 62, 120, -151], 30, 17, { k: 18 }), cone([m * 62, 118, -151], [m * 62, 36, -162], 17, 17, { k: 10 }), ...paw(m * 62, -175),
] });
const hind = m => ({ k: 36, parts: [], shapes: [
  E([m * 52, 430, 218], [46, 98, 80], 36), cone([m * 60, 430, 215], [m * 66, 322, 172], 58, 42, { k: 30 }), cone([m * 65, 314, 172], [m * 62, 152, 306], 38, 16, { k: 22 }),
  E([m * 62, 144, 320], [14, 22, 17], 12), cone([m * 62, 138, 317], [m * 62, 36, 300], 16, 16, { k: 10 }), ...paw(m * 62, 285),
] });
const tail = { k: 16, parts: [], shapes: [
  cone([0, 505, 290], [0, 445, 352], 25, 21, { k: 14 }), cone([0, 445, 352], [0, 375, 387], 21, 19, { k: 14 }), cone([0, 375, 387], [0, 310, 422], 19, 15, { k: 14 }), cone([0, 310, 422], [0, 262, 470], 15, 7, { k: 14 }),
] };

const step = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function tone(p) {
  const [x, y, z] = [Math.abs(p[0]), p[1], p[2]], wave = 14 * Math.sin(z * 0.045 + Math.sin(x * 0.06)) + 8 * Math.sin(z * 0.11 + x * 0.05);
  const saddle = step(455, 515, y + wave) * step(-330, -270, z), muzzle = step(-440, -500, z), ear = step(46, 58, x) * step(630, 650, y) * step(-400, -385, z);
  return Math.round(124 - 50 * Math.max(saddle, 0.75 * muzzle, 0.8 * ear) + 4 * Math.sin(y * 0.07 + z * 0.05));
}

for (const o of Array.from(D.objects)) D.objects.remove(o);
const rig = JSON.parse(fs.read('dog.json')), bones = skeleton_of(rig), names = bones.map(b => b.name);
const field = new Field({ k: 0, shapes: trunk(), parts: [front(1), front(-1), hind(1), hind(-1), tail] });
const net = surface(field, [-140, -12, -600], [140, 780, 500], 3);
put(bulk, 'dog', net.pos.map(v => v * 0.001), net.idx, new Int32Array(net.idx.length / 4).fill(4));
const levels = TRIANGLES.map((triangles, index) => {
  const { pos, tris } = decimated(bulk, 'dog', triangles), normals = [], tones = [], coat = [], nose = [];
  for (let i = 0; i < pos.length; i += 3) {
    const p = [pos[i], pos[i + 1], pos[i + 2]], n = field.normal(...p, [0.5, 1, 2.2, 5][index]);
    let open = 0;
    for (const [r, w] of [[4, 0.4], [12, 0.35], [30, 0.25]]) open += w * Math.min(1, Math.max(0, field.at(p[0] + n[0] * r, p[1] + n[1] * r, p[2] + n[2] * r) / r));
    normals.push(...n); tones.push(tone(p), Math.round(255 * open), 0, 0);
  }
  for (let i = 0; i < tris.length; i += 3) {
    const middle = [0, 1, 2].map(k => (pos[tris[i] * 3 + k] + pos[tris[i + 1] * 3 + k] + pos[tris[i + 2] * 3 + k]) / 3);
    (length(sub(middle, NOSE)) < 17 ? nose : coat).push(tris[i], tris[i + 1], tris[i + 2]);
  }
  return { pos, normals, tones, parts: [{ name: 'body', material: 'hair', tris: coat }, { name: 'nose', material: 'skin', tris: nose }].filter(p => p.tris.length) };
});
const one = levels[1], heat = heat_weights(bulk, bones, one.pos, one.parts.flatMap(p => p.tris)), find = finder(one.pos, one.normals);
levels.forEach((l, index) => {
  l.ids = []; l.shares = [];
  for (let v = 0; v < l.pos.length; v += 3) {
    const near = index === 1 ? [[v / 3, 1]] : find(l.pos.slice(v, v + 3), l.normals.slice(v, v + 3)), w = new Map();
    for (const [j, s] of near) for (const [n, x] of heat.weights[j]) w.set(n, (w.get(n) ?? 0) + x * s);
    const [ids, shares] = pack(names, w);
    l.ids.push(...ids); l.shares.push(...shares);
  }
  if (!RINGS[index]) return;
  const tris = [];
  for (const m of [-1, 1]) {
    const at = [m * EYE[0], EYE[1], EYE[2]], ball = sphere(at, 11, RINGS[index]), base = l.pos.length / 3, way = unit([m * 0.6, 0.1, -0.8]);
    for (let i = 0; i < ball.pos.length; i += 3) {
      const n = unit(sub(ball.pos.slice(i, i + 3), at)), turn = Math.acos(Math.min(1, n[0] * way[0] + n[1] * way[1] + n[2] * way[2]));
      l.normals.push(...n); l.tones.push(turn < 0.45 ? 4 : 34, 255, 0, 0); l.ids.push(names.indexOf('head'), 0, 0, 0); l.shares.push(255, 0, 0, 0);
    }
    l.pos.push(...ball.pos); tris.push(...ball.tris.map(v => v + base));
  }
  l.parts.push({ name: 'eyes', material: 'eye', tris });
});
fs.write_bytes('dog.mesh', encode(names, levels));
return { bare: heat.bare, open: levels.map(l => { const seen = new Set(), t = l.parts.filter(p => p.name !== 'eyes').flatMap(p => p.tris); for (let i = 0; i < t.length; i += 3) for (let k = 0; k < 3; k++) seen.add(`${t[i + k]},${t[i + (k + 1) % 3]}`); return Array.from(seen).filter(e => !seen.has(e.split(',').reverse().join())).length; }), levels: levels.map(l => [l.pos.length / 3, l.parts.map(p => `${p.name} ${p.tris.length / 3}`).join(', ')]) };
