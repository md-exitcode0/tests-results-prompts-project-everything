"""Voiceover takes with the local Phonon TTS (stock catalog voices, Apache-2.0)."""
import sys, numpy as np, ptts
from scipy.io import wavfile
out, voice = sys.argv[1], sys.argv[2]
ptts.set_num_threads(4)
LINES = ["Got an idea?", "Just describe it.", "Watch it come to life.", "Appy Pie.", "From idea, to app."]
tts = ptts.TTS(lang="en")
for i, text in enumerate(LINES):
    for s in range(4):
        a = tts.synth(text, voice=voice, seed=100 + s, temperature=0.45)
        n = np.where(np.abs(a) > 0.02 * np.abs(a).max())[0]
        a = a[max(0, n[0] - 240): n[-1] + 700]
        wavfile.write(f"{out}/{voice}_{i}_{s}.wav", tts.sample_rate, (a / np.abs(a).max() * 30000).astype(np.int16))
        print(voice, i, s, round(len(a) / tts.sample_rate, 2), flush=True)
