"""Prism | 1107 frames at 30fps. See README.txt. No input files or sampled sounds.
All times are in seconds from frame zero. Levels are per-voice, pre-bus, in dB.
"""
import json
from pathlib import Path
import subprocess
import numpy as np
from numpy import sin, exp, pi
from scipy import signal
import soundfile as sf

S = 48000
N = 1107 * 1600
TAU = 2*pi
rng = np.random.default_rng(7284)
u = rng.uniform
clock = np.arange(N)/S
sub, bow, keys, drums, air, fx, send, echo = [np.zeros((N,2),dtype='f') for _ in range(8)]

def db(v): return 10**(v/20)
def freq(n): return 440*2**((n-69)/12)
def time(d): return np.arange(round(d*S))/S
def ph(f): return TAU/S*np.cumsum(f)
def env(t,*args): return np.interp(t,args[::2],args[1::2])
def ends(t,a,r): return np.minimum(1,t/a)*np.minimum(1,(t[-1]-t)/r)
def bp(x,l,h,order=2): return signal.sosfilt(signal.butter(order,[l,h],'bandpass',fs=S,output='sos'),x,axis=0)
def noise(t,l,h):
    x=bp(rng.standard_normal(t.size),l,h,3)
    return x/np.std(x)
def drift(t,rate):
    size=max(3,round(t[-1]*rate)+1)
    return np.interp(t,np.linspace(0,t[-1],size),rng.standard_normal(size))

def play(dest,a,x,g,p=0,room=0,dly=0):
    k=round(a*S); i=max(0,-k); j=min(len(x),N-k)
    if j<=i: return
    v=x[i:j]*db(g); p=p if np.isscalar(p) else p[i:j]
    for c,sg in enumerate((-1,1)):
        z=v*np.sqrt(1+sg*p)
        dest[k+i:k+j,c]+=z
        if room: send[k+i:k+j,c]+=room*z
        if dly: echo[k+i:k+j,c]+=dly*z

# Detuned strings gradually opening from flautando to spiccato. Independent bow
# strokes, pickup delays, pitch wander and slight grain on the leading edge.
def section(a,n,d,g,p,edge=.1,br=.5):
    t=time(d+.17)
    for det,offset in [(-10,-.52),(2,.03),(11,.55)]:
        f=freq(n)*2**((det+drift(t,8)*3+5*sin(u(27,35)*t+u(0,6))-8*exp(-t/.04))/1200)
        h=ph(f)+u(0,6.28)
        x=sin(h)
        for k in range(2,13):
            weight=(1 if k%2 else .83)*(.61+.32*br)**(k-1)/k
            x+=weight*sin(h*k+u(-.1,.1))
        x+=noise(t,900,4900)*(.009+.043*br*exp(-t/.043))
        e=env(t,0,0,edge*.5,.31,edge,1,min(edge+.11,d),.74,d,.71,d+.17,0)
        play(bow,a+u(-.009,.009),x*e*(1+.06*drift(t,12)),g-5.5,p*.55+offset,.54,.07)

def stringbed(a,d,notes,g,sw=.18):
    for i,n in enumerate(notes):
        section(a+i*.008,n,d,g+[-1,0,-2,-3,-6,-9][i],[-.32,.13,.4,-.42,.18,.68][i],sw,.47)

# Short hollow synth pick: pitch transient, closing lowpass via partial decay,
# plus a second tine which is audible only on the brighter strokes.
def pick(a,n,g,p,d=.14,b=.6,wet=.25):
    t=time(d+.14)
    f=freq(n+u(-.05,.05)); h=TAU*f*(t+.00045*(1-exp(-t/.013)))
    x=sin(h+.18*b*exp(-t/.046)*sin(h*2.01))
    for j,w in enumerate([.47,.27,.18,.10,.059,.042,.026],2):
        x+=w*b*sin(h*j*(1+.00023*j))*exp(-t*(j-1)*6)
    x+=b*(.13*sin(h*4.11)*exp(-t/.035)+.038*noise(t,1650,6600)*exp(-t/.005))
    x*=exp(-t/(d*.49))*ends(t,.004,.09)
    play(keys,a,x,g,p,.31,wet)

