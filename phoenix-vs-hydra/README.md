# Phoenix vs Hydra: a 90 second film written entirely in code

![Phoenix vs Hydra](./thumbnail.png)

- **Model:** Claude Sonnet 5.6
- **Date:** 2026-12-07
- **Made with:** a custom C++ / OpenGL 4.6 renderer the model wrote from scratch, a C++ sound synthesizer, and ffmpeg. About 12,000 lines. Every creature, particle, light and sound is code: no video model, no image model, no downloaded assets.
- **Result:** [`phoenix-vs-hydra.mp4`](./phoenix-vs-hydra.mp4), 1920x1080 at 60 fps, 90 seconds (re-encoded at crf 21 to fit GitHub's 100 MB file limit, same resolution and frame rate)
- **Prompt:** [`PROMPT.md`](./PROMPT.md), the first message only
- **Code:** [`source/`](./source/), including the model's own shot plan in [`source/PLAN.md`](./source/PLAN.md)

## How it was made

Sonnet 5.6 got one prompt and worked for just under two hours: it planned 16 beats, wrote the renderer, the creatures, the world and the soundtrack, and rendered a full first cut. Then the session hit its usage limit before the last step of the prompt ("watch the full film once and improve the three weakest shots").

That last pass was finished by Phoenix, our own agent, on a different model: it retuned the camera in the chase, the death and rebirth burst around 70 s, the head-on clash around 76 s, and the blink and ripple at the very end. The code here is the final version with those changes in it. Everything else is as Sonnet 5.6 wrote it.

## Build it yourself

Needs g++ (C++20), OpenGL 4.6 with EGL, and ffmpeg. From `source/`:

```
./make.sh
```

The first run builds a mesh cache, then renders the picture, synthesizes the sound and writes the mp4. The full render took about 19 minutes on a laptop RTX 4050.

There is a pelican on a bicycle hidden in the film.
