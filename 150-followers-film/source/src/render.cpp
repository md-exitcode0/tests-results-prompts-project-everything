#include "render.h"
#include <fstream>

static constexpr int W = 1920, H = 1080;
static constexpr int BLOOM = 6;

static GpuMesh upload(const MeshData& m) {
  GpuMesh g;
  GLuint vb, ib;
  glCreateBuffers(1, &vb);
  glCreateBuffers(1, &ib);
  glNamedBufferData(vb, m.v.size() * sizeof(Vert), m.v.data(), GL_STATIC_DRAW);
  glNamedBufferData(ib, m.i.size() * sizeof(uint32_t), m.i.data(), GL_STATIC_DRAW);
  glCreateVertexArrays(1, &g.vao);
  glVertexArrayVertexBuffer(g.vao, 0, vb, 0, sizeof(Vert));
  glVertexArrayElementBuffer(g.vao, ib);
  const int comps[3] = {3, 3, 1};
  const int offs[3] = {0, 12, 24};
  for (int a = 0; a < 3; a++) {
    glEnableVertexArrayAttrib(g.vao, a);
    glVertexArrayAttribFormat(g.vao, a, comps[a], GL_FLOAT, GL_FALSE, offs[a]);
    glVertexArrayAttribBinding(g.vao, a, 0);
  }
  g.count = int(m.i.size());
  return g;
}

