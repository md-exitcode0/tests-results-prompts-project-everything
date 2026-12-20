'''From devices: python uhd.py. Shared Google Sans fonts at ../type. Measured aperture and capsule dimensions only; no video input.'''
import cv2 as cv,numpy as np,json,subprocess as sp,sys
from PIL import Image as I,ImageDraw,ImageFont,ImageOps,ImageFilter
from functools import lru_cache as cache
from math import *
cv.setNumThreads(2)
P=json.load(open('photos.json'))['shot1'];D=json.load(open('dims.json'));W='#e9efff';G='#52c6b4';B='#032320'
def sat(x):return min(1,max(0,x))
def ease(x):return 1-(1-sat(x))**3
@cache(None)
def font(z,b):return ImageFont.truetype('../type/GS%d.ttf'%b,z)
S=2
def text(a,x,y,t,z,col=W,anchor='lm',b=400):
 if t=='⋮':
  for j in (-1,0,1):rr(a,x-2,y+j*z*.405-2,4,4,2,col)
 else:ImageDraw.Draw(a).text((x*S,y*S),t,font=font(round(z*S),b),fill=col,anchor=anchor)
def mid(a,y,t,z,col=W):text(a,a.width/(2*S),y,t,z,col,'mm',500)
def rr(a,x,y,w,h,r,col,line=None):ImageDraw.Draw(a).rounded_rectangle((x*S,y*S,(x+w)*S-1,(y+h)*S-1),r*S,col,line,width=S)
def paste(a,b,x,y,r=0):
 m=None
 if r:
  m=I.new('L',b.size);rr(m,0,0,b.width/S,b.height/S,r,255)
 a.paste(b,(round(x*S),round(y*S)),m)
