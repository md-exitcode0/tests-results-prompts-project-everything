"""Energy, UHD. All geometry is laid out in design units and rasterized on a 3840×2160 surface."""
import ctypes as ct
from ctypes.util import find_library
DENSITY=2
WIDTH,HEIGHT=3840,2160
from math import sin,cos,pi,hypot
from functools import lru_cache
from pathlib import Path
import json,sys,subprocess as sp
import cv2 as cv,numpy as np,cairocffi as cairo
from PIL import ImageFont
from aurora import night
cv.setNumThreads(1)
root=Path(__file__).resolve().parent
fonts=root/'type' if (root/'type').exists() else root.parent/'type'
poses={int(k):v for k,v in json.loads((root/'motion.json').read_text()).items()}
K=(5,5,8);W=(255,255,255);P=(237,239,246);G=(68,71,77);B=(40,115,241);R=(241,70,96);Y=(252,199,41);V=(49,193,109)
# Monotone cubic channels. Tangents go flat at holds and reversals, not at every key.
@lru_cache(256)
def channel(a):
 x=np.array(a[::2],float);y=np.array(a[1::2],float);d=np.diff(y)/np.diff(x);m=[d[0]]+[2*u*v/(u+v) if u*v>0 else 0 for u,v in zip(d,d[1:])]+[d[-1]]
 return x,y,m
def key(*a):
 x,y,m=channel(a)
 if n<=x[0]:return y[0]
 if n>=x[-1]:return y[-1]
 i=x.searchsorted(n)-1;h=x[i+1]-x[i];u=(n-x[i])/h
 return y[i]+(y[i+1]-y[i])*u*u*(3-2*u)+h*u*(1-u)*((1-u)*m[i]-u*m[i+1])
def track(name,lo,hi,radius=2):
 # Suppress ±1px measurement chatter on steady tracks without smoothing across cuts.
 r=min(radius,n-lo,hi-n);weights=np.arange(1,r+2);weights=np.r_[weights,weights[:-1][::-1]]
 return np.average([poses[j][name] for j in range(n-r,n+r+1)],axis=0,weights=weights)
def sat(x):return min(1,max(0,x))
def tween(a,b):return sat((n-a)/(b-a))
def ease(a,b):
 q=tween(a,b);return q*q*(3-2*q)
def mix(a,b,q):return tuple(i+(j-i)*q for i,j in zip(a,b))
def rgba(col,q=1):return (*[i/255 for i in col],sat(q))
def ink(col,q=1):
 if isinstance(col,cairo.Pattern):c.set_source(col)
 else:c.set_source_rgba(*rgba(col,q))
def paint(col,t=0,q=1):
 ink(col,q)
 if t:c.set_line_width(t);c.stroke()
 else:c.fill()
def path(*p,col=K,t=0,q=1):
 c.move_to(*p[0]);
 for a in p[1:]:
  if len(a)==2:c.line_to(*a)
  else:c.curve_to(*a)
 paint(col,t,q)
def L(x,y,u,v,w=2,k=K,q=1):path((x,y),(u,v),col=k,t=w,q=q)
def rect(x,y,w,h,r=0):
 if not r:c.rectangle(x,y,w,h);return
 r=min(r,w/2,h/2);c.new_sub_path()
 for j,(u,v) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):c.arc(u,v,r,(j-1)*pi/2,j*pi/2)
 c.close_path()
def box(x,y,w,h,r,k=W,t=0,q=1):rect(x,y,w,h,r);paint(k,t,q)
def dot(x,y,r,k=K,t=0,q=1):c.arc(x,y,r,0,pi*2);paint(k,t,q)
def trans(x,y,z=1,s=None):c.save();c.translate(x,y);c.scale(z,s if s else z)
def grad(x,y,u,v,*stops):
 g=cairo.LinearGradient(x,y,u,v)
 for a in stops:g.add_color_stop_rgba(a[0],*rgba(*a[1:]))
 return g
def halo(x,y,w,h,k,q):
 if w<=0 or h<=0 or q<=0:return
 trans(x,y,w,h);g=cairo.RadialGradient(0,0,0,0,0,1)
 for u,v in [(0,1),(.25,.84),(.57,.36),(.81,.09),(1,0)]:g.add_color_stop_rgba(u,*rgba(k,q*v))
 c.set_source(g);c.rectangle(-1,-1,2,2);c.fill();c.restore()
def shadow(x,y,w,h,r,d=8,q=.04,color=K):
 for j in range(1,9):
  pad=d*j/5;box(x-pad,y-pad+d*.23,w+2*pad,h+2*pad,r+pad,color,0,q*(9-j)/36)
# Retain vector contours, not glyph bitmaps. Pillow measures the shaped advance;
# FreeType supplies unhinted outlines at arbitrary fractional device coordinates.
ft=ct.CDLL(find_library('freetype'));cr=ct.CDLL(find_library('cairo'));lib=ct.c_void_p()
if ft.FT_Init_FreeType(ct.byref(lib)):raise RuntimeError('FreeType unavailable')
cr.cairo_ft_font_face_create_for_ft_face.restype=ct.c_void_p
@lru_cache(None)
def face(m):
 f=fonts/f'GS{m}.ttf';raw=ct.c_void_p()
 if ft.FT_New_Face(lib,bytes(f),0,ct.byref(raw)):raise RuntimeError(str(f))
 addr=cr.cairo_ft_font_face_create_for_ft_face(raw,2)
 return cairo.FontFace._from_pointer(cairo.ffi.cast('cairo_font_face_t *',addr),False),ImageFont.truetype(str(f),1024)
@lru_cache(256)
def glyph(s,m):
 font,measure=face(m);pen=cairo.Context(cairo.RecordingSurface(cairo.CONTENT_ALPHA,None));pen.set_font_face(font);pen.set_font_size(1024)
 opt=cairo.FontOptions();opt.set_hint_style(cairo.HINT_STYLE_NONE);opt.set_hint_metrics(cairo.HINT_METRICS_OFF);pen.set_font_options(opt)
 for i,ch in enumerate(s):
  if ch.isspace():continue
  pen.move_to(measure.getlength(s[:i+1])-measure.getlength(ch),0);pen.text_path(ch)
 l,t,r,b=pen.path_extents();outline=cairo.ffi.gc(cairo.cairo.cairo_copy_path(pen._pointer),cairo.cairo.cairo_path_destroy)
 return outline,l,t,r-l,b-t

