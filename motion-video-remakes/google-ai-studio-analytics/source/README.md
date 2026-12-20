# Google AI Studio · Analytics

A frame-timed motion study of [Google AI Studio’s original film](https://x.com/GoogleAIStudio/status/2132928835847168097). This is an independent reconstruction, not an official Google release or a working app. UI, text and example analytics follow the reference, not real account data. The rebuild uses redrawn graphics, a typeset interface, timed motion data and an original synthesized score. No source video or recorded audio is needed. Google and Firebase names and marks belong to their owners; bundled Google Sans fonts are under the SIL OFL in `type/OFL.txt`.

## Build from the unzipped folder

Use Python 3.11, native Cairo, libsndfile and FFmpeg with libx264 and AAC on PATH. On Debian/Ubuntu the system packages include `libcairo2`, `libsndfile1` and `ffmpeg`. In a terminal:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

On Windows substitute `.venv\Scripts\python.exe` for `.venv/bin/python`. Rendering requires no internet after setup. The script overwrites generated intermediates and `Studio.mp4` in this folder. The film is 1920×1080 at 30 fps with stereo sound. `score/score.wav` is the lossless soundtrack, generated on each full build.

## Edit the timeline

- `ink.py`: font masks, interpolation, blur, colour and glow helpers.
- `intro.py`: Studio ident, upgrade, data access and pointer.
- `database/build.py`: the data grid under the transition, frames 186–308. Run this file from `database/` if rebuilding just that layer.
- `publish.py`: Publish press, number wheel, coloured washes and counters, frames 300–689.
- `dashboard/draw.py`: map, country rows and devices, frames 690–933. `world.py` contains dot positions; `cues.json` drives motion.
- `reach.py`: closing type, optical focus, spectrum and URL, frames 934–1106.
- `score/prism.py`: music and effects. For cue times see `score/README.txt`.
- `render.py`: compositor and H.264/AAC encoder. After the first full build, run `.venv/bin/python render.py publish assemble` to change just the middle act. Other section names are `intro` and `close`. Rebuild both `intro` and `publish` after a database change. If only the score or dashboard changed, rerun that generator and then `render.py assemble`.

The comparison file is separate from this source package. Its top panel is the reference; only the lower panel and soundtrack are from the rebuild.
