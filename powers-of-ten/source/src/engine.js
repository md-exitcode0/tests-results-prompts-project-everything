// Accumulation renderer: every output frame = N jittered samples (sub-pixel AA, lens DOF, motion blur,
// soft shadows), each sample drawing the active scene(s) and compositing them, then bloom + grade.
(function () {
'use strict';
const TL = window.TL, Q = new URLSearchParams(location.search);
const RENDER = Q.has('render');
const W = +Q.get('w') || (RENDER ? 1080 : 540), H = +Q.get('h') || (RENDER ? 1350 : 675);
const SHOW_HUD = Q.get('hud') !== '0';
const canvas = document.getElementById('c'); canvas.width = W; canvas.height = H;
try { init(); } catch (e) { window.__error = String(e.stack || e); console.error(window.__error); }

function init() {
const gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
if (!gl) throw new Error('WebGL2 unavailable');
if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('float render targets unavailable');
gl.getExtension('OES_texture_float_linear');
const accFloat = !!gl.getExtension('EXT_float_blend');

// ---------- programs ----------
const VS = `#version 300 es
void main(){ vec2 p = vec2(float((gl_VertexID<<1)&2), float(gl_VertexID&2)); gl_Position = vec4(p*2.0-1.0, 0.0, 1.0); }`;
function sh(type, src, name) {
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(s), lines = src.split('\n'), ctx = [];
    for (const m of log.matchAll(/ERROR: \d+:(\d+):/g)) { const n = +m[1]; ctx.push(n + ': ' + lines[n - 1]); if (ctx.length > 4) break; }
    throw new Error('shader "' + name + '" failed:\n' + log + '\n' + ctx.join('\n'));
  }
  return s;
}
const progs = {};
function prog(name, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, VS, name)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs, name));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link ' + name + ': ' + gl.getProgramInfoLog(p));
  return (progs[name] = { p, u: {} });
}
const loc = (P, n) => (n in P.u ? P.u[n] : (P.u[n] = gl.getUniformLocation(P.p, n)));
const u1 = (P, n, v) => { const l = loc(P, n); if (l) gl.uniform1f(l, v); };
const u2 = (P, n, a, b) => { const l = loc(P, n); if (l) gl.uniform2f(l, a, b); };
const u3 = (P, n, v) => { const l = loc(P, n); if (l) gl.uniform3f(l, v[0], v[1], v[2]); };
const ui = (P, n, v) => { const l = loc(P, n); if (l) gl.uniform1i(l, v); };

for (const k of ['atom', 'chip', 'board', 'room', 'city', 'geo']) prog(k, GLSL[k]);

const HDR = '#version 300 es\nprecision highp float; precision highp sampler2D; out vec4 O;\n';
prog('comp', HDR + `uniform sampler2D uA, uB; uniform int uMode; uniform float uW, uK;
void main(){ ivec2 c = ivec2(gl_FragCoord.xy); vec4 a = texelFetch(uA, c, 0); vec3 col = a.rgb;
  if (uMode == 1) { vec4 b = texelFetch(uB, c, 0); col = mix(b.rgb, a.rgb, b.a); }
  else if (uMode == 2) { vec4 b = texelFetch(uB, c, 0); col = mix(a.rgb, b.rgb, uW); }
  if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
  O = vec4(min(col, vec3(80.0))*uK, 1.0); }`);
prog('down', HDR + `uniform sampler2D uT; uniform vec2 uS, uD;
void main(){ vec2 uv = gl_FragCoord.xy/uD;
  O = (texture(uT, uv)*4.0 + texture(uT, uv + vec2(-1,-1)*uS) + texture(uT, uv + vec2(1,-1)*uS)
     + texture(uT, uv + vec2(-1,1)*uS) + texture(uT, uv + vec2(1,1)*uS))/8.0; }`);
prog('up', HDR + `uniform sampler2D uT; uniform vec2 uS, uD;
void main(){ vec2 uv = gl_FragCoord.xy/uD; vec4 c = texture(uT, uv)*4.0;
  c += (texture(uT, uv + vec2(uS.x,0)) + texture(uT, uv - vec2(uS.x,0)) + texture(uT, uv + vec2(0,uS.y)) + texture(uT, uv - vec2(0,uS.y)))*2.0;
  c += texture(uT, uv + uS) + texture(uT, uv - uS) + texture(uT, uv + vec2(uS.x,-uS.y)) + texture(uT, uv + vec2(-uS.x,uS.y));
  O = c/16.0; }`);
