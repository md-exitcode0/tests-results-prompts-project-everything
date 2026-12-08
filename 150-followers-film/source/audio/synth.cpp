// The soundtrack, synthesised from nothing. 128 bpm, D minor on the way up,
// D major when the aurora writes 150. Every hit is timed from timeline.h.
//   synth <cues.txt> <out.wav>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include "../src/timeline.h"

static constexpr int SR = 48000;
static constexpr double TAU = 6.283185307179586;
static const int N = int(DUR * SR);

struct Bus {
  std::vector<float> l, r;
  Bus() : l(N, 0.0f), r(N, 0.0f) {}
  void add(int i, float v, float pan) {  // pan -1..1, equal power
    if (i < 0 || i >= N) return;
    float a = (pan + 1) * 0.25f * float(TAU) * 0.5f;
    l[i] += v * std::cos(a) * 1.414f;
    r[i] += v * std::sin(a) * 1.414f;
  }
};
static Bus drums, music, fx, bells, rev;  // rev is the reverb send

static uint32_t gSeed = 0x1234567;
static float noise() {
  gSeed ^= gSeed << 13;
  gSeed ^= gSeed >> 17;
  gSeed ^= gSeed << 5;
  return float(gSeed >> 8) * (2.0f / 16777216.0f) - 1.0f;
}
static float frand() { return noise() * 0.5f + 0.5f; }
static float hz(float midi) { return 440.0f * std::pow(2.0f, (midi - 69) / 12.0f); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }

struct LP {
  float z = 0;
  float run(float x, float cutoff) {
    float a = 1 - std::exp(-float(TAU) * cutoff / SR);
    z += a * (x - z);
    return z;
  }
};
struct SVF {  // state variable filter, stable up to high cutoffs
  float low = 0, band = 0;
  void run(float x, float cutoff, float q) {
    float g = std::tan(float(TAU) * 0.5f * std::min(cutoff, SR * 0.45f) / SR);
    float k = 1.0f / q;
    float a1 = 1 / (1 + g * (g + k));
    float v1 = a1 * (band + g * (x - low));
    float v2 = low + g * v1;
    band = 2 * v1 - band;
    low = 2 * v2 - low;
    b = v1;
    l = v2;
    h = x - k * v1 - v2;
  }
  float l = 0, b = 0, h = 0;
};

