"""Procedural northern lights for UHD: seeded RGB float compositing and a vector treeline."""
from functools import lru_cache
from math import sin,cos,pi
import cv2 as cv, numpy as np, random

def pine(a,x,y,h,w,shade,lean=0,bare=False):
 R=random.Random(int(x*h));r=R.uniform
 def stroke(x,y,u,v,b):cv.line(a,(round(x*2),round(y*2)),(round(u*2),round(v*2)),shade,max(1,round(b*2)),cv.LINE_AA)
 def branch(x,y,l,t,b,d):
  u=x+l*cos(t);v=y+l*sin(t);stroke(x,y,u,v,b)
  if d>0:
   for k in range(1,10):
    q=r(.12,1);branch(x+q*(u-x),y+q*(v-y),l*r(.15,.39)*(1.32-q*.65),t+r(.14,1.35)*(-1)**k,b*.38,d-1)
 for i in range(90):
  u=i/90;j=x+lean*u;k=y+h*u;stroke(j,k,j+lean/90,k+h/90,h*(.001+.016*u)+.55)
  if bare and i%7:continue
  l=w*r(.16,.95)*min(1,u**.62*1.63+.06);t=r(-.61,.3)-(.5 if bare else 0)-.68*(1-u)**8;branch(j,k,l,t if i%2 else pi-t,h*.004,2 if h<200 or bare else 3)

def noise(s,rng,n=7,aspect=1):
 a=np.zeros(s,np.float32)
 for j in range(n):a+=cv.resize(rng.standard_normal((int(4*2**j*aspect),4*2**j),dtype=np.float32),s[::-1],interpolation=cv.INTER_CUBIC)*.67**j
 return a

