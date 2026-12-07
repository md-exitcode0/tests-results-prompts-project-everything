// CPU simulation: particles, rigid debris, shockwaves, transient lights, sound event log.
#pragma once
#include "renderer.h"

struct Particle {
  vec3 pos, vel;
  float age = 0, life = 1;
  float size = 0.1f, sizeEnd = 0.1f;
  vec3 color{1}, colorEnd{1};
  float alpha = 0, alphaEnd = 0;
  float gravity = 0, drag = 0, turb = 0, turbScale = 0.2f;
  float stretch = 0;  // seconds of velocity drawn as a streak
  float rot = 0, spin = 0, seed = 0;
  int type = P_GLOW;
  int flags = 0;      // 1 = splashes/dies at the water, 2 = floats on the water, 4 = fades in
  vec3 attract;       // optional point the particle is pulled towards
  float pull = 0;
};

struct Debris {
  GpuMesh* mesh = nullptr;
  vec3 pos, vel, axis{1, 0, 0};
  float angle = 0, spin = 0;
  mat4 orient;        // rotation at spawn
  vec3 scl{1};
  mat4 prev;
  vec4 p0{0, 0, 0, 0}, p1{1, 1, 1, 0};
  float radius = 1;
  float gravity = 18;
  float age = 0, delay = 0;
  float smoke = 0, fire = 0, trailT = 0;
  bool wet = false, dead = false, sink = true, collide = true;
  int flags = 0;
  mat4 model() const { return translate(pos) * rotAxis(axis, angle) * orient * scale(scl); }
};

struct Shock {
  vec3 center;
  float start, speed, strength, life, width;
};
struct Flash {
  vec3 pos, color;
  float radius, start, attack, decay;
};

struct SoundEvent {
  float t;
  std::string name;
  float gain, pan, param;
};

struct FX {
  Renderer* ren = nullptr;
  std::vector<Particle> parts;
  std::vector<Debris> debris;
  std::vector<Shock> shocks;
  std::vector<Flash> flashes;
  std::vector<SoundEvent>* sounds = nullptr;
  bool logSounds = false;
  float time = 0;
  float filmTime = 0;      // sounds are stamped on the film's clock, which slow motion does not stretch
  float waterLevel = 0;
  bool water = true;
  vec3 wind{1.2f, 0, 0.5f};
  Rng rng{7};
  vec3 listener{0, 10, 50};
  vec3 listenerRight{1, 0, 0};

  void clear() { parts.clear(); debris.clear(); shocks.clear(); flashes.clear(); }
  void sound(const char* name, vec3 where, float gain = 1, float param = 0);
  void soundGlobal(const char* name, float gain = 1, float param = 0);

  Particle& add() { parts.emplace_back(); parts.back().seed = rng.f(); parts.back().rot = rng.f() * TAU; return parts.back(); }

  // effects
  void ember(vec3 p, vec3 v, float size, float heat = 1.0f, float life = 1.5f);
  void spark(vec3 p, vec3 v, float size, vec3 color, float life = 0.6f);
  void sparkBurst(vec3 p, int n, float speed, float size, float life = 0.9f);
  void firePuff(vec3 p, vec3 v, float size, float life, float heat = 1.0f);
  void smoke(vec3 p, vec3 v, float size, float life, vec3 col = {0.35f, 0.38f, 0.42f}, float alpha = 0.55f);
  void steam(vec3 p, vec3 v, float size, float life, float alpha = 0.35f);
  void droplet(vec3 p, vec3 v, float size, float life = 2.5f);
  void splash(vec3 p, float size, bool silent = false);
  void dust(vec3 p, float radius, int n);
  void venom(vec3 p, vec3 v, float size, float life);
  void bubble(vec3 p, vec3 v, float size, float life);
  void explosion(vec3 p, float size);
  void shockwave(vec3 c, float speed, float strength, float life = 4.0f, float width = 4.0f);
  void flash(vec3 p, vec3 color, float radius, float attack, float decay);
  Debris& addDebris(GpuMesh* m, vec3 pos, vec3 vel, float radius);

  void update(float dt, float t);
  void draw(Scene& s, std::vector<PInst>& out, Env& env);
  // positions of expanding shockwaves so other systems can react to them
  float shockAt(vec3 p) const;
};
