"""Google AI Studio | dashboard, f690..933 inclusive. Run ../.venv/bin/python -B draw.py
Only needs world.py, cues.json and ../type/GS*.ttf. No study images, film, or network.
"""
from pathlib import Path
from functools import lru_cache
from math import sin, cos, pi, radians, sqrt
import json,subprocess as sp,sys
import cairocffi as cairo,cv2 as cv
from PIL import ImageFont,ImageDraw,Image
from world import np,coords,active
cv.setNumThreads(1)
root=Path(__file__).resolve().parent
cues={int(k):v for k,v in json.loads((root/'cues.json').read_text()).items()}
W,H=1920,1080
CARD=(6,8,8);EDGE=(24,26,26);FG=(217,221,219);LOW=(145,149,148);BLUE=(142,164,249);TRACK=(38,40,40)

def key(*xy): return float(np.interp(n,xy[::2],xy[1::2]))
def sat(x):return min(1,max(0,x))
def ease(t,d):
 q=sat((n-t)/d);return q*q*(3-2*q)
def out(t,d):return 1-(1-sat((n-t)/d))**3
def rgb(col,q=1):ctx.set_source_rgba(*(k/255 for k in col),sat(q))
def rect(x,y,w,h,r=0):
 if r<=0:ctx.rectangle(x,y,w,h);return
 r=min(w/2,h/2,r)
 for i,(a,b) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):ctx.arc(a,b,r,(i-1)*pi/2,i*pi/2)
 ctx.close_path()
def fill(x,y,w,h,r,col,q=1):
 if q<=0 or w<=0:return
 rect(x,y,w,h,r);rgb(col,q);ctx.fill()
def panel(w,h,q=1,dashed=False):
 rect(0,0,w,h,18);rgb(CARD,q);ctx.fill_preserve();ctx.set_line_width(1.5);rgb(EDGE,q)
 if dashed:ctx.set_dash([7.5,8]);
 ctx.stroke();ctx.set_dash([])
