// The 3D phone. Every part is generated geometry or a canvas drawn here; units are millimetres.
import * as THREE from './vendor/three.module.js';

const RED = 0xc4103c, GOLD = 0xd8b23c;
const UI = '"Liberation Sans", Arial, Helvetica, sans-serif';

const rr = (w, h, r) => {
  const s = new THREE.Shape(), a = w / 2, b = h / 2;
  s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0);
  s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2);
  s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI);
  s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5);
  return s;
};
const slab = (w, h, r, d, bev, seg = 6) => {
  const g = new THREE.ExtrudeGeometry(rr(w - 2 * bev, h - 2 * bev, Math.max(.05, r - bev)), {
    depth: Math.max(.001, d - 2 * bev), bevelEnabled: true, bevelSize: bev, bevelThickness: bev, bevelSegments: seg, curveSegments: 28 });
  g.translate(0, 0, -(d - 2 * bev) / 2); return g;
};
const ringTube = (w, h, r, t) => {
  const pts = rr(w, h, r).getSpacedPoints(260).map(p => new THREE.Vector3(p.x, p.y, 0)); pts.pop();
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 520, t, 8, true);
};

// ---------- canvas art ----------
const cv = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
export const rrect = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

export function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const FLAKES = [[23.8, 17.4, 4.5], [-20.4, 6.8, 4.5], [28.4, -16.6, 4.2], [-26, -27.6, 4.1], [27.3, -49, 4.4], [-16.3, -60, 5.4]];
const SPARKS = [[-26.7, 20, 1.8], [-10.7, 21.7, 2.1], [13.3, 6.6, 1.6], [22.3, -4.8, 2.4], [-18.1, -11.3, 2], [27.9, -34.2, 1.6], [-25.8, -46.8, 1.9], [1.7, -49.8, 1.9], [13.8, -57, 2.7], [29.4, -61, 1.5]];

function backArt() {
  const k = 16, c = cv(71 * k, 149 * k), g = c.getContext('2d');
  g.translate(c.width / 2, c.height / 2); g.scale(k, -k);
  g.lineCap = 'round';
  for (const [x, y, r] of FLAKES) {
    g.save(); g.translate(x, y); g.strokeStyle = '#d9b07a'; g.lineWidth = .42;
    for (let i = 0; i < 6; i++) { g.save(); g.rotate(i * Math.PI / 3 + Math.PI / 6 * 1); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, r);
      for (const [q, l] of [[.42, .3], [.68, .27]]) { g.moveTo(-r * l, r * (q + l * .8)); g.lineTo(0, r * q); g.lineTo(r * l, r * (q + l * .8)); } g.stroke(); g.restore(); }
    g.restore();
  }
  const R = rng(11);
  const dots = [[-29.6, 17.4], [-22.2, 22.4], [-17.3, 22.6], [-17.6, 17], [6.5, 25.4], [27.8, 22.8], [-5.4, 18.1], [20.8, 11.7], [10.6, -1.2], [28.4, -1.4], [-26.4, -1.1], [-19.5, -.9], [20.2, -10.4], [23.4, -13], [-21, -12.4], [-20.6, -16], [-22.6, -18.3], [-17, -25], [30.2, -26.4], [-20.8, -31.6], [-9.2, -52], [-28.1, -55.6], [-9.8, -57.9], [-8, -59.9], [-2.3, -55.7], [5.4, -49.2], [10.7, -48], [16, -53.4], [5.8, -65], [18.5, -62], [21, -65.4], [28.2, -65.6], [29.5, -59]];
  for (const [x, y] of dots) { g.fillStyle = R() > .5 ? '#ecc9a4' : '#d99a86'; g.beginPath(); g.arc(x, y, .22 + R() * .2, 0, 7); g.fill(); }
  return c;
}

