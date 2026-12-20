"""Light racing along the search capsule, chromatic G, pinwheel and logo cadence."""
from ink import *
import json
from pathlib import Path
tracks={int(i):r for i,r in json.loads(Path('tracks.json').read_text()).items()}
B=(63,138,251);R=(235,45,63);Y=(249,218,13);G=(25,212,96);P=(224,74,190);V=(143,104,248);C=(29,180,181)
@lru_cache(None)
def lut(colors):return ramp(np.linspace(0,360,3601),*colors)
def spectrum(a,colors=(0,B,17,B,43,V,57,P,85,R,110,R,145,(249,129,31),163,Y,184,Y,211,(182,240,44),239,(66,224,89),260,G,276,G,311,C,344,B,360,B)):
 return lut(colors)[(a*10).astype('i')%3600]
def xy(w,h=None):
 if h is None:h=w
 return np.arange(w,dtype='f')[None,:]-(w-1)/2,np.arange(h,dtype='f')[:,None]-(h-1)/2
def soft(im,r):
 if r<.45:return im
 if r<3:return cv.GaussianBlur(im,(0,0),r)
 s=max(1,round(r/2.4));return cv.resize(cv.GaussianBlur(cv.resize(im,None,fx=1/s,fy=1/s,interpolation=cv.INTER_AREA),(0,0),r/s),(im.shape[1],im.shape[0]),interpolation=cv.INTER_CUBIC)
def disk(im,x,y,r,col,op=1):
 x,y,r=x*2,y*2,r*2
 if r<=.2:return
 n=math.ceil(2*r)+4;X,Z=xy(n);a=sat(r+.5-np.hypot(X+round(x-n/2)-(x-n/2),Z+round(y-n/2)-(y-n/2)));over(im,x-n/2,y-n/2,a*op,col)
@lru_cache(None)
def lightgrid():
 X,Z=xy(2880,1120);X*=.5;Z*=.5;u=abs(X)-430;d=np.hypot(np.maximum(0,u),Z)-90
 t=np.sign(Z)*(np.maximum(0,X+430)+90*np.arctan2(abs(Z),np.maximum(0,-X-430)))
 t=np.where(X>430,np.sign(Z)*(860+45*np.pi+90*np.arctan2(X-430,abs(Z))),t)
 core=.57*np.exp(-abs(d)/6)+.32*np.exp(-abs(d)/27)+.17*np.exp(-abs(d)/59);core*=sm((d+4)/5)*.89+.11
 return (t+1340).astype('i'),core,.22*np.exp(-abs(d)/55)*sm((d+2)/4)

def entry(f):
 x,z=xy(W,H);x*=.125;z*=.125;pos=k(f,0,360,20,47,28,-85,50,-335,85,-640);dx=x-pos
 col=ramp(dx,-480,(5,4,17),-200,(50,114,250),-87,(22,223,108),0,(252,204,8),85,(249,42,64),165,(140,66,191),255,(63,122,245),570,(14,6,30))
 q=np.exp((z-135)/(55+step(f,28,75)*13))*k(f,0,0,16,.73,32,.7,46,.45,70,.18,125,.028,261,0)
 im=np.empty((H,W,3),'u1');np.multiply(col,q[...,None],out=im,casting='unsafe')
 if f<54:return im
 ix,core,halo=lightgrid();lead=k(f,54,865,73,306,88,-111,99,-238,122,-655,160,-704,220,-871,245,-1112,261,-1420);tail=k(f,54,895,75,955,89,1030,101,1060,131,960,184,794,229,520,254,152,261,56)
 phase=k(f,54,1230,80,1046,91,748,101,337,127,48,176,-28,220,-90,246,-225,261,-432)
 v=np.arange(-1340,1341,dtype='f');c=ramp(v-phase,-940,(44,111,243),-434,(73,151,250),-240,(67,161,252),-114,(30,188,154),0,(198,212,33),94,(241,97,51),203,(225,81,132),430,(116,99,235),763,(69,135,220));c*= (sm((v-lead)/min(400,max(95,(tail-lead)*.47)))*sm((tail-v)/min(450,max(90,(tail-lead)*.43)))*step(f,54,70))[:,None]
 amp=core+halo*(step(f,76,155)*(1-step(f,168,244)));window=im[520:1640,480:3360]
 window[:]=np.clip(window+c[ix]*amp[...,None],0,255)
 if f>96:
  u=step(f,96,127);diskcol=(224,226,235);box(im,520,538,46,4,2,diskcol,op=u);box(im,541,517,4,46,2,diskcol,op=u)
  text(im,'Ask anything',617,522,257,42,(245,245,249),400,-.014,step(f,97,136),8*(1-step(f,106,139)),(586+405*step(f,95,133),110))
 return im