def breathe(a,n,d,g,p):
    # A reed moving through two formants, softly bending on held notes.
    t=time(d+.16); bend=.004*sin(32*t+u(-pi,pi))+.002*drift(t,8)-.016*exp(-t/.034)
    h=ph(freq(n)*(1+bend)); v=1+.07*drift(t,13)
    x=sin(h)+.39*sin(2*h+.4)+.21*sin(3*h)+.21*sin(4*h)*exp(-t/.14)+.1*sin(h*5)
    play(keys,a,x*v*env(t,0,0,.026,.32,.056,1,d,.64,d+.16,0),g,p,.53,.29)

def bottom(a,n,d,g,grit=.7,bend=0):
    t=time(d); h=ph(freq(n)*2**((.27*exp(-t/.025)+bend*np.clip((t/d-.65)/.35,0,1)**1.75)/12))
    x=sin(h)+grit*(.52*sin(2*h)+.36*sin(3*h+.2)+.18*sin(4*h)+.12*sin(5*h+.8))
    x=np.tanh(1.22*x)*ends(t,.014,.054)*(.93+.07*sin(t*12))
    play(sub,a,x,g)

def opening():
    # High glass in the mark casts a long reflection into the first wash.
    for n,a,g,d in [(70,.105,-29,.87),(82,.175,-38,1.15),(72,.55,-38,1.26),(63,.62,-36,2.3),
                    (68,.77,-39,2.26),(75,1.3,-36,2.53),(56,1.53,-32,1.42),(58,1.45,-41,.8),
                    (44,1.61,-39,1.79),(87,2.08,-39,1.14)]:
        section(a,n,d,g,u(-.38,.38),.115 if a<.2 else d*.4,.52)
    for n,a,g in [(82,.38,-36),(87,.59,-38),(75,1.04,-38),(77,1.28,-35),(75,1.72,-32),(80,2.24,-34)]:
        pick(a,n,g,u(-.6,.6),.52,.28,.55)
    bottom(2.385,32,2.02,-27,.32)
    # First drum entrance through the database, Ship, Publish, and drum break.
    # The ten-count hangs over the same changing harmony with the kick missing.
    for start in [2,10]:
        for a,d,ns in [(0,2.31,[56,63,68,72,75]),(2.31,1.58,[51,55,63,68,70]),
                      (3.93,1.26,[49,53,65,68,72]),(5.14,1.37,[51,55,63,67,70]),
                      (6.66,1.23,[60,63,68,72,75])]:
            if start==2 and a==0: continue
            extra= -4 if start==2 and a<3 else 0
            stringbed(start+a,d,ns,-27.5+extra,.08)
        for a,n,d,g in [(2.34,39,.57,-27),(2.96,36,.79,-24.5),(3.94,37,.76,-24),
                        (4.89,37,.29,-24),(5.16,39,1.28,-24),(6.68,44,1.07,-22.5)]:
            bottom(start+a,n,d,g,.91)
        if start==2:
            breathe(4.64,68,.57,-28,.27);breathe(5.17,63,.62,-27,-.22)
            breathe(6.64,72,.14,-28,.32); breathe(6.92,75,.22,-27,.08)
        else:
            breathe(10.04,72,.68,-23,.17); breathe(10.08,73,.53,-27,-.39)
            breathe(10.37,80,.24,-31,.6);breathe(11.14,61,1.21,-25,-.26)
            breathe(12.43,63,.76,-26,.58); breathe(12.78,68,.59,-28,.18)
            breathe(13.28,56,.5,-20,-.26);breathe(13.34,63,.48,-22,.62)
            breathe(16.79,72,.32,-26,.12); breathe(16.92,68,.34,-23,.42)
    # Alternating players. A fixed lower pivot while the right hand moves up.
    cells=[(63,75,68,72,56,68,75,63),(68,63,72,63,70,63,68,75),
           (56,63,72,68,63,75,68,63),(68,65,72,63,72,65,72,68),
           (63,75,68,63,68,63,67,63),(56,63,75,70,72,63,68,72),
           (60,63,72,63,68,75,72,75),(63,65,72,68,70,72,80,68),
           (65,72,61,68,72,63,70,63),(61,68,63,75,63,75,68,63),
           (68,63,68,63,68,70,75,63),(61,70,68,75,68,63,75,70),
           (65,63,68,72,63,68,67,63),(68,63,75,70,68,63,68,72),
           (72,68,73,72,68,72,80,70)]
    for i,cell in enumerate(cells):
        for j,n in enumerate(cell):
            a=2.949+i+.125*j; g=env(a,2.8,-34,3.5,-28,5,-24,10,-23,12,-23,13.75,-22,14,-25,16.93,-24,17.93,-21)
            pick(a+u(-.003,.003),n,g+u(-1,1)-[0,2,0,3,1,4,1,3][j],[-.27,.26,.18,-.34][j%4],.148,.74,.33)
            if j in (0,3,6): pick(a+.009,56 if j!=3 else 63,g-4.5,-.43 if j else .23,.17,.42,.25)