// Panel helper: 390-wide artboard placed on the glass.
const pulse = (g, x, y, s, col, lw = .13) => { g.strokeStyle = col; g.lineWidth = s * lw; g.lineJoin = g.lineCap = 'round'; g.beginPath(); [[-.5, 0], [-.27, 0], [-.12, -.32], [.08, .36], [.22, 0], [.5, 0]].forEach(([a, b], i) => i ? g.lineTo(x + a * s, y + b * s) : g.moveTo(x + a * s, y + b * s)); g.stroke(); };
export { pulse };
const txt = (g, s, x, y, px, col, w = 700, al = 'left') => { g.font = `${w} ${px}px ${UI}`; g.fillStyle = col; g.textAlign = al; g.textBaseline = 'alphabetic'; g.fillText(s, x, y); };
const LIME = '#c8f04b', DK = '#2b2829';

function status(g, y, page) {
  txt(g, '9:41', 26, y, 15, '#f3efee'); g.fillStyle = '#f3efee';
  for (let i = 0; i < 4; i++) g.fillRect(312 + i * 6, y - 4 - i * 2.4, 4, 4 + i * 2.4);
  rrect(g, 341, y - 12, 25, 12, 3.5); g.fill();
  if (page) txt(g, page, 366, y + 34, 13, '#8d8787', 700, 'right');
}
function list(g, y, items, col) {
  items.forEach(([s, st], i) => { const cy = y + i * 42; g.lineWidth = 3.4;
    if (st == 2) { g.fillStyle = LIME; g.beginPath(); g.arc(36, cy, 11, 0, 7); g.fill(); g.strokeStyle = DK; g.lineWidth = 2.6; g.beginPath(); g.moveTo(31, cy); g.lineTo(35, cy + 4); g.lineTo(42, cy - 4); g.stroke(); }
    else { g.strokeStyle = '#4c4747'; g.beginPath(); g.arc(36, cy, 9.5, 0, 7); g.stroke(); if (st == 1) { g.strokeStyle = col; g.beginPath(); g.arc(36, cy, 9.5, -.4, 3.6); g.stroke(); } }
    txt(g, s, 62, cy + 6, 18, st == 1 ? '#fff' : st == 2 ? '#c9c4c3' : '#6f6969', st == 1 ? 700 : 400); });
}
function foot(g, y, pct, col) {
  txt(g, 'Building your app', 24, y - 16, 16, '#f3efee'); txt(g, pct + '%', 352, y - 26, 16, col, 700, 'right');
  g.fillStyle = '#565050'; rrect(g, 24, y - 3, 342, 6, 3); g.fill(); g.fillStyle = col; rrect(g, 24, y - 3, 342 * pct / 100, 6, 3); g.fill();
}
function builder(g, H, { title, sub, col, page, card, items, pct, y0 }) {
  const Y = v => v; status(g, Y(22), page);
  pulse(g, 39, 62, 32, col); txt(g, 'Appy Pie', 62, 68, 19, '#f3efee');
  txt(g, title, 24, 136, 38, '#fff'); txt(g, sub, 24, 177, 38, col);
  card(g); list(g, H.list, items, col); foot(g, H.bar, pct, col);
  g.fillStyle = '#f3efee'; rrect(g, 129, H.home, 132, 5, 2.5); g.fill();
}
const ring = (g, x, y, r, w, p, a, b) => { g.lineCap = 'round'; g.lineWidth = w; g.strokeStyle = b; g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); g.strokeStyle = a; g.beginPath(); g.arc(x, y, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * p); g.stroke(); };

