"""Transcribe fresh takes for timing and diction; ignore clips already tagged."""
import json,sys,numpy as np,soundfile as sf
from pathlib import Path
from faster_whisper import WhisperModel
p=Path(__file__).resolve().parent
cache=p/'notes.json';meta=json.loads(cache.read_text()) if cache.exists() else {}
model=WhisperModel(str(p/'align'),device='cpu',compute_type='int8',cpu_threads=3)
cues=json.loads((p/'cues.json').read_text())
for f in sorted((p/'takes').glob('*.wav')):
 if f.stem in meta:continue
 x,r=sf.read(f);v=np.abs(x[:len(x)//(r//100)*(r//100)]).reshape(-1,r//100).max(1);idx=np.where(v>.022*v.max())[0];a=idx[0]*.01;b=idx[-1]*.01+.01
 seg,_=model.transcribe(str(f),language='en',word_timestamps=True,beam_size=3,temperature=0)
 words=[[w.word.strip(),w.start,w.end] for s in seg for w in s.words]
 i=int(f.stem[:2]);start,end,*_=cues[i]
 print(f.stem,round(a,2),round(b-a,2),'x',round((b-a)/(end-start),2),' '.join(w[0] for w in words),flush=True)
 meta[f.stem]=[a,b,words];cache.write_text(json.dumps(meta,indent=1))
