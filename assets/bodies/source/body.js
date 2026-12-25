import { add, sub, mul, dot, cross, unit, mix, cone, ellipsoid, box, sheet, line, carve, Field } from './field.js';
import { hand, joints, frame, nail } from './hand.js';

const flip = p => [-p[0], p[1], p[2]];

// A side is written for the right half (x > 0) and reflected for the left one.
function mirrored(shape) {
  const at = shape.at.bind(shape), out = { ...shape, at: (x, y, z) => at(-x, y, z) };
  if (shape.lo) { out.lo = [-shape.hi[0], shape.lo[1], shape.lo[2]]; out.hi = [-shape.lo[0], shape.hi[1], shape.hi[2]]; }
  return out;
}
const mirrored_part = p => ({ k: p.k, shapes: p.shapes.map(mirrored), parts: p.parts.map(mirrored_part) });

// Puts a shape that is written in other axes into the space of the body.
function placed(shape, j) {
  const o = mul(j.wrist, 1000), { x, y, z } = j;
  const out = { ...shape, at: (a, b, c) => { a -= o[0]; b -= o[1]; c -= o[2]; return shape.at(a * x[0] + b * x[1] + c * x[2], a * y[0] + b * y[1] + c * y[2], a * z[0] + b * z[1] + c * z[2]); } };
  if (shape.lo) {
    const corners = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [i & 1 ? shape.hi[0] : shape.lo[0], i & 2 ? shape.hi[1] : shape.lo[1], i & 4 ? shape.hi[2] : shape.lo[2]]).map(p => add(o, add(add(mul(x, p[0]), mul(y, p[1])), mul(z, p[2]))));
    out.lo = [0, 1, 2].map(i => Math.min(...corners.map(c => c[i]))); out.hi = [0, 1, 2].map(i => Math.max(...corners.map(c => c[i])));
  }
  return out;
}
const placed_part = (p, j) => ({ k: p.k, shapes: p.shapes.map(s => placed(s, j)), parts: p.parts.map(c => placed_part(c, j)) });

function trunk() {
  const s = [], E = (c, r, k, axes = {}) => s.push(ellipsoid(c, r, { k, ...axes })), both = f => { f(1); f(-1); };
  E([0, 955, 6], [154, 100, 94], 36);
  E([0, 1085, 2], [143, 128, 90], 45);
  E([0, 1190, 2], [146, 120, 97], 45);
  E([0, 1290, 4], [156, 160, 103], 45);
  E([0, 1400, 14], [150, 72, 80], 40);
  both(m => {
    E([m * 118, 1424, 8], [66, 48, 48], 30);
    s.push(sheet([m * 20, 1530, 16], [m * 158, 1446, 10], [m * 24, 1430, 18], 24, { k: 26 }));
    E([m * 104, 1100, -2], [44, 125, 72], 40);
    E([m * 116, 1275, 38], [54, 124, 56], 34, { x: unit([1, -0.18 * m, 0]), y: unit([0.18 * m, 1, 0]) });
    E([m * 74, 1346, -64], [84, 56, 36], 20, { x: unit([1, 0.32 * m, 0.24 * m]), y: unit([-0.32 * m, 1, 0]) });
    E([m * 44, 1322, -72], [48, 40, 24], 20);
    s.push(cone([m * 120, 1350, -44], [m * 178, 1392, -14], 32, 26, { k: 24 }));
    E([m * 33, 1160, -70], [36, 105, 25], 20);
    E([m * 28, 1030, -70], [34, 74, 24], 24);
    s.push(cone([m * 34, 990, 68], [m * 38, 1270, 76], 30, 28, { k: 30 }));
    E([m * 50, 1385, 72], [60, 105, 36], 28);
    E([m * 98, 1376, 72], [50, 66, 28], 26, { x: unit([1, 0, -0.3 * m]) });
    s.push(cone([m * 26, 1545, 26], [m * 150, 1462, 14], 25, 19, { k: 28 }));
    s.push(cone([m * 18, 1449, -40], [m * 84, 1462, -40], 7, 7, { k: 14 }), cone([m * 84, 1462, -40], [m * 160, 1468, -4], 7, 8, { k: 14 }));
    E([m * 74, 918, 62], [80, 84, 66], 34);
    E([m * 118, 965, 8], [48, 100, 70], 42);
  });
  E([0, 900, -58], [36, 40, 32], 30);
  s.push(cone([0, 1450, 16], [0, 1610, 2], 63, 58, { k: 30 }));
  both(m => s.push(cone([m * 12, 1458, -40], [m * 58, 1622, 16], 10, 12, { k: 26 })));
  E([0, 1534, -48], [13, 17, 11], 12);
  s.push(...head());
  return s;
}

