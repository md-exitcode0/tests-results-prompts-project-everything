#!/bin/sh
# Renders the whole film from source: picture, then sound, then the two mp4s.
#   ./make.sh [output-dir]
# Needs g++ (C++20), OpenGL 4.6 with EGL, and ffmpeg. Nothing is downloaded.
set -e
cd "$(dirname "$0")"
OUT=${1:-..}
mkdir -p build "$OUT"

./build.sh build/obj build/film
g++ -O3 -std=c++20 -ffast-math audio/synth.cpp -o build/synth

# picture (also writes the list of sound cues, stamped from the simulation)
build/film render 0 90 build/picture.mp4
build/synth build/picture.mp4.events.txt build/sound.wav 1.0

# full quality master
ffmpeg -v error -y -i build/picture.mp4 -i build/sound.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 320k -movflags +faststart "$OUT/phoenix_vs_hydra.mp4"

# a smaller copy for phones and sharing
ffmpeg -v error -y -i "$OUT/phoenix_vs_hydra.mp4" -c:v libx264 -preset slow -crf 23 -maxrate 10M -bufsize 20M \
  -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k \
  -movflags +faststart "$OUT/phoenix_vs_hydra_phone.mp4"

ls -lh "$OUT"/phoenix_vs_hydra*.mp4