# The fast, bowed reply that pushes the 10 through to the analytics board.
# At the dashboard the short notes widen; lower legato lines join each phrase.
def lift():
    chords=[(17.71,.59,[49,61,68,70,77]),(18.33,.53,[49,56,65,68,70]),(18.93,1,[51,58,63,70,77]),
            (19.94,1.98,[49,53,61,65,72]),(21.94,.95,[56,60,63,68,70]),(22.94,1,[51,58,63,67,72]),
            (23.94,2,[49,56,61,68,75]),(25.94,1,[49,56,60,63,70]),(26.94,1,[51,58,63,68,70]),
            (27.94,2,[49,56,61,65,68]),(29.94,.95,[55,60,63,68,75]),(30.94,.98,[51,58,63,67,70]),
            (31.94,1.54,[53,56,61,65,72]),(33.48,.58,[53,56,63,68,72])]
    for a,d,ch in chords:
        stringbed(a,d,ch,-25.3 if a<19.8 else -24.8,.08)
    for a,n,d,g,b in [(17.68,37,.33,-26,-4),(18,32,.8,-27,-4),(18.78,39,.64,-23,-1),(19.31,44,.6,-19,-18),
                      (19.94,25,1.67,-22,0),(21.63,37,.29,-23,-2),(21.94,32,.89,-22,0),(22.95,27,.91,-22,0),
                      (23.96,25,1.52,-22,0),(25.48,37,.39,-23,-4),(25.94,32,.99,-21,-7),(26.94,27,.9,-21,0),
                      (27.94,25,1.64,-22,0),(29.6,37,.31,-21,0),(29.94,32,.89,-22,-4),(30.94,27,.9,-21,0),
                      (31.94,37,.79,-22,0),(32.97,29,.73,-27,0)]:
        bottom(a,n,d,g,1.1,b)
    for a,n,d,g in [(18.34,68,.55,-24),(18.73,77,.74,-26),(18.91,70,.46,-23),(19.39,63,.53,-22),
                    (20.04,80,.37,-26),(20.34,72,.55,-24),(21.44,65,.48,-21),(22.65,70,.44,-22),
                    (23.57,72,.31,-23),(24.42,68,.78,-22),(25.04,75,.39,-24),(26.71,70,.46,-21),
                    (27.17,68,.33,-23),(27.5,60,.41,-24),(28.05,61,.45,-23),(29.2,77,.24,-22),
                    (29.43,75,.27,-24),(29.78,68,.78,-23),(30.93,63,.44,-19.5),(31.56,58,.36,-23),
                    (32.02,65,.82,-22.3),(32.54,77,.28,-26),(33.63,65,.25,-25)]:
        breathe(a,n,d,g,u(-.45,.45))
    answers=[(68,68,68,68),(70,70,63,70),(65,70,72,72),(72,72,65,72),
             (68,70,72,70),(65,68,65,72),(61,68,68,61),(68,61,75,68),
             (68,70,68,70),(70,68,70,68),(61,68,68,61),(68,68,63,68),
             (68,60,68,68),(70,63,68,63),(61,65,72,65),(68,72,65,65)]
    for i,row in enumerate(answers):
        for j,n in enumerate(row):
            a=17.947+i+.25*j
            level=env(a,17.9,-24,18.95,-21,19.68,-17,20,-20,26,-19.8,31,-19.2,32.9,-21,33.9,-23)
            g=level+[0,-.7,-1.4,1][j]
            pick(a,n,g,.12,.194,1.19,.25)
            section(a-.018,n+.08,.123,g-7,-.55,.041,.94)
            section(a-.005,n-12,.138,g-6,.6,.025,.85)
            if a<32.9:
                pick(a+.125,[75,68,80,70,75,63,70,80][(i*3+j)%8],g-7,-.39,.152,.86,.42)
                pick(a+.017,80 if i%3 else 77,g-9,.63,.28,.74,.34)
    # Splash of glass over the share / publish line.
    for t,n in [(17.731,89),(18.179,87),(18.727,89),(19.052,92),(19.472,96),(19.646,96),
                (23.066,87),(25.276,87),(26.948,90),(28.27,99),(28.382,96),(29.015,84),(30.96,87),(32.76,89)]:
        pick(t,n,-21 if 19.4<t<20 else -26,u(-.54,.54),.49,.41,.5)
    # Collapsing pitch on the last syllable, repeats slowly migrate to the side.
    for k,n in enumerate([68,75,70,80,75,70,68,63]):
        t=time(.35); f=freq(n)*2**(-(5+k*.6)*(1-exp(-t/.1))/12)
        play(keys,33.877+k*.084,(sin(ph(f))+.33*sin(ph(f*2.008)))*exp(-t/.08)*ends(t,.003,.037),-22.3+.5*sin(k),.31*sin(k*1.85),.68,.77)
    stringbed(33.86,.63,[68,75,80,82],-29,.14)
    for i,n in enumerate([68,75,80,82,79,75,68,80]):
        pick(34.32+.063*i,n,-30-(i%3),(-1)**i*.61,.34,.29,.89)

