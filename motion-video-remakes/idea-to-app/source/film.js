// "Got an idea? From idea to app": deterministic 60fps film. render(t) draws any instant of 0..7.84s.
import { Phone, rng, rrect, pulse } from './phone.js';

export const W = 1920, H = 1080, FPS = 60, DURATION = 7.84;
const UI = '"Liberation Sans", Arial, Helvetica, sans-serif', DISP = 'InterFilm, Inter, sans-serif', TAU = Math.PI * 2;
const cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t;
const ss = (a, b, t) => { t = cl((t - a) / (b - a)); return t * t * (3 - 2 * t); };
const out3 = t => 1 - (1 - cl(t)) ** 3;
const hex = c => { const n = parseInt(c.slice(1), 16); return [n >> 16, n >> 8 & 255, n & 255]; };
const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const mixc = (a, b, t) => a.map((v, i) => mix(v, b[i], t));

// Keyframe track. Keys are read-off times; each is snapped to the frame it was seen on. Monotone cubic in between.
const snap = t => Math.floor(t * 60 + 1e-6) / 60 + .008;
function K(keys, raw) {
  const T = keys.map(k => raw ? k[0] : snap(k[0])), n = T.length, col = typeof keys[0][1] == 'string', V = keys.map(k => col ? hex(k[1]) : k.slice(1)), D = V[0].length;
  const M = V.map(() => Array(D).fill(0));
  for (let d = 0; d < D; d++) { const s = []; for (let i = 0; i < n - 1; i++) s.push((V[i + 1][d] - V[i][d]) / (T[i + 1] - T[i]));
    for (let i = 1; i < n - 1; i++) if (s[i - 1] * s[i] > 0) { const h0 = T[i] - T[i - 1], h1 = T[i + 1] - T[i], a = 2 * h1 + h0, b = h1 + 2 * h0; M[i][d] = (a + b) / (a / s[i - 1] + b / s[i]); }
    if (n > 1) { M[0][d] = s[0]; M[n - 1][d] = 0; } }
  return t => { let r; if (t <= T[0]) r = V[0]; else if (t >= T[n - 1]) r = V[n - 1]; else { let i = 0; while (t > T[i + 1]) i++; const h = T[i + 1] - T[i], u = (t - T[i]) / h, u2 = u * u, u3 = u2 * u;
    r = V[i].map((v, d) => (2 * u3 - 3 * u2 + 1) * v + (u3 - 2 * u2 + u) * h * M[i][d] + (3 * u2 - 2 * u3) * V[i + 1][d] + (u3 - u2) * h * M[i + 1][d]); }
    return r.length == 1 ? r[0] : r; };
}
const blob = (g, x, y, r, c, a) => { const q = g.createRadialGradient(x, y, 0, x, y, r); for (let i = 0; i <= 8; i++) { const u = i / 8; q.addColorStop(u, rgb(c, a * (1 - u * u * (3 - 2 * u)))); } g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); };

const CUT = [0, .8333, 2.05, 2.9334, 4.65, 5.3167, 99];

// ---------------- shared backdrop ----------------
const BG = hex('#fde9f1');
function backdrop(g) {
  g.fillStyle = rgb(BG); g.fillRect(0, 0, W, H);
  blob(g, 200, 40, 760, hex('#fde4ee'), .8); blob(g, 1700, 120, 900, hex('#fdeef4'), .9); blob(g, 250, 1050, 800, hex('#fdeef4'), .9);
  blob(g, 1650, 960, 800, hex('#fbe3eb'), .8); blob(g, 960, 500, 640, hex('#fee7f4'), .9);
}
// cream light that wanders through the first act
const cream = K([[.075, 1040, -260, 0], [.108, 1000, 20, .8], [.141, 980, 190, 1], [.19, 1020, 340, 1], [.241, 1220, 500, 1], [.308, 1400, 700, 1], [.5, 1660, 900, 1], [.64, 1600, 840, 1], [.75, 1400, 520, .9], [.81, 1200, 420, 1], [.9, 700, 200, 1], [.95, 420, 40, 1], [1.1, 60, -40, .8], [1.3, -200, -200, 0]]);
const pinkGlow = K([[.008, 640, 930, .9], [.041, 480, 800, .75], [.1, 760, 700, 1], [.141, 740, 720, .85], [.19, 820, 700, .5], [.241, 900, 700, .3], [.32, 1000, 640, .12], [.45, 1000, 640, 0]]);

// ---------------- act 1: "Got an idea ?" ----------------
const tw = K([[.018, 1140], [.041, 1120], [.085, 1083], [.108, 1072], [.141, 1050], [.175, 1000], [.208, 965], [.241, 918], [.275, 888], [.308, 852], [.341, 828], [.375, 798], [.408, 780], [.441, 761], [.475, 743], [.508, 728], [.541, 714], [.575, 701], [.608, 689], [.641, 678], [.674, 668], [.708, 658], [.741, 648], [.774, 639], [.818, 630]]);
const tl = K([[.018, 225], [.041, 300], [.075, 366], [.085, 391], [.108, 402], [.141, 432], [.175, 462], [.208, 486], [.241, 510], [.275, 528], [.308, 546], [.341, 558], [.375, 570], [.408, 584], [.441, 593], [.475, 602], [.508, 609], [.541, 616], [.575, 622], [.608, 628], [.641, 633], [.674, 638], [.708, 642], [.741, 647], [.774, 651], [.818, 655]]);
const rise = K([[.62, 0], [.674, -4], [.708, -9], [.741, -19], [.774, -37], [.808, -72], [.825, -104]]);
const yGot = K([[.018, 770], [.041, 706], [.052, 675], [.085, 626], [.108, 606], [.141, 582], [.175, 564], [.208, 552], [.241, 546], [.308, 541], [.4, 540]]);
const rGot = K([[.018, -12], [.041, -8], [.075, -5], [.108, -3], [.175, -1], [.25, 0]]);
const yAn = K([[.102, 787], [.108, 780], [.141, 666], [.175, 624], [.208, 594], [.241, 576], [.275, 562], [.308, 551], [.341, 545], [.42, 540]]);
const yId = K([[.218, 746], [.235, 694], [.252, 649], [.285, 611], [.308, 594], [.341, 576], [.375, 562], [.408, 554], [.441, 549], [.508, 543], [.56, 540]]);
const rId = K([[.218, 7], [.275, 5], [.341, 3], [.408, 1.5], [.5, 0]]);
const cL = K([[.0, '#e80028'], [.1, '#d8002f'], [.141, '#c01a3c'], [.19, '#a82a40'], [.241, '#8e2a3c'], [.308, '#743038'], [.4, '#613238'], [.6, '#573538'], [.7, '#5f403f'], [.75, '#6b4c44'], [.818, '#a5896c']]);
const cM = K([[.09, '#e60052'], [.141, '#e01050'], [.19, '#e0484a'], [.241, '#c04850'], [.308, '#a04446'], [.4, '#7a3a3c'], [.6, '#664640'], [.7, '#8a6a58'], [.75, '#a58260'], [.818, '#cfae82']]);
const cN = K([[.2, '#f27a62'], [.241, '#f0905f'], [.308, '#ea8a60'], [.4, '#d05848'], [.5, '#8a4c44'], [.6, '#7c564c'], [.7, '#a88468'], [.75, '#c8a478'], [.818, '#eccb96']]);
const cR = K([[.2, '#f29a70'], [.241, '#f6b880'], [.308, '#e98a60'], [.4, '#d8705a'], [.5, '#8c6050'], [.6, '#98705c'], [.7, '#c09a78'], [.75, '#d8b688'], [.818, '#f4d6a2']]);

