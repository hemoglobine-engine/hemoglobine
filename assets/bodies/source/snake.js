// Makes snake.mesh, a small viper for games that show it from far away: ./make.sh WORK snake.
// It has three pieces: `front` with the head, `middle`, and `end` with the tail. `middle` fits onto itself, so a game can repeat it for a body of any length.
import { unit, sub, cone, ellipsoid, carve, Field, surface } from './field.js';
import { put } from './build.js';
import { decimated, sphere } from './assemble.js';
import { skeleton_of, pack, encode } from './skin.js';

const NOSE = -525, FRONT = -125, END = 125, TAIL = 475, NECK = -345;
const HEAD_TRIANGLES = 420, EYE = [38, 54, -448], EYE_RINGS = 3, DIAMOND_LENGTH = 125, RING_STEP = 25, SIDES = 10, SEAM = -325;
const E = (at, r, k) => ellipsoid(at, r, { k });
const step = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const round = (a, b, ra, rb, k) => cone(a, b, ra, rb, { k, back: [0, 1, 0], flat: 0.86 });

// A slim body: thickest behind the middle of the front piece, a thin neck, and a long tail like a whip.
const body = [
  round([0, 40, -190], [0, 40, 125], 43, 43, 24), round([0, 34, -330], [0, 40, -190], 25, 43, 24),
  round([0, 40, 125], [0, 24, 300], 43, 24, 24), round([0, 24, 300], [0, 8, TAIL - 8], 24, 5, 16),
];
// A head like an arrow: wide glands far behind the eyes, a flat crown, and a snout that gets narrow.
const head = [
  E([0, 40, -400], [50, 26, 52], 20), ...[1, -1].map(m => E([m * 42, 36, -376], [30, 22, 40], 16)),
  cone([0, 39, -415], [0, 33, -500], 42, 19, { k: 18, back: [0, 1, 0], flat: 0.62 }),
  ...[1, -1].map(m => ellipsoid([m * 34, 60, -444], [9, 7, 30], { x: unit([1, -0.35, m * 0.28]), y: unit([0.35, 1, 0]), k: 8 })),
];
const whole = new Field({ k: 0, shapes: [...body, ...head], parts: [] });
const piece = (from, to) => new Field({ k: 0, shapes: [...body, ...head, carve({ k: 0.01, at: (x, y, z) => z - from }), carve({ k: 0.01, at: (x, y, z) => to - z })], parts: [] });

// Half the thickness of the body behind the head, and the height of its middle over the ground.
const thickness = z => z < 125 ? 25 + 18 * step(-330, -190, z) : 41 * Math.max(0, 1 - ((z - 125) / 350) ** 1.3) + 2;
const middle_at = z => thickness(z) * 0.86 + 3 + 9 * (1 - step(SEAM, -190, z));
// Even rings, so that the body bends round in every corner. Two pieces share the ring where they meet.
function rings(from, to) {
  const pos = [], normals = [], tris = [], count = Math.round((to - from) / RING_STEP) + 1;
  for (let i = 0; i < count; i++) for (let k = 0; k < SIDES; k++) {
    const z = from + i * RING_STEP, a = 2 * Math.PI * k / SIDES, r = thickness(z), slope = (thickness(z - 5) - thickness(z + 5)) / 10;
    pos.push(r * Math.sin(a), middle_at(z) + 0.86 * r * Math.cos(a), z); normals.push(...unit([0.86 * Math.sin(a), Math.cos(a), slope]));
  }
  for (let i = 0; i + 1 < count; i++) for (let k = 0; k < SIDES; k++) {
    const a = i * SIDES + k, b = i * SIDES + (k + 1) % SIDES;
    tris.push(a, a + SIDES, b, b, a + SIDES, b + SIDES);
  }
  return { pos, normals, tris };
}

