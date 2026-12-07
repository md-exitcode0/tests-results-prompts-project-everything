// Beats 1-5: silence, the meteor, the rising, the first strike, the chase, the venom.
#include "film.h"

vec3 meteorAt(float t) {
  float q = std::pow(sat((t - 8.6f) / 2.28f), 1.35f);
  return bezier({-56, 92, -62}, {20, 150, -70}, {66, 84, 10}, {0, 31, 20}, q);
}

void Film::opening(float time) {
  look({0, 2.6f, 72}, {-2.2f, 0, 65.5f}, 36);
  env.calm = 1;
  env.time = time;
}

void Film::act1() {
  hy.rise = 0;
  gazeAt = {0, 30, 20};
  if (T < 6.0f) {  // 1. silence
    cut(1);
    opening(T);
    drift = 0;
    float k = smooth(1.9f, 3.4f, T) * (1 - smooth(4.9f, 5.9f, T));
    float q = u(1.6f, 5.8f);
    vec3 d(lerpf(9.0f, -11.0f, q), 0, lerpf(61.0f, 67.0f, q) + std::sin(q * 7) * 0.7f);
    env.deep = {d.x, d.z, std::atan2(-22.0f, 6.0f), k * 1.15f};
    if (k > 0.05f && frame % 7 == 0) ren.addRipple({d.x + rng.f(-1, 1), d.z + rng.f(-1, 1)}, 2.6f, 0.05f * k);
    if (at(2.2f)) fx.soundGlobal("rumble", 0.7f, 3.6f);
    if (at(2.9f)) world.scatterFish({3, 0, 63}, 28);
    if (at(3.5f)) fx.splash({-3.4f, 0, 61.5f}, 0.35f);
    for (int i = 0; i < 2; i++)
      if (k > 0.3f && rng.f() < 0.12f) fx.bubble({d.x + rng.f(-2.5f, 2.5f), -0.35f, d.z + rng.f(-2, 2)}, {0, 0.7f, 0}, rng.f(0.03f, 0.08f), 1.0f);
    return;
  }
  if (T < 8.6f) {  // 2a. the camera lifts out of the silence
    cut(1);
    float k = easeIO5(u(6.0f, 8.55f));
    vec3 pos = lerp({0, 2.6f, 72}, {16, 31, 104}, k);
    vec3 d0 = normalize(vec3(-2.2f, -2.6f, -6.5f)), d1 = normalize(vec3(-0.22f, 0.16f, -0.96f));
    vec3 dir = normalize(lerp(d0, d1, easeIO(u(6.0f, 8.1f))));
    look(pos, pos + dir * lerpf(7.5f, 120.0f, k), lerpf(36, 46, k));
    env.calm = 1 - 0.75f * u(6.0f, 8.2f);
    drift = u(6.0f, 7.0f);
    if (at(6.3f)) fx.soundGlobal("swell", 0.8f, 2.3f);
    if (at(7.2f)) fx.soundGlobal("meteor", 1.0f, 3.5f);
    if (at(7.4f)) world.scareRavens({0, 40, -60}, 120, S, fx);
    return;
  }

  const vec3 stop(0, 31, 20);
  const vec3 from(-56, 92, -62);
  pose.scale = 1.2f;
  if (T < 10.62f) {  // 2b. the meteor
    cut(2);
    pose.visible = true;
    pose.pos = meteorAt(T);
    pose.fwd = normalize(meteorAt(T + 0.04f) - meteorAt(T - 0.04f));
    pose.fold = 0.78f;
    pose.sweep = 1;
    pose.flapAmp = 0.05f;
    pose.tailFan = 0.15f;
    pose.fire = 1;
    pose.embers = 4;
    pose.intensity = 1.7f;
    pose.light = 1.7f;
    pose.flare = 1.7f;
    if (at(8.6f)) {
      meteorPrev = pose.pos;
      ren.fluid.reset(stop + vec3(0, 4, -14), 64);
    }
    vec3 a = meteorPrev, b = pose.pos;
    meteorPrev = b;
    vec3 back = -pose.fwd;
    for (int i = 0; i < 20; i++) {  // the burning wake
      vec3 p = lerp(a, b, rng.f()) + back * rng.f(2, 9) + rng.ball() * 2.2f;
      fx.firePuff(p, back * rng.f(2, 14) + rng.ball() * 5, rng.f(1.6f, 4.4f), rng.f(0.35f, 0.95f), 1.15f);
      if (i < 12) fx.ember(p + rng.ball() * 3, back * rng.f(4, 24) + rng.ball() * 12, rng.f(0.2f, 0.55f), 1.1f, rng.f(0.8f, 2.4f));
      if (i < 3) fx.smoke(p + back * 8, rng.ball() * 3, rng.f(5, 9), 3.0f, {0.45f, 0.26f, 0.16f}, 0.35f);
    }
    float k = u(8.6f, 10.62f);
    vec3 cpos = lerp({0, 8, 118}, {9, 7, 96}, easeIO(k));
    look(cpos, lerp({-6, 50, -20}, {6, 36, 4}, easeIO(k)), lerpf(50.0f, 54.0f, k));
    cam.roll = -0.08f * (1 - k);
    shake(0.012f + 0.03f * k * k);
    env.exposure = 1.2f;
    return;
  }

  if (T < 12.8f) {  // 2c. the wings open; the shockwave rolls out
    float open = easeOutBack(u(10.84f, 11.2f));
    pose.visible = true;
    pose.pos = stop + vec3(0, 3.5f * easeIO(u(11.0f, 12.8f)), 0);
    if (T < 10.88f) pose.pos = meteorAt(T);
    vec3 toCam = normalize(vec3(26, 10, 66) - stop);
    pose.fwd = normalize(lerp(normalize(meteorAt(10.86f) - meteorAt(10.78f)), vec3(toCam.x, 0.12f, toCam.z), easeOut(u(10.82f, 11.15f))));
    pose.fold = lerpf(0.78f, 0.0f, open);
    pose.sweep = 1 - sat(open);
    pose.flapRate = T < 11.7f ? 0.35f : 0.95f;
    pose.flapAmp = T < 11.2f ? 0.1f : 0.55f;
    pose.flapBias = lerpf(0.55f, 0.1f, u(11.2f, 12.2f));
    pose.beak = pulse(T, 11.5f, 0.2f, 0.4f);
    pose.intensity = 1.0f + 0.5f * pulse(T, 10.95f, 0.1f, 0.25f);
    pose.light = 1.2f + 0.9f * pulse(T, 10.95f, 0.1f, 0.35f);
    pose.flare = 1.4f;
    pose.embers = 2.2f;
    pose.fire = 0.8f * (1 - u(11.0f, 11.8f));
    if (T < 11.7f) {
      cut(3);
      float k = u(10.62f, 11.7f);
      look(lerp({14, 5, 72}, {9, 8, 63}, easeOut(k)), {0, 27, 12}, 52);
      if (T < 10.9f) look({14, 5, 72}, lerp(pose.pos, {0, 27, 12}, u(10.62f, 10.9f)), 52);
    } else if (T < 12.3f) {  // the deer break for it
      cut(4);
      float k = u(11.7f, 12.3f);
      look(lerp({113, 23.5f, -1.5f}, {114.5f, 23, 6}, k), lerp({98, 21.5f, 0}, {102, 21.5f, 8}, k), 50);
    } else {  // bats pour out of the dome
      cut(5);
      float k = u(12.3f, 12.8f);
      look(lerp({-62, 11, -50}, {-63, 13, -55}, k), {-80, 42, -114}, 40);
      env.lights.push_back({{-58, 46, -84}, 70, vec3(1.0f, 0.5f, 0.14f) * 16.0f, 6});
      env.exposure = 1.5f;
    }
    if (at(10.9f)) {
      vec3 c = stop;
      fx.shockwave({c.x, 0, c.z}, 92, 2.5f, 3.2f, 6.5f);
      fx.explosion(c - vec3(0, 4, 0), 3.0f);
      fx.sparkBurst(c, 500, 60, 0.16f, 1.2f);
      for (int i = 0; i < 18; i++) {
        float a = TAU * i / 18 + rng.f(-0.1f, 0.1f), r = rng.f(18, 36);
        fx.splash({c.x + std::cos(a) * r, 0, c.z + std::sin(a) * r}, rng.f(2.0f, 4.5f), i % 4 != 0);
      }
      fx.splash({c.x, 0, c.z}, 7);
      ren.addRipple({c.x, c.z}, 22, 2.4f);
      world.burstBats(S, 300, fx);
      world.startDeer(S);
      world.scareRavens({0, 30, 0}, 400, S, fx);
      world.scatterFish({c.x, 0, c.z}, 90);
      impact(c, 4);
      flashScreen(0.45f, 11);
      shake(1.15f);
      fx.soundGlobal("boom", 1.3f, 1);
      fires.push_back({{-20, 1.2f, 34}, 1.3f, 1e9f});
      fires.push_back({{38, 14.0f, 14}, 1.5f, 1e9f});
      fires.push_back({{-52, 1.5f, -8}, 1.8f, 1e9f});
    }
    if (at(11.45f)) fx.soundGlobal("cry", 1.0f, 1.0f);
    return;
  }

  // 2d. the thing under the water stands up
  cut(6);
  if (at(12.8f)) {
    for (Head& h : hy.heads) {
      h.pos = h.home - vec3(0, 56, 0);
      h.vel = {0, 0, 0};
      h.fwd = normalize(vec3(0, 0.75f, 0.65f));
    }
    fx.soundGlobal("surge", 1.3f, 1.8f);
  }
  hy.rise = easeOut(u(12.8f, 14.1f));
  static const float delay[7] = {0.30f, 0.12f, 0.02f, 0.20f, 0.42f, 0.07f, 0.25f};
  for (int i = 0; i < 7; i++) {
    Head& h = hy.heads[i];
    float k = easeOut(u(12.82f + delay[i], 13.85f + delay[i]));
    float before = h.pos.y;
    if (k < 0.999f) drive(i, h.home + vec3(0, -(1 - k) * 56.0f, 0), 11, 0.1f);
    if (before < 0 && h.pos.y >= 0) {
      fx.splash({h.pos.x, 0, h.pos.z}, 9);
      shake(0.18f);
    }
    if (h.pos.y > 1 && h.neck.p3.y > 0) {  // water pouring off
      int n = T < 14.2f ? 9 : 3;
      for (int j = 0; j < n; j++) {
        vec3 p = h.neck.at(rng.f(0.3f, 1.0f)) + rng.ball() * (1.8f * h.size);
        if (p.y > 0.5f) fx.droplet(p, {rng.f(-1, 1), rng.f(-3, 1), rng.f(-1, 1)}, rng.f(0.05f, 0.14f), 2.2f);
      }
    }
  }
  if (T < 14.0f)
    for (int j = 0; j < 26; j++) {
      float a = rng.f(0, TAU);
      vec3 p(std::cos(a) * rng.f(12, 30), 0.2f, -30 + std::sin(a) * rng.f(10, 24));
      fx.droplet(p, {std::cos(a) * rng.f(2, 9), rng.f(5, 16) * (1 - u(12.8f, 14.0f) * 0.6f), std::sin(a) * rng.f(2, 9)}, rng.f(0.1f, 0.35f), 2.4f);
      if (j < 3) fx.steam(p, {0, 3, 0}, 3.0f, 1.8f, 0.18f);
    }
  if (at(13.75f)) {
    for (int i = 0; i < 7; i++) hy.roar(i, S + delay[i] * 0.6f, 1.25f, i == 0 ? 1.5f : 0.8f, fx);
    shake(0.55f);
  }
  float k = u(12.8f, 15.0f);
  look(lerp({-15, 2.8f, 29}, {-9, 2.2f, 21}, easeIO(k)), lerp({0, 17, -18}, {1, 27, -18}, easeIO(u(12.9f, 14.4f))), 58);
  pose.visible = true;
  pose.pos = {16, 34.0f + std::sin(T * 3) * 0.6f, -5};
  pose.fwd = normalize(vec3(-16, -2, -12));
  pose.flapRate = 1.0f;
  pose.lookW = 0.8f;
  pose.look = hy.heads[0].pos;
  pose.embers = 1.6f;
}

