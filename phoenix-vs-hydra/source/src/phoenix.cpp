#include "phoenix.h"

static const float kH = 3.0f, kF = 3.8f, kW = 3.2f;  // wing bone lengths

static float torsoRadius(float u) { return 1.30f * std::pow(std::max(0.0f, std::sin(PI * (u * 0.80f + 0.10f))), 0.85f); }
static vec3 torsoCentre(float u) { return {0, -0.25f + 0.55f * u * u, lerpf(-3.3f, 2.7f, u)}; }

static float skullSdf(vec3 p) {
  vec3 q{std::fabs(p.x), p.y, p.z};
  float d = sdEllipsoid(p, {0.53f, 0.54f, 0.80f});
  d = smin(d, sdEllipsoid(p - vec3(0, -0.16f, 0.42f), {0.34f, 0.33f, 0.46f}), 0.2f);
  d = smin(d, sdCone(q, {0.44f, 0.27f, 0.28f}, {0.14f, 0.31f, 0.66f}, 0.12f, 0.06f), 0.08f);  // brow
  d = smin(d, sdCone(q, {0.28f, -0.22f, 0.45f}, {0.48f, -0.16f, -0.30f}, 0.16f, 0.08f), 0.1f);  // cheek
  d = smax(d, -sdEllipsoid(q - vec3(0.45f, 0.10f, 0.47f), {0.17f, 0.12f, 0.20f}), 0.05f);
  return d;
}

void Phoenix::build() {
  {
    Mesh g = makeGrid(6, 14);
    for (auto& v : g.v) v.uv = {v.p.x + 0.5f, v.p.z};
    feather.upload(g);
  }
  {  // torso under the feathers
    Mesh m;
    std::vector<vec3> pts;
    for (int i = 0; i <= 20; i++) pts.push_back(torsoCentre(i / 20.0f));
    buildTube(m, pts, [](float u) { return torsoRadius(u) * 0.86f; }, 20, {0, 1, 0}, true, true);
    torso.upload(m);
  }
  SdfOpts o;
  o.voxel = 0.035f;
  skull.upload(cachedMesh("ph_skull_v4", [&] { return surfaceNets(skullSdf, {-0.8f, -0.8f, -1.0f}, {0.8f, 0.8f, 1.15f}, o); }));
  beakUp.upload(cachedMesh("ph_beakup_v2", [&] {
    return surfaceNets(
        [](vec3 p) {
          vec3 e{p.x * 1.55f, p.y, p.z};
          float d = sdCone(e, {0, 0.02f, 0.62f}, {0, 0.03f, 1.25f}, 0.30f, 0.20f);
          d = smin(d, sdCone(e, {0, 0.03f, 1.25f}, {0, -0.14f, 1.68f}, 0.20f, 0.10f), 0.05f);
          d = smin(d, sdCone(e, {0, -0.14f, 1.68f}, {0, -0.46f, 1.80f}, 0.10f, 0.012f), 0.03f);
          d = smax(d, -(p.y - lerpf(-0.12f, -0.22f, sat((p.z - 0.6f) / 1.0f)) + 0.02f), 0.03f);
          d = std::max(d, -sdEllipsoid(vec3(std::fabs(p.x) - 0.17f, p.y - 0.08f, p.z - 0.92f), {0.06f, 0.035f, 0.12f}));
          return d * 0.7f;
        },
        {-0.4f, -0.6f, 0.35f}, {0.4f, 0.45f, 1.95f}, o);
  }));
  beakLo.upload(cachedMesh("ph_beaklo_v2", [&] {
    return surfaceNets(
        [](vec3 p) {
          vec3 e{p.x * 1.5f, p.y, p.z};
          float d = sdCone(e, {0, -0.20f, 0.55f}, {0, -0.27f, 1.30f}, 0.17f, 0.075f);
          d = smin(d, sdCone(e, {0, -0.27f, 1.30f}, {0, -0.30f, 1.50f}, 0.075f, 0.015f), 0.03f);
          return d * 0.7f;
        },
        {-0.3f, -0.55f, 0.3f}, {0.3f, 0.05f, 1.6f}, o);
  }));
  eyeBall.upload(makeSphere(1.0f, 12, 16));
  {
    Mesh m;
    for (int toe = -1; toe <= 2; toe++) {
      float a = toe == 2 ? PI : toe * 0.45f;
      vec3 d(std::sin(a), 0, std::cos(a));
      std::vector<vec3> pts = {{0, 0, 0}, d * 0.35f + vec3(0, -0.12f, 0), d * 0.62f + vec3(0, -0.36f, 0), d * 0.68f + vec3(0, -0.66f, 0)};
      buildTube(m, pts, [](float u) { return 0.11f * (1 - u) + 0.006f; }, 7, {1, 0, 0}, true, true);
    }
    talon.upload(m);
  }
  // head feathers rooted on the skull surface, leaving the eyes and the beak root bare
  {
    Rng h(37);
    for (int row = 0; row < 19; row++) {
      float z = lerpf(0.60f, -0.70f, row / 18.0f);
      float k = std::sqrt(std::max(0.06f, 1 - (z / 0.8f) * (z / 0.8f)));
      int n = int(10 + 24 * k);
      for (int i = 0; i < n; i++) {
        float th = TAU * (i + (row % 2) * 0.5f) / n + h.f(-0.05f, 0.05f);
        vec3 axis(0, 0, z), dir(std::cos(th), std::sin(th), 0);
        float r = 0.05f;
        while (r < 1.0f && skullSdf(axis + dir * r) < 0) r += 0.01f;
        Body b;
        b.p = axis + dir * r;
        vec3 q(std::fabs(b.p.x), b.p.y, b.p.z);
        float eye = length((q - vec3(0.45f, 0.10f, 0.47f)) * vec3(0.7f, 1.15f, 0.9f));
        if (eye < 0.19f) continue;
        if (b.p.z > 0.42f && b.p.y < 0.10f && std::fabs(b.p.x) < 0.3f) continue;
        const float e = 0.01f;
        b.n = normalize(vec3(skullSdf(b.p + vec3(e, 0, 0)) - skullSdf(b.p - vec3(e, 0, 0)), skullSdf(b.p + vec3(0, e, 0)) - skullSdf(b.p - vec3(0, e, 0)),
                             skullSdf(b.p + vec3(0, 0, e)) - skullSdf(b.p - vec3(0, 0, e))));
        b.p += b.n * 0.015f;
        b.len = h.f(0.28f, 0.46f) + 0.45f * sat(-z);
        b.wid = h.f(0.12f, 0.19f);
        float stripe = std::exp(-std::pow((b.p.y - 0.12f + (0.45f - b.p.z) * 0.28f) * 8.0f, 2.0f));
        b.heat = 0.58f + 0.34f * std::max(0.0f, std::sin(th)) + h.f(-0.07f, 0.09f);
        if (eye < 0.36f) b.heat = 0.22f;
        b.heat = lerpf(b.heat, 0.26f, stripe * (std::fabs(b.p.x) > 0.25f ? 1.0f : 0.0f));
        b.seed = h.f();
        headFeathers.push_back(b);
      }
    }
  }
  // body feathers: overlapping rows from breast to rump
  Rng g(91);
  for (int row = 0; row < 30; row++) {
    float u = 0.03f + 0.97f * row / 29.0f;
    int n = int(12 + 22 * torsoRadius(u) / 1.3f);
    for (int k = 0; k < n; k++) {
      float th = TAU * (k + (row % 2) * 0.5f) / n + g.f(-0.05f, 0.05f);
      float uu = sat(u + g.f(-0.02f, 0.02f));
      float r = torsoRadius(uu) * 0.92f;
      vec3 rad(std::cos(th) * 0.96f, std::sin(th), 0);
      Body b;
      b.p = torsoCentre(uu) + rad * r;
      float slope = (torsoRadius(std::min(1.0f, uu + 0.03f)) - torsoRadius(std::max(0.0f, uu - 0.03f))) / 0.36f;
      b.n = normalize(rad + vec3(0, 0, -slope));
      b.len = lerpf(1.55f, 0.62f, uu) * g.f(0.85f, 1.2f);
      b.wid = b.len * g.f(0.36f, 0.5f);
      b.heat = 0.50f + 0.22f * std::max(0.0f, std::sin(th)) * 0.6f + g.f(-0.05f, 0.08f) + (std::sin(th) < -0.5f ? 0.16f : 0.0f);
      b.seed = g.f();
      bodyFeathers.push_back(b);
    }
  }
}