def macro(f):
 x,y=xy(W,H);x*=.5;y*=.5
 if f<292:
  # Push into the arc as the light sweeps around its edge.
  cx=606-(f-262)*.65;cy=640;r=np.hypot(x-cx,y-cy);u=np.degrees(np.arctan2(y-cy,x-cx))+132
  outer=k(f,262,1226,271,1268,282,1310,291,1340);inner=k(f,262,792,270,766,291,754)
  d=np.maximum(r-outer,inner-r);a=sat(.5-d*1.65)*sm((u+k(f,262,3,266,26,273,56,291,85))/20)
  blur=sm((k(f,262,34,268,12,280,-1,291,-5)-u)/29)
  t=k(f,262,-21,266,1,271,111,276,146,282,212,291,256)+u*.60+np.exp(-((r-outer+240)/151)**2)*22
 else:
  # Ease to a stop rather than holding a still mask while the hue changes.
  end=k(f,292,-275,296,-414,300,-505,304,-561,310,-616,322,-663)
  right=k(f,292,529,296,586,300,616,307,644,316,660,322,662)
  h=k(f,292,207,296,226,304,245,312,257,322,262);r=np.hypot(x+835,y+83)
  d=np.maximum(r-(right+837),np.minimum(np.maximum(abs(y-8)-h,end-x),np.maximum(837+right-2*h-r,8-y)))
  blur=sm((end+440-x)/406);a=sat(.5-d*1.65)
  t=k(f,292,-14,296,116,300,232,304,301,307,352,312,397,322,425)+32*np.exp(-((d+h)/170)**2)-.089*np.maximum(y-100,0)
 col=ramp(t,0,G,53,(140,230,50),115,Y,168,(248,142,33),218,R,269,R,319,(236,74,197),356,V,393,(56,134,249),600,B)
 base=(255-(255-col)*a[...,None]).astype('u1');blurred=soft(base,172)
 return (base+(blurred.astype('f')-base)*blur[...,None]).astype('u1')

