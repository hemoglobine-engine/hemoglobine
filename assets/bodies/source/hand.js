import { add, sub, mul, dot, cross, unit, mix, cone, ellipsoid, box, sheet, line } from './field.js';

export const FINGERS = ['index', 'middle', 'ring', 'pinky'];

// Local axes of the left hand in millimetres: x to the thumb, y to the fingers, z out of the back.
export function joints(rig) {
  const bone = n => rig.bones.find(b => b.name === n);
  const wrist = bone('hand_l').at, y = unit(sub(bone('hand_l').end, wrist)), x = [0, 0, -1], z = cross(x, y);
  const turn = d => [dot(d, x), dot(d, y), dot(d, z)];
  const local = p => mul(turn(sub(p, wrist)), 1000);
  const chain = f => [1, 2, 3].map(i => local(bone(`${f}_0${i}_l`).at)).concat([local(bone(`${f}_03_l`).end)]);
  const out = { wrist, x, y, z, side: mul(unit(turn(bone('thumb_01_l').flex_axis)), -1), thumb: chain('thumb'), root: {} };
  for (const f of FINGERS) { out[f] = chain(f); out.root[f] = local(bone(`${f}_metacarpal_l`).at); }
  out.world = p => add(wrist, mul(add(add(mul(x, p[0]), mul(y, p[1])), mul(z, p[2])), 0.001));
  return out;
}

const SIZE = { index: 1.0, middle: 1.03, ring: 0.955, pinky: 0.835 };

export function frame(a, b, side) {
  const d = unit(sub(b, a)), s = unit(sub(side, mul(d, dot(side, d))));
  return { d, s, b: cross(s, d), l: Math.hypot(...sub(b, a)), p: (u, t, v) => add(add(mix(a, b, t), mul(s, u)), mul(cross(s, d), v)) };
}

export function nail(f, at, half, long, top) {
  // at: middle of the plate along the bone in mm, half: half width, long: half length
  const c = f.p(0, 0, 0), reach = 3;
  return {
    plate: (x, y, z) => {
      const p = [x - c[0], y - c[1], z - c[2]], v = dot(p, f.b);
      if (v < top) return -1;
      const u = dot(p, f.s) / half, t = (dot(p, f.d) - at) / long;
      return 1 - (Math.abs(u) ** 3.2 + Math.abs(t) ** (t < 0 ? 2.3 : 2.8)) ** (1 / 2.8);
    },
    lo: add(f.p(0, at / f.l, 6), [-half - reach - 8, -half - reach - 8, -half - reach - 8]), hi: add(f.p(0, at / f.l, 6), [half + reach + 8, half + reach + 8, half + reach + 8]),
    at(x, y, z) {
      const e = this.plate(x, y, z);
      if (e < -0.5) return 0;
      const s = e * half;
      const rim = 0.62 * Math.exp(-((s + 0.35) ** 2) / 0.42) - 0.26 * Math.exp(-((s + 1.7) ** 2) / 1.1);
      return rim - 0.32 / (1 + Math.exp(-(s - 0.5) * 5));
    },
  };
}

function finger(name, c, z) {
  const f = [0, 1, 2].map(i => frame(c[i], c[i + 1], [1, 0, 0])), out = [], marks = [], k = 3.4 * z;
  const up = f[0].b, E = (at, r, g, k2 = k) => out.push(ellipsoid(at, mul(r, z), { x: g.s, y: g.d, k: k2 * 1 }));
  out.push(cone(f[0].p(0, -0.05, 0), f[0].p(0, 1, 0), 9.4 * z, 8.5 * z, { back: up, flat: 0.97, k }));
  out.push(cone(f[1].p(0, 0, 0), f[1].p(0, 1, 0), 8.3 * z, 7.5 * z, { back: f[1].b, flat: 0.93, k }));
  out.push(cone(f[2].p(0, 0, 0), f[2].p(0, 0.62, -0.4), 7.4 * z, 7.0 * z, { back: f[2].b, flat: 0.86, k }));
  E(f[1].p(0, 0, 0.7 * z), [9.1, 10.5, 7.9], f[1]);
  E(f[2].p(0, 0, 0.4 * z), [7.9, 8.0, 6.3], f[2]);
  E(f[0].p(0, 0.66, -2.6 * z), [8.3, 14.0, 7.6], f[0]);
  E(f[1].p(0, 0.5, -2.0 * z), [7.8, 11.0, 6.8], f[1]);
  E(f[2].p(0, 0.50, -1.9 * z), [7.7, 9.6, 6.5], f[2]);
  E(f[2].p(0, 0.62, 0.4 * z), [7.5, 9.4, 5.6], f[2], 2);
  const wrinkle = (g, t, half, depth, width, bow) => marks.push(line([-1, -0.55, 0, 0.55, 1].map(u => g.p(u * half * z, t + bow * (1 - u * u) / g.l, (8.6 - 2.4 * u * u) * z)), depth, width, g.b));
  for (const [t, d, b] of [[-0.10, 0.34, -1.6], [-0.035, 0.42, -0.6], [0.035, 0.42, 0.6], [0.10, 0.3, 1.6]]) wrinkle(f[1], t, 6.6, d, 0.75, b);
  for (const [t, d, b] of [[-0.10, 0.26, -0.8], [0.0, 0.32, 0], [0.10, 0.24, 0.8]]) wrinkle(f[2], t, 5.4, d, 0.62, b);
  const crease = (g, t, half, down, depth, width) => marks.push(line([-1, -0.6, 0, 0.6, 1].map(u => g.p(u * half * z, t, (-down + 4.6 * u * u) * z)), depth, width, g.b));
  crease(f[1], -0.03, 9.6, 9.6, 0.95, 0.95); crease(f[1], 0.05, 8.6, 9.4, 0.5, 0.8);
  crease(f[2], 0.0, 8.4, 7.9, 0.75, 0.85);
  crease(f[0], name === 'pinky' ? 0.50 : 0.46, 9.4, 11.2, 0.95, 1.05);
  const plate = nail(f[2], 13.4 * f[2].l / 21, 6.7 * z, 7.3 * f[2].l / 21, 1.0);
  marks.push(plate);
  return { shapes: out, marks, plate, f };
}

