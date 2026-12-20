'''Run track.py then bee.py; bee.py redraw needs only tracks.json, font and bee-clean.mp4.'''
import cv2 as cv,numpy as np,cairocffi as c,subprocess as sp,sys,json
from PIL import Image,ImageDraw,ImageFont
from math import cos,sin,pi
cv.setNumThreads(1);T=json.load(open('tracks.json'))
def pose(f):return {int(i):v for i,v in T[str(f)]['p'].items() if not (542<=f<569 and i=='4')}
def size(f):return np.interp(f,[569,570,571,572,573,575,578,581,586,593,610,624],[78,104,117,125,131,139,147,153,158,162,167,171])
def labels(p,f):
 for i in (0,4):
  if i not in p:continue
  x,y,r=p[i];w=156 if not i else 181
  yield x-w//2-2,y-(158 if not i else 162),w if not i or f<535 else [176,170,163,151,133,94,0][f-535],('worker' if i else 'guard')
def clean(a,f):
 if not 442<=f<625:return a
 p=pose(f);b=a[:,:,0].copy();hp=cv.subtract(b,cv.morphologyEx(b,cv.MORPH_OPEN,np.ones((15,15),'uint8')));m=np.zeros_like(b)
 if f<497:m[:,630:1770]=hp[:,630:1770]>15
 elif f<569:
  m[125:900,440:1550]=hp[125:900,440:1550]>25
  for x,y,w,s in labels(p,f):
   if w:cv.rectangle(m,(x-10,y-9),(x+w+10,y+79),1,-1)
 else:
  for x,y,r in p.values():cv.line(m,(x,y),(960,540),1,100)
  m*=hp>27
  m[320:760,740:1180]|=hp[320:760,740:1180]>18
  m[475:610,812:1108]|=b[475:610,812:1108]>55
  m|=b>194
 for x,y,r in p.values():
  pts=np.int32([(x+r*cos(i*pi/3-pi/2),y+r*sin(i*pi/3-pi/2)) for i in range(6)])
  cv.circle(m,(x,y),r+4,1,-1)
 m=cv.dilate(m,np.ones((5,5),'uint8'));out=cv.inpaint(a,m,3,cv.INPAINT_NS)
 if 497<=f<569:
  for x,y,w,s in labels(p,f):
   if not w:continue
   # Interpolate along the grain of the hive between clean margins
   Y,X=np.mgrid[y-19:y+91,x-19:x+w+19];t=(X-x+19)/(w+38);z=Y+.14*(X-x+19)
   A=out[z.astype(int),x-20];B=out[(z-.14*(w+38)).astype(int),x+w+20];q=np.minimum(1,np.minimum(Y-y+19,y+90-Y)/8)[:,:,None];t=t[:,:,None];out[Y,X]=q*(A*(1-t)+B*t)+(1-q)*out[Y,X]
 return out
