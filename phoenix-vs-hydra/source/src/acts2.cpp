// Beats 6-10: three necks, the bite, the drowning, black water, rebirth.
// Beats 11-16: escalation, the clash, the supernova, ash, the egg, the loop.
#include "film.h"

static const vec3 kBite(6, 30, 16);
static const vec3 kBiteFwd = normalize(vec3(0.08f, 0.30f, 0.95f));

void Film::act4() {
  hy.rise = 1;
  gazeAt = {10, 34, 20};
  static const int three[3] = {4, 2, 6};
  static const vec3 posed[3] = {{27, 26, 0}, {16, 29, 0.5f}, {5, 24, 2.5f}};
  if (T < 39.8f) {  // 6a. a shape against the cracked moon
    cut(15);
    vec3 cp(8, 9, 46);
    vec3 md = normalize(env.moonDir);
    float k = u(38.5f, 39.8f);
    look(cp + md * (k * 8.0f), cp + md * 160.0f + vec3(5, -9, 0), lerpf(31, 27, k));
    pose.visible = true;
    pose.scale = 1.25f;
    pose.pos = cp + md * 215.0f + vec3(0, -2 + std::sin(T * 4) * 0.8f, 0) - md * (60.0f * std::pow(u(39.2f, 39.8f), 2.0f));
    pose.fwd = -md;
    pose.dim = 0.80f * (1 - u(39.25f, 39.7f));
    pose.light = 0.05f + u(39.25f, 39.8f);
    pose.embers = 0.5f;
    pose.flare = u(39.2f, 39.7f);
    pose.flapRate = 0.85f;
    for (int i = 0; i < int(hy.heads.size()); i++)
      if (hy.heads[i].cut >= 1) drive(i, hy.heads[i].home + vec3(0, 3.5f * u(38.5f, 39.6f), 0), 3, -1);
    if (at(38.6f)) fx.soundGlobal("swell", 0.7f, 1.3f);
    return;
  }

  if (T < 41.6f) {  // 6b. one pass, three necks
    cut(16);
    for (int j = 0; j < 3; j++) {
      Head& h = hy.heads[three[j]];
      if (at(39.8f)) {
        h.pos = posed[j];
        h.vel = {0, 0, 0};
      }
      if (h.cut >= 1) {
        drive(three[j], posed[j] + vec3(0, std::sin(T * 4 + j * 2) * 0.4f, 0), 5, T < 40.2f ? 0.55f + 0.1f * j : 0.95f);
        aim(three[j], T < 40.3f ? vec3(70, 28, 12) : vec3(-20, 26, 14), 0.85f);
      }
    }
    if (at(40.0f)) {
      for (int j = 0; j < 3; j++) cutPts[j] = hy.heads[three[j]].neck.at(0.72f);
      vec3 dir = normalize(cutPts[2] - cutPts[0]);
      sweepA = cutPts[0] - dir * 13.0f;
      sweepB = cutPts[2] + dir * 11.0f;
      ren.fluid.reset((sweepA + sweepB) * 0.5f, 48);
    }
    vec3 a = T < 40.0f ? vec3(38, 25, -2) : sweepA, b = T < 40.0f ? vec3(-5, 23, -3) : sweepB;
    vec3 dir = normalize(b - a);
    pose.visible = true;
    pose.scale = 1.2f;
    if (T < 40.2f) {
      float k = std::pow(u(39.8f, 40.2f), 1.6f);
      pose.pos = lerp(a - dir * 36.0f + vec3(0, 9, 5), a, k);
      pose.fwd = normalize(a - (a - dir * 36.0f + vec3(0, 9, 5)));
    } else if (T < 40.47f) {
      pose.pos = lerp(a, b, u(40.2f, 40.47f));
      pose.fwd = dir;
    } else {
      float k = u(40.47f, 41.0f), q = u(41.0f, 41.6f);
      pose.pos = b + dir * (3.0f * k + 14.0f * easeIn(q)) + vec3(0, 7.0f * q * q, 6.0f * q * q);
      pose.fwd = normalize(dir + vec3(0, 0.5f * q, 0.4f * q));
    }
    pose.roll = 1.15f * (1 - u(41.0f, 41.6f));
    pose.fold = 0.18f;
    pose.sweep = 0.5f * (1 - u(41.0f, 41.5f));
    pose.flapAmp = T < 41.0f ? 0.1f : 0.5f;
    pose.fire = 1;
    pose.embers = 3.2f;
    pose.intensity = 1.4f;
    pose.light = 1.4f;
    if (at(40.2f)) {
      lineStart = S;
      fx.soundGlobal("slash", 1.4f, 1);
      shake(0.35f);
    }
    if (T >= 40.2f && T < 40.47f)
      for (int i = 0; i < 30; i++) {
        vec3 p = lerp(a, pose.pos, rng.f());
        fx.firePuff(p + rng.ball(), rng.ball() * 4, rng.f(0.8f, 2.0f), rng.f(0.3f, 0.8f), 1.1f);
        if (i < 12) fx.spark(p, rng.dir() * rng.f(8, 30), rng.f(0.06f, 0.14f), vec3(8, 3.5f, 0.7f), 0.8f);
      }
    if (at(41.0f)) {
      for (int j = 0; j < 3; j++) {
        hy.sever(three[j], 0.72f, vec3(-5.0f + j * 4.0f, -4, 5.0f), S, fx);
        fx.explosion(cutPts[j], 3.2f);
      }
      impact(cutPts[1], 6);
      shake(1.3f);
      flashScreen(0.34f, 8);
      fx.soundGlobal("hit", 1.6f, 3);
    }
    float k = easeIO(u(39.8f, 41.6f));
    look(lerp({13, 21, 53}, {17, 23, 44}, k), lerp({20, 25, -2}, {13, 24, -4}, k), 45);
    return;
  }

  if (T < 44.5f) {  // 6c. six grow back
    cut(17);
    if (at(41.75f)) {
      for (int j = 0; j < 3; j++) {
        hy.regrow(three[j], 2, S + j * 0.1f, 4.6f, fx);
        int n = int(hy.heads.size());
        for (int i = n - 2; i < n; i++) hy.heads[i].growDur = 1.7f;
      }
      shake(0.4f);
    }
    float k = easeIO(u(41.6f, 44.5f));
    look(lerp({27, 15, 36}, {-4, 50, 62}, k), lerp({8, 29, -14}, {0, 27, -18}, k), 54);
    static const std::vector<Key> pk = {{40.8f, {-8, 22, -2}}, {41.6f, {-24, 30, 5}}, {42.6f, {-34, 47, 12}}, {43.6f, {-12, 52, 26}}, {44.5f, {10, 31, 22}}, {45.2f, {14, 30, 20}}};
    fly(pk, 0.9f);
    pose.scale = 1.2f;
    pose.embers = 2;
    pose.light = 1.2f;
    if (at(43.5f)) {
      int n = int(hy.heads.size());
      for (int i = n - 6; i < n; i++) hy.roar(i, S + (i % 3) * 0.12f, 0.9f, 0.9f, fx);
      hy.roar(0, S + 0.2f, 0.9f, 1.2f, fx);
      shake(0.55f);
    }
    return;
  }

  Head& jaws = hy.heads[0];
  vec3 mouthBack = -kBiteFwd * 5.2f + vec3(0, 0.9f, 0);
  vec3 coil = vec3(0, 19, -10);
  if (T < 45.5f) {  // 7a. the cry, and the water bulging below
    cut(18);
    pose.visible = true;
    pose.scale = 1.2f;
    pose.pos = {10, 31.0f + std::sin(T * 5) * 0.3f, 20};
    pose.fwd = normalize(vec3(-0.35f, 0.18f, -0.92f));
    pose.flapBias = 0.55f;
    pose.flapAmp = 0.4f;
    pose.beak = smooth(44.6f, 44.85f, T);
    pose.light = 1.2f + 0.5f * pulse(T, 44.9f, 0.2f, 0.4f);
    pose.embers = 2.5f;
    if (at(44.7f)) fx.soundGlobal("cry", 1.2f, 0.95f);
    if (at(44.9f)) {
      fx.shockwave({10, 0, 20}, 60, 1.2f, 2.0f, 4);
      shake(0.35f);
    }
    drive(0, coil, 3.5f, 0.2f);
    if (rng.f() < 0.5f) fx.bubble({2 + rng.f(-4, 4), -0.6f, 2 + rng.f(-4, 4)}, {0, 1.6f, 0}, rng.f(0.2f, 0.5f), 0.6f);
    if (frame % 5 == 0) ren.addRipple({2, 2}, 4.0f, 0.35f);
    float k = u(44.5f, 45.5f);
    look(lerp({31, 19, 45}, {27, 22, 40}, k), {6, 31, 15}, 42);
    return;
  }

  if (T < 49.0f) {  // 7b. caught
    cut(19);
    vec3 held = kBite + vec3(noise1(S * 9, 1), noise1(S * 9, 2), noise1(S * 9, 3)) * (T > 46.65f ? 0.7f : 0.0f);
    held.y -= 2.0f * easeIn(u(48.3f, 49.0f));
    pose.visible = true;
    pose.scale = 1.2f;
    if (T < 46.6f) {
      float k = easeIO(u(45.5f, 46.55f));
      pose.pos = lerp({10, 31, 20}, kBite, k);
      pose.fwd = normalize(lerp(normalize(vec3(-0.35f, 0.18f, -0.92f)), normalize(vec3(-0.9f, 0.25f, -0.25f)), k));
      pose.flapRate = 1.4f;
      pose.beak = 0.4f;
    } else {
      pose.pos = held;
      pose.fwd = normalize(vec3(-0.9f, 0.25f, -0.25f) + vec3(noise1(S * 5, 7) * 0.4f, noise1(S * 5, 8) * 0.5f, 0));
      pose.roll = noise1(S * 4, 9) * 0.7f;
      pose.flapRate = 2.4f;
      pose.flapAmp = 0.85f;
      pose.beak = 1;
    }
    pose.light = 1.3f;
    pose.embers = 2.0f;
    // the lunge
    vec3 hp;
    if (T < 46.15f) hp = lerp(coil, coil + vec3(-2, -3, -5), easeIO(u(45.5f, 46.15f)));
    else hp = lerp(coil + vec3(-2, -3, -5), kBite + mouthBack, std::pow(u(46.15f, 46.6f), 1.8f));
    if (T >= 46.6f) hp = held + mouthBack + vec3(0, std::sin(S * 11) * 0.4f, 0);
    jaws.pos = hp;
    jaws.vel = {0, 0, 0};
    jaws.fwd = normalize(lerp(jaws.fwd, kBiteFwd, 0.25f));
    drive(0, hp, 30, T < 46.57f ? smooth(45.9f, 46.35f, T) * 1.1f : 0.27f);
    aim(0, hp + kBiteFwd * 20.0f);
    if (at(46.6f)) {
      impact(kBite, 5);
      shake(1.25f);
      flashScreen(0.4f, 10);
      ph.shedFeathers(kBite, 460, 17, 2.5f, fx);
      fx.sparkBurst(kBite, 420, 34, 0.12f);
      fx.explosion(kBite, 2.6f);
      fx.soundGlobal("bite", 1.6f, 1);
      fx.soundGlobal("cry", 1.1f, 0.8f);
    }
    if (T > 46.6f) {
      if (rng.f() < 0.35f) ph.shedFeathers(held + rng.ball() * 2.0f, 2, 9, 1, fx);
      for (int i = 0; i < 3; i++) fx.ember(held + rng.ball() * 3, rng.dir() * rng.f(3, 12), rng.f(0.06f, 0.2f), 1.1f, 2.0f);
    }
    float k = easeIO(u(45.5f, 49.0f));
    float ang = -0.35f + 2.05f * k;
    float rad = lerpf(31, 23, smooth(45.8f, 46.7f, T)) + 3.0f * smooth(48.0f, 49.0f, T);
    vec3 cp = kBite + vec3(std::sin(ang) * rad, 1.5f + 5.0f * (1 - k), std::cos(ang) * rad);
    look(cp, kBite + vec3(0, -0.4f, 0) - kBiteFwd * 1.5f, 42, 7.0f);
    shakeScale = 0.8f;
    return;
  }

  // 8. down
  static const std::vector<Key> pk = {{48.6f, {6, 30.5f, 16}}, {49.0f, {6, 28, 16}}, {49.45f, {9, 1, 19}}, {50.5f, {8, -12, 15}},
                                      {52.0f, {5, -22, 10}},   {54.5f, {2, -31, 3}}, {55.0f, {1, -33, 1}}};
  static const std::vector<Key> ck = {{48.6f, {26, 28, 38}}, {49.0f, {24, 27, 38}}, {49.45f, {21, 7, 37}}, {49.75f, {18, -2.5f, 34}},
                                      {50.8f, {16, -9, 29}}, {52.2f, {13, -19, 27}}, {54.5f, {10, -26, 25}}};
  cut(20);
  pose.visible = true;
  pose.scale = 1.2f;
  pose.pos = track(T, pk);
  float drown = u(50.0f, 54.0f);
  pose.fwd = normalize(vec3(-0.9f, 0.25f - 0.5f * drown, -0.25f) + vec3(noise1(S * 3, 7) * 0.3f, noise1(S * 3, 8) * 0.3f, 0));
  pose.roll = noise1(S * 2, 9) * 0.5f + drown * 1.2f;
  pose.flapRate = lerpf(1.8f, 0.25f, drown);
  pose.flapAmp = lerpf(0.8f, 0.2f, drown);
  pose.flapBias = 0.4f * drown;
  pose.fold = 0.45f * drown;
  pose.beak = 1 - drown;
  pose.dim = 0.93f * smooth(50.6f, 54.0f, T);
  pose.light = (T < 49.4f ? 1.2f : 0.62f) - 0.58f * smooth(50.2f, 54.0f, T);
  pose.flare = 1 - u(49.3f, 49.7f);
  pose.embers = T < 49.4f ? 2.0f : 0.25f * (1 - drown);
  pose.gusts = false;
  vec3 hp = pose.pos + mouthBack;
  jaws.pos = hp;
  jaws.vel = {0, 0, 0};
  drive(0, hp, 30, 0.27f);
  aim(0, hp + kBiteFwd * 20.0f);
  vec3 cp = track(T, ck);
  look(cp, pose.pos + vec3(0, 0.5f, -2), 46);
  env.underwater = cp.y < 0;
  if (env.underwater) {
    env.exposure = 1.30f;
    shakeScale = 0.4f;
  }
  env.fade = smooth(53.55f, 54.45f, T);
  if (at(49.45f)) {
    fx.splash({9, 0, 19}, 17);
    for (int i = 0; i < 12; i++) fx.splash({9 + rng.f(-9, 9), 0, 19 + rng.f(-9, 9)}, rng.f(2, 5), true);
    for (int i = 0; i < 70; i++)
      fx.steam({9 + rng.f(-6, 6), 0.4f, 19 + rng.f(-6, 6)}, {rng.f(-5, 5), rng.f(3, 14), rng.f(-5, 5)}, rng.f(2, 5), rng.f(1.5f, 3), 0.35f);
    fx.shockwave({9, 0, 19}, 40, 1.8f, 2.5f, 4);
    shake(1.0f);
    fx.soundGlobal("plunge", 1.5f, 1);
  }
  if (at(49.8f)) fx.soundGlobal("underwater", 1.0f, 4.7f);
  if (at(51.6f)) fx.soundGlobal("drownroar", 0.8f, 2.0f);
  if (pose.pos.y < 0) {
    float amount = 1 - drown * 0.8f;
    for (int i = 0; i < 14; i++)
      if (rng.f() < amount) fx.bubble(pose.pos + rng.ball() * 3.5f, {rng.f(-1, 1), rng.f(1, 5), rng.f(-1, 1)}, rng.f(0.04f, 0.28f) * (i < 2 ? 2.2f : 1.0f), rng.f(1.2f, 3.5f));
    if (rng.f() < 0.7f) fx.bubble(hp + rng.ball() * 3.0f, {0, 3, 0}, rng.f(0.1f, 0.45f), 3.0f);
    if (T < 51.0f)
      for (int i = 0; i < 5; i++) fx.bubble({9 + rng.f(-8, 8), rng.f(-7, -0.5f), 19 + rng.f(-8, 8)}, {0, 2, 0}, rng.f(0.05f, 0.25f), 3.0f);
    if (rng.f() < 0.12f) ph.shedFeathers(pose.pos + rng.ball() * 2, 1, 2, 1, fx);
  }
  if (at(50.4f)) world.scatterFish({8, -10, 18}, 40);
  if (env.underwater) env.lights.push_back({vec3(-14, -8, 6), 40, vec3(0.05f, 0.35f, 0.20f) * (5.0f * (1 - drown)), 3});
}

