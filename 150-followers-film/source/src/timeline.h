// One clock for picture and sound: both the renderer and the synth include this.
#pragma once

constexpr int FPS = 60;
constexpr float BEAT = 0.46875f;  // 128 bpm: every beat of the film below is a multiple of it
constexpr float DUR = 39.8f;
constexpr int FRAMES = int(DUR * FPS + 0.5f);
constexpr int NVIP = 33;   // vips.json is the source of truth
constexpr int INNER = 12;  // ranks 1..12 are the inner circle

// ---- the climb: four at a time low down, the inner circle one by one, then around the fire ----
struct Group {
  float t0, dur;
  int n;        // 0: the view of the whole ring
  int rank[4];  // left to right on screen
  int caption;  // 0 base camp .. 4 by the fire
};
inline constexpr Group G_(int beat, int beats, int caption, int n, int a = 0, int b = 0, int c = 0, int d = 0) {
  return {beat * BEAT, beats * BEAT, n, {a, b, c, d}, caption};
}
inline constexpr Group GROUPS[] = {
    G_(4, 3, 0, 4, 33, 32, 31, 30), G_(7, 3, 0, 4, 29, 28, 27, 26),    // base camp
    G_(10, 3, 1, 4, 25, 24, 23, 22), G_(13, 3, 1, 4, 21, 20, 19, 18),  // switchbacks
    G_(16, 3, 2, 3, 17, 16, 15), G_(19, 3, 2, 2, 14, 13),              // the ridge
    G_(22, 3, 3, 1, 12), G_(25, 3, 3, 1, 11),                          // summit push: rack focus
    G_(28, 3, 3, 1, 10), G_(31, 3, 3, 1, 9),                           //   low shot into the aurora
    G_(34, 3, 3, 1, 8),  G_(37, 3, 3, 1, 7),                           //   crane up to the summit
    G_(40, 4, 4, 0),                                                   // by the fire: all twelve
    G_(44, 3, 4, 1, 6),  G_(47, 3, 4, 1, 5),  G_(50, 3, 4, 1, 4),      //   one orbit past each seat
    G_(53, 3, 4, 1, 3),  G_(56, 3, 4, 1, 2),  G_(59, 5, 4, 1, 1),
};
constexpr int NGROUPS = int(sizeof(GROUPS) / sizeof(GROUPS[0]));
constexpr int FIRST_SOLO = 6;   // index of the first inner-circle group
constexpr int RING_VIEW = 12;   // the whole ring at once
constexpr int FIRST_FIRE = 12;  // index of the first group around the campfire
constexpr float CLIMB_END = 64 * BEAT;

// groups that arrive with a whip pan: a new shot
inline bool isWhip(int g) { return g == 2 || g == 4 || g == 6 || g == 8 || g == 10; }
// when the lantern of slot j in group g ignites, and when its name leaves
inline float igniteTime(const Group& g, int j) {
  float stagger = g.n == 4 ? 0.045f : 0.12f;
  return g.t0 + 0.055f + j * stagger;
}
inline float leaveTime(const Group& g) { return g.t0 + g.dur - 0.20f; }
// the ring view: the twelve light up in a quick sweep, farthest seat first
inline float ringLight(int rank) { return GROUPS[RING_VIEW].t0 + 0.16f + (INNER - rank) * 0.028f; }

// ---- summit and sky ----
constexpr float T_LIFT = CLIMB_END;      // the lanterns lift off
constexpr float T_PEN0 = T_LIFT + 0.30f; // aurora ribbons start folding into the digits
constexpr float T_PEN1 = T_LIFT + 1.80f;
constexpr float T_BOOM = 68 * BEAT;      // "150"
constexpr float T_HERO = 71 * BEAT;      // pull back to the whole mountain
constexpr float T_RING = T_HERO + 0.10f; // lanterns take their places in rank order, 1 first
constexpr float RING_STEP = 0.022f;
inline float ringTime(int rank) { return T_RING + (rank - 1) * RING_STEP; }
constexpr float T_CARD = 78 * BEAT;      // thank-you card

// ---- opening: 150 headlamps switch on from the valley to the summit ----
constexpr float T_CASCADE0 = 0.08f;
constexpr float T_CASCADE1 = 1.20f;
constexpr float T_DIVE = 1.15f;
