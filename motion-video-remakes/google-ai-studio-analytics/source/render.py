"""Run in this folder after making database, dashboard and score."""
from ink import *
import sys,subprocess as sp
from pathlib import Path

def section(name):
 if name=='intro':
  import intro as seq
  a,b=0,300
 elif name=='publish':
  import publish as seq
  a,b=300,690
 else:
  import reach as seq
  a,b=934,1107
 db=cv.VideoCapture('database/database.mp4')
 if a==300:db.set(cv.CAP_PROP_POS_FRAMES,114)
 proc=sp.Popen(('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -framerate 30 -i - -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -threads 3 -crf 13 -preset veryfast -colorspace bt709 -color_trc bt709 -color_primaries bt709 -color_range tv '+name+'.mp4').split(),stdin=sp.PIPE)
 for f in range(a,b):
  im=seq.draw(f) if not 199<=f<300 else blank()
  if 186<=f<309:
   ok,t=db.read();assert ok;im=cv.add(im,cv.cvtColor(t,cv.COLOR_BGR2RGB))
  proc.stdin.write(im.tobytes())
 proc.stdin.close();assert not proc.wait();db.release()

def assemble():
 names=['intro.mp4','publish.mp4','dashboard/dashboard.mp4','close.mp4'];ins=sum([['-i',s] for s in names],[])
 sp.run(['ffmpeg','-v','error','-y',*ins,'-i','score/score.wav','-filter_complex',''.join('[%d:v]setsar=1,setpts=PTS-STARTPTS[s%d];'%(i,i) for i in range(4))+'[s0][s1][s2][s3]concat=n=4:v=1:a=0[film]','-map','[film]','-map','4:a:0',*'-c:v libx264 -crf 14 -preset fast -threads 4 -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -color_range tv -c:a aac -b:a 256k -movflags +faststart Studio.mp4'.split()],check=True)
if __name__=='__main__':
 for name in sys.argv[1:] or ['intro','publish','close','assemble']:
  if name=='assemble':assemble()
  else:section(name)