function head() {
  const s = [], E = (c, r, k, axes = {}) => s.push(ellipsoid(c, r, { k, ...axes })), both = f => { f(1); f(-1); };
  E([0, 1694, 6], [76, 86, 95], 16);
  E([0, 1714, -34], [65, 58, 60], 18);
  E([0, 1636, -40], [60, 62, 52], 24);
  E([0, 1604, -36], [52, 40, 52], 24);
  both(m => {
    s.push(cone([m * 54, 1630, 2], [m * 49, 1590, -12], 16, 14, { k: 22 }), cone([m * 49, 1590, -12], [m * 16, 1566, -70], 14, 14, { k: 24 }));
    E([m * 47, 1645, -54], [18, 12, 20], 20);
    E([m * 32, 1614, -64], [27, 30, 25], 22);
    s.push(cone([m * 10, 1690, -86], [m * 44, 1692, -68], 9, 8.5, { k: 16 }));
  });
  E([0, 1567, -80], [21, 15, 14], 16);
  both(m => s.push(carve(ellipsoid([m * 32, 1669, -98], [18, 11, 14], { k: 16 }))));
  both(m => E([m * 32, 1668, -70], [15.6, 13.0, 15.0], 6));
  both(m => s.push(carve(ellipsoid([m * 32, 1667.6, -88], [13.2, 4.6, 13], { k: 1.6 }))));
  s.push(cone([0, 1684, -88], [0, 1642, -109], 7.0, 8.6, { k: 14 }));
  E([0, 1636, -109], [9.0, 8.0, 9.4], 8);
  both(m => E([m * 11.0, 1632, -99], [7.0, 6.8, 9], 8));
  both(m => s.push(carve(ellipsoid([m * 6.2, 1625.5, -103], [3.2, 4, 5.2], { k: 2.4 }))));
  E([0, 1600, -82], [31, 20, 19], 14);
  E([0, 1598.2, -96.0], [25, 5.6, 8.0], 6);
  E([0, 1587.4, -94.5], [22, 6.2, 8.0], 6);
  s.push(carve(ellipsoid([0, 1592.8, -104], [24, 1.2, 6.5], { k: 2.6 })));
  both(m => {
    const x = unit([m, 0, 0.42]), y = unit([0, 1, 0.16]);
    E([m * 78, 1656, 12], [6.5, 31, 18], 5, { x, y });
    s.push(carve(ellipsoid([m * 86, 1660, 7], [6, 19, 9.5], { x, y, k: 5 })));
    E([m * 78, 1650, 6], [6, 11, 6], 5, { x, y });
  });
  return s;
}