prog('final', HDR + `uniform sampler2D uHdr, uBloom, uHud; uniform vec2 uRes; uniform float uExp, uRain, uTime, uFrame, uBl;
float h12(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*.1031); p3 += dot(p3, p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float rainL(vec2 uv, float sc, float sp, float seed){
  vec2 p = vec2(uv.x*sc + uv.y*sc*0.10, uv.y*sc*0.085 + uTime*sp); vec2 i = floor(p), f = fract(p);
  float h = h12(i + seed), x = abs(f.x - 0.5 - (h12(i + seed + 7.3) - 0.5)*0.7);
  return smoothstep(0.045, 0.0, x)*smoothstep(0.0, 0.25, f.y)*smoothstep(1.0, 0.45, f.y)*step(0.78, h); }
vec3 aces(vec3 x){ return clamp((x*(2.51*x + 0.03))/(x*(2.43*x + 0.59) + 0.14), 0.0, 1.0); }
void main(){
  vec2 uv = gl_FragCoord.xy/uRes, d = uv - 0.5; float asp = uRes.x/uRes.y;
  vec2 ca = d*(0.016*dot(d,d)); vec3 col;
  col.r = texture(uHdr, uv + ca).r; col.g = texture(uHdr, uv).g; col.b = texture(uHdr, uv - ca).b;
  vec3 bl = texture(uBloom, uv).rgb*uBl; col = col*0.95 + bl;
  if (uRain > 0.0) { vec2 q = vec2(uv.x*asp, uv.y);
    float rl = rainL(q, 46.0, 5.5, 0.0)*0.9 + rainL(q, 80.0, 7.5, 11.0)*0.6 + rainL(q, 130.0, 10.0, 23.0)*0.4;
    col += vec3(0.55,0.68,0.95)*rl*uRain*(0.02 + 1.6*dot(bl*8.0 + col*0.12, vec3(0.3,0.5,0.2))); }
  col *= uExp;
  col *= mix(1.0, 0.5, smoothstep(0.2, 0.75, length(d*vec2(asp, 1.0))));
  col = aces(col);
  col = pow(col, vec3(1.0/2.2));
  col += (h12(gl_FragCoord.xy + uFrame*17.0) - 0.5)*0.022*(1.0 - 0.7*dot(col, vec3(0.33)));
  vec4 hud = texture(uHud, vec2(uv.x, 1.0 - uv.y)); col = mix(col, hud.rgb, hud.a);
  O = vec4(col, 1.0); }`);

// ---------- render targets ----------
function target(w, h, fmt) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, fmt === 32 ? gl.RGBA32F : gl.RGBA16F, w, h, 0, gl.RGBA, fmt === 32 ? gl.FLOAT : gl.HALF_FLOAT, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, fmt === 32 ? gl.NEAREST : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, fmt === 32 ? gl.NEAREST : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  return { t, f, w, h };
}
const A = target(W, H, 16), B = target(W, H, 16), ACC = target(W, H, accFloat ? 32 : 16);
const bloom = []; for (let w = W >> 1, h = H >> 1; w >= 8 && h >= 8 && bloom.length < 7; w >>= 1, h >>= 1) bloom.push(target(w, h, 16));
if (accFloat === false) console.warn('EXT_float_blend missing; accumulating in half float');

function texCanvas(c, mip) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const an = gl.getExtension('EXT_texture_filter_anisotropic');
  if (mip && an) gl.texParameterf(gl.TEXTURE_2D, an.TEXTURE_MAX_ANISOTROPY_EXT, 8);
  return t;
}
function upload(t, c, mip) {
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
  if (mip) gl.generateMipmap(gl.TEXTURE_2D);
}
const scrC = document.createElement('canvas'); scrC.width = 1536; scrC.height = 976;
const sctx = scrC.getContext('2d'), scrTex = texCanvas(scrC, true);
// keyboard legends, one 64px cell per key (14 x 6)
const keyC = document.createElement('canvas'); keyC.width = 896; keyC.height = 384;
const keyTex = texCanvas(keyC, true);
{
  const k = keyC.getContext('2d');
  k.fillStyle = '#000'; k.fillRect(0, 0, 896, 384); k.fillStyle = '#fff'; k.textAlign = 'center'; k.textBaseline = 'middle';
  ['esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 del', '` 1 2 3 4 5 6 7 8 9 0 - = \u232b', 'tab Q W E R T Y U I O P [ ] \\',
   "caps A S D F G H J K L ; ' \u21b5 pgup", 'shift Z X C V B N M , . / shift \u2191 pgdn', 'ctrl fn \u2318 alt _ _ _ _ alt ctrl menu \u2190 \u2193 \u2192']
    .forEach((row, y) => row.split(' ').forEach((s, x) => {
      if (s === '_') return;
      k.font = `500 ${s.length > 1 ? 18 : 30}px system-ui, sans-serif`; k.fillText(s, x * 64 + 32, y * 64 + 32);
    }));
  upload(keyTex, keyC, true);
}
const hudC = document.createElement('canvas'); hudC.width = W; hudC.height = H;
const hctx = hudC.getContext('2d'), hudTex = texCanvas(hudC, false);

