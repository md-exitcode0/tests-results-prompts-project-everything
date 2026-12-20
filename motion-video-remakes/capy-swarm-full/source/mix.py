"""Assemble 48 kHz narration from selected performances, then mix and limit.
Run from project root. No inputs from reference/. Edit voice/edit.json for retakes.
"""
import json, subprocess as sp,sys
from pathlib import Path
import numpy as np,soundfile as sf
from scipy import signal,ndimage
R=48000
N=7043040 if '--short' not in sys.argv else 1736*1600
cue=json.loads(Path('voice/cues.json').read_text())
edits=json.loads(Path('voice/edit.json').read_text())
voice=np.zeros(N);room=np.zeros((N,2))

def db(x):return 10**(x/20)
def filt(x,filters):
 cmd=['ffmpeg','-v','error','-f','f32le','-ar',str(R),'-ac','1','-i','-','-af',filters,'-f','f32le','-']
 return np.frombuffer(sp.run(cmd,input=x.astype('<f4').tobytes(),stdout=sp.PIPE,check=True).stdout,'<f4').astype(float)
def fit(x,duration,pitch):
 n=round(duration*R)
 # Leave 36 ms of protection for consonants, and let a short read finish early.
 # When close to native timing, use only a clean sinc resample, no WSOLA.
 rate=len(x)/(n-.036*R);pitch=np.clip(rate,pitch*.978,pitch*1.027)
 tempo=max(1.,rate/pitch);chain=f'asetrate={round(R*pitch)},aresample={R}:resampler=soxr'
 if tempo>1.001:chain+=f',atempo={tempo:.6f}'
 y=filt(np.pad(x,(0,7200)),chain)[:n]
 y=np.pad(y,(0,n-len(y)));y[:120]*=np.linspace(0,1,120);y[-384:]*=np.linspace(1,0,384)
 return y

def produce(i,edit):
 a,b,role,text=cue[i];pitch=edit.get('pitch',1.081 if role=='N' else .985)
 take=edit['take'];x,r=sf.read(f'voice/takes/{i:02}_{take}.wav');assert r==R
 x=x-x.mean();idx=np.where(abs(x)>.015*abs(x).max())[0]
 lo=max(0,idx[0]/R-.023);hi=min(len(x)/R,idx[-1]/R+.039)
 cuts=edit.get('split',[[lo,hi,a,b]])
 dest=round(cuts[0][2]*R);y=np.zeros(round(cuts[-1][3]*R)-dest)
 for l,h,s,t in cuts:
  j=round(s*R)-dest;z=fit(x[round(l*R):round(h*R)],t-s,pitch);y[j:j+len(z)]+=z[:len(y)-j]
 # Level from speech-band energy; no noise gate on final consonants.
 y=filt(y,'highpass=f=78,equalizer=f=310:t=q:w=1.2:g=-1.4,equalizer=f=3400:t=q:w=.82:g=1.25')
 env=np.sqrt(np.maximum(ndimage.uniform_filter1d(y*y,round(.078*R)),1e-10))
 # Smoothly support quiet syllables (up to 4 dB) without gating tails.
 y*=np.clip((.092/np.maximum(env,.001))**.54,.36,1.58)
 w=signal.sosfilt(signal.butter(2,130,'highpass',fs=R,output='sos'),y)
 y*=db(-19.3+edit.get('gain',0))/np.sqrt(np.mean(w**2))
 voice[dest:dest+len(y)]+=y
 for ch,delay,vol in [(0,.021,.043),(1,.029,.037),(0,.048,.018),(1,.061,.015)]:
  j=dest+round(delay*R);room[j:j+len(y),ch]+=vol*y
 print(f'{i:02}',take,role,round(dest/R,3),round((dest+len(y))/R,3),round(np.max(np.abs(y)),3))

for i in range(len(cue)):
 if str(i) not in edits and '--preview' in sys.argv:continue
 produce(i,edits[str(i)])
bed,r=sf.read('score/bed.wav');assert r==R and bed.shape==(N,2)
speech=voice[:,None]+room
# Leave short score accents in spaces. Bring the full bed up for the end card.
active=ndimage.maximum_filter1d(np.minimum(1,np.abs(voice)*15),size=6000)
activity=ndimage.uniform_filter1d(ndimage.uniform_filter1d(active,6200),7100)
mix=bed*db(1.4-6.4*activity[:,None])+speech
# Stereo-linked 8 ms lookahead. Keep the rendered AAC below full scale.
mix*=db(1.4);peak=ndimage.maximum_filter1d(np.max(abs(mix),axis=1),size=1600)
reduce=np.minimum(1,db(-1.8)/np.maximum(peak,1e-5));reduce=ndimage.uniform_filter1d(reduce,700);mix*=reduce[:,None]
folder=Path('review') if '--preview' in sys.argv else Path('score');folder.mkdir(exist_ok=True)
sf.write(folder/'dialogue.wav',speech,R,subtype='FLOAT');sf.write(folder/'mix.wav',mix,R,subtype='PCM_24')
print('peak',20*np.log10(abs(mix).max()),'samples',len(mix))