void Phoenix::solve() {
  const PhoenixPose& p = pose;
  vec3 f = normalize(p.fwd);
  vec3 upRef = std::fabs(f.y) > 0.97f ? vec3(0, 0, f.y > 0 ? -1.f : 1.f) : vec3(0, 1, 0);
  vec3 x = normalize(cross(upRef, f));
  vec3 y = cross(f, x);
  float bob = -std::sin(phase + 0.4f) * 0.35f * p.flapAmp * (1 - p.fold);
  root = basis(x, y, f, p.pos) * rotZ(p.roll) * scale(p.scale) * translate({0, bob, 0});

  // wing joints (right side)
  float fold = sat(p.fold + 0.20f * std::max(0.0f, std::cos(phase)) * (1 - p.fold) * sat(p.flapAmp * 2));
  foldNow = fold;
  float A = p.flapAmp * (1 - p.fold * 0.9f);
  float aS = A * std::sin(phase) + p.flapBias;
  float aE = aS + 0.50f * A * std::sin(phase - 0.75f) - p.fold * 0.25f;
  float aW = aE + 0.70f * A * std::sin(phase - 1.45f);
  float yH = lerpf(0.28f, -1.05f, fold) - p.sweep * 0.55f;
  float yF = lerpf(0.02f, 0.85f, fold) - p.sweep * 0.75f;
  float yW = lerpf(-0.36f, -1.90f, fold) - p.sweep * 0.85f;
  J[0] = {1.0f, 0.55f, 0.95f};
  auto seg = [&](float a, float yaw) { return xform(rotZ(a), {std::cos(yaw), 0, std::sin(yaw)}); };
  vec3 dH = seg(aS, yH), dF = seg(aE, yF), dW = seg(aW, yW);
  J[1] = J[0] + dH * kH;
  J[2] = J[1] + dF * kF;
  J[3] = J[2] + dW * kW;
  Nn[0] = xform(rotZ(aS), {0, 1, 0});
  Nn[1] = xform(rotZ(aE), {0, 1, 0});
  Nn[2] = xform(rotZ(aW), {0, 1, 0});
  if (p.wrap > 0) {  // both wings curl forward to close like a bud around the head
    vec3 w[4] = {J[0], {2.6f, 1.2f, 2.6f}, {2.5f, 3.2f, 4.6f}, {0.5f, 5.4f, 5.2f}};
    for (int i = 1; i < 4; i++) J[i] = lerp(J[i], w[i], p.wrap);
    for (int i = 0; i < 3; i++) Nn[i] = normalize(lerp(Nn[i], normalize(vec3(-1.0f, 0.2f, -0.45f)), p.wrap));
  }
  // head and neck
  vec3 headBase(0, 2.25f + 0.2f * p.wrap, 4.35f - 0.5f * p.wrap);
  vec3 dir = normalize(vec3(0, -0.10f - p.wrap * 0.9f, 1));
  if (p.lookW > 0) {
    vec3 tl = xform(inverse(root), p.look);
    vec3 want = normalize(tl - headBase);
    if (want.z < -0.2f) want = normalize(vec3(want.x, want.y, -0.2f));
    dir = normalize(lerp(dir, want, p.lookW));
    headBase += vec3(dir.x * 0.9f, dir.y * 0.8f, (dir.z - 1) * 0.5f);
  }
  headBase += vec3(std::sin(age * 2.1f) * 0.06f, std::sin(age * 2.9f + phase) * 0.08f, 0);
  headLocal = headBase;
  vec3 hx = normalize(cross(vec3(0, 1, 0), dir));
  headM = basis(hx, cross(dir, hx), dir, headBase);
  neckPts[0] = {0, 0.30f, 2.2f};
  neckPts[1] = {0, 1.55f, 3.55f};
  neckPts[2] = headBase - dir * 1.35f + vec3(0, 0.15f, 0);
  neckPts[3] = headBase - dir * 0.35f;
}

