"""Energy | Local stereo mix and final delivery. Reference used only for upper panel."""
import numpy as np, soundfile as sf, subprocess as sp,sys,json
from pathlib import Path
from scipy.ndimage import maximum_filter1d,uniform_filter1d
R=48000
ff=['ffmpeg','-hide_banner','-loglevel','error','-y']
def mix():
 music,r=sf.read('score/score.wav');assert r==R and music.shape==(2400800,2)
 voice=np.zeros(len(music));clock=np.arange(len(voice))/r
 for take,when,lead,speed,dip in [('0-1',29.705,.309,1.155,.85),('1-1',36.99,.357,1.088,.66),('2-0',39.60,.01,1.01,.84)]:
  wav=sp.check_output(ff+['-i','vo/'+take+'.wav','-af',f'highpass=f=85,atempo={speed},equalizer=f=3000:t=q:w=0.9:g=1.4','-ac','1','-f','f32le','-']);a=np.frombuffer(wav,'<f4').astype(float);a*=.154/np.std(a);a[:120]*=np.linspace(0,1,120);a[-800:]*=np.linspace(1,0,800)
  j=round(R*(when-lead/speed));voice[j:j+len(a)]=a;music*=np.interp(clock,[when-.2,when-.04,when+len(a)/R-lead/speed-.15,when+len(a)/R-lead/speed+.06],[1,dip,dip,1])[:,None]
 out=music+voice[:,None];peak=maximum_filter1d(abs(out).max(1),2600);gain=uniform_filter1d(np.minimum(1,.80/np.maximum(.01,peak)),1400);out*=gain[:,None];print('peak',abs(out).max(),flush=True);sf.write('Mix.wav',out,R,'PCM_24')
parts=['intro4k.mp4','motion4k.mp4','devices/devices4k.mp4','search/search4k.mp4','marks4k.mp4']
def master():
 for p,n in zip(parts,[577,418,673,857,476]):
  spec=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',p]))['streams'][0];assert [spec[k] for k in ['nb_frames','time_base','width','height','pix_fmt','color_space']]==[str(n),'1/15360',3840,2160,'yuv420p','bt709'],p
 Path('segments.txt').write_text(''.join('file '+p+'\n' for p in parts));sp.run(ff+['-f','concat','-i','segments.txt','-i','Mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','Energy.build.mp4'],check=True);Path('Energy.build.mp4').replace('Energy.mp4')
def stack():
 # Scale as 4:4:4 so the odd 675th row and its adjacent white separator remain exact.
 filters=[]
 for i,label in enumerate(('Original','Rebuild')):
  filters.append(f'[{i}:v]settb=1/60,setpts=N,scale=1200:675:flags=lanczos:out_color_matrix=bt709,format=yuv444p,setsar=1,drawtext=fontfile=type/GS700.ttf:text={label}:x=21:y=19:fontsize=33:fontcolor=white:box=1:boxcolor=black@0.64:boxborderw=9[p{i}]')
 filters.append('[p0]pad=1200:689:0:0:color=white[a];[a][p1]vstack=2,format=yuv420p[v]');sp.run(ff+['-filter_complex_threads','5','-threads','4','-i','reference/energy.mp4','-threads','6','-i','Energy.mp4','-filter_complex',';'.join(filters),'-map','[v]','-map','1:a','-c:a','copy','-c:v','libx264','-threads','6','-crf','13','-preset','veryfast','-g','60','-r','60','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart','Energy-X.build.mp4'],check=True);Path('Energy-X.build.mp4').replace('Energy-X.mp4')
if __name__=='__main__':
 for task in sys.argv[1:] or ['mix','master','stack']:{'mix':mix,'master':master,'stack':stack}[task]()