void Film::act2() {
  hy.rise = 1;
  gazeAt = {10, 36, 10};
  if (T < 16.4f) {  // 3a. the eye
    cut(7);
    pose.visible = true;
    pose.scale = 1.2f;
    pose.pos = {16, 34.0f + std::sin(T * 4.4f) * 0.35f, 9};
    pose.fwd = normalize(vec3(-16, 2, -23));
    pose.flapRate = 0.75f;
    pose.flapAmp = 0.5f;
    pose.look = hy.heads[0].pos;
    pose.lookW = 1;
    pose.beak = pulse(T, 16.15f, 0.18f, 0.3f);
    pose.light = 1.1f;
    pose.flare = 0.5f;
    vec3 f = pose.fwd, r = normalize(cross(f, vec3(0, 1, 0)));
    vec3 hp = ph.headPos();
    if (length(hp - pose.pos) > 14) hp = pose.pos + f * 5.0f;
    float k = u(15.0f, 16.4f);
    vec3 cpos = hp + r * lerpf(5.4f, 4.0f, k) + f * lerpf(3.4f, 2.5f, k) + vec3(0, 0.35f, 0);
    look(cpos, hp + f * 0.45f, 31, 15.0f);
    shakeScale = 0.2f;
    if (at(16.05f)) fx.soundGlobal("cry", 0.8f, 1.15f);
    hy.agitation = 0.3f;
    return;
  }

  Head& victim = hy.heads[1];
  const vec3 high(27, 53, 24);
  if (at(16.4f)) cutPts[0] = {-15.5f, 28.5f, -12.5f};
  if (at(16.9f) && victim.cut >= 1) cutPts[0] = victim.neck.at(0.62f);
  vec3 C = cutPts[0];
  vec3 d = normalize(C - high);
  if (T < 18.4f) {  // 3b. the first strike
    cut(8);
    pose.visible = true;
    pose.scale = 1.2f;
    if (T < 16.9f) {  // anticipation: rear up, wings high
      float k = easeOut(u(16.4f, 16.9f));
      pose.pos = lerp({16, 34, 9}, high, k);
      pose.fwd = normalize(lerp(normalize(vec3(-16, 2, -23)), normalize(d + vec3(0, 0.9f, 0)), k));
      pose.flapBias = 0.75f * k;
      pose.flapAmp = 0.12f;
      pose.flapRate = 0.6f;
      pose.beak = k;
    } else {
      float s;
      if (T < 17.35f) {
        float k = std::pow(u(16.9f, 17.35f), 2.2f);
        pose.pos = lerp(high, C, k);
      } else {
        s = T < 17.9f ? 6.0f * u(17.35f, 17.9f) : 6.0f + 24.0f * std::pow(u(17.9f, 18.4f), 1.2f);
        pose.pos = C + d * s + vec3(0, 8.0f * std::pow(u(17.9f, 18.4f), 2.0f), 0);
      }
      pose.fwd = normalize(d + vec3(0, 0.9f * std::pow(u(17.9f, 18.4f), 2.0f), 0));
      pose.fold = 0.30f;
      pose.sweep = 0.55f;
      pose.flapAmp = 0.12f;
      pose.flapBias = 0.2f;
      pose.roll = -0.55f;
      pose.fire = 1;
      pose.embers = 3;
      pose.intensity = 1.35f;
    }
    if (victim.cut >= 1) {
      drive(1, victim.home + vec3(0, std::sin(T * 5) * 0.5f, 0), 5, T < 17.0f ? 0.35f : 1.0f);
      aim(1, pose.pos);
    }
    if (at(16.45f)) ren.fluid.reset(C + vec3(2, 0, 2), 46);
    if (at(17.05f)) hy.roar(1, S, 1.0f, 1.2f, fx);
    if (at(17.35f)) {
      hy.sever(1, 0.62f, d * 12.0f + vec3(0, -13, 0), S, fx);
      impact(C, 5);
      shake(0.95f);
      flashScreen(0.3f, 9);
      fx.soundGlobal("hit", 1.4f, 1);
      followCam = C + vec3(-3, 8, 5);
      for (int i = 0; i < 6; i++) hy.roar(i == 1 ? 0 : i, S + 0.12f + i * 0.05f, 1.1f, 0.5f, fx);
    }
    float k = u(16.4f, 18.4f);
    vec3 cpos = lerp({-45, 29, 9}, {-37, 27, 3}, easeIO(k));
    vec3 tgt = T < 17.35f ? lerp(pose.pos, C, 0.55f + 0.45f * u(17.0f, 17.35f)) : C + vec3(0, 1.5f, 0);
    look(cpos, tgt, T < 17.35f ? 52.0f : lerpf(40, 46, u(17.9f, 18.4f)));
    return;
  }

  // the head, where it is now
  vec3 fp = hy.fallen.empty() ? C : hy.fallen[0].p.back();
  followCam = lerp(followCam, fp, 0.16f);
  if (T < 19.9f) {  // 3c. it falls, hisses, sinks
    cut(9);
    vec3 look0(followCam.x, std::max(followCam.y, 0.8f), followCam.z);
    look({followCam.x - 18, std::max(followCam.y * 0.55f + 4.0f, 3.6f), followCam.z - 13}, look0, 44, 5.0f);
    pose.visible = true;
    pose.scale = 1.2f;
    float k = u(18.4f, 19.9f);
    pose.pos = lerp(followCam + vec3(-3, 17, -4), followCam + vec3(14, 24, -8), k);
    pose.fwd = normalize(vec3(0.8f, 0.25f, 0.3f));
    pose.embers = 2;
    if (at(19.25f)) fx.soundGlobal("hiss", 0.8f, 3);
    if (fp.y < 0.8f && dt > 0)
      for (int i = 0; i < 3; i++) {
        vec3 q(fp.x + rng.f(-3.5f, 3.5f), 0.2f, fp.z + rng.f(-3.5f, 3.5f));
        if (i == 0) fx.steam(q, {rng.f(-1, 1), rng.f(2, 5), rng.f(-1, 1)}, rng.f(0.6f, 1.5f), 1.3f, 0.22f);
        fx.droplet(q, {rng.f(-2, 2), rng.f(2, 7), rng.f(-2, 2)}, rng.f(0.06f, 0.2f), 1.0f);
        fx.bubble({q.x, -0.6f, q.z}, {0, 1.5f, 0}, rng.f(0.1f, 0.3f), 0.6f);
      }
    return;
  }

  // 3d. two grow back
  cut(10);
  vec3 se = hy.stumpEnd(1);
  if (at(19.9f)) stumpCam = se;
  stumpCam = lerp(stumpCam, se, 0.045f);
  if (at(20.15f)) {
    hy.regrow(1, 2, S, 6.8f, fx);
    int n = int(hy.heads.size());
    for (int i = n - 2; i < n; i++) hy.heads[i].growDur = 2.2f;
    shake(0.25f);
  }
  float k = easeIO(u(19.9f, 23.0f));
  float orb = lerpf(-0.10f, 1.36f, easeIO(u(20.0f, 22.7f)));
  float orad = lerpf(19.0f, 24.5f, k);
  vec3 off = {std::cos(orb) * orad, lerpf(4.5f, 3.5f, k), std::sin(orb) * orad};
  look(stumpCam + off, stumpCam + lerp({0, 1.0f, 0.5f}, {0, 6.5f, 2.5f}, easeIO(u(20.3f, 22.2f))), 46, 5.0f);
  pose.visible = true;
  pose.scale = 1.2f;
  pose.pos = stumpCam + vec3(18, 9.0f + std::sin(T * 4) * 1.0f, 9);
  pose.fwd = normalize(vec3(-1, -0.1f, -0.5f));
  pose.light = 0.75f;
  pose.embers = 2.4f;
  pose.flare = 0.4f;
  if (at(22.15f)) {
    int n = int(hy.heads.size());
    hy.roar(n - 2, S, 0.85f, 1.2f, fx);
    hy.roar(n - 1, S + 0.12f, 0.85f, 1.2f, fx);
    hy.roar(0, S + 0.2f, 0.8f, 0.8f, fx);
    shake(0.5f);
  }
  if (at(22.6f)) fx.soundGlobal("surge", 0.8f, 0.6f);
}