function glyphBurst(g, kind, x, y, r, a, c, blur) {
  g.save(); g.translate(x, y); g.rotate(a); g.fillStyle = g.strokeStyle = c; g.filter = `blur(${blur}px)`; g.lineCap = 'round';
  if (kind == 'star') { g.beginPath(); for (let i = 0; i < 4; i++) { const p = i * TAU / 4 - .8, q = p + TAU / 4; g[i ? 'lineTo' : 'moveTo'](Math.cos(p) * r, Math.sin(p) * r); g.quadraticCurveTo(Math.cos(p + TAU / 8) * r * .36, Math.sin(p + TAU / 8) * r * .36, Math.cos(q) * r, Math.sin(q) * r); } g.fill(); }
  else if (kind == 'flake') { g.lineWidth = r * .1; for (let i = 0; i < 6; i++) { g.rotate(TAU / 6); g.beginPath(); g.moveTo(0, 0); g.lineTo(r, 0); g.moveTo(r * .9, -r * .3); g.lineTo(r * .58, 0); g.lineTo(r * .9, r * .3); g.stroke(); } }
  else for (let i = 0; i < 6; i++) { g.rotate(TAU / 6); g.globalAlpha = i % 3 ? .62 : 1; g.beginPath(); g.moveTo(r * .14, 0); g.quadraticCurveTo(r * .8, -r * .34, r, 0); g.quadraticCurveTo(r * .8, r * .34, r * .14, 0); g.fill(); g.fillRect(0, -r * .04, r * .6, r * .08); }
  g.restore();
}
function act1(g, t) {
  backdrop(g);
  const [px, py, pa] = pinkGlow(t); blob(g, px, py, 620, hex('#f58ea6'), pa * .5); blob(g, px, py, 1150, hex('#f9d3ee'), pa * .3);
  const [cx, cy, ca] = cream(t); blob(g, cx, cy, 700, hex('#fffcf5'), ca * .95);
  const F = 150, font = `560 ${F}px ${DISP}`; g.font = font; g.letterSpacing = `${-F * .035}px`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const full = g.measureText('Got an idea ?').width, s = tw(t) / full, x0 = tl(t), up = rise(t), cap = F * .727 / 2;
  const L = cL(t), M = cM(t), N = cN(t), R = cR(t);
  const word = (w, pre, y, rot, a, stops) => { const o = g.measureText(pre).width, ww = g.measureText(w).width; g.save(); g.translate(x0 + (o + ww / 2) * s, y + up); g.rotate(rot * Math.PI / 180); g.scale(s, s); g.globalAlpha = a;
    const q = g.createLinearGradient(-ww / 2, 0, ww / 2, 0); stops.forEach((c, i) => q.addColorStop(i / (stops.length - 1), rgb(c))); g.shadowColor = rgb(stops.at(-1), .5 * (1 - ss(.35, .6, t) * .7)); g.shadowBlur = 34; g.fillStyle = q; g.fillText(w, -ww / 2, cap); g.restore(); };
  if (t < .0167) glyphBurst(g, 'star', 570, 938, 158, -.02, '#ea0029', 9);
  else word('Got', '', yGot(t), rGot(t), 1, [L, mixc(L, M, .35)]);
  if (t >= .0833 && t < .1) glyphBurst(g, 'flake', 823, 950, 98, .08, '#e2004c', 2);
  if (t >= .1) word('an', 'Got ', yAn(t), 0, 1, [mixc(L, M, .7), t < .3 ? mixc(M, N, ss(.15, .2, t) * .4) : M]);
  if (t >= .2 && t < .2167) glyphBurst(g, 'burst', 1197, 878, 150, .62, '#ee5a60', 5);
  if (t >= .2167) word('idea ?', 'Got an ', yId(t), rId(t), 1, [mixc(M, N, .6), N, R]);
}

// ---------------- act 2: the prompt bar ----------------
const barT = K([[.835, 49], [.852, 83], [.868, 154], [.885, 220], [.902, 262], [.918, 291], [.935, 312], [.952, 329], [.985, 354], [1.02, 371], [1.052, 383], [1.1, 393], [1.15, 398], [1.2, 399], [1.25, 398], [1.285, 397], [1.302, 395], [1.318, 393], [1.335, 390], [1.352, 384], [1.368, 376], [1.385, 367], [1.402, 361], [1.418, 355], [1.435, 351], [1.452, 348], [1.485, 342], [1.52, 338], [1.6, 331], [1.7, 327], [1.8, 325], [2.04, 323]]);
const barB = K([[.835, 226], [.852, 285], [.868, 382], [.885, 463], [.902, 515], [.918, 552], [.935, 580], [.952, 602], [.985, 635], [1.02, 657], [1.052, 672], [1.1, 685], [1.15, 690], [1.2, 691], [1.25, 692], [1.285, 694], [1.302, 695], [1.318, 697], [1.335, 701], [1.352, 707], [1.368, 716], [1.385, 725], [1.402, 732], [1.418, 738], [1.435, 742], [1.452, 746], [1.485, 752], [1.52, 757], [1.6, 764], [1.7, 767], [1.8, 768], [2.04, 767]]);
const barL = K([[.835, 604], [.852, 556], [.875, 522], [.908, 486], [.941, 456], [.975, 432], [1.008, 414], [1.041, 402], [1.075, 396], [1.108, 387], [1.141, 378], [1.175, 372], [1.208, 360], [1.241, 342], [1.275, 312], [1.308, 258], [1.335, 150], [1.352, 40]]);
const txL = K([[0.941, 520], [0.975, 522], [1.008, 534], [1.041, 546], [1.075, 552], [1.108, 558], [1.141, 564], [1.175, 564], [1.208, 552], [1.241, 540], [1.275, 510], [1.308, 462], [1.341, 354], [1.352, 239], [1.38, 85], [1.408, -205], [1.441, -405], [1.475, -528], [1.508, -633], [1.541, -702], [1.575, -773], [1.608, -810], [1.641, -845], [1.675, -880], [1.708, -900], [1.741, -923], [1.808, -934], [1.875, -944], [1.908, -951], [1.941, -967], [1.975, -983], [2.008, -1010], [2.041, -1052]]);
const icon = K([[.99, 36, .4], [1.008, 38, .45], [1.041, 60, .72], [1.075, 74, .88], [1.108, 88, .95], [1.141, 100, 1], [1.2, 108, 1]]);
const logB = K([[.835, -60, 130, -58], [.852, 0, 190, -50], [.875, 10, 268, -42], [.908, 62, 384, -34], [.941, 94, 444, -28], [.975, 112, 474, -23], [1.008, 128, 498, -19], [1.041, 136, 514, -15], [1.075, 147, 527, -12], [1.108, 153, 535, -9.5], [1.141, 154, 538, -7.5], [1.175, 154, 540, -5.5], [1.208, 147, 541, -4], [1.241, 130, 541, -3], [1.275, 99, 542, -2], [1.308, 45, 542, -1], [1.341, -70, 543, 0], [1.375, -260, 543, 0]]);
const TYPE = [[.955, 1], [.99, 2], [1.02, 3], [1.055, 4], [1.085, 6], [1.125, 7], [1.155, 8], [1.19, 9], [1.22, 10], [1.255, 11], [1.29, 12], [1.325, 13], [1.346, 14], [1.36, 15], [1.39, 16], [1.42, 17], [1.455, 18], [1.49, 19], [1.52, 20], [1.555, 21], [1.58, 22], [1.595, 23], [1.625, 24], [1.655, 25], [1.69, 26], [1.72, 27]];
const LINE = 'Build me a fitness website.';
const bar1 = K([[.835, '#a88f74'], [.95, '#b89f80'], [1.04, '#8a7864'], [1.12, '#6a5d50'], [1.2, '#463d38'], [1.4, '#3a3532'], [1.7, '#333132'], [2.3, '#353333']]);
const barGlow = K([[.835, 1080, 1], [.875, 860, 1], [.908, 700, .85], [.95, 560, .5], [1.04, 460, .3], [1.2, 300, 0]]);