// ---------- levels: each scene works in its own units around its own origin ----------
const LEVELS = {
  atom:  { o: TL.T0, s: 1e-9 }, chip: { o: TL.T0, s: 1e-7 },
  board: { o: [-0.03, 0.7535065, -0.055], s: 1e-3 },
  room:  { o: [0, 0, 0], s: 1 }, city: { o: [0, 0, 0], s: 1 }, geo: { o: [0, -28, 0], s: 1000 },
};
function drawLevel(name, tgt, time, cam, o) {
  const L = LEVELS[name], P = progs[name];
  gl.useProgram(P.p); gl.bindFramebuffer(gl.FRAMEBUFFER, tgt.f); gl.viewport(0, 0, W, H);
  gl.disable(gl.BLEND);
  const dist = cam.d / L.s;
  u3(P, 'uRo', cam.pos.map((v, i) => (v - L.o[i]) / L.s)); u3(P, 'uTg', cam.target.map((v, i) => (v - L.o[i]) / L.s));
  u3(P, 'uRt', cam.right); u3(P, 'uUp', cam.up); u3(P, 'uFw', cam.fwd); u3(P, 'uBack', cam.fwd.map(v => -v));
  u1(P, 'uTan', cam.tan); u1(P, 'uDist', dist); u1(P, 'uFocus', dist); u1(P, 'uAper', o.dof * TL.lin(TL.APERTURE, cam.u) * dist);
  u1(P, 'uTime', time); u2(P, 'uRes', W, H); u2(P, 'uJit', o.jx, o.jy); u2(P, 'uLens', o.lx, o.ly); u2(P, 'uLJ', o.ljx, o.ljy);
  if (name === 'room') { u1(P, 'uAsm', TL.smooth(-0.82, -0.36, cam.u)); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, scrTex); ui(P, 'uScr', 0); gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, keyTex); ui(P, 'uKeys', 4); }
  if (name === 'city') u1(P, 'uPortal', 1 - TL.smooth(1.55, 1.9, cam.u));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}