def glyph(s,w,h):
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf' if s.islower() else '../BebasNeue-Regular.ttf',140);im=Image.new('L',(1300,250));ImageDraw.Draw(im).text((5,0),s,255,font=font);return cv.resize(np.array(im.crop(im.getbbox())),(w,h),interpolation=3)
def draw(a,f):
 if not 442<=f<625:return a
 p=pose(f);m=np.zeros((1080,1920),'uint8');surface=c.ImageSurface.create_for_data(m,c.FORMAT_A8,1920,1080);g=c.Context(surface)
 def line(u,v,t=1,dot=-1):
  if t<=0:return
  u,v=np.array(u),np.array(v);g.set_source_rgba(1,1,1,.62);g.set_line_width(1.32);g.move_to(*u);g.line_to(*(u+(v-u)*min(1,t)));g.stroke()
  if 0<dot<1:g.set_source_rgb(1,1,1);g.arc(*(u+(v-u)*dot),4.7,0,2*pi);g.fill()
 def ring(x,y,r,width=1.95,dashed=False):
  k=r*.18;d=r-k/.866
  for i in range(6):
   t=i*pi/3-pi/2;g.arc(x+.5+d*cos(t),y+.5+d*sin(t),k,t-pi/6,t+pi/6)
  g.close_path();g.save();g.set_operator(c.OPERATOR_CLEAR);g.fill_preserve();g.restore();g.set_source_rgb(1,1,1);g.set_line_width(width);g.set_dash([7,6] if dashed else []);g.stroke();g.set_dash([])
 q={i:np.array(z[:2]) for i,z in p.items()}
 if f<497:
  for i,j,start in [(8,7,465),(9,7,467),(9,8,467),(6,7,470),(8,4,470),(3,2,471),(4,1,471),(5,8,472),(10,11,472),(10,0,472),(6,11,473),(4,0,473),(3,6,475),(4,5,475),(7,3,477),(11,9,478),(1,8,478),(1,2,479),(5,10,479)]:
   if i in q and j in q:line(q[i],q[j],(f-start)/4,(f-start-1)/24 if (i,j) in [(10,11),(3,6),(4,0),(1,8),(6,11),(3,2)] else -1)
 elif f<569:
  for i,j in [(0,1),(1,2),(2,3)]:line(q[i],q[j])
  u=q[3]-[51,9];line(u-[3,-17],u+[3,-17]);
  if 4 in q and f<535:
   u=q[1]-[0,65];v=q[4]+[0,65];line(q[1],u);line(u,v,1,((f-497)%19)/19);line(v,q[4])
  for x,y,w,s in labels(p,f):
   X=x+(90 if s=='worker' else 78);line((X,y+70),(X,y+105))
   if w:
    g.set_source_rgb(1,1,1);g.rectangle(x,y,w,71);g.fill();surface.flush();ink=glyph(s,147 if s=='worker' else 122,31 if s=='worker' else 34)[:,:w-17];a[y+21:y+21+len(ink),x+17:x+17+ink.shape[1]]=0;m[y+21:y+21+len(ink),x+17:x+17+ink.shape[1]]=255-ink;surface.mark_dirty()
 else:
  k=size(f)
  for i,u in q.items():line(u,(960,540),1,((f-569+i*7)%31)/31)
  ring(959.5,539.5,k/.866,3.7);surface.flush()
  start,s,w=max(item for item in [(569,'AND',108),(577,'THEY',148),(582,'ALL',110),(587,'WORK',181),(597,'TO',76),(602,'PROTECT',273),(607,'IT',53)] if item[0]<=f)
  h=round(k*.445);w=round(w*k/165);ink=glyph(s,w,h);y=540-h//2+(0 if start==569 else round(h*.41*np.exp(-(f-start)*.55)));ink=ink[:540+h//2+2-y];m[y:y+len(ink),958-w//2:958-w//2+w]=ink;surface.mark_dirty()
 for i,(x,y,r) in p.items():ring(x,y,r,2.1,497<=f<569 and i==3)
 surface.flush();alpha=cv.GaussianBlur(m,(5,5),.58)[:,:,None].astype('float32')/255;return np.rint(a+(255-a)*alpha).astype('uint8')
def video(path):return cv.VideoCapture(path,cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
def run(src,out,fn,crf):
 v=video(src)
 if fn==clean:
  for _ in range(390):assert v.grab()
 proc=sp.Popen(f'ffmpeg -loglevel error -y -filter_threads 1 -f rawvideo -pix_fmt bgr24 -s 1920x1080 -r 24000/1001 -i - -an -c:v libx264 -threads 3 -preset fast -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -crf {crf} {out}'.split(),stdin=sp.PIPE)
 for f in range(390,829):proc.stdin.write(fn(v.read()[1],f))
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':
 if len(sys.argv)==1:run('../reference/post.mp4','bee-clean.mp4',clean,15)
 run('bee-clean.mp4','bee.mp4',draw,14)