def byte(a):return np.clip(a,0,255).astype(np.uint8)
@lru_cache(None)
def night(second=False):
 W,H=(2100,1960) if second else (1440,1960);rng=np.random.default_rng(5842);y,x=np.ogrid[:H,:W];x=x.astype('f')/W;y=y.astype('f')/H
 n=noise((H,W),rng);p=noise((H,W),rng,6,4)
 streak=cv.resize(rng.random((2,210),dtype='f'),(W,H),interpolation=cv.INTER_CUBIC)
 def sun(c,s):return np.exp(-((x-c)/s)**2)
 def rgb(r,g,b):return np.float32([r,g,b])
 if second:
  col=rgb(42,57,91)+n[...,None]*rgb(6,5,5)+sun(.3,.38)[...,None]*rgb(8,11,25)
  col+=sun(.68+y*.58+n*.053,.31)[...,None]*rgb(0,91,12)+sun(.69+y*.6+.013*n,.095)[...,None]*rgb(9,43,-9)
 else:
  t=np.clip(y/.66,0,1);col=rgb(5,78,104)+t[...,None]*rgb(21,69,55)+n[...,None]*rgb(2,5,5)
  col+=np.minimum(1,sun(.14,.32)+.34)[...,None]*(.4+t[...,None])*rgb(0,61,1)
  col+=sun(.13+.026*n,.29)[...,None]*rgb(0,25,-63)+sun(.495-.03*n,.158)[...,None]*rgb(31,35,26)
  # Three thin transparent folds above a much broader glow; taper at separate altitudes.
  for i,s,intensity,bottom in ((.42,.069,68,.35),(.375,.153,52,.45),(.325,.016,26,.64),(.47,.034,32,.24),(.265,.021,17,.35),(.31,.006,19,.67)):
   offset=.024*np.sin(y*9+6*i)+.012*n
   z=sun(i+.045+offset-y*.076,s+(.006*n if s>.03 else .002))*np.clip(.91+(bottom-y)*2.65,.06,1)
   col+=z[...,None]*(.73+streak[...,None]*.15+.16*np.cos(14*y[...,None]+7*i))*rgb(-10,intensity,-13)
  col[:,:,1]=col[:,:,1]*.75+17;col[:,:,2]+=np.maximum(col[:,:,1]-105,0)*.82*(1-x);col[:,:,1]-=sun(.55,.12)*18
  clouds=noise((H,W),rng,6,10);vy=.588+.038*x+.005*n+.003*p
  cloud=np.clip((y-vy)*59+clouds*.35,0,1)*np.clip((.762-y+.008*p)*36,0,1)*np.clip(.79+p*.08+.09*clouds,.14,1)
  col=col*(1-cloud[...,None])+cloud[...,None]*(rgb(5,68,66)+np.clip((x-.32)*2,0,1)[...,None]*rgb(55,45,63)+p[...,None]*4)
  water=np.clip((y-.717-.001*n)*92,0,1)
  col=(1-water[...,None])*col+water[...,None]*(np.maximum(0,.99-y[...,None])*rgb(0,231,191)+rgb(1,12,11)+p[...,None]*1.8+sun(.51,.18)[...,None]*rgb(12,13,16))
  col+=np.clip((y-.95)*17,0,.58)[...,None]*sun(.363+.011*clouds,.085)[...,None]*rgb(1,71,24)
  col+=sun(.49-(.758-y)*.312,.002+.138*abs(.758-y))[...,None]*np.exp(-((y-.768)/.049)**2)[...,None]*rgb(90,85,128)*(y<.77)[...,None]
 col+=rng.normal(0,1.68,(H,W))[...,None];a=byte(col)
 def poly(p,color):cv.fillPoly(a,[np.int32(p)*2],color,cv.LINE_AA)
 def ellipse(x,y,u,v,color):cv.ellipse(a,(2*x,2*y),(2*u,2*v),0,0,360,color,-1,cv.LINE_AA)
 for k in range(3100):
  i,j=rng.integers([0,0],[W,int(.55*H)]);a[j:j+2,i:i+2]=byte(a[j:j+2,i:i+2]+rng.random()**4*155)
 if second:
  poly([(0,560),(1060,467),(1060,990),(0,990)],(21,15,20));R=random.Random(45)
  for j in range(43):
   u=R.randint(0,1050);k=round(330-155*np.exp(-((u-784)/144)**2)-100*np.exp(-((u-140)/134)**2)+R.randint(-65,100));pine(a,u,k,640-k,R.randint(32,82),(22+R.randint(-4,4),16,23),R.randint(-68,68),j%5==0)
  pine(a,770,109,540,106,(22,19,21),52);pine(a,1018,25,600,163,(24,17,23),39,True)
  return cv.GaussianBlur(a,(13,13),3.1)
 for i in range(57):pine(a,510+4*i,round(737-i*1.12-rng.random()*27),67,11,(5,43,36))
 poly([(410,980),(457,854),(550,814),(750,710),(750,980)],(3,14,7))
 for i in range(17):pine(a,449+i*16,825-i*4,120,59,(5,22,14),27,True)
 # Fill windward branches in overlapping sprays. Foreshortened boughs hide the trunk.
 def spruce(x,y,h,w,lean):
  pine(a,x,y,h,w,(7,23,19),lean)
  for j in range(280):
   f=rng.uniform(.015,.93);u=x+lean*f;v=y+h*f;length=w*min(1,f*2+.08)*rng.uniform(.12,.95)*rng.choice([-1,1]);sag=rng.uniform(-.26,.25)*abs(length)-6
   for k in range(12):
    t=rng.random();cx=int(u+length*t+rng.normal()*4);cy=int(v+sag*t+sin(3*t)*8+rng.normal()*3);r=int(rng.uniform(2,8)*(1-.44*t)*min(1,f*6))+1;g=int(rng.integers(15,27));ellipse(cx,cy,r,r+1,(g//3,g,g-8))
 spruce(546,176,649,98,114);spruce(670,148,683,101,45);pine(a,712,303,620,152,(3,14,9),-13)
 for i in range(35):pine(a,int(rng.integers(500,785)),int(rng.integers(737,871)),270,int(rng.integers(40,134)),(4,int(rng.integers(16,33)),15),int(rng.integers(-53,59)),True)
 for _ in range(790):
  i,j=rng.integers([0,1490],[875,1936]);lum=int(rng.integers(-6,9));s=a[j:j+2,i:i+int(rng.integers(3,55))];s[:]=byte(s.astype(float)+[0,lum,lum*.8])
 poly([(298,980),(314,962),(352,954),(379,951),(423,928),(472,914),(486,980)],(4,15,12))
 for i in range(320):
  u=int(rng.integers(368,475));j=968-int((u-368)*.52);cv.line(a,(2*u,2*j),(2*u+int(rng.integers(-16,18)),2*j-int(rng.integers(6,52))),(4,20,14),2,cv.LINE_AA)
 dark=(2,11,15);ellipse(354,749,10,14,dark);ellipse(354,765,16,9,dark)
 poly([(335,777),(354,761),(374,777),(384,794),(391,840),(389,856),(384,860),(377,848),(373,879),(375,928),(380,948),(387,953),(363,953),(355,866),(349,912),(345,948),(347,955),(323,956),(331,947),(330,909),(332,846),(324,859),(319,855),(317,846),(323,801)],dark)
 poly([(335,783),(350,778),(370,781),(375,839),(360,845),(330,843)],(3,20,27));ellipse(352,780,14,7,dark)
 cv.line(a,(666,1637),(750,1635),(3,28,29),6)
 poly([(319,828),(321,789),(329,777),(340,769),(361,768),(368,776),(351,773),(333,789),(328,828)],(4,18,24))
 poly([(354,852),(367,870),(371,913),(381,943),(391,950),(386,954),(365,950),(353,920)],(4,15,19))
 poly([(309,962),(326,949),(333,952),(346,951),(357,956),(376,948),(392,950),(419,939),(459,938),(488,980),(305,980)],(3,12,8))
 for j in range(80):
  i=int(rng.integers(294,446));ellipse(i,int(963-(i-294)*.125+rng.normal()*3),int(rng.integers(1,8)),int(rng.integers(1,6)),(4,14,9))
 # Fine wind streaks, narrow reflection on left. Break the perfectly solid ground silhouettes.
 ripple=noise((400,W),rng,5,20);band=np.exp(-((x-.32+ripple*.026)/.21)**2);water=a[-400:,:892]
 water[:]=byte(water+(band*(4+ripple*3))[:,:892,None]*rgb(.1,1,.61))
 a[-530:,895:]=byte(a[-530:,895:]+(n[-530:,895:]+.7)[...,None]*rgb(1.3,3.5,2.5))
 return cv.GaussianBlur(a,(7,7),1.42)
