// film still  <assets> <t,t,...> <dir>        single frames for review (PPM)
// film render <assets> <out.mp4> [t0 t1]      picture only, piped to ffmpeg
// film check  <assets>                        audit: how long is every handle readable?
// film cues   <assets> <cues.txt>             headlamp switch-on times for the synth
#include <ctime>
#include "render.h"

static void savePPM(const std::vector<uint8_t>& px, const std::string& path) {
  FILE* f = fopen(path.c_str(), "wb");
  if (!f) { fprintf(stderr, "cannot write %s\n", path.c_str()); exit(1); }
  fprintf(f, "P6\n1920 1080\n255\n");
  for (int y = 1079; y >= 0; y--) fwrite(&px[size_t(y) * 1920 * 3], 1, 1920 * 3, f);
  fclose(f);
}

// ---------------------------------------------------------------- audit
// The rules from the brief and the review, measured on every frame of the film.
struct Box {
  float x0, y0, x1, y1;
  bool hits(const Box& o) const { return x0 < o.x1 && o.x0 < x1 && y0 < o.y1 && o.y0 < y1; }
};

static int check(const Show& show) {
  std::vector<float> adv(show.text.size() + 1, 0);
  std::vector<std::string> label(show.text.size() + 1);
  for (auto& [n, ti] : show.text) adv[ti.index] = ti.adv, label[ti.index] = n;
  auto boxOf = [&](const Over& o) {
    float w = adv[o.tex] * o.a / 128.0f;
    return Box{o.x - w / 2, o.y - o.a * 0.42f, o.x + w / 2, o.y + o.a * 0.50f};
  };
  struct Stat {
    float run = 0, best = 0, bestFont = 0, curFont = 1e9f, total = 0;
    int grey = 0, worstGrey = 0, orphan = 0, worstOrphan = 0;
  } climb[NVIP + 1], fin[NVIP + 1];
  std::map<std::string, int> edgeFrames;
  float ringRun = 0, ringBest = 0;  // all twelve of the inner circle readable at once
  int cutNamed = 0, cutOther = 0;   // faces sliced by the edge of the picture
  for (int i = 0; i < FRAMES; i++) {
    float t = float(i) / FPS;
    Frame f = show.frame(t);
    bool good[NVIP + 1] = {}, face[NVIP + 1] = {}, sharp[NVIP + 1] = {}, named[NVIP + 1] = {}, grey[NVIP + 1] = {}, plate[NVIP + 1] = {};
    float font[NVIP + 1] = {};
    for (const Over& o : f.over) {
      if (!o.vip) continue;
      if (o.kind == OV_DISC && o.alpha > 0.5f && o.x > 0 && o.x < 1920 && o.y > 0 && o.y < 1080) {
        face[o.vip] = true;
        // a big face must carry its name, in focus or not
        if (o.a * 2 > 115) sharp[o.vip] = true;
      }
      if (o.kind == OV_PILL && o.alpha >= 0.999f) plate[o.vip] = true;
    }
    if (t < T_LIFT) {
      bool anyCutNamed = false, anyCutOther = false;
      for (const Over& o : f.over) {
        if (o.kind != OV_DISC || !o.vip || o.alpha <= 0.5f) continue;
        if (o.x + o.a < 0 || o.x - o.a > 1920 || o.y + o.a < 0 || o.y - o.a > 1080) continue;
        if (o.x - o.a >= 0 && o.x + o.a <= 1920 && o.y - o.a >= 0 && o.y + o.a <= 1080) continue;
        bool has = false;
        for (const Over& q : f.over) has = has || (q.kind == OV_TEXT && q.vip == o.vip && q.alpha > 0.5f);
        (has ? anyCutNamed : anyCutOther) = true;
      }
      cutNamed += anyCutNamed, cutOther += anyCutOther;
    }
    for (size_t k = 0; k < f.over.size(); k++) {
      const Over& o = f.over[k];
      if (o.kind != OV_TEXT || o.alpha <= 0.05f) continue;
      Box tb = boxOf(o);
      bool inside = tb.x0 >= 60 && tb.x1 <= 1860 && tb.y0 >= 60 && tb.y1 <= 1020;
      if (!inside && o.alpha > 0.5f) edgeFrames[label[o.tex]]++;
      if (!o.vip) continue;
      if (o.alpha > 0.5f) named[o.vip] = true;
      if (o.alpha < 0.95f) grey[o.vip] = true;
      bool ok = inside && o.alpha >= 0.999f && plate[o.vip];
      for (size_t j = k + 1; j < f.over.size() && ok; j++) {  // anything painted over the handle
        const Over& p = f.over[j];
        if (p.alpha <= 0.2f) continue;
        if (p.kind == OV_DISC) {
          float cx = clampf(p.x, tb.x0, tb.x1), cy = clampf(p.y, tb.y0, tb.y1);
          if (std::hypot(cx - p.x, cy - p.y) < p.a) ok = false;
        } else if (p.kind == OV_TEXT && tb.hits(boxOf(p))) {
          ok = false;
        }
      }
      good[o.vip] = good[o.vip] || (ok && face[o.vip]);
      font[o.vip] = std::max(font[o.vip], o.a);
    }
    bool all = t < T_LIFT;
    for (int r = 1; r <= INNER; r++) all = all && good[r];
    ringRun = all ? ringRun + 1.0f / FPS : 0;
    ringBest = std::max(ringBest, ringRun);
    for (int r = 1; r <= NVIP; r++) {
      Stat& s = t < T_LIFT ? climb[r] : fin[r];
      if (good[r]) {
        s.total += 1.0f / FPS;
        s.run += 1.0f / FPS;
        s.curFont = std::min(s.curFont, font[r]);
        if (s.run > s.best) s.best = s.run, s.bestFont = s.curFont;
      } else {
        s.run = 0;
        s.curFont = 1e9f;
      }
      s.grey = grey[r] ? s.grey + 1 : 0;
      s.worstGrey = std::max(s.worstGrey, s.grey);
      s.orphan = (sharp[r] && !named[r] && t < T_LIFT) ? s.orphan + 1 : 0;
      s.worstOrphan = std::max(s.worstOrphan, s.orphan);
    }
  }
  printf("rank  on the climb: readable s @ px   half-faded frames   face without name   final: readable s @ px\n");
  float minClimb = 1e9f, minFinal = 1e9f, minFont = 1e9f, minFinalFont = 1e9f;
  int worstGrey = 0, worstOrphan = 0;
  for (int r = 1; r <= NVIP; r++) {
    printf("%4d  %12.2f s @ %5.1f %14d %18d %17.2f s @ %4.1f\n", r, climb[r].best, climb[r].bestFont,
           climb[r].worstGrey, climb[r].worstOrphan, fin[r].best, fin[r].bestFont);
    minClimb = std::min(minClimb, climb[r].best);
    minFont = std::min(minFont, climb[r].bestFont);
    worstGrey = std::max(worstGrey, climb[r].worstGrey);
    worstOrphan = std::max(worstOrphan, climb[r].worstOrphan);
    minFinal = std::min(minFinal, fin[r].best);
    minFinalFont = std::min(minFinalFont, fin[r].bestFont);
  }
  // the final frame: every face at once, the inner circle inside the outer ring
  Frame f = show.frame(T_CARD - 0.4f);
  float dist[NVIP + 1] = {};
  int faces = 0;
  for (const Over& o : f.over)
    if (o.kind == OV_DISC && o.vip && o.alpha > 0.95f && o.x - o.a >= 48 && o.x + o.a <= 1872 && o.y - o.a >= 48 && o.y + o.a <= 1032)
      faces++, dist[o.vip] = std::hypot((o.x - HERO_CX) / RING2_A, (o.y - HERO_CY) / RING2_B);
  float innerMax = 0, outerMin = 1e9f;
  for (int r = 1; r <= INNER; r++) innerMax = std::max(innerMax, dist[r]);
  for (int r = INNER + 1; r <= NVIP; r++) outerMin = std::min(outerMin, dist[r]);
  bool closest = true;
  for (int r = 2; r <= NVIP; r++) closest = closest && dist[1] < dist[r];
  int edge = 0;
  for (auto& [n, c] : edgeFrames) printf("text '%s' within 60 px of the edge for %d frames\n", n.c_str(), c), edge += c;
  printf("\nclimb: shortest readable %.2f s, smallest %.1f px, longest half-fade %d frames, longest sharp face without name %d frames\n",
         minClimb, minFont, worstGrey, worstOrphan);
  printf("fire: all %d inner-circle handles readable together for %.2f s\n", INNER, ringBest);
  printf("inner circle, seconds each name is readable in all before the 150:");
  for (int r = 1; r <= INNER; r++) printf(" %d:%.1f", r, climb[r].total);
  printf("\nfaces cut by the edge: %d frames with a named one, %d with an unnamed one\n", cutNamed, cutOther);
  printf("final: %d / %d faces at %.1f s, inner ring out to %.2f, outer ring from %.2f, rank 1 closest: %s, every name readable at least %.2f s at %.1f px\n",
         faces, NVIP, T_CARD - 0.4f, innerMax, outerMin, closest ? "yes" : "NO", minFinal, minFinalFont);
  printf("frames with text near the edge: %d\n", edge);
  bool pass = minClimb >= 0.8f && worstGrey <= 8 && worstOrphan <= 8 && ringBest >= 0.8f && faces == NVIP && innerMax < outerMin &&
              closest && minFinal >= 0.8f && edge == 0 && cutNamed <= 8 && cutOther <= 8;
  printf("%s\n", pass ? "PASS" : "FAIL");
  return pass ? 0 : 2;
}

