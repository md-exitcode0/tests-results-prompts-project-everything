// Soundtrack synthesizer for the film. Every sound is generated here from
// oscillators and noise; the only input is the cue list the renderer writes.
//   synth <events.txt> <out.wav> [gain]
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

static const int SR = 48000;
static const double LEN = 90.0;
static const int N = int(SR * LEN);
static const float PI = 3.14159265358979f;
static const float TAU = 6.28318530717959f;

static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float sat(float x) { return clampf(x, 0, 1); }
static float smooth(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static float expl(float a, float b, float t) { return a * std::pow(b / a, sat(t)); }
static float mtof(float m) { return 440.0f * std::pow(2.0f, (m - 69.0f) / 12.0f); }

struct Rng {
  uint32_t s;
  explicit Rng(uint32_t seed) : s(seed * 2654435761u + 12345u) {
    for (int i = 0; i < 4; i++) next();
  }
  uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
  float f() { return float(next() >> 8) * (1.0f / 16777216.0f); }
  float f(float a, float b) { return a + (b - a) * f(); }
  float n() { return f() * 2 - 1; }
};

// topology-preserving state variable filter
struct SVF {
  float ic1 = 0, ic2 = 0, a1 = 0, a2 = 0, a3 = 0, k = 1;
  void set(float fc, float q) {
    fc = clampf(fc, 12.0f, SR * 0.45f);
    float g = std::tan(PI * fc / SR);
    k = 1.0f / q;
    a1 = 1.0f / (1.0f + g * (g + k));
    a2 = g * a1;
    a3 = g * a2;
  }
  void run(float x, float& lo, float& bp, float& hi) {
    float v3 = x - ic2;
    float v1 = a1 * ic1 + a2 * v3;
    float v2 = ic2 + a2 * ic1 + a3 * v3;
    ic1 = 2 * v1 - ic1;
    ic2 = 2 * v2 - ic2;
    lo = v2; bp = v1; hi = x - k * v1 - v2;
  }
  float lp(float x) { float l, b, h; run(x, l, b, h); return l; }
  float bp(float x) { float l, b, h; run(x, l, b, h); return b * k; }
  float hp(float x) { float l, b, h; run(x, l, b, h); return h; }
};

struct Saw {
  float ph = 0;
  float run(float f) {
    float dt = f / SR;
    ph += dt;
    if (ph >= 1) ph -= 1;
    float v = 2 * ph - 1;
    if (ph < dt) { float t = ph / dt; v -= t + t - t * t - 1; }
    else if (ph > 1 - dt) { float t = (ph - 1) / dt; v -= t * t + t + t + 1; }
    return v;
  }
};

struct Osc {
  float ph = 0;
  float run(float f) {
    ph += f / SR;
    if (ph >= 1) ph -= std::floor(ph);
    return std::sin(TAU * ph);
  }
};

struct Stereo {
  std::vector<float> l, r;
  Stereo() : l(N, 0.0f), r(N, 0.0f) {}
};
// three chapters, so that the two silences cut every reverb tail dead
struct Chapter { Stereo fx, fxSend, mus, musSend; };
static Chapter* chap;

static void put(const std::vector<float>& v, double t, float gain, float pan, float send, bool music = false) {
  if (t >= 54.5 && t < 56.99) return;
  int c = t < 54.5 ? 0 : t < 82.0 ? 1 : 2;
  Stereo& d = music ? chap[c].mus : chap[c].fx;
  Stereo& s = music ? chap[c].musSend : chap[c].fxSend;
  pan = clampf(pan, -1, 1);
  float gl = std::cos((pan + 1) * PI * 0.25f) * gain * 1.2f, gr = std::sin((pan + 1) * PI * 0.25f) * gain * 1.2f;
  long start = long(t * SR);
  int n = int(v.size());
  for (int i = 0; i < n; i++) {
    long j = start + i;
    if (j < 0 || j >= N) continue;
    float fade = std::min(1.0f, std::min(i / 96.0f, (n - 1 - i) / 480.0f));
    float x = v[i] * fade;
    d.l[j] += x * gl; d.r[j] += x * gr;
    s.l[j] += x * gl * send; s.r[j] += x * gr * send;
  }
}

template <class F>
static std::vector<float> gen(float dur, F f) {
  int n = int(dur * SR);
  std::vector<float> v(std::max(n, 1), 0.0f);
  for (int i = 0; i < n; i++) v[i] = f(float(i) / SR, i);
  return v;
}

static float envAD(float t, float att, float dec) { return t < att ? t / att : std::exp(-(t - att) / dec); }

// ------------------------------------------------------------------ building blocks

// filtered noise burst with a sweeping cutoff
static void noiseSweep(double t0, float dur, float f0, float f1, float q, int mode, float att, float dec, float gain, float pan,
                       float send, uint32_t seed, bool music = false) {
  Rng r(seed);
  SVF f;
  auto v = gen(dur, [&](float t, int i) {
    if ((i & 15) == 0) f.set(expl(f0, f1, t / dur), q);
    float x = r.n();
    float y = mode == 0 ? f.lp(x) : mode == 1 ? f.bp(x) * 1.6f : f.hp(x);
    return y * envAD(t, att, dec);
  });
  put(v, t0, gain, pan, send, music);
}

// low thump with a falling pitch, saturated so that small speakers still hear it
static void subDrop(double t0, float f0, float f1, float sweep, float dec, float drive, float gain, float send) {
  Osc o;
  auto v = gen(dec * 4.0f, [&](float t, int) {
    float f = f1 + (f0 - f1) * std::exp(-t / sweep);
    return std::tanh(o.run(f) * drive) * envAD(t, 0.004f, dec);
  });
  put(v, t0, gain, 0, send);
}

// many short grains of filtered noise: stone, bone, embers, crunch
static void grains(double t0, float dur, int count, float fLo, float fHi, float decLo, float decHi, float gain, float pan,
                   float spread, float send, float front, uint32_t seed) {
  Rng r(seed);
  for (int k = 0; k < count; k++) {
    float u = std::pow(r.f(), front);
    float fc = expl(fLo, fHi, r.f());
    float dec = r.f(decLo, decHi);
    SVF f;
    f.set(fc, r.f(1.2f, 4.0f));
    Rng nr(seed * 31 + k);
    auto v = gen(dec * 5.0f, [&](float t, int) { return f.bp(nr.n()) * 2.0f * envAD(t, 0.0008f, dec); });
    put(v, t0 + u * dur, gain * r.f(0.35f, 1.0f) * (1.0f - 0.55f * u), pan + r.n() * spread, send);
  }
}

static void bubbles(double t0, float dur, int count, float fLo, float fHi, float gain, float accel, float send, uint32_t seed) {
  Rng r(seed);
  for (int k = 0; k < count; k++) {
    float u = std::pow(r.f(), 1.0f / accel);
    float f0 = expl(fLo, fHi, r.f()) * (1.0f + 0.6f * u * (accel - 1.0f));
    float len = r.f(0.025f, 0.09f);
    Osc o;
    auto v = gen(len, [&](float t, int) { return o.run(f0 * (1.0f + 1.4f * t / len)) * std::sin(PI * t / len); });
    put(v, t0 + u * dur, gain * r.f(0.3f, 1.0f), r.n() * 0.8f, send);
  }
}

static void ring(double t0, const float* freqs, int count, float dec, float gain, float pan, float send, uint32_t seed) {
  Rng r(seed);
  std::vector<Osc> o(count);
  std::vector<float> d(count);
  for (int k = 0; k < count; k++) d[k] = dec * r.f(0.4f, 1.0f);
  auto v = gen(dec * 4.0f, [&](float t, int) {
    float s = 0;
    for (int k = 0; k < count; k++) s += o[k].run(freqs[k]) * std::exp(-t / d[k]) / (1.0f + 0.4f * k);
    return s * sat(t / 0.002f) * 0.5f;
  });
  put(v, t0, gain, pan, send);
}

// ------------------------------------------------------------------ creatures

static void roar(double t0, float dur, float f0, float gain, float pan, float muffle, float send, uint32_t seed) {
  float len = dur + 0.5f;
  Rng r(seed);
  Saw s1, s2, s3;
  SVF f1, f2, f3, body, breath, muf;
  float jit = 0, jt = 0, gph = 0, growlF = r.f(21.0f, 44.0f), mouth = r.f(0.8f, 1.25f);
  muf.set(muffle, 0.7f);
  body.set(170, 0.9f);
  breath.set(r.f(2200, 3400), 1.4f);
  auto v = gen(len, [&](float t, int i) {
    float u = t / dur;
    float contour = u < 0.2f ? 0.8f + 2.0f * u : u < 1 ? 1.2f - 0.42f * (u - 0.2f) : 0.86f - 0.35f * (u - 1);
    if ((i & 511) == 0) jt = r.n();
    jit += (jt - jit) * 0.002f;
    float f = f0 * contour * (1 + jit * 0.09f);
    gph += growlF * (1 + jit * 0.5f) / SR;
    float growl = 0.55f + 0.45f * std::sin(gph * TAU);
    float src = s1.run(f) * 0.6f + s2.run(f * 1.017f) * 0.45f + s3.run(f * 0.5015f) * 0.5f;
    src = src * growl + r.n() * 0.3f * growl;
    if ((i & 31) == 0) {
      float open = smooth(0.0f, 0.25f, u) * (1.0f - smooth(0.65f, 1.25f, u));
      f1.set((230 + 360 * open) * mouth, 4.5f);
      f2.set((620 + 640 * open) * mouth, 6.0f);
      f3.set((1900 + 600 * open) * mouth, 5.0f);
    }
    float y = f1.bp(src) * 1.5f + f2.bp(src) * 1.0f + f3.bp(src) * 0.45f + body.lp(src) * 0.9f;
    y += breath.bp(r.n()) * 0.16f * growl;
    y = std::tanh(y * 2.1f);
    float env = smooth(0.0f, 0.11f, t) * (1.0f - smooth(dur * 0.75f, len, t));
    return muf.lp(y) * env;
  });
  put(v, t0, gain, pan, send);
}

static void cry(double t0, float pitch, float gain, float pan, uint32_t seed) {
  float len = 1.15f / std::pow(pitch, 0.6f);
  Rng r(seed);
  float ph = 0, ph2 = 0, ph3 = 0;
  SVF form, air;
  form.set(2500.0f * std::sqrt(pitch), 3.0f);
  air.set(3800, 1.5f);
  static const float amp[6] = {1.0f, 0.62f, 0.44f, 0.26f, 0.15f, 0.08f};
  auto v = gen(len + 0.2f, [&](float t, int) {
    float u = t / len;
    float c = u < 0.11f ? lerpf(0.55f, 1.04f, u / 0.11f) : u < 0.55f ? 1.04f - 0.08f * (u - 0.11f) : 1.0f - 0.46f * std::pow(sat((u - 0.55f) / 0.5f), 1.4f);
    float vib = 1.0f + 0.034f * std::sin(TAU * 8.7f * t) * smooth(0.14f, 0.4f, u);
    float f = 1650.0f * pitch * c * vib;
    ph += f / SR; ph2 += f * 1.502f / SR; ph3 += f * 0.4995f / SR;
    ph -= std::floor(ph); ph2 -= std::floor(ph2); ph3 -= std::floor(ph3);
    float s = 0;
    for (int k = 0; k < 6; k++) s += amp[k] * std::sin(TAU * (k + 1) * ph);
    s += 0.38f * (std::sin(TAU * ph2) + 0.4f * std::sin(TAU * 2 * ph2));
    if (pitch < 0.85f) s += 0.6f * (std::sin(TAU * ph3) + 0.5f * std::sin(TAU * 3 * ph3));
    float rasp = 0.72f + 0.28f * std::sin(TAU * 74.0f * t);
    float y = s * 0.34f * rasp + form.bp(s) * 0.45f + air.bp(r.n()) * 0.3f;
    float env = smooth(0.0f, 0.045f, t) * (1.0f - smooth(len * 0.62f, len + 0.18f, t));
    return std::tanh(y * 1.4f) * env;
  });
  put(v, t0, gain, pan, 0.75f);
}

static void wing(double t0, float scale, float gain, float pan, uint32_t seed) {
  Rng r(seed);
  SVF lp, crack;
  Osc o;
  float s = std::sqrt(std::max(scale, 0.5f));
  crack.set(3200, 1.2f);
  auto v = gen(0.55f * s + 0.2f, [&](float t, int i) {
    if ((i & 15) == 0) lp.set((180 + 900 * envAD(t, 0.1f * s, 0.14f * s)) / std::sqrt(s), 0.8f);
    float env = envAD(t, 0.09f * s, 0.16f * s);
    float y = lp.lp(r.n()) * 2.4f * env + o.run(62.0f / s) * env * 0.45f;
    float click = r.f() < 0.004f ? r.n() * 3.0f : 0.0f;
    return y + crack.bp(click) * env * 0.8f;
  });
  put(v, t0, gain, pan, 0.25f);
}

static void squelch(double t0, float gain, float pan, uint32_t seed) {
  Rng r(seed);
  SVF f, lp;
  lp.set(2600, 0.7f);
  float target = 500, cur = 500, amp = 1, ampT = 1;
  auto v = gen(0.55f, [&](float t, int i) {
    if (i % 1300 == 0) { target = expl(240, 1500, r.f()); ampT = r.f(0.15f, 1.0f); }
    cur += (target - cur) * 0.004f;
    amp += (ampT - amp) * 0.006f;
    if ((i & 15) == 0) f.set(cur, 7.0f);
    return lp.lp(f.bp(r.n()) * 3.2f) * amp * envAD(t, 0.015f, 0.17f);
  });
  put(v, t0, gain, pan, 0.2f);
}

static void hissSound(double t0, float gain, float pan, uint32_t seed) {
  Rng r(seed);
  noiseSweep(t0, r.f(0.6f, 1.1f), 5200, 3000, 1.1f, 1, 0.05f, 0.25f, gain, pan, 0.2f, seed);
}

static void splash(double t0, float size, float gain, float pan, uint32_t seed) {
  Rng r(seed);
  noiseSweep(t0, 0.45f, r.f(2200, 4200), r.f(600, 1100), 0.8f, 1, 0.004f, 0.07f + size * 0.015f, gain, pan, 0.3f, seed);
  bubbles(t0 + 0.04f, 0.3f, 4, 700, 2200, gain * 0.28f, 1.0f, 0.4f, seed + 7);
}

static void splashBig(double t0, float size, float gain, float pan, uint32_t seed) {
  float s = clampf(size / 8.0f, 0.4f, 2.2f);
  noiseSweep(t0, 1.1f * s + 0.5f, 3800, 500, 0.7f, 0, 0.015f, 0.28f * s, gain, pan, 0.45f, seed);
  noiseSweep(t0 + 0.12f, 1.4f * s + 0.4f, 6500, 4200, 0.7f, 1, 0.12f, 0.34f * s, gain * 0.4f, pan, 0.4f, seed + 1);
  subDrop(t0, 90, 38, 0.08f, 0.18f * s, 1.5f, gain * 0.6f, 0.2f);
  grains(t0 + 0.25f, 0.9f * s, int(26 * s), 900, 5000, 0.004f, 0.016f, gain * 0.35f, pan, 0.4f, 0.4f, 1.2f, seed + 2);
}

static void thunder(double t0, float gain, float seedf, uint32_t seed) {
  Rng r(seed);
  float pan = seedf * 1.6f - 0.8f;
  int n = 4 + int(r.f() * 4);
  for (int k = 0; k < n; k++)
    noiseSweep(t0 + (k ? r.f(0.05f, 1.2f) : 0.0f), r.f(0.9f, 2.2f), r.f(260, 900), r.f(60, 130), 0.9f, 0, r.f(0.004f, 0.05f), r.f(0.18f, 0.5f),
               gain * r.f(1.0f, 2.2f), pan + r.n() * 0.3f, 0.6f, seed + k * 13);
}

// ------------------------------------------------------------------ the world and the fight

static void boom(double t0, float gain, uint32_t seed) {
  subDrop(t0, 130, 27, 0.16f, 0.7f, 2.4f, gain * 0.9f, 0.35f);
  noiseSweep(t0, 2.4f, 1800, 70, 0.7f, 0, 0.003f, 0.5f, gain * 1.1f, 0, 0.55f, seed);
  noiseSweep(t0, 0.12f, 2600, 1400, 1.0f, 1, 0.001f, 0.025f, gain * 0.7f, 0, 0.5f, seed + 1);
}

static void hitSound(double t0, float gain, uint32_t seed) {
  subDrop(t0, 210, 46, 0.045f, 0.22f, 2.8f, gain * 0.65f, 0.3f);
  noiseSweep(t0, 0.35f, 4200, 700, 0.8f, 0, 0.001f, 0.055f, gain * 0.8f, 0, 0.45f, seed);
}

static void crackSound(double t0, float gain, float pan, uint32_t seed) {
  grains(t0, 0.1f, 11, 900, 4800, 0.003f, 0.02f, gain * 0.75f, pan, 0.15f, 0.35f, 1.6f, seed);
  noiseSweep(t0, 0.5f, 900, 140, 0.8f, 0, 0.002f, 0.09f, gain * 0.8f, pan, 0.4f, seed + 5);
}

static void rubble(double t0, float dur, float gain, float pan, uint32_t seed) {
  grains(t0 + 0.05f, dur, int(34 * dur), 130, 1500, 0.01f, 0.07f, gain * 0.6f, pan, 0.3f, 0.35f, 1.5f, seed);
  noiseSweep(t0, dur, 320, 90, 0.8f, 0, 0.08f, dur * 0.35f, gain * 0.55f, pan, 0.3f, seed + 3);
}

static void metalGroan(double t0, float dur, float gain, uint32_t seed) {
  Rng r(seed);
  Osc car, mod;
  SVF f1, f2, f3, lp;
  f1.set(380, 14); f2.set(870, 18); f3.set(1730, 16); lp.set(300, 0.8f);
  float next = 0, rate = 30;
  auto v = gen(dur, [&](float t, int i) {
    float u = t / dur;
    float m = mod.run(131.0f + 30 * u) * (60 + 220 * u);
    float tone = car.run(88 + 40 * u + m) * 0.4f;
    next -= rate / SR;
    float imp = 0;
    if (next <= 0) { imp = r.f(0.5f, 1.0f) * 14.0f; next += r.f(0.6f, 1.4f); }
    if ((i & 2047) == 0) rate = r.f(14, 90);
    float creak = f1.bp(imp) + f2.bp(imp) * 0.8f + f3.bp(imp) * 0.5f;
    float grind = lp.lp(r.n()) * 1.4f;
    float env = smooth(0.0f, 0.15f, t) * (1.0f - smooth(dur - 0.25f, dur, t));
    return std::tanh((tone + creak + grind) * 1.3f) * env;
  });
  put(v, t0, gain, 0, 0.45f);
}

static void fireRush(double t0, float dur, float fMid, float gain, float pan, uint32_t seed) {
  Rng r(seed);
  SVF f, c;
  c.set(2800, 1.0f);
  auto v = gen(dur, [&](float t, int i) {
    float u = t / dur;
    if ((i & 15) == 0) f.set(fMid * (0.35f + 1.5f * std::sin(PI * std::pow(u, 0.7f))), 0.9f);
    float env = std::sin(PI * std::pow(u, 0.55f));
    float click = r.f() < 0.006f ? r.n() * 4.0f : 0.0f;
    return (f.bp(r.n()) * 2.0f + c.bp(click)) * env * env;
  });
  put(v, t0, gain, pan, 0.35f);
}

static void shimmerChord(double t0, float dur, float root, float gain, float rise, float send) {
  static const float iv[6] = {0, 7, 12, 16, 19, 24};
  Osc o[6];
  auto v = gen(dur, [&](float t, int) {
    float s = 0;
    for (int k = 0; k < 6; k++) {
      float on = smooth(k * rise, k * rise + 0.08f, t);
      s += o[k].run(mtof(root + iv[k]) * (1 + 0.003f * std::sin(TAU * (5 + k) * t))) * on / (1 + 0.25f * k);
    }
    return s * 0.3f * (1.0f - smooth(dur * 0.4f, dur, t));
  });
  put(v, t0, gain, 0, send);
}

static void nova(double t0, float gain, uint32_t seed) {
  subDrop(t0, 190, 19, 0.35f, 1.0f, 3.2f, gain, 0.4f);
  noiseSweep(t0, 2.6f, 14000, 130, 0.6f, 0, 0.002f, 0.75f, gain * 1.2f, -0.2f, 0.5f, seed);
  noiseSweep(t0, 2.6f, 11000, 90, 0.6f, 0, 0.002f, 0.8f, gain * 1.2f, 0.2f, 0.5f, seed + 1);
  noiseSweep(t0 + 0.05f, 2.3f, 5200, 9000, 0.7f, 2, 0.02f, 0.55f, gain * 0.35f, 0, 0.5f, seed + 2);
  grains(t0 + 0.1f, 1.5f, 80, 200, 3000, 0.01f, 0.06f, gain * 0.4f, 0, 0.9f, 0.5f, 1.4f, seed + 3);
  Osc a, b;
  auto v = gen(2.4f, [&](float t, int) { return (a.run(3150) + 0.6f * b.run(4730)) * smooth(0.1f, 0.8f, t) * (1 - smooth(1.2f, 2.35f, t)); });
  put(v, t0, gain * 0.05f, 0, 0.1f);
}

// ------------------------------------------------------------------ score

static void drum(double t0, float f, float dec, float gain, float pan, float skin, float send, uint32_t seed) {
  Rng r(seed);
  Osc a, b;
  SVF nf, tone;
  nf.set(2400, 0.8f);
  tone.set(3500, 0.7f);
  auto v = gen(dec * 4.5f, [&](float t, int) {
    float bend = 1.0f + 0.9f * std::exp(-t / 0.028f);
    float body = a.run(f * bend) * envAD(t, 0.002f, dec) + 0.45f * b.run(f * 1.59f * bend) * envAD(t, 0.002f, dec * 0.4f);
    float slap = nf.bp(r.n()) * envAD(t, 0.001f, 0.018f) * skin;
    return tone.lp(std::tanh(body * 2.3f) * 0.8f + slap);
  });
  put(v, t0, gain, pan, send, true);
}
static uint32_t drumSeed = 900;
static void taiko(double t, float g, float pan = 0) { drum(t, 66, 0.22f, g * 0.62f, pan, 1.5f, 0.35f, drumSeed++); }
static void bigDrum(double t, float g) { drum(t, 43, 0.55f, g * 0.9f, 0, 1.2f, 0.5f, drumSeed++); }
static void tom(double t, float f, float g, float pan) { drum(t, f, 0.12f, g * 0.45f, pan, 1.0f, 0.3f, drumSeed++); }
static void clack(double t, float g, float pan) {
  noiseSweep(t, 0.12f, 2100, 1700, 2.5f, 1, 0.001f, 0.022f, g * 0.55f, pan, 0.35f, drumSeed++, true);
}
static void shaker(double t, float g, float pan) {
  noiseSweep(t, 0.07f, 7500, 7000, 0.9f, 2, 0.006f, 0.014f, g * 0.16f, pan, 0.2f, drumSeed++, true);
}
static void heartbeat(double t, float g) {
  drum(t, 52, 0.09f, g * 0.75f, 0, 0.2f, 0.25f, drumSeed++);
  drum(t + 0.19, 47, 0.12f, g * 0.55f, 0, 0.2f, 0.25f, drumSeed++);
}

static void brass(double t0, float dur, std::vector<float> notes, float gain, float bright = 1.0f) {
  for (size_t k = 0; k < notes.size(); k++) {
    float f = mtof(notes[k]);
    Saw a, b, c;
    SVF lp;
    auto v = gen(dur + 0.25f, [&](float t, int i) {
      float env = smooth(0.0f, 0.07f, t) * (1.0f - smooth(dur - 0.08f, dur + 0.22f, t));
      if ((i & 31) == 0) lp.set((260 + 2400 * smooth(0.0f, 0.12f, t) * (0.55f + 0.45f * std::exp(-t / 0.5f))) * bright, 0.9f);
      float s = a.run(f) + b.run(f * 1.006f) + c.run(f * 0.994f);
      return std::tanh(lp.lp(s) * 0.75f) * env;
    });
    put(v, t0, gain * 0.2f, (k % 2 ? 0.35f : -0.35f) * (k > 0), 0.45f, true);
  }
}

static void choir(double t0, float dur, std::vector<float> notes, float gain, float att = 0.35f) {
  for (size_t k = 0; k < notes.size(); k++)
    for (int part = 0; part < 2; part++) {
      float f = mtof(notes[k]);
      Rng r(uint32_t(t0 * 100) + uint32_t(k) * 7 + part);
      Saw a, b;
      SVF f1, f2, f3;
      f1.set(720, 7); f2.set(1150, 8); f3.set(2850, 9);
      float vr = r.f(4.6f, 5.8f), vp = r.f(0, TAU), det = part ? 1.004f : 0.996f;
      auto v = gen(dur + 0.6f, [&](float t, int) {
        float vib = 1.0f + 0.008f * std::sin(TAU * vr * t + vp);
        float s = a.run(f * det * vib) * 0.7f + b.run(f * det * vib * 1.003f) * 0.5f + r.n() * 0.12f;
        float y = f1.bp(s) + f2.bp(s) * 0.7f + f3.bp(s) * 0.3f;
        return y * smooth(0.0f, att, t) * (1.0f - smooth(dur - 0.15f, dur + 0.55f, t));
      });
      put(v, t0, gain * 0.2f, part ? 0.6f : -0.6f, 0.7f, true);
    }
}

static void stab(double t0, float note, float gain, float pan, float dec = 0.09f) {
  Saw a, b;
  SVF lp;
  float f = mtof(note);
  auto v = gen(dec * 4.0f, [&](float t, int i) {
    if ((i & 31) == 0) lp.set(600 + 3200 * std::exp(-t / 0.06f), 1.1f);
    return lp.lp(a.run(f) + b.run(f * 1.008f)) * 0.6f * envAD(t, 0.006f, dec);
  });
  put(v, t0, gain * 0.36f, pan, 0.3f, true);
}

static void drone(double t0, float dur, float note, float gain, float att = 0.8f) {
  Saw a, b;
  Osc s;
  SVF lp;
  float f = mtof(note);
  lp.set(260, 0.8f);
  auto v = gen(dur, [&](float t, int i) {
    if ((i & 63) == 0) lp.set(220 + 90 * std::sin(TAU * 0.23f * t), 1.0f);
    float y = lp.lp(a.run(f) + b.run(f * 1.007f)) * 0.5f + s.run(f * 0.5f) * 0.7f;
    return std::tanh(y * 1.2f) * smooth(0.0f, att, t) * (1.0f - smooth(dur - 0.4f, dur, t));
  });
  put(v, t0, gain * 0.2f, 0, 0.3f, true);
}

static void riser(double t0, float dur, float gain) {
  Rng r(uint32_t(t0 * 1000));
  SVF f;
  Saw a, b;
  auto v = gen(dur, [&](float t, int i) {
    float u = t / dur;
    if ((i & 31) == 0) f.set(expl(300, 5200, u), 1.6f);
    float s = a.run(expl(110, 660, u)) + b.run(expl(110, 660, u) * 1.012f);
    return (f.bp(r.n()) * 1.3f + f.lp(s) * 0.12f) * u * u;
  });
  put(v, t0, gain * 0.5f, 0, 0.4f, true);
}

// a bar-based war pattern between t0 and t1
static void warDrums(double t0, double t1, float bpm, float g0, float g1, float root, int level) {
  double e = 60.0 / bpm / 2.0;  // eighth note
  static const int osti[16] = {0, 0, 3, 0, 5, 0, 3, 2, 0, 0, 3, 0, 7, 6, 5, 3};
  static const int chords[4][3] = {{0, 7, 12}, {-4, 3, 8}, {-2, 5, 10}, {-5, 2, 7}};
  int n = int((t1 - t0) / e + 0.01);
  for (int i = 0; i < n; i++) {
    double t = t0 + i * e;
    float g = lerpf(g0, g1, float(i) / float(std::max(1, n - 1)));
    int s = i % 8;
    if (s == 0) { bigDrum(t, g * 0.85f); taiko(t, g); }
    if (s == 3 || s == 4) taiko(t, g * 0.85f, -0.25f);
    if (s == 6) taiko(t, g, 0.25f);
    if (s == 2 || s == 6) clack(t, g, 0.3f);
    if (s == 1 || s == 5 || s == 7) tom(t, s == 7 ? 98.0f : 128.0f, g * 0.8f, s == 5 ? 0.5f : -0.5f);
    if (level >= 2 && (s == 7 || s == 5)) tom(t + e * 0.5, 150, g * 0.65f, 0.55f);
    shaker(t, g * (s % 2 ? 0.7f : 1.0f), 0.45f);
    shaker(t + e * 0.5, g * 0.5f, -0.45f);
    stab(t, root + 12 + osti[i % 16], g * 0.75f, -0.3f);
    if (level >= 2) stab(t, root + 24 + osti[i % 16], g * 0.38f, 0.4f, 0.06f);
    if (s == 0) {
      const int* c = chords[(i / 8) % 4];
      brass(t, float(e) * 3.0f, {root + c[0], root + c[1], root + c[2]}, g * (level >= 2 ? 1.0f : 0.65f));
      drone(t, float(e) * 8.0f, root + c[0] - 12, g * 0.7f, 0.05f);
      if (level >= 3) choir(t, float(e) * 7.5f, {root + 24 + c[1], root + 24 + c[2]}, g * 0.8f, 0.12f);
    }
  }
}

static void roll(double t0, double t1, float e0, float e1, float g0, float g1) {
  double t = t0;
  int i = 0;
  while (t < t1) {
    float u = float((t - t0) / (t1 - t0));
    tom(t, i % 2 ? 105.0f : 140.0f, lerpf(g0, g1, u), i % 2 ? 0.35f : -0.35f);
    if (i % 4 == 0) taiko(t, lerpf(g0, g1, u) * 0.8f);
    t += lerpf(e0, e1, u);
    i++;
  }
}

static void score() {
  const float D2 = 38, D3 = 50;
  // the hydra rises
  bigDrum(12.8, 0.9f);
  drone(12.8, 4.5f, D2 - 12, 1.0f);
  brass(13.75, 1.7f, {D2, D2 + 7, D2 + 12, D2 + 15}, 1.0f, 0.7f);
  choir(13.75, 2.6f, {D3, D3 + 3, D3 + 7}, 0.7f);
  for (int i = 0; i < 5; i++) { taiko(13.75 + i * 0.66, 0.55f + 0.08f * i); tom(14.08 + i * 0.66, 98, 0.45f, 0.3f); }
  riser(15.9, 1.38f, 0.9f);
  // first strike, in slow motion
  bigDrum(17.35, 1.2f);
  choir(17.4, 2.2f, {D3 + 12, D3 + 15, D3 + 19}, 1.0f, 0.15f);
  heartbeat(17.95, 0.7f);
  heartbeat(18.85, 0.7f);
  heartbeat(19.7, 0.8f);
  // two heads grow back
  drone(19.9, 3.2f, D2 + 1, 0.9f);
  for (double t = 20.15; t < 22.9; t += 0.107) stab(t, D3 + (int((t - 20.15) / 0.107) % 2 ? 13 : 12), float(0.2 + 0.2 * (t - 20.15)), 0.35f, 0.05f);
  taiko(21.3, 0.9f); taiko(21.52, 1.0f);
  bigDrum(22.15, 1.1f);
  roll(22.4, 22.95, 0.1f, 0.055f, 0.4f, 1.0f);
  // the chase
  warDrums(23.0, 34.0, 144, 0.62f, 0.95f, D3, 1);
  choir(28.0, 5.8f, {D3 + 12, D3 + 19}, 0.6f, 1.2f);
  // venom
  bigDrum(34.1, 0.9f);
  drone(34.1, 4.6f, D2 - 2, 1.0f, 0.2f);
  riser(34.15, 1.2f, 0.8f);
  bigDrum(35.38, 1.1f);
  bigDrum(36.45, 1.2f);
  brass(36.45, 1.5f, {D2 - 2, D2 + 5, D2 + 10, D2 + 13}, 1.0f, 0.65f);
  choir(36.6, 1.8f, {D3 + 13, D3 + 18}, 0.8f);
  taiko(37.3, 0.7f); taiko(38.1, 0.8f);
  // three necks
  roll(38.6, 40.15, 0.22f, 0.07f, 0.35f, 1.0f);
  riser(38.5, 1.68f, 1.0f);
  brass(38.6, 1.55f, {D2 + 7, D2 + 14, D2 + 19}, 0.8f, 0.8f);
  bigDrum(40.2, 1.0f);
  bigDrum(41.0, 1.35f);
  choir(41.0, 0.9f, {D3 + 12, D3 + 18, D3 + 24}, 1.2f, 0.05f);
  brass(41.0, 0.8f, {D2, D2 + 6, D2 + 12}, 1.1f);
  // six grow back
  warDrums(41.75, 44.7, 126, 0.55f, 0.8f, D3 - 2, 1);
  roll(44.7, 46.5, 0.2f, 0.07f, 0.45f, 1.0f);
  riser(44.8, 1.75f, 1.0f);
  // the bite
  bigDrum(46.6, 1.4f);
  choir(46.75, 2.4f, {D3 + 12, D3 + 19, D3 + 27}, 1.1f, 0.4f);
  drone(46.7, 3.0f, D2 - 11, 1.0f);
  heartbeat(47.0, 0.8f);
  heartbeat(47.95, 0.75f);
  heartbeat(48.8, 0.75f);
  bigDrum(49.45, 1.3f);
  // dragged under: the heart slows and stops
  drone(49.7, 4.9f, D2 - 14, 1.2f, 0.4f);
  choir(50.2, 4.0f, {D3, D3 + 3}, 0.7f, 1.4f);
  heartbeat(50.2, 0.95f);
  heartbeat(51.35, 0.85f);
  heartbeat(52.75, 0.65f);
  heartbeat(54.05, 0.4f);
  // boiling
  const double hb[] = {57.35, 58.05, 58.55, 58.95, 59.22};
  for (int i = 0; i < 5; i++) heartbeat(hb[i], 0.5f + 0.14f * i);
  drone(57.0, 2.45f, D2 - 12, 1.1f, 1.8f);
  choir(57.6, 1.8f, {D3, D3 + 7, D3 + 12}, 0.9f, 1.6f);
  riser(57.8, 1.64f, 1.2f);
  // reborn
  bigDrum(59.45, 1.5f);
  brass(59.45, 0.65f, {D2, D2 + 7, D2 + 12, D2 + 16}, 1.2f);
  bigDrum(60.15, 1.5f);
  brass(60.15, 1.4f, {D2 + 12, D2 + 19, D2 + 24, D2 + 28}, 1.3f, 1.2f);
  choir(60.15, 1.5f, {D3 + 12, D3 + 16, D3 + 19}, 1.4f, 0.08f);
  warDrums(61.35, 64.18, 150, 0.72f, 0.9f, D3, 2);
  bigDrum(64.2, 1.4f);
  drone(64.2, 1.0f, D2 - 13, 1.2f, 0.05f);
  heartbeat(64.55, 0.8f);
  riser(64.5, 0.68f, 1.0f);
  bigDrum(65.18, 1.5f);
  warDrums(65.2, 69.84, 160, 0.82f, 0.95f, D3 + 2, 2);
  roll(69.45, 69.85, 0.07f, 0.05f, 0.8f, 1.0f);
  bigDrum(69.86, 1.4f);
  riser(69.86, 0.24f, 0.9f);
  bigDrum(70.1, 1.6f);
  warDrums(70.1, 71.49, 172, 0.9f, 0.95f, D3 + 3, 3);
  warDrums(71.5, 74.99, 176, 0.92f, 1.05f, D3 + 5, 3);
  roll(75.0, 76.1, 0.12f, 0.038f, 0.6f, 1.15f);
  riser(74.9, 1.25f, 1.3f);
  brass(75.0, 1.1f, {D2 + 7, D2 + 14, D2 + 19, D2 + 23}, 1.1f);
  choir(75.0, 1.1f, {D3 + 19, D3 + 23, D3 + 26}, 1.2f, 0.5f);
  // head on
  bigDrum(76.2, 1.8f);
  bigDrum(76.26, 1.2f);
  brass(76.2, 1.35f, {D2 - 12, D2, D2 + 7, D2 + 12, D2 + 15, D2 + 24}, 1.5f, 1.3f);
  choir(76.2, 1.35f, {D3 + 12, D3 + 15, D3 + 19, D3 + 24}, 1.6f, 0.04f);
  bigDrum(76.5, 1.4f);
  drone(76.2, 2.7f, D2 - 12, 1.3f, 0.05f);
  choir(77.55, 1.3f, {D3 + 24, D3 + 31}, 1.2f, 1.1f);
  // the supernova
  bigDrum(79.05, 1.8f);
  choir(79.05, 1.5f, {D3 + 12, D3 + 16, D3 + 19, D3 + 26}, 1.0f, 0.03f);
}

// ------------------------------------------------------------------ beds

static void beds() {
  // the firefly: soft glassy partials, identical in level at both ends so the film loops
  for (int part = 0; part < 2; part++) {
    double t0 = part ? 85.0 : 0.0;
    float len = part ? 5.0f : 7.0f;
    Osc a, b, c;
    auto v = gen(len, [&](float t, int) {
      float T = float(t0) + t;
      float lvl = part ? smooth(86.0f, 88.4f, T) : 1.0f - smooth(3.5f, 6.8f, T);
      float trem = 0.55f + 0.45f * std::sin(TAU * 0.7f * T) * std::sin(TAU * 0.3f * T);
      float flick = 0.7f + 0.3f * std::sin(TAU * 9.0f * T);
      return (a.run(2093) * 0.6f + b.run(2637) * 0.35f * flick + c.run(3951) * 0.18f * trem) * trem * lvl;
    });
    put(v, t0, 0.012f, 0.1f, 0.8f);
    // still water, barely there
    Rng r(77 + part);
    SVF lp;
    lp.set(520, 0.7f);
    auto w = gen(len, [&](float t, int) {
      float T = float(t0) + t;
      float lvl = part ? smooth(85.5f, 88.5f, T) : 1.0f - smooth(5.0f, 6.8f, T);
      return lp.lp(r.n()) * lvl * (0.6f + 0.4f * std::sin(TAU * 0.4f * T));
    });
    put(w, t0, 0.012f, -0.15f, 0.3f);
  }
  // night wind over the swamp
  auto wind = [](double t0, double t1, float gain, uint32_t seed) {
    for (int ch = 0; ch < 2; ch++) {
      Rng r(seed + ch);
      SVF f;
      auto v = gen(float(t1 - t0), [&](float t, int i) {
        if ((i & 255) == 0) f.set(330 + 170 * std::sin(0.5f * t + ch * 2.0f) + 80 * std::sin(1.7f * t), 1.2f);
        return f.bp(r.n()) * smooth(0.0f, 1.5f, t);
      });
      put(v, t0, gain, ch ? 0.8f : -0.8f, 0.2f);
    }
  };
  wind(7.0, 54.5, 0.07f, 31);
  wind(59.4, 79.0, 0.12f, 41);
  // the phoenix burns: a bed of fire whenever it is in the air
  auto fireBed = [](double t0, double t1, float gain, uint32_t seed) {
    Rng r(seed);
    SVF lp, c;
    lp.set(480, 0.7f);
    c.set(2600, 0.9f);
    auto v = gen(float(t1 - t0), [&](float t, int) {
      float click = r.f() < 0.0016f ? r.n() * 5.0f : 0.0f;
      float flutter = 0.75f + 0.25f * std::sin(TAU * 11.0f * t) * std::sin(TAU * 2.3f * t);
      float env = smooth(0.0f, 0.5f, t) * (1.0f - smooth(float(t1 - t0) - 0.4f, float(t1 - t0), t));
      return (lp.lp(r.n()) * flutter + c.bp(click)) * env;
    });
    put(v, t0, gain, 0, 0.2f);
  };
  fireBed(11.4, 49.5, 0.11f, 5);
  fireBed(59.45, 79.0, 0.2f, 6);
  // more heads, more voices: a growing chorus behind everything
  struct Seg { double a, b; float rate, gain; };
  const Seg segs[] = {{14.8, 23.0, 0.45f, 0.10f}, {23.0, 41.0, 0.7f, 0.11f},  {42.3, 49.0, 1.5f, 0.13f}, {60.6, 66.0, 2.2f, 0.14f},
                      {66.0, 70.0, 3.2f, 0.15f},  {70.6, 76.1, 6.0f, 0.15f},  {76.2, 78.8, 7.0f, 0.15f}};
  Rng r(4242);
  for (const Seg& s : segs)
    for (double t = s.a; t < s.b; t += (0.4 + 1.2 * r.f()) / s.rate)
      roar(t, r.f(0.6f, 1.3f), r.f(42.0f, 118.0f), s.gain * r.f(0.6f, 1.2f), r.n() * 0.85f, r.f(900, 2600), 0.7f, r.next());
}

// ------------------------------------------------------------------ cues

struct Cue { double t; std::string name; float gain, pan, param; };

static void play(const std::vector<Cue>& cues) {
  std::vector<double> splashes, bigs, hisses, sq;
  auto crowded = [](std::vector<double>& v, double t, double window, int limit) {
    int n = 0;
    for (int i = int(v.size()) - 1; i >= 0 && t - v[i] < window; i--) n++;
    if (n >= limit) return -1;
    v.push_back(t);
    return n;
  };
  uint32_t seed = 100;
  for (const Cue& c : cues) {
    seed += 17;
    Rng r(seed);
    double t = c.t;
    float g = c.gain, p = c.pan, q = c.param;
    const std::string& n = c.name;
    if (t > 81.0 && n != "mud" && n != "blink") continue;
    if (n == "splash") {
      int k = crowded(splashes, t, 0.12, 4);
      if (k >= 0) splash(t, q, g * 0.55f / std::sqrt(1.0f + k), p, seed);
    } else if (n == "splash_big") {
      int k = crowded(bigs, t, 0.2, 3);
      if (k >= 0) splashBig(t, q, g * 0.5f / std::sqrt(1.0f + k), p, seed);
    } else if (n == "hiss") {
      int k = crowded(hisses, t, 0.25, 2);
      if (k >= 0) hissSound(t, g * 0.13f, p, seed);
    } else if (n == "squelch") {
      int k = crowded(sq, t, 0.15, 3);
      if (k >= 0) squelch(t, g * 0.32f, p, seed);
    } else if (n == "roar") {
      float dur = clampf((q - 1.4f) / 10.0f, 0.65f, 1.5f);
      float f0 = 46.0f + 52.0f * r.f() * r.f();
      if (g > 1.1f) f0 = 44.0f + 12.0f * r.f();
      roar(t, dur * (g > 1.1f ? 1.35f : 1.1f), f0, g * 0.42f, p, 5200, 0.45f, seed);
      if (g > 1.1f) roar(t + 0.03, dur * 1.2f, f0 * 1.49f, g * 0.2f, -p, 3800, 0.5f, seed + 3);
    } else if (n == "cry") {
      cry(t, q, g * 0.34f, p, seed);
      cry(t + 0.05, q * 0.752f, g * 0.12f, -0.4f, seed + 1);
    } else if (n == "wing") {
      wing(t, q, g * 0.42f, p, seed);
    } else if (n == "thunder") {
      thunder(t, g * 0.55f, q, seed);
    } else if (n == "rumble") {
      float dur = q;
      Osc a, b, d;
      Rng nr(seed);
      SVF lp;
      lp.set(110, 0.8f);
      auto v = gen(dur + 0.6f, [&](float tt, int) {
        float env = smooth(0.0f, dur * 0.7f, tt) * (1.0f - smooth(dur * 0.8f, dur + 0.55f, tt));
        return std::tanh((a.run(31) + b.run(37.5f) * 0.8f + d.run(62) * 0.35f + lp.lp(nr.n()) * 2.5f) * 1.5f) * env;
      });
      put(v, t, g * 0.3f, 0, 0.25f);
      bubbles(t + 1.0, dur - 1.0f, 26, 180, 600, 0.05f, 1.6f, 0.5f, seed + 2);
    } else if (n == "swell") {
      Rng nr(seed);
      SVF hp;
      hp.set(2400, 0.7f);
      float dur = q;
      auto v = gen(dur, [&](float tt, int) { float u = tt / dur; return hp.hp(nr.n()) * u * u * u; });
      put(v, t, g * 0.2f, 0, 0.4f);
      shimmerChord(t, dur + 0.4f, 62, g * 0.07f, dur / 7.0f, 0.7f);
    } else if (n == "meteor") {
      float dur = 3.7f;
      Rng nr(seed);
      SVF f, lp;
      Osc w;
      lp.set(380, 0.8f);
      auto v = gen(dur, [&](float tt, int i) {
        float u = tt / dur;
        if ((i & 31) == 0) f.set(expl(260, 3600, u * u), 1.3f);
        float env = u * u * u;
        float whistle = w.run(expl(2600, 420, u) * (1 + 0.01f * std::sin(60 * tt))) * 0.14f;
        return (f.bp(nr.n()) * 1.8f + lp.lp(nr.n()) * 1.6f + whistle) * env;
      });
      put(v, t, g * 0.75f, 0.15f, 0.3f);
    } else if (n == "boom") {
      boom(t, g * 0.75f, seed);
    } else if (n == "surge") {
      noiseSweep(t, q + 0.9f, 260, 2400, 0.8f, 0, q * 0.55f, 0.4f, g * 0.55f, p, 0.35f, seed);
      subDrop(t + q * 0.3, 52, 34, 0.5f, 0.6f, 2.0f, g * 0.4f, 0.2f);
    } else if (n == "bats") {
      grains(t, 1.8f, 120, 2200, 5200, 0.003f, 0.009f, g * 0.5f, p, 0.5f, 0.4f, 1.0f, seed);
      for (int k = 0; k < 16; k++) {
        Osc o;
        float f0 = r.f(4800, 8200);
        auto v = gen(0.07f, [&](float tt, int) { return o.run(f0 * (1.0f - 3.0f * tt)) * std::sin(PI * tt / 0.07f); });
        put(v, t + r.f(0, 1.6f), g * 0.09f, p + r.n() * 0.6f, 0.5f);
      }
    } else if (n == "caw") {
      for (int k = 0; k < 3; k++) {
        Saw s;
        SVF f1, f2;
        f1.set(1250, 5); f2.set(2500, 6);
        float f0 = r.f(520, 640);
        auto v = gen(0.24f, [&](float tt, int) {
          float x = s.run(f0 * (1.0f - 0.5f * tt)) * (0.6f + 0.4f * std::sin(TAU * 55 * tt));
          return std::tanh((f1.bp(x) + f2.bp(x) * 0.7f) * 3.0f) * std::sin(PI * tt / 0.24f);
        });
        put(v, t + k * 0.34, g * 0.2f * (1.0f - 0.2f * k), p, 0.8f);
      }
    } else if (n == "slice") {
      static const float fr[] = {3120, 4710, 6330, 7900};
      noiseSweep(t, 0.3f, 3000, 9000, 1.0f, 2, 0.002f, 0.05f, g * 0.45f, p, 0.4f, seed);
      ring(t, fr, 4, 0.18f, g * 0.18f, p, 0.5f, seed + 1);
      grains(t + 0.05f, 0.9f, 60, 2500, 8000, 0.002f, 0.008f, g * 0.28f, p, 0.3f, 0.2f, 1.3f, seed + 2);
    } else if (n == "hit") {
      hitSound(t, g * 0.7f, seed);
    } else if (n == "grow") {
      for (int k = 0; k < 7; k++) squelch(t + k * 0.2 + r.f(0, 0.1f), g * r.f(0.25f, 0.45f), p + r.n() * 0.3f, seed + k);
      grains(t + 0.1f, 1.4f, 22, 700, 2600, 0.004f, 0.014f, g * 0.55f, p, 0.2f, 0.2f, 1.0f, seed + 9);
      Saw s;
      SVF lp;
      Rng nr(seed + 11);
      lp.set(620, 2.5f);
      auto v = gen(1.6f, [&](float tt, int) {
        float x = s.run(52 + 55 * tt / 1.6f + 6 * std::sin(21 * tt)) + nr.n() * 0.2f;
        return std::tanh(lp.lp(x) * 1.6f) * smooth(0.0f, 0.3f, tt) * (1 - smooth(1.2f, 1.6f, tt));
      });
      put(v, t, g * 0.24f, p, 0.35f);
    } else if (n == "snap") {
      // a rope bridge parting: two whip cracks, then the timber and the ropes
      static const float fr[] = {118, 251, 402};
      noiseSweep(t, 0.15f, 7000, 2500, 0.7f, 1, 0.0006f, 0.018f, g * 0.9f, p, 0.5f, seed);
      noiseSweep(t + 0.13, 0.15f, 6000, 2000, 0.7f, 1, 0.0006f, 0.02f, g * 0.7f, p, 0.5f, seed + 1);
      ring(t, fr, 3, 0.28f, g * 0.3f, p, 0.5f, seed + 2);
      grains(t + 0.1f, 1.3f, 44, 300, 2200, 0.008f, 0.04f, g * 0.45f, p, 0.4f, 0.35f, 1.5f, seed + 3);
    } else if (n == "chase") {
      // the score handles the chase
    } else if (n == "crack") {
      crackSound(t, g * 0.55f, p, seed);
    } else if (n == "rubble") {
      rubble(t, std::max(q, 1.0f), g * 0.55f, p, seed);
    } else if (n == "gather") {
      bubbles(t, q, int(55 * q), 150, 700, g * 0.14f, 1.8f, 0.4f, seed);
      noiseSweep(t, q, 200, 1500, 2.0f, 1, q * 0.9f, 0.1f, g * 0.3f, 0, 0.3f, seed + 1);
    } else if (n == "spit") {
      noiseSweep(t, q, 2400, 500, 1.4f, 1, 0.03f, q * 0.4f, g * 0.55f, p, 0.35f, seed);
      bubbles(t, q * 0.8f, 40, 200, 900, g * 0.16f, 1.0f, 0.3f, seed + 1);
      for (int k = 0; k < 4; k++) squelch(t + k * 0.16, g * 0.25f, p, seed + 3 + k);
    } else if (n == "melt") {
      noiseSweep(t, q + 1.2f, 5600, 3400, 0.8f, 2, 0.05f, q * 0.5f, g * 0.2f, p, 0.3f, seed);
      grains(t, q + 0.6f, 190, 1500, 7000, 0.002f, 0.012f, g * 0.3f, p, 0.4f, 0.3f, 1.3f, seed + 1);
      bubbles(t + 0.1f, q, 60, 250, 900, g * 0.1f, 1.0f, 0.3f, seed + 2);
      hitSound(t, g * 0.6f, seed + 3);
      rubble(t + 0.8, 1.6f, g * 0.3f, p, seed + 4);
    } else if (n == "slash") {
      fireRush(t - 0.1, 1.4f, 1500, g * 0.6f, p, seed);
    } else if (n == "bite") {
      subDrop(t, 150, 34, 0.06f, 0.45f, 2.6f, g * 0.55f, 0.35f);
      grains(t, 0.28f, 55, 600, 3800, 0.004f, 0.022f, g * 0.5f, p, 0.3f, 0.35f, 1.8f, seed);
      squelch(t + 0.05, g * 0.45f, p, seed + 1);
      squelch(t + 0.22, g * 0.35f, p, seed + 2);
    } else if (n == "plunge") {
      splashBig(t, 18, g * 0.6f, p, seed);
      subDrop(t, 90, 24, 0.3f, 0.7f, 2.0f, g * 0.55f, 0.3f);
      bubbles(t + 0.2f, 1.4f, 120, 220, 1400, g * 0.1f, 1.0f, 0.4f, seed + 1);
    } else if (n == "underwater") {
      bubbles(t, q * 0.9f, 150, 170, 1100, 0.1f, 0.8f, 0.5f, seed);
      noiseSweep(t, q, 300, 160, 0.8f, 0, 0.3f, q * 0.8f, 0.5f, 0, 0.3f, seed + 1);
    } else if (n == "drownroar") {
      roar(t, q, 36, g * 0.7f, p, 420, 0.8f, seed);
      roar(t + 0.9, q * 0.8f, 50, g * 0.4f, -0.4f, 360, 0.8f, seed + 1);
    } else if (n == "silence") {
    } else if (n == "boil") {
      bubbles(t, q, 420, 130, 800, 0.11f, 2.4f, 0.35f, seed);
      noiseSweep(t, q + 0.1f, 90, 900, 0.9f, 0, q, 0.1f, g * 0.55f, 0, 0.3f, seed + 1);
      noiseSweep(t + 0.8, q - 0.7f, 2500, 7000, 0.8f, 1, q - 0.8f, 0.1f, g * 0.25f, 0, 0.3f, seed + 2);
    } else if (n == "erupt") {
      boom(t, g * 0.7f, seed);
      splashBig(t, 18, g * 0.55f, -0.3f, seed + 1);
      splashBig(t + 0.1, 16, g * 0.45f, 0.35f, seed + 2);
      fireRush(t, 2.6f, 900, g * 0.5f, 0, seed + 3);
      shimmerChord(t + 0.2, 2.4f, 62, g * 0.09f, 0.07f, 0.8f);
    } else if (n == "rebirth") {
      boom(t, g * 0.6f, seed);
      fireRush(t - 0.25, 2.0f, 1200, g * 0.55f, 0, seed + 1);
      shimmerChord(t, 2.2f, 62 + q, g * 0.12f, 0.06f, 0.8f);
    } else if (n == "death") {
      Saw a, b;
      SVF lp;
      auto v = gen(1.0f, [&](float tt, int i) {
        float u = tt;
        if ((i & 31) == 0) lp.set(expl(3000, 120, u), 1.4f);
        float f = expl(330, 42, u);
        return lp.lp(a.run(f) + b.run(f * 1.03f)) * 0.7f * (1 - smooth(0.7f, 1.0f, u));
      });
      put(v, t, g * 0.35f, 0, 0.5f);
      squelch(t, g * 0.4f, 0, seed);
    } else if (n == "wrench") {
      metalGroan(t, 1.15f, g * 0.5f, seed);
      splashBig(t + 0.5, 14, g * 0.4f, p, seed + 1);
      rubble(t, 1.4f, g * 0.4f, p, seed + 2);
    } else if (n == "whoosh") {
      fireRush(t - 0.12, 0.65f, 420, g * 0.9f, -0.3f, seed);
    } else if (n == "slam") {
      static const float fr[] = {196, 523, 877, 1329, 1987, 2790};
      boom(t, g * 0.72f, seed);
      ring(t, fr, 6, 0.7f, g * 0.2f, 0, 0.55f, seed + 1);
      rubble(t + 0.1, 1.8f, g * 0.45f, 0, seed + 2);
    } else if (n == "shatter") {
      boom(t, g * 0.55f, seed);
      grains(t, 0.5f, 90, 700, 6000, 0.004f, 0.03f, g * 0.4f, 0, 0.7f, 0.45f, 1.7f, seed + 1);
      rubble(t + 0.1, 2.2f, g * 0.55f, 0, seed + 2);
    } else if (n == "lightning") {
      noiseSweep(t, 0.2f, 12000, 8000, 0.5f, 0, 0.0006f, 0.03f, g * 0.8f, 0, 0.7f, seed);
      Rng nr(seed + 1);
      SVF hp;
      Saw buzz;
      hp.set(900, 0.7f);
      float am = 1;
      auto v = gen(0.75f, [&](float tt, int i) {
        if (i % 600 == 0) am = nr.f() < 0.4f ? 0.1f : nr.f(0.5f, 1.0f);
        return (hp.hp(nr.n()) + buzz.run(97) * 0.35f) * am * std::exp(-tt / 0.24f);
      });
      put(v, t, g * 0.35f, 0, 0.5f);
      thunder(t + 0.05, g * 0.45f, 0.5f, seed + 2);
      subDrop(t, 100, 30, 0.1f, 0.5f, 2.5f, g * 0.4f, 0.4f);
    } else if (n == "sprout") {
      for (int k = 0; k < 14; k++) squelch(t + r.f(0, 0.9f), g * r.f(0.15f, 0.3f), r.n() * 0.8f, seed + k);
      splashBig(t, 14, g * 0.4f, 0, seed + 20);
      grains(t, 1.0f, 40, 600, 2600, 0.004f, 0.016f, g * 0.35f, 0, 0.7f, 0.25f, 1.0f, seed + 21);
    } else if (n == "horde") {
      for (int k = 0; k < 26; k++)
        roar(t + r.f(0, q * 0.8f), r.f(0.8f, 1.5f), r.f(40, 130), g * r.f(0.07f, 0.15f), r.n() * 0.9f, r.f(1500, 4500), 0.6f, seed + k);
      roar(t, 2.2f, 41, g * 0.34f, -0.2f, 5000, 0.5f, seed + 40);
      roar(t + 1.2, 2.0f, 55, g * 0.28f, 0.3f, 4000, 0.5f, seed + 41);
    } else if (n == "clash") {
      static const float fr[] = {147, 311, 587, 1109, 1760};
      boom(t, g * 0.6f, seed);
      hitSound(t, g * 0.55f, seed + 1);
      ring(t, fr, 5, 0.6f, g * 0.13f, 0, 0.6f, seed + 2);
      fireRush(t, 1.6f, 1400, g * 0.4f, 0, seed + 3);
      roar(t, 1.3f, 44, g * 0.3f, 0, 5200, 0.6f, seed + 4);
      cry(t + 0.02, 0.5f, g * 0.2f, 0, seed + 5);
    } else if (n == "moonbreak") {
      boom(t, g * 0.5f, seed);
      subDrop(t, 60, 20, 0.6f, 0.9f, 2.0f, g * 0.35f, 0.4f);
      for (int k = 0; k < 70; k++) {
        float f = r.f(1500, 6800);
        float fr[] = {f, f * 1.47f};
        ring(t + std::pow(r.f(), 1.7f) * 1.6f, fr, 2, r.f(0.05f, 0.22f), g * 0.028f, r.n() * 0.9f, 0.8f, seed + k);
      }
    } else if (n == "implode") {
      float dur = 1.45f;
      Rng nr(seed);
      SVF f;
      Osc a, b;
      auto v = gen(dur, [&](float tt, int i) {
        float u = tt / dur;
        if ((i & 31) == 0) f.set(expl(150, 8000, u), 1.5f);
        float tone = a.run(expl(80, 2100, u * u)) * 0.35f + b.run(expl(120, 3150, u * u)) * 0.2f;
        return (f.bp(nr.n()) * 1.6f + tone) * u * u;
      });
      put(v, t, g * 0.4f, 0, 0.35f);
    } else if (n == "nova") {
      nova(t, g * 0.55f, seed);
    } else if (n == "aftermath") {
      // silence is the point
    } else if (n == "mud") {
      squelch(t, 0.075f, -0.1f, seed);
      bubbles(t + 0.15f, 0.7f, 6, 180, 420, 0.035f, 1.0f, 0.3f, seed + 1);
      squelch(t + 0.55, 0.045f, -0.1f, seed + 2);
    } else if (n == "blink") {
      for (int k = 0; k < 2; k++) {
        Osc o;
        float f0 = k ? 880.0f : 660.0f;
        auto v = gen(0.07f, [&](float tt, int) { return o.run(f0 * (1.0f + 6.0f * tt)) * std::sin(PI * tt / 0.07f); });
        put(v, t + k * 0.17, 0.05f, -0.08f, 0.5f);
      }
    } else {
      std::fprintf(stderr, "no sound for cue '%s'\n", n.c_str());
    }
  }
}

// ------------------------------------------------------------------ mix

static void reverb(const Stereo& in, Stereo& out, float t60, float damp, float level) {
  const int D[8] = {2039, 1877, 1759, 1623, 1493, 1361, 2243, 2399};
  std::vector<float> line[8];
  int idx[8] = {};
  float lp[8] = {}, g[8];
  for (int i = 0; i < 8; i++) {
    line[i].assign(D[i], 0.0f);
    g[i] = std::pow(10.0f, -3.0f * D[i] / (t60 * SR));
  }
  const int pre = SR / 40;
  for (int n = 0; n < N; n++) {
    float il = n >= pre ? in.l[n - pre] : 0, ir = n >= pre ? in.r[n - pre] : 0;
    float o[8], sum = 0;
    for (int i = 0; i < 8; i++) { o[i] = line[i][idx[i]]; sum += o[i]; }
    for (int i = 0; i < 8; i++) {
      float h = o[i] - 0.25f * sum;
      lp[i] += (h * g[i] - lp[i]) * (1.0f - damp);
      line[i][idx[i]] = lp[i] + (i & 1 ? ir : il) * 0.5f + 1e-18f;
      if (++idx[i] == D[i]) idx[i] = 0;
    }
    out.l[n] += (o[0] - o[2] + o[4] - o[6]) * level;
    out.r[n] += (o[1] - o[3] + o[5] - o[7]) * level;
  }
}

int main(int argc, char** argv) {
  if (argc < 3) {
    std::fprintf(stderr, "usage: synth <events.txt> <out.wav> [gain]\n");
    return 1;
  }
  float master = argc > 3 ? float(std::atof(argv[3])) : 1.0f;
  std::vector<Cue> cues;
  std::ifstream in(argv[1]);
  Cue c;
  while (in >> c.t >> c.name >> c.gain >> c.pan >> c.param) cues.push_back(c);
  if (cues.empty()) {
    std::fprintf(stderr, "no cues in %s\n", argv[1]);
    return 1;
  }
  std::stable_sort(cues.begin(), cues.end(), [](const Cue& a, const Cue& b) { return a.t < b.t; });

  chap = new Chapter[3];
  beds();
  play(cues);
  score();

  // big impacts duck the score for a moment so that they land
  std::vector<float> duck(N, 1.0f);
  for (const Cue& q : cues) {
    const std::string& n = q.name;
    if (n == "boom" || n == "hit" || n == "slam" || n == "erupt" || n == "bite" || n == "lightning" || n == "plunge" || n == "shatter") {
      long s = long(q.t * SR);
      for (long j = s; j < std::min<long>(N, s + SR); j++) duck[j] = std::min(duck[j], 1.0f - 0.38f * std::exp(-float(j - s) / (0.28f * SR)));
    }
  }

  Stereo mix;
  for (int k = 0; k < 3; k++) {
    Chapter& ch = chap[k];
    Stereo bus, send;
    for (int i = 0; i < N; i++) {
      float d = duck[i];
      bus.l[i] = ch.fx.l[i] + ch.mus.l[i] * d;
      bus.r[i] = ch.fx.r[i] + ch.mus.r[i] * d;
      send.l[i] = ch.fxSend.l[i] + ch.musSend.l[i] * d;
      send.r[i] = ch.fxSend.r[i] + ch.musSend.r[i] * d;
    }
    reverb(send, bus, k == 2 ? 1.4f : 2.7f, 0.45f, 0.2f);

    SVF fl, fr;
    float cutoff = 20000;
    for (int i = 0; i < N; i++) {
      float t = float(i) / SR;
      if ((i & 31) == 0) {
        cutoff = 20000;
        // under water the world goes dull; in slow motion it softens
        if (k == 0 && t > 49.42f) cutoff = t < 49.75f ? expl(20000, 850, (t - 49.42f) / 0.33f) : expl(850, 330, (t - 49.75f) / 4.7f);
        const float slow[][2] = {{17.55f, 18.4f}, {40.55f, 41.0f}, {46.8f, 48.5f}};
        for (auto& w : slow)
          if (t > w[0] - 0.1f && t < w[1] + 0.2f) {
            float m = smooth(w[0] - 0.1f, w[0] + 0.12f, t) * (1.0f - smooth(w[1] - 0.1f, w[1] + 0.2f, t));
            cutoff = std::min(cutoff, expl(20000, 2600, m));
          }
        fl.set(cutoff, 0.7f);
        fr.set(cutoff, 0.7f);
      }
      float l = fl.lp(bus.l[i]), r = fr.lp(bus.r[i]);
      if (cutoff >= 19000) { l = bus.l[i]; r = bus.r[i]; }
      float gate = 1.0f;
      if (k == 0) gate = 1.0f - smooth(54.4f, 54.55f, t);
      if (k == 1) {
        gate = smooth(56.98f, 57.05f, t);
        gate *= 1.0f - 0.93f * smooth(78.82f, 78.93f, t) * (1.0f - smooth(79.035f, 79.05f, t));  // breath held before the blast
        gate *= 1.0f - smooth(80.05f, 81.35f, t);
      }
      mix.l[i] += l * gate;
      mix.r[i] += r * gate;
    }
  }

  // master: low cut, glue compression, look-ahead limiter
  SVF hl, hr, sl, sr;
  hl.set(36, 0.7f);
  hr.set(36, 0.7f);
  sl.set(120, 0.6f);
  sr.set(120, 0.6f);
  // how loud each act is allowed to be: the fight must have somewhere to go
  const float dyn[][2] = {{0, 1.0f},     {10.8f, 1.0f},  {11.0f, 0.95f}, {12.5f, 0.68f}, {17.2f, 0.68f}, {17.35f, 0.9f},
                          {20.0f, 0.7f}, {34.0f, 0.72f}, {46.4f, 0.75f}, {46.6f, 0.9f},  {49.8f, 0.7f},  {54.4f, 0.34f},
                          {57.0f, 0.62f}, {59.4f, 0.8f}, {59.45f, 1.05f}, {69.8f, 1.05f}, {70.1f, 1.2f}, {76.1f, 1.25f},
                          {76.2f, 1.5f},  {79.0f, 1.3f}, {79.05f, 1.6f},  {90.0f, 1.0f}};
  const int dynCount = int(sizeof(dyn) / sizeof(dyn[0]));
  int seg = 0;
  for (int i = 0; i < N; i++) {
    float t = float(i) / SR;
    while (seg + 2 < dynCount && t >= dyn[seg + 1][0]) seg++;
    float level = lerpf(dyn[seg][1], dyn[seg + 1][1], sat((t - dyn[seg][0]) / (dyn[seg + 1][0] - dyn[seg][0])));
    float l = hl.hp(mix.l[i]), r = hr.hp(mix.r[i]);
    l -= 0.4f * sl.lp(l);  // tame the sub so phones and the limiter can cope
    r -= 0.4f * sr.lp(r);
    mix.l[i] = l * master * level;
    mix.r[i] = r * master * level;
  }
  float env = 0;
  for (int i = 0; i < N; i++) {
    float a = std::max(std::fabs(mix.l[i]), std::fabs(mix.r[i]));
    env += (a - env) * (a > env ? 0.004f : 0.00012f);
    float g = env > 0.28f ? std::pow(env / 0.28f, 1.0f / 2.4f - 1.0f) : 1.0f;
    mix.l[i] *= g;
    mix.r[i] *= g;
  }
  const int look = SR / 250;
  const float ceil = 0.89f;
  std::vector<float> need(N, 1.0f), gain(N, 1.0f);
  for (int i = 0; i < N; i++) {
    float a = std::max(std::fabs(mix.l[i]), std::fabs(mix.r[i]));
    need[i] = a > ceil ? ceil / a : 1.0f;
  }
  float cur = 1.0f;
  for (int i = 0; i < N; i++) {
    float m = 1.0f;
    for (int j = i; j < std::min(N, i + look); j++) m = std::min(m, need[j]);
    cur = m < cur ? cur + (m - cur) * 0.06f : cur + (m - cur) * 0.00025f;
    gain[i] = std::min(cur, need[i]);
  }
  for (int i = 0; i < N; i++) {
    float t = float(i) / SR;
    float mute = 1.0f;
    if (t >= 54.56f && t < 56.97f) mute = 0.0f;  // beat 9: nothing at all
    if (t >= 81.38f && t < 84.98f) mute = 0.0f;  // after the explosion: nothing at all
    mute *= std::min(1.0f, std::min(i / 480.0f, (N - 1 - i) / 480.0f));
    mix.l[i] *= gain[i] * mute;
    mix.r[i] *= gain[i] * mute;
  }

  // 24-bit PCM
  FILE* f = std::fopen(argv[2], "wb");
  if (!f) {
    std::perror(argv[2]);
    return 1;
  }
  auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); };
  auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
  uint32_t bytes = uint32_t(N) * 6;
  std::fwrite("RIFF", 1, 4, f); u32(36 + bytes); std::fwrite("WAVEfmt ", 1, 8, f);
  u32(16); u16(1); u16(2); u32(SR); u32(SR * 6); u16(6); u16(24);
  std::fwrite("data", 1, 4, f); u32(bytes);
  std::vector<unsigned char> out(size_t(N) * 6);
  for (int i = 0; i < N; i++)
    for (int ch = 0; ch < 2; ch++) {
      float x = clampf(ch ? mix.r[i] : mix.l[i], -1, 1);
      int32_t s = int32_t(std::lround(x * 8388607.0f));
      unsigned char* p = &out[size_t(i) * 6 + ch * 3];
      p[0] = s & 255; p[1] = (s >> 8) & 255; p[2] = (s >> 16) & 255;
    }
  std::fwrite(out.data(), 1, out.size(), f);
  std::fclose(f);
  std::printf("wrote %s (%zu cues)\n", argv[2], cues.size());
  return 0;
}
