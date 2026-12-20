"""Render from the project root, using clean silent plates and vector code."""
import numpy as np, cv2 as cv, cairocffi as cairo, subprocess
from PIL import Image,ImageDraw,ImageFont
from math import pi,cos,sin,exp,hypot
from functools import lru_cache
from pathlib import Path
cv.setNumThreads(3)
W,H=1920,1080
B='BebasNeue-Regular.ttf'; M='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'; S='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def ramp(x,a,b):return min(1,max(0,(x-a)/(b-a)))
def ease(x,a,b):
 t=ramp(x,a,b);return t*t*(3-2*t)
def interp(x,*v):return np.interp(x,v[::2],v[1::2])
def rgb(v):c.set_source_rgb(v/255,v/255,v/255)
def canvas(img=None):
 global buf,surf,c
 buf=np.zeros((H,W,4),np.uint8) if img is None else cv.cvtColor(img,cv.COLOR_BGR2BGRA)
 buf[:,:,3]=255;surf=cairo.ImageSurface.create_for_data(buf,cairo.FORMAT_RGB24,W,H);c=cairo.Context(surf);c.set_line_join(1);c.set_line_cap(1)
def finish():surf.flush();return np.ascontiguousarray(buf[:,:,:3])
def line(pts,w=1,v=255):
 c.move_to(*pts[0]);[c.line_to(*p) for p in pts[1:]];rgb(v)
 if w:c.set_line_width(w);c.stroke()
 else:c.fill()
def dot(x,y,r,v=255,w=0):
 c.new_sub_path();c.arc(x,y,r,0,2*pi);rgb(v)
 if w:c.set_line_width(w);c.stroke()
 else:c.fill()
def roundpath(pts,k):
 p=np.array(pts,float);a=p+(np.roll(p,1,axis=0)-p)*k;b=p+(np.roll(p,-1,axis=0)-p)*k;c.move_to(*a[0])
 for q,r,t in zip(a,p,b):c.line_to(*q);c.curve_to(*((q+2*r)/3),*((t+2*r)/3),*t)
 c.close_path()
def hexagon(x,y,r,v,w=1.3,k=.18,fill=None):
 if r<.2:return
 roundpath([(x+r*sin(t*pi/3),y-r*cos(t*pi/3)) for t in range(6)],k)
 if fill is not None:rgb(fill);c.fill_preserve()
 rgb(v);c.set_line_width(w);c.stroke()