def T(s,x,y,w,h,k=K,m=400,q=1,center=False):
 if q<=0 or w<=0:return
 outline,l,t,b,a=glyph(s,m);scale=w/b;h=a*scale
 c.save();ink(k,q);c.translate(x-w/2 if center else x,y-h/2);c.scale(scale,scale);c.translate(-l,-t);cairo.cairo.cairo_append_path(c._pointer,outline);c.fill();c.restore()
def surface(a):
 v=cv.cvtColor(a,cv.COLOR_RGB2BGRA);return cairo.ImageSurface.create_for_data(v,cairo.FORMAT_RGB24,v.shape[1],v.shape[0])
@lru_cache(None)
def asset(k):
 if k in [0,1]:return surface(night(k))
def wordmark(x,y,w,white):
 # Geometry in the 272×92 Google signature grid. Cast the mono negative in the Lens header.
 blue,red,gold,green=[W]*4 if white else [(66,133,244),(234,67,53),(251,188,5),(52,168,83)]
 trans(x,y,w/272);c.set_line_cap(cairo.LINE_CAP_BUTT)
 path((53.7,13.1),(43.2,2.7,25.7,2.5,14.2,12.8),(2.3,23.3,2.5,42.3,13.2,53.1),(24.2,64.7,44,64.4,53.7,54),(59.7,47.8,60.6,42,60.6,34),(33.2,34),col=blue,t=9)
 for xx,col in [(93,red),(143,gold)]:
  trans(xx,44.1,1,1.026);dot(0,0,18.26,col,9.1);c.restore()
 path((207.8,22.6),(207.8,63),(207.8,85.7,184.4,88.2,176.6,72.3),col=blue,t=8.9)
 path((207.5,35.7),(203.4,23.8,189.1,22.8,180.7,31),(174.1,37.1,173.5,50.4,180.9,57.1),(188.9,65.6,202.6,64.9,207.5,52.2),col=blue,t=8.9)
 box(216,2,9.5,64,0,green)
 path((235.5,50.9),(266.3,37.9),(258.2,18.2,233.4,24.3,233.4,44.2),(233.4,63.6,256,69.6,266.3,54.8),col=red,t=8.7);c.restore()
def image(a,x,y,w,h,q=1,white=False):
 if a==2:return wordmark(x,y,w,white)
 if isinstance(a,int):a=asset(a)
 trans(x,y,w/a.get_width(),h/a.get_height())
 if white:ink(W,q);c.mask_surface(a)
 else:c.set_source_surface(a);c.get_source().set_extend(cairo.EXTEND_PAD);c.rectangle(0,0,a.get_width(),a.get_height());c.clip();c.paint_with_alpha(q)
 c.restore()
def blur(s):
 canvas.flush()
 # Intentional rack focus only. All filters operate on native UHD buffers, with
 # three successive box filters for the broad lens falloff, never a smaller pass.
 s=max(0,(s-.66)*DENSITY)
 if s<.23:return
 if s<3:cv.GaussianBlur(buf,(0,0),s,dst=buf)
 else:
  lo=int((4*s*s+1)**.5)//2*2+1;hi=lo+2
  if lo*lo>4*s*s+1:hi,lo=lo,lo-2
  small=round(3*(hi*hi-4*s*s-1)/(hi*hi-lo*lo))
  for t in [lo]*small+[hi]*(3-small):cv.blur(buf,(t,t),dst=buf)
 canvas.mark_dirty()
def fade(y,t):box(0,min(y,t),1920,abs(t-y),0,grad(0,y,0,t,(0,W,0),(1,W)))
def sparkle(x,y,z,k=K,q=1):
 trans(x,y,z);c.move_to(0,-1)
 for j in range(4):c.curve_to(.19,-.39,.39,-.19,1,0);c.rotate(pi/2)
 paint(k,0,q);c.restore()
def ai(x,y,z,k=K):
 trans(x,y,z);c.set_line_cap(cairo.LINE_CAP_BUTT);c.arc(-14,-10,25,.08,5.1);paint(k,9);L(3,8,35,40,9,k);sparkle(23,-24,24,k);c.restore()
def plus(x,y,z,k=K):L(x-z,y,x+z,y,z*.22,k);L(x,y-z,x,y+z,z*.22,k)
def mic(x,y,z,k=K,outline=False):
 trans(x,y,z);box(-5,-18,10,22,5,k,3 if outline else 0);c.arc(0,-2,12,0,pi);paint(k,3);L(0,10,0,17,3,k);c.restore()
def lens(x,y,z):
 trans(x,y,z);dot(0,0,7);dot(13,13,4);path((-16,7),(-16,-7),(-16,-13,-13,-13,-7,-13),(-5,-17),(5,-17),(8,-13),(16,-13,16,-10,16,-7),(16,2),t=4);L(-12,13,4,13,4);c.restore()
def status(y,w,k=K):
 trans(960,y,w/400);dot(0,0,14,K);T('9:30',-171,0,29,10.8,k,600)
 for j in range(4):box(97+j*5,6-j*2-6,2.9,6+2*j,1,k)
 for r in (5,9,13):c.arc(130,7,r,-2.31,-.83);paint(k,2.55)
 box(149,-6,24,12,3,k);box(174,-2,2,5,1,k);c.restore()

def translate(x,y):
 trans(x,y);L(-11,-6,3,-6);L(-4,-9,-4,-6);L(0,-5,-9,6);L(-9,-3,-3,4);T('A',0,4,10,12,G,600);c.restore()