# Synthesized drum voices. The low drum settles near 48 Hz; two sets of
# independent, pitched clap contacts alternate across the bar.
def kick(a,g):
    t=time(.28);h=ph(47.5+96*exp(-t/.018)+245*exp(-t/.0022))
    x=np.tanh(1.53*sin(h))*env(t,0,0,.002,.84,.029,1.13,.042,1.03,.091,.45,.134,.34,.19,.17,.223,0,.28,0)
    x+=.061*noise(t,300,2700)*ends(t,.0006,.01)*exp(-t/.009)
    play(drums,a,x,g)

def clap(a,g,large):
    t=time(.26)
    x=.52*sin(ph(202+310*exp(-t/.005)))*exp(-t/.031)
    x+=.196*noise(t,980,7600)*exp(-t/.041)
    for ofs in [0,.0054,.0098,.015]:
        x+=noise(t,960,2400)*.43*exp(-np.maximum(0,t-ofs)/u(.003,.006))*(t>=ofs)
    play(drums,a,x*ends(t,.00023,.03),g,.04,.16)
    if large:
        for p in [-.69,.6]:
            play(drums,a+u(.003,.011),noise(t,1800,8200)*exp(-t/.047)*ends(t,.002,.027),g-12,p,.42)

def hat(a,g,p,length):
    t=time(length*6);x=noise(t,6200,14900)+.23*noise(t,2800,6600)
    v=.8+.12*sin(110*t)+.19*drift(t,930)
    play(drums,a,x*v*ends(t,.0017,.016)*exp(-t/length),g,p,.11)

def groove():
    for j in range(6,68):
        a=j*.5-.052
        if 28<=j<40:continue
        kick(a,env(a,2.948,-15,3.448,-11,3.95,-9,5.46,-8,5.94,-5.1,13.5,-5.8,20,-4.45,30,-4.6,33.44,-5.9)-.4*(j%2))
        if j%2:
            clap(a+.002,-17.8 if j>=11 else -21.5,j%4==1)
        if j%4==2 and j>10:
            clap(a+.381,-28,False)
        g=-25.1 if j>=40 else -28.5
        hat(a+.255+u(-.002,.002),g,.27 if j%2 else -.18,.045 if j%4!=2 else .062)
        for k in (0,1,3):
            if (k==1 and j%3==0) or (k==3 and j%4==0): continue
            hat(a+k*.125+u(.003,.009),g-(12 if k==1 else 10),u(-.66,.66),u(.011,.029))
        if j%4==2 and j>12: hat(a+.385,g-4,-.21,.025)
    kick(19.696,-13);clap(19.69,-20,True)
    for i in range(12):
        hat(13.947+i*.125,-35-i*.54,u(-.53,.53),.023)

# Physical contact, pitch-bending cavity pops, reversible brushes and a
# digital ratchet. None are imported assets; each strike has a new excitation.
def tick(a,g,p,f=1480):
    t=time(.08);h=TAU*f*t
    x=sin(h)*.47+sin(h*1.757)*.28+sin(h*3.22)*.14
    x+=noise(t,2700,10200)*.57*exp(-t/.008)
    play(fx,a,x*ends(t,.00032,.009)*exp(-t/.007),g,p,.26)