// ---------------------------------------------------------------- instruments
static void kick(float t, float amp) {
  int i0 = int(t * SR);
  double ph = 0;
  for (int i = 0; i < int(0.45f * SR); i++) {
    float u = float(i) / SR;
    float f = 46 + 105 * std::exp(-u * 34);
    ph += TAU * f / SR;
    float v = float(std::sin(ph)) * std::exp(-u * 8.5f) + noise() * 0.25f * std::exp(-u * 300);
    drums.add(i0 + i, std::tanh(v * 1.7f) * amp * 0.62f, 0);
  }
}
static void clap(float t, float amp) {
  int i0 = int(t * SR);
  SVF f;
  for (int i = 0; i < int(0.35f * SR); i++) {
    float u = float(i) / SR;
    float env = (u < 0.03f ? std::exp(-std::fmod(u, 0.0097f) * 260) : std::exp(-(u - 0.03f) * 17));
    f.run(noise(), 1750, 1.4f);
    float v = f.b * env * amp * 0.7f;
    drums.add(i0 + i, v, 0.05f);
    rev.add(i0 + i, v * 0.35f, -0.05f);
  }
}
static void hat(float t, float amp, float pan, float decay = 55) {
  int i0 = int(t * SR);
  SVF f;
  for (int i = 0; i < int(0.12f * SR); i++) {
    float u = float(i) / SR;
    f.run(noise(), 8500, 0.8f);
    drums.add(i0 + i, f.h * std::exp(-u * decay) * amp * 0.34f, pan);
  }
}
static void tom(float t, float midi, float amp, float pan) {
  int i0 = int(t * SR);
  double ph = 0;
  for (int i = 0; i < int(0.5f * SR); i++) {
    float u = float(i) / SR;
    ph += TAU * hz(midi) * (1 + 0.5f * std::exp(-u * 25)) / SR;
    float v = (float(std::sin(ph)) + noise() * 0.12f * std::exp(-u * 40)) * std::exp(-u * 7.5f) * amp * 0.4f;
    drums.add(i0 + i, v, pan);
    rev.add(i0 + i, v * 0.3f, pan);
  }
}
static void crash(float t, float amp, float decay = 1.6f) {
  int i0 = int(t * SR);
  SVF a, b;
  for (int i = 0; i < int(3.2f * SR); i++) {
    float u = float(i) / SR;
    a.run(noise(), 6200, 0.7f);
    b.run(noise(), 3900, 2.0f);
    float env = std::exp(-u * decay) * clamp01(u * 220);
    float v = (a.h * 0.55f + b.b * 0.25f) * env * amp * 0.42f;
    fx.add(i0 + i, v, 0.45f * std::sin(u * 11.0f));
    rev.add(i0 + i, v * 0.35f, 0);
  }
}
static void boom(float t, float amp, float len = 2.4f) {
  int i0 = int(t * SR);
  double ph = 0;
  LP lp;
  for (int i = 0; i < int(len * SR); i++) {
    float u = float(i) / SR;
    float f = 31 + 52 * std::exp(-u * 5.0f);
    ph += TAU * f / SR;
    float v = float(std::sin(ph)) * std::exp(-u * 2.1f) * clamp01(u * 500);
    v += lp.run(noise(), 190) * std::exp(-u * 6) * 1.6f;
    v = std::tanh(v * 1.5f) * amp * 0.62f;
    fx.add(i0 + i, v, 0);
    rev.add(i0 + i, v * 0.18f, 0);
  }
}
// noise sweeping up (or down) into a hit
static void whoosh(float t0, float len, float f0, float f1, float amp, float panFrom, float panTo) {
  int i0 = int(t0 * SR), n = int(len * SR);
  SVF f;
  for (int i = 0; i < n; i++) {
    float u = float(i) / n;
    f.run(noise(), f0 * std::pow(f1 / f0, u), 2.4f);
    float env = std::pow(std::sin(float(TAU) * 0.5f * std::pow(u, 1.35f)), 2.0f);
    float v = f.b * env * amp * 0.55f;
    fx.add(i0 + i, v, panFrom + (panTo - panFrom) * u);
    rev.add(i0 + i, v * 0.3f, 0);
  }
}
// glassy FM bell: the voice of a lantern
static void bell(float t, float midi, float amp, float pan, float decay = 3.2f, float bright = 1.0f) {
  int i0 = int(t * SR);
  double c = 0, m = 0, m2 = 0, o = 0;
  float f = hz(midi);
  int n = int(std::min(3.0f, 6.0f / decay) * SR);
  for (int i = 0; i < n; i++) {
    float u = float(i) / SR;
    c += TAU * f / SR;
    m += TAU * f * 3.0017 / SR;
    m2 += TAU * f * 7.002 / SR;
    o += TAU * f * 2.0 / SR;
    float env = std::exp(-u * decay) * clamp01(u * 900);
    float idx = bright * (1.9f * std::exp(-u * 9) + 0.18f);
    float v = float(std::sin(c + idx * std::sin(m) + 0.35f * bright * std::exp(-u * 24) * std::sin(m2)));
    v += 0.22f * float(std::sin(o)) * std::exp(-u * 4);
    v *= env * amp * 0.19f;
    bells.add(i0 + i, v, pan);
    rev.add(i0 + i, v * 0.55f, -pan * 0.6f);
  }
}
static void pluck(float t, float midi, float amp, float pan, float cutoff) {
  int i0 = int(t * SR);
  float f = hz(midi);
  double a = frand(), b = frand();
  SVF s;
  for (int i = 0; i < int(0.5f * SR); i++) {
    float u = float(i) / SR;
    a += f * 1.0025 / SR;
    b += f * 0.9975 / SR;
    float saw = float((a - std::floor(a)) + (b - std::floor(b))) - 1.0f;
    s.run(saw, 260 + cutoff * std::exp(-u * 13), 1.6f);
    float v = s.l * std::exp(-u * 8.5f) * clamp01(u * 600) * amp * 0.22f;
    music.add(i0 + i, v, pan);
    rev.add(i0 + i, v * 0.4f, -pan);
  }
}
// wide detuned pad; vowel > 0 turns it into a choir
static void pad(float t, float len, const std::vector<int>& notes, float amp, float cutoff, float attack = 0.35f, float release = 0.6f, float vowel = 0) {
  int i0 = int(t * SR), n = int((len + release) * SR);
  for (size_t k = 0; k < notes.size(); k++) {
    for (int side = -1; side <= 1; side += 2) {
      double ph[3] = {frand(), frand(), frand()};
      const float det[3] = {0.9945f, 1.0f, 1.0062f};
      float f = hz(float(notes[k]));
      LP l1, l2;
      SVF f1, f2;
      for (int i = 0; i < n; i++) {
        float u = float(i) / SR;
        float env = clamp01(u / attack) * clamp01((len + release - u) / release);
        float vib = 1 + 0.0035f * vowel * std::sin(float(TAU) * (5.1f + 0.3f * k) * u + side);
        float x = 0;
        for (int v = 0; v < 3; v++) {
          ph[v] += f * det[v] * (1 + side * 0.0011f) * vib / SR;
          x += float(ph[v] - std::floor(ph[v])) * 2 - 1;
        }
        float c = cutoff * (1 + 0.25f * std::sin(u * 1.3f + k));
        float y = l2.run(l1.run(x / 3.0f, c), c);
        if (vowel > 0) {  // two formants of "ah"
          f1.run(x / 3.0f, 750, 6.0f);
          f2.run(x / 3.0f, 1150, 7.0f);
          y = y * (1 - 0.7f * vowel) + (f1.b + f2.b * 0.7f) * 0.30f * vowel;
        }
        float v = y * env * amp * 0.115f / std::sqrt(float(notes.size()) / 3.0f);
        music.add(i0 + i, v, side * 0.62f);
        rev.add(i0 + i, v * 0.45f, -side * 0.4f);
      }
    }
  }
}
static void bass(float t, float len, int midi, float amp) {
  int i0 = int(t * SR), n = int(len * SR);
  double a = 0, b = 0;
  LP lp;
  float f = hz(float(midi));
  for (int i = 0; i < n; i++) {
    float u = float(i) / SR;
    a += TAU * f / SR;
    b += f / SR;
    float saw = float(b - std::floor(b)) * 2 - 1;
    float v = float(std::sin(a)) * 0.85f + lp.run(saw, 320 + 500 * std::exp(-u * 14)) * 0.5f;
    float env = clamp01(u * 200) * clamp01((len - u) * 40) * (0.75f + 0.25f * std::exp(-u * 6));
    music.add(i0 + i, v * env * amp * 0.24f, 0);
  }
}
static void riser(float t0, float len, float amp) {
  int i0 = int(t0 * SR), n = int(len * SR);
  SVF f;
  double p1 = 0, p2 = 0;
  for (int i = 0; i < n; i++) {
    float u = float(i) / n;
    f.run(noise(), 300 * std::pow(30.0f, u), 3.0f);
    float freq = hz(50 + 36 * u * u);
    p1 += TAU * freq / SR;
    p2 += TAU * freq * 1.503 / SR;
    float trem = 0.65f + 0.35f * std::sin(float(TAU) * (4 + 20 * u) * u * len);
    float env = std::pow(u, 1.7f) * clamp01((1 - u) * 60);
    float v = (f.b * 0.55f + float(std::sin(p1) + 0.6 * std::sin(p2)) * 0.16f * trem) * env * amp * 0.5f;
    fx.add(i0 + i, v, 0.3f * std::sin(u * 40));
    rev.add(i0 + i, v * 0.4f, 0);
  }
}
// one boot in dry snow: a heel and toe of crackling grains
static void crunch(float t, float amp, float pan) {
  int i0 = int(t * SR);
  SVF f;
  LP body;
  float grain = 0;
  const float fade = std::exp(-1.0f / (0.0017f * SR));
  for (int i = 0; i < int(0.19f * SR); i++) {
    float u = float(i) / SR;
    if (frand() < 0.011f) grain = 0.35f + 0.65f * frand();
    grain *= fade;
    float heel = clamp01(u / 0.006f) * std::exp(-u * 34);
    float toe = u > 0.065f ? clamp01((u - 0.065f) / 0.008f) * std::exp(-(u - 0.065f) * 30) * 0.75f : 0.0f;
    f.run(noise(), 2900, 0.8f);
    float v = (f.b * (0.20f + 2.2f * grain) + body.run(noise(), 330) * 1.1f) * (heel + toe) * amp * 0.30f;
    fx.add(i0 + i, v, pan);
    rev.add(i0 + i, v * 0.12f, -pan);
  }
}
// wind over the ridge, and the fire
static void ambience() {
  LP w1, w2;
  SVF wh;
  for (int i = 0; i < N; i++) {
    float t = float(i) / SR;
    float gust = 0.6f + 0.4f * std::sin(t * 0.73f) * std::sin(t * 0.29f + 1.7f);
    float level = t < GROUPS[0].t0 ? 1.25f : t < GROUPS[FIRST_FIRE].t0 ? 0.55f : t < T_LIFT ? 0.36f : t < T_HERO ? 0.40f : t < T_CARD ? 0.36f : 1.0f;
    for (int g = 0; g < NGROUPS; g++)  // a gust rushes past with every whip of the camera
      if (isWhip(g)) {
        float d = (t - (GROUPS[g].t0 - 0.08f)) / 0.22f;
        level += 1.4f * std::exp(-d * d);
      }
    level *= clamp01(t * 2.5f) * clamp01((DUR - t) / 1.2f);
    float n = w2.run(w1.run(noise(), 520), 900);
    wh.run(noise(), 600 + 340 * gust, 5.0f);
    float v = (n * 0.34f + wh.b * 0.030f) * gust * level * 0.5f;
    fx.add(i, v, -0.35f * std::sin(t * 0.41f));
    fx.add(i, v * 0.4f, 0.6f);
  }
  // crackle: sparse, snappy
  float t = 0;
  while (t < DUR) {
    t += 0.012f + frand() * frand() * 0.19f;
    float near = t < GROUPS[0].t0 ? 0.35f : t < GROUPS[FIRST_FIRE].t0 - 0.3f ? 0.09f + 0.004f * t : t < T_LIFT ? 1.35f : t < T_CARD ? 0.25f : 0.8f;
    near *= clamp01((DUR - t) / 1.0f);
    int i0 = int(t * SR);
    SVF f;
    float cf = 900 + frand() * 3600, a = std::pow(frand(), 3.0f) * near, pan = noise() * 0.45f;
    for (int i = 0; i < int(0.018f * SR); i++) {
      f.run(noise(), cf, 2.5f);
      fx.add(i0 + i, f.b * std::exp(-float(i) / SR * 330) * a * 0.55f, pan);
    }
  }
}

