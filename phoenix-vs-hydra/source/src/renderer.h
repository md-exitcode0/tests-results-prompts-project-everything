#pragma once
#include "scene.h"

struct Emitter {
  vec3 pos;
  float radius;
  vec3 vel;
  float temp;
  float smoke;
  float noise = 1.0f;
  float radial = 0;
};

// Eulerian fire and smoke on the GPU inside a movable box.
struct Fluid {
  static constexpr int N = 112;
  Tex vel[2], scal[2], pres[2], aux, curl;
  Program stage[6];
  Buffer emitBuf;
  vec3 mn{0}, prevMn{0}, size{40};
  float buoy = 18, vort = 9, cool = 1.6f, smokeFade = 0.35f, gain = 1.0f;
  vec3 wind{0};
  bool active = false;
  std::vector<Emitter> emitters;
  void init();
  void reset(vec3 center, float boxSize);
  void moveTo(vec3 center);
  void emit(const Emitter& e) { emitters.push_back(e); }
  void step(float dt, float time);
};

struct RenderOpts {
  int width = 1920, height = 1080;
  float ss = 1.5f;
};

struct Renderer {
  void init(const RenderOpts& o);
  void render(const Scene& s, std::vector<PInst>& particles, const Env& e, const Camera& cam, const Camera& prevCam);
  void readPixels(std::vector<uint8_t>& rgb);   // bottom-up rows
  // water ripple simulation
  void resetWater(vec2 center);
  void addRipple(vec2 xz, float radius, float strength) { ripples.push_back({xz.x, xz.y, radius, strength}); }
  void stepWater();
  // dissolve the loop: keep the current picture, then reveal the next one inside an expanding ripple
  void keepFrame();
  void wipe(vec2 centerUV, float radius, float amount);

  Fluid fluid;
  RenderOpts opt;
  int sw = 0, sh = 0, rw = 0, rh = 0;

 private:
  void drawScene(const Scene& s, const mat4& viewProj, Program& prog, int skipFlags, bool mirrored, float clip);
  void fsTriangle();

  Program geom, geomShadow, geomCube, lightProg, ssaoProg, skyComp, waterProg, fogComp, fogInt, composite, resolve,
      motion, dof, partProg, bloomDown, bloomUp, finalProg, waveComp, wipeProg;
  Buffer frameUBO, lightBuf, instBuf, visBuf, gustBuf, shockBuf, partBuf, impBuf;
  GLuint emptyVAO = 0;
  Tex shadowTex, cubeTex, skyTex;
  Tex gAlb, gNrm, gEmi, gVel, gDepth, aoTex, litTex, opaqueTex, opaqueDepth, compTex;
  Tex rAlb, rNrm, rEmi, rVel, rDepth, reflTex;
  Tex fogScatter, fogIntegrated;
  Tex resTex, resVel, mbTex, dofTex, ldrTex, keepTex;
  std::vector<Tex> bloomTex;
  GLuint shadowFbo = 0, cubeFbo = 0, gFbo = 0, aoFbo = 0, litFbo = 0, waterFbo = 0, opaqueFbo = 0, compFbo = 0, rFbo = 0,
         reflFbo = 0, resFbo = 0, mbFbo = 0, dofFbo = 0, ldrFbo = 0, keepFbo = 0;
  std::vector<GLuint> bloomFbo;
  GpuMesh waterMesh;
  Tex wave[2];
  int waveCur = 0;
  vec2 waveCenter{0, 0};
  float waveSize = 360;
  std::vector<vec4> ripples;
};
