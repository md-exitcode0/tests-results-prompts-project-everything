# Drawing cues evaluated inside bookends.py's canvas.
def mark(s):
 def L(*a,w=3,v=255):line(list(zip(a[::2],a[1::2])),w,v)
 if s in ('REACT','ELECTRON'):
  dot(0,0,2.6)
  for i in range(3):
   c.save();c.rotate(pi*i/3+(.35 if s=='ELECTRON' else 0));line([(19*cos(t),7*sin(t)) for t in np.linspace(0,2*pi,55)],1.6 if s=='REACT' else 1)
   if s=='ELECTRON':dot(19,0,2,255,1)
   c.restore()
 elif s=='VITE':L(-10,-18,14,-18,6,-6,20,-6,0,18,0,7,-11,7,-5,-6,-19,-6,w=0)
 elif s=='FLUTTER':L(-16,1,3,-18,15,-18,-10,7,w=0);L(-8,9,3,-2,15,-2,4,9,15,19,3,19,w=0)
 elif s=='VSCODE':L(-17,-8,12,15,15,13,15,-13,11,-15,-17,8,w=6)
 elif s=='PYTORCH':line([(14*cos(t),3+14*sin(t)) for t in np.linspace(-.56,3.9,50)],4);L(-10,-6,-1,-16,w=4);dot(6,-10,2.3)
 elif s=='KUBERNETES':
  line([(20*cos(t),20*sin(t)) for t in np.arange(7)*2*pi/7-1.795],0);dot(0,0,11,0,2.4)
  for t in np.arange(7)*2*pi/7:L(0,0,15*sin(t),-15*cos(t),w=2,v=0)
 elif s=='RUST':
  line([((19+2*(i%2))*cos(i*pi/31),(19+2*(i%2))*sin(i*pi/31)) for i in range(62)],0);dot(0,0,15,0);text('R',-12,-10,24,20,255,S)
 elif s in ['NEXT.JS','ANSIBLE','DENO']:
  dot(0,0,19)
  if s=='NEXT.JS':L(-7,7,-7,-7,12,15,w=2.6,v=0);L(7,-7,7,5,v=0)
  elif s=='ANSIBLE':L(-8,8,0,-10,8,8,-4,0,w=2.6,v=0)
  else:dot(-2,2,11,0);dot(5,2,8,0);dot(-1,-5,2);dot(-7,14,8,0)
 elif s=='NODE':hexagon(0,0,19,255,2.5,.05);text('JS',-10,-7,20,14,255,S)
 elif s=='TENSORFLOW':L(-17,-9,-1,-18,-1,19,-7,15,-7,-7,-17,-2,w=0);L(1,-18,17,-9,17,-2,7,-7,7,-1,13,2,13,8,7,5,7,15,1,19,w=0)
 elif s=='GRAFANA':
  line([((18+2*cos(9*t))*cos(t),(18+2*cos(9*t))*sin(t)) for t in np.linspace(0,2*pi,99)],0);line([(4+(15-t*1.4)*cos(t),2-(15-t*1.4)*sin(t)) for t in np.linspace(0,9,90)],4,0)
 elif s=='SVELTE':
  for i in [-1,1]:c.save();c.translate(0,i*6);c.rotate(-.54);roundpath([(-14,-9),(14,-9),(14,9),(-14,9)],.44);rgb(255);c.set_line_width(4);c.stroke();c.restore()
 elif s=='REDIS':
  L(-16,14,6,-10,w=7);line([(-12,-9),(-3,-14),(6,-15),(12,-11),(11,-5),(6,0),(-2,1),(2,10),(7,13),(13,11),(17,5)],6)
 else:
  label={'DJANGO':'dj','GO':'GO'}[s];text(label,-16,-16 if s!='GO' else -7,32,33 if s!='GO' else 14,255,S)
  if s=='GO':L(-19,-2,-24,-2,w=1);L(-18,1,-22,1,w=1)