// ---------------------------------------------------------------- reverb (8 line feedback network)
static void reverb(Bus& out, float wet) {
  const int len[8] = {1537, 1823, 2111, 2377, 2713, 3011, 3343, 3677};
  std::vector<float> line[8];
  int pos[8] = {};
  float damp[8] = {};
  for (int k = 0; k < 8; k++) line[k].assign(len[k], 0.0f);
  std::vector<float> pre(int(0.022f * SR), 0.0f), preR(pre.size(), 0.0f);
  size_t pp = 0;
  for (int i = 0; i < N; i++) {
    float inL = pre[pp], inR = preR[pp];
    pre[pp] = rev.l[i];
    preR[pp] = rev.r[i];
    pp = (pp + 1) % pre.size();
    float o[8], sum = 0;
    for (int k = 0; k < 8; k++) {
      o[k] = line[k][pos[k]];
      sum += o[k];
    }
    for (int k = 0; k < 8; k++) {
      float v = o[k] - sum * 0.25f;  // householder
      damp[k] += 0.42f * (v - damp[k]);
      line[k][pos[k]] = damp[k] * 0.855f + (k % 2 ? inR : inL) * 0.35f;
      pos[k] = (pos[k] + 1) % len[k];
    }
    out.l[i] += (o[0] - o[2] + o[4] - o[6]) * wet;
    out.r[i] += (o[1] - o[3] + o[5] - o[7]) * wet;
  }
}

