"""Swarm • vector plate, global 30fps. Run ../.venv/bin/python draw.py in core.
Hand-built paths, pose/label measurements from poses.json, no footage input.
"""
import numpy as np, cv2 as cv, cairocffi as c, json,subprocess as sp,sys,random
from math import sin,cos,pi,hypot,atan2
from functools import lru_cache
from PIL import ImageFont,ImageDraw,Image
cv.setNumThreads(1)
P={int(k):v for k,v in json.load(open('poses.json')).items()}
W,H=1920,1080
words=['ANY MODEL','ANY MACHINE','CLOUD VM','YOUR COMPUTER','EVENTS','SUB-AGENTS']
def between(a,b):return min(1,max(0,(f-a)/(b-a)))
def tween(*values):return float(np.interp(f,values[::2],values[1::2]))
def src(v=255):
 ctx.set_operator(c.OPERATOR_OVER if v>0 else c.OPERATOR_CLEAR);ctx.set_source_rgba(1,1,1,min(1,max(0,v/255)))
def finish(v,w=0):
 src(v)
 if w:ctx.set_line_width(w);ctx.stroke()
 else:ctx.fill()
def line(x,y,u,v,w=1.85,l=250):
 ctx.move_to(x,y);ctx.line_to(u,v);finish(l,w)
def dot(x,y,r,l=255,w=0):
 if r<.15:return
 ctx.arc(x,y,r,0,2*pi);finish(l,w)
def rect(x,y,b,h,r=0,l=255,w=0):
 if min(b,h)<.3:return
 r=min(r,b*.5,h*.5)
 if r<.1:ctx.rectangle(x-b/2,y-h/2,b,h)
 else:
  for i,(j,k) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))):ctx.arc(x+j*(b/2-r),y+k*(h/2-r),r,(i-1)*pi/2,i*pi/2)
  ctx.close_path()
 finish(l,w)
def hexagon(x,y,b,w=3.7,l=255,rot=0,r=.175):
 if b<=.2:return
 # Six tangent fillets. b is the width measured between vertical flats.
 r=min(r*b,b*.499);rad=(b/2-r)/.8660254
 for i in range(6):
  a=rot+pi*(i/3-.5);ctx.arc(x+rad*cos(a),y+rad*sin(a),r,a-pi/6,a+pi/6)
 ctx.close_path()
 if w>=0:finish(l,w)
@lru_cache(225)
def glyph(s,face):
 path='../BebasNeue-Regular.ttf' if face=='headline' else '/usr/share/fonts/truetype/dejavu/DejaVuSansMono'+('-Bold' if face=='bold' else '')+'.ttf'
 size=120 if face=='headline' else 96;ft=ImageFont.truetype(path,size)
 l,t,r,b=ft.getbbox(s);im=Image.new('L',(r-l+6,b-t+6));ImageDraw.Draw(im).text((3-l,3-t),s,fill=255,font=ft)
 im=im.crop(im.getbbox());a=np.pad(np.array(im),((1,1),(1,1+(-(im.width+2))%4)))
 return c.ImageSurface.create_for_data(a,c.FORMAT_A8,im.width+2,im.height+2,a.shape[1]),im.width,im.height
def typeat(s,x,y,width,h,l=245,face='regular',left=False):
 if not s.strip() or min(width,h)<.2:return
 im,a,b=glyph(s,face);ctx.save();ctx.translate(x if left else x-width/2,y-h/2);ctx.scale(width/a,h/b);src(l);ctx.mask_surface(im,-1,-1);ctx.restore()
def text(s,x,y,size,l=245,face='regular',left=False):
 if not s.strip():return
 _,a,b=glyph(s,face);typeat(s,x,y,a/96*size,b/96*size,l,face,left)
