// Makes snake.mesh, a small viper for games that show it from far away: ./make.sh WORK snake.
// It has three pieces: `front` with the head, `middle`, and `end` with the tail. `middle` fits onto itself, so a game can repeat it for a body of any length.
import { unit, sub, cone, ellipsoid, carve, Field, surface } from './field.js';
import { put } from './build.js';
import { decimated, sphere } from './assemble.js';
import { skeleton_of, pack, encode } from './skin.js';

const NOSE = -525, FRONT = -125, END = 125, TAIL = 475, NECK = -345, OVERLAP = 3;
const TRIANGLES = { front: 800, middle: 340, end: 300 }, EYE = [47, 84, -446], EYE_RINGS = 4, DIAMOND_LENGTH = 125;
const E = (at, r, k) => ellipsoid(at, r, { k });
const step = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const round = (a, b, ra, rb, k) => cone(a, b, ra, rb, { k, back: [0, 1, 0], flat: 0.86 });

const body = [
  round([0, 65, -215], [0, 65, 215], 76, 76, 30), round([0, 52, -335], [0, 65, -215], 44, 76, 30),
  round([0, 65, 215], [0, 44, 335], 76, 47, 30), round([0, 44, 335], [0, 12, TAIL - 10], 47, 8, 20),
];
// Wide glands at the back of the jaw, a flat crown, brows over the eyes, and a short blunt snout.
const head = [
  E([0, 66, -398], [60, 36, 66], 26), ...[1, -1].map(m => E([m * 46, 56, -386], [36, 31, 50], 22)),
  cone([0, 62, -420], [0, 55, -496], 50, 28, { k: 22, back: [0, 1, 0], flat: 0.8 }),
  ...[1, -1].map(m => ellipsoid([m * 41, 98, -444], [12, 8, 36], { x: unit([1, -0.35, m * 0.28]), y: unit([0.35, 1, 0]), k: 10 })),
];
const whole = new Field({ k: 0, shapes: [...body, ...head], parts: [] });
const piece = (from, to) => new Field({ k: 0, shapes: [...body, ...head, carve({ k: 0.01, at: (x, y, z) => z - from }), carve({ k: 0.01, at: (x, y, z) => to - z })], parts: [] });

// Dark diamonds along the back, and a dark stripe behind each eye.
function tone([x, y, z]) {
  const middle = z < -215 ? 65 - 13 * step(-215, NECK, z) : z > 215 ? 65 - 53 * (z - 215) / 250 : 65;
  const side = Math.abs(Math.atan2(x, y - middle)) / Math.PI, u = (z - NOSE) / DIAMOND_LENGTH, along = 2 * Math.abs(u - Math.floor(u) - 0.5);
  const on_body = step(-352, -322, z), diamond = (1 - step(0.65, 0.95, along + side * 2.4)) * on_body;
  const stripe = (1 - on_body) * (1 - step(10, 18, Math.abs(y - 78))) * step(-440, -420, z) * step(24, 40, Math.abs(x));
  return Math.round(124 * (1 - 0.88 * Math.max(diamond, stripe)));
}

for (const o of Array.from(D.objects)) D.objects.remove(o);
const rig = JSON.parse(fs.read('snake.json')), bones = skeleton_of(rig), names = bones.map(b => b.name), spine = bones.filter(b => b.name.startsWith('spine_'));
// Two spine bones share each point by its place between them. So the skin follows each curve of the spine, and two pieces always meet.
function weights_at(z) {
  const first = spine[0].at[2], gap = spine[1].at[2] - first, at = Math.max(0, Math.min(spine.length - 1, (z - first) / gap)), i = Math.min(Math.floor(at), spine.length - 2);
  const on_head = 1 - step(NECK - 20, NECK + 20, z);
  return new Map([['head', on_head], [spine[i].name, (1 - on_head) * (1 - (at - i))], [spine[i + 1].name, (1 - on_head) * (at - i)]]);
}

const PIECES = { front: [NOSE - 60, FRONT + OVERLAP], middle: [FRONT - OVERLAP, END + OVERLAP], end: [END - OVERLAP, TAIL + 60] };
const l = { pos: [], normals: [], tones: [], ids: [], shares: [], parts: [] };
for (const [name, [from, to]] of Object.entries(PIECES)) {
  const net = surface(piece(from, to), [-150, -20, Math.max(from, NOSE - 20) - 8], [150, 160, Math.min(to, TAIL + 20) + 8], 4);
  put(bulk, name, net.pos.map(v => v * 0.001), net.idx, new Int32Array(net.idx.length / 4).fill(4));
  const { pos, tris } = decimated(bulk, name, TRIANGLES[name]), base = l.pos.length / 3;
  for (let i = 0; i < pos.length; i += 3) {
    const p = [pos[i], pos[i + 1], pos[i + 2]], [ids, shares] = pack(names, weights_at(p[2]));
    l.normals.push(...whole.normal(...p, 3)); l.tones.push(tone(p), 255, 0, 0); l.ids.push(...ids); l.shares.push(...shares);
  }
  l.pos.push(...pos);
  l.parts.push({ name, material: 'skin', tris: tris.map(v => v + base) });
}
for (const m of [-1, 1]) {
  const at = [m * EYE[0], EYE[1], EYE[2]], ball = sphere(at, 13, EYE_RINGS), base = l.pos.length / 3;
  for (let i = 0; i < ball.pos.length; i += 3) {
    l.normals.push(...unit(sub(ball.pos.slice(i, i + 3), at))); l.tones.push(128, 255, 0, 0); l.ids.push(names.indexOf('head'), 0, 0, 0); l.shares.push(255, 0, 0, 0);
  }
  l.pos.push(...ball.pos);
  l.parts.push({ name: 'eyes', material: 'eye', tris: ball.tris.map(v => v + base) });
}
fs.write_bytes('snake.mesh', encode(names, [l]));
return { points: l.pos.length / 3, parts: l.parts.map(p => `${p.name} ${p.tris.length / 3}`) };
