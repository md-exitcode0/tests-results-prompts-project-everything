#include "fx.h"

void FX::sound(const char* name, vec3 where, float gain, float param) {
  if (!logSounds || !sounds) return;
  vec3 d = where - listener;
  float dist = length(d);
  float pan = dist > 1 ? clampf(dot(d / dist, listenerRight) * 0.9f, -1, 1) : 0;
  float att = clampf(60.0f / (45.0f + dist), 0.15f, 1.2f);
  sounds->push_back({filmTime, name, gain * att, pan, param});
}
void FX::soundGlobal(const char* name, float gain, float param) {
  if (!logSounds || !sounds) return;
  sounds->push_back({filmTime, name, gain, 0, param});
}

void FX::ember(vec3 p, vec3 v, float size, float heat, float life) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life * rng.f(0.6f, 1.4f);
  a.size = size; a.sizeEnd = size * 0.25f;
  a.color = vec3(9.0f, 3.2f, 0.45f) * heat;
  a.colorEnd = vec3(1.6f, 0.12f, 0.0f) * heat;
  a.gravity = -1.2f; a.drag = 1.3f; a.turb = 7; a.turbScale = 0.16f;
  a.stretch = 0.035f;
  a.type = P_EMBER;
}
void FX::spark(vec3 p, vec3 v, float size, vec3 color, float life) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life * rng.f(0.5f, 1.5f);
  a.size = size; a.sizeEnd = size * 0.4f;
  a.color = color; a.colorEnd = color * 0.25f;
  a.gravity = 16; a.drag = 0.8f;
  a.stretch = 0.045f;
  a.type = P_SPARK;
  a.flags = 1;
}
void FX::sparkBurst(vec3 p, int n, float speed, float size, float life) {
  for (int i = 0; i < n; i++) {
    vec3 d = rng.dir();
    spark(p + d * 0.4f, d * speed * rng.f(0.25f, 1.0f), size * rng.f(0.5f, 1.4f), vec3(10.0f, 4.0f, 0.7f), life);
  }
}
void FX::firePuff(vec3 p, vec3 v, float size, float life, float heat) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life * rng.f(0.7f, 1.3f);
  a.size = size * 0.65f; a.sizeEnd = size * 1.5f;
  a.color = vec3(4.6f, 1.45f, 0.16f) * heat;
  a.colorEnd = vec3(0.55f, 0.04f, 0.0f) * heat;
  a.alpha = 0.08f; a.alphaEnd = 0.02f;
  a.gravity = -5; a.drag = 2.2f; a.turb = 9; a.turbScale = 0.1f;
  a.spin = rng.f(-1.5f, 1.5f);
  a.type = P_FIRE;
}
void FX::smoke(vec3 p, vec3 v, float size, float life, vec3 col, float alpha) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life * rng.f(0.7f, 1.3f);
  a.size = size * 0.5f; a.sizeEnd = size * 2.0f;
  a.color = col; a.colorEnd = col * 0.8f;
  a.alpha = alpha; a.alphaEnd = 0;
  a.gravity = -1.0f; a.drag = 1.1f; a.turb = 3; a.turbScale = 0.08f;
  a.spin = rng.f(-0.5f, 0.5f);
  a.type = P_SMOKE;
  a.flags = 4;
}
void FX::steam(vec3 p, vec3 v, float size, float life, float alpha) {
  smoke(p, v, size, life, {0.85f, 0.92f, 0.95f}, alpha);
  parts.back().gravity = -4.5f;
  parts.back().type = P_STEAM;
  parts.back().turb = 6;
}
void FX::droplet(vec3 p, vec3 v, float size, float life) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life;
  a.size = size; a.sizeEnd = size * 0.7f;
  a.color = {0.62f, 0.86f, 0.98f}; a.colorEnd = a.color;
  a.alpha = 0.42f; a.alphaEnd = 0.25f;
  a.gravity = 20; a.drag = 0.15f;
  a.stretch = 0.045f;
  a.type = P_DROP;
  a.flags = 1;
}
void FX::splash(vec3 p, float size, bool silent) {
  p.y = waterLevel;
  float s = std::sqrt(size);
  int n = int(clampf(size * 58, 30, 1200));
  for (int i = 0; i < n; i++) {  // crown: a ring thrown up and out
    float a = rng.f() * TAU;
    float r = size * rng.f(0.2f, 0.75f);
    vec3 out(std::cos(a), 0, std::sin(a));
    float up = rng.f(0.35f, 1.0f);
    vec3 v = out * rng.f(1.0f, 4.2f) * s * 1.4f + vec3(0, up * 8.5f * s, 0);
    droplet(p + out * r, v, rng.f(0.025f, 0.075f) * (0.55f + s * 0.24f), 3.5f);
  }
  for (int i = 0; i < int(n * 0.22f); i++) {  // central jet
    vec3 v(rng.f(-1, 1) * s, rng.f(5, 14) * s, rng.f(-1, 1) * s);
    droplet(p + vec3(rng.f(-0.3f, 0.3f), 0, rng.f(-0.3f, 0.3f)) * size, v, rng.f(0.05f, 0.13f) * (0.5f + s * 0.22f), 4);
  }
  for (int i = 0; i < int(4 + size * 1.5f); i++) {
    float a = rng.f() * TAU;
    vec3 out(std::cos(a), 0, std::sin(a));
    smoke(p + out * size * rng.f(0.1f, 0.8f) + vec3(0, size * 0.25f, 0), out * s * rng.f(1, 4) + vec3(0, s * rng.f(1, 5), 0),
          size * rng.f(0.3f, 0.62f), rng.f(0.6f, 1.4f), {0.45f, 0.62f, 0.72f}, 0.20f);
    parts.back().gravity = 3.5f;
    parts.back().type = P_FOAM;
  }
  if (ren) {
    ren->addRipple({p.x, p.z}, size * 0.9f, clampf(0.22f * size, 0.15f, 1.6f));
  }
  if (!silent) sound(size > 3 ? "splash_big" : "splash", p, clampf(0.2f + size * 0.1f, 0, 1.2f), size);
}
void FX::dust(vec3 p, float radius, int n) {
  for (int i = 0; i < n; i++) {
    vec3 d = rng.ball();
    smoke(p + d * radius, d * radius * rng.f(0.5f, 2.0f), radius * rng.f(0.4f, 0.9f), rng.f(1.5f, 3.2f),
          {0.30f, 0.34f, 0.36f}, 0.45f);
    parts.back().gravity = 0.8f;
  }
}
void FX::venom(vec3 p, vec3 v, float size, float life) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life;
  size *= 0.24f + 0.75f * rng.f() * rng.f();
  float hot = rng.f();
  a.size = size; a.sizeEnd = size * 0.5f;
  a.color = vec3(0.22f, 1.30f, 0.05f) * (0.30f + 1.7f * hot * hot);
  a.colorEnd = {0.04f, 0.45f, 0.01f};
  a.alpha = 0.85f; a.alphaEnd = 0.3f;
  a.gravity = 17; a.drag = 0.2f;
  a.stretch = 0.048f;
  a.turb = 3.0f; a.turbScale = 0.5f;
  a.type = P_VENOM;
  a.flags = 1;
}
void FX::bubble(vec3 p, vec3 v, float size, float life) {
  Particle& a = add();
  a.pos = p; a.vel = v;
  a.life = life;
  a.size = size; a.sizeEnd = size * 1.25f;
  a.color = {0.18f, 0.55f, 0.42f};
  a.colorEnd = a.color * 0.6f;
  a.alpha = 0.08f; a.alphaEnd = 0.02f;
  a.gravity = -5.5f; a.drag = 2.0f; a.turb = 4; a.turbScale = 0.5f;
  a.type = P_BUBBLE;
  a.flags = 8;  // dies at the surface
}
void FX::explosion(vec3 p, float size) {
  for (int i = 0; i < int(30 + size * 6); i++) {
    vec3 d = rng.dir();
    firePuff(p + d * size * 0.3f, d * size * rng.f(1.0f, 4.5f), size * rng.f(0.25f, 0.65f), rng.f(0.35f, 0.9f), rng.f(0.7f, 1.3f));
  }
  sparkBurst(p, int(80 + size * 22), 8 + size * 6, 0.05f + size * 0.012f, 1.4f);
  for (int i = 0; i < int(20 + size * 5); i++) {
    vec3 d = rng.dir();
    ember(p + d * size * 0.5f, d * size * rng.f(0.5f, 4), 0.05f + size * 0.014f, 1, 2.5f);
  }
  flash(p, vec3(1.0f, 0.46f, 0.12f) * (6 + size * 3), 25 + size * 14, 0.03f, 0.28f);
}
void FX::shockwave(vec3 c, float speed, float strength, float life, float width) {
  shocks.push_back({c, time, speed, strength, life, width});
}
void FX::flash(vec3 p, vec3 color, float radius, float attack, float decay) {
  flashes.push_back({p, color, radius, time, attack, decay});
}
Debris& FX::addDebris(GpuMesh* m, vec3 pos, vec3 vel, float radius) {
  debris.emplace_back();
  Debris& d = debris.back();
  d.mesh = m;
  d.pos = pos;
  d.vel = vel;
  d.radius = radius;
  d.axis = rng.dir();
  d.spin = rng.f(-3, 3);
  d.prev = d.model();
  return d;
}