def landscape():
 if n<1884:
  # One continuous perspective projection: never integer-resize then crop the treetops.
  l,t,r,b=track('photo',1855,1883,1);u=key(1855,116,1856,89,1859,55,1863,33,1867,19,1871,10,1877,2.8,1883,0)
  z=key(1855,1.069,1861,1.017,1867,1.009,1877,1.002,1883,1);half=360/z;H=half*key(1855,2.534,1878,2.534,1883,2.706)
  src=np.float32([[360-half,980-H],[360+half,980-H],[360+half,980],[360-half,980]]);dst=np.float32([[l,t+u],[r,t],[r,b],[l,b-u]])
  # Project only the extent of the rounded artwork, with antialiasing in object space.
  x0=int(2*l)-4;x1=int(2*r)+4;size=(x1-x0,HEIGHT);mat=cv.getPerspectiveTransform(src*2,dst*2-np.float32([x0,0]));canvas.flush()
  sky=cv.GaussianBlur(night(0),(0,0),key(1855,5.4,1863,4.6,1871,2.9,1879,2.25,1883,1.18))
  rad=key(1855,45,1865,82,1877,83,1881,36,1883,6);y,x=np.ogrid[:1960,:1440];mask=np.clip(255*(rad*2+.5-np.hypot(np.maximum(0,abs(x-719.5)-2*half+2*rad),np.maximum(0,abs(y-1959.5+H)-H+2*rad))),0,255).astype('uint8')
  neg=cv.cvtColor(255-sky,cv.COLOR_RGB2BGRA);neg[:,:,3]=0;neg=cv.multiply(neg,cv.cvtColor(mask,cv.COLOR_GRAY2BGRA),scale=1/255)
  buf[:,x0:x1]=255-cv.warpPerspective(neg,mat,size);canvas.mark_dirty();return
 w=key(1884,481,1885,471,1887,458,1890,445,1895,434,1901,422,1912,416,1921,414,1933,412,1947,408,1965,403,1976,402);z=w/400;top=540-449*z
 trans(960,top,z);box(-212,-12,424,922,51,(232,234,240));rect(-200,0,400,898,39);c.clip()
 if n<1915:
  box(-200,0,400,898,0,grad(0,0,0,898,(0,(158,157,160)),(.32,(225,224,225)),(.75,(225,226,227)),(1,(190,206,217))))
  T('Posts',-119,84,43,15,K,600);T('Follow',79,84,45,14,K,500);dot(-174,144,14,(117,55,63));dot(-174,142,9,(40,19,25));dot(-174,141,6,(216,143,123));path((-184,152),(-183,144,-165,144,-164,152),(-174,158),col=(42,24,29));T('selenzeynep_',-152,136,84,13);T('Oct 20, 2026',-152,155,68,11,G);dot(-57,136,5,B);path((-59,136),(-57.5,137.5),(-55,134.5),t=1.4,col=W)
  for i in range(3):dot(180,139+i*5,1.5)
  image(0,-200,170,400,541)
  path((-178,726),(-187,717,-196,730,-178,742),(-160,730,-169,717,-178,726),t=2);path((-154,741),(-162,736,-159,723,-149,723),(-136,723,-135,747,-152,742),(-158,744),(-154,741),t=1.85);T('2',-134,733,8,11);path((-108,733),(-108,730,-108,726,-104,726),(-93,726),(-96,722),(-93,726),(-96,730),t=2);path((-90,733),(-90,740,-91,740,-96,740),(-106,740),(-103,736),(-106,740),(-103,744),t=2);path((-60,742),(-63,734),(-72,727),(-51,724),(-60,742),t=1.85);L(-63,734,-51,724);path((172,722),(188,722),(188,740),(180,734),(172,740),(172,722),t=1.7)
  T('Liked by holograham123 and others',-190,766,230,14);T('selenzeynep_ Chasing the light',-190,786,201,14);sparkle(19,786,8,Y)
  halo(-121,808,125,57,B,.15);halo(94,846,153,65,(139,132,251),.24);box(-179,799,358,66,36,(250,250,253));box(-172,805,237,54,27);dot(94,832,25,W);dot(145,832,25,W)
  trans(-146,832);c.set_line_cap(cairo.LINE_CAP_BUTT);g=grad(-13,-8,10,13,(0,R),(.18,R),(.34,Y),(.49,V),(.73,B),(1,B));c.arc(0,0,12,0,5.46);paint(g,6);path((0,-3),(14.6,-3),(15,1),(8.9,1),(8.9,3),(0,3),col=B);c.restore();mic(42,832,.58);dot(91,836,4);path((94,835),(94,824),(99,824),t=3);translate(146,832)
  # Circular search stroke: keep its tail anchored on the lake as the tip races through the arc.
  centers=[(1093,445),(1087,421),(1062,368),(1042,345),(1018,324),(991,307),(960,295),(898,288),(869,291),(842,298),(818,310),(799,325),(787,344),(781,389),(786,409),(795,427),(804,441),(815,454),(829,477),(839,486),(848,495),(858,501),(866,507),(883,518),(890,522),(899,525),(906,528),(913,530),(926,533),(932,535),(937,535)]
  # Filter the gesture in the moving phone's space, not the finished frame. Keep a smooth
  # swept line even where the measured pen trajectory skips points under the tip.
  pts=[(20,467),(74,435),(107,399)]+[((a-960)/((poses[f]['width'][2]-poses[f]['width'][0])/400),(b-540)/((poses[f]['width'][2]-poses[f]['width'][0])/400)+449) for f,(a,b) in enumerate(centers,1884)]
  pts=np.array(pts);dist=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))];d=np.arange(0,dist[-1]+1);length=dist[n-1881];s=np.arange(0,length,2.4)
  def curve(v):
   p=np.interp(d,dist,v);return np.interp(s,d,cv.GaussianBlur(p.reshape(1,-1),(101,1),17,borderType=cv.BORDER_REPLICATE)[0])
  ax,ay=map(curve,pts.T);trail=key(1884,212,1895,315,1914,248)
  for j,(xx,yy) in enumerate(zip(ax,ay)):
   u=max(0,1-(length-s[j])/trail)**1.76;r=5.5+17*u;halo(xx,yy,2.15*r,2.15*r,(128,149,255),.135);halo(xx,yy,r,r,mix((85,146,246),(255,244,255),u**.68),.88);halo(xx,yy,.66*r,.66*r,mix((96,158,255),W,u**.61),.58)
  k=round(key(1884,12,1893,9,1902,4));path(*list(zip(ax[-k:],ay[-k:])),col=(253,250,255),t=46)
 else:
  a=(m['sheet'][1]-top)/z;gap=key(1915,35,1916,15,1921,-5,1933,-7);image(0,-200,gap,400,541);box(-200,0,400,571,0,K,0,.51)
  fy=gap+304;trans(0,fy);q=ease(1915,1946);halo(-103,73,142,148,B,.59);halo(77,67,120,144,V,.54*q);halo(108,-55,120,159,Y,.45*q);halo(20,-92,133,55,R,.38*q)
  c.save();rect(-118,-101,236,202,24);c.clip();image(0,-200,-304,400,541);c.restore()
  for j,(x,y) in enumerate(((94,77),(-94,77),(-94,-77),(94,-77))):c.arc(x,y,24,j*pi/2,(j+1)*pi/2);paint(W,5.5,tween(1914,1924))
  c.restore();trans(0,a);box(-200,0,400,450,25);box(-16,15,32,4,2,(218,216,214));box(-188,34,314,51,26,(245,246,248));T('Add to search',-82,60,98,14,G);mic(101,60,.62);translate(161,60)
  T('AI Mode      All      Exact matches      Visual matches      About',-188,114,400,13,G,500);L(-111,126,-96,126,1.7);sparkle(-178,162,9,B);T('AI Overview',-162,162,83,14,G,600);T('⋮',177,162,3,14,G);halo(143,162,20,13,(152,83,203),.4)
  for i,(s,b) in enumerate([('This image shows a person standing on a lakeshore',378),('under a vibrant green aurora borealis, captured at',371),('Birch Lake in Harding-Birch Lakes, Alaska',313)]):T(s,-188,195+i*24,b,15.5,G,450,tween(1915,1926))
  box(-188,285,24,17,8,P);dot(-175,293,3,G,1);c.save();rect(-188,310,440,155,9);c.clip();image(1,-188,310,441,411);halo(-104,300,72,97,(95,252,189),.84);c.restore();c.restore()
 for x in (-159,159):dot(x,82,20,K,0,.33)
 for j in range(3):dot(159,76+6*j,1.8,W)
 L(-165,76,-153,88,1.8,W);L(-165,88,-153,76,1.8,W);image(2,-43,69,86,29,1,True);box(-54,886,108,4,2,K if n<1915 else W);c.restore();status(top+29*z,w,W if n>=1917 else K)

