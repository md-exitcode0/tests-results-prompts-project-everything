"""Capy full-length. Render from local numerical motion cues and hand-authored vectors only.
From this directory: ../.venv/bin/python -B draw.py [orbits|memory]
No source video, extracted graphics, or network used in rendering.
"""
import json, sys, subprocess as sp
from pathlib import Path
from functools import lru_cache
from math import pi,sin,cos,hypot,radians,sqrt
import numpy as np, cv2 as cv, cairocffi as cairo
from PIL import Image,ImageFont,ImageDraw
cv.setNumThreads(1)
root=Path(__file__).resolve().parent
CUES={int(i):v for i,v in json.loads((root/'cues.json').read_text()).items()}
SHOTS={'orbits':(966,1267),'memory':(2007,2178)}
W,H=1920,1080
TAU=2*pi
def key(*a):return float(np.interp(n,a[::2],a[1::2]))
def fraction(a,b):return min(1,max(0,(n-a)/(b-a)))
def ease(a,b):
 q=fraction(a,b);return q*q*(3-2*q)
def pop(a,d=11):return 1-(1-fraction(a,a+d))**3
def rgb(g,alpha=1):
 if not isinstance(g,tuple):g=(g,g,g)
 ctx.set_source_rgba(*(k/255 for k in g),alpha)
def finish(g,w=0):
 rgb(g)
 if w:ctx.set_line_width(w);ctx.stroke()
 else:ctx.fill()
def path(*p,g=255,w=0):
 ctx.move_to(*p[0]);
 for v in p[1:]:
  if len(v)==2:ctx.line_to(*v)
  else:ctx.curve_to(*v)
 finish(g,w)
def line(x,y,X,Y,w=1.8,g=255):path((x,y),(X,Y),g=g,w=w)
def dot(x,y,r,g=255,w=0):
 if r>0:ctx.arc(x,y,r,0,TAU);finish(g,w)
