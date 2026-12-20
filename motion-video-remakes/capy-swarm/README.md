# Capy `/SWARM` — Motion Video Remake

A frame-accurate code remake of Mark Vassilevskiy's [Capy `/SWARM` launch film](https://x.com/MarkKnd/status/2134325462708932840), built in Python (Cairo, Pillow, OpenCV, NumPy/SciPy, FFmpeg) with procedurally synthesized music/SFX and local Caramel-2 narration.

Only the restored silent live-action camera plates come from the original footage; every graphic, title, tracked overlay, diagram, sound effect, score cue, and voice line is recreated from code.

![Capy Swarm remake preview](./preview.jpg)

## Watch & Download

- **Final film (`1920×1080`, `30 fps`, `1,736` frames / `57.87 s`, `48 kHz` stereo):**
  [View `Swarm.mp4`](./Swarm.mp4) · [Direct download](https://github.com/md-exitcode0/tests-results-prompts-project-everything/raw/main/motion-video-remakes/capy-swarm/Swarm.mp4)
- **Side-by-side comparison (`1920×600`, original vs. remake, remake audio):**
  [View `Side-by-side.mp4`](./Side-by-side.mp4) · [Direct download](https://github.com/md-exitcode0/tests-results-prompts-project-everything/raw/main/motion-video-remakes/capy-swarm/Side-by-side.mp4)
- **Browsable production source:** [`source/`](./source/) (see [`source/START-HERE.txt`](./source/START-HERE.txt))

## What's Included

- [`Swarm.mp4`](./Swarm.mp4) — finished 1080p30 remake
- [`Side-by-side.mp4`](./Side-by-side.mp4) — side-by-side comparison render against the original cut
- [`source/`](./source/) — complete editable production source:
  - **Render pipeline:** `finish.py`, `bookends.py`, `graphics.py`, `titles.py`, `live/bee.py`, `core/draw.py`, `restore.py`, `mix.py`
  - **Animation & tracking data:** `core/poses.json`, `core/timing.json`, `live/bee-tracks.json`
  - **Restored silent plates & occlusion masks:** `plates/` (`field.mp4`, `field-hold.mp4`, `garden.mp4`, `lawn.mp4`, `question.mp4`, `question-hold.mp4`) and `live/bee-clean.mp4`
  - **Score & sound:** `score/bloom.py` (procedural music/SFX generator) and rendered `score/bed.wav`
  - **Narration:** `voice/cues.json`, `voice/edit.json`, `voice/record.py` (Caramel-2 recording script), `voice/audition.py` (Whisper timing/diction check), and all 70 generated 48 kHz mono takes in `voice/takes/` (17 selected in `edit.json`, plus alternates)
  - **Bundled font:** `BebasNeue-Regular.ttf` with `OFL.txt`

Raw original X post / behind-the-scenes videos, original audio, model weights, caches, and dependencies are intentionally excluded.

## Scene Breakdown

| Frames | Files | Description |
| --- | --- | --- |
| `0000–0157` | `bookends.py`, `graphics.py` | Opening sequence, counter, network graph |
| `0158–0487` | `titles.py`, `plates/field*.mp4` | Field titles & name tags with foreground occlusion masks |
| `0488–0699` | `live/bee.py`, `live/bee-tracks.json`, `live/bee-clean.mp4` | Tracked overlays on cleaned bee plate |
| `0700–0828` | `titles.py`, `plates/question*.mp4` | Question sequence with foreground holdout |
| `0829–1396` | `core/draw.py`, `core/poses.json`, `core/timing.json` | Core diagram sequence |
| `1397–1735` | `bookends.py`, `plates/garden.mp4`, `plates/lawn.mp4` | Garden reveal and closing lockup |

## Rebuild From Source

Tested on Linux with Python 3.11. System requirements: **Cairo**, **libsndfile**, **FFmpeg + ffprobe** (with `libx264`, `aac`, `libsoxr`), **DejaVu Sans Mono** (regular and bold), and **Liberation Sans Bold** (font paths are defined in `source/bookends.py` and `source/core/draw.py`).

```bash
cd motion-video-remakes/capy-swarm/source
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -I finish.py
```

This builds `source/Swarm.mp4` from the restored silent plates, code, score, and selected voice takes — no original X videos, model weights, or network calls required.

### Edit & Re-mix Audio

- Swap takes or adjust timing in `source/voice/edit.json` and `source/voice/cues.json` (all 70 original Caramel-2 takes are in `source/voice/takes/`).
- Re-mix and re-mux audio without re-rendering video (after a full build):

```bash
.venv/bin/python -I finish.py sound
```

- Regenerate the procedural music/SFX bed (`score/bed.wav`) before mixing:

```bash
.venv/bin/python -I score/bloom.py
.venv/bin/python -I finish.py sound
```

### Regenerate Side-by-Side Comparison

`finish.py compare` is the only step that reads the original video. Because the raw original X post video is not redistributed here, place your own copy at `source/reference/post.mp4`, then run:

```bash
.venv/bin/python -I finish.py compare
```

This writes `source/Side-by-side.mp4` (`1920×600`, original on the left, remake on the right, using the remake audio).

## Credits & Licensing

- **Original film & camera footage:** [Mark Vassilevskiy](https://x.com/MarkKnd/status/2134325462708932840) — original Capy `/SWARM` launch video and behind-the-scenes footage from which the silent plates were restored. The honeycomb reveal estimates motion for the first 11 frames to avoid inheriting the source dissolve.
- **Brand / subject:** **Capy** (`/SWARM`) — all Capy names, marks, and trademarks belong to their respective owners.
- **Voice synthesis:** **Caramel-2** — open-weights text-to-speech model used locally via `source/voice/record.py` to generate the narration takes.
- **Typography:** **Bebas Neue** (Copyright © 2010 Dharma Type), included under the **SIL Open Font License 1.1** ([`source/OFL.txt`](./source/OFL.txt)). System fonts DejaVu Sans Mono and Liberation Sans Bold remain under their respective licenses.

### License Scope

The repository's [MIT License](../../LICENSE) applies **only to our original code and scripts** in this folder. It does **not** relicense third-party camera footage/plates, third-party fonts (`BebasNeue-Regular.ttf` remains under SIL OFL 1.1), third-party trademarks/brands (Capy), or third-party model outputs/terms (Caramel-2). No publication or redistribution rights for third-party footage are implied.
