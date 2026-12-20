"""Capy /SWARM · full cut. All commands run relative to this directory.
Default: rebuild scenes, assemble picture and mix audio. Optional: compare.
"""
from pathlib import Path
import json,sys,subprocess as sp
root=Path(__file__).resolve().parent
parts=[('opening.mp4',126),('field.mp4',264),('bees/bee.mp4',439),('theft.mp4',84),('question.mp4',53),('captain/orbits.mp4',301),('plates/science.mp4',229),('hello.mp4',43),('plates/hive.mp4',468),('captain/memory.mp4',171),('plates/members.mp4',70),('core/core.mp4',455),('ending.mp4',816)]
assert sum(n for _,n in parts)==3519
ff='ffmpeg -hide_banner -loglevel error -y -filter_complex_threads 3'.split()
tags='-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart'.split()
codec='-fps_mode passthrough -enc_time_base 1:24000 -video_track_timescale 24000 -c:v libx264 -threads 5 -preset fast'.split()
# The original capture has one extra exposure on the 30-second boundary.
clock="settb=1/24000,setpts='if(lt(N,720),N*1001,if(eq(N,720),720000,(N-1)*1001))'"
def run(cmd,cwd=root):sp.run(cmd,cwd=cwd,check=True)
def py(script,*args,folder='.'):
 run([sys.executable,'-I',script,*args],root/folder)
def check(f,n,height=1080):
 v=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',f],cwd=root))['streams'][0]
 assert (int(v['nb_frames']),v['width'],v['height'],v['pix_fmt'])==(n,1920,height,'yuv420p'),(f,v)
 if n==3519:
  assert v['time_base']=='1/24000' and abs(float(v['duration'])-146.73)<.001,v
  pts=sorted(int(t['pts']) for t in json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pts','-of','json',f],cwd=root))['packets'])
  assert pts==[i*1001 if i<720 else 720000 if i==720 else (i-1)*1001 for i in range(3519)],f
 else:assert v['avg_frame_rate']=='24000/1001',f

def picture():
 args=[];filters=[]
 for i,(name,n) in enumerate(parts):
  check(name,n);args+=['-threads','2','-i',name];filters.append(f'[{i}:v]setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[v{i}]')
 filters.append(''.join(f'[v{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=1:a=0,'+clock+'[out]')
 run(ff+args+['-filter_complex',';'.join(filters),'-map','[out]','-an']+codec+['-crf','13']+tags+['picture.mp4'])
 check('picture.mp4',3519)

def sound():
 py('mix.py');run(ff+['-i','picture.mp4','-i','score/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart','Swarm-Full.mp4']);check('Swarm-Full.mp4',3519)

def comparison():
 filters=[]
 for i,label in enumerate(['ORIGINAL','REMAKE']):
  filters.append(f'[{i}:v]settb=1/24000,setpts=N*1001,scale=960:540:flags=lanczos,setsar=1,pad=960:600:0:60:color=0x101010,drawtext=font=DejaVu Sans Mono:fontsize=20:fontcolor=white:text={label}:x=(w-tw)/2:y=21[v{i}]')
 filters.append('[v0][v1]hstack=inputs=2:shortest=1,'+clock+'[ab]')
 run(ff+['-threads','2','-i','reference/post.mp4','-threads','2','-i','Swarm-Full.mp4','-filter_complex',';'.join(filters),'-map','[ab]','-map','1:a:0','-c:a','copy']+codec+['-crf','16']+tags+['Side-by-side.mp4']);check('Side-by-side.mp4',3519,600)
if __name__=='__main__':
 for step in sys.argv[1:] or ['scenes','picture','sound']:
  if step=='scenes':
   py('bookends.py');py('titles.py');py('bee.py','redraw',folder='bees');py('draw.py',folder='core');py('draw.py',folder='captain')
  elif step=='picture':picture()
  elif step=='sound':sound()
  elif step=='compare':comparison()
  else:raise SystemExit('Choose scenes, picture, sound or compare')