void Film::act5() {
  const vec3 spot(8, 0, 16);
  if (T < 57.0f) {  // 9. black water, embers
    cut(21);
    if (at(54.5f)) {
      fx.clear();
      for (int i = 0; i < int(hy.heads.size()); i++) {
        Head& h = hy.heads[i];
        h.pos = h.home;
        h.vel = {0, 0, 0};
        h.venom = 0;
      }
      hy.fallen.clear();
      ph.clearFeathers();
      ren.resetWater({20, -20});
      fx.soundGlobal("silence", 1.0f, 2.5f);
    }
    hy.visible = false;
    drawWorld = false;
    env.water = false;
    env.aurora = 0;
    env.stars = 0;
    env.clouds = 0;
    env.moon2On = 0;
    env.moonColor = {0, 0, 0};
    env.moon2Color = {0, 0, 0};
    env.skyZenith = {0, 0, 0};
    env.skyHorizon = {0, 0, 0};
    env.ambSky = {0, 0, 0};
    env.ambGround = {0, 0, 0};
    env.fogDensity = 0;
    env.fogColor = {0, 0, 0};
    env.lift = {0, 0, 0};
    env.moonDir = normalize(vec3(0.0f, -0.9f, 0.3f));
    float k = u(54.5f, 57.0f);
    look(lerp({8, 4.6f, 38}, {8, 3.4f, 32}, k), {8, 0, 15}, 38, 6.0f, 17.0f);
    drift = 0.3f;
    return;
  }
  hy.visible = true;
  hy.rise = 1;
  env.moonDir = normalize(vec3(-0.28f, 0.42f, -0.86f));
  gazeAt = {8, 2, 16};

  if (T < 59.2f) {  // 10a. the water begins to boil
    cut(22);
    if (at(57.0f)) {
      fx.soundGlobal("boil", 1.2f, 2.4f);
      ren.fluid.reset(spot + vec3(0, 14, 0), 52);
    }
    float k = u(57.0f, 59.2f);
    env.boil = easeIn(k) * 0.55f + 0.14f * k;
    env.boilPos = spot;
    env.underLight = (0.22f + 1.0f * k * k) * smooth(57.0f, 57.6f, T);
    env.underLightPos = spot + vec3(0, -5, 0);
    env.lights.push_back({spot + vec3(0, 1.5f, 0), 40 + 90 * k, vec3(1.0f, 0.46f, 0.08f) * (2.5f + 17.0f * k * k), 3});
    env.fade = 1 - smooth(57.0f, 57.45f, T);
    for (int i = 0; i < int(3 + 24 * k * k); i++) {
      float a = rng.f(0, TAU), r = std::sqrt(rng.f()) * (3.0f + 8.0f * k);
      vec3 p = spot + vec3(std::cos(a) * r, 0.05f, std::sin(a) * r);
      if (i % 3 == 0) fx.splash(p, rng.f(0.15f, 0.4f + 1.4f * k * k), true);
      if (i % 4 == 0) fx.steam(p, {rng.f(-1, 1), rng.f(2, 5 + 9 * k), rng.f(-1, 1)}, rng.f(0.5f, 1.2f + 1.2f * k), rng.f(0.8f, 1.8f), 0.11f + 0.05f * k);
      fx.ember(p, {rng.f(-2, 2), rng.f(2, 6 + 12 * k), rng.f(-2, 2)}, rng.f(0.06f, 0.18f), 1.0f, rng.f(1.0f, 2.5f));
    }
    if (frame % 4 == 0) ren.addRipple({spot.x + rng.f(-5, 5), spot.z + rng.f(-5, 5)}, rng.f(1.5f, 4), 0.5f * k);
    shake(0.012f + 0.05f * k * k);
    for (int i = 0; i < int(hy.heads.size()); i++) {
      Head& h = hy.heads[i];
      if (h.cut >= 1) drive(i, h.home + normalize(spot - h.home) * (7.0f * k), 3, 0.15f);
    }
    look(lerp({8, 7.5f, 58}, {8, 3.4f, 40}, easeIO(k)), lerp({8, 6, 10}, {8, 5, 14}, k), 45);
    return;
  }

  if (T < 62.0f) {  // 10b. born again, twice the size
    cut(23);
    static const std::vector<Key> pk = {{59.2f, {8, -10, 16}}, {59.45f, {8, 0, 16}}, {59.8f, {8, 20, 16}}, {60.15f, {8, 39, 15}},
                                        {60.65f, {8, 43, 15}}, {62.0f, {8, 55, 14}}, {62.6f, {12, 52, 20}}};
    pose.visible = true;
    pose.scale = 2.4f;
    pose.pos = track(T, pk);
    vec3 face = normalize(vec3(-0.50f, 0.06f, 0.86f));
    pose.fwd = normalize(lerp(vec3(0, 1, 0.12f), face, easeIO(u(59.85f, 60.35f))));
    float open = easeOutBack(u(59.95f, 60.3f));
    pose.fold = 1 - open;
    pose.flapAmp = T < 60.65f ? 0.12f : 0.6f;
    pose.flapBias = lerpf(0.55f, 0.1f, u(60.65f, 61.6f));
    pose.flapRate = 0.75f;
    pose.beak = pulse(T, 60.35f, 0.15f, 0.8f);
    pose.fire = 1;
    pose.embers = 3.5f;
    pose.intensity = 1.0f + 0.5f * pulse(T, 60.2f, 0.1f, 0.4f);
    pose.light = 0.62f + 0.5f * pulse(T, 60.2f, 0.1f, 0.6f);
    env.exposure = 0.86f;
    pose.flare = 1.5f;
    ren.fluid.moveTo(pose.pos + vec3(0, -8, 0));
    env.goldSky = smooth(59.35f, 60.4f, T);
    env.underLight = 0.55f * (1 - u(59.4f, 60.6f));
    env.underLightPos = spot + vec3(0, -4, 0);
    if (at(59.45f)) {
      fx.splash(spot, 14);
      for (int i = 0; i < 20; i++) {
        float a = TAU * i / 20, r = rng.f(8, 20);
        fx.splash(spot + vec3(std::cos(a) * r, 0, std::sin(a) * r), rng.f(3, 7), true);
      }
      fx.explosion(spot + vec3(0, 3, 0), 5);
      fx.shockwave(spot, 120, 3.2f, 3.5f, 8);
      for (int i = 0; i < 36; i++)
        fx.steam(spot + vec3(rng.f(-8, 8), rng.f(0, 4), rng.f(-8, 8)), {rng.f(-14, 14), rng.f(5, 30), rng.f(-14, 14)}, rng.f(2, 5), rng.f(1.4f, 2.6f), 0.12f);
      ren.addRipple({spot.x, spot.z}, 26, 2.8f);
      shake(1.2f);
      flashScreen(0.22f, 6);
      world.burstBats(S, 160, fx);
      world.scareRavens(spot, 400, S, fx);
      fx.soundGlobal("erupt", 1.6f, 1);
    }
    if (at(60.15f)) {
      fx.explosion(pose.pos - vec3(0, 6, 0), 4);
      fx.shockwave(spot, 150, 2.4f, 3.0f, 9);
      impact(pose.pos, 4);
      flashScreen(0.28f, 6);
      shake(1.0f);
      fx.soundGlobal("cry", 1.4f, 0.72f);
      fx.soundGlobal("boom", 1.4f, 2);
      for (int i = 0; i < 7; i++) hy.roar(i, S + 0.2f + 0.05f * i, 1.3f, 0.6f, fx);
    }
    if (T > 59.45f && T < 61.2f)
      for (int i = 0; i < 16; i++) fx.droplet(pose.pos + rng.ball() * 8.0f, {rng.f(-6, 6), rng.f(-6, 8), rng.f(-6, 6)}, rng.f(0.1f, 0.4f), 3.0f);
    for (int i = 0; i < int(hy.heads.size()); i++) {
      Head& h = hy.heads[i];
      if (h.cut >= 1) drive(i, h.home + normalize(h.home - spot) * (6.0f * smooth(59.45f, 59.9f, T)), 5, T > 60.3f ? 0.8f : 0.2f);
    }
    float k = easeIO(u(59.2f, 62.0f));
    look(lerp({-28, 4.5f, 68}, {-37, 14, 81}, k), lerp({6, 20, 14}, {7, 44, 10}, easeIO(u(59.4f, 60.6f))), 56);
    return;
  }

  env.goldSky = 0.8f;
  env.exposure = 0.80f;
  // ---- 11. escalation, faster and faster ----
  if (T < 63.5f) {  // 11a. two burned, four grow
    cut(24);
    if (at(62.0f)) {
      cutPts[0] = hy.heads[5].neck.at(0.70f);
      cutPts[1] = hy.heads[3].neck.at(0.70f);
    }
    std::vector<Key> pk = {{61.7f, {30, 46, 34}}, {62.0f, {22, 40, 28}}, {62.4f, cutPts[0]}, {62.68f, cutPts[1]}, {63.1f, cutPts[1] + vec3(-24, 9, 8)}, {63.5f, cutPts[1] + vec3(-34, 20, 16)}};
    fly(pk, 1);
    pose.scale = 2.2f;
    pose.fold = 0.25f;
    pose.fire = 1;
    pose.embers = 3;
    pose.light = 1.1f;
    if (at(62.4f)) {
      hy.sever(5, 0.70f, {-9, -6, 4}, S, fx);
      impact(cutPts[0], 3);
      shake(0.8f);
      fx.soundGlobal("hit", 1.3f, 1);
    }
    if (at(62.68f)) {
      hy.sever(3, 0.70f, {-11, -4, 3}, S, fx);
      impact(cutPts[1], 3);
      shake(0.9f);
      fx.soundGlobal("hit", 1.4f, 1);
    }
    if (at(62.82f) || at(62.98f)) {
      int stump = at(62.82f) ? 5 : 3;
      hy.regrow(stump, 2, S, 5.0f, fx);
      int n = int(hy.heads.size());
      for (int i = n - 2; i < n; i++) hy.heads[i].growDur = 0.8f;
    }
    look(lerp({-6, 6, 44}, {-20, 11, 40}, u(62.0f, 63.5f)), {-21, 25, -4}, 52);
    return;
  }

  if (T < 64.7f) {  // 11b. the heads take it
    cut(25);
    vec3 c(0, 38, 14);
    pose.visible = T < 64.2f;
    pose.scale = 2.3f;
    pose.pos = c + vec3(std::sin(T * 7) * 1.2f, std::sin(T * 9) * 0.8f - 5.0f * u(63.9f, 64.2f), 0);
    pose.fwd = normalize(vec3(0.5f, 0.15f, 0.85f));
    pose.flapRate = 2.0f;
    pose.flapAmp = 0.8f;
    pose.beak = 1;
    pose.embers = 3;
    int n = 0;
    for (int i = 0; i < int(hy.heads.size()); i++) {
      Head& h = hy.heads[i];
      if (h.cut < 1) continue;
      n++;
      vec3 dir = normalize(h.home - c + vec3(0, 0, -10));
      float lunge = easeIn(u(63.55f + (n % 4) * 0.1f, 64.15f + (n % 3) * 0.02f));
      drive(i, c + dir * lerpf(30.0f, 9.0f + (n % 3) * 3.0f, lunge) + vec3(0, 0, -4), 12, lunge < 0.9f ? 1.0f : 0.25f);
      aim(i, c);
    }
    if (at(63.6f))
      for (int i = 0; i < int(hy.heads.size()); i += 2) hy.roar(i, S + rng.f(0, 0.2f), 0.9f, 0.8f, fx);
    if (at(64.2f)) {
      ph.burst(fx);
      ph.shedFeathers(c, 300, 30, 6, fx);
      impact(c, 5);
      flashScreen(0.75f, 5);
      shake(1.3f);
      fx.soundGlobal("bite", 1.5f, 1);
      fx.soundGlobal("death", 1.4f, 1);
    }
    float k = u(63.5f, 64.7f);
    look(lerp({40, 24, 58}, {33, 30, 50}, k), c + vec3(-2, -1, 0), 52);
    return;
  }

  if (T < 65.7f) {  // 11c. out of its own embers
    cut(26);
    const vec3 c(4, 50, 12);
    if (T < 65.18f) {
      for (int i = 0; i < 46; i++) {
        vec3 d = rng.dir();
        vec3 p = c + d * rng.f(20, 38);
        fx.ember(p, cross(d, vec3(0, 1, 0)) * 16.0f, rng.f(0.2f, 0.6f), 1.2f, 0.65f);
        Particle& e = fx.parts.back();
        e.attract = c;
        e.pull = 16;
        e.turb = 3;
        e.stretch = 0.07f;
        if (i < 6) {
          fx.firePuff(p, -d * 26.0f, 2.4f, 0.5f, 1.0f);
          fx.parts.back().attract = c;
          fx.parts.back().pull = 12;
        }
      }
      env.lights.push_back({c, 120, vec3(1.0f, 0.55f, 0.15f) * (80.0f * u(64.7f, 65.18f)), 5});
      parts.clear();
    }
    pose.visible = T >= 65.18f;
    pose.scale = 3.1f;
    pose.pos = c + vec3(0, 6.0f * easeOut(u(65.18f, 65.7f)), 0);
    pose.fwd = normalize(vec3(0.12f, -0.05f, 1.0f));
    pose.fold = 1 - easeOutBack(u(65.18f, 65.48f));
    pose.flapBias = 0.5f;
    pose.flapAmp = 0.15f;
    pose.beak = 1;
    pose.fire = 1;
    pose.embers = 3;
    pose.intensity = 1.3f;
    pose.light = 1.2f;
    if (at(65.18f)) {
      ren.fluid.reset(c, 80);
      fx.explosion(c, 11);
      fx.shockwave({c.x, 0, c.z}, 150, 2.6f, 3, 9);
      flashScreen(0.9f, 4.5f);
      impact(c, 4);
      shake(1.1f);
      fx.soundGlobal("rebirth", 1.5f, 2);
      fx.soundGlobal("cry", 1.4f, 0.66f);
    }
    float k = u(64.7f, 65.7f);
    look(lerp({20, 6, 66}, {12, 5, 58}, k), c + vec3(0, 0, 0), 56);
    return;
  }

  // 11d. the king's sword
  if (T < 67.4f) {
    cut(27);
    vec3 grip = xform(world.swordRest(), {0, -0.5f, 0});
    if (at(65.7f)) {
      giant = hy.addHead(H_ARMORED, 2.7f, {44, -12, -118}, {56, 58, -128}, 0.61f);
      Head& h = hy.heads[giant];
      h.freeRoot = true;
      h.pos = {52, -8, -128};
      h.fwd = normalize(vec3(0.5f, 0.8f, -0.4f));
      h.length = 70;
      fx.splash({48, 0, -120}, 20);
      hy.roar(giant, S, 1.2f, 1.5f, fx);
      fx.soundGlobal("surge", 1.2f, 0.8f);
      fires.push_back({{58, 22, -142}, 2.6f, 1e9f});
    }
    static const std::vector<Key> hk = {{65.7f, {56, 20, -132}}, {66.0f, {70, 48, -134}}, {66.22f, {74, 39, -141}}, {66.7f, {58, 60, -128}},
                                        {66.95f, {50, 58, -118}}, {67.3f, {30, 36, -96}},  {67.6f, {26, 30, -90}}};
    static const std::vector<Key> bk = {{66.22f, {0, 1, 0}}, {66.7f, {0.45f, 0.85f, -0.3f}}, {66.95f, {0.35f, 0.9f, 0.1f}},
                                        {67.14f, {-0.75f, 0.66f, 0.1f}}, {67.32f, {-0.92f, -0.36f, 0.14f}}, {67.6f, {-0.86f, -0.50f, 0.10f}}};
    vec3 target = track(T, hk);
    Head& h = hy.heads[giant];
    h.freeRoot = true;
    if (T >= 66.0f) {
      h.pos = target;
      h.vel = {0, 0, 0};
    }
    drive(giant, target, 16, T < 66.18f ? 1.1f : 0.2f);
    aim(giant, T < 66.22f ? grip : T < 66.95f ? vec3(40, 40, -90) : vec3(0, 30, -50), 1);
    if (T >= 66.22f) {
      if (at(66.22f)) {
        world.opt.swordInHand = false;
        swordFlying = true;
        fx.dust(grip, 6, 50);
        for (int i = 0; i < 40; i++) {
          float sc = rng.f(0.5f, 2.2f);
          Debris& d = fx.addDebris(&world.as.rock[i % 4], grip + rng.ball() * 5.0f, rng.dir() * rng.f(4, 18) + vec3(0, 6, 0), sc);
          d.scl = {sc, sc, sc};
          d.p0 = {float(M_STONE), 0, 0, 0};
          d.smoke = 0.7f;
        }
        fx.soundGlobal("wrench", 1.5f, 1);
        shake(0.7f);
      }
      vec3 hold = hy.mouth(giant) - normalize(h.fwd) * 4.0f;
      vec3 blade = normalize(track(T, bk));
      float snapOn = smooth(66.22f, 66.4f, T);
      hold = lerp(grip, hold, snapOn);
      vec3 x = normalize(cross(blade, normalize(vec3(0.3f, 0.05f, 1.0f))));
      swordM = basis(x, blade, cross(x, blade), hold) * scale(1.18f);
    }
    if (at(67.05f)) fx.soundGlobal("whoosh", 1.5f, 1);
    if (at(67.3f)) {
      vec3 tip = xform(swordM, {0, 55, 0});
      fx.splash({tip.x, 0, tip.z}, 24);
      for (int i = 0; i < 14; i++) fx.splash({tip.x + rng.f(-16, 16), 0, tip.z + rng.f(-16, 16)}, rng.f(5, 10), true);
      fx.shockwave({tip.x, 0, tip.z}, 100, 3.0f, 2.6f, 7);
      shake(1.1f);
      fx.soundGlobal("slam", 1.6f, 1);
    }
    static const std::vector<Key> pk = {{65.7f, {20, 56, -86}}, {66.4f, {32, 62, -96}}, {67.0f, {16, 58, -100}}, {67.28f, {-8, 74, -92}}, {67.6f, {-14, 78, -70}}};
    fly(pk, 0.8f);
    pose.scale = 2.7f;
    pose.fire = 0.8f;
    pose.embers = 2.5f;
    pose.light = 1.1f;
    float k = easeIO(u(65.7f, 67.4f));
    look(lerp({7, 12, -63}, {9, 10, -57}, k), lerp({44, 56, -132}, {26, 48, -112}, k), 66);
    return;
  }
  if (swordFlying && T >= 67.4f) swordFlying = false;

  if (T < 68.5f) {  // 11e. the dome is thrown
    cut(28);
    vec3 c0{0, 0, 0};
    for (vec3 c : world.as.dome.center) c0 += c;
    c0 = c0 / float(world.as.dome.center.size());
    const vec3 meet(-34, 62, -58);
    if (at(67.4f)) {
      thrower = hy.addHead(H_HORNED, 2.5f, {-52, -12, -76}, {-66, 38, -100}, 0.23f);
      Head& h = hy.heads[thrower];
      h.freeRoot = true;
      h.pos = world.templePos + vec3(10, 26, 12);
      h.fwd = normalize(vec3(-0.4f, 0.6f, -0.6f));
      h.length = 60;
      domeP = world.templePos + c0;
      domeV = (meet - domeP) / 0.68f + vec3(0, 7.0f * 0.68f, 0);
      domeAxis = normalize(vec3(0.8f, 0.2f, -0.55f));
      domeAngle = 0;
      domeFlying = true;
      domeBroken = false;
      world.throwDome(domeV, domeAxis, fx);
      hy.roar(thrower, S, 1.0f, 1.5f, fx);
      fx.splash({-52, 0, -80}, 18);
    }
    drive(thrower, T < 67.7f ? vec3(-52, 70, -76) : vec3(-44, 46, -60), 9, T < 67.75f ? 1.0f : 0.3f);
    if (domeFlying) {
      domeV.y -= 14.0f * dt;
      domeP += domeV * dt;
      domeAngle += 2.6f * dt;
      if (rng.f() < 0.7f) fx.dust(domeP + rng.ball() * 14.0f, 2.5f, 2);
    }
    static const std::vector<Key> pk = {{67.4f, {14, 72, -22}}, {67.8f, {-10, 68, -40}}, {68.08f, {-32, 62, -57}}, {68.5f, {-62, 66, -80}}, {68.8f, {-76, 72, -88}}};
    fly(pk, 0.7f);
    pose.scale = 3.0f;
    pose.fold = 0.35f * window(T, 67.85f, 68.35f, 0.15f);
    pose.fire = 1;
    pose.embers = 2.5f;
    if (at(68.08f) && domeFlying) {
      mat4 base = translate(domeP) * rotAxis(domeAxis, domeAngle);
      for (size_t k = 0; k < world.as.dome.mesh.size(); k++) {
        if (k == 17 || k == 29 || k == 30) continue;
        vec3 wp = xform(base, world.as.dome.center[k] - c0);
        vec3 out = normalize(wp - domeP);
        Debris& d = fx.addDebris(world.as.dome.mesh[k], wp, domeV * 0.25f + out * rng.f(16, 46) + vec3(0, rng.f(-2, 10), 0), 4.0f);
        d.orient = rotAxis(domeAxis, domeAngle);
        d.p0 = {float(M_STONE), 0, 0, 3};
        d.spin = rng.f(-4, 4);
        if (k % 3 == 0) d.fire = 1.0f;
        else d.smoke = 0.6f;
      }
      domeFlying = false;
      domeBroken = true;
      fx.explosion(domeP, 10);
      impact(domeP, 4);
      flashScreen(0.5f, 7);
      shake(1.2f);
      fx.soundGlobal("shatter", 1.6f, 1);
    }
    float k = u(67.4f, 68.5f);
    look(lerp({-2, 30, 14}, {-12, 36, 4}, k), lerp({-56, 50, -84}, {-36, 58, -62}, easeIO(u(67.4f, 68.1f))), 54);
    return;
  }
  domeFlying = false;

  if (T < 69.6f) {  // 11f. lightning on the crown
    cut(29);
    if (at(68.5f)) ph.clearFeathers();
    Head& king = hy.heads[0];
    king.pos = lerp(king.pos, vec3(0, 42, -12), 0.2f);
    boltTo = xform(hy.headMatrix(king), {0, 2.4f, 1.2f});
    boltFrom = vec3(14, 190, -60);
    drive(0, {0, 42.0f + std::sin(T * 30) * 0.6f * std::exp(-std::fabs(T - 68.9f)), -12}, 7, T > 68.6f ? 1.1f : 0.2f);
    aim(0, {8, 52, 30}, 1);
    if (at(68.55f)) {
      boltStart = S;
      hy.roar(0, S + 0.05f, 1.0f, 1.8f, fx);
      impact(boltTo, 4);
      flashScreen(0.45f, 8);
      shake(1.3f);
      fx.soundGlobal("lightning", 1.8f, 1);
      fx.sparkBurst(boltTo, 400, 40, 0.14f);
    }
    if (T > 68.55f) {
      king.spark = std::max(king.spark, 1.0f - u(68.9f, 69.6f));
      for (int i = 0; i < 10; i++) fx.spark(boltTo + rng.ball() * 3.0f, rng.dir() * rng.f(6, 24), rng.f(0.06f, 0.15f), vec3(3, 5, 10), 0.5f);
      if (rng.f() < 0.5f) fx.smoke(boltTo, {0, 5, 0}, 2.0f, 1.8f, {0.2f, 0.22f, 0.25f}, 0.4f);
    }
    pose.visible = true;
    pose.scale = 3.3f;
    pose.pos = lerp({-80, 66, -8}, {-34, 58, 4}, u(68.5f, 69.6f));
    pose.fwd = normalize(vec3(1, -0.1f, 0.2f));
    pose.light = 0.8f;
    pose.embers = 2;
    float k = u(68.5f, 69.6f);
    vec3 hp = hy.heads[0].pos;
    look(lerp({20, 17, 24}, {13, 21, 17}, k), hp + vec3(0, 3.5f, 2), 46);
    return;
  }

  if (T < 70.1f) {  // 11g. death
    cut(30);
    const vec3 c(-14, 50, 14);
    pose.visible = T < 69.86f;
    pose.scale = 3.4f;
    pose.pos = c;
    pose.fwd = normalize(vec3(0.7f, 0.1f, 0.7f));
    pose.flapRate = 2.4f;
    pose.flapAmp = 0.8f;
    pose.beak = 1;
    int bite[4] = {0, 4, 2, 6};
    int n = int(hy.heads.size());
    for (int j = 0; j < 4; j++) {
      int i = j == 0 ? 0 : n - 3 - j * 2;
      i = std::max(0, i);
      (void)bite;
      Head& h = hy.heads[i];
      vec3 dir = normalize(vec3(j % 2 ? 1.0f : -1.0f, j / 2 ? 0.6f : -0.5f, -0.5f));
      vec3 target = c + dir * lerpf(30, 10, easeIn(u(69.6f, 69.86f)));
      if (at(69.6f)) {
        h.pos = c + dir * 30.0f;
        h.vel = {0, 0, 0};
      }
      drive(i, target, 22, T < 69.84f ? 1.1f : 0.25f);
      aim(i, c);
    }
    env.fogDensity *= 0.36f;
    env.fogFalloff = 0.13f;
    env.bloom = 0.62f;
    if (at(69.86f)) {
      ph.burst(fx);
      impact(c, 4);
      flashScreen(0.18f, 11);
      shake(1.3f);
      fx.soundGlobal("death", 1.5f, 2);
    }
    look(lerp({-60, 44, 68}, {-52, 46, 60}, u(69.6f, 70.1f)), c, 54);
    return;
  }

  if (T < 70.6f) {  // 11h. rebirth
    cut(31);
    const vec3 c(0, 70, 0);
    env.fogDensity *= 0.30f;
    env.fogFalloff = 0.14f;
    env.bloom = 0.60f;
    env.exposure = 0.92f;
    pose.visible = true;
    pose.scale = 5.0f;
    pose.pos = c + vec3(0, 8.0f * easeOut(u(70.1f, 70.6f)), 0);
    pose.fwd = normalize(vec3(-0.15f, -0.2f, 1.0f));
    pose.fold = 1 - easeOutBack(u(70.1f, 70.36f));
    pose.flapBias = 0.55f;
    pose.flapAmp = 0.1f;
    pose.beak = 1;
    pose.fire = 0.55f;
    pose.flare = 0.30f;
    pose.embers = 2.0f;
    if (at(70.1f)) {
      ren.fluid.reset(c, 120);
      fx.explosion(c + vec3(0, -6, -14), 5.0f);
      fx.shockwave({0, 0, 0}, 180, 3.0f, 3, 10);
      flashScreen(0.24f, 11);
      shake(1.2f);
      fx.soundGlobal("rebirth", 1.6f, 3);
      fx.soundGlobal("cry", 1.5f, 0.55f);
    }
    look(lerp({8, 12, 112}, {4, 10, 104}, u(70.1f, 70.6f)), {0, 68, -4}, 58);
    return;
  }

  if (T < 71.1f) {  // 11i. more heads
    cut(32);
    if (at(70.6f)) {
      for (int i = 0; i < 30; i++) {
        vec3 home(rng.f(-48, 48), rng.f(16, 52), rng.f(-30, 14));
        vec3 root(home.x * 0.35f + rng.f(-4, 4), rng.f(0, 6), -32 + rng.f(-8, 8));
        int id = hy.addHead(1 + rng.i(H_KINDS - 1), rng.f(0.8f, 1.2f), root, home, rng.f());
        Head& h = hy.heads[id];
        h.born = S + rng.f(0, 0.12f);
        h.grow = 0;
        h.growDur = 0.42f;
        h.pos = lerp(root, home, 0.25f);
        horde.push_back(id);
      }
      hy.bodyScale = 1.25f;
      fx.soundGlobal("sprout", 1.5f, 1);
      shake(0.8f);
    }
    pose.visible = true;
    pose.scale = 5.2f;
    pose.pos = {-20, 86, 6};
    pose.fwd = normalize(vec3(0.5f, -0.5f, -0.5f));
    pose.embers = 2;
    look(lerp({34, 40, 66}, {22, 40, 52}, u(70.6f, 71.1f)), {-2, 28, -14}, 54);
    return;
  }

  // 11j. a bigger bird
  cut(33);
  pose.visible = true;
  pose.scale = 6.6f;
  pose.pos = {-4, 86, -14};
  pose.fwd = normalize(vec3(0.15f, -0.18f, 1.0f));
  pose.flapRate = 0.65f;
  pose.flapBias = 0.35f;
  pose.beak = 1;
  pose.fire = 0.6f;
  pose.embers = 2;
  if (at(71.1f)) {
    ren.fluid.reset(pose.pos, 160);
    flashScreen(0.26f, 9);
    fx.shockwave({0, 0, 0}, 190, 2.4f, 3, 10);
    fx.soundGlobal("cry", 1.7f, 0.46f);
    shake(1.0f);
    for (int i = 0; i < int(hy.heads.size()); i += 3) hy.roar(i, S + rng.f(0, 0.2f), 0.7f, 0.7f, fx);
  }
  env.fogDensity *= 0.30f;
  env.fogFalloff = 0.14f;
  env.bloom = 0.65f;
  look(lerp({34, 14, 128}, {26, 12, 118}, u(71.1f, 71.5f)), {-4, 72, -14}, 60);
}

