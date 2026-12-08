# 150 followers: a thank-you film written entirely in code

A 40 second night climb made to celebrate 150 followers on [@exitcode0dev](https://x.com/exitcode0dev). Every follower is a light on the mountain, the people closest to the account sit around the fire at the summit, and the aurora writes 150 over the peak.

It was written by Claude Sonnet 5.6 in Claude Code as a C++ and OpenGL renderer with its own synthesized sound. No video model and no editing software.

- **Result:** [`150-followers.mp4`](./150-followers.mp4), 1920x1080 at 60 fps, 40 seconds
- **Prompt:** [`PROMPT.md`](./PROMPT.md), the first message
- **Follow-ups:** [`follow-ups/`](./follow-ups/), the 5 notes sent after each render (a new seating order, a corrected picture and fix lists)
- **Code:** [`source/`](./source/)

## Profile pictures are not included

The pictures belong to the people in the film, so they are not in this repo. `source/vips.json` lists the handles and the file names the build expects. To make your own version, put your pictures in `vip-pfps/`, `crowd-pfps/` and `owner.jpg` next to `vips.json` and edit the list.

## Build

Needs g++ (C++20), OpenGL 4.6 with EGL, ffmpeg and Python with Pillow. `source/build.sh` compiles the renderer and `source/make.sh` runs the whole film: picture prep, checks, sound, render and mux. The scripts expect the original folder layout, so check the paths at the top of `make.sh` first. This repo copy has not been rebuilt from a clean checkout.
