"""Seekable compositing tools. Coordinates on a 1920 × 1080 grid at 2 physical pixels per unit, RGB."""
import math
from functools import lru_cache
import numpy as np
import cv2 as cv
from PIL import Image,ImageDraw,ImageFont
import cairocffi as cairo
from scipy.interpolate import PchipInterpolator
cv.setNumThreads(1)
W,H=3840,2160
# Rasterize paths directly through Cairo, retaining fractional transforms on moving edges.
from pathlib import Path
from cffi import FFI
ffi=FFI()
ffi.cdef('\ntypedef struct { double x,y,width,height; } RsvgRectangle;\nvoid *rsvg_handle_new_from_data(const unsigned char *,size_t,void **);\nint rsvg_handle_render_document(void *,void *,const RsvgRectangle *,void **);\nvoid g_object_unref(void *);\n')
rsvg=ffi.dlopen('librsvg-2.so.2');go=ffi.dlopen('libgobject-2.0.so.0')
@lru_cache(180)
def svg(name):
 data=Path('vectors',name+'.svg').read_bytes();p=rsvg.rsvg_handle_new_from_data(data,len(data),ffi.NULL)
 if p==ffi.NULL:raise ValueError(name)
 return ffi.gc(p,go.g_object_unref)
def paint_svg(name,w,h,x,y,sx,sy):
 sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(sf);ctx.translate(x,y);ctx.scale(sx/1024,sy/1024)
 cr=ffi.cast('void *',int(cairo.ffi.cast('uintptr_t',ctx._pointer)))
 if not rsvg.rsvg_handle_render_document(svg(name),cr,ffi.new('RsvgRectangle *',[0,0,1024,1024]),ffi.NULL):raise ValueError(name)
 sf.flush();return cv.cvtColor(np.frombuffer(sf.get_data(),'u1').reshape(h,w,4),cv.COLOR_BGRA2RGBA)
@lru_cache(120)
def vector(name,n):return paint_svg(name,n,n,0,0,n,n)
BLUE=(73,145,251); RED=(253,75,94); YELLOW=(255,226,55); GREEN=(92,232,104); CYAN=(89,231,241)
WHITE=(221,221,221)
def sat(a): return np.clip(a,0,1)
def sm(a):
 a=sat(a);return a*a*(3-2*a)
def step(f,a,b):return sm((f-a)/(b-a))
@lru_cache(200)
def curve(keys):return PchipInterpolator(keys[::2],keys[1::2])
def k(f,*keys): return float(curve(keys)(max(keys[0],min(keys[-2],f))))
def ramp(u,*keys):return np.stack([np.interp(u,keys[::2],v) for v in zip(*keys[1::2])],-1).astype('f')
def wheel(u):return ramp(u,-1,(252,252,252),0,(252,252,252),.2,BLUE,.31,CYAN,.45,GREEN,.64,YELLOW,.8,(255,125,61),1,RED)
def blank():return np.zeros((H,W,3),np.uint8)
def over(im,x,y,alpha,col):
 x,y=int(round(x)),int(round(y));h,w=alpha.shape;xx=max(x,0);yy=max(y,0);v=im[yy:max(0,y+h),xx:max(0,x+w)];h,w=v.shape[:2]
 if not w*h:return
 I=np.s_[yy-y:yy-y+h,xx-x:xx-x+w];a=alpha[I][...,None]
 if isinstance(col,np.ndarray) and col.ndim>=2:col=np.broadcast_to(col,(*alpha.shape,3))[I]
 v[:]=v+(np.asarray(col,dtype='f')-v)*a
@lru_cache(135)
def letters(s,weight,spacing):
 size=640 if len(s)<11 else 200
 ft=ImageFont.truetype('type/GS%d.ttf'%weight,size);p=Image.new('L',(int(ft.getlength(s)+size*2),int(size*1.6)));d=ImageDraw.Draw(p)
 for i,ch in enumerate(s):
  pos=ft.getlength(s[:i+1])-ft.getlength(ch)+i*spacing*size
  d.text((size*.3+pos,size*1.1),ch,font=ft,fill=255,anchor='ls')
 return np.asarray(p.crop(p.getbbox()))
def text(im,s,x,y,w,h,col=WHITE,weight=500,spacing=-.032,opacity=1,blur=0,reveal=None,shade=None):
 x,y,w,h,blur=x*2,y*2,w*2,h*2,blur*2
 if x+w<0 or x>W or y+h<0 or y>H or opacity<=0:return
 t=letters(s,weight,spacing);wi,hi=max(1,round(w)),max(1,round(h));a=cv.resize(t,(wi,hi),interpolation=cv.INTER_AREA if wi<t.shape[1] else cv.INTER_CUBIC)
 pad=int(blur*3+3);a=cv.copyMakeBorder(a,pad,pad,pad,pad,cv.BORDER_CONSTANT);x-=pad;y-=pad
 m=cv.warpAffine(a,np.float32([[1,0,x-round(x)],[0,1,y-round(y)]]),a.shape[::-1]);
 if blur>.3:m=cv.GaussianBlur(m,(0,0),blur)
 a=m.astype('f')*(opacity/255);X=np.arange(a.shape[1],dtype='f')[None,:]+round(x);Y=np.arange(a.shape[0],dtype='f')[:,None]+round(y)
 X/=2;Y/=2
 if reveal is not None:a*=sm((reveal[0]-X)/reveal[1]+.5)
 if shade is not None:a*=shade(X,Y)
 over(im,x,y,a,col(X,Y) if callable(col) else col)