def rolling(s,a,b):
 n=round(len(s)*between(a,b));rng=random.Random(13*f)
 return s[:n]+''.join(rng.choice('abcdefghijklmnopqrstuvwxyz') if t.islower() else rng.choice('0123456789') if t.isdigit() else rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ') if t.isupper() else t for t in s[n:])
def backdrop():
 # Loosely tethered points in a barely visible field.
 ctx.save();ctx.translate(960,540);ctx.rotate(.15*sin(.011*(f-832)));ctx.translate(-960+144*sin(f*.016),-540+105*cos(f*.01));rng=random.Random(4866);pos=[]
 for j in range(46):
  x=rng.uniform(-280,2200)+55*sin(j+f*.013);y=rng.uniform(-270,1350)+37*cos(f*.018+j);b=rng.uniform(9,42);a=rng.uniform(7,26)
  if pos:
   u,v=min(pos,key=lambda q:hypot(x-q[0],y-q[1]));ctx.move_to(x,y);ctx.curve_to(x+130*sin(j+f*.016),y-178,u+180,v+200,u,v);finish(6,1.3)
  pos.append((x,y));hexagon(x,y,b,0 if j%5==0 else 2,round(a),f*.002+j)
  if j%6==0:dot(x+34*sin(f*.028+j),y+34*cos(f*.028+j),4,27)
 ctx.restore()

K={int(k):v for k,v in json.load(open('timing.json')).items()}
def menu():
 # Staggered list. At the exit the whole diagram expands just before a two-frame cut.
 z=tween(1104,1,1110,1.014,1112,1.02,1113,1.028,1114,1.04,1115,1.059)
 for j,s in enumerate(words):
  _,a,h=glyph(s,'headline');r=d['rows'][j]
  if f>=1110 and j>=2:
   x=946+(0 if j==3 else 2)+tween(1110,2,1113,4,1115,8);y=534+135.5*(j-5)*z-h*z/2;l=[11,31,72,239][j-2]
  elif j in k['rows'] and r[0]<1120:x,y,l=r
  elif f<863 and f>=829+3*j and j<=3:
   x=tween(829,1026,831,1006,834,988,840,966,850,948,860,946)+j*16;y=490+j*135;l=[240,72,31,11][j]
  else:continue
  if f<864:
   end=tween(829,1250,833,1385,838,1510,847,1720,864,2120)-j*105
   ctx.save();ctx.push_group();typeat(s,x,y+h/2,a,h,[238,72,31,11][j],'headline',True);pat=ctx.pop_group();ctx.set_source(pat);grad=c.LinearGradient(end-196,0,end,0);grad.add_color_stop_rgba(0,1,1,1,1);grad.add_color_stop_rgba(1,1,1,1,0);ctx.mask(grad);ctx.restore()
  else:typeat(s,x,y+h*z/2,a*z,h*z,l,'headline',True)
 if d['ptr']:
  x,y,w=d['ptr'][0];line(x,y,x+w,y);dot(x,y,4.5,0);dot(x,y,4.5,255,2);rect(x+w,y,12,12)
 else:rect(802,540,12,12)
def first():
 x=574.7;y=tween(916,455,918,471,920,493,922,511,923,529,925,539,927,543,931,553,969,553,975,512,983,480,1003,480,1008,499,1010,518,1012,526,1015,535,1020,540)
 b=tween(916,181,923,164,931,160,952,160,966,177,975,131,984,96,1004,97,1009,66,1012,128,1016,162,1022,182,1037,189,1042,177,1047,145,1054,137)
 cand=[n for n in d['nodes'] if abs(n[0]-575)<2 and 53<n[2]<199 and n[3]>.97*n[2]]
 if cand and (f<918 or 925<=f<=1038 or f>=1047):
  x,y,w,h,lv,_=min(cand,key=lambda n:abs(n[2]-b));b=w-(2.8 if 974<f<1011 else 4)
 if 876<=f<=1014:
  X=574;Y=tween(876,771,880,747,885,691,891,672,917,672,919,648,920,627,922,604,923,564,925,551,929,544,934,540,970,540,979,515,1001,515,1007,529,1014,584)
  w=tween(876,2,880,48,885,136,891,163,911,168,918,207,920,244,922,281,923,302,925,325,930,350,935,356,970,356,978,413,986,423,1002,432,1007,414,1010,271,1014,1)
  h=tween(876,1,880,29,885,89,890,104,910,107,916,119,918,146,920,210,922,251,923,294,925,324,931,351,936,356,970,352,978,297,985,280,1002,284,1007,214,1010,54,1014,1)
  base=tween(973,0,974,17,980,25,1007,25,1013,4,1014,0)
  if d['panel'] and not 918<=f<924 and f<1008:
   X,Y,w,h=max(d['panel'],key=lambda r:r[2]);w-=4;h-=4
   if w>413:w*=.813;h-=base;Y-=base/2
  r=min(18,w*.053);rect(X,Y,w,h,r,255,3.65)
  if 877<=f<=918:line(X,y+b*.55+14,X,Y-h/2-14,1.8)
  if 882<=f<=922:
   for j in range(3):
    l=between(882+j*2,893+j*2)*between(923,920)*245
    if l>1:line(X-w*.365,Y+(j-1)*24,X-w*.365+min(1,w/167)*(104-30*j),Y+(j-1)*24,3,l)
  if 923<=f<=975:text(rolling('ISOLATED VM',922,943),X-w/2+22,Y-h/2+31-24*between(969,976),19,230*between(977,972),'regular',True)
  if base>0:
   u=Y+h/2+1;r=w*.615;hh=base*.94
   ctx.move_to(X-r,u);ctx.line_to(X+r,u);ctx.line_to(X+r,u+hh*.4);ctx.line_to(X+r-18,u+hh);ctx.line_to(X-r+18,u+hh);ctx.line_to(X-r,u+hh*.4);ctx.close_path();finish(255,3.65)
   line(X-45,u,X-37,u+7,3);line(X-37,u+7,X+37,u+7,3);line(X+37,u+7,X+45,u,3)
   if h>44:
    rect(X,Y,w-31,h-31,6,15*between(973,980));rect(X,Y,w-31,h-31,6,90*between(973,980),1.35)
    if f<1010:text(rolling('$ capy worker start --local',974,1000),X,Y+h/2-60,17.15,240*between(973,980)*between(1010,1003))
 if 918<=f<941:hexagon(x,y,tween(918,189,920,206,923,222,927,235,936,253),2.6,255*between(940,925),r=.12)
 if 1004<=f<=1029:
  for j in range(2):
   target=tween(1004,7,1007,48,1009,131,1010,159,1014,225,1019,265,1026,284) * (1-j*.2)
   if f>=1010 and target>b:hexagon(x,y,target,3,250*between(1027+j*2,1016+j*2),r=.12)
 hexagon(x,y,b,3.95 if f<971 or f>1012 else 2.6,r=tween(829,.48,834,.26,840,.175))
 if f<=879:
  a=b/190
  for j,s in enumerate(('open','CLOSED','any')):typeat(s,x,y+(j-1)*36*a,[68,109,51][j]*a,[17,20,17][j]*a,(244 if j==1 else 93)*between(880,872),'regular')
 if 919<=f<=1046:
  r=tween(919,.7,924,7,930,10.8,969,10.8,980,6.2,1001,6.2,1005,9.8,1009,4,1017,10,1021,10.6,1041,10.6,1047,0);dot(x,y,r)
  if 1002<=f<1008:dot(x,y,tween(1002,.1,1006,4.5,1008,0),0)
 if f>=1043:
  ctx.save();hexagon(x,y,b,-1);ctx.clip();hexagon(x,y+tween(1043,154,1045,136,1048,67,1050,38,1055,0),b,0);ctx.restore()
def event():
 if not k['particle']:return
 x,y=k['particle'][0];w=tween(1008,28,1010,75,1015,109,1020,117,1033,117,1040,102,1044,64,1047,4)
 # Arrival along a quadratic path; pill trails on the same tangent.
 x0=tween(1014,-175,1025,-60,1038,40,1042,171,1044,327,1047,525);x1=tween(1008,55,1010,226,1014,351,1020,429,1027,464,1038,482,1044,512,1047,565)
 y0=tween(1008,787,1015,801,1020,826,1038,854,1042,833,1044,751,1047,586);y1=tween(1008,769,1010,749,1014,705,1020,655,1037,612,1044,598,1047,573)
 if x0<x<x1:
  t=(x-x0)/(x1-x0);z=(y-y0*(1-t)**2-y1*t*t)/(2*t*(1-t));z=min(y0+30,max(y1,z));ctx.move_to(x0,y0);ctx.curve_to(x0+(x1-x0)/3,(y0+2*z)/3,x1-(x1-x0)/3,(y1+2*z)/3,x1,y1);finish(250,2.1)
 dot(x,y,10.5);rect(x,y+45,w,40,20,0);rect(x,y+45,w,40,20,255,2)
 ctx.save();ctx.rectangle(x-w/2,y+25,w,40);ctx.clip();text(rolling('NEW PR',1010,1030),x+max(0,115-w)*.4,y+45,22);ctx.restore()
def agents():
 x=tween(1104,575,1110,570,1112,567,1113,564,1114,559,1115,552);y=539.8;z=1+(575-x)*.00253
 if f>=1056:hexagon(x,y,137*z,0)
 for j in range(6):
  a=j*pi/3-pi/2;u,v=cos(a),sin(a)
  def near(X,Y,R,lo=4,hi=85):
   return min((n for n in d['nodes'] if lo<=n[2]<hi and hypot(n[0]-X,n[1]-Y)<R and n[3]>=n[2]*.97 and n[4]<211),key=lambda n:hypot(n[0]-X,n[1]-Y),default=None)
  main=near(x+u*203*z,y+v*203*z,55,5 if f<1068 else 42)
  if not main:continue
  X,Y,b,h,col,_=main;B=b-2.6;hexagon(X,Y,B,2.7,121,r=min(.49,10/b))
  q=between(1040+j*1.6,1054+j*1.6);dist=hypot(X-x,Y-y);start=84*z;end=dist-B*.55-18;mid=(start+end)*.5;length=(end-start)*q*.5
  if length>0:line(x+(mid-length)*u,y+(mid-length)*v,x+(mid+length)*u,y+(mid+length)*v,1.8)
  if f<1067:continue
  for n in range(6):
   phi=a+(n-2.5)*pi/6;xx,yy=cos(phi),sin(phi);node=near(X+xx*75*z,Y+yy*75*z,12,4,37)
   if node:
    xx2,yy2,b2,h2,_,_=node;hexagon(xx2,yy2,b2-1.7,1.9,161,r=min(.48,6/b2));q=min(1,max(0,(b2-6)/21));l=22*q*z
    if l>1:line(X+(45*z-l/2)*xx,Y+(45*z-l/2)*yy,X+(45*z+l/2)*xx,Y+(45*z+l/2)*yy,1.8,246)

def label(x,y,w,h,s,pitch=25):
 if w<1:return
 rect(x,y,w,h);ctx.save();ctx.rectangle(x-w/2,y-h/2,w,h);ctx.clip();scale=h/71
 text(s,x-w*.5+16*scale,y,pitch/.602*scale,0,'bold',True);ctx.restore()
def route(x,y,B,X,Y,r,reverse=False,start=True,end=True):
 # Right-angle route with quarter-circle shoulders. Origin is a ring; landing a square.
 if X<=x:return
 a=1 if Y>y else -1;B=max(x,min(X,B));r=min(r,abs(Y-y)/2);r1=min(r,B-x);r2=min(r,X-B)
 ctx.move_to(x,y);ctx.line_to(B-r1,y);ctx.curve_to(B-r1*.448,y,B,y+a*r1*.448,B,y+a*r1);ctx.line_to(B,Y-a*r2);ctx.curve_to(B,Y-a*r2*.448,B+.448*r2,Y,B+r2,Y);ctx.line_to(X,Y);finish(235,1.92)
 for u,v,sq,en in ((x,y,reverse,start),(X,Y,not reverse,end)):
  if not en:continue
  if sq:rect(u,v,12,12)
  else:dot(u,v,5,0);dot(u,v,4.55,255,1.9)
def alert(x,y,b,p=1):
 hexagon(x,y,b,2.6);hexagon(x,y,b,0,max(1,p*255))
 if p>.1:text('!',x,y+2,b*.55,0,'bold')
def verifier():
 br=d['bracket'];x=tween(1119,960,1346,896,1347,915,1348,929,1349,939,1354,960);y=549.6;z=tween(1119,.11,1122,.39,1123,.44,1346,.46,1348,.44,1354,.396)
 if len(br)==2:
  x=(br[0][0]+br[1][0])/2;y=(br[0][1]+br[1][1])/2;z=(br[0][3]-3)/276
 elif f<1123:x=960
 for j in (-1,1):
  xx=x+j*148*z;h=137.6*z;ctx.move_to(xx-j*37*z,y-h);ctx.line_to(xx,y-h);ctx.line_to(xx,y+h);ctx.line_to(xx-j*37*z,y+h);finish(252,max(1.9,z*3.9))
 if f>=1121:
  b=max(1,201*z*tween(1121,.1,1124,.79,1135,1));b=next((n[2]-max(2.3,z*4) for n in d['nodes'] if abs(n[0]-x)<4 and abs(n[1]-y)<4 and abs(n[2]-b)<38),b)
  if f<1351:
   hexagon(x-.5,y,b,0,0,r=tween(1121,.5,1130,.17));hexagon(x-.5,y,b,max(2.3,z*4),r=tween(1121,.5,1130,.17))
  else:alert(x-.5,y,b,between(1350,1355))
 return x,y,z
def network():
 if f<1185:
  z=tween(1119,.68,1121,.695,1125,.818,1128,.856,1135,.93,1149,.982,1159,.993,1165,1,1184,1.01)
  ctx.save();ctx.push_group();typeat('VERIFIER',997,518,2250*z,597*z,tween(1119,1,1124,8,1132,17,1165,17,1171,6,1180,1),'headline');ctx.set_source(ctx.pop_group())
  fade=c.LinearGradient(0,0,1920,0);fade.add_color_stop_rgba(0,1,1,1,.36);fade.add_color_stop_rgba(.22,1,1,1,1);fade.add_color_stop_rgba(.77,1,1,1,1);fade.add_color_stop_rgba(1,1,1,1,.25);ctx.mask(fade);ctx.restore()
 x,y,z=verifier()
 if f<1185:
  for j in range(2):
   if f<1120+j:continue
   upper=j==1;Y=510 if upper else 589;X=tween(1120,1092,1139,1119,1150,1123,1160,1132,1167,1194,1171,1269,1174,1298,1177,1300,1180,1351,1182,1614) if upper else tween(1120,1091,1139,1119,1150,1123,1160,1146,1167,1239,1171,1320,1174,1338,1177,1465,1180,1816,1183,1950)
   B=tween(1122,1250,1137,1286,1153,1296,1175,1299,1182,1305)+(0 if upper else 40)
   if upper:
    U=tween(1121,1115,1125,1254,1130,1277,1132,1301,1136,1384,1141,1474,1145,1492,1156,1525,1168,1566,1174,1622,1179,1774,1184,1970);V=tween(1125,512,1127,397,1130,301,1132,235,1135,226,1145,216,1165,211);Y=tween(1122,515,1156,510,1172,510,1175,462,1178,311,1179,259,1180,211)
   else:
    U=tween(1121,1144,1124,1291,1127,1305,1131,1320,1134,1434,1138,1556,1143,1612,1165,1664,1172,1700,1179,1872,1182,2023);V=tween(1122,585,1124,675,1127,756,1130,775,1146,795,1174,799);Y=tween(1122,583,1156,589,1170,590,1173,687,1175,775,1176,799)
   cables=[q for q in k['cable'] if q[0]>1080 and q[2]>1200 and (q[3]<520 if upper else q[3]>570)]
   if (upper and f>=1182) or (not upper and f>=1180):continue
   if cables:
    L,R,C,T,D,lo,hi=cables[0];X=L+6;B=C if abs(B-C)<30 else B
    if upper:
     joined=lo<198;V=lo+(31 if joined else 5);Y=hi-6 if f<=1178 else V
    else:
     joined=hi>812;V=hi-(31 if joined else 5);Y=lo+6 if f<1177 else V
    U=R-(63 if joined else 5)
   if 1176<=f<=1181 and upper:U=tween(1176,1639,1177,1668,1178,1704,1179,1746,1181,1878)
   route(X,Y,B,U,V,34,True)
   if f>=1141-j:
    w=tween(1141,4,1145,39,1152,55);hexagon(U+34,V,w,2.6)
 # North-west node turns into the vulnerability.
 if f<1262:
  X=tween(1137,310,1145,297,1165,281,1173,289,1179,329,1182,368,1185,439,1186,493,1187,547,1190,618,1195,687,1205,707,1217,707,1221,721,1225,784,1228,855,1233,892,1237,896,1241,891,1246,869,1250,822,1253,709,1256,545,1261,49)
  Y=tween(1138,291,1166,280,1176,292,1182,323,1185,358,1187,411,1190,446,1195,480,1205,490,1220,490,1229,496)
  n=next((n for n in d['nodes'] if abs(n[0]-X)<49 and abs(n[1]-Y)<15 and 12<n[2]<74),None)
  if n:X,Y=n[:2]
  b=n[2]-2.6 if n else tween(1136,1,1142,44,1153,55,1181,56,1198,68,1244,68,1256,20,1260,0)
  if f<1257:
   left=X+tween(1120,332,1125,321,1132,146,1139,42,1148,35,1205,46);right=x-167*z
   B=tween(1122,659,1132,625,1149,603,1167,599,1179,630,1185,716,1187,786,1191,859,1200,895,1216,898,1224,930,1232,998,1241,994,1248,953,1253,812,1257,585)
   if f<1124:Y=tween(1119,548,1121,483,1124,319)
   if f<1137:left=tween(1119,715,1121,662,1124,638,1128,523,1132,444,1137,376)
   if f>1247:right=tween(1247,998,1253,811,1257,576)
   if f>1252:y=tween(1252,549,1257,501)
   route(left,Y+1.5,B,right,y-.5,30)
  if f>=1137 and b>2:alert(X,Y,b,between(1193,1197)) if f>=1194 else hexagon(X,Y,b,2.6,r=tween(1137,.48,1146,.17))
  if f>=1171:
   U=tween(1170,-155,1183,22,1185,61,1187,169,1190,240,1194,301,1204,328,1237,325,1245,299,1250,225,1253,72,1257,-168,1261,-600);V=Y+184.5
   n=next((n for n in d['nodes'] if abs(n[0]-U)<40 and abs(n[1]-V)<14 and 30<n[2]<102),None)
   if n:U,V=n[:2];hexagon(U,V,n[2]-2.5,2.6)
   B=U+240;L=tween(1171,184,1173,151,1177,168,1182,169,1185,217,1187,302,1190,353,1195,378,1204,388,1210,387,1238,383,1245,358,1250,284,1253,132,1258,-203);T=tween(1171,285,1175,340,1178,462,1182,507,1187,596,1193,659,1205,675,1230,681)
   if f<=1185:B=tween(1171,151,1175,155,1178,170,1182,227,1185,297)
   route(L,T,B,X-47,Y,32,False,f>1173)
   if f>=1229:
    q=tween(1229,689,1235,723,1241,720,1245,699,1250,626,1253,472,1256,286,1259,133,1261,0);rect(q,Y,30,13,0,0);line(q-11,Y+21,q+11,Y-21,3.3)
   if 1180<=f<=1227:text(rolling('VULN #0412',1179,1210) if f<1219 else rolling('FOUND BY',1218,1232),X,Y+71,22,236,'bold')
   if 1228<=f<1261:
    s=between(1260,1253);text(rolling('FOUND BY',1227,1234),X-35,582,22,241*s);rect(X+70,582,92*between(1228,1236)*s,22,0,238)
   if f>=1185:
    if f<1231:text(rolling('W-0412',1186,1212),U,V+85,24,218)
    if f>=1225:rect(U,765,88*between(1224,1236),22,0,162)
  for u,v,w,h in k['tags']:
   if h<54 or (f>=1256 and u>1000):continue
   s=rolling('verifier',1131,1148) if u>800 and f<1184 else rolling('vulnerability',1181,1207) if f<1230 else 'blind'
   line(u,v+h/2,u,v+h/2+(46 if s=='verifier' else 28),1.6);label(u,v,w,h,s)
  for u,v,w in d['dots']:
   if w>=10 and (u<800 and v<740 or u>1200 and f<1185):dot(u,v,(w+4)*.475)
 if f>=1256:process(x,y,z)

def process(x,y,z):
 if f<=1295:
  scale=tween(1256,.633,1257,.737,1259,.85,1262,.929,1266,.987,1276,1,1287,.99,1291,.953,1293,.871,1295,.83)
  corners=[n for n in d['nodes'] if 600<n[0]<760 and n[1]<390 and n[2]>34]
  if corners:scale=(960-corners[0][0])/347
  l=255*between(1255,1262)*between(1296,1291);ctx.save();ctx.translate(960,550);ctx.scale(scale,scale)
  ctx.set_dash([9,9]);rect(0,0,747,497,16,l*.39,1.8);ctx.set_dash([])
  for j in range(4):
   sx=1 if j in [0,3] else -1;sy=1 if j<2 else -1;ctx.save();ctx.scale(sx,sy);ctx.move_to(319,250);ctx.line_to(358,250);ctx.curve_to(368,250,375,243,375,233);ctx.line_to(375,195);finish(l,5);ctx.restore()
  text(rolling('ISOLATED. NO NETWORK',1259,1276),-345,-217,22.8,l*.95,'regular',True)
  s='reproducing...'[:int(14*between(1256,1273))];text(s,-345,179,25,l,'regular',True)
  r=between(1265,1272);u=230+(1-r)*34;ctx.save();ctx.rectangle(-373,-247,746,494);ctx.clip();text('REPRODUCED',-310,u,25,l,'regular',True);line(-342,u,-338,u+8,2.6,l);line(-338,u+8,-327,u-8,2.6,l);ctx.restore();ctx.restore()
 if 1257<=f<=1345:
  nx=tween(1256,1125,1281,1125,1289,1153,1293,1229,1298,1312,1308,1333);b=tween(1256,1,1260,48,1266,72,1278,81,1291,96,1295,129,1304,156,1332,156,1339,93,1345,1)
  for X,Y,B,h,l,m in d['nodes']:
   if abs(X-nx)<43 and abs(Y-y)<8 and B>12 and abs(B-b)<30:b=B-2.8;nx=X;break
  if f<1296:alert(nx,y,b,between(1296,1292))
  else:hexagon(nx,y,b,3.1,r=tween(1337,.17,1345,.48))
 if 1286<=f<1350:
  chord=tween(1286,15,1290,78,1292,194,1295,370,1299,485,1307,535,1331,535,1336,502,1340,419,1345,176,1349,0)
  center=tween(1286,1000,1309,980,1332,980,1340,1019,1345,1117,1349,1162)
  for j in (-1,1):
   height=chord*.163*j;ctx.set_dash([8,8]);ctx.move_to(center-chord/2,550);ctx.curve_to(center-chord/6,550+height*4/3,center+chord/6,550+height*4/3,center+chord*.5,550);finish(223,1.9);ctx.set_dash([])
  for u,v,w in d['dots']:
   if 437<v<656 and 720<u<1200 and w>=7:dot(u,v,6.8)
  if 1304<=f<=1338:
   val=248*between(1303,1310)*between(1340,1333);off=tween(1304,73,1311,24,1320,0,1330,-51,1338,-72)
   text('CHALLENGE  →',968+off,423,26,val);text('←  DEFEND',985-off,680,26,val*.7)
 if f>=1293:
  size=23.5*tween(1334,1,1345,.926,1354,.942);q=between(1292,1298)
  s=rolling('VERIFIER',1293,1312) if f<1336 else rolling('CONFIRMED',1338,1351)
  text(s,x,y+104*z+68-16*between(1343,1352),size,195*q)
  if f<=1344:text(rolling('WORKER',1293,1320),nx,699,size,219*q*between(1344,1338))
 if 1256<=f<=1342:
  for X,Y,b,h in k['tags']:
   if X<1150 or h<34 or abs(Y-355)>190:continue
   if f<=1295:line(X-b/2-5,Y+h/2+3,X-b/2-20,Y+h/2+16,1.3);label(X,Y,b,h,'isolated env')
   else:line(nx,Y+h/2,nx,y-105,1.3,152);label(X,Y,b,h,'adversarial review')
 if f>=1343:swarm(x,y)

def swarm(x,y):
 # Clockwise rotation of 3 interleaved elliptical orbits with a slight current in each trajectory.
 orbit=[(1280,578,1,1352),(1304,742,0,1347),(1160,932,0,1343),(925,794,1,1361),(692,822,0,1349),(445,720,0,1343),(639,531,1,1359),(610,368,0,1350),(753,170,0,1343),(997,306,1,1362),(1226,277,0,1348),(1473,376,0,1343)]
 s=tween(1343,.6,1350,.93,1358,.98,1370,1,1384,1,1389,.979,1393,.91,1396,.793);a=(f-1382)*.00565
 for j,(u,v,solid,start) in enumerate(orbit):
  q=between(start-1,start+11);q=1-(1-q)**2
  if q<=0:continue
  U,V=(u-960)/530,(v-550)/392
  X=x+s*530*(U*cos(a)-V*sin(a));Y=y+s*392*(V*cos(a)+U*sin(a))
  n=next((n for n in k['flare'] if abs(n[0]-X)<43 and abs(n[1]-Y)<40 and n[2]>14 and n[3]==solid),None)
  if n:X,Y=n[:2]
  dx,dy=X-x,Y-y;L=hypot(dx,dy);off=.127;cx=x+.5*dx-off*dy;cy=y+.5*dy+off*dx
  def pt(t):return (x*(1-t)**2+2*cx*t*(1-t)+X*t*t,y*(1-t)**2+2*cy*t*(1-t)+Y*t*t)
  a0=66*s/L;b0=(1-34*s/L-a0)*q+a0
  ctx.move_to(*pt(a0));ctx.set_dash([8.3,8]);
  for ii in range(1,32):ctx.line_to(*pt(a0+(b0-a0)*ii/31))
  finish(203,1.8);ctx.set_dash([])
  if n:
   b=n[2]-1.9;hexagon(X,Y,b,0 if solid else 2.1,r=min(.49,9/b))
  if j==0 and f>1355:
   Z=tween(1355,0,1359,71,1363,116,1368,144,1376,155,1385,155,1396,116);u=X+36*s;v=Y-53*s
   line(X+28*s,Y-12*s,u+17*s,v+35*s,1.5);label(u+17*s+Z/2,v,Z,70*s,'swarm')
  for u,v,w in d['dots']:
   t=((u-x)*dx+(v-y)*dy)/L**2;px,py=pt(t)
   if a0-.02<t<b0+.02 and 4<=w<=10 and hypot(u-px,v-py)<18:
    dot(px,py,(w+4)*.49);break

def render(frame):
 global f,ctx,d,k
 f=frame
 while f>829 and P[f]['hold']:f-=1
 d=P[f];k=K[f];a=np.zeros((H,W),np.uint8);surface=c.ImageSurface.create_for_data(a,c.FORMAT_A8,W,H);ctx=c.Context(surface);ctx.set_line_join(c.LINE_JOIN_ROUND);ctx.set_line_cap(c.LINE_CAP_ROUND)
 backdrop()
 if f<1117:
  menu()
  if f<1056:first()
  if 1008<=f<=1046:event()
  if f>=1043:agents()
 elif f>1118:network()
 surface.flush();factor=tween(1112,1,1113,.94,1114,.796,1115,.65,1117,.08,1119,1,1386,1,1387,.96,1388,.85,1389,.724,1391,.57,1392,.42,1393,.28,1395,.139,1396,.04)
 return cv.convertScaleAbs(cv.GaussianBlur(a,(5,5),.69),alpha=factor)
if __name__=='__main__':
 dest=sys.argv[1] if len(sys.argv)>1 else 'core.mp4'
 proc=sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','gray','-s','1920x1080','-framerate','24000/1001','-i','-','-an','-c:v','libx264','-threads','5','-crf','14','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',dest],stdin=sp.PIPE)
 frames=json.load(open('../frames.json'))
 proc.stdin.write(bytes(2*1920*1080))
 for i in range(2250,2703):proc.stdin.write(render(frames[str(i)]))
 proc.stdin.close();sys.exit(proc.wait())