def pop(a,g,p,f,ratio=2.3,d=.103):
    t=time(d);z=t/d;h=ph(f*(1+(ratio-1)*(1-exp(-z*3.1))))
    x=sin(h)+.26*sin(h*2.005-.4)+.09*sin(h*3)+.035*noise(t,1600,6100)*exp(-z*30)
    # The larger drops are rounded; only two quick pearly glints above 2 kHz.
    trim=-6 if f>760 else (-2.4 if a<18 else 4.9 if 22<a<28 else 1.1)
    play(fx,a,x*ends(t,.0023,.015)*exp(-z*4.7),g+trim,p,.28,.085)

def brush(a,left,right,g,l,h,p):
    t=time(left+right);z=t-left
    v=env(z,-left,0,-.47*left,.23,-.05*left,.91,0,1,.33*right,.44,right,0)
    x=.84*noise(t,l,h)+.39*noise(t,2*l,2*h)*v
    play(air,a-left,x*v,g,p*np.tanh(z*6),.23)

def gestures():
    # Rainbow draw, upgraded badge, and full-screen wash.
    for a,l,r,g,lo,hi,p in [(.246,.27,.39,-42,850,6500,.65),(.667,.34,.42,-47,700,3900,-.6),
       (1.04,.42,.16,-44,360,2550,.43),(2.53,.88,.65,-36,120,1300,-.69),
       (2.83,.42,.28,-38,1000,6100,.69),(3.5,.25,.21,-41,180,1750,-.47),
       (4.05,.3,.23,-39,410,3150,.46),(5.16,.33,.32,-41,230,2400,-.6),
       (6.25,.26,.46,-37,170,1250,.58),(7.73,.45,.5,-42,370,2640,.49),
       (8.96,.41,.69,-41,320,1640,-.37),(10.39,.78,.51,-33,120,1270,.57),
       (11.28,.35,.24,-38,190,1700,-.85),(12.33,.36,.45,-40,230,1650,.56),
       (13.61,.74,.42,-32,130,970,.74),(14.46,.31,.28,-39,350,2290,-.47),
       (15.43,.38,.71,-40,175,2370,.44),(16.41,.27,.54,-38,270,2300,-.64),
       (17.91,.61,.37,-35,180,1750,-.71),(19.78,.69,.23,-32,150,2310,.41),
       (20.25,.36,.34,-38,260,2800,.49),(22.82,.6,.27,-35,330,3220,.7),
       (24.96,.58,.42,-36,260,1600,-.73),(26.84,.47,.35,-35,190,2400,.54),
       (27.5,.26,.32,-37,380,2200,-.54),(28.56,.3,.46,-35,590,4120,.66),
       (29.24,.39,.38,-35,160,1900,-.61),(31.07,.4,.29,-33,145,1580,-.88),
       (32.24,.21,.29,-41,560,2470,.4),(34.35,.44,.4,-35,180,1900,-.78)]:
        brush(a,l,r,g,lo,hi,p)
    for a,f,g,p in [(2.13,95,-28,.05),(6.19,106,-28,-.08),(10.23,132,-26,.16),
                    (13.35,139,-23,-.1),(14.427,103,-22,.1),(19.3,132,-21,0),
                    (22.92,113,-28,0),(27.96,132,-28,0),(31.03,102,-25,0),(34.39,114,-27,0)]:
        t=time(.53); play(fx,a,sin(ph(35+(f-35)*exp(-t/.129)))*ends(t,.018,.07)*exp(-t/.167),g,p,.11)
    for a0,delays,g,p in [(.34,[0,.056,.098,.165,.31],-33,-.25),(.75,[0,.094,.184],-35,.24),
      (1.21,[0,.045,.1,.18,.24,.28],-27,.03),(2.37,[0,.089,.243,.372,.45],-29,-.22),
      (3.03,[0,.11,.19,.266],-30,.2),(3.62,[0,.062,.146],-24,.06),(4.04,[0,.108],-25,-.32),
      (5.738,[0,.061],-21,-.18),(8.85,[0,.07,.129,.19,.25,.3,.346,.388,.42],-32,.11),
      (10.37,[0,.046,.14],-28,.18),(11.135,[0,.045],-24,-.2),(12.155,[0,.12,.21,.35,.5],-31,.21),
      (13.61,[0,.057,.085],-22,.01),(14.388,[0,.068],-21,-.15),(16.32,[0,.10,.21,.31,.416,.52],-30,.32),
      (18.13,[0,.04,.09],-24,-.18),(19.11,[0,.086,.204,.322],-30,.3),(20.03,[0,.08,.25,.33,.475],-24,-.27),
      (25.0,[0,.17,.26,.341,.451,.515,.608],-32,.34),(26.891,[0,.105,.17,.248,.401],-25,-.26),
      (28.272,[0,.091,.222,.31,.388,.49,.596,.69,.82],-27,.29),(31.104,[0,.409,.563],-24,.03),
      (32.548,[0,.068,.134,.23,.272],-24,.23),(34.483,[0,.097],-26,-.01)]:
        for j,lag in enumerate(delays):tick(a0+lag,g+u(-3,1),p+u(-.21,.21),u(730,2160))
    # Number reel, then four populated metric cards. Flip to harder plastic.
    for a,m,g in [(15.286,13,-28),(20.875,17,-22)]:
        for j in range(m):
            v=sin(pi*(j+.5)/m); pos=-.35+.72*j/(m-1)
            tick(a+j*.0544,g+v*2-2,pos,1350+99*j)
            pop(a+j*.0544+.001,g-4,pos,367+j*22,1.6,.044)
    for a,f,g,p,r,d in [(.98,810,-30,-.17,2.2,.07),(1.023,1400,-24,-.08,2.6,.072),
        (1.066,1740,-20,.18,1.77,.085),(1.152,974,-27,.27,2.8,.082),(1.49,1150,-18,.09,2.75,.075),
        (2.447,920,-26,-.28,2.31,.08),(2.805,720,-24,.25,2.81,.094),(3.444,228,-15,-.1,3.08,.19),
        (3.53,754,-24,.32,1.95,.14),(3.692,221,-20,.22,2,.092),(4.953,315,-23,-.3,3.41,.143),
        (5.048,525,-26,.02,2.43,.09),(5.113,442,-23,.21,3.18,.106),(5.721,538,-27,-.3,1.31,.088),
        (6.71,297,-24,.17,2.22,.126),(8.857,304,-26,-.2,1.78,.084),(9.159,345,-21,.23,2.35,.12),
        (11.116,316,-24,-.14,1.93,.14),(13.593,1590,-20,.05,1.64,.117),(13.65,2250,-20,.21,.63,.095),
        (14.393,521,-23,-.18,2.21,.082),(14.443,236,-17,-.19,2.19,.155),(15.194,532,-24,.18,2.6,.099),
        (16.31,273,-16,.08,3.13,.16),(16.337,969,-17,.19,1.83,.092),(16.739,284,-23,-.3,2.27,.1),
        (17.735,896,-22,.15,2.1,.09),(18.166,1330,-21,.15,2.66,.09),(19.633,786,-21,-.26,2.52,.12),
        (20.354,630,-23,.16,1.96,.09),(20.87,330,-22,-.4,2.3,.105),(21.17,396,-22,-.1,2.2,.096),
        (21.45,423,-22,.15,2.23,.091),(21.737,487,-23,.35,2.12,.092),(22.429,242,-17,-.04,2.62,.15),
        (23.067,395,-22,-.3,2.43,.11),(23.296,206,-16,-.19,2.32,.169),(23.734,317,-19,.25,2.21,.154),
        (23.87,285,-20,.39,2.34,.137),(24.03,331,-20,.11,2.79,.114),(24.178,608,-24,.35,1.84,.1),
        (25.263,242,-17,.24,2.32,.16),(26.944,378,-19,-.22,2.85,.132),(27.217,342,-19,.29,2.42,.122),
        (28.262,1190,-20,.26,2.34,.056),(28.352,2200,-15,.21,.49,.102),(28.488,1076,-20,.33,2.2,.091),
        (29.005,291,-16,.12,3.35,.145),(31.091,344,-19,-.14,3.55,.136),(32.521,522,-20,.13,2.94,.128),
        (34.403,154,-16,0,2.97,.152),(34.55,426,-21,.17,.58,.136)]:
        pop(a,g,p,f,r,d)
    # Chiming overtones of taps and glints. A bouncing cascade for the violet dots.
    for a,f,g in [(1.23,4095,-32),(3.553,1389,-25),(13.648,2108,-26),(14.45,1047,-32),
                  (17.718,1394,-26),(19.665,2093,-21),(27.051,1481,-25),(28.27,2490,-24),
                  (28.432,2100,-24),(31.101,1049,-24),(34.465,789,-26)]:
        t=time(.43);play(fx,a,(sin(t*TAU*f)+.16*sin(t*TAU*f*2.61))*exp(-t/.099)*ends(t,.004,.037),g,.2,.55,.27)
    for i in range(36):
        pop(22.99+u(0,1.44),u(-42,-32),u(-.86,.86),u(340,1380),u(1.42,3.6),u(.035,.085))

