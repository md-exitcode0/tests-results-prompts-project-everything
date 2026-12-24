# From Idea to App • Motion remake

[![The 3D phone from the code remake](preview.jpg)](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/idea-to-app/Idea-To-App.mp4)

[Watch or download the MP4](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/idea-to-app/Idea-To-App.mp4) · [Source ZIP](https://raw.githubusercontent.com/md-exitcode0/tests-results-prompts-project-everything/main/motion-video-remakes/idea-to-app/Idea-To-App-Source.zip) · [Browse the code](source/)

A shot-by-shot recreation in JavaScript and Python of [@bursikmotion's motion clip](https://x.com/bursikmotion/status/2135797585223016568): 470 frames at 1920 × 1080, 60 fps (7.84 seconds), with sound. Timing, positions, colours and sound levels were measured from the reference, then everything was drawn or synthesized in code. No footage, images or audio from the original are included.

It is a close match, not a pixel match. The typefaces are substitutes, the voice is a stock text-to-speech voice, and the phone's gold, reflections and spin are approximations.

## Prompt

Made with Claude Opus 5.6 in Claude Code:

> clone this in code 1 to 1 don't take any assets from video recreate it fully
>
> with the sounds too

## Play it

From this folder:

```sh
cd source
python3 -m http.server 8000
```

Open http://localhost:8000. Click or press Space to play, and drag the bar to scrub.

## Render the MP4

Needs Node.js 22 or newer, FFmpeg with `libx264`, and Google Chrome available as `google-chrome`. There are no npm packages to install. The script was tested on Linux. From `source/`:

```sh
node tools/export.mjs remake.mp4
```

Optional arguments are the number of parallel browsers (default 4) and the motion-blur samples per frame (default 8): `node tools/export.mjs remake.mp4 2 8`.

## Rebuild the sound

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/soundtrack.py
```

This writes `audio/soundtrack.wav`. The kicks, key clicks, mouse click, whooshes, pad and rumble are synthesized. The five voice lines are included as `audio/vo_*.wav`, already generated with [ptts](https://github.com/gradium-ai/xn-ptts); `tools/voice.py` is the script that made the takes.

## Change a shot

`film.render(t)` draws any instant without needing the frames before it.

| Seconds | In `source/film.js` | Look for |
| --- | --- | --- |
| 0.00–0.83 | act 1 | "Got an idea ?" |
| 0.83–2.05 | act 2 | Search bar and typing |
| 2.05–2.93 | act 3 | Send button, hand and click |
| 2.93–4.65 | act 4 | 3D phone, snow and spin |
| 4.65–5.32 | act 5 | "Your app is ready!" |
| 5.32–7.84 | act 6 | Logo, "From idea", "to app" |

`source/phone.js` builds the 3D phone and its screens. To check stills, `node tools/sheet.mjs sheet.jpg 3 "0.3,1.5,3.7"` makes a contact sheet.

## Credits

The implementation is MIT licensed. Credit for the original motion design belongs to [@bursikmotion](https://x.com/bursikmotion). The Appy Pie name and logo belong to their owner. This is an independent study, not the original source code or an official release, and the license does not cover the linked work or the brand.

Third-party files keep their own licenses: [Three.js](https://threejs.org) (MIT, `source/vendor/three.LICENSE`) and [Inter](https://rsms.me/inter/) (OFL, `source/fonts/Inter-OFL.txt`).