function frontArt() {
  const k = 26, W = 69, HH = 147, c = cv(W * k, HH * k), g = c.getContext('2d');
  g.fillStyle = '#322d2c'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = '#2c2727'; rrect(g, (W / 2 - 9.5) * k, 3.4 * k, 19 * k, 5.4 * k, 2.7 * k); g.fill();
  // place(x0,x1 = card edges in mm, yTop = card top mm, cardY = card top on the artboard, vertical px/mm)
  const place = (x0, x1, yTop, cardY, h, fn) => { g.save(); const s = (x1 - x0) * k / 342; g.translate((W / 2 + x0) * k - 24 * s, (HH / 2 - yTop) * k - cardY * s); g.scale(s, s);
    g.fillStyle = '#373233'; rrect(g, 0, 0, 390, h, 4); g.fill(); fn(g); g.restore(); };
  // A: step tracking
  place(-25.2, -6.8, 53.2, 202, 868, g => builder(g, { list: 583, bar: 781, home: 835 }, { title: 'Setting up', sub: 'step tracking', col: '#a5aefc', page: '03 / 03', pct: 88,
    items: [['Calorie counter', 2], ['Workout plan', 2], ['Step tracker', 1]], card(g) {
      g.fillStyle = '#b4bcfb'; rrect(g, 24, 202, 342, 322, 32); g.fill(); txt(g, '8,240', 54, 268, 46, DK); txt(g, 'steps', 196, 262, 18, '#6d72a8', 700);
      [.36, .6, .44, .82, .56, .98, .74].forEach((v, i) => { const x = 58 + i * 42; g.fillStyle = '#98a2f6'; rrect(g, x, 308, 24, 148, 12); g.fill(); g.fillStyle = DK; rrect(g, x, 456 - 148 * v, 24, 148 * v, 12); g.fill(); txt(g, 'MTWTFSS'[i], x + 12, 490, 13, '#4a4d78', 700, 'center'); }); } }));
  // B: workout plan
  place(.9, 25.1, 54.8, 202, 832, g => builder(g, { list: 556, bar: 746, home: 796 }, { title: 'Building your', sub: 'workout plan', col: '#fb8a4e', page: '02 / 03', pct: 57,
    items: [['Calorie counter', 2], ['Workout plan', 1], ['Step tracker', 0]], card(g) {
      g.fillStyle = '#fd9d6b'; rrect(g, 24, 202, 342, 304, 32); g.fill();
      g.save(); g.translate(195, 335); g.rotate(-.62); g.fillStyle = '#33292a'; rrect(g, -80, -9, 160, 18, 5); g.fill();
      for (const s of [-1, 1]) { rrect(g, s * 84 - 15, -52, 30, 104, 12); g.fill(); rrect(g, s * 114 - 13, -36, 26, 72, 11); g.fill(); } g.restore();
      txt(g, 'Full body   /   30 min', 195, 478, 18, '#5a2d20', 700, 'center'); } }));
  // C: finished app
  place(-26.2, -8.1, -4.6, 194, 868, g => { status(g, 28); pulse(g, 39, 74, 32, LIME); txt(g, 'Pulse', 62, 80, 19, '#f3efee');
    g.fillStyle = LIME; rrect(g, 238, 52, 128, 38, 19); g.fill(); txt(g, 'App ready', 302, 77, 17, '#3a4412', 700, 'center'); txt(g, 'Today', 24, 160, 46, '#fff');
    g.fillStyle = LIME; rrect(g, 24, 194, 342, 198, 28); g.fill(); txt(g, 'Calories', 48, 240, 20, DK); txt(g, '1,540', 48, 306, 46, DK); txt(g, 'of 2,000 kcal', 48, 340, 15, '#5d6b26', 400); ring(g, 286, 293, 49, 13, .77, DK, '#9fc52c'); txt(g, '77%', 286, 300, 20, DK, 700, 'center');
    g.fillStyle = '#403c44'; rrect(g, 24, 412, 342, 174, 28); g.fill(); g.save(); g.translate(0, 22); txt(g, 'Steps', 48, 430, 20, '#e6e1e2'); txt(g, '8,240', 48, 492, 42, '#a5aefc'); txt(g, 'This week', 48, 524, 14, '#8d8787', 400);
    [.45, .62, .5, .8, .66, .95, .86].forEach((v, i) => { const x = 206 + i * 20; g.fillStyle = '#4e4b5e'; rrect(g, x, 424, 12, 100, 6); g.fill(); g.fillStyle = '#a5aefc'; rrect(g, x, 524 - 100 * v, 12, 100 * v, 6); g.fill(); }); g.restore();
    g.fillStyle = '#fd9d6b'; rrect(g, 24, 600, 342, 144, 28); g.fill(); g.save(); g.translate(0, 17); txt(g, 'Full body', 48, 644, 34, '#33292a'); txt(g, '30 min workout', 48, 690, 15, '#8a4a30', 700); g.fillStyle = '#33292a'; g.beginPath(); g.arc(306, 655, 31, 0, 7); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 4; g.lineJoin = 'round'; g.beginPath(); g.moveTo(298, 643); g.lineTo(319, 655); g.lineTo(298, 667); g.closePath(); g.stroke(); g.restore();
    txt(g, 'Today', 40, 790, 17, LIME); txt(g, 'Workouts', 195, 790, 17, '#7d7777', 400, 'center'); txt(g, 'Profile', 352, 790, 17, '#7d7777', 400, 'right'); g.fillStyle = '#f3efee'; rrect(g, 129, 836, 132, 5, 2.5); g.fill(); });
  // D: calorie counter
  place(-.3, 24.2, -10.7, 210, 850, g => builder(g, { list: 572, bar: 763, home: 824 }, { title: 'Creating a', sub: 'calorie counter', col: LIME, page: '01 / 03', pct: 23,
    items: [['Calorie counter', 1], ['Workout plan', 0], ['Step tracker', 0]], card(g) {
      g.fillStyle = LIME; rrect(g, 24, 210, 342, 306, 32); g.fill(); ring(g, 195, 362, 97, 17, .75, '#33331f', '#a5f52a'); txt(g, '1,540', 195, 372, 50, DK, 700, 'center'); txt(g, 'of 2,000 kcal', 195, 404, 17, '#55621f', 700, 'center'); } }));
  return c;
}
const tex = (c, r) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = r.capabilities.getMaxAnisotropy(); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; };

