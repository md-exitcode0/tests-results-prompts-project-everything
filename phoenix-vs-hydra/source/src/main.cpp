// film still <t,t,...> <dir> [ss]     render single frames for review
// film render <t0> <t1> <out.mp4> [ss]
// film events <out.txt>               the sound cue list only
#include <ctime>
#include "film.h"

static void savePPM(const std::vector<uint8_t>& px, const std::string& path) {
  FILE* f = fopen(path.c_str(), "wb");
  fprintf(f, "P6\n%d %d\n255\n", 1920, 1080);
  for (int y = 1079; y >= 0; y--) fwrite(&px[size_t(y) * 1920 * 3], 1, 1920 * 3, f);
  fclose(f);
}
static void saveEvents(const Film& film, const std::string& path) {
  FILE* f = fopen(path.c_str(), "w");
  for (const SoundEvent& e : film.sounds) fprintf(f, "%.4f %s %.4f %.4f %.4f\n", e.t, e.name.c_str(), e.gain, e.pan, e.param);
  fclose(f);
}

int main(int argc, char** argv) {
  if (argc < 3) {
    fprintf(stderr, "usage: film still|render|events ...\n");
    return 1;
  }
  std::string mode = argv[1];
  static Film film;
  if (mode == "events") {
    film.init(1.0f);
    for (int i = 0; i < FRAMES; i++) film.step(false, false);
    saveEvents(film, argv[2]);
    return 0;
  }
  if (mode == "still") {
    std::vector<int> want;
    std::string list = argv[2], dir = argv[3];
    for (size_t p = 0; p < list.size();) {
      size_t q = list.find(',', p);
      if (q == std::string::npos) q = list.size();
      want.push_back(std::min(FRAMES - 1, int(std::lround(atof(list.substr(p, q - p).c_str()) * FPS))));
      p = q + 1;
    }
    std::sort(want.begin(), want.end());
    film.init(argc > 4 ? float(atof(argv[4])) : 1.0f);
    std::vector<uint8_t> px;
    size_t next = 0;
    time_t t0 = time(nullptr);
    for (int i = 0; i < FRAMES && next < want.size(); i++) {
      int ahead = want[next] - i;
      film.step(ahead <= 1, ahead <= 75);
      if (i == want[next]) {
        film.ren.readPixels(px);
        char name[64];
        snprintf(name, sizeof name, "/t%07.2f.ppm", i / double(FPS));
        savePPM(px, dir + name);
        glCheck(name);
        if (const char* cams = getenv("CAMS")) {  // "px,py,pz,tx,ty,tz,fov;..."
          std::string all = cams;
          int k = 0;
          for (size_t p = 0; p < all.size();) {
            size_t q = all.find(';', p);
            if (q == std::string::npos) q = all.size();
            Camera c = film.cam;
            sscanf(all.substr(p, q - p).c_str(), "%f,%f,%f,%f,%f,%f,%f", &c.pos.x, &c.pos.y, &c.pos.z, &c.target.x, &c.target.y, &c.target.z, &c.fov);
            c.aperture = 0;
            film.probe(c);
            film.ren.readPixels(px);
            char cn[64];
            snprintf(cn, sizeof cn, "/c%07.2f_%02d.ppm", i / double(FPS), k++);
            savePPM(px, dir + cn);
            p = q + 1;
          }
        }
        if (!film.hy.fallen.empty()) { vec3 h = film.hy.fallen[0].p.back(); printf("  fallen head (%.1f,%.1f,%.1f) stump (%.1f,%.1f,%.1f)\n", h.x, h.y, h.z, film.hy.stumpEnd(1).x, film.hy.stumpEnd(1).y, film.hy.stumpEnd(1).z); }
        printf("  cam (%.1f,%.1f,%.1f) -> (%.1f,%.1f,%.1f) fov %.1f\n", film.cam.pos.x, film.cam.pos.y, film.cam.pos.z, film.cam.target.x, film.cam.target.y, film.cam.target.z, film.cam.fov);
        printf("%s  inst %zu parts %zu lights %zu heads %zu  (%lds)\n", name + 1, film.scene.inst.size(), film.parts.size(), film.env.lights.size(),
               film.hy.heads.size(), long(time(nullptr) - t0));
        fflush(stdout);
        while (next < want.size() && want[next] == i) next++;
      }
    }
    return 0;
  }
  if (mode == "render") {
    int a = int(std::lround(atof(argv[2]) * FPS)), b = std::min(FRAMES, int(std::lround(atof(argv[3]) * FPS)));
    std::string out = argv[4];
    film.init(argc > 5 ? float(atof(argv[5])) : 1.5f);
    std::string cmd = "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 60 -i - -vf vflip "
                      "-c:v libx264 -preset slow -crf 19 -maxrate 30M -bufsize 60M -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 "
                      "-movflags +faststart \"" + out + "\"";
    FILE* pipe = popen(cmd.c_str(), "w");
    std::vector<uint8_t> px, first;
    time_t t0 = time(nullptr);
    for (int i = 0; i < b; i++) {
      bool draw = i >= a - 1 || i == 0;
      film.step(draw, i >= a - 75);
      if (i == 0) film.ren.readPixels(first);
      if (i >= a) {
        if (i == FRAMES - 1) px = first;   // the loop closes on the very first picture
        else film.ren.readPixels(px);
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
    }
    int rc = pclose(pipe);
    saveEvents(film, out + ".events.txt");
    printf("done in %lds, ffmpeg %d, %zu sound cues\n", long(time(nullptr) - t0), rc, film.sounds.size());
    return rc ? 1 : 0;
  }
  return 1;
}
