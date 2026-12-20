Prism • Google AI Studio / Analytics

Use score.wav as the complete soundtrack at unity gain. Start at video frame 0. No extra offset, looping, VO or source sound. 1107 frames × 1600 stereo PCM frames per video frame = 1,771,200 frames, 48 kHz 24-bit stereo, 36.900 s.

From the project root:
  OPENBLAS_NUM_THREADS=1 .venv/bin/python -B score/prism.py
  ffmpeg -i score/score.wav -af ebur128=peak=true -f null -

On another machine use Python 3.11 with numpy 2.2.6, scipy 1.15.3, soundfile 0.13.1 and FFmpeg (tested with 8.0.1) on PATH. No model, sample library, image, reference, prior output or network needed. The synthesizer writes its output next to the script via a temporary WAV. The seed is fixed. FFmpeg's loudnorm filter is used as a meter only. The render makes all audio, including reverberation, from oscillators and noise.

Edit map in prism.py (seconds from frame zero): opening() glass mark and first plucked figure, lift() string build and second theme, groove() low drum and hats, gestures() pointer and screen contacts, detail() tactile doubles and URL, reflections() synthetic room, mix() bus rides and linked peak control. Main entries: 1.02–1.51 upgrade; 2.53–2.83 wash; 5.738 View data; 6.25 database entrance; 8.85 scroll ticks; 10.39 Ship; 13.61 Publish; 14.44 From 2; 15.286 number wheel; 16.31 arrival; 17.91 share; 19.696 drum pickup; 20.875 metric counters; 22.99–24.43 map dots; 24.96 pullback; 26.89 source bars; 28.27 device glint; 31.07 swipe; 33.877 pitch collapse; 34.46 URL tap and delay tail.

To check mono compatibility, listen to the arithmetic average of the two channels: ffplay -nodisp -autoexit -af "pan=mono|c0=0.5*c0+0.5*c1" score/score.wav