// Dark diamonds along the back, and a dark stripe behind each eye.
function tone([x, y, z]) {
  const side = Math.abs(Math.atan2(x, y - middle_at(Math.max(z, SEAM)))) / Math.PI, u = (z - NOSE) / DIAMOND_LENGTH, along = 2 * Math.abs(u - Math.floor(u) - 0.5);
  const on_body = step(SEAM - 12, SEAM, z), diamond = (1 - step(0.45, 0.8, along + side * 1.5)) * on_body;
  const stripe = (1 - on_body) * (1 - step(8, 14, Math.abs(y - 50))) * step(-440, -420, z) * step(20, 32, Math.abs(x));
  return Math.round(124 * (1 - 0.95 * Math.max(diamond, stripe)));
}

for (const o of Array.from(D.objects)) D.objects.remove(o);
const rig = JSON.parse(fs.read('snake.json')), bones = skeleton_of(rig), names = bones.map(b => b.name), spine = bones.filter(b => b.name.startsWith('spine_'));
// Two spine bones share each point by its place between them. So the skin follows each curve of the spine, and two pieces always meet.
function weights_at(z) {
  const first = spine[0].at[2], gap = spine[1].at[2] - first, at = Math.max(0, Math.min(spine.length - 1, (z - first) / gap)), i = Math.min(Math.floor(at), spine.length - 2);
  const on_head = 1 - step(NECK - 20, NECK + 20, z);
  return new Map([['head', on_head], [spine[i].name, (1 - on_head) * (1 - (at - i))], [spine[i + 1].name, (1 - on_head) * (at - i)]]);
}

const l = { pos: [], normals: [], tones: [], ids: [], shares: [], parts: [] };
function add(name, pos, normals, tris) {
  const base = l.pos.length / 3;
  for (let i = 0; i < pos.length; i += 3) {
    const p = [pos[i], pos[i + 1], pos[i + 2]], [ids, shares] = pack(names, weights_at(p[2]));
    l.tones.push(tone(p), 255, 0, 0); l.ids.push(...ids); l.shares.push(...shares);
  }
  l.pos.push(...pos); l.normals.push(...normals);
  return tris.map(v => v + base);
}
const net = surface(piece(NOSE - 60, SEAM + 4), [-150, -20, NOSE - 28], [150, 130, SEAM + 12], 3);
put(bulk, 'head', net.pos.map(v => v * 0.001), net.idx, new Int32Array(net.idx.length / 4).fill(4));
const skull = decimated(bulk, 'head', HEAD_TRIANGLES), skull_normals = [];
for (let i = 0; i < skull.pos.length; i += 3) skull_normals.push(...whole.normal(skull.pos[i], skull.pos[i + 1], skull.pos[i + 2], 3));
for (const [name, from, to] of [['front', SEAM, FRONT], ['middle', FRONT, END], ['end', END, TAIL]]) {
  const body = rings(from, to), tris = add(name, body.pos, body.normals, body.tris);
  if (name === 'front') tris.push(...add(name, Array.from(skull.pos), skull_normals, Array.from(skull.tris)));
  l.parts.push({ name, material: 'skin', tris });
}
for (const m of [-1, 1]) {
  const at = [m * EYE[0], EYE[1], EYE[2]], ball = sphere(at, 14, EYE_RINGS), base = l.pos.length / 3;
  for (let i = 0; i < ball.pos.length; i += 3) {
    l.normals.push(...unit(sub(ball.pos.slice(i, i + 3), at))); l.tones.push(128, 255, 0, 0); l.ids.push(names.indexOf('head'), 0, 0, 0); l.shares.push(255, 0, 0, 0);
  }
  l.pos.push(...ball.pos);
  l.parts.push({ name: 'eyes', material: 'eye', tris: ball.tris.map(v => v + base) });
}
fs.write_bytes('snake.mesh', encode(names, [l]));
return { points: l.pos.length / 3, parts: l.parts.map(p => `${p.name} ${p.tris.length / 3}`) };
