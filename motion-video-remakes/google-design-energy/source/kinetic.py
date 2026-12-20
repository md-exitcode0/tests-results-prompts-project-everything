"""Icon lattice, tracked panel camera, Gemini bounce, chromatic screenprint and keyboard."""
from light import *
cam=json.loads(Path('camera.json').read_text())
@lru_cache(200)
def glyph(name,n=384):return vector(name,n)[:,:,3]
def icon(im,name,x,y,size,c=255,op=1):
 # Oversample once, then resample at the actual camera phase, not the nearest pixel.
 x*=2;y*=2;size*=2;n=max(2,math.ceil(size));res=384 if 2*n<=384 else (768 if 2*n<=768 else 1536)
 a=cv.resize(glyph(name,res),(2*n,2*n),interpolation=cv.INTER_AREA)
 left=math.floor(x-size/2)-1;top=math.floor(y-size/2)-1;scale=size/(2*n)
 mat=np.float32([[scale,0,x-left-size/2+scale*.5],[0,scale,y-top-size/2+scale*.5]])
 a=cv.warpAffine(a,mat,(n+3,n+3),flags=cv.INTER_LINEAR);over(im,left,top,a.astype('f')*(op/255),c)
def star(im,x,y,w,c):
 x*=2;y*=2;w*=2
 n=round(w+4);u,v=xy(n);l=x-n/2;t=y-n/2;u=u+(round(l)-l);v=v+(round(t)-t);d=np.hypot(w*.6-abs(u),w*.6-abs(v))-w*.61;over(im,l,t,sat(.5+d),c)
def rgb(s):return np.array(list(bytes.fromhex(s)),dtype='f')
colors=['384143 577c62 388579 0ac55b 27f7cb 15abbd 0870cc 102342 191223','16492d 20bf85 01ef88 07d569 16ceff 3988f9 3342ff 12005c 140022','472916 ad9626 bfb543 d8df5b fffdea eb9ff5 ab57be 61206f 351441','d7ecc1 dce77c f7f66b fff692 fab899 f12f42 982e35 250a29 0c0a1e','1b2439 457582 f8f405 ab9d3e f8cd01 ff9202 eb3101 401000 190b12']
symbols=['lock translate alarm history shield mood folder lock timer','calendar_add_on mic settings send lightbulb notes shopping_bag edit fullscreen','search record_voice_over alarm local_fire_department star show_chart edit_note dark_mode wand_stars','notes calendar_add_on reply edit play_arrow search image add_photo_alternate news','photo_camera description wifi thermostat bolt edit_note add_photo_alternate ios_share crop']
def grid(f):
 im=blank()+255;z=k(f,577,.99,588,.982,605,.984,624,.997,635,1,639,1.007,642,1.033);cells=[]
 # The wave hits on the diagonal. Each cell carries its momentum past the crest.
 for j in range(5):
  for i in range(9):
   col=i-4+.5*(j%2);row=j-2;t=f-592.5-5.85*col-4.6*row
   u=k(t,-16,0,-11,.035,-7,.33,-2,.94,0,1,5,.842,13,.413,22,.165,31,.048,42,0)
   a=k(t,-14,0,-7,.33,0,.93,10,1,23,.62,35,.06,46,0)
   s=236*z*(1+.26*u-.14*(1-step(t,-9,7)));x=960+col*272*z+86*u;y=540+row*236*z+86*u
   if x<-s/2 or x>1920+s/2:continue
   cells.append((u,x,y,s,rgb(colors[j].split()[i]),symbols[j].split()[i],a,i,j))
 for u,x,y,s,c,name,a,i,j in cells:
  c=c+(255-c)*a*.39;ink=(36,33,31) if (j==2 and 1<=i<=5) or (j==3 and i<5) or (j==4 and 1<i<5) or (j==0 and i==4) else 255
  def tint(X,Z,d):return np.clip(c[None,None,:]*(1-.22*u*np.exp(np.minimum(0,d)/26)[...,None])+32*u*np.exp(-((X/s-.54)**2+(Z/s-.5)**2)*9)[...,None],0,255)
  box(im,x-s/2,y-s/2,s,s,s*(.5-.21*u),tint if u>.01 else c)
  if name=='star':
   star(im,x,y,s*.378,ink);star(im,x,y,s*.258,c)
  else:
   icon(im,name,x-4,y+3,s*.43,ink);star(im,x+.138*s,y-.121*s,s*.158,ink)
 return im
