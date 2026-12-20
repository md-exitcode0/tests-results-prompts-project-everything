"""Render the two live title passages from restored plates. Frames at 30 fps."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bookends as b
import cv2 as cv,numpy as np
from PIL import ImageFont
from bookends import interp,ease,ramp,text,hexagon,line,roundpath
font=ImageFont.truetype(b.B,196)
def reveal(n,s,x,y,w,h,start,step,bottom,lag=0):
 c=b.c;c.save();c.rectangle(x-8,y-5,w+20,bottom-y+5);c.clip()
 k=w/font.getlength(s)
 for i,ch in enumerate(s):
  if ch==' ':continue
  t=n-start-i*step
  if t<0:continue
  dy=(bottom-y)*(1-ramp(t,0,8))**3+lag*(1-ramp(t,0,22))**3
  width=font.getlength(ch)*k;dx=font.getlength(s[:i])*k
  text(ch,x+dx+width*.055,y+dy,width*.905,h*(.3 if ch=="'" else 1))
 c.restore()
def badge(n,first):
 c=b.c;t=n-(341 if first else 349)
 if t<0:return
 x=439 if first else 1500;y=575;sgn=1 if first else -1
 c.save();c.translate(x,y);c.scale(sgn,1)
 size=1 if first else 1-(1-ramp(t,-.4,6))**2
 c.scale(size,size);u=1-(1-ramp(t,2,22))**3
 left=-49-99*u;right=49+164*u;h=54
 p=[(left,-26),(left+32,-h),(left+49,-h),(right-49,-h),(right-32,-h),(right,-26),(right,26),(right-32,h),(right-49,h),(left+49,h),(left+32,h),(left,26)]
 if u<.001:hexagon(0,0,56,253,3,.27)
 else:
  roundpath(p,.19);b.rgb(251);c.set_line_width(3.1);c.stroke_preserve();c.clip();c.scale(sgn,1)
  if first:
   for ch,dx,w in zip('NALIN',[0,45,88,124,143],[31,34,26,11,31]):text(ch,left+31+dx+23*(1-u),-32,w,68)
  else:
   for ch,dx,w in zip('JUSTIN',[0,32,75,116,155,181],[20,30,30,31,11,31]):text(ch,-92+dx-102*(1-u),-33,w,68)
 c.restore()
def rails(n):
 c=b.c;top=interp(n,440,662,441,662,442,850,443,942,444,995,445,1028,446,1028,447,1049,448,1063,451,1080)
 for x in (61,1826):line([(x,0),(x,top)],1.4,135)
 if n<452:return
 y=interp(n,452,830,453,679,454,583,455,513,456,513,457,459,458,415,459,379,460,349,461,349,462,324,463,302,464,283,465,266,466,266,467,251,468,238,469,227,470,217,471,217,472,209,473,201,474,194,475,189,476,189,477,184,478,179,479,176,480,173,481,173,482,170,483,168,484,167,485,166,487,165)
 z=interp(n,457,862,458,749,459,694,460,652,461,652,462,622,463,600,464,582,465,568,466,568,467,557,468,548,469,540,470,534,471,534,472,529,474,521,476,518,478,513,481,510,487,507)
 for k in [y,y+210]+([z,z+211] if n>=457 else []):
  line([(76,k),(1811,k)],1.45,119)
  for x in (61,1826):
   c.save();c.rectangle(x-17,k-19,34,38);c.clip();c.set_operator(b.cairo.OPERATOR_CLEAR);c.paint();c.restore();hexagon(x,k,17,251,2.2,.24)
 x=interp(n,452,673,453,560,454,491,455,436,456,436,457,392,458,354,459,322,460,294,461,294,462,270,463,249,464,229,465,212,466,212,467,197,468,184,469,172,470,161,471,161,472,151,473,143,474,135,475,129,476,129,477,123,478,118,479,114,480,110,481,110,482,107,484,104,487,103)
 text('CAPY',x,y+28,332,158)
 if n>=457:
  x=interp(n,457,792,458,883,459,949,460,995,461,995,462,1031,463,1060,464,1083,465,1103,466,1103,467,1120,468,1134,469,1147,470,1157,471,1157,472,1167,474,1182,476,1188,478,1197,481,1203,484,1209,487,1211)
  text('SWARMS',x,z+24,567,157)
def frame(i,f,m):
 if not(270<=i<392 or 440<=i<488 or 700<=i<765):return f
 n=i-int(i%5==1) if i>=440 else i-int(i%5==2)
 b.canvas()
 if i<341:
  reveal(n,'A SINGLE AGENT',56,342,716,108,270,.94,496,72)
  reveal(n,"COULDN'T HAVE DONE THIS",59,484,1181,108,282,.98,659,54)
 elif i<392:badge(n,True);badge(n,False)
 elif i<488:
  rails(n)
  if i>=452:
   box=np.s_[128:556,1050:1310];k=(1-m[box].astype('f')/255)[:,:,None];q=f[box];f[box]=q+(cv.GaussianBlur(q,(5,23),1.2,sigmaY=6).astype('f')-q)*k
 else:
  reveal(n,'WHAT',1250-18*(1-ramp(n,700,721))**2,261,264,106,699,1.15,367,31)
  reveal(n,'EXACTLY',1244,385,386,107,713,1.1,495,27)
  reveal(n,'IS',1659,385,82,107,734,1,495)
  reveal(n,'A SWARM?',1372,509,476,107,735,1.09,618,22)
 a=b.finish()[:,:,0].astype('f')/255
 if i<341:
  yy,xx=np.ogrid[:1080,:1920];a*=np.clip((631-.213*(xx-774)-yy)/52,0,1);m=cv.GaussianBlur(m,(0,0),4.8)
 a*=1-m.astype('f')/255
 return (f+(255-f)*a[:,:,None]).astype('uint8')
def closeup(n,f,m):
 b.canvas();c=b.c
 for x in (61,1826):line([(x,0),(x,1080)],1.2,123)
 def guide(y):
  line([(76,y),(1811,y)],1.35,109)
  for x in (61,1826):
   c.save();c.rectangle(x-17,y-18,34,36);c.clip();c.set_operator(b.cairo.OPERATOR_CLEAR);c.paint();c.restore();hexagon(x,y,17,251,2.2,.24)
 def row(s,x,y,w,h=156):
  guide(y-30);guide(y+180)
  if s:text(s,x,y,w,h)
 if n<1496:
  if n<837:
   y=interp(n,829,1120,830,910,831,792,832,724,833,677,834,642,835,617,836,555)
   z=interp(n,829,1150,834,640,836,641)
   if n>=830:guide(y)
   if n>=835:guide(z)
   if n==836:
    c.save();c.rectangle(84,y,720,z-y);c.clip();text('DATA THEFT',98,554,754,154);c.restore()
  if 837<=n<882:
   y=interp(n,837,520,840,472,843,451,846,438,849,429,852,423,855,413,857,396,858,381,859,358,860,330,861,304,862,284,863,269,864,257,866,239,870,211,872,194,874,173,876,142,878,94,879,57,880,1,881,-84)
   guide(max(y-31,510) if n==837 else y-31);guide(min(641,y+179))
   if n<864:
    x=interp(n,837,98,852,99,855,130,856,155,857,194,858,255,859,350,860,470,861,578,862,660,863,723)
    c.save();c.rectangle(0,0,986,641);c.clip();text('DATA THEFT',x,y,754,154);c.restore()
   if n>=860:
    r=interp(n,860,1188,861,1294,862,1383,863,1452,864,1506,866,1586,868,1643,870,1685,872,1716,874,1740,876,1758,878,1771,881,1783)
    c.save();c.rectangle(955,0,930,1080);c.clip();text('OUTAGES',r-564,y-5,564,158);c.restore()
  if n>=881:
   x=interp(n,881,886,882,737,883,604,884,516,886,401,888,325,891,249,894,198,897,163,900,138,903,121,906,110,909,103,912,101)
   y=interp(n,881,790,882,621,883,521,884,455,886,370,888,318,891,271,894,244,897,227,900,216,903,210,906,206,909,204,912,203)
   row('HUMAN' if n>=882 else '',x,y,462)
  if n>=884:
   y=interp(n,884,888,885,783,886,711,887,668,888,638,891,588,894,563,897,550,900,543,903,539,906,537,912,536)
   r=interp(n,884,1190,887,1433,888,1484,891,1590,894,1659,897,1705,900,1738,903,1760,906,1775,912,1787)
   row('LIVES' if n>=887 else '',r-350,y,350)
 else:
  if n>=1502:
   x=interp(n,1502,678,1503,558,1506,390,1509,292,1512,227,1515,181,1518,149,1521,126,1524,112,1527,104)
   y=interp(n,1502,860,1503,708,1506,488,1509,378,1512,311,1515,267,1518,237,1521,217,1524,204,1527,197,1530,194)
   row('SAY HELLO',x,y,703,158)
  if n>=1517:
   r=interp(n,1517,1215,1518,1380,1519,1476,1521,1613,1524,1685,1527,1728,1530,1756,1533,1774,1536,1785,1538,1788)
   y=interp(n,1517,899,1518,786,1519,724,1521,648,1524,595,1527,564,1530,549,1533,540,1536,534,1538,532)
   row('CAPTAIN' if n>=1519 else '',r-535,y,535)
 a=b.finish()[:,:,0].astype('f')/255*(1-m.astype('f')/255)
 return (f+(255-f)*a[:,:,None]).astype('uint8')
def stream(name,start,end,offset=None):
 import json
 poses=json.load(open('frames.json'));last=-1
 v,h=[cv.VideoCapture('plates/'+name+suffix+'.mp4') for suffix in ('','-hold')]
 for i in range(start,end):
  t=i if offset is None else poses[str(i)]
  while last<t-(start if offset is None else offset):
   ok,f=v.read();ok2,m=h.read();assert ok and ok2;last+=1
  yield (closeup if offset is None else frame)(t,f.copy(),m[:,:,0].copy())
 v.release();h.release()
if __name__=='__main__':
 for args in [('theft',829,913),('hello',1496,1539),('field',126,390,158),('question',913,966,700)]:b.encode(args[0]+'.mp4',stream(*args),13)