void Phoenix::reset(const PhoenixPose& p) {
  pose = p;
  phase = 0;
  age = 0;
  loose.clear();
  solve();
  vec3 b = tailBase();
  vec3 back = -normalize(p.fwd);
  for (int k = 0; k < NS; k++) {
    tail[k].resize(NP);
    for (int i = 0; i < NP; i++) tail[k][i] = b + back * (i * 0.82f * p.scale) + vec3((k - 3) * 0.12f * i * p.scale * 0.3f, -i * i * 0.004f * p.scale, 0);
  }
  snapPrev = true;
  lastPos = p.pos;
}

void Phoenix::update(float dt, float t, const PhoenixPose& p, FX& fx) {
  bool jumped = length(p.pos - lastPos) > 14.0f * std::max(1.0f, p.scale) || (p.visible && !pose.visible);
  pose = p;
  if (jumped) {
    float ph = phase;
    std::vector<Loose> keep = loose;
    reset(p);
    loose = keep;
    phase = ph;
  }
  age += dt;
  float prevPhase = phase;
  phase += TAU * p.flapRate * dt;
  solve();
  float s = p.scale;
  vec3 vel = dt > 0 && !jumped ? (p.pos - lastPos) / dt : vec3(0);
  lastPos = p.pos;

  // comet tail: follow the leader, with drift, droop and flutter
  vec3 base = tailBase();
  vec3 back = -normalize(p.fwd);
  vec3 side = normalize(xformDir(root, {1, 0, 0}));
  vec3 upv = normalize(xformDir(root, {0, 1, 0}));
  float segLen = 0.82f * s;
  for (int k = 0; k < NS; k++) {
    float off = (k - 3) / 3.0f;
    tail[k][0] = base + side * (off * 0.55f * s) + upv * (std::cos(off * 3) * 0.25f * s);
    for (int i = 1; i < NP; i++) {
      float u = float(i) / (NP - 1);
      vec3 q = tail[k][i];
      vec3 flutter = vec3(vnoise(vec3(i * 0.23f - t * 3.4f, k * 3.1f, 0)), vnoise(vec3(i * 0.23f - t * 3.1f, k * 3.1f, 9)),
                          vnoise(vec3(i * 0.23f - t * 3.7f, k * 3.1f, 19))) * (3.2f * s * u + 0.6f * s);
      vec3 drift = back * (7.0f * s) + side * (off * 5.0f * s * u * p.tailFan) + vec3(0, -2.4f * s * u, 0) + flutter;
      q += drift * dt;
      vec3 d = q - tail[k][i - 1];
      float l = length(d);
      vec3 want = l > 1e-4f ? d / l : back;
      // stiffness near the root
      if (i < 6) want = normalize(lerp(want, back + side * (off * 0.3f), 0.55f - i * 0.08f));
      float len = segLen * (1.0f - std::fabs(off) * 0.18f);
      tail[k][i] = tail[k][i - 1] + want * len;
    }
  }
  // loose feathers tumble and settle on the water
  for (auto& f : loose) {
    f.age += dt;
    if (f.floating) {
      f.p += vec3(std::sin(t * 0.7f + f.seed * 9), 0, std::cos(t * 0.6f + f.seed * 7)) * (0.18f * dt);
      f.p.y = fx.waterLevel + 0.06f;
      f.heat = std::max(0.30f, f.heat - dt * 0.07f);
      continue;
    }
    vec3 flutter(std::sin(f.age * 4.1f + f.seed * 17), std::sin(f.age * 2.3f + f.seed * 31) * 0.4f, std::cos(f.age * 3.3f + f.seed * 23));
    f.v += (vec3(0, -3.2f, 0) + flutter * 5.0f) * dt;
    f.v = f.v * std::exp(-1.1f * dt);
    f.p += f.v * dt;
    f.angle += f.spin * dt;
    f.spin *= std::exp(-0.35f * dt);
    if (fx.water && f.p.y < fx.waterLevel + 0.05f) {
      f.floating = true;
      if (fx.ren && fx.rng.f() < 0.4f) fx.ren->addRipple({f.p.x, f.p.z}, 0.8f, 0.05f);
      fx.steam(f.p, {0, 0.7f, 0}, 0.4f, 1.2f, 0.2f);
    }
  }
  while (loose.size() > 900) loose.erase(loose.begin());
  if (!p.visible) return;

  // embers shed from wingtips, tail and body
  float rate = p.embers * (1 - p.dim);
  auto emit = [&](vec3 at, vec3 v, float size, float heat, float life) { fx.ember(at, v, size * std::pow(s, 0.65f), heat, life); };
  auto count = [&](float perSec) {
    float n = perSec * dt * rate;
    int c = int(n);
    if (fx.rng.f() < n - c) c++;
    return c;
  };
  for (int sd = -1; sd <= 1; sd += 2) {
    for (int i = count(70); i > 0; i--) {
      float u = fx.rng.f();
      vec3 a = u < 0.5f ? lerp(wrist(sd), wingTip(sd), u * 2) : lerp(wingTip(sd), tailBase(), (u - 0.5f) * 0.8f);
      a += back * (fx.rng.f(1.0f, 4.0f) * s);
      emit(a, vel * 0.35f + back * fx.rng.f(1, 6) + fx.rng.ball() * (2.5f * s), fx.rng.f(0.045f, 0.12f), 1.0f, fx.rng.f(0.6f, 2.0f));
    }
  }
  for (int i = count(280); i > 0; i--) {
    int k = fx.rng.i(NS);
    int j = 2 + int(std::pow(fx.rng.f(), 0.7f) * (NP - 3));
    emit(tail[k][j] + fx.rng.ball() * (0.5f * s), vel * 0.15f + fx.rng.ball() * (2.0f * s) + vec3(0, fx.rng.f(0, 1.5f), 0), fx.rng.f(0.05f, 0.15f), 1.0f,
         fx.rng.f(0.7f, 2.6f));
  }
  for (int i = count(40); i > 0; i--)
    emit(center() + fx.rng.ball() * (2.4f * s), vel * 0.4f + fx.rng.ball() * (3 * s) + vec3(0, 2, 0), fx.rng.f(0.04f, 0.1f), 1.1f, fx.rng.f(0.5f, 1.4f));
  for (int i = count(55); i > 0; i--) {
    int k = fx.rng.i(NS);
    int j = 1 + fx.rng.i(12);
    fx.firePuff(tail[k][j] + fx.rng.ball() * (0.4f * s), vel * 0.25f + back * (3 * s) + fx.rng.ball() * s, fx.rng.f(0.5f, 1.2f) * s,
                fx.rng.f(0.2f, 0.55f), 0.75f);
  }
  // volumetric flames for the close shots
  if (p.fire > 0 && fx.ren) {
    Fluid& fl = fx.ren->fluid;
    auto em = [&](vec3 at, float r, float temp) {
      Emitter e;
      e.pos = at;
      e.radius = r * s;
      e.vel = vel * 0.8f + back * (6 * s);
      e.temp = temp * p.fire;
      e.smoke = 0.08f;
      e.noise = 1.4f;
      fl.emit(e);
    };
    em(tailBase(), 1.3f, 1.4f);
    for (int sd = -1; sd <= 1; sd += 2) {
      em(wingTip(sd), 0.8f, 1.1f);
      em(lerp(wrist(sd), wingTip(sd), 0.3f) + back * (2.5f * s), 0.9f, 0.9f);
    }
    em(tail[3][7], 1.1f, 1.0f);
  }
  // the wings push the air: fog parts, water ripples, spray lifts
  float prevB = std::floor((prevPhase - PI) / TAU), nowB = std::floor((phase - PI) / TAU);
  if (nowB > prevB && p.fold < 0.6f && p.flapAmp > 0.2f) {
    fx.sound("wing", center(), 0.9f * std::min(1.6f, std::pow(s, 0.5f)), s);
    float alt = p.pos.y - fx.waterLevel;
    if (fx.water && alt < 34 * s && fx.ren) {
      float k = 1 - alt / (34 * s);
      for (int sd = -1; sd <= 1; sd += 2) {
        vec3 w = wrist(sd);
        fx.ren->addRipple({w.x, w.z}, 3.2f * s, -0.55f * k);
        if (alt < 17 * s)
          for (int i = 0; i < int(46 * k); i++) {
            vec3 at(w.x + fx.rng.f(-4, 4) * s, fx.waterLevel + 0.1f, w.z + fx.rng.f(-4, 4) * s);
            vec3 out = normalize(vec3(at.x - w.x, 0, at.z - w.z) + vec3(0.001f));
            fx.droplet(at, out * fx.rng.f(3, 13) + vec3(0, fx.rng.f(2, 8) * k, 0), fx.rng.f(0.05f, 0.16f), 1.6f);
          }
      }
    }
  }
}

