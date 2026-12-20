"""Default: full render from restored photography and new sound."""
from pathlib import Path
import json,sys,subprocess as sp
root=Path(__file__).resolve().parent
parts=[('opening.mp4',158),('live/field.mp4',330),('live/bee.mp4',212),('live/question.mp4',129),('core/core.mp4',568),('ending.mp4',339)]
ff='ffmpeg -hide_banner -loglevel error -xerror -y -filter_complex_threads 2'.split()
tags='-pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709'.split()
def run(cmd,cwd=root):
 print(' '.join(cmd),flush=True);sp.run(cmd,cwd=cwd,check=True)
def py(script,*args,folder='.'):
 run([sys.executable,'-I',script,*args],root/folder)
def check(f,n,width=1920,height=1080):
 v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',f],cwd=root))['streams'][0]
 assert (int(v['nb_frames']),v['avg_frame_rate'],v['width'],v['height'])==(n,'30/1',width,height),f

def picture():
 args=[];filters=[]
 for i,(name,n) in enumerate(parts):
  check(name,n);args+=['-threads','2','-i',name];filters.append(f'[{i}:v]setsar=1,setpts=N/(30*TB),setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v{i}]')
 filters.append(''.join(f'[v{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=0,settb=1/30,setpts=N[out]')
 run(ff+args+['-filter_complex',';'.join(filters),'-map','[out]','-an','-r','30','-c:v','libx264','-threads','5','-preset','fast','-crf','13']+tags+['picture.mp4'])
 check('picture.mp4',1736)

def sound():
 py('mix.py');run(ff+['-i','picture.mp4','-i','score/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','Swarm.mp4']);check('Swarm.mp4',1736)

def comparison():
 # The reference is opened ONLY here for the private split-screen proof.
 filters=[]
 for i,label in enumerate(['ORIGINAL','REMAKE']):
  filters.append(f'[{i}:v]setpts=PTS-STARTPTS,scale=960:540:flags=lanczos,setsar=1,pad=960:600:0:60:color=0x101010,drawtext=font=DejaVu Sans Mono:fontsize=20:fontcolor=white:text={label}:x=(w-tw)/2:y=21[v{i}]')
 filters.append('[v0][v1]hstack=inputs=2:shortest=1[ab]')
 run(ff+['-threads','2','-i','reference/post.mp4','-threads','2','-i','Swarm.mp4','-filter_complex',';'.join(filters),'-map','[ab]','-map','1:a:0','-c:a','copy','-c:v','libx264','-threads','5','-crf','16','-preset','fast']+tags+['-movflags','+faststart','Side-by-side.mp4']);check('Side-by-side.mp4',1736,1920,600)
if __name__=='__main__':
 steps=sys.argv[1:] or ['scenes','picture','sound']
 for step in steps:
  if step=='scenes':
   py('bookends.py');py('titles.py');py('bee.py','redraw',folder='live');py('draw.py',folder='core')
  elif step=='picture':picture()
  elif step=='sound':sound()
  elif step=='compare':comparison()
  else:raise SystemExit('Choose scenes, picture, sound or compare')