# Positions in the 680 camera space. Shape, fill and caption remain independent from camera.
navy=(28,43,112);slate=(22,21,26);indigo=(42,76,165);royal=(58,100,228);pale=(171,205,245)
controls=[(255,200,560,113,slate,'add','Create new'),(255,327,560,113,slate,'crop','Templates'),(154,35,140,70,navy,'movie-fill',''),(435,481,138,78,navy,'movie-fill',''),(747,329,154,86,navy,'movie-fill',''),(991,89,194,134,slate,'cake-fill',''),(1101,300,298,112,slate,'lightbulb-fill','Entrance'),(1346,92,204,184,navy,'photo_camera-fill',''),(1592,341,340,102,slate,'folder-fill','New project…'),(1653,103,162,54,navy,'check','Yes'),(1241,495,90,142,royal,'arrow_upward',''),(695,486,90,88,royal,'favorite-fill',''),(1502,563,168,94,slate,'tune','Tune'),(1836,541,100,98,indigo,'favorite-fill',''),(496,998,132,132,navy,'bolt-fill',''),(1426,981,228,78,indigo,'wand_stars-fill','Animate'),(1528,825,84,82,indigo,'shopping_bag-fill',''),(1710,951,132,218,indigo,'colors-fill',''),(235,832,170,172,None,'',''),(193,600,145,126,slate,'cake-fill',''),(-65,447,88,88,navy,'crop',''),(-65,694,80,150,slate,'image-fill',''),(-200,996,244,188,indigo,'water_drop',''),(230,1141,290,126,slate,'search','Find'),(611,1246,165,165,slate,'bolt-fill',''),(1265,1242,126,126,indigo,'favorite-fill',''),(922,1285,62,62,royal,'shopping_bag-fill',''),(369,1294,84,84,slate,'lightbulb-fill',''),(1123,1376,128,84,navy,'record_voice_over-fill',''),(1515,1240,80,80,navy,'photo_camera-fill',''),(1590,1495,600,270,slate,'','Ask anything'),(738,1463,187,148,slate,'person_add-fill',''),(190,1468,242,146,slate,'movie-fill',''),(2030,311,300,222,indigo,'water_drop',''),(1845,712,234,120,navy,'attach_money',''),(2078,712,222,120,indigo,'check','$$'),(2020,1115,237,223,slate,'','Main image'),(720,5,74,70,navy,'crop',''),(479,-50,245,68,slate,'image','Create image'),(1115,-83,232,72,indigo,'edit','Imagine'),(-284,228,187,112,navy,'','Queue'),(1692,-88,105,72,indigo,'edit','')]
def swarm(f):
 im=blank();z,dx,dy=np.average([cam[str(min(831,max(i,643)))] for i in range(f-2,f+3)],axis=0,weights=[1,4,10,4,1]) if 644<=f<831 else cam[str(min(f,831))];a=step(f,696,713);b=step(f,763,780)
 def at(x,y):return x*z+dx,y*z+dy
 for X,Y,w,h,c,name,caption in controls:
  x,y=at(X,Y);w*=z;h*=z;s=min(w,h)
  if x+w/2<0 or y+h/2<0 or x-w/2>1920 or y-h/2>1080:continue
  if c is None:
   ang=(f-680)*4;rad=round(w*.78);center=(round(x*2),round(y*2));thick=max(1,round(w*.35))
   for st,en in [(30,285),(315,354)]:
    cv.ellipse(im,center,(rad,rad),ang,st,en,indigo,thick,cv.LINE_AA)
    for k0 in (st,en):
     r=math.radians(k0+ang);disk(im,center[0]/2+rad/2*math.cos(r),center[1]/2+rad/2*math.sin(r),thick/4,indigo)
   continue
  box(im,x-w/2,y-h/2,w,h,s*(.235 if X in (991,255,193,-200,-65,1710,2030,1590) else .5),c)
  col=(245,247,250) if c==royal else pale if c!=slate else (189,188,198)
  if caption:
   lh=min(31*z,h*.33,w/(len(caption)*.615+3.35));lw=len(caption)*lh*.615;lx=x-lw/2+(lh*.98 if name else 0)
   if X==255:lx=x-w*.32;icon(im,'arrow_forward',x+w*.4,y,44*z,col)
   if name:icon(im,name,lx-lh*1.35,y,lh*1.48,col)
   text(im,caption,lx,y-lh*.45,lw,lh,col,400,-.009)
  elif name:icon(im,name,x,y,s*.53,col)
 x,y=at(1213,765);w=338*z;h=82*z
 for bias,ww,c in [(-.20,.57,royal),(.31,.38,navy)]:
  box(im,x+(bias-ww/2)*w,y-h/2,w*ww,h,h*.29,c)
 box(im,x+.087*w,y-h*.56,8*z,h*1.12,4*z,indigo);icon(im,'settings',x+w*.35,y,h*.45,WHITE)
 for X,Y,w,h,amt,name in [(959,542,302,302,1-a,'spark'),(598,735,248+92*a*(1-b),202+73*a*(1-b),a*(1-b),'mic-fill')]:
  x,y=at(X,Y);w*=z;h*=z
  def lens(U,V,D):
   offset=k(f,643,.57,654,.35,681,.94,703,.63,716,.14,730,.81,750,1,766,.7,777,.12);q=np.exp(-((U/w-offset)**2+(V/h-1.18)**2)*2.35)+np.exp(np.minimum(D,0)/26)*.32
   return np.minimum(255,np.array(navy)+(np.array([39,61,121])+q[...,None]*(73,107,55))*amt)
  box(im,x-w/2,y-h/2,w,h,h/2,lens)
  if name=='spark':star(im,x,y,w*(.36+.046*step(f,643,665)-.07*a),np.array(pale)+amt*np.array([84,49,10]))
  else:icon(im,name,x,y,h*.265,np.array(pale)+amt*np.array([84,49,10]))
 x,y=at(950,992);w=(288+221*b)*z;h=(124+25*b)*z
 if b:
  px,py,pw,ph=x*2,y*2,w*2,h*2
  n,m=round(pw+420),round(ph+420);U,V=xy(n,m);U=U+round(px-n/2)-(px-n/2);V=V+round(py-m/2)-(py-m/2);D=sdf(U+pw/2,V+ph/2,pw,ph,ph/2);ang=(f-794)*.103
  A=np.exp(-((U/pw-.45*np.cos(ang))**2+(V/ph-.48*np.sin(ang))**2*.36)*6);glow=np.minimum(1,A*(np.exp(-abs(D)/14)+np.exp(-abs(D)/50)*.8));over(im,px-n/2,py-m/2,glow*b,(112,164,255))
  pulse=step(f,766,781)*(1-step(f,782,813));base=np.array(slate)+pulse*np.array([29,66,131])
  over(im,px-n/2,py-m/2,sat(-D-4*b),np.minimum(255,base+A[...,None]*(32,55,115)*b))
 else:box(im,x-w/2,y-h/2,w,h,h/2,slate)
 # Animate the shared word once. Reveal suffix and badges only as space opens up.
 grow=step(f,764,779);lh=(31+10*grow)*z;lw=(170+62*grow)*z
 lx=x-(85+105*grow)*z
 text(im,'Generate',lx,y-lh*.46,lw,lh,(184,184,194),400,-.01,1-step(f,766,770))
 text(im,'Generating',lx,y-lh*.46,lw,lh,245,400,-.01,step(f,766,770),reveal=(lx+lw*(.71+.32*step(f,768,776)),5))
 for i,nm in enumerate(('keep','gmail','drive')):
  pop=step(f,767+i,774+i);xx=x+(109+32*i)*z
  if pop>.025:
   disk(im,xx,y,20*z*pop,250)
   bw0=max(2,23*z*pop*2);bx,by,bw,bh=bounds(nm);sx=bw0/bw;sy=bw0/bh;n=math.ceil(bw0)+4
   left=math.floor(xx*2-bw0/2)-2;top=math.floor(y*2-bw0/2)-2
   data=paint_svg('brand-'+nm,n,n,xx*2-bw0/2-left-bx*sx,y*2-bw0/2-top-by*sy,sx,sy)
   al=data[:,:,3].astype('f')/255;over(im,left,top,al,np.minimum(255,data[:,:,:3].astype('f')/np.maximum(1e-3,al[...,None])))
 flash=(1-step(f,642,655))*.8
 if flash:im=cv.addWeighted(im,1.08,np.full_like(im,[58,90,213]),flash,0)
 return soft(im,22*step(f,820,839))
