#include "renderer.h"
#include <algorithm>
#include <numeric>

// ------------------------------------------------------------------ fluid
void Fluid::init() {
  auto mk = [&] {
    Tex t = tex3D(N, N, N, GL_RGBA16F);
    glTextureParameteri(t.id, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER);
    glTextureParameteri(t.id, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER);
    glTextureParameteri(t.id, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_BORDER);
    return t;
  };
  for (int i = 0; i < 2; i++) { vel[i] = mk(); scal[i] = mk(); pres[i] = mk(); }
  aux = mk();
  curl = mk();
  for (int s = 0; s < 6; s++) stage[s] = loadCompute("fluid.comp", "#define STAGE " + std::to_string(s) + "\n");
}
void Fluid::reset(vec3 center, float boxSize) {
  float zero[4] = {0, 0, 0, 0};
  for (Tex* t : {&vel[0], &vel[1], &scal[0], &scal[1], &pres[0], &pres[1], &aux, &curl})
    glClearTexImage(t->id, 0, GL_RGBA, GL_FLOAT, zero);
  size = vec3(boxSize);
  mn = prevMn = center - size * 0.5f;
  active = true;
  emitters.clear();
  wind = vec3(0);
}
void Fluid::moveTo(vec3 center) { mn = center - size * 0.5f; }

void Fluid::step(float dt, float time) {
  if (!active) { emitters.clear(); return; }
  std::vector<vec4> data;
  for (auto& e : emitters) {
    data.push_back({e.pos, e.radius});
    data.push_back({e.vel, e.temp});
    data.push_back({e.smoke, e.noise, e.radial, 0});
  }
  if (data.empty()) data.resize(3);
  emitBuf.upload(data.data(), data.size() * sizeof(vec4));
  emitBuf.bindSSBO(7);
  int groups = (N + 7) / 8, gz = (N + 3) / 4;
  auto run = [&](int s, const Tex& out) {
    Program& p = stage[s];
    p.use();
    p.set("uCount", int(emitters.size()));
    p.set("uMin", mn);
    p.set("uPrevMin", prevMn);
    p.set("uSize", size);
    p.set("uDt", dt);
    p.set("uTime", time);
    p.set("uBuoy", buoy);
    p.set("uVort", vort);
    p.set("uCool", cool);
    p.set("uSmokeFade", smokeFade);
    p.set("uWind", wind);
    glBindImageTexture(0, out.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F);
    glDispatchCompute(groups, groups, gz);
    glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_SHADER_IMAGE_ACCESS_BARRIER_BIT);
  };
  vel[0].bind(0);
  run(1, curl);
  vel[0].bind(0); scal[0].bind(1); curl.bind(3);
  run(0, vel[1]);
  vel[1].bind(0);
  run(2, aux);
  aux.bind(3);
  for (int i = 0; i < 22; i++) {
    pres[0].bind(2);
    run(3, pres[1]);
    std::swap(pres[0], pres[1]);
  }
  vel[1].bind(0); pres[0].bind(2);
  run(4, vel[0]);
  vel[0].bind(0); scal[0].bind(1);
  run(5, scal[1]);
  std::swap(scal[0], scal[1]);
  prevMn = mn;
  emitters.clear();
}

// ------------------------------------------------------------------ renderer
struct FrameUBO {
  mat4 viewProj, invViewProj, prevViewProj, shadowMat;
  vec4 camPos, camRight, camUp, camFwd, moonDir, moonColor, moon2Dir, moon2Color, skyZenith, skyHorizon, ambSky,
      ambGround, fogParams, fogColor, phoenixPos, phoenixCol, lightningDir, screenInfo, counts, meltInfo, novaInfo,
      miscA, boilPos, underPos, deepInfo;
};

static const float kNear = 0.4f, kFar = 9000.0f;
static const vec2 kFogRange(1.0f, 650.0f);
static const int kShadow = 4096, kCube = 1024;
static const int kFogW = 192, kFogH = 108, kFogD = 112;

static Tex depthTex(int w, int h) { return tex2D(w, h, GL_DEPTH_COMPONENT32F, false); }