def google(im,f):
 t=f if f<1000 else min(380,323+f-2780);
 # Fit the diameter, not the quantized measured bounds. Fixed even canvas prevents alternating center phases.
 if f>=2780:d=236+34*math.exp(-(f-2780)/13.4)*(1-step(f,2826,2850))
 else:d=k(f,*[a for i in (323,326,331,337,344,351,366,380,383,385,387,390,393,396,400,406,412,418,424,433,440,444,447,450,452,454) for a in (i,tracks[i][1][3])])
 n=2*math.ceil(d+6);X,Z=xy(n);rad=d
 m=step(t,386,390);X=X-.022*rad*(1-m);r=np.hypot(X,Z);a=np.degrees(np.arctan2(Z,X))
 inner=rad*(.60-.083*step(t,390,399))
 if t<390:
  # The open arc and the crossbar share a contour but not a color mask.
  # Compress the right shoulder gently rather than clipping it to a vertical line.
  outer=np.hypot(X+np.maximum(X,0)*.046*(1-m),Z)
  tip=math.radians(k(t,323,48,385,48,387,45,388,38,389,26,390,7))
  top=rad*k(t,323,-.184,384,-.184,388,-.16,389,-.124,390,-.10)
  arc=sat(.5+np.minimum(r-inner,np.maximum(Z-top,-Z*math.cos(tip)-X*math.sin(tip))))
  lead=rad*k(t,323,.25,331,.14,344,.04,361,0,381,0,385,.04,387,.14,388,.26,389,.43,390,.6)
  bottom=rad*k(t,323,.205,385,.205,389,.25);bar=sat(.5+np.minimum(X-lead,np.minimum(Z-top,bottom-Z)))
  blur=rad*k(t,323,.096,335,.068,350,.044,363,0,381,0,385,.061,387,.095,389,.03,390,0)
  if blur:bar=bar+(soft(bar,blur)-bar)*sm((lead+rad*.47-X)/(rad*.42))
  alpha=sat(.5+rad-outer)*np.maximum(arc,bar)
  # Extend the color of the arm only along the arm. Never paint a second ring.
  sweep=k(t,323,240,324,210,328,150,332,120,335,107,340,92,348,75,360,41,378,0,384,0,389,26)
  early=spectrum(a-sweep,(0,B,30,(33,171,197),60,(27,205,126),90,(114,222,46),123,(240,220,21),175,(239,55,66),210,(234,58,91),245,(203,76,154),278,(125,112,231),315,(63,139,248),360,B))
  settled=spectrum(a-k(t,344,37,360,17,378,0,384,0,389,27),(0,(56,134,249),27,(56,134,249),60,(27,185,162),90,(33,208,101),120,(60,212,72),153,(201,214,14),186,(249,216,20),210,(250,182,23),242,(239,58,61),270,(237,53,74),315,(238,55,85),360,(56,134,249)))
  col=early+(settled-early)*step(t,331,356)
  arm=ramp(t,323,(238,219,21),326,(249,143,32),328,(242,76,70),332,(236,64,143),335,(227,70,176),340,(176,91,202),345,(94,119,229),351,(56,134,249))
  # Color the feathered leading edge as well, stopping in the white gap below the tip.
  join=sm((X+rad*.36)/(.26*rad))*sm((bottom+rad*.28-Z)/(.28*rad))
  weight=join*sm((Z-top+.15*rad)/(.145*rad))
  col+=(arm-col)*weight[...,None]
 else:
  alpha=sat(rad+.5-r)*sat(.5+r-inner)
  p=k(t,390,24,396,139,401,225,408,285,414,318,420,339,430,357,444,367,454,370);col=spectrum(a-p)
 over(im,W/2-n/2,H/2-n/2,alpha,col)
 if 406<=f<=454:orbit(im,f)

# Keep each satellite on its own path even where two silhouettes touch.
# Angle keys are unwrapped. The shutter follows the local tangent and the radial pull.
paths=[
 (407,B,(-106,-81,-53,-38,-28,-21,-15,-11,-10)),
 (409,R,(11,33,60,73,83,93,99,103,104)),
 (411,Y,(112,133,158,172,182,191,197,200,202)),
 (413,(78,224,87),(-182,-160,-133,-121,-111,-101,-95,-91,-90)),
 (414,(157,150,250),(-93,-62,-29,-12,1,14,21,26,27)),
 (414,(236,73,166),(-17,13,42,53,59,66,70,73,74)),
 (417,(230,255,103),(109,137,171,190,202,212,219,224,225)),
 (418,(73,230,243),(-178,-144,-110,-94,-80,-66,-57,-51,-49)),
 (418,(239,77,141),(-24,4,32,45,49,55,59,62,63)),
 (419,(46,226,142),(-183,-154,-124,-105,-91,-77,-68,-63,-62)),
 (420,(251,244,41),(103,126,158,179,192,202,209,214,215)),
 (422,(104,120,249),(-120,-88,-55,-38,-24,-11,-5,-1,0))]