# Computed stereo space, not a recorded impulse. Ping-pong delays darken on
# each return. Circulating the upper tones makes the tail survive the black.
def reflections():
    ret=np.zeros_like(send)
    for i in (0,1):
        t=time(2.7);ir=noise(t,270,6500)*exp(-3.54*t)*ends(t,.051,.123)
        ir+=noise(t,410,2400)*exp(-2.14*t)*ends(t,.172,.34)*.81
        ir*=.76/np.linalg.norm(ir)
        for delay,v in [(.017,.29),(.028,-.24),(.047,.19),(.081,.13),(.137,-.08)]:
            ir[round((delay+u(-.002,.002))*S)]+=v
        ret[:,i]=signal.oaconvolve(.68*send[:,i]+.32*send[:,1-i],ir.astype('f'))[:N]
        for j in range(1,8):
            lag=round((j*.1875+i*.012)*S)
            ret[lag:,i]+=.55**j*bp(echo[:-lag,(j+i)%2],245,5500/(j**.5))
    return ret

def measure(y):
    log=subprocess.run(['ffmpeg','-nostats','-hide_banner','-f','f32le','-ar',str(S),'-ac','2','-i','-',
        '-af','loudnorm=I=-15:print_format=json','-f','null','-'],input=y.astype('<f4').tobytes(),stderr=subprocess.PIPE,check=True).stderr.decode()
    readings=json.loads(log[log.rindex('{'):log.rindex('}')+1]);return [float(readings[k]) for k in ('input_i','input_tp','input_lra')]