void Phoenix::shedFeathers(vec3 at, int n, float speed, float spread, FX& fx) {
  for (int i = 0; i < n; i++) {
    Loose f;
    f.p = at + fx.rng.ball() * spread;
    f.v = fx.rng.dir() * (speed * std::pow(fx.rng.f(), 0.5f)) + vec3(0, fx.rng.f(0, speed * 0.4f), 0);
    f.axis = fx.rng.dir();
    f.angle = fx.rng.f(0, TAU);
    f.spin = fx.rng.f(-9, 9);
    f.len = fx.rng.f(0.5f, 2.3f) * std::min(1.5f, pose.scale);
    f.seed = fx.rng.f();
    f.age = 0;
    f.heat = fx.rng.f(0.6f, 1.05f);
    f.floating = false;
    loose.push_back(f);
  }
}

void Phoenix::burst(FX& fx) {
  float s = pose.scale;
  vec3 c = center();
  shedFeathers(c, 260, 26 * s, 4 * s, fx);
  float sr = std::sqrt(std::max(1.0f, s));
  for (int i = 0; i < 420; i++) {
    vec3 d = fx.rng.dir();
    fx.ember(c + d * (fx.rng.f(0.5f, 3.2f) * s), d * (fx.rng.f(8, 42) * s), fx.rng.f(0.045f, 0.135f) * sr, 0.92f, fx.rng.f(0.8f, 2.6f));
  }
  for (int i = 0; i < 32; i++) {
    vec3 d = fx.rng.dir();
    fx.firePuff(c + d * (2.6f * s), d * (fx.rng.f(6, 26) * s), fx.rng.f(0.85f, 2.1f) * sr, fx.rng.f(0.26f, 0.72f), 0.52f);
  }
  for (int i = 0; i < 24; i++) {
    vec3 d = fx.rng.dir();
    fx.smoke(c + d * (3.2f * s), d * (fx.rng.f(4, 16) * s), fx.rng.f(1.4f, 3.0f) * sr, fx.rng.f(0.6f, 1.4f), {0.06f, 0.03f, 0.02f}, 0.52f);
  }
  fx.sparkBurst(c, 160, 48 * s, 0.065f * sr);
  fx.flash(c, vec3(1.0f, 0.48f, 0.14f) * (18 * sr), 68 * sr, 0.03f, 0.42f);
}