def orbit(im,f):
 def radius(t):return k(t,406,372,411,383,417,400,425,415,437,425,445,426,449,408,451,383,453,345,455,291)
 for j,(birth,c,angles) in enumerate(paths):
  if f<birth:continue
  keys=tuple(v for pair in zip((407,411,417,421,425,431,437,445,454),angles) for v in pair)
  def at(t):
   a=math.radians(k(t,*keys));return np.array([960,540])+radius(t)*np.array([math.cos(a),math.sin(a)])
  p=at(f);dx,dy=(at(f+.5)-at(f-.5))*.94;length=math.hypot(dx,dy);r=(34 if j<4 else 19)*(1-.18*step(f,445,455))*step(f,birth-1.6,birth+1)
  p*=2;r*=2;dx*=2;dy*=2;length*=2
  n=math.ceil(2*r+length+12);x,y=np.rint(p-n/2).astype(int);X,Z=xy(n);X=X+x+n/2-p[0];Z=Z+y+n/2-p[1]
  mask=sum(sm((r+2.1-np.hypot(X-u*dx,Z-u*dy))/4.2) for u in np.linspace(-.5,.5,11))/11
  over(im,x,y,mask,c)

def close_dots(im,f):
 start=next(i for i in (548,517,488,455) if f>=i);q=f-start;direction=1 if start in (455,517) else -1
 top=k(f,455,834,457,783,460,750,466,743,478,735,488,732,517,724,548,721,576,720)
 radius=k(f,455,770,460,825,480,780,517,752,548,729,576,717);X,Z=xy(W,860);X*=.5;Z=Z*.5+865-top-radius;d=np.hypot(X,Z)-radius
 swatches={455:('1ad06c 1ad06e 17bca7 3698e9 6a99f9','d1e627 81ed4c 2bd661 19ce6f 18b2c5'),488:('2886ee 6863f0 e82571 e9142a e9142a','ca5ee2 ee3d7c ea2d3d ef4838 f17a26'),517:('258af0 408af7 a356f1 e93189 eb2a35','15bab0 28a6d7 3f8dfa 7871fb db58d9'),548:('1dc0a0 3fda59 d4e625 f6e016 efe21a','5ee552 b5ea37 f9dc12 f9ca0d f2901d')}
 a,b=[np.array([list(bytes.fromhex(c)) for c in s.split()]) for s in swatches[start]];colors=a+(b-a)*(q/32)**.68
 col=ramp(np.degrees(np.arctan2(X,-Z)),*[v for pair in zip([-33,-15.4,0,15.4,33],colors) for v in pair]);over(im,0,1300,sat(.5-2*d),col)
 # Separate depth planes: satellites emerge from behind the focal dot.
 near,far,c1,c2={
  455:((0,-160,7,30,13,175,21,287,32,357),(0,253,5,360,13,461,21,519,32,557),(46,226,140),(73,230,243)),
  488:((0,89,4,195,8,259,12,301,20,351,28,376),(0,438,4,471,12,512,20,538,28,550),(239,76,139),(236,73,166)),
  517:((0,-100,6,5,13,124,17,170,22,215,30,260),(0,229,4,314,8,374,13,430,22,491,30,522),(102,119,249),(157,150,250)),
  548:((0,-32,6,91,10,149,15,197,22,240,28,262),(0,84,2,145,6,225,10,278,15,324,22,371,28,396),(250,244,39),(217,255,87))}[start]
 x=k(f,455,970,460,970,487,958,488,946,516,957,517,960,547,956,548,947,576,956);y=k(f,455,526,457,507,464,492,472,489,576,498)
 r=k(f,455,171,456,147,460,115,464,104,474,98,487,96,488,124,494,110,500,99,516,93,517,111,525,99,535,93,547,91,548,116,554,103,562,93,576,90)
 # Blur the arc and dots on independent white planes. Leave over four sigma
 # of clear space beyond each silhouette so no horizontal crop cuts the halo.
 blur=31*max(0,1-q/30)**1.32
 dots=np.full_like(im,255) if blur>1 else im
 for path0,col0 in [(far,c2),(near,c1)]:
  dx=k(q,*path0);disk(dots,x+direction*dx,y+.00060*dx*dx+7,47-7*step(f,455,548),col0,step(dx,0,75))
 disk(dots,x,y,r,tracks[f][1][4:])
 if blur>1:
  weight=sm((np.arange(W,dtype='f')*.5-960)*direction/430+.48)[None,:,None]
  for plane,amount in [(dots[400:1620],.28),(im[1080:],1)]:
   sigma=blur*amount*2;s=max(1,round(sigma/2.4))
   # Explicit sizes keep resampling centered as the blur radius changes.
   small=cv.resize(plane,(round(W/s),round(len(plane)/s)),interpolation=cv.INTER_AREA)
   smear=cv.resize(cv.GaussianBlur(small,(0,0),sigma/s),(W,len(plane)),interpolation=cv.INTER_CUBIC)
   plane[:]=np.rint(plane+(smear.astype('f')-plane)*weight)
  cv.multiply(im,dots,dst=im,scale=1/255)

