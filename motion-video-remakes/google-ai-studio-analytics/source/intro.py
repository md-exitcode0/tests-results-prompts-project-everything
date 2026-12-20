from ink import *

def brand(im,f):
 s=k(f,0,1.28,10,1.15,20,1.04,24,1,30,.945,36,.827,44,.775,55,.763,67,.76);y=k(f,0,438,17,447,24,446,30,425,36,372,40,346,44,332,54,318,63,304,68,280,74,110);x=960-619*s
 v=k(f,0,770,12,1040,24,1450,35,2060);alpha=step(f,-2,9)*.87;blur=k(f,0,16,4,7,10,1.3,19,.32)
 def col(X,Y):return wheel((X-v)/1030+.24)
 def shade(X,Y):return (1-.75*step(Y,y+72*s,y+129*s)*step(f,26,40))*sm((X-750+f*46)/460)*sm((1260+f*58-X)/446)
 # Gradient lobes of the AI Studio mark, built as opposite circle tangents.
 w=round(127*s);Y,X=np.ogrid[:w,:w];a=X/w;b=Y/w;logo=np.zeros((w,w,3),'f')
 for j in [0,1]:
  u,t=(a,b) if not j else (1-a,1-b);p=sat(((u-.28)*.60-(t-.27)*.15)/.383+.09)
  d=np.hypot(u-.28-.60*p,t-.27+.15*p)-.27+.15*p
  mask=sat(.5-w*d);color=ramp(u,0,(35,194,66),.27,(37,210,82),.63,(63,171,232)) if not j else ramp(u,0,(215,26,54),.4,(120,100,215),1,(155,114,230))
  q=np.exp(-((u-.36)**2+(t-.51)**2)*18)[...,None];logo+=mask[...,None]*(color*(1-q)+q*(255,213,43))
 over(im,x,y,np.ones((w,w),'f')*alpha*sm((f-6)/13),np.minimum(255,logo));
 text(im,'Google',x+180*s,y+4*s,463*s,150*s,col,500,-.03,alpha,blur,shade=shade);text(im,'AI',x+683*s,y+9*s,118*s,109*s,col,400,-.035,alpha,blur,shade=shade);text(im,'Studio',x+841*s,y+7*s,379*s,113*s,col,400,-.035,alpha,blur,shade=shade)
 if f<29:return
 yy=k(f,29,610,32,540,36,513,40,486,44,472,54,458,60,447,64,427,68,393,73,303);xx=k(f,29,748,32,644,36,560,40,522,47,502,54,500)
 rim(im,xx-89,yy-49,1149,288,81,k(f,29,1340,32,1030,36,467,40,255,44,134,54,50,64,-60,72,-310),step(f,28,35),True)
 text(im,'Upgraded',xx,yy,980,213,216,500,-.03,step(f,29,37),k(f,29,17,36,5,44,.42),reveal=(k(f,28,645,32,960,36,1220,40,1410,45,1650),320))

def wash(im,f):
 Y,X=np.mgrid[0:1080:8,0:1920:8].astype('f');X/=1920;Y/=1080
 t=k(f,60,1.76,64,1.17,67,.84,69,.48,70,.29,72,0,74,-.33,76,-.69);b=k(f,76,2,80,1.32,82,.96,85,.52,87,.24,90,-.07,95,-.6)
 u=Y+k(f,64,-1,69,-.37,72,.03,76,.48,81,.63)
 blue=sm((X+.035)/.94)*(.36+.64*sm((u+.05)/1.09));gold=sm((1.15-u*.84-X*1.04)/1.05)
 c=(1-blue[...,None])*(90,241,89)+blue[...,None]*(69,146,230);c=c*(1-gold[...,None])+gold[...,None]*(211,197,73)
 q=(step(f,77,88)*sm(1.32-Y))[...,None];c=c*(1-q)+q*(95,193,148)
 arc=np.sin(X*3.14);a=sm((Y-t+.53-.2*arc+.05*X)/1.08)*sm((b+.55-Y-.25*arc)/1.12)
 im[:]=(im*(1-step(f,66,72)*.94)).astype('u1') if f<75 else im
 over(im,0,0,cv.resize(a,(W,H)),cv.resize(c.astype('f'),(W,H)))

def firebase(c):
 c.move_to(20,0);c.curve_to(6,13,7,29,18,44);c.curve_to(42,45,44,22,20,0);c.set_source_rgb(.86,.03,.02);c.fill();c.move_to(3,18);c.curve_to(-5,32,8,49,25,44);c.curve_to(14,39,26,17,3,18);c.set_source_rgb(1,.8,.03);c.fill();c.move_to(9,18);c.curve_to(22,20,24,36,17,41);c.curve_to(12,34,9,30,9,18);c.set_source_rgb(1,.48,.01);c.fill()
