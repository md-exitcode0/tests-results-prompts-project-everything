"""Caramel-2 local recording session. Use the authors' PyTorch inference code from their HF Space."""
import sys,json,time,os,torch,numpy as np,soundfile as sf
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'torchsrc'))
import model,speech
# Return takes separately so timing and diction can be checked against the animation.
torch.set_num_threads(6);torch.set_num_interop_threads(1)
model.TAKES=3
cues=json.loads((root/'cues.json').read_text())
engine=model.Caramel(sys.argv[1],device='cpu',steps=int(os.getenv('STEPS',12)))
seed=int(os.getenv('SEED',272));out=root/'takes';out.mkdir(exist_ok=True)
speech.TONES.update(J='young and bright, speaking quickly and naturally with clear diction, excited',N='confident and direct, fast conversational delivery with a smile')
for i in map(int,sys.argv[2:] or range(len(cues))):
 a,b,role,line=cues[i];prefix=f'{i:02}_{seed}'
 if seed==932:
  line={16:'Take control of your captain, and unleesh your swarm today with Kappy.',4:"And today we're gonna introduce you to Kappy Swarms!"}.get(i,line)
 if seed==811:
  line={16:'Take control of your captain, and un-leash your swarm today with Cappy!',4:"And today we're gonna introduce you to Cap-py Swarms."}.get(i,line)
 if (out/f'{prefix}_0.wav').exists():continue
 def save(candidates,ref,text,reader):
  for j,(_,wave,_) in enumerate(candidates):
   wave=wave/max(.02,abs(wave).max())*.82;sf.write(out/f'{prefix}_{j}.wav',wave,48000,subtype='PCM_24')
  print(i,'want',round(b-a,2),'got',[round(len(w)/48000,2) for _,w,_ in candidates],round(time.time()-t,1),'sec',flush=True)
  return 0,None
 model.score_candidates=save
 model.shorten_silences=lambda a,w:a
 t=time.time()
 try:engine.synthesize(line,'Male',os.getenv('TONE',role),seed+i*5,use_graph=False)
 except ValueError as e:print(i,e,flush=True)
