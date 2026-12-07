// The drowned city: layout, ropes and cloth, creatures that live there, the moons.
#pragma once
#include "assets.h"
#include "fx.h"

struct Column {
  vec3 pos;
  float yaw = 0, scl = 1, tilt = 0, tiltDir = 0;
  float height = 1;   // extra vertical stretch
  int kind = 0;       // 0 whole, 1 broken, 2 stump
  bool smashed = false;
};
struct Mushroom { vec3 pos; float size, yaw; int variant; vec3 color; };
struct Bridge {
  vec3 a, b;
  float width = 4.2f;
  int n = 36;
  float rest = 1;
  std::vector<vec3> L, R, Lp, Rp;
  int snap = -1;      // link that has parted
  bool gone = false;
  void reset();
};
struct Lantern {
  vec3 anchor;
  int bridge = -1, node = 0;
  float len = 4, size = 1;
  vec3 color;
  std::vector<vec3> p, pp;
};
struct Banner {
  vec3 top, right;
  float width = 3, height = 12;
  vec3 color;
  float seed = 0;
  int bridge = -1, node = 0;
  std::vector<vec3> p, pp;
};
struct Bat { vec3 p, v; float phase, scl; float born; };
struct Raven { vec3 perch; float yaw, phase; vec3 p, v; bool flying = false; float t0 = 0; vec3 look; };
struct Deer { float s, speed, lane, phase, delay; };
struct Fish { vec3 p, v, home; float phase, size; };

struct WorldOptions {
  bool swordInHand = true;
  bool dome = true;
  float melt = 0, meltCool = 0;
  float moonScale = 1;
  float moonShatter = -1;  // film time of the shatter, <0 = not yet
  bool moonVisible = true;
  bool life = true;
  bool props = true;       // bridges, lanterns, banners
};

struct World {
  Assets as;
  WorldOptions opt;

  // landmarks used by the choreography
  vec3 swordKingPos{64, 0, -158};
  float swordKingYaw = -0.38f, swordKingScale = 1.18f;
  vec3 meltKingPos{-70, -13, -30};
  float meltKingYaw = 1.23f, meltKingScale = 1.12f;
  vec3 templePos{-80, 0, -116};
  Path chase;

  std::vector<Column> columns;
  std::vector<Mushroom> mushrooms;
  std::vector<Bridge> bridges;
  std::vector<Lantern> lanterns;
  std::vector<Banner> banners;
  std::vector<Bat> bats;
  std::vector<Raven> ravens;
  std::vector<Deer> deer;
  float deerStart = -1;
  std::vector<Fish> fishes;
  std::vector<vec3> flies;

  void init();
  void reset(float t);
  void update(float dt, float t, FX& fx, const Env& env, vec3 interest);
  void draw(Scene& s, Env& env, std::vector<PInst>& parts, float t, const Camera& cam, FX& fx);

  // events
  void smashColumn(int i, vec3 dir, float power, FX& fx);
  int columnNear(vec3 p, float maxDist) const;
  void snapBridge(int i, int link, vec3 impulse, FX& fx);
  void burstBats(float t, int n, FX& fx);
  void startDeer(float t);
  void scareRavens(vec3 at, float radius, float t, FX& fx);
  void scatterFish(vec3 at, float radius);
  void throwDome(vec3 velocity, vec3 spinAxis, FX& fx);

  // where the sword and the face are
  mat4 swordKingModel() const { return translate(swordKingPos) * rotY(swordKingYaw) * scale(swordKingScale); }
  mat4 swordRest() const { return swordKingModel() * translate({13.0f, 32.5f, 6.4f}); }
  mat4 meltKingModel() const { return translate(meltKingPos) * rotY(meltKingYaw) * scale(meltKingScale); }
  vec3 meltFace() const { return xform(meltKingModel(), {0, 39.5f, 4.6f}); }
  vec3 moonCenter(const Env& e) const { return normalize(e.moonDir) * 3200.0f; }

 private:
  Mesh ropeMesh, bannerMesh;
  GpuMesh ropeGpu, bannerGpu;
  void drawMoon(Scene& s, Env& env, float t);
  void drawBurnt(Scene& s, Env& env, std::vector<PInst>& parts, float t, const Camera& cam);
};