nodes=[('ELECTRON',644,303,'electron',108),('RUST',1649,439,'rust-lang',109),('VSCODE',1350,579,'microsoft',110),('NODE',1096,826,'nodejs',111),('NEXT.JS',1449,376,'vercel',111),('REDIS',510,494,'redis',112),('SVELTE',790,798,'sveltejs',112),('DJANGO',1456,729,'django',114),('FLUTTER',456,708,'flutter',114),('GO',454,888,'golang',115),('TENSORFLOW',1415,881,'tensorflow',116),('KUBERNETES',1128,282,'kubernetes',117),('PYTORCH',1495,171,'pytorch',118),('ANSIBLE',180,654,'ansible',119),('REACT',1012,131,'facebook',120),('GRAFANA',429,338,'grafana',121),('VITE',757,113,'vitejs',122),('DENO',906,957,'denoland',123)]
def network(n):
 canvas();p=interp(n,79,11,80,49,82,87,84,99,87,113,90,120,95,136,100,140,157,140)
 for j,(r,g) in enumerate([(433,12),(303,32),(150,139)]):
  rr=r*(.91+.09*ease(n,79,93))+5*sin(.12*(n-97)+j)
  if j==2:c.set_dash([3,7],n*.9)
  hexagon(960,540,rr,1.35*g*ease(n,76,84 if j!=2 else 95),1.5,.29);c.set_dash([])
 if 80<=n<=111:
  x=interp(n,80,694,82,617,85,580,90,543,95,525,99,506,101,477,104,429,106,348,108,287,109,203,110,73,111,-170);spacing=interp(n,80,84,85,75,90,61,98,53,111,52)
  for i,d in enumerate('200'):text(d,x+i*spacing,234,43,94,255*ease(n,77+i*2.6,90+i*2.6))
  x=interp(n,80,1207,82,1212,85,1263,87,1289,93,1316,99,1342,102,1387,105,1443,108,1538,109,1613,110,1728,111,1940);text('PROJECTS',x,832,373,94,255*ease(n,79,94))
 for s,x,y,handle,start in nodes:
  start+=0 if s in ('ELECTRON','RUST','NEXT.JS') else 3
  t=ramp(n,start-2,start+1);f=1-(1-ramp(n,start-1,start+8))**3
  if not t:continue
  drift=.63+.37*(1-(1-ramp(n,start-1,start+16))**2)+.003*sin((n-start)*.16);X=960+(x-960)*drift;Y=540+(y-540)*drift
  line([(960,540),(960+(X-960)*t,540+(Y-540)*t)],1.16,156*t)
  if f<.01:continue
  c.save();c.translate(X,Y);c.scale(f,f);hexagon(0,0,43.5,249,2.4,.16,0);mark(s);c.restore()
  left=x<960 and s!='DENO';ww=sum(6 if ch in 'I.' else 15 if ch in 'WM' else 11 for ch in s);hw=(1+len(handle))*9;op=ease(n,start+1,start+7);shift=(1-op)*18+50
  text(s,X-shift-ww if left else X+shift,Y-16,ww,19,248*op);text('@'+handle,X-shift-hw if left else X+shift,Y+6,hw,14,158*op,M)
 fill=ease(n,102,107);hexagon(960,540,p*.635,250,2.2,.17,252*fill);dot(960,540,11,255*(1-fill));return finish()
def capy():
 c.save();c.translate(-42,-42);c.move_to(34,12);c.curve_to(43,-2,50,1,58,12);c.curve_to(73,6,87,18,80,32);c.curve_to(88,63,55,82,34,81);c.curve_to(-3,80,-15,30,34,12);rgb(255);c.set_line_width(4.6);c.stroke()
 c.move_to(35,18);c.curve_to(46,2,48,11,53,18);c.curve_to(63,19,67,13,71,19);c.curve_to(75,24,69,26,70,29);c.curve_to(83,60,26,88,13,61);c.curve_to(5,44,15,27,35,18);c.fill();rgb(0);c.move_to(17,42);c.curve_to(22,49,26,48,34,47);c.move_to(24,48);c.line_to(21,60);c.move_to(44,39);c.curve_to(47,36,51,35,56,36);c.stroke();c.restore()
def lockup(n):
 canvas();x=interp(n,1628,1101,1629,960,1630,902,1631,862,1633,830,1635,784,1637,766,1639,737,1641,716,1644,701,1648,685,1651,668,1655,643,1659,618,1663,606,1666,604,1676,609,1692,611);z=interp(n,1628,1.16,1631,1.1,1644,1.026,1663,1,1692,.96);right=interp(n,1628,1090,1644,1079,1649,1077,1655,1046,1663,1004,1684,989,1735,989);h=65*z;y=539.5-h/2
 line([(x,y+h),(x+25*z,y),(x+34*z,y),(x+9*z,y+h)],0)
 c.save();c.move_to(x+33*z,y-5);c.line_to(1510,y-5);c.line_to(1510,y+h+5);c.line_to(x+5*z,y+h+5);c.close_path();c.clip();text('SWARM WITH',right-361*z,y-1,361*z,h+2);c.restore()
 t=1-(1-ramp(n,1643,1657))**3
 if t>0:c.save();c.translate(right+64*z,539);c.scale(t*z,t*z);capy();c.restore()
 for i,ch in enumerate('capy'):
  opacity=ease(n,1651+i*2,1669+i*2);text(ch,right+(126+50*i)*z,y+9*z,(46,47,49,51)[i]*z,(52 if i<2 else 66)*z,254*opacity,S)
 return finish()