function thumb(c, side) {
  const f = [0, 1, 2].map(i => frame(c[i], c[i + 1], side)), out = [], marks = [];
  const E = (at, r, g, k) => out.push(ellipsoid(at, r, { x: g.s, y: g.d, k }));
  out.push(cone(f[0].p(0, 0.05, 0), f[0].p(0, 1, 0), 11.2, 9.8, { back: f[0].b, flat: 0.95, k: 6 }));
  out.push(cone(f[1].p(0, 0, 0), f[1].p(0, 1, 0), 9.6, 9.1, { back: f[1].b, flat: 0.93, k: 4 }));
  out.push(cone(f[2].p(0, 0, -0.2), f[2].p(0, 0.6, -1.2), 9.0, 8.4, { back: f[2].b, flat: 0.8, k: 4 }));
  E(f[1].p(0, 0, 0.8), [10.5, 10.5, 9.5], f[1], 5);
  E(f[2].p(0, 0, 0.6), [10.0, 9.0, 8.0], f[2], 4);
  E(f[1].p(0, 0.48, -2.6), [9.4, 13, 8.2], f[1], 4);
  E(f[2].p(0, 0.45, -2.6), [9.9, 11.8, 7.6], f[2], 4);
  E(f[2].p(0, 0.62, -0.2), [9.9, 10.6, 6.4], f[2], 2);
  for (const [t, d, b] of [[-0.09, 0.32, -1], [-0.01, 0.4, 0], [0.08, 0.32, 1]]) marks.push(line([-1, -0.5, 0, 0.5, 1].map(u => f[2].p(u * 7.6, t + b * (1 - u * u) / 26, 8.4 - 2.2 * u * u)), d, 0.75, f[2].b));
  marks.push(line([-1, -0.6, 0, 0.6, 1].map(u => f[2].p(u * 10, 0, -9.4 + 5 * u * u)), 0.85, 0.95, f[2].b));
  marks.push(line([-1, -0.6, 0, 0.6, 1].map(u => f[1].p(u * 10.6, 0.02, -10.4 + 5 * u * u)), 0.7, 1.1, f[1].b));
  const plate = nail(f[2], 15.8, 8.5, 8.9, 1.0);
  marks.push(plate);
  return { shapes: out, marks, plate, f };
}