float FX::shockAt(vec3 p) const {
  float v = 0;
  for (auto& s : shocks) {
    float age = time - s.start;
    if (age < 0 || age > s.life) continue;
    float r = age * s.speed;
    float d = length(vec3(p.x - s.center.x, 0, p.z - s.center.z)) - r;
    v += s.strength * std::exp(-d * d / (s.width * s.width * 4)) * (1 - age / s.life);
  }
  return v;
}

void FX::update(float dt, float t) {
  time = t;
  if (dt <= 0) return;
  // particles
  size_t n = parts.size();
  std::vector<std::pair<vec3, float>> wet;
  for (size_t i = 0; i < n; i++) {
    Particle& a = parts[i];
    a.age += dt;
    if (a.age >= a.life) continue;
    a.vel.y -= a.gravity * dt;
    if (a.drag > 0) a.vel = a.vel * std::exp(-a.drag * dt);
    if (a.turb > 0) a.vel += curlNoise(a.pos * a.turbScale + vec3(0, -t * 0.6f, a.seed * 3)) * (a.turb * dt);
    if (a.pull != 0) {
      vec3 d = a.attract - a.pos;
      a.vel += d * (a.pull * dt / std::max(1.0f, length(d) * 0.12f));
    }
    a.pos += a.vel * dt;
    a.rot += a.spin * dt;
    if (water && (a.flags & 1) && a.pos.y < waterLevel && a.vel.y < 0) {
      a.age = a.life;
      if (a.type == P_DROP && a.size > 0.09f && wet.size() < 24 && (i % 7) == 0) wet.push_back({a.pos, a.size});
      if (a.type == P_VENOM && (i % 4) == 0) wet.push_back({a.pos, -a.size});
    }
    if (water && (a.flags & 2) && a.pos.y < waterLevel + a.size * 0.4f) {
      a.pos.y = waterLevel + a.size * 0.4f;
      a.vel.y = 0;
      a.vel = a.vel * std::exp(-2.0f * dt);
      a.gravity = 0;
      a.turb = 0;
    }
    if ((a.flags & 8) && a.pos.y > waterLevel) a.age = a.life;
  }
  parts.erase(std::remove_if(parts.begin(), parts.end(), [](const Particle& a) { return a.age >= a.life; }), parts.end());
  for (auto& w : wet) {
    if (ren) ren->addRipple({w.first.x, w.first.z}, 0.6f, 0.06f);
    if (w.second < 0) steam(w.first + vec3(0, 0.3f, 0), {0, 1.5f, 0}, 1.2f, 1.4f, 0.22f);
  }

  // rigid debris
  for (auto& d : debris) {
    d.prev = d.model();
    if (d.delay > 0) { d.delay -= dt; continue; }
    d.age += dt;
    d.vel.y -= d.gravity * dt;
    d.pos += d.vel * dt;
    d.angle += d.spin * dt;
    if (d.fire > 0 || d.smoke > 0) {
      d.trailT += dt;
      while (d.trailT > 0.03f) {
        d.trailT -= 0.03f;
        vec3 jit = rng.ball() * d.radius * 0.5f;
        if (d.fire > 0 && !d.wet) {
          firePuff(d.pos + jit, d.vel * 0.15f, d.radius * 0.55f * d.fire, 0.35f, 0.9f);
          if (rng.f() < 0.4f) ember(d.pos + jit, d.vel * 0.2f + rng.dir() * 2, 0.05f, 1, 1.2f);
        }
        if (d.smoke > 0) smoke(d.pos + jit, d.vel * 0.08f, d.radius * d.smoke * 0.7f, 1.2f, {0.3f, 0.32f, 0.34f}, 0.3f);
      }
    }
    if (water && d.collide) {
      if (!d.wet && d.pos.y - d.radius * 0.3f < waterLevel && d.vel.y < 0) {
        d.wet = true;
        splash(d.pos, clampf(d.radius * 0.9f, 0.5f, 9));
        if (d.fire > 0) {
          for (int k = 0; k < 14; k++)
            steam(d.pos + rng.ball() * d.radius, {rng.f(-2, 2), rng.f(3, 9), rng.f(-2, 2)}, d.radius * rng.f(0.8f, 1.6f), 2.2f);
          sound("hiss", d.pos, 1.0f, d.radius);
          d.fire = 0;
          d.smoke = 0;
        }
        d.vel = d.vel * 0.22f;
        d.spin *= 0.25f;
      }
      if (d.wet) {
        d.vel = d.vel * std::exp(-3.0f * dt);
        d.vel.y = std::max(d.vel.y, d.sink ? -3.0f : 0.0f);
        d.gravity = d.sink ? 4.0f : 0.0f;
        if (!d.sink) d.pos.y = lerpf(d.pos.y, waterLevel - d.radius * 0.25f, 1 - std::exp(-2 * dt));
        d.spin *= std::exp(-1.2f * dt);
        if (d.pos.y < waterLevel - d.radius * 3 - 4) d.dead = true;
      }
    } else if (!water && d.collide && d.pos.y < d.radius * 0.35f) {
      d.pos.y = d.radius * 0.35f;
      if (d.vel.y < -6) {
        dust(d.pos, d.radius, 6);
        sound("stone_hit", d.pos, 0.7f, d.radius);
      }
      d.vel = {d.vel.x * 0.5f, -d.vel.y * 0.2f, d.vel.z * 0.5f};
      d.spin *= 0.5f;
    }
  }
  debris.erase(std::remove_if(debris.begin(), debris.end(), [](const Debris& d) { return d.dead; }), debris.end());

  shocks.erase(std::remove_if(shocks.begin(), shocks.end(), [&](const Shock& s) { return t - s.start > s.life; }), shocks.end());
  flashes.erase(std::remove_if(flashes.begin(), flashes.end(), [&](const Flash& f) { return t - f.start > f.attack + f.decay * 5; }),
                flashes.end());
}