def sparkle(im,x,y,w,angle=0,white=False,blur=0):
 x*=2;y*=2;w*=2;blur*=2
 n=math.ceil(w*.85)*2+6;X,Z=xy(n);X=X+round(x)-x;Z=Z+round(y)-y;rad=np.radians(angle);u=(X*np.cos(rad)+Z*np.sin(rad))*2/w;v=(Z*np.cos(rad)-X*np.sin(rad))*2/w;dist=np.hypot(1.24-abs(u),1.24-abs(v))-1.26;mask=sat(.5+np.minimum(dist,1-np.maximum(abs(u),abs(v)))*w*.5)
 col=255 if white else spectrum(np.degrees(np.arctan2(v,u))-18,(0,B,40,B,86,G,134,Y,176,Y,218,R,259,R,311,B,360,B));
 if blur:mask=soft(mask,blur)
 over(im,x-n/2,y-n/2,mask,col)
@lru_cache(None)
def bounds(name):
 a=vector('brand-'+name,1536)[:,:,3]
 return np.array(cv.boundingRect((a>35).astype('u1')))/1536

def contour(name,n,m,dx,dy,w,h):
 def draw(c):
  c.translate(dx,dy);c.scale(w/100,h/100);c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
  M,L,C=c.move_to,c.line_to,c.curve_to
  if name=='cloud':
   M(28,100);C(-2,100,-10,49,13,35);C(21,-10,69,-12,85,31);C(111,49,101,100,70,100);c.close_path()
   M(28,76);C(11,76,21,43,36,60);L(49,43);C(46,39,41,35,36,33);C(47,16,68,24,70,47);C(85,50,84,76,70,76);c.close_path()
  elif name=='map':
   M(0,39);C(0,17,22,0,50,0);C(78,0,100,17,100,39);C(100,64,66,78,55,98);C(53,101,47,101,45,98);C(34,78,0,64,0,39);c.close_path()
   c.new_sub_path();c.save();c.translate(50,39);c.scale(26,20.4);c.arc(0,0,1,0,math.tau);c.restore()
  elif name=='home':
   M(0,50);C(0,46,1,44,4,41);L(41,4);C(46,-1,54,-1,59,4);L(96,41);C(99,44,100,46,100,50);L(100,88);C(100,95,95,100,88,100);L(12,100);C(5,100,0,95,0,88);c.close_path()
   M(24,76);L(24,54);L(50,27);L(76,54);L(76,76);c.close_path()
  elif name=='fit':
   M(28,37);L(44,8);C(49,-1,16,-7,5,13);C(-4,27,-1,44,11,59);L(32,83);C(35,86,37,86,39,82);C(48,64,57,51,68,38);C(57,57,40,90,41,94);C(42,101,53,102,58,97);L(90,59);C(112,32,95,-1,71,0);C(54,0,45,14,28,37);c.close_path()
  c.fill()
 return path(n,m,draw)[:,:,3].astype('f')/255