def fit(a,b,x,y,w,h,r=0):
 x,y,w,h,r=[v*S for v in (x,y,w,h,r)]
 # One floating transform for artwork and aperture. Never snap the two edges separately.
 l,t=floor(x)-1,floor(y)-1;size=(ceil(w)+3,ceil(h)+3);sx=w/b.width;sy=h/b.height
 mat=np.float32([[sx,0,x-l+(sx-1)/2],[0,sy,y-t+(sy-1)/2]])
 img=cv.warpAffine(np.asarray(b),mat,size,flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 yy,xx=np.ogrid[:size[1],:size[0]];r=min(r,w/2,h/2)
 u=np.maximum(0,abs(xx.astype('f')+.5+l-x-w/2)-w/2+r);v=np.maximum(0,abs(yy.astype('f')+.5+t-y-h/2)-h/2+r)
 m=np.uint8(255*np.clip(.5+r-np.hypot(u,v),0,1));a.paste(I.fromarray(img),(l,t),I.fromarray(m))
@cache(None)
def photo(i):return I.open(str(i)+'.jpg').convert('RGB')
def pics(f):
 q=P[f-995];x,y,w,h=q['box'];a=I.new('RGB',(3840,2160),tuple(q['bg']));i=0 if f<1028 else 3 if f<1061 else 5;t=f-[995,0,0,1028,0,1061][i];end={0:1027,3:1060,5:1118}[i];idx=np.arange(f-3,f+4).clip(f-t,end);ww,hh=np.average([P[j-995]['box'][2:] for j in idx],axis=0,weights=[1,2,3,4,3,2,1]);a=I.new('RGB',a.size,{0:(184,230,252),3:(238,59,67),5:(222,179,244)}[i] if f not in (1026,1027,1059,1060) else tuple(q['bg']));w,h={0:(860,645),3:(484,645),5:(604,634)}[i];w*=2;h*=2;b=ImageOps.fit(photo(i),(w,h));u=np.array(b,dtype='f');Y=np.linspace(0,1,h)[:,None,None]
 if i==0:
  k=np.clip(1.35-Y-.046*t,0,1);u=u*(1-k)+k*[136,215,235]
 elif i==3:
  l=np.clip((u[:,:,2:]-75)*1.65,0,205);u=l*[1,.025,.055]+[50,0,21]
 else:
  hsv=cv.cvtColor(np.uint8(u),cv.COLOR_RGB2HSV);hsv[:,:,0]=(hsv[:,:,0]+np.where(hsv[:,:,0]<60,125,0))%180;u=cv.cvtColor(hsv,cv.COLOR_HSV2RGB).astype('f');u+=np.clip(1.55-.032*t-Y,0,1)*[310,260,340]
 b=I.fromarray(np.uint8(np.clip(u,0,255)));fit(a,b.filter(ImageFilter.GaussianBlur(max(0,28-t*1.42))) if i==3 else b,960-ww/2,540-hh/2,ww,hh,ww*.085);return a
@cache(6)
def field(w,h,r):
 y,x=np.ogrid[:h,:w];dx=abs(x.astype('f')+.5-w/2)-w/2+r;dy=abs(y.astype('f')+.5-h/2)-h/2+r;d=np.maximum(0,r-np.hypot(dx.clip(0),dy.clip(0))-np.minimum(0,np.maximum(dx,dy)));return x.astype('f')/w,y.astype('f')/h,d
def glow(w,h,r,t=0,blue=False):
 w*=S;h*=S;r*=S;x,y,d=field(w,h,r);s=np.exp(-d/(w*.063));k=s*(y**4+.45*np.exp(-((x-t)**2+(y-.92)**2)*6)+(.32 if h<=w else 0));return I.fromarray(np.uint8(np.clip(k[:,:,None]*([94,147,253] if blue else [108,215,207])+([21,21,28] if blue else [8,30,30]),0,255)))
def star(a,x,y,r,col=W,n=4):
 pts=[((x+sin(i*pi/n)*r*(.46 if i%2 else 1))*S,(y-cos(i*pi/n)*r*(.46 if i%2 else 1))*S) for i in range(2*n)]
 ImageDraw.Draw(a).polygon(pts,col)
@cache(None)
def makecard(i):
 global S
 S=3;b=card(i);S=2;return b
def card(i):
 w,h=[(200,200),(392,250),(328,304),(480,480),(520,672),(576,802),(454,928)][i];r=[100,125,60,240,75,90,75][i];a=glow(w,h,r,.74,True);d=ImageDraw.Draw(a)
 if i==0:star(a,100,100,36)
 if i==1:mid(a,125,'Create',60)
 if i==2:star(a,48,55,20);text(a,32,105,'Suggestion',20);text(a,32,190,'Create a packing',36);text(a,32,237,'list for tonight',36)
 if i==3:
  def pt(j,r):return ((240+r*sin(j*pi/30))*S,(240-r*cos(j*pi/30))*S)
  for j in range(60):
   d.line([pt(j,198),pt(j,212)],'#575463' if j%5==0 else '#292735',24 if j%5==0 else 6)
   if not j%5:text(a,*[v/S for v in pt(j,228)],f'{j:02}',18,'#babacc','mm')
  for j,r1 in [(50,132),(10,177)]:d.line([(720,720),pt(j,r1)],W,54);d.line([(720,720),pt(j,r1)],'#131221',24)
  rr(a,218,218,44,44,22,W);rr(a,230,230,20,20,10,'#464658');d.line([(720,720),pt(25,225)],'#777781',6)
  for j in range(-2,3):k=26-10*abs(j);rr(a,237+j*12,384-k,6,2*k,3,W)
 if i==4:paste(a,ImageOps.fit(photo(1),(1368,972)),32,32,50);text(a,32,437,'Northern lights',48);text(a,32,498,'viewing map',48);text(a,32,602,'Suggestion',23)
 if i==5:
  d.arc((180,225,300,345),3,258,W,7);d.arc((220,165,360,305),90,180,W,7);star(a,87,79,5,W,4);star(a,98,88,3);text(a,508,94,'⋮',34);text(a,49,191,'Packing list',50)
  for j,s in enumerate(['Base Layers','Hiking Boots','Camera','Water Bottle','Snacks','Eye Protection','Sleeping Bag','Batteries']):
   y=294+63*j;col=(235,239,255) if j<4 else (178-32*(j-4),)*3;rr(a,52,y-15,30,30,15,None,col);text(a,103,y,s,36,col)
   if j in [0,2]:star(a,508,y,19,W,5)
 if i==6:
  rr(a,126,172,307,74,37,'#22232b');text(a,151,198,'Where’s the best place to view',17);text(a,151,220,'the northern lights in Alaska?',17);m=ImageOps.fit(photo(0),(894,1188));m=ImageOps.colorize(ImageOps.grayscale(m),'#10132d','#465475');paste(a,m,23,266,28);d.line([(240,1980),(321,1746),(597,1350),(795,801)],'#717589',2);text(a,160,385,'Wiseman',12);text(a,152,534,'Coldfoot',12);rr(a,183,435,21,23,11,'#ff7685');rr(a,189,441,9,9,5,B)
 return a,r
def grid(f):
 a=I.new('RGB',(3840,2160));d=ImageDraw.Draw(a)
 if f<1216:
  i,start,end,w0,w1=(1,1119,1154,278,448) if f<1154 else (3,1154,1187,398,554) if f<1187 else (5,1187,1216,541,581);b,r=makecard(i);t=(f-start)/(end-start-1);w=w0+(w1-w0)*(.95*t+.05*t*t)+(74*max(0,(f-1206)/9)**2 if i==5 else 0);h=w*b.height/b.width;y=540-h/2;x=960-w/2+(max(0,f-1206)**2 if i==5 else 0)
  k=ease((f-start)/15);b=I.blend(I.new('RGB',b.size,'#14141b'),b,.08+.92*k)
  if i==5:
   al=np.clip((f-1186-np.arange(b.height,dtype='f')/180)/11,0,1);al=al*al*(3-2*al)
   b=I.fromarray(np.uint8(21+(np.asarray(b).astype('f')-21)*al[:,None,None]))
  if i==5 and f>1210:b=b.point(lambda v:v*(1-.45*((f-1210)/5)**2))
  for u in (x,x+w):d.line((2*u,0,2*u,2160),'#262626',1)
  for v in (y,y+h):d.line((0,2*v,3840,2*v),'#262626',1)
  fit(a,b,x,y,w,h,r*w*3/b.width);return a
 for i,(x,w,h) in enumerate([(48,60,60),(132,128,80),(286,164,152),(476,204,204),(704,260,336),(989,378,524),(1393,454,928)]):
  x-=146*exp(-(f-1216)/10);y=1018-h;k=ease((f-1216-(6-i)*2+2)/17);b,r=makecard(i)
  for u in (x,x+w):d.line((2*u,0,2*u,2160),'#262626')
  for v in (y,1018):d.line((0,2*v,3840,2*v),'#262626')
  fit(a,b.point(lambda v:v*k),x,y,w,h,r*w*3/b.width)
 return a
def pills(f):
 a=I.new('RGB',(3840,2160),(1,13,17));t=(f-1284)/65
 for x,y,w,h in D[str(f)]:
  if f<1350:
   u,v,d=field(w*2,h*2,min(w,h));k=np.exp(-d/110-((u-t)**2+(v-.5-.5*cos(2*pi*t))**2)*3);b=I.fromarray(np.uint8(k[:,:,None]*[0,35,68]+[12,197,163]));paste(a,b,x,y,h//2)
   if t>.45:
    u=np.linspace(0,1,3840);s=I.fromarray(np.uint8(np.tile(np.clip((u-.5)*4,0,1)*sat((t-.45)*3)*255,(2160,1))));a=I.composite(a.filter(ImageFilter.GaussianBlur(38)),a,s)
  else:
   if y==0 and h<w*.83:y=h-w;h=w
   if y+h>=1079:h=max(h,int(w*.49))
   k=sat((w/h-1)*1.35);rr(a,x,y,w,h,h//2,(11,round(196+28*k),round(161+80*k)))
 return a
# WALL
@cache(None)
def icon(k,s):
 from io import BytesIO
 data=sp.check_output(['convert','-background','none','-density','1440',k+'.svg','png:-'])
 return I.open(BytesIO(data)).convert('RGBA').getchannel('A').resize((s,s),I.Resampling.LANCZOS)
def ico(a,k,x,y,s,col=W):x*=S;y*=S;s*=S;a.paste(col,(int(x-s/2),int(y-s/2),int(x-s/2)+s,int(y-s/2)+s),icon(k,s))
def dock(a,y):
 for j,k in enumerate(['call','chat','','photo_camera']):
  x=58+j*100;rr(a,x-31,y-31,62,62,31,'#4aa996')
  if k:ico(a,k,x,y,36,B)
  else:
   rr(a,x-16,y-16,32,32,16,B);rr(a,x-8,y-8,16,16,8,G);rr(a,x-6,y-6,12,12,6,B)
   for i in range(3):ImageDraw.Draw(a).line(tuple(S*v for v in (x+8*cos(i*2*pi/3),y+8*sin(i*2*pi/3),x+17*cos(i*2*pi/3-1),y+17*sin(i*2*pi/3-1))),G,S*2)
def note(t):
 a=glow(800,400,73,t);a=a.filter(ImageFilter.GaussianBlur(9*S));rr(a,54,62,80,80,40,'white');star(a,94,102,26,'#6287ec');rr(a,675,70,66,66,33,'#ffdb00');ImageDraw.Draw(a).line([(S*x,S*y) for x,y in [(685,122),(729,79),(690,79),(729,79),(729,121)]],B,8*S);text(a,166,83,'Preparing your trip in Expedia',30,W,'lm',600);text(a,166,128,'Searching for snowshoe guides',28);text(a,166,168,'in Fairbanks...',28);rr(a,55,248,690,3,1,'#637472');rr(a,55+int(247*t),243,443,12,6,'#9cacaa')
 for j,s in enumerate(('Stop task','View progress')):rr(a,54+j*363,291,330,80,40,None,'#557470');text(a,219+j*363,331,s,29,G,'mm')
 return a
@cache(None)
def base(i):
 x,y,d=field(416*S,928*S,59*S);v=np.exp(-d/(36*S));a=I.fromarray(np.uint8([3,17,28]+v[:,:,None]*[4,68,65]+(y*x**4)[:,:,None]*[5,73,48]))
 if i==0:a=I.new('RGB',(416*S,928*S),'#132c27');rr(a,149,740,118,57,28,None,'#395451');mid(a,769,'Add now',15)
 elif i==1:
  a=I.new('RGB',(416*S,928*S),'#062d25');paste(a,ImageOps.fit(photo(3),(42*S,42*S)),49,65,21);text(a,104,86,'Angana Ghosh',19);ico(a,'call',349,86,23);text(a,386,86,'⋮',24)
  for j,(s,w) in enumerate([('Packing! How cold will it be?',246),('Pack base layers and your heavy coat for sure.',390),('Brrr want to shop for gear together?',307),('⊕   RCS Message',336)]):
   yy=[268,336,433,503][j];rr(a,10,yy,w,80 if j==1 else 56,26,'#12c7a6' if j==1 else B);text(a,27,yy+26,s,16,B if j==1 else W)
  text(a,26,391,'Seems like the lights peak at 2AM',16,B);rr(a,354,504,56,56,28,G);ico(a,'send',382,532,26,B)
  for j,row in enumerate(['qwertyuiop','asdfghjkl','↑zxcvbnm⌫','?123 , ☺      . ↵'.split(' ')]):
   for k,ch in enumerate(row):
    xx=208+(k-len(row)/2)*41;rr(a,xx,626+63*j,37,53,6,'#133c37');text(a,xx+18,652+63*j,ch,17,W,'mm')
  rr(a,117,815,175,53,6,'#143932');rr(a,8,589,400,4,2,G)
 else:
  dock(a,760);rr(a,24,827,368,48,24,B);text(a,44,850,'G',29,G,'lm',700);ico(a,'mic',355,850,21,G)
 for x0 in (0,):
  text(a,30,32,'9:30',15);rr(a,193,14,30,30,15,'black');rr(a,366,26,24,12,4,W);rr(a,153,911,110,4,2,W)
  for k in range(4):rr(a,320+6*k,33-k*3,4,5+k*3,1,W)
 return a
def center(f):
 a=base(0).copy();p=round(np.interp(f,[1537,1560,1601,1602,1640,1667],[14,20,30,43,51,58]));mid(a,139,'Crafting your',32);mid(a,180,'itinerary...',32);mid(a,237,str(p)+'% complete',24,'#bdc8c6');z=(f-1537)*.1;yy,xx=np.mgrid[-120*S:120*S,-120*S:120*S].astype('f')/S;ang=np.arctan2(yy,xx);l=np.hypot(xx,yy);k=sat((f-1602)/22);r=82+(6+7*k)*np.cos(4*ang-1.55*z)+3*cos(z)*np.cos(3*ang+z) if f>=1602 else 84-9*ease((f-1537)/19)*np.cos(4*ang-1.36*z)+4*sat((1554-f)/17)*np.cos(11*ang+z);d=r-l;b=I.fromarray(np.uint8(np.clip([19,44,39]+np.clip(.5+d[:,:,None]/5,0,1)*[0,164,134]+(np.exp(-abs(d)/6)*(.6+.4*np.sin(ang+z))+np.exp(-l*l/3200))[:,:,None]*[36,43,51],0,255)));paste(a,b,88,340 if f>=1602 else 290);return a
def wall(a,f):
 global S
 S=4
 wide=f>=1602;s=f-(1602 if wide else 1537)
 w=456+58*exp(-s/8)-.48*s if wide else 746+77*exp(-s/6)-1.28*s
 h=w*928/416;pitch=w*1.18;cy=540 if wide else 540-.65*s;y=cy-h/2
 def put(b,x,y):
  global S
  S=2;rr(a,x-w/2-14,y-14,w+28,h+28,round(.15*w),'#010708','#29534c');fit(a,b,x-w/2,y,w,h,w*.14);S=4
 for j in range(-2,3):
  x=960+j*pitch
  if j==0:put(center(f),x,y if wide else 225-h*139/928);continue
  b=base(1 if j in (1,-2) else 2).copy()
  if wide:
   if j==-1:
    t=ease((f-1611)/32);panel=note(t);shade=np.linspace(0,1,400*S)[:,None,None]**4
    panel=I.fromarray(np.uint8(np.asarray(panel)*(1-.73*shade)));fit(b,panel,18,60-330*(1-t),380,190,32)
   if j==2:text(b,35,548,'I’m on it. I’ll let you know',20)
   put(b,x,y)
  elif abs(j)==1:
   top=base(2).copy();put(top,x,cy-40-h);put(b,x,cy+40)
 S=2;return a
def scene(f):
 global S
 if f<1119:return pics(f)
 if f<1284:return grid(f)
 if f<1415:return pills(f)
 a=I.new('RGB',(3840,2160),(4,8,12))
 if f>=1537:return wall(a,f)
 d=ImageDraw.Draw(a)
 for i in range(-60,61):
  for j in range(36):
   x=i*18;y=540+420*sin(x*.004+f*.042)+j*9;u=int((75 if f<1471 else 31)*abs(i/60)**2*sin(j*pi/36));d.ellipse((1920+2*x,2*y,1924+2*x,2*y+4),(5,8+u,12+u))
 if f<1471:
  n=f-1415;t=ease(n/55);y=688+t*140;b=glow(1036,1320,146,t)
  S=5;docklayer=I.new('RGB',(2080,500),B);dock(docklayer,50);m=I.new('L',docklayer.size)
  for i in range(4):rr(m,27+i*100,19,62,62,31,255)
  S=2;b.paste(docklayer.resize((1992,480)),(40,1560),m.resize((1992,480)))
  w=round(850-524*exp(-n/4));scale=w/848;alpha=.12+.88*(1-exp(-n/5))
  # Signed distance to capsule; glow moves independently of the circular mic.
  yy,xx=np.ogrid[-125:125:.5,-w/2-20:w/2+20:.5];xx=xx.astype('f');yy=yy.astype('f')
  dist=103-np.hypot(np.maximum(abs(xx)-w/2+103,0),yy)
  edge=np.exp(-abs(dist)/18)*np.clip(.45-yy/170,0,1)*(.93*exp(-n/8)+.04)
  rad=np.hypot(xx-186*scale,yy);light=np.clip((65*scale-rad)/(3+np.maximum(0,48-yy)*.55),0,1)*alpha
  rgb=np.array([6,41,37],'f')+edge[:,:,None]*np.float32([103,177,175])+light[:,:,None]*np.float32([27,85,73])
  bar=I.fromarray(np.uint8(rgb));cx=w+40;cy=250
  # All foreground ink shares one isotropic scale.
  S=2;ink=I.new('L',(1696,412));text(ink,175,103,'Ask Gemini',49,255);rr(ink,73,102,50,2,1,255);rr(ink,97,78,2,50,1,255)
  dr=ImageDraw.Draw(ink);dr.rounded_rectangle((1208,161,1232,216),12,outline=255,width=5);dr.arc((1195,183,1245,231),0,180,255,5);rr(ink,609,115,2,10,1,255)
  for j,h in enumerate([11,23,8]):rr(ink,714+j*15,103-h,3,h*2,1,255)
  ink=ink.resize((2*w,round(412*scale)),I.Resampling.LANCZOS);bar.paste('#d2e7e3',(40,cy-ink.height//2,40+ink.width,cy-ink.height//2+ink.height),ink.point(lambda v:v*alpha*.88))
  b.paste(bar,(1036-cx,1972),I.fromarray(np.uint8(np.clip(.5+dist/22,0,1)*255)));rr(b,382,1276,272,10,5,W);rr(a,412,y-1348,1096,1376,171,'#010608','#26514e');fit(a,b,442,y-1320,1036,1320,146)
 elif f<1504:
  t=(f-1471)/33;w=698+175*t;S=3;panel=note(t);S=2;fit(a,panel,960-w/2,540-w/4,w,w/2,73)
 else:
  t=ease((f-1504)/32);w=643-124*t;S=3;b=glow(560,560,280,t);y=round(114-168*t);rr(b,15,y,483,227,50,'#0a2a25');text(b,57,y+32,'Awesome. I called',37);text(b,57,y+79,'and made us a',37);text(b,57,y+126,'reservation. I’ll see',37);text(b,57,y+173,'you then!',37);paste(b,glow(510,183,55,t),25,y+250,55);star(b,98,y+343,22);text(b,148,y+295,'Add flight to',39);text(b,148,y+341,'Fairbanks (FAI)',39);text(b,148,y+390,'Sun 11:30AM',34);rr(b,540,245,12,36,6,W)
  for i,s in enumerate(['mood','mic','keyboard']):ico(b,s,165+i*115,y+520,46,G)
  S=2;fit(a,b,960-w/2,540-w/2,w,w,w//2)
 return a
if __name__=='__main__':
 if len(sys.argv)>1:
  L=[np.asarray(scene(f).resize((320,180))) for f in [1022,1056,1114,1145,1174,1208,1275,1333,1396,1450,1489,1520,1560,1610,1667]];I.fromarray(np.vstack([np.hstack(L[i:i+3]) for i in range(0,15,3)])).save('test.jpg');sys.exit()
 p=sp.Popen('ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 3840x2160 -r 60 -i - -an -vf scale=out_color_matrix=bt709:out_range=tv -pix_fmt yuv420p -c:v libx264 -preset veryfast -g 60 -video_track_timescale 15360 -crf 13 -threads 3 -colorspace bt709 -color_trc bt709 -color_primaries bt709 devices4k.mp4'.split(),stdin=sp.PIPE)
 for f in range(995,1668):p.stdin.write(np.asarray(scene(f)))
 p.stdin.close();assert not p.wait()