def dotfield(f):
 X,Z=xy(960,540);t=(f-930)/64;X=X/480;Z=Z/270
 d=np.sin(8*X+1.8*np.cos(4*Z+t*4)+4*t)+np.sin(6*Z+1.4*np.cos(6*X-3*t))+np.sin(14*(X+.29*Z)+t*7)*.55
 v=sm((d+2.4)/5);v*=.45+.55*np.exp(-(X*X+Z*Z)*1.55);v=cv.resize(v,(W,H),interpolation=cv.INTER_LINEAR);pitch=2*(18.4-1.7*t if f<930 else k(f,930,23.8,933,23.41,937,23.15,950,22.65,970,22.09,994,21.56))
 x,y=xy(W,H);u=np.abs(np.mod((x+y)/pitch+.5,1)-.5);q=np.abs(np.mod((y-x)/pitch+.5,1)-.5);m=sm((.53*v-np.maximum(u,q)+.09)/.17)*v
 c=ramp(np.linspace(0,1,H)+t,-1,(104,31,30),0,(120,34,53),.55,(131,45,94),1.12,(95,54,127),2,(66,45,133));return (m[...,None]*c[:,None,:]*(.22+.35*step(f,893,924)+.125*step(f,929,930))).astype('u1')
@lru_cache(1)
def keyboard():
 im=blank()[:2000,:960].copy();col=(194,194,204)
 keys=Image.new('L',(2880,1440));d=ImageDraw.Draw(keys);font=ImageFont.truetype('type/GS400.ttf',150)
 for row,line in enumerate(['qwertyuiop','asdfghjkl','zxcvbnm']):
  for j,s in enumerate(line):
   x=239+(j-(len(line)-1)/2)*42.6;y=645+row*61;box(im,x-18,y-25,36,50,8,(37,37,42))
   d.text((round(x*6),(y-593)*6),s,font=font,fill=255,anchor='ms')
 for line in [[(-13,0),(-6,-8),(11,-8),(11,8),(-6,8),(-13,0)],[(-2,-4),(6,4)],[(6,-4),(-2,4)]]:
  d.line([((425+i)*6,(167+j)*6) for i,j in line],fill=255,width=10,joint='curve')
 for x,y,w,s in [(55,767,51,'arrow_upward'),(425,767,51,''),(78,828,99,'ABC'),(240,828,205,''),(401,828,99,'reply')]:
  box(im,x-w/2,y-24,w,48,7,(37,37,42))
  if s=='ABC':text(im,s,x-15,y-6,30,13,col,400)
  elif s:icon(im,s,x,y,30,col)
 over(im,0,1200,cv.resize(np.asarray(keys),(960,480),interpolation=cv.INTER_AREA).astype('f')/255,col)
 icon(im,'mood',75,896,37,249);icon(im,'mic',408,896,37,249);icon(im,'notes',58,104,36,229);icon(im,'edit',421,104,29,229)
 text(im,'9:30',48,42,32,13,255,600);icon(im,'wifi',389,48,22);box(im,402,42,28,13,6,250);disk(im,240,49,15,15)
 return im
