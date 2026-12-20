# Capy `/SWARM` (Full Cut) — Motion Video Remake

A frame-accurate code remake of the full-length [Capy `/SWARM` launch film](https://x.com/capydotai/status/2133972355907309693) (expanding on Mark Vassilevskiy's [short motion design](https://x.com/MarkKnd/status/2134325462708932840)), built in Python (Cairo, Pillow, OpenCV, NumPy/SciPy, FFmpeg) with procedurally synthesized music/SFX and local Caramel-2 narration.

Only the restored silent live-action camera plates come from the original footage; every graphic, title, tracked overlay, Captain/orbit diagram, verification sequence, sound effect, score cue, and voice line is recreated from code.

![Capy Swarm full remake preview](./preview.jpg)

## Watch & Download

- **Full remake (`1920×1080`, `24000/1001` reference clock, `3,519` frames / `146.73 s`, `48 kHz` stereo):**
  [View `Swarm-Full.mp4`](./Swarm-Full.mp4) · [Direct download](https://github.com/md-exitcode0/tests-results-prompts-project-everything/raw/main/motion-video-remakes/capy-swarm-full/Swarm-Full.mp4)
- **Stacked X comparison — natural speed (`1200×1364`, `30 fps` CFR, `146.73 s`, Original above Rebuild, rebuild audio only):**
  [View `Swarm-Full-X.mp4`](./Swarm-Full-X.mp4) · [Direct download](https://github.com/md-exitcode0/tests-results-prompts-project-everything/raw/main/motion-video-remakes/capy-swarm-full/Swarm-Full-X.mp4)
- **Stacked X comparison — 139 s X-limit cut (`1200×1364`, `30 fps` CFR, `139.13 s`, pitch-preserving speed-up without omitting scenes, rebuild audio only):**
  [View `Swarm-Full-X-139s.mp4`](./Swarm-Full-X-139s.mp4) · [Direct download](https://github.com/md-exitcode0/tests-results-prompts-project-everything/raw/main/motion-video-remakes/capy-swarm-full/Swarm-Full-X-139s.mp4)
- **Browsable production source:** [`source/`](./source/) (see [`source/START-HERE.txt`](./source/START-HERE.txt))

*(Published MP4s are web-encoded H.264 `yuv420p` with `+faststart` to stay comfortably under GitHub's 100 MiB file limit while preserving exact frame counts, BT.709 color tags, and `Swarm-Full.mp4`'s 3,519-frame PTS clock.)*

## What's Included

- [`Swarm-Full.mp4`](./Swarm-Full.mp4) — finished 1080p full-length remake
- [`Swarm-Full-X.mp4`](./Swarm-Full-X.mp4) — stacked Original-over-Rebuild X comparison at natural speed (`146.73 s`)
- [`Swarm-Full-X-139s.mp4`](./Swarm-Full-X-139s.mp4) — stacked Original-over-Rebuild X comparison sped up with pitch preservation to fit X's 140 s limit (`139.13 s`)
- [`preview.jpg`](./preview.jpg) — 1280×720 preview frame
- [`source/`](./source/) — complete editable production source:
  - **Render pipeline:** `finish.py`, `bookends.py`, `graphics.py`, `titles.py`, `separate.py`, `mix.py`, `bees/bee.py`, `bees/track.py`, `captain/draw.py`, `core/draw.py`
  - **Animation, cue & tracking data:** `frames.json`, `bees/tracks.json`, `captain/clocks.json`, `captain/cues.json`, `core/poses.json`, `core/timing.json`
  - **Restored silent plates & occlusion masks:** `plates/` (`field.mp4`, `field-hold.mp4`, `hello.mp4`, `hello-hold.mp4`, `hive.mp4`, `lawn.mp4`, `members.mp4`, `question.mp4`, `question-hold.mp4`, `return.mp4`, `science.mp4`, `theft.mp4`, `theft-hold.mp4`) and `bees/bee-clean.mp4`
  - **Score & sound:** `score/bloom.py` (procedural music/SFX generator) and rendered `score/bed.wav`
  - **Narration:** `voice/cues.json`, `voice/edit.json` (42 cues), and all 135 generated 48 kHz mono Caramel-2 takes in `voice/takes/`
  - **Bundled fonts & licenses:** `BebasNeue-Regular.ttf` + `OFL.txt`, and `captain/` copies of `BebasNeue-Regular.ttf` (`OFL.txt`) and `DejaVuSansMono*.ttf` (`LICENSE-DejaVu.txt`)

Raw original X post videos, original audio, model weights, caches, and virtual environments are intentionally excluded.

## Scene Breakdown

| Frames | Files | Description |
| --- | --- | --- |
| `0000–0125` | `bookends.py`, `graphics.py`, `frames.json` | Opening garden-to-honeycomb reveal, counter, network graph |
| `0126–0389` | `titles.py`, `plates/field*.mp4` | Field titles & name tags with foreground occlusion masks |
| `0390–0828` | `bees/bee.py`, `bees/tracks.json`, `bees/bee-clean.mp4` | Tracked bee overlays into central hex sequence (intentional short exposure at frame 720) |
| `0829–0965` | `titles.py`, `plates/theft*.mp4`, `plates/question*.mp4` | Rails (`OUTAGES` / `HUMAN LIVES`) and question sequence with holdouts |
| `0966–1266` | `captain/draw.py`, `captain/cues.json`, `captain/clocks.json` | Captain sailor badge, orbiting model marks, branching web |
| `1267–2006` | `plates/science.mp4`, `titles.py` (`plates/hello*.mp4`), `plates/hive.mp4` | Live-action sequences with masked `SAY HELLO` / `CAPTAIN` title (`1496–1538`) |
| `2007–2177` | `captain/draw.py`, `captain/cues.json`, `captain/clocks.json` | Captain memory, session & issue popover vector sequence |
| `2178–2247` | `plates/members.mp4` | Speech plate |
| `2248–2702` | `core/draw.py`, `core/poses.json`, `core/timing.json` | Verification / core vector diagram sequence |
| `2703–3518` | `bookends.py`, `plates/return.mp4`, `plates/lawn.mp4` | Dissolve into sunlit hive, live-action assembly, and angled `/SWARM WITH capy` close |

## Rebuild From Source

Tested on Linux with Python 3.11. System requirements: **Cairo**, **libsndfile**, **FFmpeg + ffprobe** (with `libx264`, `aac`, `libsoxr`, `drawtext`), **DejaVu Sans Mono** (`fonts-dejavu-core`), and **Liberation Sans Bold** (`fonts-liberation`). Allow ~1 GB working space.

```bash
cd motion-video-remakes/capy-swarm-full/source
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -I finish.py
```

This redraws all motion scenes, assembles the reference 3,519-frame clock, mixes narration with the procedural score, and exports `source/Swarm-Full.mp4` — no original X video, external service, or GPU required.

### Edit & Re-mix Audio

- Swap takes or adjust cue timing in `source/voice/edit.json` (all 135 48 kHz mono Caramel-2 takes are in `source/voice/takes/`).
- Re-mix and re-mux audio without re-rendering video (after a full build):

```bash
.venv/bin/python -I finish.py sound
```

- Regenerate the procedural music/SFX bed (`score/bed.wav`) before mixing:

```bash
.venv/bin/python -I score/bloom.py
.venv/bin/python -I finish.py sound
```

### Optional Side-by-Side Comparison

`finish.py compare` is the only step that reads the original video. Because the raw original X post video is not redistributed here, place your own matching 3,519-frame copy at `source/reference/post.mp4`, then run:

```bash
.venv/bin/python -I finish.py compare
```

## Credits & Licensing

- **Original full film & camera footage:** **Capy** ([`@capydotai` launch post](https://x.com/capydotai/status/2133972355907309693)) — full-length `/SWARM` film from which the silent live-action speaker and bee plates were restored.
- **Original short motion design:** **Mark Vassilevskiy** ([`@MarkKnd`](https://x.com/MarkKnd/status/2134325462708932840)).
- **Brand / subject:** **Capy** (`/SWARM`) — all Capy names, marks, badges, and trademarks belong to their respective owners.
- **Voice synthesis:** **Caramel-2** — open-weights text-to-speech model used locally to generate new synthetic narration takes (no original speaker audio or voice cloning used; synthetic performances do not exactly lip-sync).
- **Typography:**
  - **Bebas Neue** (Copyright © 2010 Dharma Type), included under the **SIL Open Font License 1.1** ([`source/OFL.txt`](./source/OFL.txt)).
  - **DejaVu Sans Mono**, included under its upstream license ([`source/captain/LICENSE-DejaVu.txt`](./source/captain/LICENSE-DejaVu.txt)).
  - System font **Liberation Sans Bold** remains under its respective license.

### License Scope

The repository's [MIT License](../../LICENSE) applies **only to our original code and scripts** in this folder. It does **not** relicense third-party camera footage/plates, third-party fonts (`BebasNeue-Regular.ttf` under SIL OFL 1.1; `DejaVuSansMono*.ttf` under the DejaVu license), third-party trademarks/brands (Capy), or third-party model outputs/terms (Caramel-2). No publication or redistribution rights for third-party footage are implied.