def box(x,y,b,h,g=255,r=0,w=0):
 if b<=0 or h<=0:return
 if r:
  r=min(b/2,h/2,r)
  for j,(X,Y) in enumerate(((x+b-r,y+r),(x+b-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):ctx.arc(X,Y,r,(j-1)*pi/2,j*pi/2)
  ctx.close_path()
 else:ctx.rectangle(x,y,b,h)
 finish(g,w)
def cell(x,y,b,g=255,w=0,fill=None,corner=.16,clip=False):
 # Tangent handles on each shoulder, measured on a point-up regular hexagon.
 r=b/sqrt(3);pts=[(x+sin(i*pi/3)*r,y-cos(i*pi/3)*r) for i in range(6)]
 for i,(X,Y) in enumerate(pts):
  dx,dy=pts[i-1][0]-X,pts[i-1][1]-Y;ex,ey=pts[(i+1)%6][0]-X,pts[(i+1)%6][1]-Y
  (ctx.line_to if i else ctx.move_to)(X+corner*dx,Y+corner*dy)
  k=.36*corner;ctx.curve_to(X+k*dx,Y+k*dy,X+k*ex,Y+k*ey,X+corner*ex,Y+corner*ey)
 ctx.close_path()
 if clip:ctx.clip();return
 if fill is not None:rgb(fill);ctx.fill_preserve()
 finish(g,w)
@lru_cache(maxsize=320)
def lettering(s,font):
 f=ImageFont.truetype(str(root/('BebasNeue-Regular.ttf' if font=='title' else 'DejaVuSansMono'+('-Bold' if font=='bold' else '')+'.ttf')),240 if font=='title' else 98)
 x,y,r,b=f.getbbox(s);im=Image.new('L',((r-x+7)//4*4,b-y+4));ImageDraw.Draw(im).text((2-x,2-y),s,255,font=f,stroke_width=1 if font=='medium' else 0)
 X,Y,R,B=im.getbbox();raw=bytearray(im.tobytes());return cairo.ImageSurface.create_for_data(raw,cairo.FORMAT_A8,*im.size),X,Y,R-X,B-Y

def text(s,x,y,b,h,g=255,font='mono',center=True):
 if b<=0 or h<=0 or not s:return
 mask,X,Y,B,A=lettering(s,font);ctx.save();ctx.translate(x-b*.5 if center else x,y-h*.5);ctx.scale(b/B,h/A);rgb(g);ctx.mask_surface(mask,-X,-Y);ctx.restore()

def badge(x,y,size,ring=1,caption=1):
 # The captain: separate cap, enamel wheel, head and ear, clipped inside the white escutcheon.
 if size<=0:return
 ctx.save();ctx.translate(x,y);ctx.scale(size,size)
 if ring:cell(0,0,210.5,255,5.15,0,corner=.176)
 cell(0,0,172,corner=.175);ctx.save();cell(0,0,172,clip=True,corner=.175);ctx.translate(-126.5,-131.5)
 ink=(10,7,10);copper=(186,120,102)
 path((43,131),(48,111,51,88,65,70),(53,93,49,112,47,131),g=ink)
 path((68,132),(85,97,112,79,164,77),(182,77,201,83,205,97),(207,134,194,161,172,183),(141,215,106,221,66,211),(51,200),(52,190,55,184,60,174),(40,162,40,137,48,124),(51,116,63,118,68,123),g=ink)
 path((62,186),(75,139),(103,113,158,72,187,70),(180,90,206,110,202,127),(198,184,135,227,70,204),g=copper)
 path((61,183),(69,164),(58,155,55,128,71,123),(101,127,100,170,81,190),g=copper)
 path((71,126),(95,91,130,78,160,74),(146,94,179,82,187,87),(165,96,119,106,84,143),g=ink)
 path((72,126),(94,105,114,92,141,85),(148,98),(117,109,104,119,82,140),g=(147,171,250))
 path((72,126),(94,101,119,85,153,82),(162,80,189,80,204,92),(204,112),(172,106,127,120,84,143),(95,131,116,117,148,98),(141,86),(112,94,96,108,72,126),g=ink)
 path((71,126),(76,108,94,96,112,88),(96,99,84,111,71,126),g=ink)
 path((116,88),(129,78,140,77,151,75),(146,78,122,86,116,88),g=ink)
 path((131,67),(146,61,163,57,175,62),(188,91),(149,99),g=ink)
 path((134,68),(147,64,160,60,173,63),(185,89),(150,96),g=(239,166,77))
 ctx.save();ctx.translate(166,81);ctx.rotate(-.29);ctx.scale(.91,1.12);dot(0,0,6.7,ink,2.65)
 for j in range(6):
  ctx.rotate(pi/3);line(0,-6.5,0,-12,1.9,ink);line(-1.7,-10,1.7,-10,1.4,ink)
 ctx.restore()
 path((182,71),(188,84),(190,71),(192,85),(197,86),(192,72),(201,90),(185,89),g=ink)
 path((60,171),(47,162,43,141,48,125),(52,113,74,116,90,148),(67,126),g=ink)
 path((58,185),(62,176),(63,172,68,171,66,165),(51,160,47,133,52,124),(60,117,75,127,90,148),(91,165,81,178,68,195),g=copper)
 path((59,147),(61,144,63,146,65,144),(73,140,77,149,70,153),(63,159,56,154,59,147),g=ink)
 ctx.save();ctx.translate(114.5,177);ctx.rotate(-.332);ctx.scale(.36,1);dot(0,0,18.9,ink);ctx.restore()
 path((172,142),(178,135,189,139,194,147),(183,143,177,142,172,142),g=ink)
 path((202,107),(208,161,155,216,99,209),g=ink,w=4.15)
 line(94,209,97,205,1,ink);line(99,210,102,207,1.1,ink)
 ctx.restore()
 if caption:text('CAPTAIN',0,157,126,19,216*caption)
 ctx.restore()

def mark(s):
 if s=='meta':
  path((-1,-3),(7,-14,11,-12,15,-7),(21,4,20,12,14,12),(6,13,-2,-11,-10,-11),(-17,-11,-23,12,-15,12),(-10,13,-5,2,-1,-3),w=4.3)
 elif s=='qwen':
  for j in range(3):
   path((-10,-12),(-5,-20),(0,-20),(3,-15),(15,-15),(18,-11),(16,-7),(-7,-7));ctx.rotate(TAU/3)
 elif s=='mistral':
  for i,row in enumerate(['0100010','0110110','0111110','0101010','1110111']):
   for j,b in enumerate(row):
    if b=='1':box(-21+j*6,-15+i*6,6.1,6.1)
 elif s=='kimi':
  path((-18,-13),(-12,-13),(-12,0),(2,-13),(11,-13),(-3,0),(11,13),(2,13),(-8,4),(-12,8),(-12,13),(-18,13));dot(15,-14,3.5)
 elif s=='deepseek':
  path((-20,-6),(-16,-15,-10,-13,-6,-14),(1,-16),(-1,-12),(6,-11,9,-5,11,-5),(12,-9),(5,-11,6,-16,9,-16),(10,-13),(15,-11),(21,-13),(20,-7,17,-5,15,-5),(13,3,10,8,5,11),(11,12),(-2,19,-26,14,-20,-6));path((-16,-5),(-6,-6,0,7,4,10),(-6,6),(-4,11),(-12,9,-18,3,-16,-5),g=0);dot(5,-2,1.7,0);line(0,-6,8,3,1.3,0)
 elif s=='gemini':
  for j in range(4):path((0,0),(0,-21),(1,-10,10,-1,21,0),g=3);ctx.rotate(pi/2)
 elif s=='claude':
  for j in range(13):
   ctx.rotate(TAU/13);path((-1,2),(-1.8,-17+(j%3)*1.1),(.6,-18+j%2),(1.2,-16),(1,1),g=22)
 elif s=='grok':
  ctx.arc(0,0,13,.4,4.8);finish(0,3.5);ctx.arc(0,0,13,5.3,TAU+.35);finish(0,3.1);path((-19,19),(8,-11),(19,-19),(6,-2),g=0)
 elif s=='openai':
  for j in range(6):
   path((-6.35,4),(-6.35,-7),(3.1,-12.7),(10,-16.2,18,-10,17,-3.5),g=4,w=2.55);ctx.rotate(pi/3)

def title(s,x,y,w,h,g):
 if g<=0:return
 ctx.push_group();text(s,x,y,w,h,g,'title');ctx.pop_group_to_source()
 gr=cairo.RadialGradient(x,y,0,x,y,w*.67);gr.add_color_stop_rgba(0,1,1,1,.78);gr.add_color_stop_rgba(.59,1,1,1,1);gr.add_color_stop_rgba(1,1,1,1,.18);ctx.mask(gr)

def backdrop():
 # The faint out-of-focus peripheral layer continues drifting while the main rings settle.
 a=(n%373)*.0019
 for j,(x,y,r) in enumerate([(-64,36,273),(127,1085,446),(2220,119,456),(1820,1118,271),(991,-422,525)]):
  u=a*(1 if j%2 else -1)+j;dot(x,y,r,4,1.1)
  for i in range(7):
   t=u+i*.92;cell(x+r*cos(t),y+r*sin(t),[13,26,45][i%3],11+(i%2)*6,0 if i%3==0 else 1.2,corner=.21)
 if 1151<=n<2000:
  z=key(1151,1.29,1165,1.17,1170,1.144,1180,1.097,1190,1.063,1200,1.039,1210,1.021,1230,1,1240,.993,1266,.986)
  gray=key(1151,0,1160,3,1170,9,1180,14,1190,19,1200,23,1212,24,1266,24)
  ctx.push_group()
  for ch,left,width in zip('SWARM',[-63,311,872,1291,1698],[335,529,372,337,458]):text(ch,960+(left-960)*z,539+6.5*z,width*z,(728 if ch=='S' else 708)*z,gray,'title',False)
  ctx.pop_group_to_source();ctx.save();ctx.translate(960,540);ctx.scale(1,.84);fade=cairo.RadialGradient(0,0,265*z,0,0,647*z);fade.add_color_stop_rgba(0,1,1,1,.06);fade.add_color_stop_rgba(.63,1,1,1,.46);fade.add_color_stop_rgba(1,1,1,1,1);ctx.mask(fade);ctx.restore()
 if 2007<n<2068:
  g=key(2007,0,2012,2,2020,11,2034,15,2043,12,2050,6,2068,0)
  for ch,u,w in zip('CAPTAIN',[172,416,684,916,1124,1402,1524],[210,233,211,220,240,70,226]):text(ch,u,582,w,465 if ch=='C' else 454,g,'title',False)

def tag(s,X,Y,r,offset=0):
 if s not in labels:return
 x,y,w,h,L=labels[s];A=L/255
 if s=='session 02':line(x+w*.745,y+h,x+w*.745,offset-6,1.1,241*A)
 else:
  ex,ey=(x+w,y) if s=='issues' else (x,y+h);dx,dy=ex-X,ey-Y;length=hypot(dx,dy);line(X+dx*r/length,Y+dy*r/length,ex,ey,1.65*h/90,238*A)
 ctx.save();ctx.rectangle(x,y,w,h);ctx.clip();rgb(255,A);ctx.paint()
 b=(len(s)-.19)*h*.357;left=x+h*.18
 slack=max(0,b+h*.33-w)
 if s in ('issues','session 02'):left=x+w-h*.22-b-slack*.48
 else:left+=slack*.49
 base=h*{'agents':.515,'captain':.55,'memory':.43,'verifiers':.558,'open models':.548}.get(s,.439);ty=y+h*(.54 if s in ('memory','agents') else .506 if any(i in s for i in 'pgfy') else .46)
 text(s,left,ty,b,base,3+L*(1-A),'medium',False);ctx.restore()

CLOCKS={int(i):v for i,v in json.loads((root/'clocks.json').read_text()).items()}
def dashed(i,r,angle,g,width,period):
 count=([89.5,149.14,216.27] if n<2007 else [110.1,180.8,259.2])[i]
 period=TAU*r/count;ctx.save();ctx.translate(X,Y);ctx.set_line_cap(cairo.LINE_CAP_BUTT);ctx.set_dash([period/2,period/2],-CLOCKS[n][i]*period);dot(0,0,r,g,width);ctx.restore()

def position(i,deg):
 t=radians(deg);return X+R[i]*cos(t),Y+R[i]*sin(t)

# Paths in normalized design space (391 px outer orbit); (node pairs, arc deflection, reveal cue).
# Recessing cross-hemisphere wires; outer loops bow away from the centre.
network=[(a,b,h,t) for a,b,h,t in [
 ('A','B',53,1158),('A','L',-37,1158),('B','C',-29,1161),('B','D',66,1160),('B','b',20,1163),('C','c',20,1159),('C','E',81,1160),('D','E',-42,1161),('D','d',13,1164),('D','c',-40,1162),('D','C',28,1159),('E','e',40,1165),('E','G',-39,1165),('E','d',21,1160),('G','H',-47,1165),('G','e',28,1164),('G','d',-20,1162),('H','I',-54,1167),('H','f',-33,1167),('H','e',-19,1169),('H','h',69,1166),('H','e',-48,1170),('I','J',-48,1161),('I','k',95,1167),('I','e',-46,1167),('I','f',34,1165),('I','h',-35,1169),('I','G',-80,1171),('J','K',-35,1159),('J','k',-41,1163),('J','h',28,1163),('J','h',-10,1166),('K','k',-4,1161),('K','L',-44,1161),('L','k',47,1163),('L','J',-100,1164),('L','a',-25,1159),('M','j',27,1164),('k','i',-17,1161),('a','j',-22,1160),('a','v',22,1157),('a','j',21,1161),('a','i',15,1165),('k','j',-21,1165),('j','u',25,1158),('j','v',-30,1160),('v','u',-30,1156),('v','w',23,1157),('b','w',-22,1157),('b','c',39,1167),('l','c',33,1155),('l','d',-23,1158),('r','e',-22,1159),('r','f',28,1160),('q','f',21,1160),('q','h',-36,1158),('f','H',26,1169)]]
def web(pts,z):
 for a,b,bow,start in network:
  t=pop(start,23)
  if not t:continue
  x,y=pts[a];u,v=pts[b];dx=u-x;dy=v-y;d=hypot(dx,dy);B=2*bow*z/max(1,d);cx=x+dx/2-B*dy;cy=y+dy/2+B*dx
  h=x+(cx-x)*t;j=y+(cy-y)*t;P=h*(1-t)+t*(cx*(1-t)+u*t);Q=j*(1-t)+t*(cy*(1-t)+v*t)
  path((x,y),((x+2*h)/3,(y+2*j)/3,(P+2*h)/3,(Q+2*j)/3,P,Q),g=146,w=1.58*z)
 for j,a in enumerate('uvwlqr'):
  t=pop(1171+j,14);x,y=pts[a];line(x,y,x+(X-x)*t,y+(Y-y)*t,1.77*z,139)

def orbits():
 angle=key(967,-50.1,980,-47.65,995,-43.44,1006,-40,1023,-34.95,1037,-30.98,1058,-25.17,1080,-20.05,1104,-16.32,1128,-15,1141,-15)
 z=R[2]/880
 turn=[angle+15,key(972,46,988,40,1006,32.2,1023,26.65,1037,22.75,1058,17.42,1080,13.42,1104,10.68,1128,10,1148,10)-10,angle+15]
 for i,r in enumerate(R):
  if n<[976,971,967][i]:continue
  dashed(i,r,turn[i],164,2.34*z,25.54*z)
 # Three irregular, contra-rotating bands. Anchor indices are reused for popups and interconnects.
 specs=[('u',0,-151.4,982,'deepseek'),('v',0,-110.5,984,'qwen'),('w',0,-76,984,'meta'),('l',0,-10,982,'mistral'),('r',0,60,994,'kimi'),('q',0,126.9,1134,''),
 ('a',1,-120,1121,''),('b',1,-70,985,'gemini'),('c',1,-30,1001,'openai'),('d',1,10,1010,'claude'),('e',1,55,1132,''),('f',1,100,1125,''),('h',1,150,1136,''),('i',1,-165,1127,''),('j',1,-145,980,'grok'),
 ('A',2,-100,970,''),('B',2,-65,972,''),('C',2,-40,966,''),('D',2,-15,982,''),('E',2,15,992,''),('G',2,45,1129,''),('I',2,120,1125,''),('J',2,160,993,''),('k',2,-160,982,''),('K',2,-170,991,''),('L',2,-125,988,''),('M',2,-135,988,'')]
 pts={a:position(i,deg+turn[i]) for a,i,deg,_,_ in specs};pts['H']=position(2,79.3);pts['F']=pts['E']
 if n>1153:web(pts,z/.444)
 for a,i,deg,start,s in specs:
  start={'j':976,'b':984,'c':993,'d':1004,'a':1120,'i':1135,'f':1128,'h':1138,'A':973,'E':971,'C':966,'q':1138}.get(a,start)
  x,y=pts[a];p=pop(start,15 if n<1000 else 10);b=74*z*p
  if b<.5 or not(-100<x<2020 and -100<y<1200):continue
  grow={'k':1032,'B':1135,'h':1176,'I':1134,'E':1030}.get(a,958 if i==1 else 1300)
  cell(x,y,b,255,2.8*z,255*ease(grow,grow+5),corner=.168)
  if s:
   j=['deepseek','qwen','meta','mistral','kimi','openai','claude','gemini','grok'].index(s);v=pop([1042,1037,1046,1037,1042,1046,1050,1052,1057][j],9)*ease([1138,1140,1133,1137,1130,1130,1132,1134,1135][j],[1133,1137,1126,1132,1125,1123,1125,1129,1130][j]);
   if v>.01:
    ctx.save();ctx.translate(x,y);ctx.scale(z*p*v,z*p*v);mark(s);ctx.restore()
  if i!=2:continue
  br=a in 'BCIEKLM';q=pop(1108 if a=='E' else 1120 if br else 1090,10)
  if br and q:
   for sign in (1,-1):
    u=x+sign*49*z;v=44*z*q;l=12*z*ease(1115,1125);path((u-sign*l,y-v),(u,y-v),(u,y+v),(u-sign*l,y+v),w=2.25*z)
  elif q:
   line(x,y+41*z,x,y+54*z*q,1.9*z);box(x-17*z*q,y+54*z,34*z*q,19*z,255,2*z,1.98*z)
 badge(X,Y,z)
 for s,a in [('agents','C'),('captain',None),('open models','w'),('closed models','c'),('workers','D'),('verifiers','E')]:
  u,v=(X,Y) if not a else pts[a];tag(s,u,v,(108 if not a else 41)*z)
 for x,y in dots:dot(x,y,13.5*z)

# MEMORY
rows={'rules':['skip test files','never push to main','use pnpm'], 'files':['auth/login.ts','api/upload.go','threat-model.md']}
issues=[('ISSUES',28),('SEC-412',61),('Blind re-run: stored XSS to',85),('desktop RCE in calendar view',110),('SEC-419',145),('Verify SQLi filter-prefix',169),('bypass against patched control',194),('SEC-424',228),('Auth-boundary check: replica',252),('settings expose primary',277),('credential',301)]

def sessions(z):
 h=key(2043,978,2045,974,2048,969,2051,966,2055,963,2063,957,2069,947,2075,942,2079,941)
 x=key(2043,959,2045,792,2048,494,2051,350,2054,276,2057,244,2060,231,2063,230,2066,237,2069,280,2072,375,2075,570,2076,676,2077,793,2078,961)
 m=key(2045,957,2056,964,2066,965,2078,961);r=2*m-x;p=ease(2047,2051)*ease(2078,2075)
 line(x,h,m,h,1.6,136);line(m,h,r,h,2,251);line(m,h-26*z,m,h+26*z,2.4);dot(m,h,9*z*p)
 for s,u,light,rev in [('SESSION 01 ENDED',x-3,106,True),('SESSION 02 RESUMED',m+16,244,False)]:
  if rev:u-=max(0,(x-210)*.15)
  l=key(2043,0,2045,.26,2050,.94,2056,1,2071,1,2076,.48,2078,0);w=z*15.86*len(s)
  ctx.save();ctx.rectangle(u,h-60*z,w*l,50*z);ctx.clip();text(s,u,h-43*z,w,17*z,light*l,'mono',False);ctx.restore()
 tag('session 02',0,0,0,h)

def panel(s,u,v,z):
 # A connector runs out ahead of the popup. Draw the travelling bit after the path.
 if s=='rules':
  x=key(2067,1152,2070,1198,2073,1227,2078,1260,2083,1278,2088,1283,2091,1280,2094,1269,2097,1231,2100,1155,2102,1127);y=key(2067,722,2072,727,2078,731,2088,738,2094,738,2097,732,2100,709,2102,689);b=key(2070,0,2072,105,2075,242,2078,318,2086,325,2092,324,2097,302,2100,249,2101,220,2102,0);start=2075;end=2102
 elif s=='files':
  x=key(2102,1245,2105,1279,2108,1302,2111,1317,2114,1327,2117,1334,2120,1339,2123,1345,2126,1359,2129,1391,2130,1419,2131,1454,2132,1510,2133,1552,2134,1581,2135,1596,2136,1604);y=key(2102,691,2111,678,2129,651,2132,646,2135,632,2137,623);b=key(2104,0,2105,54,2108,172,2111,276,2115,301,2125,303,2132,311,2135,287,2136,249,2137,0);start=2108;end=2137
 else:
  x=key(2139,645,2143,694,2146,724,2149,735,2152,740,2157,740,2164,734,2167,733,2172,730,2177,744);y=key(2139,215,2143,229,2149,232,2155,238,2161,245,2167,255,2170,261,2173,270,2176,284,2177,290);b=key(2141,0,2143,102,2146,232,2149,355,2152,397,2155,410,2158,415,2164,419,2167,412,2170,407,2174,390,2177,375);start=2144;end=2199
 if s!='issues':
  Y0=v+52*z;X0=u;r=33*z;B=max(X0+r,x-8*z);path((X0,Y0),(X0,y-r),(X0,y-.448*r,X0+.448*r,y,X0+r,y),(B,y),w=1.45);o=(n-start+4)%22/22;xx=X0+max(0,(o-.4)/.6)*(B-X0);yy=Y0+min(1,o/.4)*(y-Y0);dot(xx,yy,6.9*z)
 else:
  X0=u+53*z;Y0=v;C=(x+X0)*.5;r=min(14*z,(y-Y0)/2);path((X0,Y0),(C-r,Y0),(C-.45*r,Y0,C,Y0+.45*r,C,Y0+r),(C,y-r),(C,y-.45*r,C+.45*r,y,C+r,y),(x,y),w=1.65);o=((n-2149)%18)/18;dot(X0+min(o*1.25,.5)*(x-X0)+max(0,o-.6)*1.25*(x-X0),Y0+min(1,max(0,(o-.4)/.2))*(y-Y0),7.4*z)
 dot(X0,Y0,4.5*z,0);dot(X0,Y0,4.5*z,255,1.6);box(x-11*z,y-5.5*z,11*z,11*z)
 if b<=0:return
 h=b*(.806 if s=='issues' else .56);t=y-h*(.397 if s=='issues' else .5);box(x,t,b,h,0,11*z);box(x,t,b,h,255,11*z,2.04*z);ctx.save();ctx.rectangle(x+3,t+3,b-6,h-6);ctx.clip();p=ease(end,end-5)
 if s=='issues':
  m=z/.94
  for j,(string,dy) in enumerate(issues):
   dim=string.startswith('SEC-') or j==0;l=ease(start+j*.45,start+6+j*.45);text(string,x+20*m,t+dy*m,(10.4 if dim else 12.24)*m*len(string),m*(14 if dim else 19 if any(c in string for c in 'pgxy') else 15.5),(151 if dim else 255)*l,'mono',False)
 else:
  m=z/.925;text(s.upper(),x+21*m,t+29*m,67*m,13.9*m,162*p*ease(start,start+4),'mono',False)
  for j,string in enumerate(rows[s]):
   q=p*ease(start+j*1.4,start+7+j*1.4);text(string,x+21*m+25*(1-q),t+(63+j*40.1)*m,15.78*m*len(string),(24.5 if 'p' in string or 'g' in string else 20.5)*m,255*q,'medium',False)
 ctx.restore()

def memory():
 z=R[1]/607;angle=(n-2038)*.1687
 for i,r in enumerate(R):
  p=pop(2009+i,16);dashed(i,r,[1,-1,1][i]*angle,[235,172,114][i]*p*(1-.36*ease(2043,2059)),[2.25,1.95,1.9][i]*max(.45,z),[20.5,20.5,20.5][i]*max(.45,z))
 for i,a,start in ((0,-70.78,2015),(0,145.15,2018),(1,-18,2019),(1,164.9,2013),(2,-2.81,2013),(2,110,2018),(2,-129,2018)):
  q=pop(start,16);x,y=position(i,a+(-angle if i==1 else angle))
  if q:cell(x,y,30.7*z*q,181 if n>2042 else 223,1.62,0)
  if a==-18:tag('memory',x,y,16*z)
 if 2044<=n<=2077:sessions(z)
 for s,j,a,start,stop,delay in [('rules',0,-6.2,2066,2103,2068),('files',1,7.3,2100,2138,2103),('issues',1,-116.6,2136,2200,2139)]:
  if not start<=n<stop:continue
  x,y=position(j,a+angle*(1 if not j else -1)-(2.6 if s=='rules' else 0));p=pop(start,9);bright=255*ease(stop,stop-4);cell(x,y,84*z*p,bright)
  if n>=delay:panel(s,x,y,z)
  tag(s,x,y,44*z)
 k=key(2007,0,2008,13,2009,26,2010,44,2013,84,2017,127,2021,160,2025,182,2029,195,2032,200,2036,202) if n<2036 else 193.55*z
 if 2008<=n<=2031:
  b=key(2008,67,2010,112,2014,180,2019,255,2023,297,2026,320,2031,339);cell(X,Y,b,255*fraction(2032,2023),max(.25,4.3*fraction(2031,2021)))
 if n>=2015:cell(X,Y,key(2015,179,2017,195,2019,210,2021,220,2023,229,2025,236,2029,245,2033,248) if n<2035 else 237*z,255,4.7*z,0)
 badge(X,Y,k/172,False,0)
 # Keep the lettering clear of the expanding transient rim.
 dist=key(2009,132,2016,158,2020,170,2023,179,2026,187,2032,183,2036,181) if n<2036 else 178*z
 if n<2032:dist=max(dist,b*.553+13-16*ease(2026,2032))
 text('CAPTAIN',X,Y+dist,133*z,21*z,220*ease(2009,2020),'medium')

def render(frame):
 global n,ctx,X,Y,R,labels,dots
 n=frame;camera,labels,dots=CUES[n];labels=labels.copy();X,Y,*R=camera
 # Interrupted entry and release as the white cell passes behind the callout.
 if n in (1037,1038,1064):labels['open models']={1037:[999,244,110,85,43],1038:[1018,235,150,87,85],1064:[798,209,242,90,255]}[n]
 out=np.zeros((H,W,4),np.uint8);canvas=cairo.ImageSurface.create_for_data(out,cairo.FORMAT_RGB24,W,H);ctx=cairo.Context(canvas);ctx.set_line_join(cairo.LINE_JOIN_ROUND);ctx.set_line_cap(cairo.LINE_CAP_ROUND)
 if n not in [966,2007]:
  backdrop()
  if n<1267:orbits()
  else:memory()
 canvas.flush();return cv.GaussianBlur(out,(5,5),.61)

def pipe(file,w=W,h=H,crf=14):
 return sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','bgra','-framerate','24000/1001','-i','-','-an','-vf','scale=out_color_matrix=bt709','-c:v','libx264','-threads','5','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-crf',str(crf),'-movflags','+faststart',str(file)],stdin=sp.PIPE)
if __name__=='__main__':
 for shot in sys.argv[1:] or SHOTS:
  proc=pipe(root/(shot+'.mp4'))
  for f in range(*SHOTS[shot]):proc.stdin.write(render(f))
  proc.stdin.close();assert proc.wait()==0

