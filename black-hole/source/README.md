# Black hole swallowing a planet

15 s, 1920x1080, 30 fps. Rendered by Python and custom GPU shaders running
inside Blender 5.3 (its `gpu` module, not Cycles or EEVEE). No external assets.

| file | what it does |
|---|---|
| `sim.py` | planet orbit and particle tidal disruption (about 1.05 million particles) |
| `shaders/trace.glsl` | bends each camera ray around the black hole; disk, planet, debris, jets, sky |
| `shaders/down.glsl`, `up.glsl`, `final.glsl` | bloom and colour grade |
| `render.py` | timeline, camera, frame rendering |
| `audio.py` | synthesises the soundtrack |

## Rebuild (about 11 minutes on an RTX 4050 laptop)

    blender -b --factory-startup --python render.py -- video --samples 6
    blender -b --factory-startup --python audio.py
    ffmpeg -y -i out/blackhole_silent.mp4 -i out/soundtrack.wav -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart out/blackhole.mp4

Test frames at chosen seconds:

    blender -b --factory-startup --python render.py -- stills 0 4.4 10.7 --width 960

## What is physical and what is art direction

Light paths are integrated for a non-spinning (Schwarzschild) black hole, with
Doppler beaming and gravitational redshift on the disk. The breakup is a particle
simulation in an approximate (Paczynski-Wiita) potential. The siphon stream,
the drag that settles debris into the disk, the outburst, the jets, the timing
and the relative sizes are staged for the film.