def gear(c):
 for i in range(6):
  for p,r in [(-.5,15),(-.22,16),(-.14,19),(.14,19),(.22,16),(.5,15)]:
   t=math.pi*(i/3+p/3-.5);c.line_to(23+r*math.cos(t),23+r*math.sin(t))
 c.close_path();c.set_line_width(4);c.set_source_rgb(1,1,1);c.stroke();c.arc(23,23,8,0,2*math.pi);c.fill()
@lru_cache(2)
def icon(draw):return path(46,46,draw)

def card(im,f):
 y=k(f,144,868,148,742,152,595,156,538,160,506,165,491,172,483,175,464,180,418,185,320,188,190,190,51,194,-165,198,-360);a=step(f,146,154)
 panel=im.copy();rim(panel,135,y,1649,338,39,k(f,145,1940,150,1460,155,925,160,403,165,193,172,44,180,-56,190,-310),a)
 for func,x,dy in [(firebase,184,51)]:
  l=icon(func);over(panel,x,y+dy,l[:,:,3]/255.,l[:,:,:3])
 text(panel,'Firebase has been enabled',258,y+59,575,35,216,500,.002);text(panel,'You can add, view & edit or data, or review settings',256,y+132,935,38,143,400,.006)
 click=k(f,165,1,171,1,174,.89,179,1);cx=387;cy=y+252;box(panel,545,y+207,90,90,38,0,55,3)
 l=icon(gear);over(panel,567,y+229,l[:,:,3]/255.,255)
 def shine(X,Y,d):return (k(f,157,48,166,79,174,90,184,75)+46*np.exp(-((X-(f-165)*18)/22)**2)*sm((Y-95)/-95))[...,None]
 box(panel,cx-126*click,cy-43*click,252*click,86*click,37,shine);text(panel,'View data',cx-85*click,cy-14*click,170*click,28*click,255,400,0)
 Y=np.arange(1080,dtype='f')[:,None];reveal=sm((k(f,146,834,153,767,158,902,162,1220)-Y)/112);over(im,0,0,np.broadcast_to(reveal*a,(1080,1920)),panel)
 if f>150:
  xx=k(f,150,535,155,454,160,425,165,403,170,390,175,386,180,365,185,309,190,214,194,90);yy=k(f,150,1125,153,994,156,925,160,833,165,777,171,753,175,737,180,680,185,508,188,339,190,197,194,-96)
  cursor(im,xx,yy,click*.94,k(f,150,6,169,0,180,-3,190,20))

def data(im,f):
 x=k(f,82,687,86,600,90,487,94,440,98,413,101,387,104,360,108,307,112,273,116,260,120,247,130,234,144,235);y=k(f,82,427,95,427,104,420,112,400,126,392,136,392,140,381,144,360,148,313,152,280,156,260,160,247,165,233,172,216,175,200,180,160,185,60,188,-65,193,-365)
 s=k(f,84,1.69,94,1.68,101,1.62,104,1.55,108,1.34,112,1.17,116,1.09,120,1.05,130,1.01,140,1)
 for word,dx,dy,w,h,start,c in [('You',0,0,238,110,84,BLUE),('can',281,28,232,82,87,RED),('now',560,28,281,82,92,YELLOW),('view',-1,140,312,112,103,GREEN),('&',347,140,86,112,106,CYAN),('edit',470,140,252,112,108,BLUE),('your',758,171,302,111,112,RED),('data',1097,142,289,110,116,YELLOW)]:
  t=f-start
  if t<0:continue
  pos=x+dx*s+max(0,1-t/15)**2*125;top=y+dy*s+max(0,1-t/7)**3*(75 if dy>100 else 0)
  def hue(X,Y):return ramp((X-pos)/(w*s)-.115*(t-10),-.6,WHITE,0,c)
  text(im,word,pos,top,w*s,h*s,hue,500,-.026,.97,.55,(pos+w*s*t/8,w*s*.69),lambda X,Y:(1-.57*step(f,145,165)*step(Y,362,168))*(1-.85*step(f,147,161)*step(Y,y+193,y+282)))
 if f>=145:card(im,f)
 if f>180:im[:400]=(im[:400]*step(np.arange(400)[:,None,None],30,310)).astype('u1')

def draw(f):
 im=blank()
 if f<75:brand(im,f)
 if 83<=f<199:data(im,f)
 if 60<=f<96:wash(im,f)
 return im