@lru_cache(200)
def glyphs(s,weight):
 f=ImageFont.truetype(str(root.parent/'type'/f'GS{weight}.ttf'),120);l,t,r,b=f.getbbox(s,anchor='ls');mask=Image.new('L',((r-l+11)//4*4,b-t+8));ImageDraw.Draw(mask).text((4-l,4-t),s,255,font=f,anchor='ls');x,y,X,Y=mask.getbbox()
 data=bytearray(mask.tobytes());return cairo.ImageSurface.create_for_data(data,cairo.FORMAT_A8,*mask.size),x,y,X-x,Y-y

def text(s,x,y,b,h,color=FG,weight=400,q=1,align='left',wipe=1):
 if q<=0 or wipe<=0:return
 m,l,t,w,a=glyphs(str(s),weight);x-=b*{'left':0,'middle':.5,'right':1}[align]
 ctx.save();ctx.translate(x,y-h/2);ctx.scale(b/w,h/a);rgb(color,q)
 if wipe<1:
  ctx.push_group();ctx.mask_surface(m,-l,-t);ctx.pop_group_to_source();g=cairo.LinearGradient(w*(wipe*1.48-.48),0,w*(wipe*1.48),0);g.add_color_stop_rgba(0,1,1,1,1);g.add_color_stop_rgba(1,1,1,1,0);ctx.mask(g)
 else:ctx.mask_surface(m,-l,-t)
 ctx.restore()

def heading(s,width,count,cw,w,q=1,lag=0):
 text(s,32.5,54,width,20.4 if s=='Visits by country' else 16.55,FG,500,q,wipe=lag or 1)
 text(count,w-32.4,54,cw,13.9,LOW,400,q,'right')

# Spatially fixed speckles switch on once and stay lit through the camera move.
rng=np.random.default_rng(9841);first=rng.uniform(687,699,len(coords));lights=rng.beta(1.1,2.2,len(coords))*34+688
lights[~active]=1000

def atlas():
 q=key(690,.24,692,.506,695,.87,696,1);mix=np.clip((n-lights)/1.3+.9,0,1);mix=np.where(lights<693,1,mix)
 L=np.clip((n-first)*1.35+.1,0,1)*q;gap=6.133;w=4.19+.16*sat((Z-1)*1.7)
 if n<=721:
  for (i,j),a,m in zip(coords,L,mix):
   if a<=.002:continue
   color=(58+83*m,60+101*m,60+187*m);fill(37.5+i*gap-w/2,157.55+j*gap-w/2,w,w,0,color,a)
 else:
  for bright in (False,True):
   for i,j in coords[active==bright]:
    x=37.5+i*gap;y=157.55+j*gap
    if Y+y*Z>-6:rect(x-w/2,y-w/2,w,w)
   rgb((141,161,248) if bright else (58,60,60));ctx.fill()

def bar(x,y,w,p,q,other=False):
 fill(x,y-3.1,w,6.2,3.1,TRACK,q);fill(x,y-3.1,w*p,6.2,3.1,(56,59,58) if other else BLUE,q)

def countries():
 ctx.save();ctx.translate(X,Y);ctx.scale(Z,Z)
 if n>=740:
  panel(1237.2,569,ease(739,19)**.48);heading('Visits by country',172.8,'14 countries',106,1237.2,ease(740,13)**.46,max(.001,sat((n-741)/15)))
  q=ease(742,22);text('Fewer',32.6,470.7,52.5,13.9,LOW,400,q);text('More',235.3,470.7,44,13.9,LOW,400,q)
  g=cairo.LinearGradient(98.8,0,222.8,0);g.add_color_stop_rgba(0,.16,.17,.23,q);g.add_color_stop_rgba(1,.57,.65,.98,q);rect(98.8,466,124,9.4,4.7);ctx.set_source(g);ctx.fill()
  for i,(s,k,w,numw) in enumerate([('United States',846,137.5,39),('India',226,44,38),('Canada',118,68,31),('United Kingdom',118,161.5,31),('Brazil',114,53,31),('Germany',102,90.5,34),('8 other countries',387,174,38)]):
   start=737+3.7*i;alpha=ease(start,19)**.65;top=142.4+i*65.15;v=top+41*(1-out(start-1,38));y=v-27.6
   other=i==6;desc=i in (3,5);x=864.6
   text(s,x+.8,y+(2.3 if desc else 0),w,21 if desc else 16.2,LOW if other else FG,400,alpha)
   text(k,1204.8,y,numw,16.4,LOW,400,alpha,'right');bar(x,v,340.6,k/846*out(start-16,36),alpha,other)
 if n<895:atlas()
 ctx.restore()

def sources():
 ctx.save();ctx.translate(X,sy);ctx.scale(Z,Z);panel(602.85,383.6,ease(792,21)**.65);heading('Where visitors come from',264.4,'Visits',46.5,602.85,ease(793,21)**.6)
 missing=round(key(797,179,800,109,802,76,804,58,806,46,808,36,810,29,812,23,814,18,816,15,818,11,820,9,822,7,824,5,826,3,828,2,830,1,833,1,834,0))
 for i,(s,k,b) in enumerate([('Direct',1118,59),('Organic Search',629,145.5),('Referral',365,74.2),('Organic Social',258,136.8)]):
  t=795+3.6*i;q=ease(t,22)**.7;v=143.8+i*68.3+33*(1-out(t-2,30));num=str(k-missing)
  text(s,32.3,v-27+(2 if i%2 else 0),b,21.1 if i%2 else 16.3,FG,400,q)
  text(num,570.3-(4 if i==0 else 0),v-27.7,41.8 if i==0 else 38.5,16,LOW,400,q,'right');bar(32.2,v,542.9,k/1118*out(t-18,49),q)
 ctx.restore()
 if n<851:
  ctx.save();ctx.translate(X+635*Z,sy+key(800,57,813,23,823,7,837,0));ctx.scale(Z,Z);panel(602.8,383.7,.76*ease(796,20),True);ctx.restore()

# Rim painted behind the card. Parameter runs clockwise in local UI points, through all four corners.
def rim(x,y,z,t):
 mid=key(843,292,849,366,852,407,855,473,858,588,861,721,864,890,867,1099,870,1325,873,1480,876,1589,879,1690,882,1779,885,1828,888,1858,891,1895,894,1932,897,1968,900,2008,903,2055,906,2090,909,2115,912,2181,915,2242,918,2304,921,2398,924,2496,927,2645,930,2803,933,3001)
 # Draw the arc-length gradient directly, then scatter energy along the normal at two radii.
 p=np.arange(0,1972,.55,dtype=np.float32);u=np.interp(p,[0,602,986,1588,1972],[0,602,602,0,0]);v=np.interp(p,[0,602,986,1588,1972],[0,0,384,384,0]);du=u-np.clip(u,18,584);dv=v-np.clip(v,18,366);d=np.hypot(du,dv);u+=du*(18/d-1);v+=dv*(18/d-1)
 dist=(p-mid+986)%1972-986;span=key(843,1,857,.95,870,1.21,884,1.36,898,1.05,909,1,927,.99);dist/=span
 # Along the final sweep, the cooler half stretches across the far corner.
 dist=np.where(dist>0,dist/key(842,1,872,1,888,1.13,904,1.34,913,1.21,921,1.27,926,1.48,930,1.22),dist)
 pal=[(-376,0,0,0),(-289,40,2,8),(-205,179,25,48),(-128,249,64,56),(-76,255,150,23),(-5,255,255,26),(37,209,255,48),(123,43,247,123),(201,21,200,246),(262,53,120,255),(342,0,0,0)];P=np.asarray(pal);C=np.stack([np.interp(dist,P[:,0],h) for h in P[:,1:].T],axis=1)
 white=np.array([197,195,255])*np.maximum(0,np.sin(np.clip(p/602,0,1)*pi))[:,None]**.7
 a=ease(841,12);C=C*a+white*(1-a);C*=ease(813,4)
 U=x+z*(u*cos(t)-sin(t)*v);V=y+z*(v*cos(t)+sin(t)*u);pad=round(136*z);l=max(0,int(U.min())-pad);r=min(1920,int(U.max())+pad);b=max(0,int(V.min())-pad);e=min(1080,int(V.max())+pad)
 if e<=b or r<=l:return
 w,h=r-l,e-b;small=np.zeros((max(1,h//4),max(1,w//4),3),np.float32)
 for i in range(0,len(p),5):
  if C[i].max()<.1:continue
  j=(i+5)%len(p);cv.line(small,(round((U[i]-l)/4),round((V[i]-b)/4)),(round((U[j]-l)/4),round((V[j]-b)/4)),tuple(C[i,::-1]),max(2,round(4*z)))
 broad=cv.GaussianBlur(small,(0,0),13*z);med=cv.GaussianBlur(small,(0,0),3.8*z);bloom=cv.resize(broad*1.33+med*.54,(w,h),interpolation=cv.INTER_LINEAR)
 # Linear gradient on the rim has a small white core that spreads past the mask.
 bead=np.zeros((h,w,3),np.uint8)
 for i in range(0,len(p),3):
  if C[i].max()<.1:continue
  j=(i+3)%len(p);col=C[i]+max(0,1-abs(dist[i])/236)*a*63
  cv.line(bead,(int((U[i]-l)*16),int((V[i]-b)*16)),(int((U[j]-l)*16),int((V[j]-b)*16)),tuple(col[::-1]),max(2,round(4.25*z)),cv.LINE_AA,4)
 bloom+=cv.GaussianBlur(bead,(0,0),3*z)*.48+bead*.86
 canvas.flush();roi=buf[b:e,l:r,:3];roi[:]=np.minimum(255,roi+bloom).astype(np.uint8);canvas.mark_dirty()

def device(p):
 x,y,z,t=p;rim(*p);ctx.save();ctx.translate(x,y);ctx.rotate(t);ctx.scale(z,z);panel(602.8,383.7);heading('Devices',80.8,'Visits',46.5,602.8)
 if n>=843:
  x=218.3;y=209.05
  total=[8,31,72,133,218,331,477,659,878,1125,1376,1597,1761,1860,1900,1906,1908,1909,1909,1910,1910,1910,1910,1911][min(23,n-843)]
  v=f'{total:,}';width=key(843,17,844,29,845,35,846,52,847,51,848,52,849,57,850,57,851,59,852,69,853,79,854,74,855,69,856,78,857,79,858,79,862,72,866,66)
  text(v,x-1.0,y-14.1+12*(1-out(842,15)),width+1.1,28 if total>=1000 else 23.0,FG,600,ease(842,11)**.68,'middle');text('visits',x,y+22,43.5,14.6,LOW,400,ease(844,11),'middle')
  ctx.arc(x,y,85.7,radians(-90),radians(sat((n-843)/25)*360-90));rgb(TRACK,ease(845,18));ctx.set_line_width(16.2);ctx.stroke()
  sweep=[1,3,5,8,13,20,29,41,58,80,106,138,167,195,218,239,255,269,282,293,302,311,318,324,330,333,339,343,346,349,351,353,355,357,358][min(34,n-843)]
  for i,(start,end,col,s,w) in enumerate([(0,227.1,BLUE,'Desktop',83.7),(229.9,332.4,(199,75,50),'Mobile',67.4),(335.1,357.4,(40,191,113),'Tablet',62.5)]):
   if sweep>start:
    ctx.arc(x,y,85.7,radians(start-90),radians(min(end,sweep)-90));rgb(col,ease(842,5));ctx.set_line_width(16.2);ctx.stroke()
   delay=843+i*3.5;q=out(delay,9);row=157.6+51.5*i
   if q:
    ctx.arc(377.8,row,7.68*q,0,2*pi);rgb(col,q);ctx.fill();text(s,401+14*(1-q),row+(1.3 if i==0 else -1.4),w,21 if i==0 else 16.3,FG,400,q,wipe=sat((n-delay)/10))
 ctx.restore()

def pointer(x,y,z,angle):
 ctx.save();ctx.translate(x,y);ctx.rotate(radians(angle+129));ctx.scale(z*1.035,z*1.035)
 # Rounded three-point arrow and recessed trailing notch.
 ctx.move_to(-35,-46);ctx.line_to(56,-10);ctx.curve_to(67,-5,67,6,57,10);ctx.line_to(19,24);ctx.line_to(3,57);ctx.curve_to(-1,67,-13,67,-17,57);ctx.line_to(-48,-34);ctx.curve_to(-52,-44,-45,-50,-35,-46);ctx.close_path();rgb((255,255,255));ctx.fill_preserve();ctx.set_line_join(cairo.LINE_JOIN_ROUND);ctx.set_line_width(8.35);rgb((78,134,235));ctx.stroke();ctx.restore()

def frame(f):
 global n,X,Y,Z,sy,ctx,buf,canvas
 n=f;cam,p,cur=cues[n];X,Y,Z,sy=cam
 # Settle slightly inside the edge of the empty slot. The push-in pivots just above centre.
 if n>848:
  delta=Z-1;px,py,pz,pt=p;p=[px-.68*delta,py-1.29*delta,pz-.0026*delta,pt];sy-=1.7*delta;Y-=1.32*delta
 buf=np.zeros((H,W,4),np.uint8);canvas=cairo.ImageSurface.create_for_data(buf,cairo.FORMAT_RGB24,W,H);ctx=cairo.Context(canvas)
 if n==933:return buf
 countries()
 if n>=791:sources()
 if p:device(p)
 if cur:pointer(*cur)
 canvas.flush();return cv.GaussianBlur(buf,(5,5),.49)

def pipe(target,w=W,h=H,crf=13):
 return sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','bgra','-framerate','30','-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-pix_fmt','yuv420p','-threads','4','-crf',str(crf),'-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(target)],stdin=sp.PIPE)
if __name__=='__main__':
 p=pipe(root/(sys.argv[1] if len(sys.argv)>1 else 'dashboard.mp4'))
 for f in range(690,934):p.stdin.write(frame(f))
 p.stdin.close();assert p.wait()==0
