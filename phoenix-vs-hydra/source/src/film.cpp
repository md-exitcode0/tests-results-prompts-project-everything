// Director core: clocks, camera behaviour, the restless background, and the things drawn by hand.
#include "film.h"

bool Film::at(float t) const { return frame == int(std::ceil(t * FPS - 0.01f)); }

void Film::init(float ss) {
  glInit();
  gShaderDir = "shaders";
  ren.init({1920, 1080, ss});
  world.init();
  ph.build();
  hy.build(&world.as);
  fx.ren = &ren;
  fx.sounds = &sounds;
  fx.logSounds = true;
  world.reset(0);
  hy.reset();
  hy.rise = 0;
  pose.visible = false;
  ph.reset(pose);
  ren.resetWater({20, -20});
}

void Film::cut(int id) {
  if (shot != id) {
    shot = id;
    cutNow = true;
  }
}

void Film::look(vec3 pos, vec3 target, float fov, float aperture, float focus) {
  cam.pos = pos;
  cam.target = target;
  cam.fov = fov;
  cam.roll = 0;
  cam.aperture = aperture;
  cam.focus = focus > 0 ? focus : length(target - pos);
}

void Film::impact(vec3 where, float frames) {
  impactAt = where;
  impactFrames = frames;
}

void Film::fly(const std::vector<Key>& k, float rollScale) {
  pose.visible = true;
  pose.pos = track(T, k);
  vec3 vel = (track(T + 0.05f, k) - track(T - 0.05f, k)) * 10.0f;
  if (length(vel) > 1.0f) pose.fwd = normalize(vel);
  vec3 acc = (track(T + 0.12f, k) - pose.pos * 2.0f + track(T - 0.12f, k)) * (1.0f / (0.12f * 0.12f));
  vec3 right = normalize(cross(pose.fwd, vec3(0, 1, 0)));
  pose.roll = clampf(dot(acc, right) * 0.008f, -0.9f, 0.9f) * rollScale;
}

void Film::drive(int i, vec3 target, float speed, float jaw) {
  if (i < 0 || i >= int(hy.heads.size())) return;
  Head& h = hy.heads[i];
  h.ctrl = 1;
  h.target = target;
  h.speed = speed;
  h.jawCmd = jaw;
}
void Film::aim(int i, vec3 where, float w) {
  if (i < 0 || i >= int(hy.heads.size())) return;
  hy.heads[i].aim = where;
  hy.heads[i].aimW = w;
}

float Film::slowRate() const {
  struct R { float a, b, r; };
  static const R rates[] = {
      {17.35f, 17.90f, 0.22f}, {17.90f, 18.40f, 0.80f}, {18.40f, 19.90f, 0.72f},
      {40.45f, 41.00f, 0.07f}, {41.00f, 41.60f, 0.55f},
      {46.30f, 46.60f, 0.40f}, {46.60f, 48.30f, 0.14f}, {48.30f, 48.80f, 0.60f},
      {60.15f, 60.65f, 0.35f},
      {76.20f, 77.30f, 0.30f},
  };
  for (const R& r : rates)
    if (T >= r.a && T < r.b) return r.r;
  return 1.0f;
}

void Film::direct() {
  world.opt.meltCool = u(39.0f, 41.0f);
  if (T < 15.0f) act1();
  else if (T < 23.0f) act2();
  else if (T < 38.5f) act3();
  else if (T < 54.5f) act4();
  else if (T < 71.5f) act5();
  else act6();
}