def brand(im,name,x,y,w,h,blur=0):
 if name=='gemini':
  n=math.ceil(w)+4;U,Z=xy(n*2);u=U/w;v=Z/w
  # Rounded tangent tips, with overlapping light fields rather than angular colour seams.
  tip=np.maximum(abs(u),abs(v));across=np.minimum(abs(u),abs(v))
  radius=math.hypot(1.24,.284);dist=np.hypot(1.24-abs(u),1.24-abs(v))-(radius-.044)
  mask=sat(.5+w*np.where(tip>.956-.284*.044/radius,.044-np.hypot(tip-.956,across),dist))
  col=ramp(u+.22*v,-1,Y,-.42,Y,-.13,G,.23,B,1,B)
  col+=(R-col)*sm((-.83*v-u*.53+.045)/.4)[...,None]*sm((u+.9)/.6)[...,None]
  over(im,2*x-n,2*y-n,mask,col);return
 x*=2;y*=2;w*=2;h*=2;blur*=2
 n=math.ceil(w/2)*2+6;m=math.ceil(h/2)*2+6
 if name in ['map','home','photos','wallet','fit','cloud']:
  X,Z=xy(n,m);u=X/w*2;v=Z/h*2;col=spectrum(np.degrees(np.arctan2(v,u))-5,(0,B,48,G,124,G,171,Y,229,R,265,R,305,V,360,B));s=min(n,m)/2
  if name=='map':
   z=(v+.22)*1.28;col=spectrum(np.degrees(np.arctan2(z,u)),(0,B,51,G,115,G,168,(168,236,49),192,Y,253,R,310,V,360,B))
  elif name=='home':
   col=spectrum(np.degrees(np.arctan2(v,u)),(0,B,45,G,93,G,160,Y,221,R,259,R,290,V,325,B,360,B))
  elif name=='photos':
   d=np.full_like(col[:,:,0],-1)
   for i,c in enumerate([B,R,Y,G]):
    a=np.minimum(.5-np.hypot(u-.5,v),v);tone=ramp(v,0,[(120,149,252),(242,115,190),(255,213,21),(49,181,151)][i],.42,c);col[a>=-.002]=np.broadcast_to(tone,col.shape)[a>=-.002];d=np.maximum(d,a);u,v=-v,u
  elif name=='wallet':
   d=-sdf(u+1,v+1,2,2,.36);col=ramp(v,-1,G,-.71,G,-.70,Y,-.413,Y,-.405,R,1,R)
   seam=v-.155*np.sin(2.85*u+.12);blue=ramp(seam,-.06,(138,136,253),.21,B,.9,B);col=col+(blue-col)*sat((seam+.018)*s+.5)[...,None]
  elif name=='fit':
   col=ramp(u-.1*v,-.5,B,.14,B,.57,G,.89,Y);right=ramp(u-v,.0,R,.4,R,1.46,Y);col+=(right-col)*sm((u+.51*v-.24)/.15)[...,None]
  else:
   z=v*.789;col=spectrum(np.degrees(np.arctan2(z,u)),(0,(249,153,29),30,Y,62,G,108,B,206,B,210,R,285,R,360,(249,153,29)))
  al=sat(d*s+.5) if name in ('wallet','photos') else contour(name,n,m,(n-w)/2,(m-h)/2,w,h);data=np.dstack((col*al[:,:,None],255*al)).astype('u1')
 else:
  bx,by,bw,bh=bounds(name);sx=w/bw;sy=h/bh
  left=math.floor(x-w/2)-3;top=math.floor(y-h/2)-3;n+=7;m+=7
  data=paint_svg('brand-'+name,n,m,x-w/2-left-bx*sx,y-h/2-top-by*sy,sx,sy)
  x=left+n/2;y=top+m/2
 pad=int(blur*3)+1;data=cv.copyMakeBorder(data,pad,pad,pad,pad,cv.BORDER_CONSTANT);arr=np.minimum(255,data[:,:,:3].astype('i2')+255-data[:,:,3:4]).astype('u1')
 if blur:
  X,Z=xy(arr.shape[1],arr.shape[0]);q=sm((X/n+Z/m)*1.4+.38)[...,None];arr=(arr*(1-q)+soft(arr,blur)*q).astype('u1')
 over(im,x-n/2-pad,y-m/2-pad,np.ones(arr.shape[:2],'f'),arr)