# The click lights the lower edge first. The same hue order then travels around the composer.
def glow(w,h,r,phase,power,spread=1):
 if power<.001:return
 # Restrict diffusion to the rim light itself. Foreground outlines never go through this filter.
 c.save();pad=.10*2*(w+h)+36*spread;rect(-w/2-pad,-h/2-pad,w+2*pad,h+2*pad);c.clip();c.push_group();edges=[]
 P=2*(w+h)
 for j,k in enumerate((B,R,Y,V,B)):
  u=(phase+(j-2)*.146)*P%P;X=np.interp(u,[0,w,w+h,w*2+h,P],[0,w,w,0,0]);H=np.interp(u,[0,w,w+h,w*2+h,P],[0,0,h,h,0]);v=X-np.clip(X,r,w-r);a=H-np.clip(H,r,h-r);d=hypot(v,a);X+=v*(r/d-1);H+=a*(r/d-1)
  x,y=X-w/2,H-h/2
  a=power*(.26 if j==4 else 1)
  if n>1756:
   # Localized blue head with successive colours entering as it clears the corner.
   if j:a*=ease(1762+6*j,1771+6*j)
   else:a*=1.36
  if 1693<=n<1727:a*=.22+.86*sat((y+75)/154)
  if a<.001:continue
  halo(x,y,P*.095,P*.076,k,.085*a);edges.append((x,y,k,a))
  for s,q in [(135,.055),(86,.08),(54,.09),(32,.1),(18,.13),(10,.14),(5,.18)]:
   g=cairo.RadialGradient(x,y,0,x,y,P*(.235 if n>1756 and j==0 else .161));g.add_color_stop_rgba(0,*rgba(k,q*a));g.add_color_stop_rgba(.4,*rgba(k,q*a*.52));g.add_color_stop_rgba(1,*rgba(k,0));box(-w/2,-h/2,w,h,r,g,s*spread)
 layer=c.get_group_target();layer.flush();pixels=np.frombuffer(layer.get_data(),dtype='uint8').reshape(layer.get_height(),layer.get_width(),4)
 ksize=2*round(hypot(*c.user_to_device_distance(5*spread,0)))+1
 for _ in range(3):cv.blur(pixels,(ksize,ksize),dst=pixels)
 layer.mark_dirty();c.pop_group_to_source();c.paint();c.restore()
 for x,y,k,a in edges:
  for width,weight in [(10,.08),(5,.16),(2,.20)]:
   g=cairo.RadialGradient(x,y,0,x,y,P*.132);g.add_color_stop_rgba(0,*rgba(k,weight*a));g.add_color_stop_rgba(1,*rgba(k,0));box(-w/2,-h/2,w,h,r,g,width*spread)
def button(x,y,z,q):
 trans(x,y,z);shadow(-267,-100,534,200,100,13,.043);glow(534,200,100,key(1674,.18,1693,.75,1705,.575,1726,.554),q,.56);box(-267,-100,534,200,100);ai(-151,1,1);T('AI Mode',-87,0,281,54,K,500);c.restore()