void Renderer::init(const RenderOpts& o) {
  opt = o;
  int W = o.width, H = o.height;
  sw = int(W * o.ss);
  sh = int(H * o.ss);
  rw = W * 2 / 3;
  rh = H * 2 / 3;

  geom = loadProgram("geom.vert", "geom.frag");
  geomShadow = loadProgram("geom.vert", "geom.frag", "#define SHADOW 1\n");
  geomCube = loadProgram("geom.vert", "geom.frag", "#define CUBE 1\n");
  lightProg = loadProgram("fs.vert", "light.frag");
  ssaoProg = loadProgram("fs.vert", "ssao.frag");
  skyComp = loadCompute("sky.comp");
  waterProg = loadProgram("water.vert", "water.frag");
  fogComp = loadCompute("fog.comp");
  fogInt = loadCompute("fogint.comp");
  composite = loadProgram("fs.vert", "composite.frag");
  resolve = loadProgram("fs.vert", "resolve.frag");
  motion = loadProgram("fs.vert", "motion.frag");
  dof = loadProgram("fs.vert", "dof.frag");
  partProg = loadProgram("particle.vert", "particle.frag");
  bloomDown = loadProgram("fs.vert", "bloomdown.frag");
  bloomUp = loadProgram("fs.vert", "bloomup.frag");
  finalProg = loadProgram("fs.vert", "final.frag");
  waveComp = loadCompute("wavesim.comp");
  wipeProg = loadProgram("fs.vert", "wipe.frag");
  fluid.init();

  glCreateVertexArrays(1, &emptyVAO);

  shadowTex = depthTex(kShadow, kShadow);
  glTextureParameteri(shadowTex.id, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
  glTextureParameteri(shadowTex.id, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
  glTextureParameteri(shadowTex.id, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE);
  glTextureParameteri(shadowTex.id, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
  shadowFbo = makeFBO({}, &shadowTex);
  cubeTex = texCube(kCube, GL_DEPTH_COMPONENT32F);
  glTextureParameteri(cubeTex.id, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE);
  glTextureParameteri(cubeTex.id, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
  glCreateFramebuffers(1, &cubeFbo);
  glNamedFramebufferDrawBuffer(cubeFbo, GL_NONE);
  glNamedFramebufferReadBuffer(cubeFbo, GL_NONE);

  skyTex = tex2D(2048, 768, GL_RGBA16F);
  glTextureParameteri(skyTex.id, GL_TEXTURE_WRAP_S, GL_REPEAT);

  gAlb = tex2D(sw, sh, GL_RGBA16F, false);
  gNrm = tex2D(sw, sh, GL_RGBA16F, false);
  gEmi = tex2D(sw, sh, GL_RGBA16F, false);
  gVel = tex2D(sw, sh, GL_RG16F, false);
  gDepth = depthTex(sw, sh);
  gFbo = makeFBO({gAlb, gNrm, gEmi, gVel}, &gDepth);
  aoTex = tex2D(sw / 2, sh / 2, GL_R8, true);
  aoFbo = makeFBO({aoTex}, nullptr);
  litTex = tex2D(sw, sh, GL_RGBA16F);
  litFbo = makeFBO({litTex}, nullptr);
  waterFbo = makeFBO({litTex, gVel}, &gDepth);
  opaqueTex = tex2D(sw, sh, GL_RGBA16F);
  opaqueDepth = depthTex(sw, sh);
  opaqueFbo = makeFBO({opaqueTex}, &opaqueDepth);
  compTex = tex2D(sw, sh, GL_RGBA16F);
  compFbo = makeFBO({compTex}, nullptr);

  rAlb = tex2D(rw, rh, GL_RGBA16F, false);
  rNrm = tex2D(rw, rh, GL_RGBA16F, false);
  rEmi = tex2D(rw, rh, GL_RGBA16F, false);
  rVel = tex2D(rw, rh, GL_RG16F, false);
  rDepth = depthTex(rw, rh);
  rFbo = makeFBO({rAlb, rNrm, rEmi, rVel}, &rDepth);
  reflTex = tex2D(rw, rh, GL_RGBA16F);
  reflFbo = makeFBO({reflTex}, nullptr);

  fogScatter = tex3D(kFogW, kFogH, kFogD, GL_RGBA16F);
  fogIntegrated = tex3D(kFogW, kFogH, kFogD, GL_RGBA16F);

  resTex = tex2D(W, H, GL_RGBA32F);
  resVel = tex2D(W, H, GL_RG16F);
  resFbo = makeFBO({resTex, resVel}, nullptr);
  mbTex = tex2D(W, H, GL_RGBA32F);
  mbFbo = makeFBO({mbTex}, nullptr);
  dofTex = tex2D(W, H, GL_RGBA32F);
  dofFbo = makeFBO({dofTex}, nullptr);
  ldrTex = tex2D(W, H, GL_RGBA8);
  ldrFbo = makeFBO({ldrTex}, nullptr);
  keepTex = tex2D(W, H, GL_RGBA8);
  keepFbo = makeFBO({keepTex}, nullptr);
  int bw = W / 2, bh = H / 2;
  for (int i = 0; i < 6 && bw > 4 && bh > 4; i++) {
    bloomTex.push_back(tex2D(bw, bh, GL_RGBA16F));
    bloomFbo.push_back(makeFBO({bloomTex.back()}, nullptr));
    bw /= 2;
    bh /= 2;
  }

  // water: a polar grid that follows the camera
  {
    const int R = 360, S = 640;
    Mesh m;
    m.add({0, 0, 0}, {0, 1, 0});
    for (int r = 0; r < R; r++) {
      float rad = 0.25f * std::pow(5000.0f / 0.25f, float(r) / (R - 1));
      for (int s = 0; s < S; s++) {
        float a = TAU * (s + (r & 1) * 0.5f) / S;
        m.add({std::cos(a) * rad, 0, std::sin(a) * rad}, {0, 1, 0});
      }
    }
    for (int s = 0; s < S; s++) m.tri(0, 1 + (s + 1) % S, 1 + s);
    for (int r = 0; r + 1 < R; r++)
      for (int s = 0; s < S; s++) {
        uint32_t a = 1 + r * S + s, a1 = 1 + r * S + (s + 1) % S, b = a + S, b1 = a1 + S;
        m.tri(a, b1, b);
        m.tri(a, a1, b1);
      }
    waterMesh.upload(m);
  }
  for (int i = 0; i < 2; i++) wave[i] = tex2D(768, 768, GL_RG32F);
  resetWater({0, 0});
  glCreateBuffers(1, &frameUBO.id);
  glNamedBufferData(frameUBO.id, sizeof(FrameUBO), nullptr, GL_DYNAMIC_DRAW);
}

void Renderer::resetWater(vec2 center) {
  float zero[4] = {0, 0, 0, 0};
  for (int i = 0; i < 2; i++) glClearTexImage(wave[i].id, 0, GL_RG, GL_FLOAT, zero);
  waveCenter = center;
  ripples.clear();
}

void Renderer::stepWater() {
  std::vector<vec4> imp;
  float cells = 768.0f / waveSize;
  for (auto& r : ripples)
    imp.push_back({(r.x - waveCenter.x) * cells + 384, (r.y - waveCenter.y) * cells + 384, std::max(2.0f, r.z * cells), r.w});
  ripples.clear();
  int count = int(std::min<size_t>(imp.size(), 256));
  if (imp.empty()) imp.push_back({0, 0, 0, 0});
  impBuf.upload(imp.data(), imp.size() * sizeof(vec4));
  impBuf.bindSSBO(7);
  waveComp.use();
  waveComp.set("uCount", count);
  waveComp.set("uK", 0.23f);
  glBindImageTexture(0, wave[waveCur].id, 0, GL_FALSE, 0, GL_READ_ONLY, GL_RG32F);
  glBindImageTexture(1, wave[1 - waveCur].id, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RG32F);
  glDispatchCompute(96, 96, 1);
  glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_SHADER_IMAGE_ACCESS_BARRIER_BIT);
  waveCur = 1 - waveCur;
}

void Renderer::fsTriangle() {
  glBindVertexArray(emptyVAO);
  glDrawArrays(GL_TRIANGLES, 0, 3);
}

void Renderer::drawScene(const Scene& s, const mat4& vp, Program& prog, int skipFlags, bool mirrored, float clip) {
  // frustum planes
  vec4 planes[6];
  auto row = [&](int r) { return vec4(vp.at(r, 0), vp.at(r, 1), vp.at(r, 2), vp.at(r, 3)); };
  vec4 w = row(3);
  for (int i = 0; i < 3; i++) {
    vec4 a = row(i);
    planes[i * 2] = {w.x + a.x, w.y + a.y, w.z + a.z, w.w + a.w};
    planes[i * 2 + 1] = {w.x - a.x, w.y - a.y, w.z - a.z, w.w - a.w};
  }
  for (auto& p : planes) {
    float l = length(p.xyz());
    if (l > 0) p = {p.x / l, p.y / l, p.z / l, p.w / l};
  }
  static std::vector<uint32_t> vis;
  static std::vector<std::pair<int, int>> ranges;
  vis.clear();
  ranges.assign(s.batches.size(), {0, 0});
  for (size_t b = 0; b < s.batches.size(); b++) {
    const Batch& bt = s.batches[b];
    if ((bt.flags & skipFlags) || !bt.mesh || bt.mesh->count == 0) continue;
    int start = int(vis.size());
    for (uint32_t id : bt.ids) {
      const Inst& in = s.inst[id];
      bool ok = true;
      if (!(bt.flags & F_NOCULL)) {
        vec3 c = xform(in.model, bt.mesh->center);
        float sc = std::max(length(xformDir(in.model, {1, 0, 0})),
                            std::max(length(xformDir(in.model, {0, 1, 0})), length(xformDir(in.model, {0, 0, 1}))));
        float r = bt.mesh->radius * sc * 1.25f + 0.5f;
        for (auto& p : planes)
          if (dot(p.xyz(), c) + p.w < -r) { ok = false; break; }
      }
      if (ok) vis.push_back(id);
    }
    ranges[b] = {start, int(vis.size()) - start};
  }
  if (vis.empty()) return;
  visBuf.upload(vis.data(), vis.size() * 4);
  visBuf.bindSSBO(3);
  prog.use();
  prog.set("uPassViewProj", vp);
  prog.set("uClip", clip);
  glEnable(GL_CULL_FACE);
  glCullFace(GL_BACK);
  glFrontFace(mirrored ? GL_CW : GL_CCW);   // a mirrored world winds the other way
  for (size_t b = 0; b < s.batches.size(); b++) {
    if (!ranges[b].second) continue;
    const Batch& bt = s.batches[b];
    if (bt.flags & F_TWOSIDED) glDisable(GL_CULL_FACE);
    else glEnable(GL_CULL_FACE);
    prog.set("uBase", ranges[b].first);
    glBindVertexArray(bt.mesh->vao);
    glDrawElementsInstanced(GL_TRIANGLES, bt.mesh->count, GL_UNSIGNED_INT, nullptr, ranges[b].second);
  }
  glFrontFace(GL_CCW);
  glDisable(GL_CULL_FACE);
}

void Renderer::render(const Scene& s, std::vector<PInst>& particles, const Env& env, const Camera& cam,
                      const Camera& prevCam) {
  int W = opt.width, H = opt.height;
  float aspect = float(W) / H;
  float fovy = cam.fov * PI / 180;
  mat4 view = lookAt(cam.pos, cam.target, {0, 1, 0}, cam.roll);
  mat4 proj = perspective(fovy, aspect, kNear, kFar);
  mat4 vp = proj * view;
  mat4 pvp = perspective(prevCam.fov * PI / 180, aspect, kNear, kFar) * lookAt(prevCam.pos, prevCam.target, {0, 1, 0}, prevCam.roll);
  vec3 right(view.at(0, 0), view.at(0, 1), view.at(0, 2));
  vec3 up(view.at(1, 0), view.at(1, 1), view.at(1, 2));
  vec3 fwd(-view.at(2, 0), -view.at(2, 1), -view.at(2, 2));

  // moon shadow box around what the camera is looking at
  vec3 L = normalize(env.moonDir);
  float tdist = length(cam.target - cam.pos);
  float ext = clampf(tdist * 1.35f, 60.0f, 380.0f);
  vec3 center = cam.pos + fwd * std::min(tdist, ext * 1.2f);
  center.y = std::max(0.0f, std::min(center.y, 80.0f));
  mat4 lview = lookAt(center + L * 600.0f, center, {0, 1, 0});
  {  // snap to texels
    vec3 c = xform(lview, center);
    float texel = 2 * ext / kShadow;
    mat4 snap = translate({std::floor(c.x / texel) * texel - c.x, std::floor(c.y / texel) * texel - c.y, 0});
    lview = snap * lview;
  }
  mat4 shadowMat = ortho(-ext, ext, -ext, ext, 50, 1200) * lview;

  FrameUBO f;
  f.viewProj = vp;
  f.invViewProj = inverse(vp);
  f.prevViewProj = pvp;
  f.shadowMat = shadowMat;
  float tany = std::tan(fovy / 2);
  f.camPos = {cam.pos, env.time};
  f.camRight = {right, tany * aspect};
  f.camUp = {up, tany};
  f.camFwd = {fwd, cam.aperture};
  f.moonDir = {L, std::max(0.1f, cam.focus)};
  f.moonColor = {env.moonColor, env.aurora};
  f.moon2Dir = {normalize(env.moon2Dir), env.clouds};
  f.moon2Color = {env.moon2Color, env.lightning};
  f.skyZenith = {env.skyZenith, env.ash};
  f.skyHorizon = {env.skyHorizon, env.underwater ? 1.f : 0.f};
  f.ambSky = {env.ambSky, env.water ? 1.f : 0.f};
  f.ambGround = {env.ambGround, env.waterLevel};
  f.fogParams = {env.fogDensity, env.fogFalloff, env.fogAniso, env.fogBase};
  f.fogColor = {env.fogColor, env.calm};
  f.phoenixPos = {env.phoenixPos, env.phoenixRadius};
  f.phoenixCol = {env.phoenixColor, env.phoenixSoft};
  f.lightningDir = {normalize(env.lightningDir), env.stars};
  f.screenInfo = {float(sw), float(sh), kNear, kFar};
  int nl = int(std::min<size_t>(env.lights.size(), 160));
  int ng = int(std::min<size_t>(env.gusts.size(), 16));
  int ns = int(std::min<size_t>(env.shocks.size(), 8));
  f.counts = {float(nl), float(ng), float(ns), env.phoenixOn ? 1.f : 0.f};
  f.meltInfo = env.melt;
  f.novaInfo = {env.novaPos, env.novaRadius};
  f.miscA = {env.novaPower, env.boil, env.goldSky, env.moon2On};
  f.boilPos = {env.boilPos, env.underLight};
  f.underPos = {env.underLightPos, 0};
  f.deepInfo = env.deep;
  glNamedBufferSubData(frameUBO.id, 0, sizeof f, &f);
  glBindBufferBase(GL_UNIFORM_BUFFER, 0, frameUBO.id);

  std::vector<vec4> ld;
  for (int i = 0; i < nl; i++) {
    ld.push_back({env.lights[i].pos, env.lights[i].radius});
    ld.push_back({env.lights[i].color, env.lights[i].soft});
  }
  if (ld.empty()) ld.resize(2);
  lightBuf.upload(ld.data(), ld.size() * sizeof(vec4));
  lightBuf.bindSSBO(1);
  std::vector<vec4> gd;
  for (int i = 0; i < ng; i++) {
    gd.push_back(env.gusts[i]);
    gd.push_back({i < int(env.gustAmt.size()) ? env.gustAmt[i] : 1.0f, 0, 0, 0});
  }
  if (gd.empty()) gd.resize(2);
  gustBuf.upload(gd.data(), gd.size() * sizeof(vec4));
  gustBuf.bindSSBO(4);
  std::vector<vec4> sd(env.shocks.begin(), env.shocks.begin() + ns);
  if (sd.empty()) sd.push_back({0, 0, 0, 0});
  shockBuf.upload(sd.data(), sd.size() * sizeof(vec4));
  shockBuf.bindSSBO(5);

  instBuf.upload(s.inst.empty() ? nullptr : s.inst.data(), s.inst.size() * sizeof(Inst));
  instBuf.bindSSBO(2);

  glEnable(GL_DEPTH_TEST);
  glDepthFunc(GL_LESS);
  glDepthMask(GL_TRUE);
  glDisable(GL_BLEND);
  const float one = 1.0f;
  const float zero4[4] = {0, 0, 0, 0};

  // 1. moon shadow
  glBindFramebuffer(GL_FRAMEBUFFER, shadowFbo);
  glViewport(0, 0, kShadow, kShadow);
  glClearNamedFramebufferfv(shadowFbo, GL_DEPTH, 0, &one);
  if (!env.underwater) drawScene(s, shadowMat, geomShadow, F_NOSHADOW, false, 0);

  // 2. phoenix shadow cube
  if (env.phoenixOn) {
    const vec3 dirs[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
    const vec3 ups[6] = {{0, -1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}, {0, -1, 0}, {0, -1, 0}};
    mat4 cp = perspective(PI / 2, 1.0f, 0.5f, env.phoenixRadius * 1.5f);
    geomCube.use();
    geomCube.set("uLightPos", vec4(env.phoenixPos, env.phoenixRadius));
    glViewport(0, 0, kCube, kCube);
    for (int face = 0; face < 6; face++) {
      glNamedFramebufferTextureLayer(cubeFbo, GL_DEPTH_ATTACHMENT, cubeTex.id, 0, face);
      glBindFramebuffer(GL_FRAMEBUFFER, cubeFbo);
      glClearNamedFramebufferfv(cubeFbo, GL_DEPTH, 0, &one);
      drawScene(s, cp * lookAt(env.phoenixPos, env.phoenixPos + dirs[face], ups[face]), geomCube, F_NOCUBE | F_NOSHADOW, false, 0);
    }
  }

  // 3. sky
  skyComp.use();
  glBindImageTexture(0, skyTex.id, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RGBA16F);
  glDispatchCompute((skyTex.w + 7) / 8, (skyTex.h + 7) / 8, 1);
  glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT);
  skyTex.bind(8);

  auto lighting = [&](GLuint fbo, int w, int h, const Tex& a, const Tex& n, const Tex& e, const Tex& d,
                      const mat4& inv, vec3 eye, bool mirror, bool useAO) {
    glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glViewport(0, 0, w, h);
    glDisable(GL_DEPTH_TEST);
    lightProg.use();
    lightProg.set("uInv", inv);
    lightProg.set("uEye", eye);
    lightProg.set("uMirror", mirror ? 1.f : 0.f);
    lightProg.set("uHasAO", useAO ? 1.f : 0.f);
    a.bind(0); n.bind(1); e.bind(2); d.bind(3);
    shadowTex.bind(4);
    cubeTex.bind(5);
    aoTex.bind(6);
    fsTriangle();
    glEnable(GL_DEPTH_TEST);
  };
  auto clearG = [&](GLuint fbo) {
    for (int i = 0; i < 4; i++) glClearNamedFramebufferfv(fbo, GL_COLOR, i, zero4);
    glClearNamedFramebufferfv(fbo, GL_DEPTH, 0, &one);
  };

  // 4. mirrored world for the water surface
  bool refl = env.water && !env.underwater && cam.pos.y > env.waterLevel;
  if (refl) {
    mat4 mirror = translate({0, 2 * env.waterLevel, 0}) * scale(vec3(1, -1, 1));
    mat4 mvp = vp * mirror;
    glBindFramebuffer(GL_FRAMEBUFFER, rFbo);
    glViewport(0, 0, rw, rh);
    clearG(rFbo);
    glEnable(GL_CLIP_DISTANCE0);
    drawScene(s, mvp, geom, F_NOREFLECT, true, 1);
    glDisable(GL_CLIP_DISTANCE0);
    vec3 meye(cam.pos.x, 2 * env.waterLevel - cam.pos.y, cam.pos.z);
    lighting(reflFbo, rw, rh, rAlb, rNrm, rEmi, rDepth, inverse(mvp), meye, true, false);
  }

  // 5. main G-buffer
  glBindFramebuffer(GL_FRAMEBUFFER, gFbo);
  glViewport(0, 0, sw, sh);
  clearG(gFbo);
  drawScene(s, vp, geom, 0, false, 0);

  // 6. ambient occlusion
  glDisable(GL_DEPTH_TEST);
  glBindFramebuffer(GL_FRAMEBUFFER, aoFbo);
  glViewport(0, 0, sw / 2, sh / 2);
  ssaoProg.use();
  gNrm.bind(1);
  gDepth.bind(3);
  fsTriangle();

  // 7. deferred lighting
  lighting(litFbo, sw, sh, gAlb, gNrm, gEmi, gDepth, f.invViewProj, cam.pos, false, true);

  // 8. water
  if (env.water) {
    glBlitNamedFramebuffer(litFbo, opaqueFbo, 0, 0, sw, sh, 0, 0, sw, sh, GL_COLOR_BUFFER_BIT, GL_NEAREST);
    glBlitNamedFramebuffer(gFbo, opaqueFbo, 0, 0, sw, sh, 0, 0, sw, sh, GL_DEPTH_BUFFER_BIT, GL_NEAREST);
    glBindFramebuffer(GL_FRAMEBUFFER, waterFbo);
    glViewport(0, 0, sw, sh);
    glEnable(GL_DEPTH_TEST);
    waterProg.use();
    waterProg.set("uWaveRect", vec4(waveCenter.x, waveCenter.y, waveSize, 1.0f / waveSize));
    wave[waveCur].bind(9);
    reflTex.bind(0);
    opaqueTex.bind(1);
    opaqueDepth.bind(3);
    glBindVertexArray(waterMesh.vao);
    glDrawElementsInstanced(GL_TRIANGLES, waterMesh.count, GL_UNSIGNED_INT, nullptr, 1);
    glDisable(GL_DEPTH_TEST);
  }

  // 9. volumetric fog
  fogComp.use();
  fogComp.set("uRange", kFogRange);
  shadowTex.bind(4);
  cubeTex.bind(5);
  glBindImageTexture(0, fogScatter.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F);
  glDispatchCompute((kFogW + 7) / 8, (kFogH + 7) / 8, (kFogD + 3) / 4);
  glMemoryBarrier(GL_SHADER_IMAGE_ACCESS_BARRIER_BIT);
  fogInt.use();
  fogInt.set("uRange", kFogRange);
  glBindImageTexture(0, fogScatter.id, 0, GL_TRUE, 0, GL_READ_ONLY, GL_RGBA16F);
  glBindImageTexture(1, fogIntegrated.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F);
  glDispatchCompute((kFogW + 7) / 8, (kFogH + 7) / 8, 1);
  glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_SHADER_IMAGE_ACCESS_BARRIER_BIT);

  // 10. composite fog, fire volume, supernova
  glBindFramebuffer(GL_FRAMEBUFFER, compFbo);
  glViewport(0, 0, sw, sh);
  composite.use();
  composite.set("uRange", kFogRange);
  composite.set("uFireOn", fluid.active ? 1.f : 0.f);
  composite.set("uFireMin", fluid.prevMn);
  composite.set("uFireSize", fluid.size);
  composite.set("uFireGain", fluid.gain);
  litTex.bind(0);
  gDepth.bind(3);
  fogIntegrated.bind(4);
  fluid.scal[0].bind(10);
  fsTriangle();

  // 11. resolve to output resolution
  f.screenInfo = {float(W), float(H), kNear, kFar};
  glNamedBufferSubData(frameUBO.id, 0, sizeof f, &f);
  glBindFramebuffer(GL_FRAMEBUFFER, resFbo);
  glViewport(0, 0, W, H);
  resolve.use();
  resolve.set("uSrcTexel", vec2(1.0f / sw, 1.0f / sh));
  resolve.set("uSS", opt.ss);
  compTex.bind(0);
  gVel.bind(2);
  gDepth.bind(3);
  fsTriangle();

  // 12. motion blur
  Tex* cur = &resTex;
  GLuint curFbo = resFbo;
  if (env.motionBlur > 0) {
    glBindFramebuffer(GL_FRAMEBUFFER, mbFbo);
    motion.use();
    motion.set("uScale", env.motionBlur);
    cur->bind(0);
    resVel.bind(2);
    fsTriangle();
    cur = &mbTex;
    curFbo = mbFbo;
  }
  // 13. depth of field
  float maxCoc = cam.aperture * H / 1080.0f;
  if (maxCoc > 0.8f) {
    glBindFramebuffer(GL_FRAMEBUFFER, dofFbo);
    dof.use();
    dof.set("uMaxCoc", maxCoc);
    cur->bind(0);
    fsTriangle();
    cur = &dofTex;
    curFbo = dofFbo;
  }

  // 14. particles, back to front, premultiplied (alpha 0 = purely additive)
  if (!particles.empty()) {
    std::vector<std::pair<float, uint32_t>> order(particles.size());
    for (size_t i = 0; i < particles.size(); i++) {
      vec3 d = particles[i].posSize.xyz() - cam.pos;
      order[i] = {-dot(d, d), uint32_t(i)};
    }
    std::sort(order.begin(), order.end());
    std::vector<PInst> sorted(particles.size());
    for (size_t i = 0; i < order.size(); i++) sorted[i] = particles[order[i].second];
    partBuf.upload(sorted.data(), sorted.size() * sizeof(PInst));
    partBuf.bindSSBO(6);
    // soft particles need the depth while we draw on top of the colour: draw into a copy
    Tex* dst = (cur == &mbTex) ? &dofTex : &mbTex;
    GLuint dstFbo = (cur == &mbTex) ? dofFbo : mbFbo;
    glBlitNamedFramebuffer(curFbo, dstFbo, 0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT, GL_NEAREST);
    glBindFramebuffer(GL_FRAMEBUFFER, dstFbo);
    glEnable(GL_BLEND);
    glBlendFuncSeparate(GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE);  // alpha keeps the scene distance
    partProg.use();
    partProg.set("uRange", kFogRange);
    partProg.set("uMaxCoc", maxCoc);
    fogIntegrated.bind(4);
    cur->bind(0);
    glBindVertexArray(emptyVAO);
    glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(sorted.size()));
    glDisable(GL_BLEND);
    cur = dst;
  }

  // 15. bloom
  for (size_t i = 0; i < bloomTex.size(); i++) {
    glBindFramebuffer(GL_FRAMEBUFFER, bloomFbo[i]);
    glViewport(0, 0, bloomTex[i].w, bloomTex[i].h);
    bloomDown.use();
    bloomDown.set("uFirst", i == 0 ? 1.f : 0.f);
    (i == 0 ? *cur : bloomTex[i - 1]).bind(0);
    fsTriangle();
  }
  glEnable(GL_BLEND);
  glBlendFunc(GL_ONE, GL_ONE);
  for (int i = int(bloomTex.size()) - 1; i > 0; i--) {
    glBindFramebuffer(GL_FRAMEBUFFER, bloomFbo[i - 1]);
    glViewport(0, 0, bloomTex[i - 1].w, bloomTex[i - 1].h);
    bloomUp.use();
    bloomUp.set("uWeight", 0.85f);
    bloomTex[i].bind(0);
    fsTriangle();
  }
  glDisable(GL_BLEND);

  // 16. final grade
  glBindFramebuffer(GL_FRAMEBUFFER, ldrFbo);
  glViewport(0, 0, W, H);
  finalProg.use();
  finalProg.set("uExposure", env.exposure);
  finalProg.set("uSaturation", env.saturation);
  finalProg.set("uContrast", env.contrast);
  finalProg.set("uBloom", env.bloom);
  finalProg.set("uFlash", env.flash);
  finalProg.set("uFade", env.fade);
  finalProg.set("uWhite", env.white);
  finalProg.set("uImpact", env.impact);
  finalProg.set("uImpactCenter", env.impactCenter);
  finalProg.set("uChroma", env.chroma);
  finalProg.set("uVignette", env.vignette);
  finalProg.set("uZoom", env.zoomBlur);
  finalProg.set("uGrain", env.grain);
  finalProg.set("uLift", env.lift);
  finalProg.set("uGain", env.gain);
  vec4 fp[6], fc[6];
  int nf = 0;
  for (auto& fl : env.flares) {
    if (nf >= 6 || fl.intensity <= 0) continue;
    vec4 c = mul4(vp, {fl.pos, 1});
    if (c.w <= 0.1f) continue;
    fp[nf] = {c.x / c.w * 0.5f + 0.5f, c.y / c.w * 0.5f + 0.5f, fl.intensity, length(fl.pos - cam.pos)};
    fc[nf] = {fl.color, fl.size};
    nf++;
  }
  finalProg.set("uFlares", nf);
  if (nf) {
    finalProg.setv4("uFlarePos", fp, nf);
    finalProg.setv4("uFlareCol", fc, nf);
  }
  cur->bind(0);
  bloomTex[0].bind(1);
  fsTriangle();
  glEnable(GL_DEPTH_TEST);
}

void Renderer::readPixels(std::vector<uint8_t>& rgb) {
  rgb.resize(size_t(opt.width) * opt.height * 3);
  glBindFramebuffer(GL_READ_FRAMEBUFFER, ldrFbo);
  glReadPixels(0, 0, opt.width, opt.height, GL_RGB, GL_UNSIGNED_BYTE, rgb.data());
}

void Renderer::keepFrame() {
  glBlitNamedFramebuffer(ldrFbo, keepFbo, 0, 0, opt.width, opt.height, 0, 0, opt.width, opt.height, GL_COLOR_BUFFER_BIT, GL_NEAREST);
}
void Renderer::wipe(vec2 c, float radius, float amount) {
  int W = opt.width, H = opt.height;
  // current picture (the new world) goes to a scratch buffer first
  glBlitNamedFramebuffer(ldrFbo, dofFbo, 0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT, GL_NEAREST);
  glDisable(GL_DEPTH_TEST);
  glBindFramebuffer(GL_FRAMEBUFFER, ldrFbo);
  glViewport(0, 0, W, H);
  wipeProg.use();
  wipeProg.set("uCenter", c);
  wipeProg.set("uRadius", radius);
  wipeProg.set("uAmount", amount);
  wipeProg.set("uAspect", float(W) / H);
  keepTex.bind(0);
  dofTex.bind(1);
  fsTriangle();
  glEnable(GL_DEPTH_TEST);
}