// There is never a quiet frame after the opening: stone shakes loose, fish leap,
// sparks drift, lightning walks inside the clouds, old fires keep burning.
void Film::ambience() {
  bool war = (T >= 11.0f && T < 54.4f) || (T >= 58.5f && T < 79.0f);
  vec3 f = normalize(cam.target - cam.pos);
  vec3 r = normalize(cross(f, vec3(0, 1, 0)));
  vec3 flat = normalize(vec3(f.x, 0, f.z) + vec3(1e-3f));
  bool under = cam.pos.y < 0;
  if (war && !under && dt > 0) {
    if (rng.f() < dt * 2.6f) {
      vec3 p = cam.pos + flat * rng.f(45, 130) + r * rng.f(-70, 70);
      p.y = rng.f(34, 70);
      float s = rng.f(0.5f, 2.1f);
      Debris& d = fx.addDebris(&world.as.rock[rng.i(4)], p, {rng.f(-4, 4), rng.f(-12, -2), rng.f(-4, 4)}, s);
      d.scl = {s, s, s};
      d.p0 = {float(M_STONE), 0, 0, 0};
      if (rng.f() < 0.5f) d.fire = 0.9f;
      else d.smoke = 0.7f;
    }
    if (rng.f() < dt * 1.8f) {
      vec3 p = cam.pos + flat * rng.f(28, 110) + r * rng.f(-55, 55);
      p.y = 0;
      fx.splash(p, rng.f(0.6f, 2.4f), true);
    }
    if (rng.f() < dt * 34.0f) {
      vec3 p = cam.pos + f * rng.f(10, 70) + r * rng.f(-32, 32) + vec3(0, rng.f(-6, 20), 0);
      if (p.y > 0.5f) fx.ember(p, {rng.f(-1.5f, 1.5f), rng.f(-0.3f, 1.2f), rng.f(-1.5f, 1.5f)}, rng.f(0.04f, 0.11f), 0.7f, rng.f(1.5f, 3.5f));
    }
  }
  if (war && T >= ltNext) {
    ltStart = T;
    ltNext = T + rng.f(1.1f, 2.8f);
    ltDir = normalize(vec3(rng.f(-1, 1), rng.f(0.10f, 0.42f), rng.f(-1.0f, -0.25f)));
    fx.soundGlobal("thunder", rng.f(0.15f, 0.45f), rng.f(0, 1));
  }
  if (at(7.9f)) {
    ltStart = T;
    ltDir = normalize(vec3(0.55f, 0.16f, -0.8f));
  }
  float a = T - ltStart;
  if (a >= 0 && a < 0.55f) {
    float v = std::exp(-a * 8.0f) * (0.65f + 0.35f * std::sin(a * 75.0f));
    if (v > env.lightning) {
      env.lightning = v;
      env.lightningDir = ltDir;
    }
  }
  // standing fires
  if (!under && drawWorld && env.ash < 0.5f) {
    for (const FireSpot& q : fires) {
      if (S >= q.until) continue;
      if (dt > 0) {
        for (int k = 0; k < 3; k++)
          if (rng.f() < dt * 55)
            fx.firePuff(q.pos + rng.ball() * (q.size * 0.7f), {rng.f(-1, 1), rng.f(2, 6) * q.size * 0.4f, rng.f(-1, 1)}, q.size * rng.f(0.5f, 1.1f), rng.f(0.45f, 0.9f), 0.9f);
        if (rng.f() < dt * 14) fx.ember(q.pos + rng.ball() * q.size, {rng.f(-2, 2), rng.f(3, 9), rng.f(-2, 2)}, rng.f(0.06f, 0.14f), 0.9f, 2.2f);
        if (rng.f() < dt * 7) fx.smoke(q.pos + vec3(0, q.size * 1.6f, 0), {1.0f, 3.5f, 0.4f}, q.size * 1.8f, 3.2f, {0.16f, 0.17f, 0.19f}, 0.34f);
      }
      float flick = 0.8f + 0.4f * std::fabs(noise1(S * 7.0f, uint32_t(std::fabs(q.pos.x + q.pos.z * 3.0f))));
      env.lights.push_back({q.pos + vec3(0, q.size * 1.2f, 0), 14 + q.size * 12, vec3(1.0f, 0.38f, 0.07f) * ((2.0f + q.size * 2.2f) * flick), q.size});
    }
  }
}

