import sys, wave, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=8)
def load(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    x = x.reshape(-1, w.getnchannels()).mean(1); n = int(len(x) * 16000 / w.getframerate())
    return np.interp(np.arange(n) * w.getframerate() / 16000, np.arange(len(x)), x).astype(np.float32)
for p in sys.argv[1:]:
    seg, _ = m.transcribe(load(p), word_timestamps=True, beam_size=5)
    print(p.split('/')[-1], [(w.word.strip(), round(float(w.start), 2), round(float(w.end), 2)) for s in seg for w in s.words], flush=True)