def sdf(x,y,w,h,r):
 dx=np.abs(x-w/2)-(w/2-r);dy=np.abs(y-h/2)-(h/2-r)
 return np.minimum(0,np.maximum(dx,dy))+np.hypot(np.maximum(dx,0),np.maximum(dy,0))-r
def box(im,x,y,w,h,r,c,edge=None,line=2,op=1):
 x,y,w,h,r,line=x*2,y*2,w*2,h*2,r*2,line*2
 Y,X=np.ogrid[:round(h)+2,:round(w)+2];X=X.astype('f')+round(x)-x;Y=Y.astype('f')+round(y)-y;d=sdf(X,Y,w,h,r)
 if edge is not None:over(im,x,y,sat(.5-d)*op,edge);d+=line
 over(im,x,y,sat(.5-d)*op,c(X*.5,Y*.5,d*.5) if callable(c) else c)
def path(w,h,func):
 sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w*3,h*3);ctx=cairo.Context(sf);ctx.scale(3,3);func(ctx);sf.flush();m=cv.resize(np.frombuffer(sf.get_data(),'u1').reshape(3*h,3*w,4),(w,h),interpolation=cv.INTER_AREA)
 return m[:,:,[2,1,0,3]].copy()
@lru_cache(1)
def pointer():
 def draw(c):
  c.move_to(21,22);c.line_to(130,115);c.line_to(76,119);c.line_to(20,166);c.close_path();c.set_line_join(cairo.LINE_JOIN_ROUND);c.set_source_rgb(.26,.5,.92);c.set_line_width(35);c.stroke_preserve();c.set_source_rgb(1,1,1);c.set_line_width(15);c.stroke_preserve();c.fill()
 return path(152,190,draw)
def cursor(im,x,y,scale=1,angle=0):
 M=cv.getRotationMatrix2D((21,22),angle,scale);M[:,2]+=[84,60];m=cv.warpAffine(pointer(),M,(350,350),flags=cv.INTER_CUBIC);a=m[:,:,3].astype('f')/255
 over(im,x-105,y-70,cv.GaussianBlur(a,(0,0),6)*.28,0);over(im,x-105,y-82,a,np.minimum(255,m[:,:,:3]/np.maximum(.001,a[:,:,None])))
@lru_cache(2)
def halo_grid(w,h,r):
 Y,X=np.ogrid[-165:h+165,-165:w+165];X=X.astype('f');Y=Y.astype('f');d=sdf(X,Y,w,h,r)
 # Unwrapped coordinate along the border; origin at the left midpoint.
 t=np.where(X<r,np.clip(Y-r,0,h-2*r)-(h/2-r),0)+np.where(Y>=h/2,1.,-1.)*(np.maximum(0,X-r)+np.where(X>=r,h/2-r,0)+r*np.arctan2(np.maximum(abs(Y-h/2)-(h/2-r),0),np.maximum(r-X,.001)))
 t=np.where(X>w-r,np.where(Y>=h/2,1.,-1.)*(h/2-r+1.57*r+w-2*r+r*np.arctan2(X-w+r,np.maximum(.001,abs(Y-h/2)-(h/2-r)))+np.clip(h/2-r-abs(Y-h/2),0,h/2-r)),t)
 return d,t,Y

def rim(im,x,y,w,h,r,phase,alpha=1,glass=False):
 d,t,Y=halo_grid(w,h,r);p=2*(w+h-4*r+math.pi*r);u=(t-phase+p/2)%p-p/2
 # Evaluate the spectral profile once per horizontal pixel of arc length.
 q=np.arange(-p/2,p/2+2);z=q/(w*.86);colors=ramp(z,-1,(5,41,128),-.55,(42,94,191),-.31,(32,229,255),-.18,(21,255,172),-.11,(170,255,102),.02,(223,255,39),.145,(255,249,23),.34,(255,83,49),.59,(226,29,47),1,(172,16,85));colors*=((1-sm((z-.52)/.12))*sm((z+.9)/.5))[:,None]
 tone=colors[(u+p/2).astype('i')];a=sat(-d+.5)*alpha;x=round(x)-165;y=round(y)-165
 over(im,x,y,a,0)
 if glass:over(im,x,y,a*np.exp(np.minimum(d,0)/15),np.array([[[25,40,62]]],dtype='f')*(1-.65*sat(Y/h))[...,None])
 else:over(im,x,y,sat(1.6-abs(d))*alpha,16)
 dist=np.maximum(0,d);glow=(.26*np.exp(-dist*dist/8300)+.33*np.exp(-dist/19)+.56*np.exp(-dist/4))*sat(d+1)*alpha
 b=im[max(y,0):max(y+d.shape[0],0),max(x,0):max(x+d.shape[1],0)];s=np.s_[max(-y,0):max(-y,0)+b.shape[0],max(-x,0):max(-x,0)+b.shape[1]]
 b[:]=np.minimum(255,b+tone[s]*glow[s][...,None]);over(im,x,y,sat(3.6-abs(d-2.5))*sat(tone.max(2)/180)*alpha,np.minimum(255,tone*1.45+52))
