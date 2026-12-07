// The Hydra: a mountain of a body, necks rebuilt every frame, heads that think for themselves.
#pragma once
#include "assets.h"
#include "fx.h"

enum HeadKind { H_CROWNED = 0, H_HORNED, H_SCARRED, H_BLIND, H_ARMORED, H_FRILLED, H_GHARIAL, H_KINDS };

struct Neck {
  vec3 p0, p1, p2, p3;
  vec3 at(float u) const { return bezier(p0, p1, p2, p3, u); }
  vec3 tangent(float u) const { return normalize(at(std::min(1.0f, u + 0.02f)) - at(std::max(0.0f, u - 0.02f))); }
};

struct Head {
  int kind = 0;
  float size = 1;
  vec3 root, rootDir{0, 1, 0};
  vec3 home;
  vec3 pos, vel, fwd{0, 0, 1}, look;
  float jaw = 0, jawV = 0, lid = 0;
  float seed = 0, delay = 0.3f, rate = 1;
  float roarStart = -100, roarDur = 0, roarGain = 1;
  float roll = 0;
  // direction from the choreography; ctrl decays unless refreshed every step
  float ctrl = 0;
  vec3 target, aim;
  float aimW = 0;
  float jawCmd = -1;
  float speed = 0;          // spring rate override
  bool freeRoot = false;    // neck rises from the water wherever 'root' says (the chase)
  // life
  int parent = -1;          // grows out of this stump
  float born = -1000, grow = 1;
  float growDur = 2.1f;
  float headScale = 1;
  float cut = 1;            // fraction of neck left; < 1 means beheaded
  float cutTime = -1000;
  float venom = 0;
  float spark = 0;          // electricity
  bool hidden = false;
  bool sacBurst = false;
  Neck neck;
  float length = 30;
};

struct SeveredPiece {
  std::vector<vec3> p, pp;
  std::vector<float> r;
  int kind;
  float size, born;
  vec3 hp, hv, axis;
  float angle, spin;
  mat4 orient;
  bool wet = false;
  float sink = 0;
};

struct Hydra {
  std::vector<Head> heads;
  std::vector<SeveredPiece> fallen;
  vec3 bodyPos{0, 0, -34};
  float bodyScale = 1;
  float rise = 1;           // 0 = wholly submerged
  float agitation = 0;      // thrashing
  float time = 0;
  bool visible = true;
  bool showBody = true;

  void build(Assets* a);
  void reset();             // the original seven
  void update(float dt, float t, FX& fx, vec3 enemy);
  void draw(Scene& s, std::vector<PInst>& parts, Env& env, float t, const Camera& cam);

  int addHead(int kind, float size, vec3 root, vec3 home, float seed);
  void roar(int i, float t, float dur, float gain, FX& fx);
  void sever(int i, float u, vec3 blow, float t, FX& fx);
  void regrow(int stump, int n, float t, float spread, FX& fx);
  int alive() const;
  // the one small head that comes after the end of the world
  void drawSprout(Scene& s, std::vector<PInst>& parts, vec3 base, float emerge, vec3 lookTo, float lid, float tilt, float t);

  vec3 headPos(int i) const { return heads[i].pos; }
  mat4 headMatrix(const Head& h) const;
  vec3 mouth(int i) const { return xform(headMatrix(heads[i]), {0, -0.55f, 5.2f}); }
  vec3 stumpEnd(int i) const { return heads[i].neck.at(heads[i].cut); }

 private:
  Assets* as = nullptr;
  GpuMesh body, skull[H_KINDS][2], jawM[H_KINDS][2], teethUp[H_KINDS], teethLo[H_KINDS], eye, tongue;
  GpuMesh hornPair, noseHorn, crown, jewel, frill, barbel, spine, barnacle, spearShaft, spearTip, link, spike, stumpCap, sac, claw;
  struct Deco { vec3 p, n; float s, a; };
  std::vector<Deco> barnacles, spears, spikes;
  std::vector<std::vector<vec3>> chains;
  std::vector<GpuMesh*> neckPool;
  size_t neckUsed = 0;
  std::vector<mat4> prevHead;

  GpuMesh* nextNeck();
  float bodySdfScaled(vec3 p) const;
  vec3 surfacePoint(vec3 dirFrom) const;
  void buildNeckMesh(Mesh& m, const Neck& n, float u0, float u1, float r0, float r1, vec3 headUp, int rings, int sides, float arc0) const;
  void drawHead(Scene& s, std::vector<PInst>& parts, const Head& h, int idx, const mat4& m, const mat4& pm, float t, bool lod, float raw);
};
