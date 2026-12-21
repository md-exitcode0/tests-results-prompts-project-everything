# It’s Okay • Motion remake

**Flashing lights:** rapid, high-contrast cuts and strobing colors throughout.

[![An image from the procedural remake](preview.jpg)](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/its-okay/Its-Okay.mp4)

[Watch or download the MP4](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/its-okay/Its-Okay.mp4) · [Source ZIP](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/its-okay/Its-Okay-Source.zip) · [Browse the code](source/)

A shot-by-shot study of [@unholyidea’s *it’s okay // xaev*](https://x.com/unholyidea/status/2134828492785348623). The reference sets the compositions and rhythm. The remake renders 927 frames in Python at 1920 × 1080, 60 fps (15.45 seconds). Reflections, distortion and particles are procedural approximations, not a pixel match. The stereo synth score is new. No source footage, original song, project files from the artist or audio samples are included.

## Render

Use Python 3.12 and FFmpeg with `libx264` and `aac` available on your PATH. From the project folder, create a virtual environment and run:

```sh
python -m venv .venv
source .venv/bin/activate  # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r source/requirements.txt
python source/render.py remake.mp4 --jobs 4
```

Try `--jobs 1` for lower memory use. DejaVu Sans Mono is optional for the small type; the fallback may change its appearance. To inspect a still, edit a short passage with the score synchronized, or export the music on its own:

```sh
python source/render.py still.png --frame 267
python source/render.py print.mp4 --start 633 --stop 682
python source/score.py mix.wav
```

## Change a shot

Frame numbers are zero-based. The command line includes `--start` and excludes `--stop`. Every visual module exposes `render(f)` for an absolute frame and returns an RGB `uint8` array. No preroll or cached footage is needed.

| Inclusive frames | File | Look for |
| --- | --- | --- |
| 0–231 | `source/burst.py` | Collage, chevrons, mirrored teal and the orange tear |
| 232–476 | `source/prism.py` | Blue chrome, wireframes, the knot and yellow flag |
| 477–681 | `source/phase.py` | Green glass, shutter, offset print plates |
| 682–926 | `source/echo.py` | Pink repeats, petrol reflections, broken CRT ring |

`source/render.py` applies the final lens shift and grain, then streams frames to FFmpeg. `source/score.py` builds the 128 BPM stereo track from oscillators and seeded noise. Each video frame spans exactly 800 audio samples at 48 kHz. The MP4 includes a gain trim for encoding headroom.

The implementation is MIT licensed. Credit for the original motion design belongs to @unholyidea and for the reference music to xaev. This independent remake is not their source code or an official release. The license does not cover the linked work.