def prompt(im,x,y,z,f):
 w=875*z;h=190*z;box(im,x-w/2,y-h/2,w,h,h/2,(4,2,8),op=.86)
 px,py,pw,ph=x*2,y*2,w*2,h*2
 for i in (-1,1):
  xx=np.arange(round(pw),dtype='f')-pw/2;u=(xx-320*z*i*np.cos((f-930)*.067))/pw;v=np.exp(-u*u*29)*sm((pw/2-ph*.46-abs(xx))/(.09*pw));yy=py-i*ph/2;dy=np.arange(-8,9,dtype='f')+round(yy)-yy;over(im,px-pw/2,round(yy)-8,.48*np.exp(-.45*(dy/2)**2)[:,None]*v[None,:],(235,200,235))
 x1=x-339*z;box(im,x1-24*z,y-2*z,48*z,4*z,2*z,244);box(im,x1-2*z,y-24*z,4*z,48*z,2*z,244);icon(im,'mic-fill',x+223*z,y,57*z)
 for j in range(-1,2):box(im,x+(337+17*j)*z,y-(23-11*abs(j))*z,3.7*z,(46-22*abs(j))*z,1.85*z,245)
 if f<930:text(im,'Ask Gemini',x-259*z,y-8*z,200*z,34*z,(178,170,179),400)
 else:
  p=k(f,930,.47,936,.62,947,.76,954,.91,965,1);end=x+(-264+411*p)*z
  def shade(U,V):return np.array([152,146,151])+np.exp(-((U-end+34)/110)**2)[...,None]*np.array([21,-50,27])*(1-step(f,959,992))
  text(im,'Help me imagine Alaska',x-264*z,y-14*z,404*z,36*z,shade,400,-.008,reveal=(end,3));box(im,end,y-19*z,1.7*z,40*z,.8*z,(190,165,196),op=1-step(f,985,994))