function searchBar(g, L, R, T, B, r, t) {
  const h = B - T; rrect(g, L, T, R - L, h, r); g.fillStyle = rgb(bar1(t)); g.fill(); g.save(); g.clip();
  const q = g.createLinearGradient(Math.max(L, 0), 0, 1500, 0); q.addColorStop(0, 'rgba(51,49,49,0)'); q.addColorStop(1, 'rgba(51,49,49,1)'); g.fillStyle = q; g.fillRect(L, T, R - L, h);
  const [gx, ga] = barGlow(t); blob(g, gx, T + h * .3, 680, hex('#f8d9a6'), ga);
  const m = ss(.9, 1.02, t) * (1 - ss(1.9, 2.05, t)); blob(g, mix(1250, 1760, ss(1, 1.7, t)), B + 130, 720, hex('#6a2f42'), .62 * m * mix(1, .5, ss(1.2, 1.7, t)));
  g.restore(); const e0 = Math.max(L + r, 0), ew = R - r - e0; g.globalAlpha = .5; g.fillStyle = '#7f8fd6'; g.fillRect(e0, T - .6, ew, 1.4); g.fillStyle = '#d98a6a'; g.fillRect(e0, B - .8, ew, 1.4); g.globalAlpha = 1;
}
function act2(g, t) {
  backdrop(g); const [cx, cy, ca] = cream(t); blob(g, cx, cy, 760, hex('#fffcf5'), ca);
  const T = barT(t), B = barB(t), h = B - T, s = h / 292, L = t < 1.37 ? barL(t) : txL(t) - 200 * s, mid = (T + B) / 2;
  const [lx, ly, lr] = logB(t); logo(g, lx, ly, 338 / 604 * (t < 1.1 ? mix(.93, 1, ss(.85, 1.1, t)) : 1), lr, 1, .28 * (1 - ss(1.05, 1.3, t)) + .04, 0);
  searchBar(g, L, W + 200, T, B, 58 * s, t);
  const f = 141 * s, x = txL(t); g.font = `400 ${f}px ${DISP}`; g.letterSpacing = `${-f * .0455}px`; g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  if (t > .99) { const [ix, is] = icon(t); g.save(); g.translate(L + ix * s, mid); g.scale(is * s, is * s); g.strokeStyle = '#c9c4c2'; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.arc(-7, -7, 31, 0, TAU); g.moveTo(16, 16); g.lineTo(42, 42); g.stroke(); g.restore(); }
  let n = 0; for (const [a, c] of TYPE) if (t >= a) n = c; const str = LINE.slice(0, n); g.fillStyle = '#fff'; g.fillText(str, x, mid + f * .355);
  if (t > .935 && (t < 1.73 || t > 1.83)) { const w = g.measureText(str).width; g.fillStyle = '#e9e5e4'; g.fillRect(x + w + 13 * s, mid - f * .45, 5.6 * s, f * .92); }
}

// ---------------- act 3: send button, hand, press ----------------
const btnX = K([[2.052, 1392], [2.068, 1296], [2.085, 1226], [2.108, 1179], [2.12, 1153], [2.168, 1097], [2.235, 1054.5], [2.3, 1028], [2.4, 1003.5], [2.5, 989.5], [2.55, 985.5], [2.6, 983.5], [2.7, 980], [2.9, 978]]);
const btnR = K([[2.5, 175.5], [2.518, 175.5], [2.535, 173], [2.552, 136], [2.568, 122], [2.585, 128], [2.602, 141], [2.618, 167], [2.635, 209], [2.652, 272], [2.675, 360], [2.708, 564], [2.741, 732], [2.775, 885], [2.808, 965], [2.841, 1015], [2.875, 1065], [2.908, 1100], [2.93, 1130]]);
const btnC = K([[2.62, '#e8000f'], [2.652, '#ea1a2c'], [2.675, '#ee3244'], [2.708, '#f45867'], [2.741, '#f4747d'], [2.775, '#f68a90'], [2.808, '#f89a9f'], [2.841, '#f9a4aa'], [2.875, '#f9aeb3'], [2.908, '#f9b7b8']]);
const arrA = K([[2.535, -6], [2.552, -12], [2.568, -15], [2.585, -22], [2.602, -34], [2.618, -44], [2.641, -52], [2.675, -60], [2.708, -68], [2.741, -73], [2.758, -76], [2.808, -81], [2.841, -84], [2.95, -90]]);
const arrS = K([[2.535, .98], [2.552, .77], [2.568, .69], [2.602, .64], [2.641, .67], [2.675, .75], [2.708, .84], [2.741, .9], [2.808, .96], [2.9, 1]]);
const arrO = K([[2.72, 1], [2.758, .9], [2.808, .65], [2.841, .42], [2.875, .3], [2.908, .16], [2.941, .07], [2.975, .02], [3.0, 0]]);
const handP = K([[2.125, 1860, 1130], [2.141, 1690, 985], [2.175, 1485, 862], [2.208, 1350, 762], [2.241, 1262, 706], [2.275, 1203, 664], [2.308, 1160, 632], [2.341, 1124, 604], [2.375, 1100, 583], [2.408, 1083, 570], [2.441, 1069, 560], [2.475, 1060, 553], [2.508, 1053, 548], [2.541, 1038, 543], [2.575, 1012, 540], [2.608, 1013, 540], [2.641, 1014, 540], [2.675, 1016, 541], [2.708, 1021, 552], [2.741, 1044, 578], [2.758, 1026, 630], [2.775, 1002, 702], [2.808, 930, 870], [2.841, 888, 972], [2.875, 864, 1036], [2.908, 852, 1092], [2.95, 845, 1180]]);
const handS = K([[2.125, .98], [2.52, .96], [2.541, .85], [2.558, .62], [2.575, .58], [2.608, .62], [2.641, .7], [2.675, .82], [2.708, .92], [2.775, .92], [2.9, .92]]);
const handR = K([[2.708, 0], [2.725, -14], [2.741, -44], [2.758, -66], [2.775, -84], [2.808, -106], [2.841, -116], [2.9, -122]]);

const HAND = new Path2D('M3,4 C7,-5 19,-6 26,1 L58,36 C52,26 47,20 52,10 C58,0 72,2 79,14 L88,30 C84,16 84,4 95,0 C106,-4 116,4 121,16 L126,28 C124,14 126,2 136,-3 C148,-8 160,2 166,18 C174,40 176,62 177,82 C179,96 186,104 189,113 C187,122 176,126 168,124 C160,121 156,117 150,114 C147,126 142,138 130,146 C122,151 114,148 104,140 C92,130 82,122 66,116 C48,110 30,106 22,98 C14,88 18,76 32,76 C42,76 50,82 62,80 L7,22 C1,16 0,10 3,4 Z');
function hand(g, x, y, s, r) {
  g.save(); g.translate(x + 85 * s, y + 65 * s); g.rotate(r * Math.PI / 180); g.scale(s, s); g.translate(-85, -65); g.lineJoin = g.lineCap = 'round';
  g.save(); g.shadowColor = 'rgba(80,20,40,.35)'; g.shadowBlur = 10; g.shadowOffsetX = 3; g.shadowOffsetY = 5; g.strokeStyle = '#3a3738'; g.lineWidth = 19; g.stroke(HAND); g.restore();
  g.fillStyle = '#fcfafd'; g.fill(HAND); g.lineWidth = 10; g.strokeStyle = '#3a3738'; g.beginPath(); for (const [a, b, c, d] of [[92, 73, 115, 111], [113, 61, 138, 101], [133, 50, 156, 88]]) { g.moveTo(a, b); g.lineTo(c, d); } g.stroke(); g.restore();
}
function arrow(g, x, y, s, a, o) { if (o <= 0) return; g.save(); g.translate(x, y); g.rotate(a * Math.PI / 180); g.scale(s, s); g.globalAlpha = o; g.strokeStyle = '#fff'; g.lineWidth = 18; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(-76, 0); g.lineTo(73, 0); g.moveTo(12, -61); g.lineTo(74, 0); g.lineTo(12, 61); g.stroke(); g.restore(); }
function act3(g, t) {
  backdrop(g); const x = btnX(t), r = btnR(t); searchBar(g, -400, x - 246, 366, 710, 86, Math.max(t, 2.05));
  g.save(); g.fillStyle = rgb(btnC(t)); g.beginPath();
  if (t > 2.545 && t < 2.72) { g.filter = `blur(${mix(2, 4.5, ss(2.6, 2.68, t))}px)`; g.rect(x - r, 540 - r, r * 2, r * 2); g.clip(); g.beginPath(); g.arc(x, 540, r * 1.022, 0, TAU); } else { if (t > 2.72) g.filter = 'blur(4px)'; g.arc(x, 540, r, 0, TAU); }
  g.fill(); g.restore();
  arrow(g, x + 2, 540, t < 2.53 ? 1 : arrS(t), t < 2.53 ? 0 : arrA(t), arrO(t));
  if (t > 2.12 && t < 2.95) { const [hx, hy] = handP(t); hand(g, hx, hy, handS(t), handR(t)); }
}