void Phoenix::place(Scene& s, GpuMesh* m, const mat4& model, int mat, vec4 params, vec4 tint, int flags) {
  if (pi >= prevM.size()) prevM.push_back(model);
  mat4 prev = snapPrev ? model : prevM[pi];
  prevM[pi] = model;
  pi++;
  s.add(m, model, prev, {float(mat), params.x, params.y, params.z}, tint, flags);
}

void Phoenix::draw(Scene& sc, std::vector<PInst>& parts, Env& env, float t, const Camera& cam) {
  const PhoenixPose& p = pose;
  float s = p.scale;
  const int FF = F_TWOSIDED | F_NOCUBE;
  // loose feathers outlive the bird
  for (const Loose& f : loose) {
    mat4 r = f.floating ? translate(f.p) * rotY(f.seed * TAU + t * 0.05f) : translate(f.p) * rotAxis(f.axis, f.angle);
    float left = f.floating ? 1.0f : 1.0f - smooth(2.2f + f.seed * 1.6f, 3.4f + f.seed * 1.6f, f.age);
    if (left <= 0.01f) continue;
    float len = f.len * left;
    mat4 m = r * translate({0, 0, -len * 0.5f}) * scale(vec3(len * 0.17f, len, len));
    float fade = f.floating ? std::max(0.18f, 1.0f - f.age * 0.06f) : 1.0f;
    sc.add(&feather, m, m, {float(M_FEATHER), f.floating ? 0.03f : 0.24f, f.seed, f.heat}, {p.white, 0, 1.0f, 0.9f * fade}, FF);
  }
  if (!p.visible) { snapPrev = true; return; }
  pi = 0;
  solve();
  vec4 look(p.white, p.dim, 0, p.intensity);

  auto featherAt = [&](vec3 base, vec3 dir, vec3 nrm, float len, float wid, float curl, float seed, float heat, float gain) {
    vec3 z = normalize(dir);
    vec3 y = nrm - z * dot(nrm, z);
    float l = length(y);
    y = l > 1e-4f ? y / l : anyPerp(z);
    vec3 x = cross(y, z);
    mat4 m = root * basis(x * wid, y * len, z * len, base);
    place(sc, &feather, m, M_FEATHER, {curl, seed, heat * p.heat, 0}, {look.x, look.y, 0, look.w * gain}, FF);
  };

  // ---- wings
  float down = std::max(0.0f, -std::cos(phase));
  for (int side = -1; side <= 1; side += 2) {
    float sx = float(side);
    auto M = [&](vec3 v) { return vec3(v.x * sx, v.y, v.z); };
    vec3 j0 = J[0], j1 = J[1], j2 = J[2], j3 = J[3];
    float pitch = (0.34f + 0.20f * std::sin(phase + 1.2f) * sat(p.flapAmp * 2)) * (1 - foldNow) * (1 - p.wrap);
    auto backOf = [&](vec3 a, vec3 b, vec3 n) {
      vec3 d = normalize(b - a);
      vec3 bk = normalize(normalize(cross(n, d)) - n * pitch);
      return normalize(lerp(bk, vec3(0.10f, -0.05f, -1.0f), sat(foldNow * 0.85f + p.sweep * 0.5f) * (1 - p.wrap)));
    };
    vec3 bH = backOf(j0, j1, Nn[0]), bF = backOf(j1, j2, Nn[1]), bW = backOf(j2, j3, Nn[2]);
    vec3 dW = normalize(j3 - j2);
    Rng g(side > 0 ? 11 : 23);
    auto F = [&](vec3 base, vec3 dir, vec3 n, float len, float wid, float curl, float heat, float gain = 1.0f) {
      float seed = g.f();
      vec3 jit = vec3(0, std::sin(t * 5.3f + seed * 30) * 0.018f, 0);
      featherAt(M(base), M(normalize(dir + jit)), M(n), len, wid, curl, seed, heat, gain);
    };
    // primaries: the long fingers
    for (int k = 0; k < 13; k++) {
      float u = k / 12.0f;
      vec3 base = lerp(j2, j3, u) - Nn[2] * (0.015f * k);
      float spread = std::pow(u, 1.25f) * (0.93f - 0.35f * foldNow);
      vec3 dir = normalize(lerp(bW, dW, spread));
      float len = 4.1f + 2.5f * std::sin(u * 0.80f * PI);
      F(base, dir - Nn[2] * 0.035f, Nn[2], len, 0.86f - 0.22f * u, 0.03f + 0.13f * down * u, 0.80f + 0.06f * u);
    }
    // secondaries
    for (int k = 0; k < 17; k++) {
      float u = (k + 0.4f) / 17.0f;
      vec3 base = lerp(j1, j2, u) - Nn[1] * (0.012f * (17 - k));
      vec3 dir = normalize(lerp(bH, bF, std::min(1.0f, u * 2.2f)) * (1 - u * 0.15f) + bW * (u * 0.15f));
      F(base, dir - Nn[1] * 0.05f, normalize(lerp(Nn[1], Nn[2], u * u)), 3.75f + 0.5f * u, 0.92f, 0.02f + 0.04f * down, 0.76f);
    }
    // tertials
    for (int k = 0; k < 9; k++) {
      float u = (k + 0.3f) / 9.0f;
      vec3 base = lerp(j0, j1, u) - Nn[0] * (0.01f * (9 - k));
      vec3 dir = normalize(lerp(vec3(-0.18f, -0.03f, -1.0f), bH, u));
      F(base, dir - Nn[0] * 0.05f, Nn[0], 2.9f + 0.9f * u, 0.98f, 0.03f, 0.68f);
    }
    // coverts: three rows over, one row under
    struct Row { int n; float len, wid, lift, fwd, heat; };
    const Row rows[3] = {{30, 2.05f, 0.66f, 0.13f, 0.05f, 0.64f}, {38, 1.35f, 0.54f, 0.25f, 0.22f, 0.56f}, {48, 0.85f, 0.42f, 0.34f, 0.36f, 0.50f}};
    float L0 = kH, L1 = kF, L2 = kW * 0.92f;
    auto along = [&](float u, vec3& pos, vec3& bk, vec3& n) {
      float d = u * (L0 + L1 + L2);
      if (d < L0) { float v = d / L0; pos = lerp(j0, j1, v); bk = lerp(bH, bH, v); n = Nn[0]; }
      else if (d < L0 + L1) { float v = (d - L0) / L1; pos = lerp(j1, j2, v); bk = bF; n = lerp(Nn[0], Nn[1], sat(v * 3)); }
      else { float v = (d - L0 - L1) / L2; pos = lerp(j2, lerp(j2, j3, 0.92f), v); bk = normalize(lerp(bW, dW, v * 0.7f)); n = lerp(Nn[1], Nn[2], sat(v * 3)); }
    };
    for (int r = 0; r < 3; r++) {
      for (int k = 0; k < rows[r].n; k++) {
        float u = (k + 0.5f) / rows[r].n;
        vec3 pos, bk, n;
        along(u, pos, bk, n);
        n = normalize(n);
        vec3 base = pos + n * rows[r].lift - bk * rows[r].fwd;
        float taper = 1.0f - 0.35f * smooth(0.75f, 1.0f, u);
        F(base, bk - n * (0.07f + r * 0.02f), n, rows[r].len * taper * g.f(0.9f, 1.12f), rows[r].wid, 0.01f, rows[r].heat + g.f(-0.05f, 0.07f));
      }
    }
    for (int k = 0; k < 30; k++) {  // underwing coverts
      float u = (k + 0.5f) / 30;
      vec3 pos, bk, n;
      along(u, pos, bk, n);
      n = normalize(n);
      F(pos - n * 0.14f, bk + n * 0.04f, -n, 1.9f * g.f(0.8f, 1.15f), 0.62f, 0.0f, 0.74f);
    }
    // leading edge fluff and the alula
    for (int k = 0; k < 36; k++) {
      float u = (k + 0.5f) / 36;
      vec3 pos, bk, n;
      along(u, pos, bk, n);
      n = normalize(n);
      F(pos - bk * 0.45f + n * 0.12f, bk + n * 0.12f, n, 0.62f, 0.30f, -0.05f, 0.46f + g.f(0, 0.1f));
    }
    for (int k = 0; k < 4; k++)
      F(j2 + Nn[2] * 0.30f + dW * (0.2f * k), normalize(dW + bW * (0.25f + 0.15f * k)), Nn[2], 1.9f - 0.3f * k, 0.32f, 0.02f, 0.9f);
  }

  // ---- torso and its plumage
  place(sc, &torso, root, M_PHOENIX, {0, 0, 0.60f * p.heat, 0}, look, F_NOCUBE);
  for (const Body& b : bodyFeathers) {
    float ruffle = vnoise(vec3(b.p.z * 1.3f - t * 5.0f, b.seed * 20, 0));
    vec3 dir = normalize(vec3(0, 0, -1) + b.n * (0.28f + 0.22f * ruffle + 0.25f * sat(down - 0.5f)));
    featherAt(b.p, dir, b.n, b.len, b.wid, 0.04f, b.seed, b.heat, 1.0f);
  }
  // ---- neck
  {
    neckMesh = Mesh();
    std::vector<vec3> pts;
    for (int i = 0; i <= 14; i++) pts.push_back(bezier(neckPts[0], neckPts[1], neckPts[2], neckPts[3], i / 14.0f));
    buildTube(neckMesh, pts, [](float u) { return lerpf(0.82f, 0.40f, u); }, 14, {0, 1, 0}, false, true);
    neckGpu.upload(neckMesh, true);
    place(sc, &neckGpu, root, M_PHOENIX, {0, 0, 0.62f * p.heat, 0}, look, F_NOCUBE | F_NOCULL);
    Rng g(55);
    for (int row = 0; row < 17; row++) {
      float u = row / 17.0f;
      vec3 c = bezier(neckPts[0], neckPts[1], neckPts[2], neckPts[3], u);
      vec3 d = normalize(bezier(neckPts[0], neckPts[1], neckPts[2], neckPts[3], u + 0.05f) - c);
      vec3 a = anyPerp(d), b2 = cross(d, a);
      float r = lerpf(0.86f, 0.46f, u);
      for (int k = 0; k < 17; k++) {
        float th = TAU * (k + (row % 2) * 0.5f) / 17;
        vec3 n = a * std::cos(th) + b2 * std::sin(th);
        float seed = g.f();
        float ruff = vnoise(vec3(u * 4 - t * 4.5f, seed * 9, 0));
        featherAt(c + n * (r * 0.9f), normalize(-d + n * (0.22f + 0.18f * ruff)), n, lerpf(1.15f, 0.55f, u), lerpf(0.40f, 0.22f, u), 0.05f, seed,
                  0.56f + 0.25f * u + g.f(-0.04f, 0.06f), 1.0f);
      }
    }
  }
  // ---- head, beak, eyes
  mat4 hm = root * headM;
  place(sc, &skull, hm, M_PHOENIX, {2, 0, 0.62f * p.heat, 0}, {look.x, look.y, 0, look.w * 0.80f}, F_NOCUBE);
  place(sc, &beakUp, hm, M_PHOENIX, {1, 0, 1.02f * p.heat, 0}, {look.x, look.y, 0, look.w}, F_NOCUBE);
  // fine plumage over the skull, sweeping back from the beak and around the eyes
  for (const Body& b : headFeathers) {
    float ruffle = vnoise(vec3(b.p.z * 3.0f - t * 6.0f, b.seed * 20, 0));
    vec3 dir = normalize(vec3(0, -0.05f, -1) + b.n * (0.20f + 0.20f * ruffle));
    featherAt(xform(headM, b.p), xformDir(headM, dir), xformDir(headM, b.n), b.len, b.wid, 0.02f, b.seed, b.heat, 0.92f);
  }
  mat4 jaw = hm * translate({0, -0.12f, 0.55f}) * rotX(p.beak * 0.72f) * translate({0, 0.12f, -0.55f});
  place(sc, &beakLo, jaw, M_PHOENIX, {1, 0, 0.88f * p.heat, 0}, {look.x, look.y, 0, look.w * 0.8f}, F_NOCUBE);
  if (p.beak > 0.15f)
    place(sc, &eyeBall, hm * translate({0, -0.24f, 0.80f}) * scale(vec3(0.12f, 0.09f, 0.34f)), M_GLOW, {0, 0, 0, 0}, {1.0f, 0.55f, 0.12f, 1.3f * p.beak}, F_NOCUBE | F_NOSHADOW);
  for (int side = -1; side <= 1; side += 2) {
    place(sc, &eyeBall, hm * translate({side * 0.435f, 0.10f, 0.485f}) * scale(vec3(0.085f, 0.088f, 0.12f)), M_GLOW, {0.35f, 0, 0, 0},
          {1.0f, 0.97f, 0.90f, 11.0f * (1 - p.dim)}, F_NOCUBE | F_NOSHADOW);
    vec3 ep = xform(hm, {side * 0.52f, 0.11f, 0.52f});
    if (dot(cam.pos - ep, xformDir(hm, {float(side), 0, 0.6f})) > 0)
      parts.push_back({{ep, 0.36f * s}, {0, 0, 0, 0}, {vec3(1.0f, 0.93f, 0.80f) * (0.75f * (1 - p.dim)), 0}, {float(P_GLOW), 0, 0.2f, 0}});
  }
  // crest
  {
    Rng g(7);
    for (int k = 0; k < 15; k++) {
      float u = k / 14.0f;
      float sideX = (k % 3 - 1) * 0.17f;
      vec3 base = xform(headM, {sideX, 0.46f - 0.10f * u, 0.38f - 0.75f * u});
      vec3 dir = xformDir(headM, normalize(vec3(sideX * 1.2f, 0.55f - 0.35f * u, -1.0f)));
      vec3 n = xformDir(headM, {0, 1, 0.5f});
      float len = 1.1f + 2.3f * std::sin((u * 0.8f + 0.15f) * PI) * (k % 3 == 1 ? 1.0f : 0.65f);
      featherAt(base, dir, n, len, 0.24f, 0.18f + 0.05f * std::sin(t * 4 + k), g.f(), 0.92f, 1.05f);
    }
    for (int side = -1; side <= 1; side += 2)
      for (int k = 0; k < 14; k++) {  // cheek feathers
        float a = k / 13.0f * 2.6f - 1.3f;
        vec3 base = xform(headM, {side * 0.46f * std::cos(a), 0.46f * std::sin(a), -0.15f});
        featherAt(base, xformDir(headM, normalize(vec3(side * 0.28f, std::sin(a) * 0.35f, -1))), xformDir(headM, {side * std::cos(a), std::sin(a), 0.2f}), 0.95f, 0.28f, 0.06f, g.f(), 0.7f, 1.0f);
      }
  }
  // legs tucked beneath, talons ready
  for (int side = -1; side <= 1; side += 2) {
    vec3 hip(side * 0.55f, -0.85f, -0.6f), foot(side * 0.62f, -1.75f, -1.35f + std::sin(phase) * 0.12f);
    for (int k = 0; k < 14; k++) {
      float a = TAU * k / 14;
      vec3 n(std::cos(a), 0, std::sin(a));
      featherAt(hip + n * 0.22f, normalize(foot - hip + n * 0.25f), n, 1.0f, 0.34f, 0.0f, k * 0.071f, 0.6f, 1.0f);
    }
    place(sc, &talon, root * translate(foot) * rotX(0.55f), M_PHOENIX, {1, 0, 0.98f * p.heat, 0}, {look.x, look.y, 0, look.w * 0.9f}, F_NOCUBE);
  }
  // ---- tail fan
  {
    Rng g(29);
    for (int k = 0; k < 16; k++) {
      float u = k / 15.0f * 2 - 1;
      float a = u * (0.16f + p.tailFan * 0.62f);
      vec3 base(u * 0.42f, 0.05f + 0.05f * (k % 2), -2.8f);
      vec3 dir(std::sin(a), -0.10f + 0.04f * std::sin(t * 2.2f + k), -std::cos(a));
      featherAt(base, dir, {0, 1, 0}, 5.8f - 2.0f * std::fabs(u) + g.f(-0.4f, 0.4f), 1.05f, 0.05f, g.f(), 0.80f, 1.0f);
    }
  }
  // ---- comet streamers
  mat4 inv = inverse(root);
  for (int k = 0; k < NS; k++) {
    for (int i = 0; i + 1 < NP; i++) {
      float u = float(i) / (NP - 1);
      vec3 a = xform(inv, tail[k][i]), b = xform(inv, tail[k][i + 1]);
      vec3 d = b - a;
      float l = length(d);
      if (l < 1e-4f) continue;
      float wid = (0.95f - 0.72f * u) * (k == 3 ? 1.35f : 1.0f) * (0.8f + 0.3f * std::sin(i * 1.7f + k));
      vec3 n = normalize(vec3(std::sin(i * 0.31f + k - t * 2.0f) * 0.7f, 1.0f, 0.2f));
      featherAt(a - d * 0.2f, d / l, n, l * 2.5f, wid, 0.015f, hash1(k * 100 + i), 0.98f - 0.40f * u, 1.15f - 0.55f * u);
      if (i % 4 == 2 && k % 2 == 1) {
        float fade = (1 - u) * p.intensity * (1 - p.dim);
        parts.push_back({{tail[k][i], (1.5f - u) * s}, {0, 0, 0, 0}, {vec3(1.0f, 0.34f, 0.05f) * (0.16f * fade), 0}, {float(P_GLOW), 0, 0.5f, 0}});
      }
    }
    // the eye-spot at the end of each streamer
    int i = NP - 6;
    vec3 a = xform(inv, tail[k][i]), b = xform(inv, tail[k][i + 3]);
    featherAt(a, normalize(b - a), {0, 1, 0}, 2.4f, 1.05f, 0.02f, hash1(k), 1.12f, 1.1f);
  }
  // ---- aura, light, flare, wind
  vec3 c = center();
  vec3 warm = lerp(vec3(1.0f, 0.46f, 0.12f), vec3(1.0f, 0.93f, 0.82f), p.white);
  parts.push_back({{c, 7.5f * s}, {0, 0, 0, 0}, {warm * (0.085f * p.intensity * (1 - p.dim) * (1 + p.white * 8)), 0}, {float(P_GLOW), 0, 0.1f, 0}});
  env.phoenixOn = p.light > 0.01f;
  env.phoenixPos = c + vec3(0, 1.2f * s, 0);
  float flick = 0.93f + 0.07f * vnoise(vec3(t * 9, 0, 0));
  env.phoenixColor = warm * (17.0f * p.light * flick * std::pow(std::min(s, 6.5f), 1.1f) * (1 - p.dim) * (1 + p.white * 5));
  env.phoenixRadius = 150.0f * std::max(1.0f, std::pow(s, 0.8f));
  env.phoenixSoft = 6.0f * std::min(s, 7.0f);
  if (p.flare > 0.01f) env.flares.push_back({lerp(headPos(), c, 0.4f), p.flare * (1 - p.dim) * (0.75f + p.white), warm * vec3(1.0f, 1.25f, 1.6f), 1.0f});
  if (p.gusts) {
    float amt = 0.35f + 0.55f * down * sat(p.flapAmp * 2);
    for (int side = -1; side <= 1; side += 2) {
      vec3 w = wrist(side);
      if (env.gusts.size() < 14) {
        env.gusts.push_back(vec4(w - vec3(0, 4.5f * s, 0), 7.5f * s));
        env.gustAmt.push_back(amt);
      }
    }
    env.gusts.push_back(vec4(c, 7.0f * s));
    env.gustAmt.push_back(0.5f);
  }
  snapPrev = false;
}
