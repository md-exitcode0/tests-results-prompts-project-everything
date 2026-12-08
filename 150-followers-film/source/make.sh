#!/bin/sh
# Renders the whole film: textures, pictures, sound, mux, thumbnail.
#   usage: ./make.sh [build-dir]     (default: a temporary folder, removed afterwards)
# Needs g++, EGL with OpenGL 4.6, ffmpeg and Python with Pillow.
# A bigger picture dropped into ../from-tibo/ as <rank>_<handle>.jpg replaces the original.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(dirname "$HERE")
if [ -n "$1" ]; then
  mkdir -p "$1"
  B=$(cd "$1" && pwd)
else
  B=$(mktemp -d)
  trap 'rm -rf "$B"' EXIT
fi
mkdir -p "$ROOT/out"

python3 -I "$HERE/prep.py" "$ROOT" "$B/assets"
"$HERE/build.sh" "$B"
g++ -O3 -std=c++20 -ffast-math -Wall "$HERE/audio/synth.cpp" -o "$B/synth"

cd "$HERE" # the renderer loads shaders/ from here
"$B/film" check "$B/assets" # stops here if a name, margin or rank-order rule fails
"$B/film" cues "$B/assets" "$B/cues.txt"
"$B/synth" "$B/cues.txt" "$B/sound.wav"
nice -n 15 "$B/film" render "$B/assets" "$B/picture.mp4"
nice -n 15 ffmpeg -v error -y -i "$B/picture.mp4" -i "$B/sound.wav" -map 0:v:0 -map 1:a:0 \
  -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "$ROOT/out/150-followers.mp4"

"$B/film" still "$B/assets" 36.2 "$B" >/dev/null
ffmpeg -v error -y -i "$B/t036.20.ppm" -frames:v 1 -update 1 "$ROOT/out/thumbnail.png"
rm -f "$B/t036.20.ppm" "$B/picture.mp4"
ls -l "$ROOT/out"