def detail():
    # Short wood blocks answer the brushed backbeat. Two low, muted strings
    # against the first half of the break help keep its pulse without drums.
    for a in [3.59,4.07,5.73,6.21,7.31,8.85,9.17,10.36,11.13,12.15,13.61,14.39,16.73,
              18.167,20.02,20.36,22.46,23.73,25.24,26.89,27.22,28.49,31.10,32.54,34.46]:
        for j in range(2):
            t=time(.092); f=u(530,870);v=TAU*f*t
            x=sin(v)+.63*sin(1.55*v)+.73*sin(2.6*v)+.32*sin(4.76*v)+noise(t,1170,4800)*.37
            play(fx,a+j*.042,x*exp(-t/.012)*ends(t,.0006,.027),-21.5-5*j,u(-.39,.39),.37)
    for j in range(28):
        a=2.948+1*j
        if 13.9<a<19: continue
        t=time(.14); f=TAU*208*(t+.003*(1-exp(-t/.008)))
        for lag in [0,.5]:
            x=sin(f)+.45*sin(f*2.37)+.27*sin(f*3.78)+.18*sin(f*6)+.18*noise(t,1750,6500)
            play(drums,a+lag,x*exp(-t/.028)*ends(t,.0007,.04),-18.2+u(-.53,.69),.05,.09)
        if j%2==0:
            clap(a+.376,-22,False)
    bottom(14.0,44,.57,-26.3,.74);bottom(14.92,44,.37,-26.6,.68)
    for a,n in [(14.04,56),(14.18,63),(14.29,68),(15.06,63),(15.19,68),(15.32,72),(16.29,68),(16.57,70),(16.76,72)]:
        pick(a,n,-23,u(-.4,.4),.18,1.45,.32)
    for a in (18,19,20,21,23,24,26,27,28,29,30,31,32,33):
        # Scratch just at the start of a quick up-bow, soft bow return.
        for j in [0,1,2,3]:
            t=time(.2); p=[-.6,.5,-.27,.41][j]
            x=noise(t,1500,5900)*.6+noise(t,800,1500)*.51
            play(bow,a-.053+.25*j,x*ends(t,.008,.028)*exp(-t/.044),-36.5+u(-2,2),p,.37)
    # Dry contacts under the rim and airy waterfall of keyboard taps before
    # the URL. Avoid stacking an oscillator exactly on a cymbal transient.
    for base,offsets,g in [(.37,[0,.075,.17,.225,.311],-32),(1.455,[0,.04,.054],-25),
        (2.61,[0,.062,.111,.19,.26,.31,.358,.412],-29),(4.865,[0,.057,.103,.161],-28),
        (8.871,[0,.063,.125,.185,.23,.266,.302,.335],-26),(13.615,[0,.025,.06,.092],-25),
        (16.312,[0,.06,.11,.17,.22],-27),(23.127,[0,.047,.096,.114,.162],-27),
        (25.091,[0,.073,.129,.183,.23,.274],-25),(27.011,[0,.072,.165,.224,.309],-26),
        (28.26,[0,.105,.142,.219,.267,.359,.437,.482,.548,.643,.706],-22),
        (31.448,[0,.069,.143,.21],-25),(32.561,[0,.031,.066,.14,.199,.249],-25)]:
        for k,lag in enumerate(offsets):
            tick(base+lag,g+u(-3,1),u(-.54,.54),u(890,2150))
    for t,f,g,p in [(1.48,350,-26,.04),(4.965,275,-20,-.08),(5.059,310,-22,.14),(19.636,395,-18,.03),
        (22.126,403,-15,-.13),(23.302,266,-17,.17),(23.78,322,-17,-.36),(24.03,304,-18,.19),
        (25.207,331,-16,.17),(26.878,269,-18,.22),(27.084,319,-16,-.27),(28.371,454,-17,.33),
        (28.966,376,-18,.28),(34.463,138,-16,0)]:
        pop(t,g,p,f,1.79,.109)
    # One last button response and a dim, rhythmic reflection of the URL.
    bottom(33.972,32,.19,-33);bottom(34.25,44,.64,-31,-.21,-3)
    for j in range(16):
        v=-28-j*1.11
        pick(34.46+j*.125,[80,82,75,68,82,80,75,79][j%8],v,.67*(-1)**j,.42,.62,.45)
        tick(34.555+j*.09375,v-7,u(-.78,.78),u(1110,2190))
    section(34.39,82,1.2,-36,.52,.53,.16)
    section(34.28,68,1.16,-35,-.52,.42,.19)