// ---------------------------------------------------------------- the score
int main(int argc, char** argv) {
  if (argc < 3) {
    fprintf(stderr, "usage: synth <cues.txt> <out.wav>\n");
    return 1;
  }
  std::vector<float> lamps;
  if (FILE* f = fopen(argv[1], "r")) {
    float t;
    while (fscanf(f, "%f", &t) == 1) lamps.push_back(t);
    fclose(f);
  }
  std::sort(lamps.begin(), lamps.end());
  std::vector<float> kicks;
  auto K = [&](float t, float a) {
    kick(t, a);
    kicks.push_back(t);
  };
  ambience();

  const int penta[] = {62, 65, 67, 69, 72, 74, 77, 79, 81, 84, 86, 89, 91, 93, 96};  // D minor pentatonic
  // ---- opening: the lamps switch on, a soft pad, one low heartbeat ----
  boom(0.02f, 0.42f, 1.8f);
  pad(0.0f, 2.7f, {38, 50, 57, 62, 65, 69}, 0.85f, 900, 0.5f, 0.5f);
  for (size_t i = 0; i < lamps.size(); i++) {
    float u = float(i) / lamps.size();
    int idx = std::min(14, int(u * 13) + int(i % 3));
    bell(lamps[i], float(penta[idx]), 0.13f + 0.10f * u, noise() * 0.7f, 11.0f, 0.55f);
  }
  bell(0.18f, 74, 0.55f, -0.2f, 2.0f);
  bell(0.42f, 81, 0.45f, 0.25f, 2.0f);
  whoosh(T_DIVE, GROUPS[0].t0 - T_DIVE + 0.1f, 250, 3600, 1.0f, -0.6f, 0.6f);
  const float g0 = GROUPS[0].t0, gLast = GROUPS[NGROUPS - 1].t0, B = BEAT;
  for (int i = 0; i < 4; i++) tom(g0 - (4 - i) * B / 4, 52.0f - i * 3, 0.35f + 0.15f * i, 0.4f - 0.25f * i);
  // boots in the snow, all the way up
  for (float t = 0.30f; t < g0 - 0.1f; t += B) crunch(t, 1.0f, int(t / B) % 2 ? 0.35f : -0.35f);
  {
    int i = 0;
    for (float t = g0 + B / 2; t < T_LIFT - 0.2f; t += B, i++)
      crunch(t + 0.012f * noise(), t < gLast ? 0.62f : 0.35f, i % 2 ? 0.45f : -0.45f);
  }

  // ---- the climb: one chord a bar, the band joins as we gain height ----
  struct Chord {
    int root;
    std::vector<int> notes;
  };
  const Chord Dm{38, {50, 57, 62, 65, 69}}, Bb{34, {50, 53, 58, 62, 65}}, F{41, {53, 57, 60, 65, 69}}, C{36, {52, 55, 60, 64, 67}}, Gm{31, {50, 55, 58, 62, 67}},
      A{33, {52, 57, 61, 64, 69}};
  struct Bar {
    float t, len;
    const Chord* c;
  };
  // one chord for every beat of the picture's story
  const Chord* prog[] = {&Dm, &Bb, &F, &C, &Gm, &Dm, &Bb, &F, &C, &Dm, &Gm, &A, &Dm, &Bb, &F, &Bb, &C, &A, &Dm};
  static_assert(sizeof(prog) / sizeof(prog[0]) == NGROUPS, "a chord for every group");
  for (int g = 0; g < NGROUPS; g++) {
    const Bar b{GROUPS[g].t0, GROUPS[g].dur, prog[g]};
    float lift = float(g) / (NGROUPS - 1);
    bool atFire = g >= FIRST_FIRE, last = g == NGROUPS - 1;
    pad(b.t, b.len - 0.05f, b.c->notes, last ? 1.3f : 0.60f + 0.35f * lift, 800 + 1500 * lift, last ? 0.05f : 0.10f, last ? 0.5f : 0.22f,
        last ? 0.40f : atFire ? 0.22f : 0.0f);
    // bass on the off-beats, then driving eighths
    for (int step = 0; step * B / 2 < b.len - 0.01f && !last; step++) {
      if (g < 2 && step % 2 == 0) continue;
      bass(b.t + step * B / 2, B / 2 - 0.02f, b.c->root + (step % 4 == 3 ? 12 : 0), 0.55f + 0.4f * lift);
    }
    if (last) bass(b.t, b.len - 0.1f, b.c->root, 1.0f);
    // arpeggio climbing, doubling its pace on the summit push
    float stepLen = (g >= FIRST_SOLO && !last) ? B / 4 : B / 2;
    for (int i = 0; i * stepLen < b.len - 0.01f; i++) {
      const std::vector<int>& n = b.c->notes;
      int note = n[i % n.size()] + 12 * (1 + (i / int(n.size())) % 2);
      pluck(b.t + i * stepLen, float(note), (last ? 0.5f : 0.30f + 0.28f * lift), (i % 2 ? 0.45f : -0.45f), 1400 + 4200 * lift);
    }
  }
  for (int beat = 0; g0 + beat * B < gLast - 0.01f; beat++) {
    float t = g0 + beat * B;
    K(t, beat < 6 ? 0.78f : 0.95f);
    if (t >= GROUPS[2].t0 && beat % 2 == 1) clap(t, t < GROUPS[FIRST_SOLO].t0 ? 0.55f : 0.78f);
    if (t >= GROUPS[1].t0) hat(t + B / 2, 0.72f, 0.25f);
    if (t >= GROUPS[4].t0) {
      hat(t + B / 4, 0.32f, -0.3f, 80);
      hat(t + 3 * B / 4, 0.32f, -0.3f, 80);
    }
  }
  // rank 1: the band stops, only the heart, bells and the fire
  K(gLast, 1.0f);
  K(gLast + 2 * B, 0.7f);
  K(gLast + 3 * B, 0.55f);
  K(gLast + 4 * B, 0.65f);

  // ---- every group lands on a hit, every lantern has its own note ----
  for (int g = 0; g < NGROUPS; g++) {
    const Group& G = GROUPS[g];
    float side = g % 2 ? 0.7f : -0.7f;
    if (isWhip(g)) whoosh(G.t0 - 0.34f, 0.46f, 220, 6800, 1.15f, side * 1.3f, -side);
    else whoosh(G.t0 - 0.24f, 0.31f, 500, 5200, 0.42f + 0.012f * g, side, -side * 0.45f);
    boom(G.t0, g >= FIRST_FIRE ? 0.48f : g >= FIRST_SOLO ? 0.34f : 0.24f, g >= FIRST_FIRE ? 1.2f : 0.6f);
    if (isWhip(g) || g == NGROUPS - 1) crash(G.t0, g == NGROUPS - 1 ? 0.9f : 0.52f);
    for (int j = 0; j < G.n; j++) {
      int rank = G.rank[j];
      int idx = std::clamp(int(std::lround((NVIP - rank) / float(NVIP - 1) * 11)) + 1, 0, 14);
      float pan = G.n == 1 ? 0.15f : -0.65f + 1.3f * j / (G.n - 1);
      float t = igniteTime(G, j) + 0.05f;
      bell(t, float(penta[idx]), 0.82f, pan, 4.0f);
      bell(t, float(penta[idx] - 12), 0.34f, pan, 3.2f, 0.4f);
    }
  }
  // from above: the whole ring lights up, one note per seat, then the chord of all twelve
  crash(GROUPS[RING_VIEW].t0, 0.55f);
  for (int r = INNER; r >= 1; r--) bell(ringLight(r) + 0.02f, float(penta[2 + INNER - r]), 0.34f + 0.02f * (INNER - r), std::sin(r * 1.7f) * 0.7f, 4.5f, 0.7f);
  {
    const int all[4] = {74, 77, 81, 86};
    for (int n = 0; n < 4; n++) bell(ringLight(1) + 0.22f + 0.02f * n, float(all[n]), 0.45f, -0.45f + 0.3f * n, 1.6f);
  }
  // the closest four get a whole chord
  const int topChord[4][4] = {{74, 77, 82, 86}, {76, 79, 84, 88}, {76, 81, 85, 88}, {74, 81, 86, 89}};
  for (int k = 0; k < 4; k++) {
    float t = GROUPS[NGROUPS - 4 + k].t0 + 0.09f;
    for (int n = 0; n < 4; n++) bell(t + 0.045f * n, float(topChord[k][n]), 0.5f + 0.08f * k, -0.45f + 0.3f * n, 1.9f);
  }
  // rank 1 sparkle run
  for (int i = 0; i < 12; i++) bell(gLast + 0.45f + i * 0.085f, float(penta[3 + i % 12]) + 12, 0.30f - 0.012f * i, std::sin(i * 1.9f) * 0.7f, 5.0f, 0.5f);
  for (int i = 0; i < 4; i++) tom(gLast - (4 - i) * B / 4, 50.0f - i * 2, 0.5f + 0.15f * i, -0.4f + 0.25f * i);

  // ---- lift off: breath in ----
  riser(T_LIFT - 0.55f, T_BOOM - T_LIFT + 0.50f, 1.2f);
  whoosh(T_LIFT - 0.15f, 1.0f, 200, 2400, 0.9f, 0, 0);
  pad(T_LIFT, T_BOOM - T_LIFT - 0.08f, {38, 50, 57, 62, 64, 69}, 0.75f, 1300, 0.5f, 0.12f);
  // the swell: a choir and strings that only ever get louder until the number lands
  pad(T_LIFT - 0.1f, T_BOOM - T_LIFT + 0.02f, {45, 57, 64, 69, 74, 76}, 1.45f, 3200, T_BOOM - T_LIFT, 0.08f, 0.6f);
  {
    float t = T_LIFT + 0.0f, gap = 0.25f;
    int i = 0;
    while (t < T_BOOM - 0.17f) {  // accelerating roll
      tom(t, 45.0f + 0.5f * i, 0.18f + 0.028f * i, i % 2 ? 0.3f : -0.3f);
      t += gap;
      gap = std::max(0.052f, gap * 0.86f);
      i++;
    }
  }
  for (int i = 0; i < 22; i++) bell(T_PEN0 + i * (T_PEN1 - T_PEN0) / 22.0f, float(penta[i % 15]) + (i > 14 ? 12 : 0), 0.18f + 0.012f * i, -0.6f + 1.2f * i / 21.0f, 8.0f, 0.6f);

  // ---- 150 ----
  boom(T_BOOM, 1.25f, 3.2f);
  K(T_BOOM, 1.2f);
  crash(T_BOOM, 1.35f, 1.1f);
  pad(T_BOOM, T_HERO - T_BOOM + 0.25f, {38, 50, 57, 62, 66, 69, 74, 78}, 1.65f, 3600, 0.02f, 0.6f, 0.65f);
  bass(T_BOOM, T_HERO - T_BOOM, 26 + 12, 1.0f);
  const int shine[] = {74, 78, 81, 86, 90, 93, 98};
  for (int i = 0; i < 7; i++) bell(T_BOOM + 0.03f * i, float(shine[i]), 0.55f, -0.75f + 0.25f * i, 1.3f);
  for (int i = 0; i < 10; i++) bell(T_BOOM + 0.45f + i * B / 4, float(shine[(i * 3) % 7]), 0.22f, std::sin(i * 2.3f) * 0.8f, 5.0f, 0.5f);

  // ---- the whole mountain: broad and warm, lanterns land from rank 1 outward ----
  const Chord D{38, {50, 57, 62, 66, 69}}, Acs{37, {52, 57, 61, 64, 69}}, Bm{35, {50, 54, 59, 62, 66}}, G{31, {50, 55, 59, 62, 67}};
  const Bar end[] = {{T_HERO, 2 * B, &D}, {T_HERO + 2 * B, 2 * B, &Acs}, {T_HERO + 4 * B, 1.5f * B, &Bm}, {T_HERO + 5.5f * B, 1.5f * B + 0.1f, &G}};
  for (const Bar& b : end) {
    pad(b.t, b.len, b.c->notes, 1.2f, 2800, 0.08f, 0.35f, 0.4f);
    bass(b.t, b.len - 0.05f, b.c->root, 0.95f);
    int i = 0;
    for (float t = b.t; t < b.t + b.len - 0.01f; t += B / 2, i++) pluck(t, float(b.c->notes[i % 5] + 24), 0.42f, i % 2 ? 0.5f : -0.5f, 4200);
  }
  for (int beat = 0; T_HERO + beat * B < T_CARD - 0.1f; beat++) {
    float t = T_HERO + beat * B;
    if (beat % 2 == 0) K(t, 0.9f);
    else clap(t, 0.65f);
    hat(t + B / 2, 0.55f, 0.25f);
  }
  crash(T_HERO + 0.1f, 0.5f);
  whoosh(T_HERO - 0.15f, 0.9f, 3500, 400, 0.7f, 0.5f, -0.5f);
  const int dmaj[] = {62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93, 95, 98};  // D major pentatonic
  for (int r = 1; r <= NVIP; r++) {
    int idx = std::clamp(15 - (r - 1) / 2, 0, 15);
    bell(ringTime(r) + 0.36f, float(dmaj[idx]), r == 1 ? 0.9f : 0.42f, std::sin(r * 2.1f) * 0.75f, r == 1 ? 1.8f : 5.0f, 0.8f);
  }
  // little melody over the final frame
  const int mn[] = {81, 83, 86, 85, 83, 81, 78};
  for (int i = 0; i < 7; i++) bell(T_RING + 0.95f + i * B * 0.75f, float(mn[i]), 0.55f, 0.1f, 2.4f, 0.7f);

  // ---- thank you ----
  boom(T_CARD, 0.45f, 1.8f);
  whoosh(T_CARD - 0.3f, 0.45f, 3000, 600, 0.45f, -0.4f, 0.4f);
  pad(T_CARD, DUR - T_CARD - 0.9f, {38, 50, 57, 62, 64, 66, 69}, 1.05f, 1700, 0.15f, 0.9f, 0.25f);
  const float ct[] = {T_CARD + 0.32f, T_CARD + 0.62f, T_CARD + 0.87f, T_CARD + 1.07f, T_CARD + 1.75f};
  const int cn[] = {74, 78, 81, 86, 90};
  for (int i = 0; i < 5; i++) bell(ct[i], float(cn[i]), i == 4 ? 0.45f : 0.65f, -0.4f + 0.2f * i, 1.5f, 0.75f);

  // ---------------------------------------------------------------- mix
  Bus master;
  reverb(master, 0.50f);
  std::sort(kicks.begin(), kicks.end());
  size_t kk = 0;
  float duck = 0;
  for (int i = 0; i < N; i++) {
    float t = float(i) / SR;
    while (kk < kicks.size() && kicks[kk] <= t) {
      duck = 1;
      kk++;
    }
    duck *= std::exp(-1.0f / (0.11f * SR));
    float g = 1 - 0.42f * duck;
    master.l[i] += drums.l[i] * 0.92f + music.l[i] * g + fx.l[i] * 0.9f + bells.l[i] * 1.05f;
    master.r[i] += drums.r[i] * 0.92f + music.r[i] * g + fx.r[i] * 0.9f + bells.r[i] * 1.05f;
  }
  // nothing below 34 Hz: no phone can play it and it eats the headroom
  {
    SVF a, b;
    for (int i = 0; i < N; i++) {
      a.run(master.l[i], 34.0f, 0.75f);
      b.run(master.r[i], 34.0f, 0.75f);
      master.l[i] = a.h;
      master.r[i] = b.h;
    }
  }
  // gentle bus compression, then a soft ceiling
  float env = 0;
  float peak = 1e-6f;
  for (int i = 0; i < N; i++) {
    float L = master.l[i], R = master.r[i];
    float p = std::max(std::fabs(L), std::fabs(R));
    float coef = p > env ? std::exp(-1.0f / (0.004f * SR)) : std::exp(-1.0f / (0.20f * SR));
    env = p + coef * (env - p);
    const float thr = 0.42f;
    float gain = env > thr ? std::pow(env / thr, -0.45f) : 1.0f;
    // the shape of the film: grow on the way up, hold back, then the hit
    struct Pt { float t, v; };
    static const Pt arc[] = {{0, 0.80f},          {g0 - 0.1f, 0.72f},  {g0, 0.62f},           {GROUPS[FIRST_SOLO].t0, 0.70f},
                             {gLast - 0.1f, 0.84f}, {gLast, 0.95f},      {T_LIFT, 0.80f},       {T_BOOM - 0.2f, 0.84f},
                             {T_BOOM - 0.01f, 1.30f}, {T_BOOM + 1.0f, 1.10f}, {T_HERO, 0.88f},  {T_CARD - 0.2f, 0.88f},
                             {T_CARD, 0.78f},       {DUR, 0.70f}};
    float t = float(i) / SR, level = arc[0].v;
    for (size_t k = 0; k + 1 < sizeof(arc) / sizeof(arc[0]); k++)
      if (t >= arc[k].t && t <= arc[k + 1].t) level = arc[k].v + (arc[k + 1].v - arc[k].v) * (t - arc[k].t) / std::max(1e-4f, arc[k + 1].t - arc[k].t);
    master.l[i] = std::tanh(L * gain * 1.25f) * level;
    master.r[i] = std::tanh(R * gain * 1.25f) * level;
    peak = std::max({peak, std::fabs(master.l[i]), std::fabs(master.r[i])});
  }
  float norm = 0.89f / peak;  // -1 dBFS
  FILE* f = fopen(argv[2], "wb");
  if (!f) return 1;
  uint32_t data = uint32_t(N) * 4, riff = 36 + data, sr = SR, br = SR * 4, fmtLen = 16;
  uint16_t pcm = 1, ch = 2, align = 4, bits = 16;
  fwrite("RIFF", 1, 4, f);
  fwrite(&riff, 4, 1, f);
  fwrite("WAVEfmt ", 1, 8, f);
  fwrite(&fmtLen, 4, 1, f);
  fwrite(&pcm, 2, 1, f);
  fwrite(&ch, 2, 1, f);
  fwrite(&sr, 4, 1, f);
  fwrite(&br, 4, 1, f);
  fwrite(&align, 2, 1, f);
  fwrite(&bits, 2, 1, f);
  fwrite("data", 1, 4, f);
  fwrite(&data, 4, 1, f);
  for (int i = 0; i < N; i++) {
    float fade = clamp01((DUR - float(i) / SR) / 0.35f);
    int16_t s[2] = {int16_t(std::lround(master.l[i] * norm * fade * 32767)), int16_t(std::lround(master.r[i] * norm * fade * 32767))};
    fwrite(s, 2, 2, f);
  }
  fclose(f);
  printf("wrote %s: %.2f s, %zu lamp cues\n", argv[2], N / float(SR), lamps.size());
  return 0;
}
