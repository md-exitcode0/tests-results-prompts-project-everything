#!/bin/sh
# Builds the film renderer.  usage: ./build.sh <object-dir> <binary>
set -e
cd "$(dirname "$0")"
OBJ=${1:-build}
BIN=${2:-build/film}
mkdir -p "$OBJ"
for f in gl mesh renderer fx assets world phoenix hydra film acts1 acts2 main; do
  if [ ! -f "$OBJ/$f.o" ] || [ -n "$(find src/$f.cpp src/*.h -newer "$OBJ/$f.o")" ]; then
    g++ -O2 -std=c++20 -pthread -w -c src/$f.cpp -o "$OBJ/$f.o" &
  fi
done
wait
for f in gl mesh renderer fx assets world phoenix hydra film acts1 acts2 main; do
  [ -f "$OBJ/$f.o" ] || { echo "failed: $f"; exit 1; }
done
g++ -O2 -std=c++20 -pthread "$OBJ"/gl.o "$OBJ"/mesh.o "$OBJ"/renderer.o "$OBJ"/fx.o "$OBJ"/assets.o "$OBJ"/world.o "$OBJ"/phoenix.o \
  "$OBJ"/hydra.o "$OBJ"/film.o "$OBJ"/acts1.o "$OBJ"/acts2.o "$OBJ"/main.o -o "$BIN" -lEGL