Camera Film::shaken() const {
  Camera c = cam;
  float a = trauma * trauma;
  float dist = std::min(70.0f, length(c.target - c.pos));
  float amp = a * dist * 0.030f * shakeScale;
  c.pos += noise3(T * 21.0f, 11) * (amp * 0.7f);
  c.target += noise3(T * 18.0f, 57) * (amp * 1.4f);
  c.roll += noise1(T * 15.0f, 5) * a * 0.07f * shakeScale;
  // a hand on the camera: it is never perfectly still
  c.target += noise3(T * 0.8f, 91) * (dist * 0.006f * drift);
  return c;
}

void Film::step(bool draw, bool fluidOn) {
  frame++;
  T = frame / float(FPS);
  float rate = slowRate();
  dt = frame == 0 ? 0.0f : rate / FPS;
  S += dt;
  fx.filmTime = T;
  fx.time = S;

  env = Env();
  env.time = S;
  cutNow = false;
  drawWorld = true;
  shakeScale = 1;
  drift = 1;
  pose = PhoenixPose();
  pose.visible = false;
  pose.pos = ph.pose.pos;
  pose.fwd = ph.pose.fwd;
  pose.scale = ph.pose.scale;

  direct();
  if (pose.scale > 1.8f) pose.light *= std::pow(1.8f / pose.scale, 0.95f);
  ambience();

  vec3 f = normalize(cam.target - cam.pos);
  fx.listener = cam.pos;
  fx.listenerRight = normalize(cross(f, vec3(0, 1, 0)));
  fx.water = env.water;
  fx.waterLevel = env.waterLevel;

  ph.update(dt, S, pose, fx);
  hy.update(dt, S, fx, pose.visible ? ph.center() : gazeAt);
  env.gusts = lastGusts;
  env.gustAmt = lastGustAmt;
  world.update(dt, S, fx, env, pose.pos);
  env.gusts.clear();
  env.gustAmt.clear();
  fx.update(dt, S);
  waterAcc += dt * FPS;
  while (waterAcc >= 0.999f) {
    ren.stepWater();
    waterAcc -= 1;
  }
  if (fluidOn) ren.fluid.step(dt, S);
  else ren.fluid.emitters.clear();

  scene.clear();
  parts.clear();
  Camera rc = shaken();
  ph.draw(scene, parts, env, S, rc);
  lastGusts = env.gusts;
  lastGustAmt = env.gustAmt;

  trauma = std::max(0.0f, trauma * std::exp(-2.6f / FPS) - 0.30f / FPS);
  float flashNow = flashV;
  flashV *= std::exp(-flashDecay / FPS);
  if (flashV < 0.003f) flashV = 0;
  float impactNow = impactFrames > 2 ? 1.0f : impactFrames > 0 ? 0.55f : 0.0f;
  if (impactFrames > 0) impactFrames -= 1;

  if (!draw) {
    prevCam = rc;
    return;
  }
  env.flash = std::max(env.flash, flashNow);
  if (impactNow > 0) {
    env.impact = impactNow;
    mat4 vp = perspective(rc.fov * PI / 180.0f, 16.0f / 9.0f, 0.1f, 6000.0f) * lookAt(rc.pos, rc.target, {0, 1, 0}, rc.roll);
    vec4 c = mul4(vp, vec4(impactAt, 1));
    if (c.w > 0.1f) env.impactCenter = {clampf(c.x / c.w * 0.5f + 0.5f, 0.1f, 0.9f), clampf(c.y / c.w * 0.5f + 0.5f, 0.1f, 0.9f)};
  }
  if (drawWorld) world.draw(scene, env, parts, S, rc, fx);
  hy.draw(scene, parts, env, S, rc);
  drawOverlay(rc);
  fx.draw(scene, parts, env);
  ren.render(scene, parts, env, rc, cutNow ? rc : prevCam);
  prevCam = rc;
  if (T >= 87.5f - 1e-3f) loopPass();
}