void Film::act6() {
  const vec3 clash(10, 78, -8);
  if (T < 80.5f) {
    env.goldSky = 0.8f;
    if (T < 77.5f) env.exposure = 0.80f;
    env.moonDir = normalize(lerp(normalize(vec3(-0.28f, 0.42f, -0.86f)), normalize(vec3(-0.34f, 0.64f, -0.69f)), easeIO(u(71.5f, 73.8f))));
    world.opt.moonScale = 1.0f + 0.95f * easeIO(u(71.5f, 74.0f));
    if (T < 79.0f) { env.fogDensity *= (T >= 74.2f && T < 77.6f) ? 0.03f : 0.08f; env.fogFalloff = 0.30f; env.bloom = 0.58f; }
  }
  if (T < 79.0f) {
    hy.rise = 1;
    hy.bodyScale = 2.1f;
    hy.bodyPos = {-6, 0, -52};
    hy.agitation = 0.55f;
  }
  if (at(71.5f)) {  // a hundred heads
    Rng g(1000);
    int need = 100 - hy.alive();
    for (int i = 0; i < need; i++) {
      float x = g.f(-1, 1);
      vec3 home(x * 100, g.f(20, 96) * (1.0f - 0.22f * std::fabs(x)), g.f(-56, 28));
      vec3 root(x * 34 + g.f(-6, 6), g.f(0, 14), -52 + g.f(-12, 16));
      int id = hy.addHead(1 + g.i(H_KINDS - 1), g.f(1.15f, 2.25f), root, home, g.f());
      hy.heads[id].length = length(home - root) * 1.1f;
      hy.heads[id].headScale = 1.55f;
      horde.push_back(id);
    }
    for (Head& h : hy.heads) {
      if (h.born > -999) { h.born = -1000; h.grow = 1; }
    }
    fires.push_back({{-90, 3, -20}, 5, 1e9f});
    fires.push_back({{86, 3, -40}, 6, 1e9f});
    fires.push_back({{-60, 30, -110}, 5, 1e9f});
    fires.push_back({{40, 2, 40}, 3, 1e9f});
    fx.soundGlobal("horde", 1.6f, 4);
  }
  // the forest of necks leans away from the bird, then strikes
  float gather = easeIO(u(74.2f, 75.0f)), rear = easeIO(u(75.0f, 75.8f)), strike = std::pow(u(75.85f, 76.2f), 1.7f);
  if (T < 79.0f) {
    for (int i = 0; i < int(hy.heads.size()); i++) {
      Head& h = hy.heads[i];
      if (h.cut < 1) continue;
      vec3 side(h.home.x * 0.55f - 38, h.home.y, h.home.z);
      vec3 target = lerp(h.home, side, gather);
      target += vec3(-18, 6, 0) * rear * (1 - strike);
      vec3 hit = clash + vec3(-14 - 24 * hash1(i), (hash1(i + 7) - 0.5f) * 66, (hash1(i + 13) - 0.5f) * 50);
      target = lerp(target, hit, strike);
      if (T >= 74.2f) {
        drive(i, target, strike > 0 ? 11.0f : 4.0f, strike > 0 ? 0.9f : rear > 0.3f ? 0.7f : -1.0f);
        aim(i, clash + vec3(30, 0, 0), 0.8f);
      }
    }
  }

  if (T < 74.2f) {  // 12a. both fill the frame
    cut(34);
    pose.visible = true;
    pose.scale = 13.0f;
    pose.pos = {0, 124.0f + std::sin(T * 2.2f) * 3, -78};
    pose.fwd = normalize(vec3(0, -0.22f, 1));
    pose.flapRate = 0.42f;
    pose.flapAmp = 0.55f;
    pose.flapBias = 0.2f;
    pose.beak = pulse(T, 72.6f, 0.3f, 0.8f);
    pose.look = {0, 30, 40};
    pose.light = 3.4f;
    env.lights.push_back({{-40, 44, 48}, 180, vec3(1.0f, 0.58f, 0.28f) * 2.0f, 18});
    for (int i = 0; i < int(hy.heads.size()); i += 2) {   // faces turn on us, jaws wide, never still
      Head& h = hy.heads[i];
      drive(i, h.home + vec3(std::sin(T * 2.1f + i) * 4.0f, std::sin(T * 2.7f + i * 2) * 3.0f, 6.0f), 5, 0.45f + 0.5f * std::max(0.0f, std::sin(T * 4 + i)));
      aim(i, {0, 20, 130}, 0.9f);
    }
    pose.embers = 1.4f;
    pose.flare = 0.32f;
    float k = easeIO5(u(71.5f, 74.2f));
    look(lerp({14, 14, 108}, {-4, 22, 142}, k), lerp({0, 74, -40}, {0, 88, -46}, k), 64);
    if (at(72.5f)) fx.soundGlobal("cry", 1.7f, 0.4f);
    if (at(71.9f) || at(73.0f)) {
      for (int i = 0; i < int(hy.heads.size()); i += 2) hy.roar(i, S + rng.f(0, 0.7f), rng.f(0.7f, 1.3f), 0.45f, fx);
      shake(0.55f);
    }
    return;
  }

  if (T < 77.5f) {  // 12b, 12c. head on
    pose.visible = true;
    pose.scale = 8.6f;
    vec3 start(76, 80, -14), back(98, 90, -22), hitp(34, 69, -6);
    if (T < 75.0f) pose.pos = start;
    else if (T < 75.85f) pose.pos = lerp(start, back, rear);
    else if (T < 76.2f) pose.pos = lerp(back, hitp, strike);
    else pose.pos = hitp + vec3(10.0f * easeOut(u(76.2f, 77.5f)), 3.0f * u(76.2f, 77.5f), 0);
    pose.fwd = normalize(vec3(-0.78f, -0.04f - 0.2f * strike, 0.62f));
    pose.flapRate = 0.55f;
    pose.flapAmp = T < 75.85f ? 0.35f : 0.1f;
    pose.flapBias = 0.12f + 0.48f * rear * (1.0f - 0.65f * strike);
    pose.beak = std::max(rear, 0.2f);
    pose.light = 2.2f + 1.8f * pulse(T, 76.2f, 0.1f, 0.5f);
    env.lights.push_back({{-56, 48, 42}, 160, vec3(1.0f, 0.58f, 0.28f) * 0.85f, 18});
    pose.intensity = 1.0f + 0.45f * pulse(T, 76.2f, 0.1f, 0.5f);
    pose.flare = 0.20f;
    pose.embers = 2;
    pose.fire = 0.45f;
    if (T < 75.8f) {
      cut(35);
      float k = u(74.2f, 75.8f);
      look(lerp({-24, 18, 144}, {2, 16, 136}, k), {12, 76, -12}, 64);
      if (at(75.0f)) {
        fx.soundGlobal("gather", 1.5f, 1.2f);
        fx.soundGlobal("cry", 1.7f, 0.5f);
      }
    } else {
      cut(36);
      float k = u(75.8f, 77.5f);
      look(lerp({12, 24, 154}, {10, 28, 178}, easeOut(u(76.2f, 77.5f))), lerp({10, 102, -12}, {2, 114, -20}, k), 68);
    }
    if (at(76.2f)) {
      world.opt.moonShatter = S;
      vec3 cp = clash + vec3(10, -4, 10);
      impact(cp, 7);
      shake(1.4f);
      flashScreen(0.42f, 8.5f);
      fx.explosion(cp, 17);
      fx.sparkBurst(cp, 280, 105, 0.14f, 0.85f);
      fx.flash(cp, vec3(1.0f, 0.50f, 0.14f) * 26.0f, 76.0f, 0.02f, 0.32f);
      fx.shockwave({clash.x, 0, clash.z}, 170, 4.0f, 4, 12);
      for (int i = 0; i < 60; i++) {
        float a = rng.f(0, TAU), r = rng.f(10, 110);
        fx.splash({clash.x + std::cos(a) * r, 0, clash.z + std::sin(a) * r}, rng.f(2.5f, 5.5f), i % 8 != 0);
      }
      for (int i = 0; i < 90; i++) {
        float sc = rng.f(1.0f, 5.0f);
        Debris& d = fx.addDebris(&world.as.rock[i % 4], clash + rng.ball() * 20.0f, rng.dir() * rng.f(20, 70), sc);
        d.scl = {sc, sc, sc};
        d.p0 = {float(M_STONE), 0, 0, 0};
        if (i % 2) d.fire = 1;
        else d.smoke = 0.5f;
      }
      fx.soundGlobal("clash", 2.0f, 1);
    }
    if (at(76.5f)) fx.soundGlobal("moonbreak", 1.8f, 1);
    if (T > 76.2f) {
      for (int i = 0; i < 24; i++) {
        vec3 p = clash + rng.ball() * 16.0f;
        fx.ember(p, rng.dir() * rng.f(20, 80), rng.f(0.5f, 1.4f), 1.2f, rng.f(0.8f, 2.0f));
        if (i < 8) fx.venom(p, rng.dir() * rng.f(10, 50), rng.f(1.0f, 3.0f), 2.0f);
      }
    }
    return;
  }

  const vec3 core(4, 108, 30);
  if (T < 80.5f) {  // 13. the Phoenix folds, goes white, and detonates
    float w = easeIO(u(77.55f, 78.9f));
    pose.visible = T < 79.15f;
    pose.scale = 8.6f * (1.0f - 0.22f * easeIO(u(78.2f, 79.0f)));
    pose.pos = lerp({46, 81, -6}, core, easeIO(u(77.5f, 78.4f)));
    pose.fwd = normalize(lerp(vec3(-0.78f, -0.1f, 0.62f), vec3(0, 0.02f, 1), easeIO(u(77.5f, 78.3f))));
    pose.wrap = w;
    pose.fold = 0.25f * w;
    pose.flapAmp = 0.4f * (1 - w);
    pose.flapBias = 0.25f * (1 - w);
    pose.white = smooth(77.8f, 79.0f, T);
    pose.intensity = 1 + 1.6f * smooth(78.3f, 79.1f, T);
    pose.light = 1 + 1.5f * smooth(78.3f, 79.1f, T);
    pose.embers = 1.0f - w;
    pose.flare = 1 + 2.0f * pose.white;
    if (at(77.55f)) fx.soundGlobal("implode", 2.0f, 1.5f);
    if (T < 79.0f) {  // everything is drawn in
      for (int i = 0; i < 30; i++) {
        vec3 d = rng.dir();
        vec3 p = core + d * rng.f(40, 120);
        fx.ember(p, {0, 0, 0}, rng.f(0.4f, 1.3f), 1.4f, 0.8f);
        Particle& e = fx.parts.back();
        e.attract = core;
        e.pull = 22;
        e.turb = 0;
        e.stretch = 0.09f;
        e.color = lerp(e.color, vec3(9, 8, 7), pose.white);
      }
      shake(0.02f + 0.08f * w);
    }
    env.exposure = 1.25f * (1 - 0.15f * window(T, 78.6f, 79.0f, 0.15f));
    float nv = u(79.05f, 80.45f);
    if (T >= 79.05f) {
      env.novaPos = core;
      env.novaRadius = 5.0f + 38.0f * easeOut(u(79.05f, 79.7f)) + 900.0f * std::pow(u(79.55f, 80.45f), 2.0f);
      env.novaPower = 0.8f + 2.5f * nv * nv;
      env.lights.push_back({core, 2000, vec3(1.0f, 0.92f, 0.8f) * 700.0f, 60});
      env.waterLevel = -5.0f * easeIn(nv);
      env.fogColor = lerp(env.fogColor, vec3(1.4f, 1.25f, 1.0f), nv);
      env.fogDensity = env.fogDensity * (1 + 2.5f * nv);
      env.bloom = 1.0f + 1.2f * nv;
    }
    if (at(79.05f)) {
      impact(core, 4);
      shake(1.4f);
      fx.shockwave({core.x, 0, core.z}, 300, 5.0f, 2.5f, 16);
      fx.explosion(core, 40);
      fx.soundGlobal("nova", 2.0f, 1);
    }
    if (T > 79.1f) {
      for (int i = 0; i < 44; i++) {
        float a = rng.f(0, TAU), r = rng.f(5, std::min(190.0f, env.novaRadius));
        vec3 p(core.x + std::cos(a) * r, env.waterLevel + 0.5f, core.z + std::sin(a) * r);
        fx.steam(p, {std::cos(a) * rng.f(5, 30), rng.f(8, 40), std::sin(a) * rng.f(5, 30)}, rng.f(5, 14), 2.0f, 0.5f);
      }
      for (Head& h : hy.heads)
        if (length(h.pos - core) < env.novaRadius * 0.55f && !h.hidden) {
          for (int k = 0; k < 8; k++) fx.ember(h.pos + rng.ball() * 5.0f, normalize(h.pos - core) * rng.f(20, 90), rng.f(0.4f, 1.2f), 1.2f, 1.5f);
          h.hidden = true;
        }
      if (env.novaRadius > 150) hy.showBody = false;
    }
    env.white = smooth(79.95f, 80.45f, T);
    float k = easeIO(u(77.5f, 79.0f));
    vec3 cp = lerp({10, 28, 178}, {10, 44, 166}, k) + vec3(0, 0, 55.0f * easeOut(nv));
    look(cp, lerp({2, 114, -20}, core, easeIO(u(77.5f, 78.2f))), lerpf(68, 52, k));
    return;
  }

  // 14, 15, 16
  env.ash = 1;
  hy.visible = false;
  hy.agitation = 0;
  pose.visible = false;
  env.water = false;
  env.moonDir = normalize(vec3(-0.45f, 0.34f, -0.83f));
  env.moonColor = {0.20f, 0.23f, 0.29f};
  env.moon2Color = {0.06f, 0.065f, 0.08f};
  env.skyZenith = {0.010f, 0.012f, 0.018f};
  env.skyHorizon = {0.050f, 0.046f, 0.048f};
  env.ambSky = {0.050f, 0.054f, 0.064f};
  env.ambGround = {0.020f, 0.017f, 0.016f};
  env.fogColor = {0.040f, 0.039f, 0.044f};
  env.fogDensity = 0.0085f;
  env.fogFalloff = 0.07f;
  env.aurora = 0.18f;
  env.clouds = 0.55f;
  env.moon2On = 0;
  env.saturation = 0.92f;
  shakeScale = 0;

  auto ashFlake = [&](vec3 p, float size, float life) {
    Particle& a = fx.add();
    a.pos = p;
    a.vel = {rng.f(-0.1f, 0.7f), rng.f(-1.6f, -0.7f), rng.f(-0.3f, 0.3f)};
    a.life = life;
    a.size = a.sizeEnd = size;
    float v = rng.f(0.5f, 1.5f);
    a.color = a.colorEnd = vec3(v, v * 0.98f, v * 0.97f);
    a.alpha = a.alphaEnd = 0.85f;
    a.turb = 0.8f;
    a.turbScale = 0.25f;
    a.spin = rng.f(-2, 2);
    a.type = P_ASH;
    a.flags = 0;
  };
  if (at(80.5f)) {
    fx.clear();
    fires.clear();
    world.opt.moonShatter = -1;
    world.opt.moonVisible = false;
    for (int i = 0; i < 5200; i++) ashFlake({rng.f(-90, 62), rng.f(0, 48), rng.f(-70, 96)}, rng.f(0.04f, 0.15f), 30);
    for (int i = 0; i < 900; i++) ashFlake({rng.f(-18, -6), rng.f(0, 7), rng.f(46, 58)}, rng.f(0.008f, 0.028f), 30);
    fx.soundGlobal("aftermath", 1.0f, 9.5f);
  }
  for (int i = 0; i < 6; i++) ashFlake({rng.f(-90, 62), rng.f(30, 48), rng.f(-70, 96)}, rng.f(0.04f, 0.15f), 30);
  if (rng.f() < 0.6f) ashFlake({rng.f(-18, -6), rng.f(5, 8), rng.f(46, 58)}, rng.f(0.008f, 0.028f), 12);
  for (Particle& a : fx.parts)
    if (a.type == P_ASH && a.pos.y < groundHeight(a.pos.x, a.pos.z) + 0.03f) {
      a.vel = {0, 0, 0};
      a.turb = 0;
      a.spin = 0;
    }
  env.white = 1 - smooth(81.35f, 83.1f, T);
  if (T < 84.5f) {  // 14. ash like snow
    cut(37);
    float k = easeIO(u(80.5f, 84.5f));
    look(lerp({-26, 33, 96}, {-8, 11, 72}, k), lerp({-12, 4, 6}, {-14, 4, 28}, k), 44);
    env.exposure = 1.35f;
    return;
  }
  // 15. the egg, and what comes up beside it
  cut(38);
  float gh = groundHeight(-12.5f, 50.0f);
  float k = easeIO(u(84.5f, 87.9f));
  vec3 cp = lerp({-10.7f, gh + 1.55f, 55.2f}, {-11.75f, gh + 0.92f, 53.1f}, k);
  vec3 tg = lerp({-12.35f, gh + 0.45f, 50}, {-12.07f, gh + 0.52f, 50.1f}, easeIO(u(85.0f, 86.4f)));
  look(cp, tg, 32, 9.0f, length(tg - cp));
  env.exposure = 1.3f;
  drift = 0.35f;
  if (at(85.05f)) fx.soundGlobal("mud", 0.5f, 1);
  if (at(86.75f)) fx.soundGlobal("blink", 0.35f, 1);
}
