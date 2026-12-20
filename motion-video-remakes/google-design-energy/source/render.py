from light import *
import subprocess as sp,sys
parts={'intro':(0,577),'motion':(577,995),'marks':(2525,3001)}
def render(part):
 a,b=parts[part]
 if part=='motion':from kinetic import draw
 else:draw=marks if part=='marks' else intro
 with sp.Popen(('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 3840x2160 -framerate 60 -i - -filter_threads 2 -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -threads 3 -g 60 -crf 13 -preset veryfast -colorspace bt709 -color_trc bt709 -color_primaries bt709 -color_range tv '+part+'4k.mp4').split(),stdin=sp.PIPE) as p:
  for f in range(a,b):
   im=draw(f);assert im.shape==(2160,3840,3) and im.dtype==np.uint8,f
   p.stdin.write(memoryview(np.ascontiguousarray(im)))
  p.stdin.close();assert p.wait()==0
 print(part,b-a,flush=True)
if __name__=='__main__':
 for name in sys.argv[1:] or list(parts):render(name)
