// Every static model in the drowned city, sculpted from code.
#pragma once
#include "renderer.h"

struct FracturedModel {
  std::vector<GpuMesh*> mesh;
  std::vector<vec3> center;  // rest position of each piece in object space
};

struct Assets {
  // kings
  GpuMesh bodyRaised, bodyBroken, bodyCalm, kingHead, kingHeadBroken, sword;
  // temple
  GpuMesh templeBase, templeDrum;
  FracturedModel dome;
  // ruins
  GpuMesh column, columnBroken, columnStump, arch, wall, rock[4];
  FracturedModel columnPieces;
  // nature
  GpuMesh mushCap[3], mushStem[3];
  GpuMesh mangrove[3], mangroveLeaves[3];
  // props
  GpuMesh plank, lanternFrame, lanternGlass, unitSphere, unitCyl, unitBox;
  GpuMesh farTower[3], farRidge;
  FracturedModel moon;
  GpuMesh moonRock;
  // life
  GpuMesh bat, ravenBody, ravenHead, ravenFly, deer, fish;
  GpuMesh bikeFrame, bikeWheel, pelican, limb;
  // scorched ground
  GpuMesh ground, groundNear;
  void build();
};

float groundHeight(float x, float z);  // of the scorched world