def phone(f):
 im=dotfield(f)
 if f>=930:
  prompt(im,960,542,k(f,930,1.23,937,1.21,950,1.1,970,1.034,994,.984),f);return im
 z=k(f,891,1.44,895,1.255,900,1.103,907,1.022,910,1,920,.927,929,.863);cy=k(f,891,706,895,659,900,597,907,558,910,541,925,521,929,521)
 dev=blank()[:2000,:960].copy();xp,yp=xy(960,2000);x,y=xp*.5,yp*.5;a=step(f,891,906);Dp=sdf(xp+479.5,yp+999.5,959,1999,156);D=Dp*.5;edge=sm((D+17)/5)
 tone=ramp(y,-490,(1,1,1),-240,(11,11,13),-120,(10,10,13),32,(35,21,52),117,(25,23,50),470,(8,9,22));q=np.exp(-((y-38)/68)**2-((x+74*np.cos(f*.16))/276)**2);dev[:]=np.clip((tone+q[...,None]*np.array([106,36,48])*(1-step(f,905,930)))*a,0,255)
 dev[:]=dev*(1-edge[...,None])+edge[...,None]*(np.array([13,7,15])+np.exp(-((D+5)/2)**2)[...,None]*[50,15,32]);keys=keyboard();dev[:1160]=cv.addWeighted(dev[:1160],1,keys[:1160],float(.34+.66*a),0)
 slide=cv.warpAffine(keys[1160:],np.float32([[1,0,0],[0,1,310*(1-a)]]),(960,840));dev[1160:]=cv.addWeighted(dev[1160:],1,slide,float(.34+.66*a),0)
 text(dev,'Hi Jordan, what’s on',81,275,305,34,250,400,-.008);text(dev,'your mind?',151,318,168,34,250,400,-.008);prompt(dev,240,538+154*(1-a),.47,f)
 w,h=math.ceil(960*z)+4,math.ceil(2000*z)+4;cxp,cyp=1920,cy*2;left=round(cxp-w/2);top=round(cyp-h/2)
 mat=np.float32([[z,0,cxp-left-479.5*z],[0,z,cyp-top-999.5*z]])
 alpha=cv.warpAffine(sat(.5-Dp),mat,(w,h));fg=cv.warpAffine(dev,mat,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 over(im,left,top,alpha*float(.36+.64*step(f,891,895)),fg);return im
def draw(f):
 if f<643:return grid(f)
 if f<891:
  im=swarm(f) if f<843 else blank()
  if f>=824:im=cv.convertScaleAbs(im,alpha=1-step(f,824,843))
  if 836<=f<=890:
   x=k(f,836,880,844,915,852,938,864,950,876,964,885,973,890,970)
   y=k(f,836,993,840,680,844,467,850,270,857,208,862,201,870,222,876,274,880,364,884,539,887,739,890,1057)
   size=k(f,836,81,842,103,851,144,858,123,871,175,877,172,884,145,890,164)
   layer=blank();sparkle(layer,x,y,size,k(f,836,-168,850,-78,875,4,890,173));layer=soft(layer,4+step(f,879,890)*38)
   im=cv.addWeighted(im,1,soft(layer,66),.74,0);im=cv.addWeighted(im,1,layer,.92,0)
  return im
 return phone(f)