void Film::probe(const Camera& c) {
  Env e = env;
  env.lights.clear();
  env.flares.clear();
  env.gusts.clear();
  env.gustAmt.clear();
  env.shocks.clear();
  env.impact = 0;
  scene.clear();
  parts.clear();
  ph.draw(scene, parts, env, S, c);
  if (drawWorld) world.draw(scene, env, parts, S, c, fx);
  hy.draw(scene, parts, env, S, c);
  drawOverlay(c);
  fx.draw(scene, parts, env);
  ren.render(scene, parts, env, c, c);
  env = e;
}

// ------------------------------------------------------------------ things drawn by hand
static void glow(std::vector<PInst>& parts, vec3 p, float size, vec3 col) {
  parts.push_back({{p, size}, {0, 0, 0, 0}, {col, 0}, {float(P_GLOW), 0, 0.3f, 0}});
}
static void bolt(std::vector<PInst>& parts, vec3 a, vec3 b, float width, vec3 col) {
  parts.push_back({{b, width}, {b - a, 0}, {col, 0}, {float(P_BOLT), 0, 0.5f, 0}});
}
static void jagged(std::vector<PInst>& parts, Env& env, vec3 a, vec3 b, uint32_t seed, float width, float bright, int branches) {
  const int N = 22;
  vec3 prev = a;
  vec3 d = b - a;
  float len = length(d);
  vec3 x = anyPerp(normalize(d)), y = cross(normalize(d), x);
  Rng g(seed);
  for (int i = 1; i <= N; i++) {
    float u = float(i) / N;
    float amp = std::sin(u * PI) * len * 0.07f;
    vec3 p = a + d * u + x * (g.f(-1, 1) * amp) + y * (g.f(-1, 1) * amp);
    bolt(parts, prev, p, width, vec3(7.0f, 9.0f, 14.0f) * bright);
    bolt(parts, prev, p, width * 5.0f, vec3(0.25f, 0.4f, 1.0f) * bright);
    if (branches > 0 && i % 5 == 2) {
      vec3 e = p + normalize(d) * (len * g.f(0.08f, 0.22f)) + x * (g.f(-1, 1) * len * 0.15f) + y * (g.f(-1, 1) * len * 0.15f);
      jagged(parts, env, p, e, seed * 31 + i, width * 0.5f, bright * 0.6f, 0);
    }
    prev = p;
  }
}

static vec3 fireflyPos(float tau) {
  return {-1.25f + 1.35f * std::sin(0.47f * tau) + 0.35f * std::sin(1.13f * tau + 0.4f),
          0.92f + 0.20f * std::sin(0.91f * tau + 1.0f) + 0.07f * std::sin(2.3f * tau),
          64.2f + 0.85f * std::sin(0.33f * tau + 0.7f) + 0.30f * std::sin(1.6f * tau)};
}

// one small light over still water
static void firefly(std::vector<PInst>& parts, Env& env, const Camera& cam, vec3 p, float tau, bool reflect) {
  float flick = 0.82f + 0.18f * std::sin(tau * 5.3f) * std::sin(tau * 2.1f + 1);
  parts.push_back({{p, 0.075f}, {0, 0, 0, 0}, {vec3(5.0f, 6.5f, 1.1f) * flick, 0}, {float(P_FIREFLY), std::sin(tau * 31) * 0.4f, 0.2f, 0}});
  glow(parts, p, 0.42f, vec3(0.16f, 0.24f, 0.04f) * flick);
  env.lights.push_back({p, 4.5f, vec3(0.45f, 0.62f, 0.10f) * (0.55f * flick), 0.35f});
  if (reflect && cam.pos.y > 0) {
    float k = cam.pos.y / (cam.pos.y + p.y);
    vec3 m = cam.pos + (vec3(p.x, -p.y, p.z) - cam.pos) * k;
    m.y = 0.03f;
    float w = std::sin(tau * 4.0f) * 0.012f;
    glow(parts, m + vec3(w, 0, 0), 0.09f, vec3(0.9f, 1.25f, 0.22f) * (0.55f * flick));
    glow(parts, m + vec3(-w, 0, 0.07f), 0.20f, vec3(0.12f, 0.18f, 0.03f) * flick);
  }
}