static std::vector<uint8_t> readBin(const std::string& path) {
  std::ifstream f(path, std::ios::binary);
  if (!f) { fprintf(stderr, "cannot open %s\n", path.c_str()); exit(1); }
  return std::vector<uint8_t>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

static void mipParams(GLuint id) {
  glTextureParameteri(id, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
  glTextureParameteri(id, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
  glTextureParameteri(id, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
  glTextureParameteri(id, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
}

void Renderer::init(const World& w, const Show& s, const std::string& dir) {
  show = &s;
  world = &w;
  terrainP = loadProgram("terrain.vert", "terrain.frag");
  propP = loadProgram("prop.vert", "prop.frag");
  skyP = loadProgram("sky.vert", "sky.frag");
  digitsP = loadProgram("sky.vert", "digits.frag");
  flameP = loadProgram("flame.vert", "flame.frag");
  spriteP = loadProgram("sprite.vert", "sprite.frag");
  downP = loadProgram("fs.vert", "bloomdown.frag");
  upP = loadProgram("fs.vert", "bloomup.frag");
  finalP = loadProgram("fs.vert", "final.frag");
  overP = loadProgram("over.vert", "over.frag");
  lakeP = loadProgram("lake.vert", "lake.frag");
  ribbonP = loadProgram("ribbon.vert", "ribbon.frag");
  glCreateVertexArrays(1, &emptyVao);

  terrain = upload(w.terrain);
  tree = upload(w.tree);
  log = upload(w.log);
  stone = upload(w.stone);
  climber = upload(w.climber);
  sitter = upload(w.sitter);
  tent = upload(w.tent);
  tentB.upload(w.tents.data(), w.tents.size() * sizeof(Inst));
  nTents = int(w.tents.size());
  cornice = upload(w.cornice);
  pole = upload(w.pole);
  flag = upload(w.flag);
  const Inst still{vec4(0, 0, 0, 1), vec4(0, 0, 0, 0)};
  corniceB.upload(&still, sizeof(Inst));
  poleB.upload(w.poles.data(), w.poles.size() * sizeof(Inst));
  flagB.upload(w.flags.data(), w.flags.size() * sizeof(Inst));
  nPoles = int(w.poles.size());
  nFlags = int(w.flags.size());
  treeB.upload(w.trees.data(), w.trees.size() * sizeof(Inst));
  logB.upload(w.logs.data(), w.logs.size() * sizeof(Inst));
  stoneB.upload(w.stones.data(), w.stones.size() * sizeof(Inst));
  nTrees = int(w.trees.size());
  nLogs = int(w.logs.size());
  nStones = int(w.stones.size());

  hdr = tex2D(W * ss, H * ss, GL_RGBA16F);
  depth = tex2D(W * ss, H * ss, GL_DEPTH_COMPONENT32F, false);
  hdrF = makeFBO({hdr}, &depth);
  out = tex2D(W, H, GL_RGBA8);
  outF = makeFBO({out}, nullptr);
  for (int i = 0; i < BLOOM; i++) {
    bloom.push_back(tex2D(std::max(1, (W * ss) >> (i + 1)), std::max(1, (H * ss) >> (i + 1)), GL_RGBA16F));
    bloomF.push_back(makeFBO({bloom.back()}, nullptr));
  }

  trailT = tex2D(World::TRAIL_TEX, World::TRAIL_TEX, GL_RGBA32F);
  glTextureSubImage2D(trailT.id, 0, 0, 0, World::TRAIL_TEX, World::TRAIL_TEX, GL_RGBA, GL_FLOAT, w.trailTex.data());
  horizonT = tex2D(int(w.horizon.size()), 1, GL_R32F);
  glTextureSubImage2D(horizonT.id, 0, 0, 0, int(w.horizon.size()), 1, GL_RED, GL_FLOAT, w.horizon.data());
  glTextureParameteri(horizonT.id, GL_TEXTURE_WRAP_S, GL_REPEAT);
  halfT = tex2D(W, H, GL_RGBA16F);
  halfF = makeFBO({halfT}, nullptr);
  smallT = tex2D(W / 2, H / 2, GL_RGBA16F);
  smallF = makeFBO({smallT}, nullptr);

  // distance field of the "150" strokes, with the position of the pen along them
  {
    const int DW = 1024, DH = 552;
    std::vector<std::vector<vec2>> st = digitStrokes();
    float total = 0;
    for (auto& s_ : st)
      for (size_t i = 1; i < s_.size(); i++) total += length(s_[i] - s_[i - 1]);
    std::vector<vec2> field(size_t(DW) * DH);
    parallelFor(DH, [&](int y) {
      for (int x = 0; x < DW; x++) {
        vec2 p((x + 0.5f) / DW * 2.6f - 1.3f, (y + 0.5f) / DH * 1.4f - 0.7f);
        float best = 1e9f, at = 0, run = 0;
        for (auto& s_ : st)
          for (size_t i = 1; i < s_.size(); i++) {
            vec2 a = s_[i - 1], ab = s_[i] - a;
            float l = length(ab);
            float k = sat(dot(p - a, ab) / std::max(1e-9f, dot(ab, ab)));
            float d = length(p - (a + ab * k));
            if (d < best) { best = d; at = (run + l * k) / total; }
            run += l;
          }
        field[size_t(y) * DW + x] = {best, at};
      }
    });
    digitsT = tex2D(DW, DH, GL_RG32F);
    glTextureSubImage2D(digitsT.id, 0, 0, 0, DW, DH, GL_RG, GL_FLOAT, field.data());
  }

  // a tiling noise texture for sky, flames and snow
  {
    const int N = 512;
    std::vector<uint8_t> px(size_t(N) * N * 4);
    auto tile = [](float x, float y, int period, uint32_t seed) {
      int ix = int(std::floor(x)), iy = int(std::floor(y));
      float fx = x - ix, fy = y - iy;
      fx = fx * fx * (3 - 2 * fx);
      fy = fy * fy * (3 - 2 * fy);
      auto h = [&](int a, int b) { return hash3i((ix + a) % period, (iy + b) % period, int(seed)); };
      return lerpf(lerpf(h(0, 0), h(1, 0), fx), lerpf(h(0, 1), h(1, 1), fx), fy);
    };
    parallelFor(N, [&](int y) {
      for (int x = 0; x < N; x++)
        for (int c = 0; c < 4; c++) {
          float v = 0, amp = 0.5f;
          int period = 8 << c;
          for (int o = 0; o < 4 && period <= N / 2; o++) {
            v += amp * tile(float(x) * period / N, float(y) * period / N, period, c * 7 + o + 1);
            period *= 2;
            amp *= 0.5f;
          }
          px[(size_t(y) * N + x) * 4 + c] = uint8_t(sat(v * 1.12f) * 255);
        }
    });
    noiseT = tex2D(N, N, GL_RGBA8, true, 8);
    glTextureSubImage2D(noiseT.id, 0, 0, 0, N, N, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
    glTextureParameteri(noiseT.id, GL_TEXTURE_WRAP_S, GL_REPEAT);
    glTextureParameteri(noiseT.id, GL_TEXTURE_WRAP_T, GL_REPEAT);
    glGenerateTextureMipmap(noiseT.id);
  }

  // profile pictures
  {
    int n, size, crowd;
    std::ifstream a(dir + "/avatars.txt");
    a >> n >> size >> crowd;
    std::vector<uint8_t> bin = readBin(dir + "/avatars.bin");
    if (bin.size() != size_t(n) * size * size * 4) { fprintf(stderr, "avatars.bin size mismatch\n"); exit(1); }
    glCreateTextures(GL_TEXTURE_2D_ARRAY, 1, &avatarsT.id);
    glTextureStorage3D(avatarsT.id, 10, GL_RGBA8, size, size, n);
    glTextureSubImage3D(avatarsT.id, 0, 0, 0, 0, size, size, n, GL_RGBA, GL_UNSIGNED_BYTE, bin.data());
    mipParams(avatarsT.id);
    glGenerateTextureMipmap(avatarsT.id);
  }
  // handles and captions
  {
    std::vector<uint8_t> bin = readBin(dir + "/text.bin");
    std::ifstream f(dir + "/text.idx");
    std::string name;
    int tw, th;
    size_t off;
    float pad, base, adv;
    while (f >> name >> tw >> th >> off >> pad >> base >> adv) {
      int levels = 1;
      while ((std::min(tw, th) >> levels) > 4) levels++;
      Tex t = tex2D(tw, th, GL_RGB8, true, levels);
      glTextureSubImage2D(t.id, 0, 0, 0, tw, th, GL_RGB, GL_UNSIGNED_BYTE, bin.data() + off);
      mipParams(t.id);
      glGenerateTextureMipmap(t.id);
      textT.push_back(t);
    }
  }
  glCheck("init");
}

void Renderer::draw(const Frame& f, int frameIndex) {
  lightB.upload(f.lights.data(), f.lights.size() * sizeof(Light));
  climberB.upload(f.climbers.data(), f.climbers.size() * sizeof(Inst));
  if (!f.sitters.empty()) sitterB.upload(f.sitters.data(), f.sitters.size() * sizeof(Inst));
  if (!f.staffs.empty()) staffB.upload(f.staffs.data(), f.staffs.size() * sizeof(Inst));
  spriteB.upload(f.sprites.data(), f.sprites.size() * sizeof(Sprite));
  if (!f.ribbons.empty()) ribbonB.upload(f.ribbons.data(), f.ribbons.size() * sizeof(RibbonVert));

  glBindFramebuffer(GL_FRAMEBUFFER, hdrF);
  glViewport(0, 0, W * ss, H * ss);
  const float zero[4] = {0, 0, 0, 0};
  const float one = 1.0f;
  glDepthMask(GL_TRUE);
  glClearNamedFramebufferfv(hdrF, GL_COLOR, 0, zero);
  glClearNamedFramebufferfv(hdrF, GL_DEPTH, 0, &one);
  glEnable(GL_DEPTH_TEST);
  glDepthFunc(GL_LEQUAL);
  glDisable(GL_BLEND);

  lightB.bindSSBO(1);
  auto common = [&](Program& p) {
    p.use();
    p.set("uVP", f.vp);
    p.set("uCam", f.cam.pos);
    p.set("uMoon", MOON_DIR);
    p.set("uTime", f.time);
    p.set("uAurora", f.aurora);
    p.set("uNLights", int(f.lights.size()));
  };
  trailT.bind(0);
  noiseT.bind(1);
  common(terrainP);
  terrainP.setv4("uShadowers[0]", f.shadowers.data(), std::min<int>(48, f.shadowers.size()));
  terrainP.set("uNShadowers", std::min<int>(48, int(f.shadowers.size())));
  terrainP.set("uFirePos", vec2(world->fire.x, world->fire.z));
  glBindVertexArray(terrain.vao);
  glDrawElementsInstanced(GL_TRIANGLES, terrain.count, GL_UNSIGNED_INT, nullptr, 1);

  common(propP);
  auto props = [&](GpuMesh& m, Buffer& b, int n) {
    if (!n) return;
    b.bindSSBO(0);
    glBindVertexArray(m.vao);
    glDrawElementsInstanced(GL_TRIANGLES, m.count, GL_UNSIGNED_INT, nullptr, n);
  };
  props(tree, treeB, nTrees);
  props(log, logB, nLogs);
  props(stone, stoneB, nStones);
  props(tent, tentB, nTents);
  props(climber, climberB, int(f.climbers.size()));
  props(sitter, sitterB, int(f.sitters.size()));
  props(pole, staffB, int(f.staffs.size()));
  props(cornice, corniceB, 1);
  props(pole, poleB, nPoles);
  props(flag, flagB, nFlags);

  // the frozen lake
  common(lakeP);
  lakeP.set("uLake", vec4(LAKE_X, LAKE_Z, LAKE_RX, LAKE_RZ));
  lakeP.set("uLevel", LAKE_Y);
  horizonT.bind(3);
  glBindVertexArray(emptyVao);
  glDrawArrays(GL_TRIANGLES, 0, 6);

  // sky fills what the mountain left empty
  glDepthMask(GL_FALSE);
  glBindVertexArray(emptyVao);
  skyP.use();
  skyP.set("uIVP", f.ivp);
  skyP.set("uCam", f.cam.pos);
  skyP.set("uTime", f.time);
  skyP.set("uAurora", f.aurora);
  skyP.set("uMoon", MOON_DIR);
  skyP.set("uDigitsAt", f.digitsAt);
  skyP.set("uDigitsH", f.digitsH);
  skyP.set("uDigitsA", f.digitsA);
  skyP.set("uDepthNdc", 1.0f);
  noiseT.bind(1);
  glDrawArrays(GL_TRIANGLES, 0, 3);

  // the aurora's handwriting, behind the mountain but in front of far ranges
  if (f.digitsA > 0.002f) {
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE);
    digitsP.use();
    float dist = 430.0f;
    vec4 c = mul4(f.proj, vec4(0, 0, -dist, 1));
    digitsP.set("uDepthNdc", c.z / c.w);
    digitsP.set("uTime", f.time);
    digitsP.set("uDigitsAt", f.digitsAt);
    digitsP.set("uDigitsH", f.digitsH);
    digitsP.set("uDigitsA", f.digitsA);
    digitsP.set("uWrite", f.write);
    digitsP.set("uBoom", f.boom);
    digitsT.bind(2);
    noiseT.bind(1);
    glDrawArrays(GL_TRIANGLES, 0, 3);
  }

  // aurora ribbons
  if (!f.ribbons.empty()) {
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE, GL_ONE);
    ribbonP.use();
    vec4 c = mul4(f.proj, vec4(0, 0, -430.0f, 1));
    ribbonP.set("uDepthNdc", c.z / c.w);
    ribbonP.set("uTime", f.time);
    noiseT.bind(1);
    ribbonB.bindSSBO(0);
    glDrawArrays(GL_TRIANGLES, 0, GLsizei(f.ribbons.size()));
  }

  // flames
  glEnable(GL_BLEND);
  glBlendFunc(GL_ONE, GL_ONE);
  flameP.use();
  flameP.set("uVP", f.vp);
  flameP.set("uCam", f.cam.pos);
  flameP.set("uTime", f.time);
  flameP.set("uBase", world->fire);
  flameP.set("uScale", f.fireScale);
  flameP.set("uFlick", f.fire);
  noiseT.bind(1);
  glDrawArraysInstanced(GL_TRIANGLES, 0, 6, 9);

  // points of light
  spriteB.bindSSBO(0);
  spriteP.use();
  glDrawArraysInstanced(GL_TRIANGLES, 0, 6, GLsizei(f.sprites.size()));

  // ---- bloom ----
  glDisable(GL_DEPTH_TEST);
  glDisable(GL_BLEND);
  downP.use();
  // a half and a quarter size copy for focus and motion blur
  glBindFramebuffer(GL_FRAMEBUFFER, halfF);
  glViewport(0, 0, halfT.w, halfT.h);
  downP.set("uTexel", vec2(1.0f / hdr.w, 1.0f / hdr.h));
  downP.set("uFirst", 1);
  hdr.bind(0);
  glDrawArrays(GL_TRIANGLES, 0, 3);
  glBindFramebuffer(GL_FRAMEBUFFER, smallF);
  glViewport(0, 0, smallT.w, smallT.h);
  downP.set("uTexel", vec2(1.0f / halfT.w, 1.0f / halfT.h));
  downP.set("uFirst", 0);
  halfT.bind(0);
  glDrawArrays(GL_TRIANGLES, 0, 3);
  const Tex* src = &hdr;
  for (int i = 0; i < BLOOM; i++) {
    glBindFramebuffer(GL_FRAMEBUFFER, bloomF[i]);
    glViewport(0, 0, bloom[i].w, bloom[i].h);
    downP.set("uTexel", vec2(1.0f / src->w, 1.0f / src->h));
    downP.set("uFirst", i == 0 ? 1 : 0);
    src->bind(0);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    src = &bloom[i];
  }
  glEnable(GL_BLEND);
  glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
  upP.use();
  for (int i = BLOOM - 2; i >= 0; i--) {
    glBindFramebuffer(GL_FRAMEBUFFER, bloomF[i]);
    glViewport(0, 0, bloom[i].w, bloom[i].h);
    upP.set("uTexel", vec2(1.0f / bloom[i + 1].w, 1.0f / bloom[i + 1].h));
    bloom[i + 1].bind(0);
    glDrawArrays(GL_TRIANGLES, 0, 3);
  }

  // ---- tone map to 1080p ----
  glDisable(GL_BLEND);
  glBindFramebuffer(GL_FRAMEBUFFER, outF);
  glViewport(0, 0, W, H);
  finalP.use();
  hdr.bind(0);
  bloom[0].bind(1);
  bloom[2].bind(2);
  depth.bind(3);
  smallT.bind(4);
  finalP.set("uFocus", f.focus);
  finalP.set("uDof", f.dof);
  finalP.set("uMotion", f.motion);
  finalP.set("uExposure", f.exposure);
  finalP.set("uBlur", f.blur);
  finalP.set("uDim", f.dim);
  finalP.set("uFrame", frameIndex);
  glDrawArrays(GL_TRIANGLES, 0, 3);

  // ---- faces and handles ----
  glEnable(GL_BLEND);
  glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
  overP.use();
  avatarsT.bind(0);
  depth.bind(3);
  overP.set("uFlame", f.flame);
  for (const Over& o : f.over) {
    overP.set("uKind", o.kind);
    overP.set("uAlpha", o.alpha);
    overP.set("uColor", o.ring);
    overP.set("uZ", o.z);
    overP.set("uBlur", o.blur);
    overP.set("uHaze", o.haze);
    overP.set("uBehind", o.behind);
    if (o.kind == OV_DISC) {
      float m = o.a * 1.45f + 8;
      overP.set("uRect", vec4(o.x - m, o.y - m, o.x + m, o.y + m));
      overP.set("uDisc", vec4(o.x, o.y, o.a, o.b));
      overP.set("uLayer", float(o.tex));
      overP.set("uBright", o.bright);
      overP.set("uGold", o.gold);
      overP.set("uLantern", o.lantern);
      overP.set("uGlow", o.glow);
      overP.set("uFire", o.fire);
      overP.set("uSoft", o.soft);
    } else if (o.kind == OV_PILL) {
      float m = o.b * 1.1f + 6;
      overP.set("uRect", vec4(o.x - o.a - m, o.y - o.b - m, o.x + o.a + m, o.y + o.b + m));
      overP.set("uDisc", vec4(o.x, o.y, o.a, o.b));
      overP.set("uGold", o.gold);
      overP.set("uLantern", o.lantern);
      overP.set("uBright", o.bright);
      overP.set("uGlow", o.glow);
      overP.set("uFire", o.fire);
      if (o.lantern > 0.5f) {  // the beads reach past the plate
        float g = o.fire + o.bright + 6;
        overP.set("uRect", vec4(o.x - o.a - g, o.y - o.b - g, o.x + o.a + g, o.y + o.b + g));
      }
    } else if (o.kind == OV_PUFF) {
      overP.set("uRect", vec4(o.x - o.a, o.y - o.a, o.x + o.a, o.y + o.a));
    } else if (o.kind == OV_LINE) {
      float m = o.bright * 6;
      overP.set("uRect", vec4(std::min(o.x, o.a) - m, std::min(o.y, o.b) - m, std::max(o.x, o.a) + m, std::max(o.y, o.b) + m));
      overP.set("uGlow", o.glow);
      overP.set("uDisc", vec4(o.x, o.y, o.a, o.b));
      overP.set("uBright", o.bright);
    } else if (o.kind == OV_SHADE) {
      overP.set("uRect", vec4(o.x - o.a, o.y - o.b, o.x + o.a, o.y + o.b));
    } else {
      const Tex& t = textT[o.tex];
      float k = o.a / 128.0f;
      float tw = t.w * k, th = t.h * k;
      float base = 128.0f * 1.22f;  // baseline inside the texture, matches prep.py
      float x0 = o.x - tw * 0.5f, y0 = o.y - (int(base) - 128.0f * 0.36f) * k;
      overP.set("uRect", vec4(x0, y0, x0 + tw, y0 + th));
      overP.set("uOutline", o.outline);
      t.bind(1);
    }
    glDrawArrays(GL_TRIANGLES, 0, 6);
  }
  glDisable(GL_BLEND);
}

void Renderer::read(std::vector<uint8_t>& rgb) {
  rgb.resize(size_t(W) * H * 3);
  glBindFramebuffer(GL_FRAMEBUFFER, outF);
  glReadPixels(0, 0, W, H, GL_RGB, GL_UNSIGNED_BYTE, rgb.data());
}