@lru_cache(None)
def glyph(s,font):
 f=ImageFont.truetype(font,196);x,y,a,b=f.getbbox(s);im=Image.new('L',(a-x+8,b-y+8));ImageDraw.Draw(im).text((4-x,4-y),s,255,font=f);im=im.crop(im.getbbox());w,h=im.size;data=np.zeros((h,(w+3)//4*4),np.uint8);data[:,:w]=np.asarray(im);return cairo.ImageSurface.create_for_data(data,cairo.FORMAT_A8,w,h,data.shape[1]),w,h
def text(s,x,y,w,h,v=252,font=B):
 a,b,d=glyph(s,font);c.save();c.translate(x,y);c.scale(w/b,h/d);rgb(v);c.mask_surface(a,0,0);c.restore()
def encode(name,frames,crf=14):
 p=subprocess.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1920x1080 -r 24000/1001 -i - -an -c:v libx264 -threads 5 -preset veryfast -crf {crf} -pix_fmt yuv420p {name}'.split(),stdin=subprocess.PIPE)
 for a in frames:p.stdin.write(a.tobytes())
 p.stdin.close();assert p.wait()==0
def plates():
 Path('plates').mkdir(exist_ok=True);v=cv.VideoCapture('reference/second.mp4');v.set(1,734)
 frames=[cv.resize(v.read()[1],(W,H),interpolation=cv.INTER_LANCZOS4) for _ in range(28)];v.release()
 encode('plates/lawn.mp4',(frames[int(i*.8)] for i in range(35)),12)
 v=cv.VideoCapture('reference/post.mp4');v.set(1,1408)
 def garden():
  # Use only the clear shot. Extrapolate sleeve motion before it, not the old dissolve.
  chunk=[v.read()[1] for _ in range(10)];first=chunk[0]
  y,x=np.mgrid[:H,:W].astype('f')
  gray=lambda a:cv.cvtColor(cv.resize(a,(480,270)),cv.COLOR_BGR2GRAY)
  flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(gray(first),gray(chunk[-1]),None)
  flow=cv.resize(cv.GaussianBlur(flow,(0,0),7),(W,H))*4
  for i in range(1397,1408):
   p=(1408-i+int(i%5==4))/9
   yield cv.remap(first,x+flow[:,:,0]*p,y+flow[:,:,1]*p,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
  yield from chunk
  for i in range(1418,1628):yield v.read()[1]
 encode('plates/garden.mp4',garden(),13);v.release()
def comb(n,im):
 fade=interp(n,0,1,23,1,25,.87,27,.59,29,.39,30,.22,32,.072,34,0);canvas(cv.convertScaleAbs(im,alpha=fade) if im is not None else None)
 for j in range(-6,7):
  for i in range(-10,11):
   dx=i*104+52*(j%2);dy=j*90;d=hypot(dx,1.48*dy);f=interp(n-d/54,0,0,2,.25,5,.67,10,.8,17,.9,23,1);sz=f*(1-ease(n,69-d/120,83-d/120))
   if sz<.01:continue
   v=(62+190*(1-ease(n,26,39)))*exp(-(d/665)**2)*min(1,sz*1.8)
   hexagon(960+dx,540+dy,55*sz,v,1.5,.26)
   dark=ease(n,2+d/50,6+d/50)*(1-ease(n,16+d/50,23+d/50))*.29
   if dark>0:
    roundpath([(960+dx+54*sz*sin(t*pi/3),540+dy-54*sz*cos(t*pi/3)) for t in range(6)],.26);c.set_source_rgba(0,0,0,dark);c.fill()
 if n>=28:
  c.save();c.translate(960,540);p=[(-366,-30),(-314,-60),(-314,-120)]+[(x,-153 if (x+260)%104==0 else -123) for x in range(-260,261,52)]+[(314,-120),(314,-60),(366,-30)];roundpath(p+[(x,-y) for x,y in p[::-1]],.25);c.set_source_rgba(0,0,0,ease(n,28,35));c.fill_preserve();rgb(255*ease(n,37,50)*(1-ease(n,62,74)));c.set_line_width(2.9);c.stroke();c.restore()
 if n>=33:
  z=interp(n,33,1,61,1,67,.97,70,.92,73,.81,75,.71,77,.35,79,0)
  if z>0:
   c.save();c.translate(960,540);c.scale(z,z);c.rectangle(-290,-114,580,230);c.clip()
   for i,(x,w) in enumerate([(-251,46),(-186,68),(-111,68),(-12,22),(38,68),(118,68),(189,68)]):
    f=max(0,((43,44,45,0,53,55,59)[i]-n)/17)**3;k=int(f);dy=(f-k)*185
    for off in [0,-1]:
     y=(-71 if i!=3 else 54)+dy+off*185;digit=',' if i==3 else str(((i==0)-k+off)%10)
     if i==3 and off:continue
     v=(126+114*exp(-((x+38-(n-53)*6)/112)**2))*ease(n,32,42)*(1-ease(abs(y+71),65,161) if i!=3 else 1)
     text(digit,x,y,w,146 if i!=3 else 47,v)
   c.restore()
 return finish()
if __name__=='__main__':
 import json
 frames=json.load(open('frames.json'))
 exec(Path('graphics.py').read_text())
 v=cv.VideoCapture('plates/lawn.mp4');a=[v.read()[1] for _ in range(35)];v.release()
 def opening(i):
  n=frames[str(i)];return comb(n,a[n] if n<35 else None) if n<79 else network(n)
 encode('opening.mp4',(opening(i) for i in range(126)))
 v=cv.VideoCapture('plates/return.mp4')
 def ending(i):
  if i>=3403:
   n=min(1735,1628+round((i-3403)*1.25))
   fade=interp(i,3490,1,3492,.976,3496,.816,3502,.529,3508,.239,3512,.098,3516,.016,3518,0)
   return cv.convertScaleAbs(lockup(n),alpha=fade)
  fade=interp(i,2703,.10,2704,.217,2706,.467,2708,.71,2710,.895,2712,1)
  return cv.convertScaleAbs(v.read()[1],alpha=fade)
 encode('ending.mp4',(ending(i) for i in range(2703,3519)),13)