void Film::drawOverlay(const Camera& rc) {
  Assets& as = world.as;
  // the firefly of the opening
  if (T < 8.6f) firefly(parts, env, rc, fireflyPos(T), T, true);

  // the meteor itself: a head of white fire and a tail drawn across the sky
  if (in(8.6f, 11.4f)) {
    float k = 1 - u(10.3f, 11.4f);
    vec3 c = meteorAt(T);
    if (T < 10.9f) {
      glow(parts, c, 13.0f, vec3(1.5f, 0.60f, 0.11f) * (0.8f * k));
      glow(parts, c, 40.0f, vec3(0.16f, 0.055f, 0.01f) * k);
    }
    vec3 prev = meteorAt(std::min(T, 10.88f));
    for (int i = 1; i <= 30; i++) {
      float ti = std::min(T, 10.88f) - i * 0.045f;
      if (ti < 8.6f) break;
      vec3 p = meteorAt(ti) + noise3(ti * 9.0f, 4) * (i * 0.09f);
      float fade = std::pow(1 - i / 31.0f, 1.6f) * k;
      bolt(parts, p, prev, 0.9f + i * 0.09f, vec3(5.0f, 1.8f, 0.28f) * fade);
      bolt(parts, p, prev, 3.5f + i * 0.28f, vec3(0.50f, 0.12f, 0.015f) * fade);
      prev = p;
    }
  }

  // something is falling out of the cracked moon
  if (in(7.2f, 8.6f)) {
    float k = u(7.2f, 8.6f);
    vec3 p = normalize(env.moonDir) * 2900.0f + vec3(-40, 60, 0) * (1 - k);
    glow(parts, p, 30.0f + 75.0f * k * k, vec3(7.0f, 3.4f, 0.9f) * (0.25f + 2.2f * k * k));
    glow(parts, p, 190.0f * k, vec3(0.5f, 0.2f, 0.05f) * k);
    bolt(parts, p + normalize(vec3(-1, 1.5f, -2)) * (60.0f + 260.0f * k), p, 9.0f * k + 2, vec3(2.0f, 0.8f, 0.15f) * k);
    env.flares.push_back({p, 1.3f * k * k, {1.0f, 0.55f, 0.2f}, 0.7f});
  }

  // the burning line across three necks
  if (S - lineStart >= 0 && S - lineStart < 1.6f && in(40.2f, 43.0f)) {
    float age = S - lineStart;
    float head = sat((T - 40.2f) / 0.27f);
    vec3 a = sweepA, b = lerp(sweepA, sweepB, head);
    float k = std::exp(-age * 1.8f) + 0.12f;
    const int N = 30;
    for (int i = 0; i < N; i++) {
      float u0 = float(i) / N, u1 = float(i + 1) / N;
      vec3 p0 = lerp(a, b, u0) + noise3(u0 * 9 + S * 4, 3) * 0.25f, p1 = lerp(a, b, u1) + noise3(u1 * 9 + S * 4, 3) * 0.25f;
      bolt(parts, p0, p1, 0.30f * k + 0.08f, vec3(16.0f, 9.0f, 3.0f) * k);
      bolt(parts, p0, p1, 1.7f * k + 0.3f, vec3(1.6f, 0.45f, 0.05f) * k);
    }
    for (int i = 0; i < 3; i++) {
      env.lights.push_back({cutPts[i], 24, vec3(1.0f, 0.5f, 0.12f) * (14.0f * k), 1.5f});
      if (T > 40.45f) glow(parts, cutPts[i] + vec3(0, 0, 2.6f), 2.4f * k, vec3(4.0f, 1.7f, 0.3f) * k);
    }
  }

  // lightning on the crowned head
  if (S - boltStart >= 0 && S - boltStart < 1.2f && in(68.4f, 69.7f)) {
    float age = S - boltStart;
    float k = std::max(std::exp(-age * 12), std::max(0.8f * std::exp(-std::fabs(age - 0.35f) * 18), 0.6f * std::exp(-std::fabs(age - 0.66f) * 18)));
    if (k > 0.04f) {
      uint32_t seed = uint32_t(frame / 3) * 7 + 1;
      jagged(parts, env, boltFrom, boltTo, seed, 0.55f, k, 1);
      jagged(parts, env, boltFrom + vec3(26, 0, -10), boltTo + vec3(0, 1, 0), seed + 5, 0.25f, k * 0.6f, 0);
      glow(parts, boltTo, 9.0f, vec3(2.5f, 3.5f, 7.0f) * k);
      env.lights.push_back({boltTo + vec3(0, 3, 3), 90, vec3(0.45f, 0.65f, 1.0f) * (90.0f * k), 5});
      env.lightning = std::max(env.lightning, k * 1.4f);
      env.lightningDir = normalize(vec3(0.1f, 0.6f, -0.75f));
    }
  }

  // the sword, once it has left the king's hand
  if (swordFlying) {
    scene.add(&as.sword, swordM, M_METAL);
  }

  // the temple dome in flight
  if (domeFlying) {
    vec3 c0{0, 0, 0};
    for (vec3 c : as.dome.center) c0 += c;
    c0 = c0 / float(as.dome.center.size());
    mat4 base = translate(domeP) * rotAxis(domeAxis, domeAngle);
    for (size_t k = 0; k < as.dome.mesh.size(); k++) {
      if (k == 17 || k == 29 || k == 30) continue;
      scene.add(as.dome.mesh[k], base * translate(as.dome.center[k] - c0), M_STONE, {0, 0, 0, 3});
    }
  }

  // what lies at the bottom of the swamp
  if (in(49.2f, 54.5f)) {
    scene.add(&as.ground, translate({0, -36, 0}), translate({0, -36, 0}), {float(M_MUD), 0, 0, 0}, {0, 0, 0, 0}, F_NOCULL | F_NOREFLECT);
    Rng g(808);
    for (int i = 0; i < 34; i++) {
      float a = g.f(0, TAU), r = g.f(9, 55);
      vec3 p(4 + std::cos(a) * r, -36 + g.f(-1.5f, 0.5f), 4 + std::sin(a) * r * 0.8f);
      if (p.z > 14 && std::fabs(p.x - 12) < 14) p.x += p.x > 12 ? 18.0f : -18.0f;  // keep the lens clear
      float tilt = g.f() < 0.4f ? g.f(0.3f, 1.45f) : g.f(0, 0.12f);
      mat4 m = translate(p) * rotY(g.f(0, TAU)) * rotZ(tilt) * scale(g.f(0.7f, 1.15f));
      GpuMesh* mesh = i % 3 == 0 ? &as.columnBroken : i % 3 == 1 ? &as.column : &as.columnStump;
      scene.add(mesh, m, M_STONE, {0, 1.5f, 0, 0}, {1, 1, 1, 0}, F_NOREFLECT);
    }
    scene.add(&as.kingHead, translate({-11, -32, -2}) * rotY(0.9f) * rotZ(1.15f) * scale(1.5f), M_STONE, {0, 1.0f, 0, 0}, {1, 1, 1, 0}, F_NOREFLECT);
    scene.add(&as.arch, translate({22, -36, -8}) * rotY(-0.6f) * scale(1.2f), M_STONE, {0, 1.0f, 0, 0}, {1, 1, 1, 0}, F_NOREFLECT);
    scene.add(&as.arch, translate({-6, -36, -26}) * rotY(0.3f) * rotZ(0.12f), M_STONE, {0, 1.0f, 0, 0}, {1, 1, 1, 0}, F_NOREFLECT);
    for (int i = 0; i < 70; i++) {
      float a = g.f(0, TAU), r = g.f(3, 40);
      scene.add(&as.rock[i % 4], translate({4 + std::cos(a) * r, -35.4f, 6 + std::sin(a) * r}) * rotY(a) * scale(g.f(0.4f, 2.4f)), M_STONE, {0, 0, 0, 0}, {1, 1, 1, 0}, F_NOREFLECT);
    }
    for (int i = 0; i < 520; i++) {  // silt hanging in the water
      vec3 p(g.f(-24, 34), g.f(-34, -1), g.f(-14, 36));
      p += noise3(S * 0.18f + i, i) * 1.2f;
      parts.push_back({{p, g.f(0.025f, 0.08f)}, {0, 0, 0, 0}, {0.30f, 0.62f, 0.44f, 0}, {float(P_MOTE), 0, g.f(), 0}});
    }
    float shaft = 1 - u(51.0f, 54.0f);
    for (int i = 0; i < 11; i++) {  // light from the surface, going out
      float x = -16 + i * 3.6f + std::sin(S * 0.5f + i) * 1.2f, z = -2 + (i * 7) % 17;
      bolt(parts, {x, 0.0f, z}, {x - 5.5f, -24.0f, z + 1.5f}, 0.9f + (i % 3) * 0.5f, vec3(0.020f, 0.075f, 0.040f) * shaft);
    }
  }

  // black water: only embers, and their reflections
  if (in(54.5f, 57.0f)) {
    float appear = smooth(54.75f, 55.7f, T);
    Rng g(515);
    for (int i = 0; i < 190; i++) {
      float a = g.f(0, TAU), r = std::pow(g.f(), 0.70f) * 15.0f;
      float ph0 = g.f(0, TAU), sz = g.f(0.025f, 0.085f) * (i % 11 == 0 ? 2.1f : 1.0f);
      vec3 p(8 + std::cos(a) * r + std::sin(T * 0.21f + ph0) * 0.35f, 0.05f, 16 + std::sin(a) * r * 1.3f + std::cos(T * 0.17f + ph0) * 0.3f);
      p.y = 0.05f + 0.03f * std::sin(T * 1.3f + ph0);
      if (i % 9 == 0) p.y += fractf(T * 0.09f + ph0) * 2.4f;   // a few still rising
      float pulse = 0.55f + 0.45f * std::sin(T * (0.9f + g.f()) + ph0 * 3);
      float birth = smooth(g.f(54.6f, 55.9f), 56.2f, T);
      vec3 col = vec3(6.0f, 1.9f, 0.22f) * (pulse * appear * (0.35f + 0.65f * birth));
      parts.push_back({{p, sz}, {0, 0, 0, 0}, {col, 0}, {float(P_EMBER), ph0, g.f(), 0.2f}});
      glow(parts, p, sz * 7.0f, col * 0.022f);
      if (i % 7 == 0)   // a smouldering flake of the bird
        parts.push_back({{p, sz * 2.8f}, {0, 0, 0, 0}, {col * 0.30f, 0.9f * appear}, {float(P_ASH), ph0, g.f(), 0.3f}});
      for (int k = 0; k < 4; k++) {  // reflection: short level dashes that shiver on slow ripples
        float wob = std::sin(T * 1.9f + ph0 * 7.0f + k * 2.4f);
        float depth = 0.07f + k * (0.10f + 0.07f * g.f());
        vec3 q(p.x + wob * 0.04f * (k + 1), -p.y - depth, p.z);
        float len = sz * (2.6f - k * 0.35f) * (0.7f + 0.3f * wob);
        parts.push_back({{q, sz * 0.30f}, {len, 0, 0, 0}, {col * (0.40f - k * 0.08f), 0}, {float(P_EMBER), 0, 0.3f, 0.2f}});
      }
      if (i % 6 == 0) {
        float ring = fractf(T * 0.22f + ph0);
        env.lights.push_back({p + vec3(0, 0.2f, 0), 3.0f, col * 0.05f, 0.2f});
        (void)ring;
      }
    }
  }

  // after the end of the world
  if (env.ash > 0.5f) {
    float gh = groundHeight(-12.5f, 50.0f);
    vec3 egg(-12.5f, gh + 0.40f, 50.0f);
    float beat = 0.5f + 0.5f * std::pow(std::max(0.0f, std::sin(T * 3.4f)), 6.0f);
    mat4 em = translate(egg) * rotZ(0.12f) * scale(vec3(0.34f, 0.45f, 0.34f));
    scene.add(&as.unitSphere, em, M_EGG, {beat, 0, 0, 0}, {1, 1, 1, 0}, F_NOSHADOW);
    glow(parts, egg + vec3(0, 0.05f, 0.1f), 1.3f, vec3(0.42f, 0.14f, 0.02f) * (0.6f + 0.5f * beat));
    env.lights.push_back({egg + vec3(0, 0.45f, 0.25f), 13.0f, vec3(1.0f, 0.46f, 0.11f) * (2.1f + 1.4f * beat), 0.7f});
    env.flares.push_back({egg, 0.16f + 0.1f * beat, {1.0f, 0.55f, 0.2f}, 0.45f});
    Rng g(77);
    for (int i = 0; i < 26; i++) {  // warmth rising off the shell
      float ph = fractf(T * g.f(0.12f, 0.3f) + g.f());
      vec3 p = egg + vec3(std::sin(ph * 6 + i) * 0.35f * ph + g.f(-0.25f, 0.25f), ph * 1.7f, std::cos(ph * 5 + i) * 0.3f * ph + g.f(-0.2f, 0.2f));
      parts.push_back({{p, 0.011f}, {0, 0, 0, 0}, {vec3(6.0f, 2.2f, 0.3f) * std::sin(ph * PI), 0}, {float(P_EMBER), 0, g.f(), ph}});
    }
    float emerge = smooth(85.0f, 86.35f, T);
    auto blinkAt = [&](float c, float hold, float edge) {
      return smooth(c - hold - edge, c - hold, T) * (1.0f - smooth(c + hold, c + hold + edge, T));
    };
    float lid = std::max(blinkAt(86.78f, 0.065f, 0.06f), blinkAt(87.38f, 0.045f, 0.055f));
    if (emerge < 0.7f) lid = 1;
    float tilt = 0.32f * smooth(86.9f, 87.35f, T);
    vec3 base(-11.62f, groundHeight(-11.62f, 50.25f) - 0.02f, 50.25f);
    hy.drawSprout(scene, parts, base, emerge, egg + vec3(0.1f, 0.18f, 0.55f), lid, tilt, T);
    // the last firefly
    if (T > 86.2f) {
      float k = (T - 86.2f) / 2.4f;
      vec3 p = lerp(vec3(-10.7f, gh + 1.25f, 51.2f), vec3(-13.4f, gh + 0.95f, 50.9f), k) + vec3(0, std::sin(T * 3.1f) * 0.07f, std::sin(T * 2.2f) * 0.1f);
      firefly(parts, env, rc, p, T, false);
    }
  }
}

// The last seconds: a ripple opens in the ash and the first picture is underneath it.
void Film::loopPass() {
  ren.keepFrame();
  float tau = T - 90.0f;
  Env e2;
  e2.time = tau;
  e2.calm = 1;
  Camera c2;
  c2.pos = {0, 2.6f, 72};
  c2.target = {-2.2f, 0, 65.5f};
  c2.fov = 36;
  c2.focus = length(c2.target - c2.pos);
  Scene s2;
  std::vector<PInst> p2;
  FX quiet;
  quiet.ren = &ren;
  if (!pristine) {
    pristine = std::make_unique<World>();
    pristine->init();
    pristine->reset(0);
    ren.resetWater({20, -20});
  }
  pristine->draw(s2, e2, p2, tau, c2, quiet);
  firefly(p2, e2, c2, fireflyPos(tau), tau, true);
  float keptRadius = 0;
  ren.render(s2, p2, e2, c2, c2);
  float k = smooth(87.9f, 89.65f, T);
  keptRadius = k * k * 1.25f + k * 1.0f;
  float amount = smooth(89.25f, 89.82f, T);
  if (T < 87.9f) { keptRadius = 0; amount = 0; }
  ren.wipe({0.50f, 0.42f}, keptRadius, amount);
}