// Flat rounded panel with 0..1 UVs across its box.
const plate = (w, h, r) => { const g = new THREE.ShapeGeometry(rr(w, h, r), 28), p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5); return g; };

// Ribbon tree: a tapered elliptical sweep through the zigzag, thin on the diagonals' tips and heavy at the base.
function treeGeo() {
  const P = [[.7, 11.2, .5], [-.6, 10, .55], [-4.1, 7.6, .65], [-1, 5.2, .75], [7.9, 1.7, .8], [5.6, -.7, .85], [-6.6, -4.9, .95], [-7.6, -7, 1], [2, -10.2, 1.05], [12.9, -12.8, 1.1], [9, -14.4, 1.15], [-11.6, -16.6, 1.25], [-11.6, -18.4, 1.3], [2, -20.4, 1.4], [18, -22.9, 1.45], [13, -25.4, 1.55], [-15.8, -31, 1.7], [-16.4, -33.4, 1.8], [2, -35.4, 1.95], [22.3, -37.4, 2.0], [17, -39.2, 2.1], [-18, -41.4, 2.2], [-21.6, -43, 2.25], [-14, -44.6, 2.35], [2, -45.2, 2.45]];
  const curve = new THREE.CatmullRomCurve3(P.map(p => new THREE.Vector3(p[0], p[1], 0)), false, 'centripetal'), N = 520, M = 18, pos = [], idx = [];
  const rad = u => { const f = u * (P.length - 1), i = Math.min(P.length - 2, f | 0); return P[i][2] + (P[i + 1][2] - P[i][2]) * (f - i); };
  for (let i = 0; i <= N; i++) { const u = i / N, c = curve.getPoint(u), r = rad(u);
    for (let j = 0; j < M; j++) { const a = j / M * Math.PI * 2; pos.push(c.x + Math.cos(a) * r * .5, c.y + Math.sin(a) * r, .2 + Math.max(0, .9 + Math.cos(a + .6) * .55) * Math.min(1.5, r)); } }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * M + j, b = i * M + (j + 1) % M, c = a + M, d = b + M; idx.push(a, b, c, b, d, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
// Faceted star: raised centre, alternating outline.
function starGeo(n, R, q, h) { const v = [], o = []; for (let i = 0; i < n * 2; i++) { const a = Math.PI / 2 + i * Math.PI / n, r = i % 2 ? R * q : R; o.push([Math.cos(a) * r, Math.sin(a) * r, 0]); } o.forEach((p, i) => v.push(0, 0, h, ...p, ...o[(i + 1) % o.length])); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.computeVertexNormals(); return g; }

function envMap(renderer, neutral = false) {
  const s = new THREE.Scene(), box = (x, y, z, w, h, d, c, i = 1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i) })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  s.background = new THREE.Color(0xc98a8c).multiplyScalar(.62);
  box(-3, 7, 6, 5, 3, .1, 0xffffff, 7); box(6, 5, 5, 2, 6, .1, 0xfff0e8, 3.4); box(9, 0, 1, .1, 9, 2.4, 0xffd8d4, 2.6);
  box(-9, 0, 1.5, .1, 12, 5, 0x24161c, 1); box(0, -8, 3, 14, .1, 8, 0x5a2a34, .7); box(1.5, .5, 10, 4, 2, .1, 0xffe9d8, .9);
  if (neutral) { s.background.set(0x8f8878); s.children.forEach(m => { const c = m.material.color, l = (c.r + c.g + c.b) / 3; c.setRGB(l, l * .985, l * .94); }); } else box(-9.5, 0, 0, .1, 22, 16, 0x3a2a32, 1);
  const p = new THREE.PMREMGenerator(renderer), t = p.fromScene(s, .035).texture; p.dispose(); return t;
}

