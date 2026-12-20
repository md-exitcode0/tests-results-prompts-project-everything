'''Run ../.venv/bin/python bee.py in live; pass redraw to use only bee-clean.mp4 and bee-tracks.json.'''
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import cv2 as cv,numpy as np,json,cairocffi as c,subprocess as sp,sys
from math import pi,sin,cos
cv.setNumThreads(1)
T=json.load(open('bee-tracks.json'))
# From, to, onset, completion. Line anchors drift slightly off the rings.
E=[(8,7,581,585),(9,7,583,589),(9,8,583,589),(6,7,587,592),(8,4,587,593),(3,2,588,593),(4,1,588,595),(5,8,589,595),(10,11,589,596),(10,0,589,597),(6,11,591,597),(4,0,590,598),(3,6,593,600),(4,5,593,599),(7,3,596,602),(11,9,597,603),(1,8,597,603),(1,2,598,604),(5,10,598,604)]
D=[(10,11,585),(3,6,587),(4,0,589),(1,8,591),(6,11,591),(3,2,597)]
O=[(0,-8),(-3,0),(0,-2),(2,0),(3,-3),(0,-6),(-1,-1),(-5,2),(-4,-3),(3,6),(14,3),(2,11)]
def pose(f):return {int(k[1:]):(v[str(f)]['x']+.5,v[str(f)]['y']+.5,v[str(f)]['r']) for k,v in T.items() if str(f) in v}
def clean(a,f):
 if not 553<=f<615:return a
 # Narrow positive blue-channel ridges distinguish neutral ink from amber speculars.
 roi=a[:,630:1760];b=roi[:,:,0].copy();hp=cv.subtract(b,cv.morphologyEx(b,cv.MORPH_OPEN,np.ones((13,13),'uint8')))
 m=cv.dilate((hp>16).astype('uint8'),np.ones((5,5),'uint8'))
 for x,y,r in pose(f).values():
  pts=np.int32([(x-630+.8660254*r*cos(i*pi/3-pi/2)/.8660254,y+r*sin(i*pi/3-pi/2)) for i in range(6)])
  cv.polylines(m,[pts],True,1,8)
  cv.circle(m,(round(x-630),round(y)),r+5,1,-1)
 roi[:]=cv.inpaint(roi,m,4,cv.INPAINT_NS);return a
def draw(a,f):
 if not 553<=f<615:return a
 if f%5==1:f-=1
 p=pose(f);q={i:np.array([x,y])+O[i] for i,(x,y,r) in p.items()}
 m=np.zeros((1080,1920),'uint8');s=c.ImageSurface.create_for_data(m,c.FORMAT_A8,1920,1080);g=c.Context(s)
 g.set_source_rgba(1,1,1,.59);g.set_line_width(1.28)
 for i,j,start,end in E:
  if f<=start:continue
  t=1-(1-min(1,(f-start)/(end-start)))**2;g.move_to(*q[i]);g.line_to(*(q[i]+t*(q[j]-q[i])));g.stroke()
 g.set_source_rgba(1,1,1,1);g.set_line_width(1.85)
 for x,y,r in p.values():
  k=min(31.7,r);rounding=6*k/32;d=k-rounding/.8660254
  for i in range(6):
   t=i*pi/3-pi/2;g.arc(x+d*cos(t),y+d*sin(t),rounding,t-pi/6,t+pi/6)
  g.close_path();g.save();g.set_operator(c.OPERATOR_CLEAR);g.fill_preserve();g.restore();g.stroke()
  pts=np.int32([(x+k*cos(i*pi/3-pi/2),y+k*sin(i*pi/3-pi/2)) for i in range(6)])
  patch=a[round(y)-38:round(y)+38,round(x)-38:round(x)+38];cov=np.zeros((76,76),'uint8');cv.fillConvexPoly(cov,pts-np.int32([round(x)-38,round(y)-38]),1);patch[cov>0]=patch[cov>0]*.6
 for i,j,start in D:
  t=(f-start-(f//5-start//5))/24
  if 0<t<1:g.arc(*(q[i]+t*(q[j]-q[i])),4.5,0,2*pi);g.fill()
 s.flush();alpha=cv.GaussianBlur(m[:,630:1760],(5,5),.55)[:,:,None].astype('float32')/255
 roi=a[:,630:1760];roi[:]=np.rint(roi+(255-roi)*alpha);return a
def video(path):return cv.VideoCapture(path,cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
def encode(src,out,fn,crf):
 v=video(src)
 if fn==clean:v.set(1,488)
 proc=sp.Popen(('ffmpeg -loglevel error -y -threads 1 -filter_threads 1 -f rawvideo -pix_fmt bgr24 -s 1920x1080 -r 30 -i - -an -c:v libx264 -threads 3 -preset fast -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -crf '+str(crf)+' '+out).split(),stdin=sp.PIPE)
 for f in range(488,700):
  ok,a=v.read();assert ok;proc.stdin.write(fn(a,f))
 proc.stdin.close();assert proc.wait()==0;v.release()
def sheet():
 rows=[]
 for path in ['../reference/post.mp4','bee-clean.mp4','bee.mp4']:
  v=video(path);col=[]
  if not rows:v.set(1,488)
  for f in range(488,700):
   ok,a=v.read();assert ok
   if f in [525,560,580,588,596,608,614,620,699]:
    if 552<f<615:a=a[0:1000,640:1740];a=cv.copyMakeBorder(a,0,0,339,339,cv.BORDER_CONSTANT)
    im=cv.resize(a,(512,288),interpolation=cv.INTER_AREA);cv.putText(im,str(f),(8,24),0,.6,(255,255,255));col.append(im)
   if f==608 and len(rows)==1:cv.imwrite('_inspect/clean608.jpg',a[:,340:-340])
  if rows:assert not v.read()[0]
  rows.append(np.vstack(col));v.release()
 cv.imwrite('bee-sheet.jpg',np.hstack(rows),[cv.IMWRITE_JPEG_QUALITY,96])
if __name__=='__main__':
 if len(sys.argv)==1:encode('../reference/post.mp4','bee-clean.mp4',clean,15)
 encode('bee-clean.mp4','bee.mp4',draw,14)
 if len(sys.argv)==1:sheet()