// ---------------- act 4: the 3D phone ----------------
const POSE = [[3.0247, -6.45, 209.32, 4.8, -1, -72, 5.72], [3.0913, -6.45, 209.32, 4.6, -1.0, -65.545, 5.76], [3.1413, -6.45, 209.3, 4.2, -2.0, -57.19, 5.769], [3.1913, -6.45, 209.28, 3.7, -1.27, -47.246, 5.775], [3.258, -4.87, 208.2, 3.0, -.614, -37.862, 5.801], [3.3247, -3.27, 207.11, 2.23, -.308, -31.029, 5.829], [3.3913, -1.91, 206.19, 1.4, -.099, -25.802, 5.856], [3.4913, -.37, 205.14, .75, -.057, -19.763, 5.896], [3.5913, .57, 204.51, .2, -.25, -15.793, 5.935], [3.658, .89, 204.3, -.05, -.355, -12.445, 5.916], [3.7247, .94, 204.26, -.12, -.524, -10.033, 5.94], [3.7913, .93, 203.9, -.17, -.784, -7.74, 5.992], [3.858, .06, 208.61, -.15, -1.119, -5.796, 6.056], [3.8913, -.71, 212.48, -.15, -1.245, -4.916, 6.099], [3.9247, -1.65, 217.18, -.14, -1.357, -3.869, 6.162], [3.958, -3.05, 224.24, -.14, -1.683, -2.935, 6.246], [3.9913, -5.11, 234.54, -.14, -2.026, -1.691, 6.365], [4.0247, -8.46, 251.32, -.13, -2.287, .746, 6.462], [4.0413, -10.17, 259.89, -.13, -2.718, 1.067, 6.611], [4.058, -12.6, 271.5, -.13, -.951, 1.6, 6.696], [4.0747, -14.58, 281.98, -.12, -.872, 2.071, 6.783], [4.0913, -15.81, 287.62, -.07, -.812, 2.969, 6.956], [4.1247, -17.61, 297.35, -.16, -.212, 3.568, 7.054], [4.158, -19.15, 305.12, -.26, -.092, 4.117, 7.137], [4.1913, -20.43, 311.4, -.3, .028, 4.516, 7.208], [4.258, -22.42, 320.94, -.39, .121, 4.848, 7.316], [4.3247, -23.92, 328.05, -.48, .245, 5.144, 7.395], [4.3913, -25.03, 333.47, -.44, .24, 5.269, 7.46], [4.4913, -26.33, 340.71, -.14, -.156, 4.992, 7.561], [4.5913, -26.75, 344.1, .14, -.404, 4.472, 7.622], [4.65, -26.9, 345.4, .2, -.5, 4.2, 7.64]];
const pose = K(POSE, true);
const roseA = K([[2.93, '#f8b6b8'], [3.05, '#f9b9b6'], [3.1, '#f9bbb5'], [3.26, '#f6bab6'], [3.5, '#fbc1c0'], [3.65, '#fbc7c5'], [3.8, '#fccac7'], [4.5, '#fbceca']]);
const roseB = K([[2.93, '#f7b4b6'], [3.05, '#f5b1ae'], [3.1, '#f5afab'], [3.26, '#f2a9a9'], [3.5, '#f9bcbd'], [3.65, '#fbc4c4'], [3.8, '#fbc6c4'], [4.5, '#fbc8c7']]);
const snowA = K([[2.94, 0], [3.0, .35], [3.08, 1], [3.36, .9], [3.45, .35], [3.62, .08], [3.75, 0]]);
const R1 = rng(71), FL = Array.from({ length: 150 }, () => { const z = R1(); return { x: R1() * 2600 - 500, y: R1() * 1800 - 500, z, r: 1.6 + z * z * 5, a: .25 + R1() * .55, sp: R1() }; });
const BIG = [[1083, 84, 34, .42, 1], [1206, 396, 21, .5, .36], [175, 210, 17, .36, .3], [12, 830, 30, .42, .5], [560, 960, 20, .3, .5], [1500, 640, 16, .3, .4]];
const travel = t => 480 * (1 - Math.exp(-(t - 3.1) * 5.2)) / 1;
const R2 = rng(9), DASH = Array.from({ length: 46 }, () => ({ x: R2() * 2300 - 200, y: (R2() - .5) * 2, w: 60 + R2() ** 2 * 330, h: 4 + R2() * 6, v: 500 + R2() * 1900, p: R2() * .3, b: R2() }));
const RND = Array.from({ length: 24 }, () => ({ x: R2() * 1920, y: R2() * 1000, w: 14 + R2() * 26, h: 6 + R2() * 6, a: 3.05 + R2() * .3, d: .03 + R2() * .07 }));
const lineY = K([[3.05, 535], [3.1, 565], [3.16, 680], [3.21, 785], [3.26, 860], [3.31, 912], [3.341, 945], [3.375, 1022], [3.44, 1100]]);
const lineA = K([[3.05, 0], [3.075, .8], [3.11, 1], [3.21, 1], [3.26, 1], [3.31, 1], [3.36, .75], [3.42, 0]]);
const SQ = [[4, 4.0167, '#33292b', [[1199, 40], [1298, 230], [1230, 387]]], [4.0167, 4.0333, '#33292b', [[1000, 40], [1064, 112], [1108, 242]]], [4.0333, 4.05, '', [[816, 342, '#ffef6e'], [667, 468, '#c9203f'], [802, 594, '#efb42e']]], [4.05, 4.0667, '', [[1050, 342, '#ffef6e'], [1248, 486, '#c9203f'], [1041, 607, '#efb42e']]]];