function arm(j) {
  const a = flip(mul(j.shoulder, 1000)), e = flip(mul(j.elbow, 1000)), w = flip(mul(j.wrist, 1000));
  const s = [], f = frame(a, e, [0, 0, -1]), g = frame(e, w, [0, 0, -1]);
  // side is to the front, b points away from the body
  const E = (g, u, t, v, r, k) => s.push(ellipsoid(g.p(u, t, v), r, { x: g.s, y: g.d, z: cross(g.s, g.d), k }));
  E(f, -4, -0.03, 14, [42, 36, 34], 26);
  s.push(cone(f.p(-2, 0.06, 0), f.p(0, 1, 0), 45, 36, { k: 18 }));
  E(f, 0, 0.10, 10, [58, 80, 44], 24);
  E(f, 2, 0.30, 16, [42, 62, 35], 20);
  E(f, 20, 0.58, -4, [29, 88, 34], 16);
  E(f, -20, 0.46, -2, [29, 104, 37], 18);
  E(f, -16, 0.44, 14, [26, 82, 28], 16);
  s.push(cone(f.p(-22, 0.6, 0), f.p(-20, 0.97, 0), 19, 14, { k: 12 }));
  E(g, 0, 0, 0, [36, 34, 36], 14);
  E(g, -26, -0.02, 0, [15, 20, 15], 10);
  E(g, 18, 0.20, 16, [24, 84, 24], 20);
  E(g, 8, 0.30, -16, [32, 94, 27], 20);
  E(g, -14, 0.30, 8, [27, 94, 29], 20);
  s.push(cone(g.p(2, 0.02, 0), g.p(1, 0.62, 0), 38, 33, { k: 14 }));
  return { k: 26, shapes: s, parts: [] };
}

function leg() {
  const s = [], marks = [], E = (c, r, k, axes = {}) => s.push(ellipsoid(c, r, { k, ...axes }));
  s.push(cone([92, 905, 2], [95, 520, -4], 74, 46, { k: 24 }));
  E([98, 730, -30], [44, 182, 46], 24);
  E([124, 690, -8], [38, 172, 52], 26, { y: unit([-0.05, 1, 0]), x: unit([1, 0.05, 0]) });
  E([68, 566, -24], [29, 68, 31], 20, { y: unit([0.12, 1, 0]), x: unit([1, -0.12, 0]) });
  E([120, 580, -24], [24, 66, 28], 20);
  E([62, 820, 10], [48, 118, 64], 28);
  E([80, 715, 34], [33, 172, 40], 20); E([113, 710, 32], [32, 168, 38], 20);
  s.push(cone([64, 600, 34], [62, 470, 24], 15, 12, { k: 20 }), cone([126, 600, 32], [128, 470, 20], 14, 12, { k: 20 }));
  E([95, 500, -2], [50, 54, 48], 18);
  E([95, 508, -42], [25, 29, 17], 11);
  E([95, 462, -38], [15, 20, 13], 11);
  s.push(cone([95, 470, 0], [97, 110, 14], 45, 28, { k: 18 }));
  E([73, 384, 34], [33, 104, 38], 19, { y: unit([0.05, 1, 0]), x: unit([1, -0.05, 0]) });
  E([118, 394, 32], [30, 94, 34], 19);
  E([112, 350, -10], [28, 130, 30], 20);
  s.push(cone([88, 455, -30], [89, 150, -10], 12, 10, { k: 18 }));
  s.push(cone([97, 330, 30], [98, 56, 54], 21, 11, { k: 20 }));
  E([97, 92, 10], [29, 34, 35], 16);
  E([70, 92, 4], [11, 17, 14], 13); E([126, 80, 14], [10, 18, 13], 13);
  E([98, 33, 36], [30, 36, 34], 15);
  s.push(cone([97, 70, -12], [98, 30, -112], 33, 19, { k: 22 }));
  s.push(cone([113, 32, 14], [130, 18, -108], 24, 17, { k: 20 }));
  E([100, 20, -118], [46, 19, 36], 14, { x: unit([1, 0, 0.22]), z: unit([-0.22, 0, 1]) });
  E([72, 19, -122], [18, 19, 26], 12);
  s.push(carve(ellipsoid([62, -2, -42], [26, 18, 46], { k: 16 })));
  s.push(carve(box([100, -52, -60], [120, 50, 190], 0, { k: 5 })));
  const parts = [], toes = [[[79, 17, -140], [82, 14.5, -188], 15.0, 12.6, 11, 8.5], [[99, 15, -142], [101, 11, -188], 10.0, 8.8, 6.2, 5.6], [[114, 14, -138], [116, 10.5, -180], 9.4, 8.2, 5.6, 5.0], [[127, 13, -132], [129, 10, -170], 9.0, 7.8, 5.2, 4.7], [[139, 12, -122], [140, 9.5, -156], 8.8, 7.6, 4.8, 4.3]];
  toes.forEach(([a, b, ra, rb, half, long], i) => {
    const f = frame(a, b, [1, 0, 0]), up = f.b[1] > 0 ? f.b : mul(f.b, -1), h = { ...f, s: cross(f.d, up), b: up };
    h.p = (u, t, v) => add(add(mix(a, b, t), mul(h.s, u)), mul(up, v));
    parts.push({ k: 6, shapes: [
      cone(h.p(0, -0.4, i ? 2 : 0), h.p(0, 0.55, i ? 2.6 : 0.5), ra, ra * 0.92, { back: up, flat: 0.95, k: 4 }),
      ellipsoid(h.p(0, 0.86, -1), [rb, rb * 1.12, rb * 0.92], { x: h.s, y: h.d, z: up, k: 5 }),
      ...(i ? [ellipsoid(h.p(0, 0.42, 3.4), [ra * 0.82, 9, ra * 0.75], { x: h.s, y: h.d, z: up, k: 5 })] : []),
    ], parts: [] });
    marks.push(nail(h, f.l * 0.93, half, long, i ? 2 : 3));
  });
  return { part: { k: 26, shapes: s, parts }, marks };
}