def marks(f):
 im=blank()
 if f>=2940:return im
 if f<2542:
  u=step(f,2525,2541);ys=np.linspace(0,1,H,dtype='f')[:,None]
  im[:]=cv.resize(ramp(ys,0,(122,210,215+25*u),.46,(85-36*u,206,188-55*u),1,(28,211,100)),(W,H))
  right=k(f,2525,585,2526,710,2527,856,2529,1042,2531,1172,2534,1294,2538,1385,2541,1416)
  stop=math.asin((right-960)/550);angles=np.linspace(-1.12,stop,480);cy=k(f,2525,187,2529,217,2538,196,2541,196)
  pts=np.stack((960+550*np.sin(angles),cy+516*np.cos(angles)),1)*2
  sf=cairo.ImageSurface(cairo.FORMAT_A8,W,H);ctx=cairo.Context(sf);ctx.set_line_cap(cairo.LINE_CAP_ROUND);ctx.set_line_width(328)
  for point in pts:ctx.line_to(*point)
  ctx.stroke();sf.flush();c=np.frombuffer(sf.get_data(),'u1').reshape(H,W)
  mask=soft(c,3.6);X,Z=xy(1440);u=1-step(f,2525,2529)
  if u:
   w=sm((610-np.arange(W,dtype='f')/2)/130)*u;mask=mask+(soft(c,76).astype('f')-mask)*w
  over(im,0,0,mask*(1/255),255);over(im,pts[-1,0]-720,pts[-1,1]-720,.76*np.exp(-(X**2+Z**2)/87200),255);return im
 im.fill(255)
 if f>=2780:google(im,f);return im
 cuts=[2542,2573,2588,2621,2647,2666,2679,2690,2700,2708,*range(2715,2780,5)];idx=np.searchsorted(cuts,f,side='right')-1;name='chat cloud gmail map drive gemini docs home calendar sheets meet slides cloud drive chat vids map fit photos keep docs wallet home'.split()[idx];
 lo=cuts[idx];hi=cuts[idx+1] if idx+1<len(cuts) else 2780
 # Every logo has one optical center and aspect ratio. Scale runs *through* the quick cuts.
 # Sizes measured in logical units; the short cuts share one continuous pullback to the G.
 widths=[518,523,478,402,487,508,366,434,448,512,557,502,502,426,452,370,324,402,374,282,244,272,256]
 ratios=[516/432,1.24,476/378,.784,484/450,1,362/498,1,444/440,510/372,545/444,1.04,502/404,426/396,452/378,370/396,324/412,402/352,1,282/360,244/334,272/240,1]
 if f<2720:
  start=[484,477,428,376,441,487,350,418,428,494,535][idx];t=(f-lo)/(hi-lo)
  w=start+(widths[idx]-start)*(1-math.exp(-2.15*t))/(1-math.exp(-2.15))
 else:
  def fall(t):return k(t,2716,536,2722,496,2734,453,2746,404,2763,336,2774,286,2780,270)
  w=widths[idx]*fall(f)/fall(lo+2)
 h=w/ratios[idx];y=[557,532,541,540,538,540,539,523,542,540,534,540,530,522,559,540,540,542,540,542,539,540,530][idx]
 brand(im,name,960,y,w,h,(1-step(f,lo,lo+min(15,hi-lo)))*6 if f<2720 else 0);return im

def intro(f):
 if f<262:return entry(f)
 if f<323:return macro(f)
 im=blank();im.fill(255)
 if f<455:google(im,f)
 else:close_dots(im,f)
 return im
