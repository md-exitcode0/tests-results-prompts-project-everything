// Shared timeline: camera path, scene schedule, labels. Used by the page and the synth.
// Global frame = metres, origin on the bedroom floor under the laptop.
(function (g) {
const DUR = 58, LOOP = 1.4, U0 = -9.14, U1 = 7.55, VEND = 0.18;
// [time, log10(camera distance in metres)]
const UKEY = [[0,U0],[3.5,-8.5],[6.5,-7.6],[10,-6.5],[13.5,-5],[16.5,-3.7],[20,-1.95],[23,-1.15],[26,-0.55],
  [28.2,-0.30],[34,-0.22],[37,0.17],[40,0.75],[43,1.6],[46.5,2.75],[49.5,4.1],[52.5,5.9],[55.5,7.12],[DUR,U1]];
// [time, yaw, pitch(down), roll] in degrees
const OKEY = [[0,35,44,0],[3.5,28,38,0],[6.5,42,36,0],[10,40,46,0],[13.5,24,58,0],[16.5,8,76,0],[20,0,84,-5],
  [23,-8,64,0],[26,-3,50,0],[28.2,0,12,0],[34,0,9,0],[36.5,17,11,0],[38.8,1,8,0],[40,0,8,0],[43,12,14,0],
  [46.5,24,38,0],[49.5,20,66,0],[52.5,8,84,0],[55.5,0,90,0],[DUR,0,90,0]];

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const mix3 = (a, b, s) => [a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s, a[2]+(b[2]-a[2])*s];
const lin = (k, x) => {
  if (x <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) if (x <= k[i][0])
    return k[i-1][1] + (k[i][1]-k[i-1][1]) * (x-k[i-1][0]) / (k[i][0]-k[i-1][0]);
  return k[k.length-1][1];
};
// monotone cubic through the keys
function pchip(k, col, x, m0 = 0, m1 = 0) {
  const n = k.length;
  if (x <= k[0][0]) return k[0][col] + m0 * (x - k[0][0]);
  if (x >= k[n-1][0]) return k[n-1][col] + m1 * (x - k[n-1][0]);
  let i = 0; while (x > k[i+1][0]) i++;
  const h = j => k[j+1][0] - k[j][0];
  const d = j => (k[j+1][col] - k[j][col]) / h(j);
  const m = j => {
    if (j === 0) return m0;
    if (j === n-1) return m1;
    const a = d(j-1), b = d(j);
    if (a * b <= 0) return 0;
    const w1 = 2*h(j) + h(j-1), w2 = h(j) + 2*h(j-1);
    return (w1 + w2) / (w1/a + w2/b);
  };
  const H = h(i), s = (x - k[i][0]) / H, s2 = s*s, s3 = s2*s;
  return (2*s3-3*s2+1)*k[i][col] + (s3-2*s2+s)*H*m(i) + (-2*s3+3*s2)*k[i+1][col] + (s3-s2)*H*m(i+1);
}
const uAt = t => pchip(UKEY, 1, t, VEND, VEND);

const T0 = [-0.0283, 0.7555, -0.0573]; // the hero atom, on the GPU die
const MOVES = [[-3.2,-1.95,[-0.030,0.7555,-0.055]], [-1.75,-1.15,[-0.022,0.755,-0.040]],
  [-0.8,-0.32,[0,0.870,-0.138]], [-0.02,0.33,[0,0.97,0]], [0.9,1.7,[0,-4,0]],
  [1.9,2.75,[0,-28,-20]], [3.4,4.5,[0,-28,0]]];
function targetAt(u) {
  let p = T0;
  for (const [a, b, q] of MOVES) p = mix3(p, q, smooth(a, b, u));
  return [p[0], p[1] - 6371000 * smooth(6.2, U1, u), p[2]];
}
const TAN = [[-0.35,0.33],[0.1,0.43],[0.6,0.43],[1.7,0.36],[3,0.33]];

function cameraAt(t) {
  const u = uAt(t), d = 10 ** u, o = clamp(t, 0, DUR), r = Math.PI / 180;
  const yaw = pchip(OKEY,1,o)*r, pit = pchip(OKEY,2,o)*r, roll = pchip(OKEY,3,o)*r;
  const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pit), cp = Math.cos(pit);
  const fwd = [-sy*cp, -sp, -cy*cp];
  const up0 = [-sy*sp, cp, -cy*sp];
  const rt0 = [fwd[1]*up0[2]-fwd[2]*up0[1], fwd[2]*up0[0]-fwd[0]*up0[2], fwd[0]*up0[1]-fwd[1]*up0[0]];
  const cr = Math.cos(roll), sr = Math.sin(roll);
  const right = rt0.map((v, i) => v*cr + up0[i]*sr), up = up0.map((v, i) => v*cr - rt0[i]*sr);
  const target = targetAt(u);
  return { u, d, target, fwd, right, up, tan: lin(TAN, u), pos: target.map((v, i) => v - fwd[i]*d) };
}

// Which scene(s) are on screen. mode 0: one, 1: a seen through b's portal, 2: crossfade a -> b
function planAt(t) {
  if (t > DUR - LOOP) // seamless loop: Earth shrinks into the first atom
    return { a: 'geo', b: 'atom', mode: 2, w: smooth(DUR - LOOP, DUR - 0.12, t), ta: t, tb: t - DUR };
  const u = uAt(t);
  const one = a => ({ a, mode: 0, w: 0, ta: t });
  const two = (a, b, mode, w = 0) => ({ a, b, mode, w, ta: t, tb: t });
  if (u < -7.75) return one('atom');
  if (u < -7.45) return two('atom', 'chip', 2, smooth(-7.75, -7.45, u));
  if (u < -4.15) return one('chip');
  if (u < -3.75) return two('chip', 'board', 2, smooth(-4.15, -3.75, u));
  if (u < -1.02) return one('board');
  if (u < -0.32) return two('board', 'room', 1);
  if (u < 0.15) return one('room');
  if (u < 1.9) return cameraAt(t).pos[2] > 1.76 ? two('room', 'city', 1) : one('room');
  if (u < 3.35) return one('city');
  if (u < 3.8) return two('city', 'geo', 2, smooth(3.35, 3.8, u));
  return one('geo');
}

g.TL = {
  DUR, LOOP, T0, clamp, smooth, lin, uAt, cameraAt, planAt,
  APERTURE: [[-9.14,.010],[-8.4,.020],[-7,.016],[-5,.011],[-2.5,.008],[-1.3,.010],[-0.5,.005],[-0.3,.0018],
    [-0.2,.0018],[0.2,.004],[0.7,.003],[1.5,.0015],[2.6,.0008],[3,0]],
  EXPOSURE: [[-9.14,1],[-5,1],[-1.5,1],[-0.3,1.1],[0.5,1.25],[2,1.2],[4,1.3],[7,1.25]],
  RAIN: [[0.32,0],[0.6,1],[2.2,1],[2.9,0]],
  LABELS: [[-99,'SILICON ATOM'],[-8.45,'SILICON CRYSTAL'],[-7.5,'TRANSISTOR'],[-6.1,'COPPER WIRING'],
    [-3.9,'GPU DIE'],[-1.6,'CIRCUIT BOARD'],[-0.75,'LAPTOP'],[-0.36,'CLAUDE, AT WORK'],[0.02,'3:07 AM'],
    [0.55,'EIGHTH FLOOR'],[1.9,'NEON DISTRICT'],[3.25,'THE COAST'],[5.9,'EARTH']],
};
})(typeof window !== 'undefined' ? window : globalThis);