function streaks(g, t, front) {
  const a = lineA(t); if (a <= 0) return; const Y = lineY(t);
  g.save(); if (front) { g.beginPath(); g.rect(960, 0, 960, H); g.clip(); } for (const d of DASH) { if (front && d.b > .35) continue; const span = 2300, x = ((d.x + d.v * (t - 3.05) + 4000) % span) - 200, w = d.w * mix(.6, 2.3, ss(3.1, 3.26, t)), wide = ss(3.2, 3.26, t) * (1 - ss(3.27, 3.31, t));
    if (x + w < 1000 && wide < .5) continue; const y = Y + d.y * mix(14, 46, wide), al = a * mix(.35, 1, d.b) * (front ? .5 : 1);
    const q = g.createLinearGradient(x, 0, x + w, 0); q.addColorStop(0, 'rgba(255,214,140,0)'); q.addColorStop(.18, `rgba(255,226,166,${al * .85})`); q.addColorStop(.7, `rgba(255,238,196,${al * .95})`); q.addColorStop(1, 'rgba(255,214,140,0)'); g.fillStyle = q; g.fillRect(x, Math.round(y / 4) * 4, w, d.h); }
  for (const d of RND) if (!front && t > d.a && t < d.a + d.d) { g.fillStyle = 'rgba(255,240,212,.8)'; g.fillRect(d.x + (t - d.a) * 900, d.y, d.w, d.h); }
  g.restore();
}
function act4(g, t, phone) {
  const A = roseA(t), B = roseB(t), q = g.createLinearGradient(0, 0, W, H * .8); q.addColorStop(0, rgb(A)); q.addColorStop(1, rgb(B)); g.fillStyle = q; g.fillRect(0, 0, W, H);
  blob(g, 180, 480, 900, hex('#fdd0c0'), .4 * lineA(t)); blob(g, 1300, 620, 800, hex('#ffd0d2'), .28 * snowA(t));
  if (t < 3.0) arrow(g, 980, 540, 1, -88, arrO(t));
  const sa = snowA(t);
  if (sa > 0) { const d = travel(t); g.fillStyle = '#ffeae6';
    for (const f of FL) { const k = .25 + f.z * .8, x = f.x + d * k, y = f.y + d * k * .75 + (t - 3) * 130 * f.sp; if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue; g.globalAlpha = sa * f.a * .85; g.save(); g.translate(x, y); g.rotate(1.1); g.beginPath(); g.ellipse(0, 0, f.r * 1.7, f.r * .8, 0, 0, TAU); g.fill(); g.restore(); }
    for (const [x, y, r, a, k] of BIG) { g.save(); g.translate(x + d * k * 1.35, y + d * k); g.rotate(1.05); g.scale(1.8, .8); g.globalAlpha = 1; blob(g, 0, 0, r * 1.25, hex('#fff1ef'), a * sa * 1.25); g.restore(); } g.globalAlpha = 1; }
  streaks(g, t, false);
  const o = K_ph(t); if (o > 0) { const P = pose(t); P[3] -= 1.1 * (1 - ss(3.85, 4.02, t)); const c = phone.draw(P); g.globalAlpha = o; const b = ss(4.622, 4.65, t) * 16; if (b > .3) g.filter = `blur(${b}px)`; g.drawImage(c, 0, 0); g.filter = 'none'; g.globalAlpha = 1; }
  streaks(g, t, true);
  if (sa > .1) { g.fillStyle = '#ffd9d2'; for (const f of FL.slice(0, 26)) { const d = travel(t) * 1.1; g.globalAlpha = sa * .3 * f.a; g.beginPath(); g.arc((f.x + d + 300) % 1900, f.y + d * .8, 2.4, 0, TAU); g.fill(); } g.globalAlpha = 1; }
  for (const [a, b, c, L] of SQ) if (t >= a && t < b) for (const [x, y, k] of L) { g.fillStyle = k || c; g.fillRect(x - 25, y - 25, 50, 50); }
}
const K_ph = K([[3.025, 0], [3.041, .06], [3.075, .3], [3.108, .55], [3.141, .8], [3.175, .97], [3.2, 1]]);