// ------------------------------------------------------------------ the chase
static vec3 sideOf(const Path& p, float s) { return normalize(cross(p.tangent(s), vec3(0, 1, 0))); }

void Film::act3() {
  hy.rise = 1;
  Path& path = world.chase;
  static const int ids[3] = {4, 2, 6};
  if (T < 34.0f) {  // 4. one unbroken shot
    cut(11);
    static const std::vector<Key> sk = {{22.4f, {-18, 0, 0}}, {23.0f, {2, 0, 0}},   {24.5f, {40, 0, 0}},  {26.0f, {84, 0, 0}},  {28.0f, {148, 0, 0}},
                                        {30.0f, {206, 0, 0}}, {31.5f, {252, 0, 0}}, {33.0f, {300, 0, 0}}, {34.0f, {332, 0, 0}}, {34.6f, {350, 0, 0}}};
    float s = track(T, sk).x;
    auto P = [&](float q) { return path.at(q) + sideOf(path, q) * (4.2f * std::sin(q * 0.085f)) + vec3(0, 1.3f * std::sin(q * 0.061f + 1), 0); };
    pose.visible = true;
    pose.scale = 1.1f;
    pose.pos = P(s);
    pose.fwd = normalize(P(s + 3) - P(s - 2));
    pose.roll = std::sin(s * 0.085f) * 0.65f;
    pose.fold = 0.06f + 0.22f * std::pow(std::fabs(std::sin(s * 0.085f)), 3.0f);
    pose.sweep = 0.16f;
    pose.flapRate = 2.1f;
    pose.flapAmp = 0.72f;
    pose.fire = 0.45f;
    pose.embers = 2.6f;
    pose.light = 0.78f;
    pose.look = path.at(s + 30);
    if (at(23.0f)) {
      ren.fluid.reset(pose.pos, 44);
      for (int i : ids) {
        savedRoot[i] = hy.heads[i].root;
        savedLen[i] = hy.heads[i].length;
      }
      fx.soundGlobal("cry", 1.0f, 1.05f);
      fx.soundGlobal("chase", 1.0f, 11.0f);
    }
    ren.fluid.moveTo(pose.pos - pose.fwd * 8.0f);
    static const float back[3] = {12, 19, 28}, lat[3] = {-5.0f, 6.0f, 0.5f}, high[3] = {-1.0f, 3.5f, -3.0f};
    for (int j = 0; j < 3; j++) {
      int i = ids[j];
      Head& h = hy.heads[i];
      float sh = s - back[j] + 3.0f * std::sin(T * 2.3f + j * 2.1f);
      vec3 w = sideOf(path, sh);
      vec3 target = path.at(sh) + w * (lat[j] + 2.6f * std::sin(T * 3.1f + j)) + vec3(0, high[j] + 1.8f * std::sin(T * 4.0f + j * 4), 0);
      vec3 root = path.at(sh - 36) + w * (lat[j] * 0.6f);
      root.y = -9;
      h.freeRoot = true;
      h.root = root;
      h.length = 44;
      if (at(23.0f)) {
        h.pos = target;
        h.vel = {0, 0, 0};
        h.fwd = path.tangent(sh);
      }
      drive(i, target, 13, 0.12f + 0.9f * std::pow(std::max(0.0f, std::sin(T * 6.3f + j * 2.4f)), 2.0f));
      aim(i, pose.pos, 0.8f);
      // whatever is in the way comes down
      int c = world.columnNear(h.pos + path.tangent(sh) * 4.0f, 6.8f);
      if (c >= 0 && !world.columns[c].smashed) {
        world.smashColumn(c, path.tangent(sh) + w * (lat[j] > 0 ? 0.5f : -0.5f), 17, fx);
        shake(0.42f);
        if (fires.size() < 14) fires.push_back({world.columns[c].pos + vec3(0, 1.0f, 0), 0.9f, S + 14});
      }
      // heads burst out of the swamp as they go
      if (frame % 9 == j * 3) {
        vec3 q = path.at(sh - 30);
        fx.splash({q.x, 0, q.z}, 3.4f, true);
      }
      if (j == 0 && sh > 190 && world.bridges[1].snap < 0) {
        world.snapBridge(1, 18, path.tangent(194) * 14.0f + vec3(0, -4, 0), fx);
        shake(0.6f);
      }
    }
    if (at(24.2f)) hy.roar(4, S, 1.1f, 1.2f, fx);
    if (at(26.3f)) hy.roar(2, S, 1.0f, 1.2f, fx);
    if (at(28.9f)) hy.roar(6, S, 1.2f, 1.2f, fx);
    if (at(31.2f)) hy.roar(4, S, 1.1f, 1.3f, fx);
    if (at(25.6f)) world.scareRavens(pose.pos, 90, S, fx);
    if (at(29.0f)) world.scareRavens(pose.pos, 90, S, fx);

    pose.flare = 0.30f;
    static const std::vector<Key> ck = {{23.0f, {26, 6, 3}},     {24.4f, {20, -6, 3}},    {25.5f, {-16, 6, 14}},   {26.5f, {-26, 5, 13}},
                                        {28.0f, {-28, 4, 15}},   {29.5f, {-26, -6, 15}},  {30.8f, {-25, -4, 13}},  {32.0f, {-22, 5, 11}},
                                        {33.2f, {-20, 6, 10}},   {34.0f, {-18, 7, 10}}};
    vec3 k = track(T, ck);
    float cs = s + k.x;
    vec3 cpos = path.at(cs) + sideOf(path, cs) * k.y + vec3(0, k.z, 0);
    for (const Column& c : world.columns) {
      if (c.smashed) continue;
      vec3 d(cpos.x - c.pos.x, 0, cpos.z - c.pos.z);
      float l = length(d);
      if (l < 8.5f) cpos += normalize(d + vec3(1e-3f)) * (8.5f - l);
    }
    cpos.y = std::max(cpos.y, 5.0f);
    vec3 tgt = lerp(pose.pos, hy.heads[4].pos, 0.28f);
    look(cpos, tgt, 62);
    cam.roll = pose.roll * 0.16f;
    shake(0.006f);
    return;
  }

  if (at(34.0f)) {
    for (int i : ids) {
      Head& h = hy.heads[i];
      h.freeRoot = false;
      h.root = savedRoot[i];
      h.length = savedLen[i];
      h.pos = h.home;
      h.vel = {0, 0, 0};
      h.fwd = {0, 0, 1};
    }
  }
  // 5. venom
  Head& spit = hy.heads[5];
  const vec3 face = world.meltFace(), stand(-27, 29, 3), through(-45, 29.5f, -11);
  static const std::vector<Key> pk = {{34.0f, {-2, 45, 26}}, {34.8f, {-17, 42, 12}}, {35.4f, {-35, 35, 4}},  {35.9f, {-45, 34.5f, -9}},
                                      {36.5f, {-52, 40, -25}}, {37.5f, {-42, 52, -40}}, {38.6f, {-22, 58, -30}}};
  fly(pk, 0.6f);
  pose.scale = 1.15f;
  pose.embers = 2.2f;
  pose.light = 1.2f;
  if (T > 35.55f && T < 36.4f) {
    pose.roll = TAU * easeIO(u(35.55f, 36.4f));
    pose.fold = 0.45f * std::sin(u(35.55f, 36.4f) * PI);
  }
  if (T < 36.9f) {
    drive(5, stand + vec3(0, std::sin(T * 3) * 0.4f, 0) + vec3(5, -2, -4) * pulse(T, 35.25f, 0.5f, 0.1f), T > 35.3f ? 9.0f : 5.5f,
          T < 34.7f ? 0.1f : T < 35.35f ? 0.35f : 1.05f);
    aim(5, T < 35.35f ? pose.pos : face + vec3(0, 3, 0));
  }
  spit.venom = smooth(34.2f, 35.35f, T) * (1 - smooth(36.7f, 37.2f, T));
  if (at(34.1f)) fx.soundGlobal("gather", 1.0f, 1.3f);
  if (at(35.38f)) {
    fx.soundGlobal("spit", 1.3f, 1.3f);
    hy.roar(5, S, 1.4f, 1.0f, fx);
    shake(0.5f);
  }
  if (T >= 35.4f && T < 36.75f) {
    vec3 m = hy.mouth(5);
    vec3 d = face + vec3(0, 3.2f, 0) - m;
    float dist = length(d);
    d = d / dist;
    for (int i = 0; i < 30; i++) {
      float back = rng.f();
      fx.venom(m + d * (back * 0.8f) + rng.ball() * 0.45f, d * (47.0f + rng.f(-3, 3)) + rng.ball() * 1.7f, rng.f(0.7f, 1.7f), 1.35f);
      Particle& p = fx.parts.back();
      p.gravity = 6.5f;
      p.drag = 0;
      p.turb = 1.2f;
      p.stretch = 0.045f;
    }
    if (rng.f() < 0.8f) fx.smoke(m + d * rng.f(2, 20), d * 8.0f, 1.8f, 1.2f, {0.16f, 0.5f, 0.1f}, 0.25f);
    env.lights.push_back({m + d * 6.0f, 30, vec3(0.2f, 1.0f, 0.05f) * 9.0f, 2});
    env.lights.push_back({m + d * (dist * 0.55f), 30, vec3(0.2f, 1.0f, 0.05f) * 7.0f, 2});
    if (T > 36.3f) env.lights.push_back({face + vec3(7, 2, -3), 38, vec3(0.2f, 1.0f, 0.05f) * 6.0f, 2});
  }
  // splatter where it lands
  if (T >= 36.2f && T < 38.5f) {
    std::vector<vec3> hits;
    for (Particle& p : fx.parts)
      if (p.type == P_VENOM && length(p.pos - face) < 6.0f && length(p.vel) > 30) {
        p.age = p.life;
        if (hits.size() < 5) hits.push_back(p.pos);
      }
    for (vec3 h : hits) {
      for (int i = 0; i < 2; i++) fx.venom(h, vec3(rng.f(2, 14), rng.f(-4, 14), rng.f(-11, 11)), rng.f(0.12f, 0.36f), 1.0f);
      if (rng.f() < 0.10f) fx.steam(h + vec3(1.5f, 0, 0), {rng.f(1, 3), rng.f(3, 7), rng.f(-1, 1)}, rng.f(0.9f, 1.8f), 1.5f, 0.20f);
    }
    world.opt.melt = u(36.35f, 38.5f);
    for (int i = 0; i < 2; i++) {  // the face running off
      vec3 p = face + vec3(rng.f(0.0f, 2.5f), rng.f(-5, 2), rng.f(-3.5f, 3.5f));
      fx.venom(p, {rng.f(0, 1.5f), rng.f(-4, 0), rng.f(-0.5f, 0.5f)}, rng.f(0.14f, 0.42f), 2.0f);
    }
    if (rng.f() < 0.16f) fx.steam(face + vec3(1, rng.f(-3, 3), rng.f(-3, 3)), {1.5f, rng.f(4, 8), 0}, rng.f(1.0f, 2.0f), 2.0f, 0.22f);
    if (rng.f() < 0.22f) {
      float sc = rng.f(0.4f, 1.3f);
      Debris& d = fx.addDebris(&world.as.rock[rng.i(4)], face + vec3(rng.f(0, 2), rng.f(-3, 3), rng.f(-3, 3)), {rng.f(2, 7), rng.f(-2, 3), rng.f(-2, 2)}, sc);
      d.scl = {sc, sc, sc};
      d.p0 = {float(M_STONE), 0, 0, 0};
      d.smoke = 0.8f;
    }
    env.lights.push_back({face + vec3(4, -5, 2), 22, vec3(0.2f, 1.0f, 0.05f) * (2.5f * world.opt.melt + 1.0f), 2});
  }
  if (at(36.45f)) {
    world.scareRavens(face, 80, S, fx);
    fx.soundGlobal("melt", 1.2f, 2.0f);
    shake(0.7f);
  }
  if (T < 35.4f) {
    cut(12);
    float k = easeIO(u(34.0f, 35.4f));
    look(lerp({-11, 22, 25}, {-17, 25.5f, 18}, k), lerp({-28, 28, 2}, {-31, 29, 0}, k), 40, 5.0f);
  } else if (T < 36.5f) {
    cut(13);
    float k = u(35.4f, 36.5f);
    look(lerp({-26, 35, 31}, {-35, 34, 23}, k), lerp({-40, 30, -6}, {-50, 31, -16}, k), 48);
  } else {
    cut(14);
    float k = easeOut(u(36.5f, 38.5f));
    look(lerp({-33, 35, -31}, {-42.0f, 32.0f, -30}, k), face + vec3(0, 0.4f, 1.5f), 42, 3.0f);
  }
}