int main(int argc, char** argv) {
  if (argc < 3) {
    fprintf(stderr, "usage: film still|render|check <assets> ...\n");
    return 1;
  }
  std::string mode = argv[1], assets = argv[2];
  if (const char* sd = getenv("SHADERS")) gShaderDir = sd;
  static World world;
  static Show show;
  static Renderer ren;
  time_t t0 = time(nullptr);
  world.build();
  show.init(world, assets);
  fprintf(stderr, "world built in %lds: %zu terrain verts, %zu trees\n", long(time(nullptr) - t0), world.terrain.v.size(), world.trees.size());
  if (mode == "check") return check(show);
  if (mode == "cues") {
    FILE* f = fopen(argv[3], "w");
    if (!f) return 1;
    for (float t : show.lampTimes()) fprintf(f, "%.4f\n", t);
    fclose(f);
    return 0;
  }

  glInit();
  ren.init(world, show, assets);
  std::vector<uint8_t> px;
  if (mode == "still") {
    std::string list = argv[3], dir = argv[4];
    for (size_t p = 0; p < list.size();) {
      size_t q = list.find(',', p);
      if (q == std::string::npos) q = list.size();
      int i = std::clamp(int(std::lround(atof(list.substr(p, q - p).c_str()) * FPS)), 0, FRAMES - 1);
      Frame f = show.frame(float(i) / FPS);
      ren.draw(f, i);
      ren.read(px);
      char name[64];
      snprintf(name, sizeof name, "/t%06.2f.ppm", i / double(FPS));
      savePPM(px, dir + name);
      glCheck(name);
      printf("%s  sprites %zu lights %zu overlays %zu\n", name + 1, f.sprites.size(), f.lights.size(), f.over.size());
      p = q + 1;
    }
    return 0;
  }
  if (mode == "render") {
    std::string out = argv[3];
    int a = argc > 4 ? int(std::lround(atof(argv[4]) * FPS)) : 0;
    int b = argc > 5 ? std::min(FRAMES, int(std::lround(atof(argv[5]) * FPS))) : FRAMES;
    std::string cmd =
        "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 60 -i - "
        "-vf vflip,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p "
        "-c:v libx264 -preset slow -crf 17 -maxrate 17M -bufsize 34M -profile:v high -level 4.2 "
        "-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -movflags +faststart \"" + out + "\"";
    FILE* pipe = popen(cmd.c_str(), "w");
    if (!pipe) return 1;
    t0 = time(nullptr);
    for (int i = a; i < b; i++) {
      Frame f = show.frame(float(i) / FPS);
      ren.draw(f, i);
      ren.read(px);
      if (fwrite(px.data(), 1, px.size(), pipe) != px.size()) {
        fprintf(stderr, "ffmpeg pipe broke at frame %d\n", i);
        return 1;
      }
      if (i % 300 == 0) {
        printf("frame %d / %d  (%lds)\n", i, b, long(time(nullptr) - t0));
        fflush(stdout);
        glCheck("render");
      }
    }
    int rc = pclose(pipe);
    printf("done in %lds, ffmpeg %d\n", long(time(nullptr) - t0), rc);
    return rc ? 1 : 0;
  }
  return 1;
}
