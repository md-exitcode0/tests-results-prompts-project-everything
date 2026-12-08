#!/bin/sh
# Builds the renderer.   usage: ./build.sh <build-dir>
set -e
cd "$(dirname "$0")"
B=${1:-build}
mkdir -p "$B/obj"
pids=""
for f in gl world show render main; do
  g++ -O2 -std=c++20 -pthread -Wall -Wno-unused-variable -Wno-misleading-indentation -c src/$f.cpp -o "$B/obj/$f.o" &
  pids="$pids $!"
done
for p in $pids; do wait $p; done
g++ -O2 -pthread "$B"/obj/gl.o "$B"/obj/world.o "$B"/obj/show.o "$B"/obj/render.o "$B"/obj/main.o -o "$B/film" -lEGL