// ---------- screen (the terminal on the laptop) and HUD ----------
function drawScreen(t) {
  const c = sctx, mono = '"DejaVu Sans Mono","Liberation Mono",Menlo,monospace';
  c.fillStyle = '#151418'; c.fillRect(0, 0, 1536, 976);
  c.fillStyle = '#201f25'; c.fillRect(0, 0, 1536, 74);
  ['#ff5f57', '#febc2e', '#28c840'].forEach((k, i) => { c.fillStyle = k; c.beginPath(); c.arc(54 + i * 44, 37, 13, 0, 7); c.fill(); });
  c.font = '30px ' + mono; c.fillStyle = '#85818c'; c.textAlign = 'center'; c.fillText('claude  ·  ~/powers-of-ten', 768, 48); c.textAlign = 'left';
  c.strokeStyle = '#d97757'; c.lineWidth = 3; c.strokeRect(54, 112, 560, 118);
  c.fillStyle = '#d97757'; c.font = 'bold 40px ' + mono; c.fillText('✻ Claude Code', 84, 168);
  c.fillStyle = '#85818c'; c.font = '27px ' + mono; c.fillText('~/powers-of-ten', 84, 207);
  const P = ['one unbroken shot: from a single atom', 'out to planet Earth. no video model,', 'no 3D assets. just shaders.'];
  let n = Math.max(0, Math.floor((t - 27.4) * 34)), y = 330, cx = 112, cy = 330;
  c.font = '40px ' + mono;
  P.forEach((ln, i) => {
    const s = ln.slice(0, Math.max(0, n)); n -= ln.length;
    if (i === 0) { c.fillStyle = '#d97757'; c.fillText('>', 54, y); }
    c.fillStyle = '#ece9f1'; c.fillText(s, 112, y); if (s.length || i === 0) { cx = 112 + s.length * 24.1; cy = y; } y += 58;
  });
  y = 548;
  if (t > 30.6) {
    c.fillStyle = '#ece9f1'; c.fillText('● Writing every pixel as math.', 54, y); y += 58; c.fillStyle = '#d97757'; c.fillText('>', 54, 952); cx = 112; cy = 952; c.font = '34px ' + mono;
    ['silicon atoms', 'transistors + wiring', 'GPU die + board', 'this bedroom', 'the city outside', 'planet Earth'].forEach((s, i) => {
      if (t > 31.0 + i * 0.55) { c.fillStyle = '#85818c'; c.fillText('⎿  ' + s, 84, y); c.fillStyle = '#5fd38a'; c.fillText('✓', 560, y); y += 42; }
    });
  }
  if (t > 34.6) {
    const p = TL.smooth(34.6, 38.6, t); y = 910; c.font = '34px ' + mono;
    c.fillStyle = '#d97757'; c.fillText('● Rendering reality…  ' + Math.round(p * 100) + '%', 54, y - 36);
    c.fillStyle = '#2b2a31'; c.fillRect(54, y - 12, 1010, 14); c.fillStyle = '#d97757'; c.fillRect(54, y - 12, 1010 * p, 14);
  }
  if (Math.floor(t * 2.2) % 2 === 0) { c.fillStyle = '#ece9f1'; c.fillRect(cx + 2, cy - 30, 20, 38); }
}
const fmtDist = m => {
  const U = [[1e-9, 'nm'], [1e-6, 'µm'], [1e-3, 'mm'], [1e-2, 'cm'], [1, 'm'], [1e3, 'km']];
  let k = U[0]; for (const c of U) if (m >= c[0]) k = c;
  const v = m / k[0]; return (v < 10 ? v.toFixed(1) : Math.round(v).toLocaleString('en-US')) + ' ' + k[1];
};
function drawHud(t) {
  const c = hctx; c.clearRect(0, 0, W, H);
  if (!SHOW_HUD) return;
  const s = Math.min(W, H) / 1080, p = TL.planAt(t);
  const u = TL.uAt(p.mode === 2 && p.b === 'atom' && p.w > 0.5 ? t - TL.DUR : t);
  const lab = TL.LABELS.filter(l => u >= l[0]).pop()[1];
  const font = '"Inter","Ubuntu","DejaVu Sans",sans-serif';
  c.shadowColor = 'rgba(0,0,0,0.65)'; c.shadowBlur = 14 * s; c.fillStyle = 'rgba(255,255,255,0.94)';
  c.font = '300 ' + 74 * s + 'px ' + font; c.fillText(fmtDist(10 ** u), 58 * s, H - 104 * s);
  c.font = '600 ' + 22 * s + 'px ' + font; c.letterSpacing = 7 * s + 'px'; c.fillStyle = 'rgba(255,255,255,0.78)';
  c.fillText(lab, 62 * s, H - 62 * s); c.letterSpacing = '0px';
  const a = TL.smooth(0.15, 0.8, t) * (1 - TL.smooth(3.2, 3.9, t));
  if (a > 0.01) {
    c.globalAlpha = a; c.textAlign = 'center'; c.fillStyle = '#fff';
    c.font = '600 ' + 44 * s + 'px ' + font; c.letterSpacing = 9 * s + 'px'; c.fillText('ONE CONTINUOUS SHOT', W / 2, 150 * s);
    c.font = '300 ' + 32 * s + 'px ' + font; c.letterSpacing = 3 * s + 'px'; c.fillText('every pixel is code. no video model.', W / 2, 202 * s);
    c.textAlign = 'left'; c.globalAlpha = 1; c.letterSpacing = '0px';
  }
}