export function body(rig) {
  const at = n => rig.bones.find(b => b.name === n).at, j = joints(rig);
  j.shoulder = at('upperarm_l'); j.elbow = at('lowerarm_l');
  const h = hand(j), right = arm(j), l = leg(), left = mirrored_part(right);
  const palm = placed_part(h.part, j);
  left.shapes.push(...palm.shapes); left.parts = palm.parts;
  const wrist = h.marks.map(m => placed(m, j)), m = [];
  m.push(...wrist, ...wrist.map(mirrored), ...l.marks, ...l.marks.map(mirrored));
  m.push(line([[0, 1290, -96], [0, 1160, -94], [0, 1094, -92]], 2.6, 9));
  m.push(line([[0, 1400, 118], [0, 1250, 118], [0, 1080, 104]], 3.5, 11));
  m.push(line([[0, 1086, -92], [0, 1080, -92]], 9, 5));
  for (const y of [1222, 1172, 1122]) for (const k of [1, -1]) m.push(line([[k * 8, y, -96], [k * 34, y + 3, -92], [k * 58, y + 9, -82]], 1.8, 7));
  const field = new Field({ k: 0, shapes: trunk(), parts: [left, mirrored_part(left), l.part, mirrored_part(l.part)] }, m);
  const plates = h.plates.map(p => placed({ ...p, at: p.plate.bind(p) }, j)), toes = l.marks.map(p => ({ ...p, at: p.plate.bind(p) }));
  const nails = [...plates, ...plates.map(mirrored), ...toes, ...toes.map(mirrored)];
  const nail_at = (x, y, z) => nails.some(p => x > p.lo[0] && y > p.lo[1] && z > p.lo[2] && x < p.hi[0] && y < p.hi[1] && z < p.hi[2] && p.at(x, y, z) > 0.04);
  return { field, j, nail_at };
}

export const VIEWS = [
  { label: 'front', location: [0, 0.9, -6.4], target: [0, 0.9, 0], up: [0, 1, 0], lens: 110 },
  { label: 'side', location: [-6.4, 0.9, 0], target: [0, 0.9, 0], up: [0, 1, 0], lens: 110 },
  { label: 'back', location: [0, 0.9, 6.4], target: [0, 0.9, 0], up: [0, 1, 0], lens: 110 },
  { label: 'three quarter', location: [-3.6, 1.7, -5.2], target: [0, 0.9, 0], up: [0, 1, 0], lens: 110 },
  { label: 'face', location: [-0.35, 1.72, -1.05], target: [0, 1.63, -0.02], up: [0, 1, 0], lens: 110 },
  { label: 'foot', location: [-0.55, 0.45, -0.85], target: [-0.1, 0.05, -0.07], up: [0, 1, 0], lens: 90 },
];