// ---------------- act 5: "Your app is ready!" ----------------
const topY = K([[4.652, -252], [4.668, -50], [4.685, 63], [4.702, 108], [4.718, 142], [4.741, 168], [4.775, 206], [4.8, 230], [4.85, 257], [4.9, 270], [4.95, 284], [5.0, 292], [5.05, 298], [5.1, 301], [5.2, 306], [5.241, 312], [5.275, 324], [5.302, 344]]);
const wake = K([[4.652, '#2f2a2b'], [4.668, '#5c5759'], [4.685, '#8d888a'], [4.702, '#b5b0b2'], [4.741, '#dedadc'], [4.79, '#ffffff']]);
const lit = K([[4.68, 0], [4.702, .06], [4.718, .16], [4.741, .48], [4.775, .85], [4.808, .97], [4.85, 1]]);
const sweep = K([[4.652, .02], [4.668, .07], [4.685, .16], [4.702, .24], [4.718, .28], [4.741, .33], [4.775, .43], [4.808, .5], [4.841, .54], [4.875, .58], [4.908, .61], [4.941, .64], [4.975, .665], [5.008, .7], [5.041, .73], [5.075, .755], [5.11, .77]]);
function stagger(g, s, x, y, font, t, t0, dt, col, al = 'left', rise = 14) {
  g.font = font; g.textAlign = 'left'; g.textBaseline = 'alphabetic'; if (al == 'center') x -= g.measureText(s).width / 2; g.fillStyle = col;
  [...s].forEach((c, i) => { const u = cl((t - t0 - i * dt) / .11), e = out3(u); if (!u) return; const px = x + g.measureText(s.slice(0, i)).width; g.save(); g.globalAlpha *= e; g.translate(px + (1 - e) * 12, y + (1 - e) * rise); g.rotate((1 - e) * .25); g.fillText(c, 0, 0); g.restore(); });
}
function act5(g, t) {
  g.fillStyle = '#6c464f'; g.fillRect(0, 0, W, H); g.save(); g.translate(960, 380); g.scale(1, 1 / 1.3); const q = g.createRadialGradient(0, 0, 0, 0, 0, 1080);
  [[0, '#ffabbc'], [.2, '#f5a1b1'], [.44, '#d18492'], [.63, '#ac6a75'], [.89, '#7d5056'], [1, '#6c464f']].forEach(([o, c]) => q.addColorStop(o, c)); g.fillStyle = q; g.fillRect(-960, -1000, W, 2400); g.restore();
  for (const f of FL.slice(0, 26)) { const x = (f.x + 500) * .74, y = (f.y + 500 + (t - 4.6) * (60 + f.sp * 120)) % 1080; blob(g, x, y, 5 + f.z * 16, hex('#ffd3da'), (.1 + f.a * .1) * .55); }
  const T = topY(t) + 2, k = lit(t), X0 = 466, X1 = 1453, Y = v => T + v, white = wake(t);
  // case, rim, bezel
  g.fillStyle = '#8f7a1c'; for (const [x, y, h] of [[X0 - 9, 383, 133], [X0 - 9, 592, 133], [X1 - 8, 716, 210]]) { const b = g.createLinearGradient(x, 0, x + 17, 0); b.addColorStop(0, '#5b4a12'); b.addColorStop(.45, '#b89a2c'); b.addColorStop(1, '#6d5614'); g.fillStyle = b; rrect(g, x, Y(y), 17, h, 7); g.fill(); }
  const body = (i, c) => { rrect(g, X0 + i, T + i, X1 - X0 - 2 * i, 2300 - 2 * i, 160 - i); g.fillStyle = c; g.fill(); };
  const cr = g.createLinearGradient(X0, 0, X1, 0); cr.addColorStop(0, '#8b0f24'); cr.addColorStop(.012, '#c4142f'); cr.addColorStop(.1, '#b51230'); cr.addColorStop(.5, '#c11234'); cr.addColorStop(.97, '#c81532'); cr.addColorStop(1, '#8d1020');
  body(0, cr); g.save(); g.lineWidth = 3; g.strokeStyle = 'rgba(255,120,130,.75)'; rrect(g, X0 + 3, T + 2.5, X1 - X0 - 6, 2300, 157); const eg = g.createLinearGradient(0, T, 0, T + 130); eg.addColorStop(0, 'rgba(255,90,110,.5)'); eg.addColorStop(1, 'rgba(255,80,90,.25)'); g.strokeStyle = eg; g.stroke(); g.restore();
  body(8, '#9a6a22'); body(12, '#a80f2c'); body(17, '#7a1426'); body(21, '#241f21'); body(37, '#463b3e'); body(39.5, '#2b2527');
  g.save(); rrect(g, X0 + 41, T + 41, X1 - X0 - 82, 2300, 118); g.clip();
  const bgS = g.createLinearGradient(0, T + 40, 0, T + 900); bgS.addColorStop(0, '#2f2729'); bgS.addColorStop(.18, rgb(mixc(hex('#2f292b'), hex('#3c262d'), k))); bgS.addColorStop(.46, rgb(mixc(hex('#2c2628'), hex('#741a34'), k))); bgS.addColorStop(1, rgb(mixc(hex('#2a2426'), hex('#7a1432'), k))); g.fillStyle = bgS; g.fillRect(X0, T, 1000, 2300);
  // status bar and island
  g.fillStyle = '#262123'; rrect(g, 893, Y(33), 134, 8, 4); g.fill(); const W_ = rgb(mixc(white, hex('#ffe6ee'), .5)); g.fillStyle = W_; g.textAlign = 'left'; g.textBaseline = 'alphabetic'; g.font = `700 35px ${UI}`; g.fillText('9:41', 580, Y(134));
  for (let i = 0; i < 4; i++) { rrect(g, 1203 + i * 12, Y(132 - 9 - i * 6), 8, 9 + i * 6, 3); g.fill(); } rrect(g, 1267, Y(107), 57, 27, 8); g.fill(); rrect(g, 1326, Y(115), 4, 11, 2); g.fill();
  g.fillStyle = '#232122'; rrect(g, 832, Y(93), 251, 75, 37.5); g.fill(); blob(g, 1044, Y(130), 17, hex('#2a3a9a'), .8);
  // notification
  const early = (1 - ss(4.735, 4.775, t)) * ss(4.655, 4.7, t); rrect(g, 557, Y(180), 804, 110, 46); g.fillStyle = `rgba(108,22,44,${.8 * early + .1})`; g.fill();
  const on = ss(4.74, 4.82, t); if (on) { g.save(); g.shadowColor = 'rgba(255,20,80,.75)'; g.shadowBlur = 22; g.lineWidth = 2.5; g.strokeStyle = `rgba(176,20,58,${.6 * on})`; g.stroke(); g.restore(); }
  g.save(); g.globalAlpha = ss(4.7, 4.79, t); if (on) { g.shadowColor = 'rgba(255,0,60,.55)'; g.shadowBlur = 16; } pulse(g, 1272, Y(234), 78, rgb(mixc(hex('#8c1830'), hex('#ee1040'), on)), .07); g.restore();
  const nu = out3((t - 4.752) / .1); if (nu > 0) { g.save(); g.globalAlpha = nu ** 1.6; g.shadowColor = 'rgba(255,190,215,.6)'; g.shadowBlur = 18; g.fillStyle = '#ffe9f1'; g.font = `700 49px ${UI}`; g.fillText('Your app is ready!', 673, Y(254 + (1 - nu) * 78)); g.restore(); }
  const cu = out3((t - 4.812) / .1); if (cu > 0) { g.save(); g.globalAlpha = cu; if (cu < .9) g.filter = `blur(${(1 - cu) * 7}px)`; g.translate(620, Y(233 + (1 - cu) * 74)); g.scale(mix(.6, 1, cu), mix(.6, 1, cu)); g.fillStyle = '#f62450'; g.shadowColor = 'rgba(255,40,90,.7)'; g.shadowBlur = 20; g.beginPath(); g.arc(0, 0, 31, 0, TAU); g.fill(); g.shadowBlur = 0; g.strokeStyle = '#fff'; g.lineWidth = 6.5; g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(-15, 1); g.lineTo(-4, 11); g.lineTo(15, -11); g.stroke(); g.restore(); }
  // Today
  g.font = `700 100px ${UI}`; const tg = g.createLinearGradient(0, Y(345), 0, Y(430)), p2 = ss(4.95, 5.1, t); tg.addColorStop(0, rgb(mixc(white, hex('#ffd5e3'), p2 * .9))); tg.addColorStop(1, rgb(mixc(white, hex('#f8a3c0'), p2))); g.fillStyle = tg; g.fillText('Today', 554, Y(420));
  // calories card
  const card = mixc(hex('#2f272a'), hex('#e4005e'), k); { const hg = g.createLinearGradient(0, Y(350), 0, Y(490)); for (let i = 0; i <= 10; i++) hg.addColorStop(i / 10, `rgba(255,8,92,${.5 * k * (i / 10) ** 2.6})`); g.fillStyle = hg; g.fillRect(500, Y(350), 920, 1400); }
  rrect(g, 558, Y(465), 801, 440, 50); g.fillStyle = rgb(card); g.fill();
  g.save(); rrect(g, 558, Y(465), 801, 440, 50); g.clip(); blob(g, 760, Y(740), 420, hex('#ff5a90'), .42 * k); g.restore();
  g.shadowColor = `rgba(255,190,215,${.75 * k})`; g.shadowBlur = 24 * k;
  stagger(g, 'Calories', 607, Y(562), `700 45px ${UI}`, t, 4.668, .044, rgb(white)); g.fillStyle = rgb(white); g.textAlign = 'left'; g.font = `700 108px ${UI}`; g.fillText('1,540', 603, Y(707));
  stagger(g, 'of 2,000 kcal', 609, Y(763), `400 36.5px ${UI}`, t, 4.655, .036, rgb(mixc(white, hex('#ffc4d8'), .55 * k)), 'left', 20); stagger(g, 'View summary', 609, Y(886), `700 38px ${UI}`, t, 4.665, .036, rgb(white));
  g.strokeStyle = '#efeaec'; g.lineWidth = 6; g.lineJoin = g.lineCap = 'round'; g.beginPath(); g.moveTo(1283, Y(861)); g.lineTo(1294, Y(873)); g.lineTo(1283, Y(885)); g.stroke();
  g.lineWidth = 27; g.lineCap = 'butt'; g.strokeStyle = rgb(mixc(hex('#7a1430'), hex('#a3003f'), k), ss(4.65, 4.69, t)); g.save(); g.shadowBlur = 0; g.beginPath(); g.arc(1176, Y(685), 118, 0, TAU); g.stroke(); g.restore(); g.lineCap = 'round'; g.strokeStyle = rgb(white); g.beginPath(); g.arc(1176, Y(685), 118, -Math.PI / 2 + .05, -Math.PI / 2 + TAU * sweep(t)); g.stroke();
  stagger(g, '77%', 1176, Y(698), `700 42px ${UI}`, t, 4.7, .14, rgb(white), 'center', 22); g.shadowBlur = 0; g.shadowColor = 'transparent';
  // next row, only seen while the phone settles
  for (const [x, a, b, sfx] of [[556, 'Steps', '8,240', 0], [966, 'Water', '1.9 L', 1]]) { g.fillStyle = '#3a3235'; rrect(g, x, Y(972), 394, 420, 44); g.fill(); g.font = `700 42px ${UI}`; g.fillStyle = '#e9e4e5'; g.fillText(a, x + 44, Y(1048)); g.fillStyle = '#ff1648'; g.font = `700 82px ${UI}`; g.fillText(b, x + 40, Y(1160)); for (let i = 0; i < 9; i++) { rrect(g, x + 40 + i * 36, Y(1200), 27, sfx && i > 6 ? 0 : 68, 6); g.fill(); } if (sfx) { g.beginPath(); g.arc(x + 312, Y(1036), 40, 0, TAU); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 7; g.beginPath(); g.moveTo(x + 296, Y(1036)); g.lineTo(x + 328, Y(1036)); g.moveTo(x + 312, Y(1020)); g.lineTo(x + 312, Y(1052)); g.stroke(); } }
  g.restore();
  const bl = 9 * (1 - ss(4.655, 4.705, t)) + 8 * ss(5.28, 5.312, t); if (bl > .4) { g.filter = `blur(${bl}px)`; g.drawImage(g.canvas, 0, 0); g.filter = 'none'; }
}