// ---------- frame ----------
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
function renderFrame(t, spp, fps) {
  const needScreen = (() => { for (const k of [t - 0.02, t, t + 0.02]) { const p = TL.planAt(k); if (p.a === 'room' || p.b === 'room') return true; } return false; })();
  if (needScreen) upload(scrTex, scrC, true, drawScreen(t));
  drawHud(t); upload(hudTex, hudC, false);
  gl.bindFramebuffer(gl.FRAMEBUFFER, ACC.f); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
  const Pc = progs.comp;
  for (let s = 0; s < spp; s++) {
    const ts = spp > 1 ? t + (((s * 7) % spp + 0.5) / spp - 0.5) * 0.5 / fps : t;
    const k = s + 1, q = spp > 1;
    const lr = Math.sqrt(halton(k, 5)), la = 6.2831853 * halton(k, 7);
    const o = { dof: q ? 1 : 0, jx: q ? halton(k, 2) - 0.5 : 0, jy: q ? halton(k, 3) - 0.5 : 0, lx: q ? lr * Math.cos(la) : 0, ly: q ? lr * Math.sin(la) : 0,
      ljx: q ? halton(k, 11) * 2 - 1 : 0, ljy: q ? halton(k, 13) * 2 - 1 : 0 };
    const p = TL.planAt(ts), camA = TL.cameraAt(p.ta);
    drawLevel(p.a, A, p.ta, camA, o);
    if (p.b) drawLevel(p.b, B, p.tb, p.tb === p.ta ? camA : TL.cameraAt(p.tb), o);
    gl.bindFramebuffer(gl.FRAMEBUFFER, ACC.f); gl.viewport(0, 0, W, H);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.useProgram(Pc.p);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, A.t); ui(Pc, 'uA', 1);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, B.t); ui(Pc, 'uB', 2);
    ui(Pc, 'uMode', p.b ? p.mode : 0); u1(Pc, 'uW', p.w || 0); u1(Pc, 'uK', 1 / spp);
    gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.BLEND);
    if (s % 3 === 2) gl.finish();
  }
  // bloom pyramid
  let src = ACC, srcW = W, srcH = H;
  for (const b of bloom) {
    const P = progs.down; gl.useProgram(P.p); gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.viewport(0, 0, b.w, b.h);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, src.t); ui(P, 'uT', 1);
    u2(P, 'uS', 1 / srcW, 1 / srcH); u2(P, 'uD', b.w, b.h); gl.drawArrays(gl.TRIANGLES, 0, 3);
    src = b; srcW = b.w; srcH = b.h;
  }
  for (let i = bloom.length - 1; i > 0; i--) {
    const lo = bloom[i], hi = bloom[i - 1], P = progs.up;
    gl.useProgram(P.p); gl.bindFramebuffer(gl.FRAMEBUFFER, hi.f); gl.viewport(0, 0, hi.w, hi.h);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, lo.t); ui(P, 'uT', 1);
    u2(P, 'uS', 1 / lo.w, 1 / lo.h); u2(P, 'uD', hi.w, hi.h); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.BLEND);
  }
  const Pf = progs.final, um = TL.uAt(t > TL.DUR - TL.LOOP && TL.planAt(t).w > 0.5 ? t - TL.DUR : t);
  gl.useProgram(Pf.p); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, ACC.t); ui(Pf, 'uHdr', 1);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, bloom[0].t); ui(Pf, 'uBloom', 2);
  gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, hudTex); ui(Pf, 'uHud', 3);
  u2(Pf, 'uRes', W, H); u1(Pf, 'uExp', TL.lin(TL.EXPOSURE, um)); u1(Pf, 'uRain', TL.lin(TL.RAIN, um)); u1(Pf, 'uTime', t);
  u1(Pf, 'uFrame', Math.round(t * fps)); u1(Pf, 'uBl', 0.02 * (um > 3 ? 1.4 : 1));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
window.__frame = (t, spp, fps, type) => { renderFrame(t, spp, fps); return canvas.toDataURL(type || 'image/jpeg', 0.97); };
window.__time = (t, spp, fps) => { const a = performance.now(); renderFrame(t, spp, fps); const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - a; };

// ---------- preview player ----------
if (!RENDER) {
  const btn = document.getElementById('p'), sl = document.getElementById('s'), lb = document.getElementById('l'), au = document.getElementById('a');
  let playing = false, t = 0, last = performance.now();
  // a plain local server can't seek inside a WAV, so over http play it from memory
  if (location.protocol.startsWith('http')) fetch(au.src, { cache: 'no-store' }).then(r => r.blob()).then(b => {
    au.src = URL.createObjectURL(b);
    if (playing) { au.currentTime = t; au.play().catch(() => {}); } // swapping the source stops playback
  }).catch(() => {});
  btn.onclick = () => { playing = !playing; btn.textContent = playing ? 'Pause' : 'Play'; if (playing) { au.currentTime = t; au.play().catch(() => {}); } else au.pause(); };
  sl.oninput = () => { t = +sl.value; if (playing) au.currentTime = t; };
  addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); btn.click(); } if (e.code === 'ArrowRight') t = Math.min(TL.DUR, t + 1); if (e.code === 'ArrowLeft') t = Math.max(0, t - 1); });
  const loop = now => {
    if (playing) { t += (now - last) / 1000; if (!au.paused && au.currentTime > 0) t = au.currentTime; if (t >= TL.DUR) { t = 0; au.currentTime = 0; } }
    last = now; sl.value = t; renderFrame(t, 1, 60); lb.textContent = t.toFixed(1) + ' s / ' + TL.DUR + ' s';
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}
window.__ready = true;
document.getElementById('l').textContent = RENDER ? 'render mode' : '0.0 s';
}
})();