export function hand(j) {
  const palm = [], marks = [], groups = [];
  const ray = { index: [-1.6, 12.2, 12.0], middle: [-0.6, 12.4, 12.4], ring: [-1.6, 11.8, 11.6], pinky: [-3.0, 11.0, 9.6] };
  for (const n of FINGERS) {
    const [v, ra, rb] = ray[n], head = j[n][0], root = j.root[n];
    palm.push(cone([root[0], root[1] - 4, v], [head[0], head[1] - 2, v], ra, rb, { k: 9 }));
    palm.push(ellipsoid([head[0], head[1] - 0.5, 3.4], n === 'pinky' ? [6.0, 8.6, 6.6] : [7.6, 9.6, 7.9], { k: 6 }));
    palm.push(cone([head[0] * 0.62, 34, 9.6], [head[0], head[1] - 6, 10.0], 1.7, 1.5, { k: 5 }));
  }
  palm.push(box([-5, 52, -3], [22, 26, 5], 6, { k: 10 }));
  for (const [a, b, web] of [['index', 'middle', 111], ['middle', 'ring', 109], ['ring', 'pinky', 98]]) {
    const m = mix(j[a][0], j[b][0], 0.5), o = mix(j[a][1], j[b][1], 0.5), t = (web - m[1]) / (o[1] - m[1]);
    const w = mix(m, o, t);
    palm.push(cone([m[0], m[1] - 2, -3], [w[0], web - 5.4, -5.0], 9.4, 5.0, { back: [0, 0, 1], flat: 1.05, k: 6 }));
  }
  palm.push(ellipsoid([-7, 88, -10.5], [30, 8.5, 5.8], { x: unit([1, 0.17, 0]), y: unit([-0.17, 1, 0]), k: 7 }));
  palm.push(ellipsoid([-28, 40, -9], [11.5, 31, 11.0], { x: unit([1, 0.13, 0]), y: unit([-0.13, 1, 0]), k: 8 }));
  const m = frame(j.thumb[0], j.thumb[1], j.side);
  palm.push(ellipsoid(add(m.p(0, 0.45, -5.5), [-6, 2, 0]), [13.6, 25.5, 12.0], { x: m.s, y: m.d, k: 9 }));
  palm.push(ellipsoid([13, 20, -9], [13, 15, 10.0], { k: 9 }));
  palm.push(ellipsoid([31, 57, -6.5], [8.2, 24, 8.0], { x: unit([0.93, -0.36, 0]), y: unit([0.36, 0.93, 0]), k: 9 }));
  palm.push(sheet([19, 34, -8], [48, 58, -25], [31, 85, -4], 3.6, { k: 9 }));
  palm.push(cone([1, -6, -0.5], [0, 26, -1.5], 25.0, 24.5, { flat: 0.68, k: 12 }));
  palm.push(cone([1, -110, 0], [1, -6, 0], 36, 25.0, { flat: 0.76, k: 14 }));
  palm.push(ellipsoid([-19, -14, 9.5], [7.5, 10, 6.2], { k: 9 }));
  palm.push(ellipsoid([22, -4, 5], [7.5, 13, 9], { k: 9 }));
  for (const [x0, x1] of [[-6, -9], [3, 4]]) palm.push(cone([x0, 4, -16.0], [x1, -70, -19.5], 1.7, 1.6, { k: 5 }));

  const t = thumb(j.thumb, j.side);
  groups.push({ k: 8, shapes: t.shapes, parts: [] }); marks.push(...t.marks);
  const plates = [t.plate];
  for (const n of FINGERS) {
    const f = finger(n, j[n], SIZE[n]);
    groups.push({ k: 6.5, shapes: f.shapes, parts: [] }); marks.push(...f.marks); plates.push(f.plate);
  }
  const low = [0, 0, 1], P = (points, depth, width) => marks.push(line(points, depth, width, low));
  P([[31, 74, -14], [22, 70, -17], [15, 60, -18.5], [9, 46, -19], [6, 32, -18.5], [6, 18, -18]], 1.25, 1.25);
  P([[33, 76, -13], [20, 72, -16.5], [4, 67, -17], [-14, 58, -17.5], [-30, 46, -19]], 1.0, 1.15);
  P([[14, 97, -15], [7, 86, -17], [-6, 78, -17.5], [-22, 73, -17], [-41, 71, -13]], 1.05, 1.15);
  P([[-22, 3, -17], [-8, 1, -19], [8, 1, -19], [22, 4, -16]], 0.8, 1.0);
  P([[-22, -4, -17], [-6, -6, -19], [10, -5, -19], [22, -3, -16]], 0.6, 0.9);
  for (const v of [[[-8, 8, 16], [-9, 28, 13.5], [-6, 46, 11.5], [-9, 66, 10.5], [-8, 80, 9]], [[-26, 22, 11], [-25, 42, 10.2], [-28, 60, 9], [-28, 72, 7.6]], [[-6, 46, 11.5], [-15, 54, 11], [-25, 42, 10.2]], [[16, 6, 15], [15, 30, 12.6], [14, 52, 11.2], [15, 72, 10]]]) P(v, -0.75, 1.5);
  return { part: { k: 0, shapes: palm, parts: groups }, marks, plates };
}

export const VIEWS = [
  { label: 'back', location: [0, 0.075, 0.9], target: [0.005, 0.075, 0], up: [0, 1, 0], lens: 110 },
  { label: 'palm', location: [0, 0.075, -0.9], target: [0.005, 0.075, 0], up: [0, 1, 0], lens: 110 },
  { label: 'thumb side', location: [0.9, 0.075, 0.08], target: [0, 0.075, -0.01], up: [0, 1, 0], lens: 110 },
  { label: 'three quarter', location: [0.5, -0.2, 0.62], target: [0.01, 0.075, -0.01], up: [0, 1, 0], lens: 110 },
];
