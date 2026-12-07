// The director: one deterministic timeline that drives the camera, the creatures,
// the city and every effect from the first firefly to the last.
#pragma once
#include "hydra.h"
#include "phoenix.h"
#include "world.h"
#include <memory>

constexpr int FPS = 60;
constexpr int FRAMES = 90 * FPS;
vec3 meteorAt(float t);   // the Phoenix's fall out of the moon

struct FireSpot {
  vec3 pos;
  float size, until;
};

struct Film {
  Renderer ren;
  World world;
  std::unique_ptr<World> pristine;   // the city as the film found it, for the loop
  Phoenix ph;
  Hydra hy;
  FX fx;
  std::vector<SoundEvent> sounds;

  // clocks: T is the film's, S is the simulation's (slow motion bends it)
  int frame = -1;
  float T = 0, S = 0, dt = 1.0f / FPS, waterAcc = 0;

  Camera cam, prevCam;
  Env env;
  PhoenixPose pose;
  Scene scene;
  std::vector<PInst> parts;
  bool cutNow = false;
  int shot = -1;

  float trauma = 0;
  float impactFrames = 0;
  vec3 impactAt;
  float flashV = 0, flashDecay = 4;
  std::vector<FireSpot> fires;
  Rng rng{4242};

  void init(float superSample);
  // advance one film frame; picture is produced only when 'draw' is set
  void step(bool draw, bool fluidOn);

 private:
  // helpers
  bool at(float t) const;
  bool in(float a, float b) const { return T >= a - 1e-4f && T < b - 1e-4f; }
  float u(float a, float b) const { return sat((T - a) / (b - a)); }
  void cut(int id);
  void look(vec3 pos, vec3 target, float fov, float aperture = 0, float focus = -1);
  void shake(float a) { trauma = std::min(1.4f, trauma + a); }
  void impact(vec3 where, float frames = 4);
  void flashScreen(float a, float decay = 6) { flashV = std::max(flashV, a); flashDecay = decay; }
  void fly(const std::vector<Key>& k, float rollScale = 1);
  void drive(int head, vec3 target, float speed = 0, float jaw = -1);
  void aim(int head, vec3 at, float w = 1);
  float slowRate() const;

  // staging
  void direct();
  void ambience();
  void opening(float time);

  void act1();   // 0  - 15   silence, the meteor, the rising
  void act2();   // 15 - 23   first strike
  void act3();   // 23 - 38.5 chase and venom
  void act4();   // 38.5 - 54.5 three necks, the bite, the drowning
  void act5();   // 54.5 - 71.5 black water, rebirth, escalation
  void act6();   // 71.5 - 90   the end of the world, and the beginning

  // props that the choreography carries around
  mat4 swordM;
  bool swordFlying = false;
  int swordHead = -1;
  bool domeFlying = false, domeBroken = false;
  vec3 domeP, domeV, domeAxis;
  float domeAngle = 0;
  vec3 sweepA, sweepB;
  float lineStart = -100;
  vec3 cutPts[3];
  vec3 boltFrom, boltTo;
  float boltStart = -100;
  vec3 stumpCam, followCam;
  std::vector<int> horde;
  bool drawWorld = true;
  float shakeScale = 1, drift = 1;
  vec3 gazeAt{0, 34, 10};
  std::vector<vec4> lastGusts;
  std::vector<float> lastGustAmt;
  float ltStart = -100, ltNext = 12;
  vec3 ltDir{0.5f, 0.25f, -0.8f};
  vec3 meteorPrev;
  vec3 savedRoot[8];
  float savedLen[8] = {};
  int giant = -1, thrower = -1;

  Camera shaken() const;
  void render();
  void loopPass();
  void renderWithImpact(const Camera& rc);
 public:
  void drawOverlay(const Camera& rc);
  void probe(const Camera& c);   // redraw the present moment from another camera (for review)
};