def mix():
    t=clock
    # Pull the bass off the kick by ear; don't key the clicks or the bowed top.
    pumping=env(t,0,0,2.9,0,3.5,.63,5.9,1,13.68,1,13.74,0,19.87,0,19.94,1,33.7,1,33.87,0)
    dip=pumping*env((t+.063)%.5,0,0,.014,1,.068,.93,.18,.12,.21,0,.5,0)
    bed=keys*(1-.2*dip[:,None])+bow*(1-.21*dip[:,None])+reflections()
    bed+=.48*signal.sosfiltfilt(signal.butter(2,[1190,5730],'bandpass',fs=S,output='sos'),bed,axis=0)
    bed+=(bed-bed.mean(axis=1)[:,None])*env(t,0,.19,1,.36,2,.68,12,.68,13.42,1.1,14.2,.6,24,.57,29,.69,33,.58,34.67,.17,t[-1],.14)[:,None]
    bed*=env(t,0,.63,1,.68,1.67,1.11,12.95,1.11,13.6,1.16,14,1.3,17.88,1.22,19.6,1.23,19.93,1.06,32,1.07,33.8,1.16,34.85,1.01)[:,None]
    # Shorten the exposed horn-like top at the lift and favour the rolling midrange.
    bed*=env(t,0,1,13,1,16,.98,17.7,.88,19.75,.92,20,1,34,1,35,1.19,36.9,1.22)[:,None]
    y=sub*(1-.67*dip[:,None])+bed+drums+fx+air
    y+=.21*signal.sosfiltfilt(signal.butter(2,[2950,6500],'bandpass',fs=S,output='sos'),y,axis=0)
    y=bp(y,26,16200)
    y*=env(t,0,0,.021,1,32,1,33.54,.94,34.54,.98,35.22,1.01,36.6,.9,36.82,.74,t[-1],0)[:,None]
    # Stereo linked, 3ms lookahead. No independent left/right gain steps.
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    gain=-15-measure(y)[0]; y*=db(gain)
    peak=maximum_filter1d(abs(y).max(axis=1),size=1901,origin=560)
    lim=gaussian_filter1d(np.minimum(1,.82/(peak+1.e-7)),60)
    y*=lim[:,None]; y*=db(min(-15-measure(y)[0],-1.55-20*np.log10(abs(y).max())))
    assert y.shape==(N,2) and np.isfinite(y).all() and abs(y).max()<.87
    print('LUFS, dBTP, LRA:',measure(y),'trim',gain,'peak reduction',20*np.log10(lim.min()))
    path=Path(__file__).with_name('score.wav');tmp=path.with_suffix('.part.wav')
    sf.write(tmp,y,S,subtype='PCM_24');tmp.replace(path)

if __name__=='__main__':
    opening();lift();groove();gestures();detail();mix()