// ---------------- act 6: logo, "From idea" / "to app" ----------------
const BLUE = '#1c9bfb', GREEN = '#66d115', YEL = '#f3c61b', ORG = '#ef6b12';
const petal = (() => { const p = new Path2D(), a = 137.4, h = 60; const drop = (r, ccw) => { p.moveTo(r, r); p.lineTo(0, r); p.arc(0, 0, r, Math.PI / 2, Math.PI * 2, false); p.lineTo(r, r); p.closePath(); }; drop(a); drop(h); return p; })(); // sharp corner towards +x,+y
// i: 0 blue TL, 1 green TR, 2 orange BR, 3 yellow BL. Corner of each faces the centre.
function drawPetal(g, i, cx, cy, extra, col, glow, ga) { g.save(); g.translate(cx, cy); g.rotate(i * Math.PI / 2 + extra); if (ga > 0) { g.shadowColor = rgb(glow, ga); g.shadowBlur = 90; } g.fillStyle = rgb(col); g.fill(petal, 'evenodd'); g.restore(); }
function logo(g, x, y, s, rot, a, tint, glow) {
  g.save(); g.translate(x, y); g.rotate(rot * Math.PI / 180); g.scale(s, s); g.globalAlpha *= a;
  [BLUE, GREEN, ORG, YEL].forEach((c, i) => { const [sx, sy] = [[-1, -1], [1, -1], [1, 1], [-1, 1]][i], h = hex(c); drawPetal(g, i, sx * 137, sy * 137, 0, mixc(h, hex('#ffe9c8'), tint), h, glow); }); g.restore();
}
const pB = K([[5.341, 466, 257, -45], [5.375, 570, 294, -33], [5.408, 640, 316, -23], [5.441, 686, 336, -15], [5.475, 728, 350, -10], [5.508, 758, 360, -7], [5.541, 776, 367, -5], [5.575, 789, 372, -3.4], [5.608, 797, 376, -2.2], [5.641, 804, 379, -1.4], [5.708, 814, 383, -.5], [5.8, 822, 386, 0]]);
const pG = K([[5.341, 1387, 244, -45], [5.375, 1290, 288, -33], [5.408, 1240, 316, -23], [5.441, 1196, 336, -15], [5.475, 1168, 350, -10], [5.508, 1144, 360, -7], [5.541, 1132, 367, -5], [5.575, 1122, 372, -3.4], [5.608, 1115, 376, -2.2], [5.641, 1109, 379, -1.4], [5.708, 1102, 383, -.5], [5.8, 1096, 386, 0]]);
const pO = K([[5.341, 1324, 743, -45], [5.375, 1240, 715, -33], [5.408, 1198, 698, -23], [5.441, 1174, 687, -15], [5.475, 1152, 679, -10], [5.508, 1138, 673, -7], [5.541, 1128, 669, -5], [5.575, 1119, 667, -3.4], [5.608, 1112, 665, -2.2], [5.641, 1107, 663, -1.4], [5.708, 1101, 661, -.5], [5.8, 1096, 660, 0]]);
const pY = K([[5.341, 624, 806, 45], [5.375, 678, 762, 33], [5.408, 722, 732, 23], [5.441, 752, 708, 15], [5.475, 772, 692, 10], [5.508, 786, 684, 7], [5.541, 796, 678, 5], [5.575, 803, 673, 3.4], [5.608, 808, 669, 2.2], [5.641, 812, 667, 1.4], [5.708, 818, 663, .5], [5.8, 822, 660, 0]]);
const gB = K([[5.325, '#f58a99'], [5.375, '#f489ad'], [5.408, '#b98be0'], [5.441, '#66a1f1'], [5.475, '#34a2f8'], [5.55, BLUE]]), gG = K([[5.325, '#a0a5ad'], [5.375, '#a3b797'], [5.408, '#8cd042'], [5.441, '#76d61e'], [5.55, GREEN]]), gO = K([[5.325, '#f8a6b3'], [5.375, '#f7a2a6'], [5.408, '#f69c78'], [5.441, '#f58d3c'], [5.5, '#f0821f'], [5.65, '#ee7414'], [5.9, ORG]]), gY = K([[5.325, '#ccd1da'], [5.375, '#d8d0c3'], [5.408, '#e7d46a'], [5.441, '#ead42c'], [5.5, '#edcc22'], [5.8, YEL]]);
const lC = K([[5.86, 959, 523], [5.95, 959, 523], [6.0, 953, 523], [6.05, 940, 524], [6.1, 910, 525], [6.125, 888, 525], [6.14, 790, 526], [6.155, 662, 526], [6.17, 603, 526], [6.2, 555, 528], [6.241, 533, 534], [6.275, 520, 536], [6.35, 502, 536], [6.45, 499, 535], [6.9, 500, 535], [6.95, 503, 534], [7.0, 512, 533], [7.02, 530, 530], [7.05, 546, 531], [7.1, 556, 536], [7.15, 561, 537], [7.33, 566, 540]]);
const lS = K([[5.86, 1], [5.95, 1], [6.0, .975], [6.05, .957], [6.1, .925], [6.125, .9], [6.14, .82], [6.155, .74], [6.17, .655], [6.2, .53], [6.241, .475], [6.275, .45], [6.35, .425], [6.45, .418], [6.95, .418], [7.0, .435], [7.05, .47], [7.1, .483], [7.2, .49], [7.33, .495]]);
const lR = K([[5.86, 0], [5.908, -2], [5.941, -5], [5.975, -8], [6.008, -12], [6.041, -16], [6.075, -20], [6.108, -26], [6.125, -30], [6.14, -36], [6.155, -41], [6.175, -46], [6.208, -52], [6.25, -57], [6.31, -60], [6.375, -60], [6.5, -55], [6.6, -51.5], [6.75, -48.5], [6.875, -45], [6.941, -37], [6.975, -27], [7.008, -11], [7.02, 14], [7.035, 44], [7.052, 52], [7.085, 63], [7.12, 70], [7.2, 77], [7.33, 82]]);
const fy = K([[6.155, 690], [6.175, 672], [6.208, 636], [6.241, 606], [6.275, 583], [6.308, 574], [6.341, 568], [6.375, 566], [6.45, 576], [6.5, 585], [6.6, 602], [6.7, 602], [6.8, 600], [6.9, 595], [6.941, 595], [6.975, 598], [7.008, 607], [7.025, 622]]);
const fx = K([[6.155, 800], [6.175, 744], [6.208, 702], [6.241, 680], [6.275, 667], [6.308, 657], [6.375, 650], [6.45, 648], [6.941, 649], [6.975, 655], [7.008, 668], [7.025, 684]]);
const fs = K([[6.155, 1], [6.2, 1], [6.9, 1], [6.941, 1.015], [7.008, 1.07], [7.025, 1.11]]);
const ay = K([[7.035, 700], [7.052, 672], [7.085, 612], [7.12, 588], [7.141, 570], [7.175, 556], [7.2, 548], [7.24, 541], [7.275, 540], [7.341, 552], [7.408, 564], [7.45, 572]]), ax = K([[7.035, 702], [7.085, 712], [7.12, 717], [7.2, 724], [7.3, 728], [7.45, 733]]);
const dim = K([[7.16, 1, 1], [7.2, .886, .05], [7.24, .78, .1], [7.3, .645, .2], [7.341, .535, .3], [7.4, .4, .5], [7.45, .283, .7], [7.5, .157, .9], [7.541, .09, 1], [7.55, .035, 1], [7.567, 0, 1]].map(([t, v]) => [t, v]));