export class Phone {
  constructor(w = 1920, h = 1080) {
    const R = this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true, premultipliedAlpha: true });
    R.setPixelRatio(1); R.setSize(w, h, false); R.setClearColor(0, 0); R.toneMapping = THREE.NoToneMapping;
    this.canvas = R.domElement; const S = this.scene = new THREE.Scene(); S.environment = envMap(R); S.environmentIntensity = .8;
    this.cam = new THREE.PerspectiveCamera(2 * Math.atan(540 / 900) * 180 / Math.PI, w / h, 100, 2000); this.cam.position.z = 900;
    const key = new THREE.DirectionalLight(0xfff4ee, 1.45); key.position.set(330, 420, 560); S.add(key);
    const fill = new THREE.DirectionalLight(0xffc9c4, .5); fill.position.set(300, -60, 480); S.add(fill);
    const genv = envMap(R, true), std = (o) => new THREE.MeshStandardMaterial(o), G = this.group = new THREE.Group(); S.add(G);
    const add = (g, m, x = 0, y = 0, z = 0, p = G) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); p.add(o); return o; };
    const red = std({ color: RED, metalness: .18, roughness: .32 }), gold = std({ color: 0xd2a63a, metalness: .75, roughness: .3, envMap: genv, envMapIntensity: 1.3 }), goldLine = std({ color: 0xc49a4a, metalness: .75, roughness: .4, envMap: genv, envMapIntensity: 1.2 });
    const dark = std({ color: 0x574d55, metalness: 0, roughness: .7, envMapIntensity: .8 }), black = std({ color: 0x2a2526, metalness: .2, roughness: .4 });
    add(slab(75, 153, 14, 11, 2.6, 10), red);

    // Back (built facing +z, then turned around).
    const B = new THREE.Group(); B.rotation.y = Math.PI; B.position.z = -5.5; G.add(B); const A = new THREE.Group(); A.position.x = -.2; B.add(A);
    add(plate(69.6, 147.6, 11.4), std({ color: 0xa80a37, metalness: 0, roughness: .62, envMapIntensity: .5 }), 0, 0, .03, B);
    add(plate(71, 149, 12), new THREE.MeshBasicMaterial({ map: tex(backArt(), R), transparent: true }), 0, 0, .07, A);
    add(ringTube(69.8, 147.8, 11.5, .3), goldLine, 0, 0, .02, B);
    add(treeGeo(), std({ color: 0xd9a93a, metalness: .72, roughness: .3, envMap: genv, envMapIntensity: 1.25, side: THREE.DoubleSide }), 0, 0, 0, A);
    const facet = std({ color: 0xe6cc8c, metalness: .25, roughness: .45, flatShading: true, envMap: genv, envMapIntensity: 1 });
    const st = add(starGeo(5, 5, .42, 1.3), facet, .5, 16.4, .1, A); st.rotation.z = -.05;
    for (const [x, y, r] of SPARKS) add(starGeo(4, r * 1.05, .3, .45), facet, x, y, .08, A);
    // Camera plateau
    const C = new THREE.Group(); C.position.set(0, 52.7, 0); B.add(C);
    add(slab(72.4, 45.2, 14.4, 2.6, 1.2), red, 0, 0, .1, C); add(ringTube(69.6, 42.6, 13.2, .42), goldLine, 0, 0, 1.45, C); add(slab(69, 42, 13, 1.6, .3), dark, 0, 0, 1.05, C);
    const cyl = (r, d, m, x, y, z, r2 = r) => { const o = add(new THREE.CylinderGeometry(r, r2, d, 64), m, x, y, z, C); o.rotation.x = Math.PI / 2; return o; };
    const tor = (r, t, m, x, y, z) => add(new THREE.TorusGeometry(r, t, 14, 72), m, x, y, z, C);
    const rim = std({ color: 0x4d454d, metalness: .5, roughness: .32, envMapIntensity: .9 }), glass = std({ color: 0x453d47, metalness: 0, roughness: .6, envMapIntensity: .5 }), deep = std({ color: 0x3b3550, metalness: 0, roughness: .5, envMapIntensity: .5 });
    for (const [x, y] of [[-21.6, 9.6], [-21.5, -8.9], [-2.7, -.4]]) {
      cyl(8.5, 2.2, rim, x, y, 2.6, 8.7); tor(8.05, .5, rim, x, y, 3.7); tor(6.9, .32, rim, x, y, 3.7); cyl(6.6, .3, glass, x, y, 3.62); tor(5.2, .16, rim, x, y, 3.8); cyl(3.9, .1, deep, x, y, 3.82); tor(3.9, .13, std({ color: 0x4d4370, metalness: .6, roughness: .3 }), x, y, 3.86);
      cyl(2.2, .1, std({ color: 0x2a2748, metalness: 0, roughness: .5, envMapIntensity: .4 }), x, y, 3.9); const hl = add(new THREE.CircleGeometry(.95, 24), new THREE.MeshBasicMaterial({ color: 0x5b63c8, transparent: true, opacity: .85 }), x + .35, y + .75, 3.98, C); hl.scale.y = .8; add(new THREE.CircleGeometry(.36, 20), new THREE.MeshBasicMaterial({ color: 0xc9ccff }), x + .6, y + .95, 4, C);
    }
    cyl(3.2, .3, new THREE.MeshBasicMaterial({ color: 0xf3f0d6 }), 22.5, 8, 1.9); for (const r of [2.5, 1.8, 1.1]) tor(r, .07, new THREE.MeshBasicMaterial({ color: 0xd9d4b4 }), 22.5, 8, 2.06);
    cyl(.9, .2, black, 22.7, -1.4, 1.85); cyl(3.6, .3, std({ color: 0x3b333b, roughness: .6, envMapIntensity: .5 }), 22.8, -10.8, 1.85); cyl(2.2, .1, deep, 22.8, -10.8, 2.05);

    // Front
    add(ringTube(71.4, 149.4, 12.8, .32), goldLine, 0, 0, 5.3); add(slab(70.8, 148.8, 12.4, 1, .4), black, 0, 0, 5.3);
    add(plate(69, 147, 11.5), new THREE.MeshBasicMaterial({ map: tex(frontArt(), R) }), 0, 0, 5.84);
    add(ringTube(67.4, 145.4, 10.6, .16), std({ color: 0x4a4444, roughness: .5 }), 0, 0, 5.82);
    // Volume keys: right-hand side from the front, left-hand side from the back.
    for (const y of [16.2, -21]) { const b = add(slab(4.2, 16.5, 2.1, 2.2, .9), gold, 37.5, y, 0); b.rotation.y = Math.PI / 2; }
  }
  // pose: [rx, ry, rz (deg), x, y (mm), px per mm]
  draw([rx, ry, rz, x, y, s]) {
    const d = Math.PI / 180; this.group.rotation.set(rx * d, ry * d, rz * d, 'ZXY'); this.group.position.set(x, y, 0);
    this.cam.zoom = s; this.cam.updateProjectionMatrix(); this.renderer.render(this.scene, this.cam); return this.canvas;
  }
}