def hand(x,y,z):
 trans(x,y,z);c.move_to(19,61);c.line_to(19,9);c.curve_to(19,-1,34,-1,34,9);c.line_to(34,35);c.curve_to(34,24,48,24,48,36);c.curve_to(48,29,61,32,61,42);c.curve_to(62,35,75,36,75,46);c.line_to(75,74);c.curve_to(74,111,31,111,20,92);c.line_to(2,59);c.curve_to(-2,48,8,45,19,61);ink(W);c.fill_preserve();paint(K,4)
 for i in range(3):L(34+i*13.7,33+i*4,34+i*13.7,43+i*5,3.7)
 c.restore()
def search():
 if n<1693:
  t=poses[min(1691,n)];y=t['y'][1]+22;image(2,708,t['logo'][1]-1,500,169);T('Gmail     Images',1493,51,164,21);dot(1870,48,25,grad(1870,25,1870,72,(0,(161,209,222)),(.63,(72,119,135)),(.66,G),(1,K)))
  for i in range(9):dot(1786+i%3*10,40+i//3*10,2.5)
  path((1713,38),(1713,46),(1703,61),(1726,61),(1718,46),(1718,38),t=3);L(1710,38,1721,38,3);L(1710,56,1721,56,5)
  box(0,1006,1920,74,0,(242,244,247));T('Advertising       Business       How Search works',26,1043,451,19);T('Applying AI towards science and the environment',743,1043,480,19);T('Privacy      Terms      Settings',1612,1043,280,19);path((700,1025),(722,1031,731,1048,722,1057),(706,1057,696,1045,700,1025),col=(57,134,80));L(707,1036,726,1055,2,W)
  shadow(324,y-49,1272,98,49,21,.09);box(324,y-49,1272,98,49);box(324,y-49,1272,98,49,(231,231,231),1.6);plus(375,y,10);L(418,y-21,418,y+21,3,B);button(1487,y,.335,ease(1680,1690));x=key(1668,1445,1675,1450,1681,1456,1692,1457);v=key(1668,716,1675,666,1684,637,1692,631)
  if n<1685:path((x,v),(x+2,v+24),(x+8,v+19),(x+15,v+29),(x+19,v+25),(x+13,v+16),(x+22,v+15))
  else:hand(x-13,v,.37)
  return
 if n<1727:
  l,_,r,_=track('ai',1693,1726);z=(r-l)/391;x=(l+r)/2;trans(x,541,z);box(-2520,-143,2826,286,143,(231,231,232),5);c.restore();button(x,541,z,1);hand(track('cursor',1693,1726)[2]-78*z,541+47*z,z);blur(.47);return
 if n<1757:
  l,t,r,b=track('name',1727,1756,3);z=key(1727,1.13,1730,1.109,1734,1.075,1740,1.039,1745,1.018,1751,1.004,1756,.994);w=891*z;bt=key(1727,1035,1730,1008,1736,976,1744,954,1756,944);a=(key(1727,989,1729,923.5,1731,883.5,1733,865,1735,859,1740,851,1745,846,1756,839)-bt)/z+123
  trans(960,bt,z);box(-446,-1333,892,1333,96,(239,241,246));box(-420,-1333,840,1307,73);box(-470,-1450,940,868,0,grad(0,-582,0,-902,(0,W,0),(1,W)));T('Hi',-130,((b+t)/2-bt)/z,52,46,K,500);g=grad(-84,0,130,0,(0,B),(.5,(162,152,225)),(1,(49,112,198)));T('Jordan',-62,((b+t)/2-bt)/z,190,46,g,500);trans(0,-172+a,1);shadow(-396,-113,792,226,60,22,.06);glow(792,226,60,key(1727,.01,1733,.165,1742,.325,1756,.5),key(1727,1,1734,.8,1756,.43),.59);box(-396,-113,792,226,60);T('Ask anything',-343,-53,160,29,(96,98,104));box(-366,15,89,69,34,(246,247,250));plus(-321,49,12);mic(251,48,1.13);lens(335,48,1.13);c.restore();c.restore();return
 w=key(1757,1157,1763,1112,1776,1107,1784,1123,1789,1190,1793,1202,1800,1155,1810,1072,1825,1033,1840,994,1850,972,1854,935);x=key(1757,995,1765,960,1795,960,1810,965,1839,959,1850,946,1854,911);y=key(1757,508,1764,515,1774,540,1787,542,1801,540,1851,537);h=key(1757,237,1761,306,1765,325,1777,308,1786,316,1793,338,1811,298,1841,281,1854,277);z=w/1105
 trans(x,y,z,h/308);c.rotate(key(1757,0,1817,-.006,1840,0,1854,.023));g=key(1757,.54,1764,.8,1772,1,1786,.4,1797,.62,1813,.51,1826,.18,1847,0);phase=key(1757,.854,1760,.97,1764,1.15,1771,1.267,1779,1.358,1792,1.443,1806,1.494,1821,1.534,1845,1.68)
 glow(1104,308,75,phase,g,.84);box(-552,-154,1104,308,75,mix(W,(236,237,242),tween(1756,1774)));v=ease(1766,1776);q=ease(1783,1788)
 if v:
  q=ease(1779,1785);box(-517,18,138,103,52,(222,223,229),0,v);plus(-448,69,18,mix((222,223,229),K,v*(1-q)));box(-448-20*q,69-20*q,40*q,40*q,6,K,0,q);L(-497,-92,-497,-33,4,(43,122,203),v*(1-q));mic(306,69,1.6,mix((236,237,242),K,v*(1-ease(1786,1789))))
  trans(451,69,.4+v*.6);box(-67,-50,134,100,50,B,0,v);path((-19,-3),(0,-22),(19,-3),col=W,t=5,q=v);L(0,-21,0,19,5,W,v);c.restore()
 if 'peaks' in m or n==1854:
  def wave(f):
   if f==1791:return (wave(1790)+wave(1792))*.5
   return np.asarray(poses[min(f,1853)].get('peaks',[0]*27))
  levels=(wave(n-1)+wave(n)*3+wave(n+1))*.2
  for j,height in enumerate(levels):
   t=sat((12.6-abs(j-13))*.57);height=max(height,11*t*ease(1783,1793))
   if height<.1:continue
   a=height*308/h;b=min(a,12+11*sat((a-11)/17));alpha=min(1,height/17)*tween(1782,1791);xx=(j-13)*27.15;cy=-3
   g=grad(0,cy-a*.5,0,cy+a*.5,(0,mix((74,119,224),(205,136,238),sat((height-36)/81)),alpha),(.64,(69,110,231),alpha),(1,(81,119,219),alpha));box(xx-b/2,cy-a/2,b,a,b/2,g)
 c.restore();blur(key(1770,.1,1785,.8,1790,1.35,1805,.96,1851,1,1853,3,1854,12))

def video():
 l,_,r,_=track('phone',1977,2046);w=r-l;z=w/1052;bottom=key(1977,1041,1981,1021,1990,1002,1999,993,2011,985,2024,980,2046,974);trans(960,bottom,z);box(-526,-1643,1052,1643,145,(230,233,239));rect(-500,-1670,1000,1643,126);c.clip();box(-500,-1260,1000,1260,0,grad(0,-960,0,0,(0,(252,253,255)),(.63,(239,241,254)),(1,(180,167,239))))
 q=key(1998,0,2002,.04,2006,.46,2011,.85,2018,1);image(1,-503,-985,1006,960,q);red=ease(1979,1995);k=mix((207,83,181),(215,39,43),red);k=mix(k,(218,64,128),.55*ease(2030,2011))
 for j in range(3):
  u=sin(n*.069+j*2.1);halo(335*(j-1)+u*58,-101+23*u,387,246+u*43,mix(k,(231,101,184),.34*(1-q)),.77);halo(335*(j-1),-95,429,395,k,.35)
 for j,s in enumerate(['Mute','Video','Transcript']):
  v=ease(1994,1998)*ease(2007,2000);x=(j-1)*(201+16*v);v=v if j==1 else 0;trans(x,-282);box(-93-v*23,-67,186+v*46,134,67-35*v,grad(0,-65,0,67,(0,(251,251,255)),(.37,(247,249,255)),(1,(251,250,255),.67)))
  if j==0:mic(0,0,1.18,K,True)
  if j==1:box(-20,-16,33,32,1,K,4);path((14,-4),(24,-14),(24,14),(14,5))
  if j==2:
   box(-19,-19,38,38,1,K,3.8)
   for i in range(3):L(-11,i*9-9,11-6*(i==2),i*9-9,3.3)
  T(s,0,112,[65,74,134][j],25 if j==2 else 22,W,400,1,True);c.restore()
 box(-132,-62,264,10,5,K);c.restore();blur(.64)

def live(x,y,z,q=1):
 trans(x,y,z)
 for i,h in enumerate([6,11,7]):L(-20+3*i,-h/2,-20+3*i,h/2,1,K,q)
 sparkle(-11,-4,2.7,K,q);T('Live',-5,0,24,11,K,450,q);c.restore()
def inbox():
 l,t,r,b=m['eye'];z=key(2047,.78,2050,.855,2056,.925,2064,.975,2071,.995,2087,1.018,2099,1.035);y=(t+b)/2
 trans(960,y,z);box(-599,-91,1198,2065,155,P);rect(-570,-65,1140,1920,132);c.clip();box(-571,-65,1142,1920,0,(227,233,244))
 if n<2071:
  for i in range(3):L(-524,132+i*14,-476,132+i*14,4,G)
  sparkle(361,149,29,G);dot(485,149,42,(156,163,182));dot(485,148,34,(57,45,54));dot(486,140,20,(220,171,144));box(454,160,62,24,12,G)
  T('Inbox',-534,321,109,32);box(-550,379,1100,624,54,(249,250,254));c.save();dotx=-454;c.arc(dotx,485,56,0,pi*2);c.clip();image(0,-519,402,142,184);halo(-481,514,75,70,Y,.91);c.restore()
  T('Annie Bee',-352,457,214,38,K,600);T('2',-119,457,17,24);T('Now',402,458,69,24,K,600);dot(501,456,11,(46,103,168));T('Trip to Alaska',-352,520,248,35,K,600);path((-96,534),(-75,489),(-47,534),col=(73,113,82));T('Woohoo! Helen sent a helpful pdf in case a...',-352,578,790,37,G);path(*[(487+sin(j*pi/5)*(21 if j%2==0 else 10),573-cos(j*pi/5)*(21 if j%2==0 else 10)) for j in range(11)],col=G,t=3);box(-352,621,460,86,45,(198,198,204),2);box(-319,642,41,42,4,(176,70,62));T('PDF',-316,663,35,13,W,600);T('Trip to Alaska.pdf',-249,665,274,31,G,500)
 q=ease(2058,2072);b=key(2047,680,2057,692,2061,735,2065,811,2067,875,2069,1090,2071,1158);t=key(2047,69,2064,38,2067,11,2070,-54,2071,-67);l=key(2047,-406,2059,-412,2065,-440,2068,-497,2071,-578);h=key(2047,145,2055,173,2060,308,2063,497,2066,1110,2071,1360)
 c.save();rect(l,t,b,h,min(h/2,128+52*ease(2061,2065)));c.clip();k=mix((248,249,255),(217,229,251),q);box(-580,-73,1160,1800,0,k);halo(-247+sin(n*.1)*116,210-(n-2066)*25,880,711,(230,255,252),.89*ease(2056,2072));halo(-251,-265,748,722,(203,229,250),ease(2071,2097));alpha=ease(2065,2056);T('Ask Gmail',-343,146,192,32,G,450,alpha);live(0,151,3.9,ease(2064,2083));
 for j in range(3):L(167+j*15,146-[12,21,11][j],167+j*15,146+[12,21,11][j],4,K,alpha)
 sparkle(208,126,12,G,alpha);c.restore();c.restore();status(y,1140*z);fade(591,1080);blur(.96)

def hi():
 q=ease(2161,2186);l=key(2170,425,2196,409,2231,389);h=key(2170,68,2231,72);k=mix((80,137,241),K,ease(2180,2230));a=tween(2170,2182);T('Hi Jordan,',962,l,301,57,k,400,.51+.49*a,True)
 # Speaker recognition resolves left to right and the suggestions follow a beat later.
 for j,(s,u,b) in enumerate([('start',638,146),('talking',803,208),('to',1033,60),('Gmail',1115,165)]):T(s,u,l+89+(5 if j==1 else 0),b,66 if j==1 else 49,k,400,tween(2166+j*3,2180+j*4))
 T('“What can Gemini do in Gmail?”',961,l+229,560,30,G,400,ease(2179,2209),True);a=ease(2183,2228);T('Listening',983,l+379,144,34,G,500,a,True)
 for i in range(3):dot(860+i*15,l+376+3*sin(n*.3-i),3.7,G,0,a)
 blur(key(2170,10,2179,4.2,2191,1.65,2208,.3))
def fullphone():
 h=key(2100,1150,2104,1098,2108,1061,2115,1021,2126,987,2145,955,2169,934);w=key(2100,353,2105,388,2110,414,2115,429,2127,445,2147,437,2169,430);yaw=key(2100,102,2109,60,2119,38,2133,12,2147,2,2169,0)
 # Shear the paths, not rendered UI pixels. Keep tiny status details sharp through the turn.
 c.save();c.translate(960,540);c.transform(cairo.Matrix(w/434,-yaw/434,0,h/940));c.translate(-960,-540)
 trans(960,540);box(-217,-470,434,940,49,P);rect(-204,-457,408,914,37);c.clip();box(-204,-457,408,914,0);u=sin(n*.059);q=ease(2101,2114);halo(-80,-490,390,422,(196,225,249),q*ease(2143,2113));halo(120,210+u*120+ease(2115,2150)*210,521,619,(154,174,250),q*.87);halo(-180,368+82*cos(n*.063),389,360,mix((199,193,251),(165,211,255),ease(2141,2160)),.83*q);halo(0,120,300,331,W,ease(2135,2167));box(-54,447,108,4,2,K);live(0,-375,1.39);c.restore();status(540-426,406)
 if n>=2152:
  T('Hi Jordan,',960,453,131,25,(90,127,210),400,.83*ease(2152,2167),True)
  for i,(s,x,tw) in enumerate([('start',823,58),('talking',889,80),('to',977,23),('Gmail',1009,69)]):T(s,x,493,tw,26 if i==1 else 20,(95,130,207),400,.72*ease(2154+i*3,2167+i*3))
 c.restore();blur(key(2100,9,2105,4.9,2112,2.8,2120,.55));box(0,0,1920,1080,0,W,0,ease(2109,2099)*.72)

def source_card():
 q=ease(2461,2482);o=key(2462,69,2468,30,2477,6,2489,-2,2524,-7);z=key(2463,1.025,2487,1,2524,.984);trans(960,541+o,z);box(-363,-128,726,256,60,(237,240,247),0,ease(2459,2474));box(-347,-39,694,149,47,W,0,ease(2461,2475));T('3 sources',-269,-80,124,22,K,500,q);T('View All',213,-80,101,22,(30,82,152),500,q)
 c.save();c.translate(-307,-80);c.rotate(-.79)
 for i in range(2):
  path((-3,6),(-9,6),(-17,6,-17,-6,-9,-6),(-3,-6),col=G,t=2.75,q=q);c.rotate(pi)
 L(-5,0,5,0,2.7,G,q);c.restore()
 T('Booking Confirmation: Your upcom...',-234,15,544,31,K,450,q);T('Denali Airways reservations  •  11:35 AM',-234,64,416,21,(32,34,39),400,q);c.save();c.translate(-291,15);c.set_line_cap(cairo.LINE_CAP_BUTT);box(-21,-16,9.5,33,2.5,grad(0,-16,0,17,(0,(239,56,106),q),(1,(213,42,52),q)));box(11.5,-16,9.5,33,2.5,grad(0,-16,0,17,(0,V,q),(.46,V,q),(1,B,q)));c.set_line_join(cairo.LINE_JOIN_MITER);path((-18,-12),(0,1),(18,-12),col=grad(-19,0,18,0,(0,(239,56,106),q),(.43,(236,54,49),q),(.73,Y,q),(1,V,q)),t=9.5);c.restore();c.restore()
def conversation(reply):
 if not reply:
  z=key(2232,.827,2235,.883,2240,.932,2247,.96,2258,.981,2279,.994,2300,1.019,2332,1.038);bt=key(2232,847,2238,876,2245,891,2254,900,2265,906,2285,913,2300,916,2333,922);tint=(157,183,250)
 else:
  z=key(2399,1.206,2405,1.114,2416,1.052,2432,1.014,2457,1,2492,.992,2524,.976);bt=key(2399,980,2404,961,2413,943,2421,933,2434,920,2461,913,2492,909,2524,905);tint=mix((164,169,249),(185,186,253),ease(2400,2518))
 trans(960,bt,z);box(-436,-1500,872,1550,90,P);rect(-413,-1500,826,1526,70);c.clip();box(-413,-1500,826,1526,0,grad(0,-849,0,0,(0,W),(.41,(237,240,254)),(.94,tint)));halo(0,-445+sin(n*.065)*63,386,486,W,.91);halo(-249,-76,390,312,(144,196,255),.39 if not reply else .13);halo(230,-276,299,367,tint,.43);box(-106,-4,212,8,4,(25,26,35))
 for x in (-79,79):
  shadow(x-64,-194,128,128,64,8,.052);dot(x,-130,64,(250,249,255))
  if x<0:mic(x,-130,1,G,True)
  else:L(x-10,-140,x+10,-120,4,(151,36,56));L(x-10,-120,x+10,-140,4,(151,36,56))
 c.restore();fade(396,0)
 if not reply:
  if n<2341:
   s='What date is my flight to Fairbanks?';r=key(2232,1333,2235,1354,2241,1374,2248,1390,2257,1404,2268,1417,2276,1424,2286,1432,2330,1454)
   scale=key(2232,.775,2238,.856,2248,.91,2257,.94,2268,.96,2286,.99,2330,1.04)
   y=key(2232,471,2238,462,2248,455,2257,452,2276,449,2330,443);w=152
   for t,d in [(2241,31),(2248,51),(2257,85),(2268,37),(2276,149),(2286,14)]:w+=d*(n>=t)
   trans(r,y,scale);shadow(-w-32,-49,w+64,98,31,138,.066,(129,148,192));box(-w-32,-49,w+64,98,31);rect(-w-2,-19,w+1.8 if w==505 else w+3,38);c.clip();T(s,-w,0,519,33);c.restore()
  box(0,0,1920,1080,0,W,0,.45*ease(2257,2229));blur(key(2330,.25,2332,6,2336,20,2351,37));return
 blur(key(2399,16,2402,6,2411,.4));box(0,0,1920,1080,0,(234,241,253),0,.49*ease(2404,2399))
 # Follow the answer's actual ink centre. Delay the lift until the last syllable,
 # then ease through the arrival of the citation without a second acceleration.
 x=key(2399,282,2404,321,2412,355,2422,385,2434,406,2451,429,2465,435,2487,440,2524,447)
 y=key(2399,431,2406,435,2419,439.5,2433,444,2450,448.5,2453,448.8,2455,446,2457,427,2459,400,2462,371,2467,344,2472,330,2479,322,2488,319.2,2524,318.1)
 # Compose one run; revealing another word must not stretch previously visible letters.
 s='Your trip is set for March 15 to 22.';w=156
 for t,d in [(2400,54),(2406,50),(2413,103),(2420,40),(2426,39),(2433,50)]:w+=d*(n>=t)
 z=key(2399,1.246,2406,1.193,2415,1.139,2434,1.067,2452,1.015,2493,1,2524,.978);trans(x,y,z);halo(121,0,424,326,(179,184,241),.24);box(0,-51,w+71,102,31);box(0,-51,48,40,13);c.save();rect(33,-22,w+5,44);c.clip();T(s,36,0,492,32);c.restore();dot(35,-95,34,W);sparkle(35,-95,17,mix((96,155,236),(165,155,243),ease(2405,2460)));c.restore()
 if n>=2462:source_card()

def mail():
 if n<2100:inbox();return
 if n<2170:fullphone();return
 if n<2232:
  a=key(2170,0,2172,.015,2175,.38,2178,.72,2183,1,2191,.76,2198,.35,2205,.2,2216,.36,2231,.18)
  box(0,0,1920,1080,0,grad(0,0,0,1080,(0,W),(.27,W),(1,(243,247,255),ease(2171,2184))));halo(1500,1080-166*a,1460,1040,(157,151,251),a*.66);halo(180,1110,1195,765,(173,209,252),key(2170,0,2178,.36,2185,.52,2208,.43,2231,.04));hi();return
 if n<2335 or n>=2399:conversation(n>=2399);return
 # Keep the phone in focus falloff beneath the status chip. Avoid the full-frame
 # one-step gamma flash at the end of the old solid-opacity wash.
 if n<2356:
  conversation(False);canvas.flush();alpha=ease(2333,2356);base=np.array([253,241,234,255],dtype=np.float32)
  # Dither the focus wash in narrow strips; no large float copies of a 4K image.
  for j in range(0,HEIGHT,64):
   rows=buf[j:j+64];noise=((np.arange(len(rows))[:,None]*13+np.arange(WIDTH)*29)%64).astype('f')/64
   rows[:]=rows.astype('f')*np.float32(1-alpha)+base*np.float32(alpha)+noise[...,None]
  canvas.mark_dirty()
 else:box(0,0,1920,1080,0,(234,241,253))
 w=key(2335,886,2340,853,2348,809,2358,781,2363,764,2367,717,2377,686,2389,667,2398,630);h=key(2335,241,2350,212,2365,201,2398,184);s='Reviewing your request...' if n<2365 else 'Scanning your inbox...';y=key(2395,540,2397,544,2398,548);trans(960,y,h/208);b=w*208/h;q=ease(2334,2339);box(-b/2,-104,b,208,105,W,0,q);u=.5+.46*sin((n-2335)*.23);k=grad(-b/2,0,b/2,0,(0,(51,133,246),q),(u,(179,161,238),q),(1,(90,132,222),q));ai(-b/2+104,0,.57,mix(W,(86,139,230),q));T(s,-b/2+164,4,b-238,46,k,450);c.restore();blur(key(2335,12,2341,2.3,2346,.55,2362,.65,2364,1.65,2366,.55,2391,.55,2397,7))

def frame(f):
 global n,m,c,canvas,buf
 n=f;m=poses[n];buf=np.full((HEIGHT,WIDTH,4),255,np.uint8);canvas=cairo.ImageSurface.create_for_data(buf,cairo.FORMAT_RGB24,WIDTH,HEIGHT);c=cairo.Context(canvas);c.scale(DENSITY,DENSITY);c.set_line_cap(cairo.LINE_CAP_ROUND);c.set_line_join(cairo.LINE_JOIN_ROUND)
 if n<1855:search()
 elif n<1977:
  landscape()
  if f in [1855,1856]:
   canvas.flush();sky=buf.copy();voice=frame(1854);mixrate=(f-1854)/3;return cv.addWeighted(sky,mixrate,voice,1-mixrate,0)
 elif n<2047:video()
 else:mail()
 canvas.flush();return buf

def pipe(target,w=WIDTH,h=HEIGHT,crf=13):
 return sp.Popen(['ffmpeg','-v','error','-y','-filter_threads','2','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','bgra','-framerate','60','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-threads','3','-crf',str(crf),'-g','60','-video_track_timescale','15360','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(target)],stdin=sp.PIPE)
if __name__=='__main__':
 target=root/(sys.argv[1] if len(sys.argv)>1 else 'search4k.mp4');assert target.name!='search.mp4'
 stage=target.with_suffix('.part.mp4');p=pipe(stage)
 for j in range(1668,2525):p.stdin.write(frame(j))
 p.stdin.close();assert p.wait()==0;stage.replace(target)