const tmp = document.createElement('canvas'); tmp.width = 1000; tmp.height = 260; const tg = tmp.getContext('2d');
function irid(g, s, x, base, size, base0, paint, a, blur = 0, ls = -.058) { // text filled with a drifting foil
  tg.globalCompositeOperation = 'source-over'; tg.clearRect(0, 0, 1000, 260); tg.font = `600 ${size}px ${DISP}`; tg.letterSpacing = `${size * ls}px`; tg.fillStyle = base0; tg.textBaseline = 'alphabetic'; tg.fillText(s, 20, 170); tg.globalCompositeOperation = 'source-atop'; paint(tg, tg.measureText(s).width); g.save(); g.globalAlpha = a; if (blur) g.filter = `blur(${blur}px)`; g.drawImage(tmp, x - 20 - size * .075, base - 170); g.restore();
}
const FOIL = K([[6.15, .95, 0, 0], [6.241, .75, 0, 0], [6.308, .55, .25, 0], [6.35, .1, .7, .1], [6.375, .0, 1, .15], [6.42, .05, .55, .3], [6.5, .1, .1, .8], [6.6, .1, 0, .9], [6.7, .4, .1, .35], [6.8, .6, 0, .3], [6.875, .75, 0, .1], [6.94, .15, 0, 0], [7.0, 0, 0, 0]]);
function foil(g, w, t) { const [beige, teal, rain] = FOIL(t), sw = (t - 6.2) * 520; const b = (x, y, r, c, a) => blob(g, x, y, r, hex(c), a);
  b(150 + sw * .12, 130, 210, '#c7ab88', beige); b(330 - sw * .1, 110, 150, '#dcc9a6', beige * .8); b(510, 140, 120, '#9a8a74', beige * .5);
  if (teal > .01) { b(150, 150, 170, '#5fa79a', teal * .8); b(330, 100, 150, '#2f8f86', teal); b(470, 150, 130, '#3da38d', teal * .9); for (let i = 0; i < 14; i++) b(90 + i * 34 + Math.sin(i * 7 + t * 20) * 16, 95 + (i * 37 % 70), 24, i % 3 ? '#c3e6d2' : '#e6c08a', teal * .55); }
  if (rain > .01) { const C = ['#3f7be0', '#a03ec0', '#2fae6a', '#d5463c', '#5b46d8', '#d8b23a']; for (let i = 0; i < 18; i++) b(110 + (i * 53 + sw * .5) % 420, 90 + (i * 41 % 78), 20, C[i % 6], rain * .55); } }
function act6(g, t) {
  backdrop(g);
  if (t < 5.86) { const P = [[0, pB, gB], [1, pG, gG], [2, pO, gO], [3, pY, gY]], bl = 6 * (1 - ss(5.32, 5.42, t)), ga = mix(.8, .32, ss(5.4, 5.86, t));
    for (const [i, p, c] of P) { const [x, y, r] = p(t), k = c(t); if (t < 5.45 && i != 0 && i != 2) { blob(g, x, y, 270, k, .3 * ga); } else blob(g, x, y, mix(420, 300, ss(5.35, 5.6, t)), k, .55 * ga); }
    g.save(); if (bl > .4) g.filter = `blur(${bl}px)`; for (const [i, p, c] of P) { const [x, y, r] = p(t); drawPetal(g, i, x, y, r * Math.PI / 180, c(t), c(t), 0); } g.restore();
  } else { const [x, y] = lC(t), s = lS(t), a = 1 - ss(7.17, 7.335, t), k = mix(.22, .12, ss(5.9, 6.3, t)) + .14 * ss(7.02, 7.06, t) * (1 - ss(7.1, 7.2, t));
    [[-1, -1, BLUE], [1, -1, GREEN], [1, 1, ORG], [-1, 1, YEL]].forEach(([a1, b1, c]) => { const r = lR(t) * Math.PI / 180, u = 150 * s, X = a1 * u, Y = b1 * u; blob(g, x + X * Math.cos(r) - Y * Math.sin(r), y + X * Math.sin(r) + Y * Math.cos(r), 330 * s + 40, mixc(hex(c), hex('#ffd2a0'), .45), k * a * .7); }); logo(g, x, y, s, lR(t), a, 0, 0); }
  if (t >= 6.15 && t < 7.0333) { const S = 154.5 * fs(t); irid(g, 'From idea', fx(t) + 13, fy(t) + 5, S, '#26242b', (q, w) => foil(q, w, t), K_f(t), t > 7.0167 ? 2.4 : t < 6.17 ? 3 : 0); }
  if (t >= 7.0333) { const o = K_a(t), w1 = 1 - ss(7.13, 7.24, t); g.globalAlpha = 1; if (o > 0) irid(g, 'to app', ax(t) + 15, ay(t) + 3, 173, '#1d191b', (q, w) => { const L = q.createLinearGradient(20, 0, w + 20, 0); const e = ss(7.05, 7.12, t); [[0, '#f5b070', '#cf9a12'], [.4, '#eedf90', '#b3a01e'], [.7, '#d9e6a8', '#7aa83c'], [1, '#b8ecc0', '#22b093']].forEach(([p, a, b]) => L.addColorStop(p, rgb(mixc(hex(a), hex(b), e)))); q.globalAlpha = w1; q.fillStyle = L; q.fillRect(0, 0, 1000, 260); q.globalAlpha = 1; }, o, 1.6 * (1 - ss(7.08, 7.13, t)), -.045); }
  const CF = [[7.0333, 7.05, [[1206, 516, '#8bc53a'], [696, 750, '#d8bf1c']]], [7.05, 7.0833, [[708, 366, '#e3b32a'], [672, 732, '#ef6b12'], [1188, 438, '#2a9bf0'], [1224, 726, '#86d64a']]]]; for (const [a, b, L] of CF) if (t >= a && t < b) for (const [x, y, c] of L) { g.fillStyle = c; g.fillRect(x - 12, y - 10, 24, 20); }
  const d = dim(t); if (d < 1) { g.globalCompositeOperation = 'multiply'; const v = 255 * d, q = 1 - d; g.fillStyle = rgb([v, v + 14 * q * d * 1.6, v + 8 * q * d * 1.6]); g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'source-over'; }
}
const K_f = K([[6.15, .1], [6.158, .2], [6.175, .42], [6.208, .8], [6.241, .97], [6.27, 1]]), K_a = K([[7.035, .4], [7.052, .55], [7.085, .85], [7.12, 1], [7.33, 1], [7.36, .8], [7.4, .42], [7.44, .12], [7.47, 0]]);

// ---------------- compositor ----------------
const FAST = [[0, .32], [.8333, .97], [1.27, 1.5], [2.05, 2.36], [2.52, 2.92], [3.0, 3.45], [3.94, 4.2], [4.65, 4.8], [5.27, 5.46], [6.1, 6.26], [6.96, 7.12]];
export class Film {
  constructor(canvas) { this.canvas = canvas; canvas.width = W; canvas.height = H; this.g = canvas.getContext('2d', { alpha: false }); this.sub = document.createElement('canvas'); this.sub.width = W; this.sub.height = H; this.sg = this.sub.getContext('2d', { alpha: false }); }
  async ready() { const f = new FontFace('InterFilm', 'url(./fonts/InterVariable.woff2)', { weight: '100 900' }); await f.load(); document.fonts.add(f); await document.fonts.ready; this.phone = new Phone(W, H); this.phone.draw(pose(3.7)); return this; }
  one(g, t) { g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.filter = 'none'; g.globalCompositeOperation = 'source-over'; g.shadowBlur = 0; g.shadowColor = 'transparent'; g.letterSpacing = '0px';
    if (t < CUT[1]) act1(g, t); else if (t < CUT[2]) act2(g, t); else if (t < CUT[3]) act3(g, t); else if (t < CUT[4]) act4(g, t, this.phone); else if (t < CUT[5]) act5(g, t); else act6(g, t); }
  // samples > 1 averages a 180-degree shutter across the frame
  render(t, samples = 1) {
    t = cl(t, 0, DURATION); if (samples < 2 || !FAST.some(([a, b]) => t >= a && t < b)) return this.one(this.g, t);
    let i = 0; while (t >= CUT[i + 1]) i++; const lo = CUT[i] + 1e-4, hi = CUT[i + 1] - 1e-4;
    for (let k = 0; k < samples; k++) { this.one(this.sg, cl(t + ((k + .5) / samples - .5) * (i == 4 ? .3 : .55) / FPS, lo, hi)); this.g.setTransform(1, 0, 0, 1, 0, 0); this.g.globalAlpha = 1 / (k + 1); this.g.drawImage(this.sub, 0, 0); } this.g.globalAlpha = 1;
  }
}
