// OpenGL passes: mountain and sky in HDR at 2x, bloom, then faces and handles on top.
#pragma once
#include "gl.h"
#include "show.h"

struct GpuMesh {
  GLuint vao = 0;
  int count = 0;
};

struct Renderer {
  int ss = 2;  // supersampling of the 3D scene
  void init(const World& w, const Show& show, const std::string& assetDir);
  void draw(const Frame& f, int frameIndex);
  void read(std::vector<uint8_t>& rgb);  // 1920x1080, bottom row first

 private:
  const Show* show = nullptr;
  Program terrainP, propP, skyP, flameP, spriteP, downP, upP, finalP, overP, digitsP, lakeP, ribbonP;
  GpuMesh terrain, tree, log, stone, climber, sitter, tent, cornice, pole, flag;
  Buffer treeB, logB, stoneB, climberB, sitterB, staffB, lightB, spriteB, tentB, corniceB, poleB, flagB, ribbonB;
  int nTrees = 0, nLogs = 0, nStones = 0, nTents = 0, nPoles = 0, nFlags = 0;
  Tex hdr, depth, out, trailT, digitsT, avatarsT, noiseT, horizonT, halfT, smallT;
  std::vector<Tex> textT;
  std::vector<Tex> bloom;
  GLuint hdrF = 0, outF = 0, emptyVao = 0, halfF = 0, smallF = 0;
  std::vector<GLuint> bloomF;
  World const* world = nullptr;
};