void FX::draw(Scene& s, std::vector<PInst>& out, Env& env) {
  for (auto& d : debris) {
    if (d.delay > 0) continue;
    mat4 m = d.model();
    s.add(d.mesh, m, d.prev, d.p0, d.p1, d.flags);
  }
  out.reserve(out.size() + parts.size());
  for (auto& a : parts) {
    float u = sat(a.age / a.life);
    float size = lerpf(a.size, a.sizeEnd, a.type == P_SMOKE || a.type == P_STEAM || a.type == P_FOAM ? easeOut(u) : u);
    vec3 col = lerp(a.color, a.colorEnd, u);
    float alpha = lerpf(a.alpha, a.alphaEnd, u);
    float fade = 1.0f - smooth(0.65f, 1.0f, u);
    if (a.flags & 4) fade *= smooth(0.0f, 0.12f, u);
    if (a.type == P_FIRE) fade *= smooth(0.0f, 0.08f, u);
    PInst p;
    p.posSize = {a.pos, size};
    p.velStretch = {a.vel * a.stretch, 0};
    vec3 c = col * fade;
    float al = alpha * fade;
    if (a.type == P_SMOKE || a.type == P_STEAM || a.type == P_FOAM || a.type == P_DROP || a.type == P_ASH) c = col * al;  // premultiplied
    p.color = {c, al};
    p.params = {float(a.type), a.rot, a.seed, u};
    out.push_back(p);
  }
  // water rings and transient light from shockwaves
  for (auto& sh : shocks) {
    float age = time - sh.start;
    if (age < 0) continue;
    float k = 1 - age / sh.life;
    if (env.shocks.size() < 8) env.shocks.push_back({sh.center.x, sh.center.z, age * sh.speed, sh.strength * k * k});
  }
  for (auto& f : flashes) {
    float age = time - f.start;
    float k = age < f.attack ? age / std::max(1e-4f, f.attack) : std::exp(-(age - f.attack) / f.decay);
    if (k > 0.004f) env.lights.push_back({f.pos, f.radius, f.color * k, 3.0f});
  }
}
