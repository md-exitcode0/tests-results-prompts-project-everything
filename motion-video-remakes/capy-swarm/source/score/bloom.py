"""Bloom / 1736 frames.  Render: ../.venv/bin/python bloom.py
No media inputs. numpy, scipy, soundfile and ffmpeg (R128 measurement).
The six faders in mix() trim the score, rhythm and location separately.
"""
import json
from pathlib import Path
import subprocess

import numpy as np
from numpy import sin, exp, pi
from scipy import signal as dsp
import soundfile as sf

S = 48000
N = 1736 * (S // 30)
TAU = 2 * pi
rng = np.random.default_rng(31901)
u = rng.uniform
clock = np.arange(N) / S
haze, strings, low, kit, garden, spot, send = [np.zeros((N, 2), np.float32) for i in range(7)]


def db(g): return 10 ** (g / 20)
def hz(n): return 440 * 2 ** ((n - 69) / 12)
def wave(d): return np.arange(round(d*S)) / S
def shape(t, *pts): return np.interp(t, pts[::2], pts[1::2])
def phase(freq): return TAU/S*np.cumsum(freq)
def edge(t, a, r): return np.minimum(1, t/a)*np.minimum(1, (t[-1]-t)/r)
def rms(x): return np.sqrt(np.mean(x*x) + 1.e-20)


def band(x, lo, hi, order=2):
    return dsp.sosfilt(dsp.butter(order, [lo, hi], 'bandpass', fs=S, output='sos'), x, axis=0)


def wind(t, lo, hi, order=2):
    n = band(rng.normal(size=len(t)), lo, hi, order)
    return n/rms(n)


def walk(t, rate):
    n = max(4, int(np.ceil(rate*t[-1]))+1)
    return np.interp(t, np.linspace(0,t[-1],n), rng.normal(size=n))


def put(bus, at, x, gain, pan=0., wet=0.):
    start = int(round(at*S))
    i, j = max(0, -start), min(len(x), N-start)
    if i >= j: return
    p = np.asarray(pan) if np.isscalar(pan) else pan[i:j]
    sig = x[i:j]*db(gain)
    for c, side in enumerate([-1, 1]):
        val = sig*np.sqrt(1+side*p)
        bus[start+i:start+j,c] += val
        if wet: send[start+i:start+j,c] += wet*val


# The opening breathes like a backwards chord played into a pair of tape heads.
# Four different detunings, independently timed, with the third held through changes.
def cloud(at, dur, notes, velocities, sw):
    for k,(n,v) in enumerate(zip(notes,velocities)):
        t = wave(dur + .6)
        for bias,pan in [(-5,-.84),(2,.76),(.3,-.05)]:
            peak = u(.25,.62) if k > 0 else .13
            f = hz(n)*2**((bias+1.6*walk(t,2)+2*sin(t*u(2,4)))/1200)
            ph = phase(f)+u(-pi,pi)
            mouth = (.8+.2*sin(t*2.3+u(0,6)))*(.64+.36*t/t[-1])
            x = sin(ph)+mouth*(.32*sin(2*ph+.3)+.16*sin(3*ph)+.057*sin(4*ph)+.044*sin(5*ph))
            curve = shape(t,0,0,peak,1,1.15,.73,dur-.25,sw,dur+.08,.33,dur+.6,0)
            put(haze,at+u(-.06,.03),x*curve**1.25*(.92+.04*walk(t,5)),v-5,pan,.48)


# Electroacoustic strings: a little pitch scoop as tension releases, inharmonic
# decay, finger position notches and damped key/wood sound at each attack.
def key(at,n,v,d=.88,p=0,bright=.5,wet=.4,bus=strings):
    t=wave(d*2+.07)
    f=hz(n+u(-.026,.026))
    bite=u(.15,.35)
    ph=TAU*f*(t+.00021*(1-exp(-t/.026))+.00006*sin(t*17))
    x=0
    for j,a in enumerate([1,.48,.32,.18,.134,.103,.068,.048,.03],1):
        tau=d*.53/(1+(j-1)*(.63-.36*bright))
        touch=1 if j==1 else (bright+.12)*sin(pi*bite*j)
        x+=a*touch*exp(-t/tau)*sin(ph*j*np.sqrt(1+.00009*j*j)+u(-.25,.25))
    x+=.055*bright*wind(t,760,4900)*exp(-t/.009)
    x+=.08*sin(2.01*ph+2)*exp(-t/.1)
    x*=edge(t,.006-.0045*bright,.07)
    put(bus,at,x,v,p,wet)


def prelude():
    cloud(-.32,4.32,[54,58,61,65,70],[-38,-47,-38,-44,-46],1.38)
    cloud(3.98,2.1,[49,56,60,65,72],[-36,-40,-47,-47,-42],1.19)
    cloud(5.98,2.03,[54,58,61,70,72],[-38,-42,-41,-43,-44],1.04)
    cloud(7.96,4.09,[44,51,60,63,72],[-37,-48,-44,-38,-39],1.28)
    cloud(11.96,4.15,[49,56,61,65,72],[-37,-46,-37,-40,-43],1.43)
    cloud(15.95,4.1,[54,58,61,65,70],[-37,-46,-37,-42,-44],1.13)
    cloud(19.98,4.2,[49,56,61,65,68],[-39,-43,-39,-39,-43],1.1)
    cloud(23.91,4.12,[53,56,61,65,68,75],[-45,-46,-40,-38,-42,-52],1.08)
    cloud(27.95,3.92,[58,61,65,68,73],[-47,-42,-37,-43,-39],1.37)
    # Phrase lengths and rests are intentional. Wide spread in the pauses, not a lead under every line.
    phrase=[(0,61,-39),(1.48,65,-40),(2.48,73,-40),(2.78,70,-43),
            (4.04,68,-41),(4.48,75,-42),(5.59,72,-44),(6.02,58,-39),(6.44,61,-41),
            (7.78,65,-39),(8.005,68,-34),(8.53,72,-40),(9.77,63,-40),(10.0,61,-37),
            (10.53,60,-43),(11.09,63,-39),(11.8,68,-41),(12.01,73,-37),(12.49,72,-43),
            (13.06,65,-40),(14.23,63,-42),(14.48,65,-37),(14.98,75,-39),(15.77,72,-42)]
    for k,(a,n,v) in enumerate(phrase):
        key(a+u(-.011,.014),n,v,u(.91,1.76),[-.22,.18,.29,-.4][k%4],u(.31,.7),.68)
    # Broken chords answer one another on the two sides of the image.
    for i,arp in enumerate([[61,65,68,70,72,73,68,65],[61,65,68,73,75,73,70,68],
                            [61,68,73,72,68,65,63,61],[61,65,72,73,77,75,73,68],
                            [61,68,73,75,73,68,65,63],[61,68,72,77,75,73,68,65],
                            [61,65,68,73,72,77,73,68],[65,68,73,77,80,82,85,84]]):
        start=16+2*i
        for j,n in enumerate(arp):
            if (i,j) in [(0,1),(1,5),(3,1),(4,7),(6,3)]: continue
            gain = [-36,-43,-41,-40,-37,-42,-39,-42][j] + u(-.9,1.3)
            key(start+.25*j+u(-.008,.013),n,gain,.54 if j%2 else .8,(-1)**j*u(.13,.43),.75,.37)
            if j in (0,3,6): key(start+.25*j+.018,n-12,gain-4,.68,.2,.49,.34)
    # High, bowed overtone swell; pull all the weight away before the UI handoff.
    for n,level in [(85,-45),(89,-49),(94,-45),(96,-50)]:
        for side in [-1,1]:
            t=wave(6.4);ph=phase(hz(n)*(1+.003*walk(t,5)+side*.003+.002*sin(31*t)))
            e=shape(t,0,0,2,.22,3.84,1,4,.96,4.21,.42,5,.26,6.4,0)
            put(haze,27.72+u(-.1,.1),sin(ph)*e,level,.88*side,.5)


def bass(at,n,len_,g):
    t=wave(len_)
    ph=TAU*hz(n)*(t+.00115*(1-exp(-t/.014)))
    x=sin(ph)+.51*sin(2*ph-.09)+.23*sin(3*ph+.22)+.14*sin(4*ph)+.08*sin(5*ph)
    x=np.tanh(x*1.1)*edge(t,.008,.042)*(.95+.06*sin(4*pi*t))
    put(low,at,x,g)


def second_half():
    # Short hollow stab / long reply. Anticipate the bar with a picked grace note.
    changes=[
        (34,34,[53,60,65,68,72]),(35,32,[44,56,60,63,72]),
        (36,30,[54,58,61,65,70]),(37,30,[42,58,61,68,72]),
        (38,34,[53,60,65,68,72]),(39,32,[44,56,60,63,72]),
        (40,30,[54,58,61,65,70]),(41,29,[41,56,60,63,68]),
        (42,34,[46,53,61,65,68]),(43,32,[44,60,63,68,72]),
        (44,30,[54,58,61,65,70]),(45,29,[41,56,60,63,68]),
        (46,34,[46,53,61,65,68]),(47,32,[44,56,60,63,72]),
        (48,30,[54,58,61,65,70]),(49,30,[42,58,61,68,72]),
        (50,34,[53,60,65,68,72]),(51,32,[44,56,60,63,72]),
        (52,30,[54,58,61,65,70]),(53,30,[42,58,61,68,72]),
        (54,34,[53,60,65,68,72]),(55,32,[44,56,60,63,72]),
        (56,30,[54,58,61,65,70]),(57,29,[41,56,60,63,68])]
    for a,b,chord in changes:
        build=np.interp(a,[34,35,36,37,38,39,41],[-11,-6,-9,-3,-7,-1,0])
        if a%2==0:
            bass(a,b,.47,build-25)
            if a>39: bass(a+.246,b+12,.19,build-39)
        else:
            bass(a,b,.74,build-25)
            bass(a+.754,b,.24,build-28)
        # A loosely voiced stab, never block-quantized. The top two notes are shorter.
        for j,n in enumerate(chord):
            key(a+u(.001,.006)+j*.004,n,[-39,-36,-34,-40,-40][j]+build,
                .52 if a%2 else .31,(j-2)*.15,.64,.17)
        if a%2:
            for j,n in enumerate([61,65,68] if a%4==3 else [chord[1],chord[2],chord[3]]):
                key(a+.496+.009*j,n,[-36,-37,-39][j]+build,.41,.3-j*.24,.81,.14)
            key(a+.777,63 if a%4==3 else 65,build-39,.33,-.29,.8,.22)
        else:
            key(a+.246,63 if a%4==0 else 61,-37+build,.22,.21,.7,.1)
            if a>=48:
                key(a+.51,68,-37+build,.44,-.32,.86)
                key(a+.762,65,-40+build,.27,.38,.71)
    for i,n in enumerate([73,72,68,70,65,68,72,75,77,75,73,68,73,75,77,80]):
        key(48+.5*i+(.24 if i%4==0 else 0)+u(0,.013),n,-41+u(-1,1),.8,u(-.52,.52),.72,.51)


def shimmer():
    # A soft second player above the offbeats: a pair of clean, muted strings,
    # slightly pushing the beat on the right, breathing with the kick on the left.
    for a in range(34,58):
        shade=shape(a,34,-10,37,-5,39,0,46,-1,51,1,54,0)
        phrase = [(70,65,61),(68,63,65),(65,60,73),(72,63,68)][a%4]
        for k,n in enumerate(phrase):
            p = [-.84,.75,-.62][k]
            lag = [.015,.245,.514 if a%2 else .28][k]
            t = wave(.455 if a%2 else .33)
            ph=TAU*hz(n)*(t+.000064*sin(33*t)+.00007*(1-exp(-t/.014)))
            v = np.zeros_like(t)
            for j,amp in enumerate([.65,.79,.64,.38,.24,.07,.05],1):
                v+=amp*sin(ph*j+u(.2,2))*exp(-t*(4+j*1.59))
            x=v*edge(t,.008,.058)
            put(strings,a+lag+u(-.006,.006),x,[-39,-40,-41][k]+shade,p,.38)
        if a%2==0 and a<48: continue
        key(a+.747,68 if a%4==1 else 65,-42+shade,.3,.84,.79,.31)

def kick(at,g):
    t=wave(.34)
    x=sin(phase(46+71*exp(-t/.041)+107*exp(-t/.002)))
    x=np.tanh(1.3*x)*exp(-t/.144)*edge(t,.001,.085)
    x+=.055*wind(t,420,2600)*exp(-t/.006)*edge(t,.001,.06)
    put(kit,at,x,g)


def snap(a,g):
    t=wave(.24)
    # Palm cavity, slightly staggered finger impacts and a short, diffuse reply.
    x=sin(phase(282+180*exp(-t/.002)))*exp(-t/.022)*.63
    x+=wind(t,1120,6600)*exp(-t/.04)*.19
    for s in [0,.007,.012,.0175]:
        x+=wind(t,890,2900)*exp(-np.maximum(t-s,0)/u(.003,.006))*(t>=s)*.48
    put(kit,a,x*edge(t,.0003,.026),g,.03,.23)
    put(kit,a+.009,wind(t,3400,12900)*edge(t,.003,.035)*exp(-t/.036),g-11,-.3,.21)


def bead(a,g,p,tau):
    t=wave(.18)
    x=wind(t,6700,13400,3)+.24*wind(t,3420,6440)
    x*=np.clip(.81+.3*walk(t,530),.1,1.3)
    put(kit,a,x*exp(-t/tau)*edge(t,.0014,.03),g,p,.09)


def percussion():
    for i in range(16,58):
        if 32<=i<36: continue
        lift=np.interp(i,[16,18,19,23,27,31,36,38,39],[-18,-7,0,-2,0,0,-10,-4,0])
        if i>=37:
            for b in [0,.5]: kick(i+b,-22.5+lift+.23*(i%2)-b*2)
        if i>=19: snap(i+.494+u(.001,.009),-32+lift+u(-1,1))
        for k in range(8):
            if k in (3,7) and i%4 not in (1,3): continue
            d=[-47,-48,-39,-48,-45,-48,-38,-51][k]
            bead(i+.125*k+.009*(k%2)+u(-.003,.004),d+u(-1,1)+lift,
                 [.16,-.49,.43,-.12,-.24,.36,-.55,.29][k],u(.021,.037) if k in (2,6) else u(.008,.018))
        if i%4 in (1,3) and i>18:
            for j in [0,1]:
                t=wave(.105); ph=TAU*u(550,750)*t
                wood=(sin(ph)+.67*sin(1.58*ph)+.29*sin(3.1*ph))*exp(-t/.012)
                put(kit,i+.741+j*.129,(wood+.28*wind(t,1200,3300)*exp(-t/.007))*edge(t,.0005,.018),-39-6*j+lift,.5-j,.28)


# A flock of imperfectly matched wings. At a close pass the pitch dips down
# and the second and third wing harmonics come into focus for a moment.
def bee(at,d,g,f,p,q,near):
    t=wave(d); z=t/d
    v=f*(1+.017*walk(t,12)+.033*walk(t,2.7)+.006*sin(t*112)-near*.084*np.tanh((z-.49)*9))
    ph=phase(v)+u(0,6)
    flutter=.84+.09*sin(ph*.49)+.12*walk(t,30)
    buzz=.63*sin(ph)+.52*sin(2*ph+.39)+.27*sin(3*ph+1)+.105*sin(4*ph)+.059*sin(5*ph+2)
    buzz+=wind(t,1.4*f,5*f)*.15
    e=sin(pi*z)**1.4 / (1+near*45*(z-.5)**2)
    put(garden,at,buzz*flutter*e,g,p+(q-p)*(.5+.5*np.tanh((z-.46)*5)),.12)


def chirp(at,p,g,f):
    calls=[[(0,.11,1.21,.92,0),(.13,.108,1.31,1.18,-3),(.29,.087,1.08,.81,-6)],
           [(0,.17,.82,1.26,-2),(.243,.08,1.32,1.19,-4)],
           [(0,.084,1.12,1.15,-3),(.106,.15,.74,1.13,-7),(.33,.062,1.06,.97,-8)],
           [(0,.19,.85,.73,-2)]]
    for lag,d,mid,end,v in calls[int(at*10)%4]:
        t=wave(d);z=t/d
        ph=phase(f*(shape(z,0,.92,.2,1.,.56,mid,1,end)+.027*sin(t*220)+.01*walk(t,150)))
        put(garden,at+lag,(sin(ph)+.13*sin(ph*2)+.047*wind(t,f*.9,f*1.4))*sin(pi*z)**1.65,g+v-2,p,.8)


def field():
    for p in [-.84,.84]:
        t=clock
        air=(wind(t,160,1450)+.35*wind(t,1700,6600))*(.7+.11*walk(t,1.7)+.046*walk(t,14))
        e=shape(t,0,1,1,.2,4.25,.12,5.3,.64,8,.7,9,.24,11.35,1,15.9,.92,19,.44,20.6,.94,25.5,.7,27.8,0,46.48,0,46.9,.88,51,1,54.35,0)
        put(garden,0,air*e,-53,p)
    for a,end,g in [(4.45,9.21,-56),(9,11.55,-61),(16.07,23.39,-56),(25.32,27.76,-56),(46.64,51.4,-60)]:
        for j in range(12):
            d=u(.47,1)*(end-a)
            bee(a+u(0,end-a-d),d,g+u(-4,2),u(185,249),u(-.92,.92),u(-.85,.85),.08)
    for a,d,g,f,p,q in [(4.66,1.97,-44,216,-.82,.48),(6.52,1.49,-49,199,.83,-.36),(9.22,1.6,-49,230,-.51,.34),(17.89,1.64,-46,216,-.5,.62),(19.43,1.28,-48,245,.82,-.45),(25.6,2.04,-47,208,.5,-.78),(47.03,1.56,-49,219,-.29,.69),(49.97,1.07,-51,223,.49,-.38)]:
        bee(a,d,g,f,p,q,1)
    for a,p,g,f in [(0.04,.67,-60,2540),(6.28,-.41,-55,2180),(10.55,.65,-46,2730),(12.1,-.64,-48,2460),(17.36,-.49,-47,2810),(24.23,.53,-51,2620),(25.18,-.51,-48,2930),(48.75,-.45,-54,2410),(51.69,.47,-53,2860)]: chirp(a,p,g,f)


def drop(a,f,g,p,d=.11,fall=0):
    # Air cavity snapping shut, with a smaller satellite off to one side.
    t=wave(d); r=t/d
    pitch=f*(.68+.64*(1-exp(-r*5))-.39*fall*r)
    ph=phase(pitch)
    x=sin(ph)+.19*sin(2*ph-.3)+.074*sin(3*ph)
    x*=edge(t,.003,.024)*exp(-r*3.5)
    x+=wind(t,1450,6400)*exp(-t/.006)*.085*edge(t,.001,.014)
    put(spot,a,x,g,p,.36)


def rush(at,lead,tail,g,pan,lo,hi):
    t=wave(lead+tail); z=t-lead
    curve=shape(z,-lead,0,-lead*.4,.26,-.03,.9,0,1,tail*.28,.35,tail,0)
    x=wind(t,lo,hi)*.78+wind(t,lo*2,hi*2)*curve*.37
    accent = at in (5.2, 27.61, 37.16, 46.68, 54.22)
    put(spot,at-lead,x*curve, g-(2.5 if accent else 7.5),pan*np.tanh(6*z),.14)


def click(a,g,p,root):
    t=wave(.117); ph=TAU*root*t
    x=(.62*sin(ph)+.37*sin(ph*1.74)+.25*sin(ph*2.96))*exp(-t/.0085)
    x+=.56*wind(t,1400,8700)*exp(-t/.0042)
    put(spot,a,x*edge(t,.00021,.02),g,p,.24)


def fx():
    for t,l,r,g,w,lo,hi in [(.89,.49,.41,-42,.31,110,1630),(2.44,.3,.29,-43,-.4,210,1930),(3.48,.32,.35,-45,.4,340,3300),(5.2,.67,.36,-42,-.5,150,1380),(9,.29,.26,-43,.31,325,1820),(11.34,.3,.24,-46,-.46,180,2100),(15.18,.36,.22,-47,.49,340,2500),(16.28,.36,.25,-42,.43,240,2500),(18.41,.35,.42,-44,-.4,164,1190),(20.51,.19,.27,-42,.6,190,2100),(21.91,.44,.55,-43,.37,480,3400),(23.32,.26,.2,-43,-.55,300,2500),(25.49,.2,.31,-45,.46,270,2170),(27.61,.3,.27,-39,.4,155,1960),(32.08,.86,.62,-43,-.6,130,2200),(37.16,.43,.38,-42,.5,155,1990),(38.91,.34,.21,-44,.46,330,2350),(41.78,.24,.27,-44,-.44,310,3490),(45.14,.24,.39,-43,-.7,315,2300),(46.68,.34,.33,-42,.46,125,1700),(48.58,.18,.19,-47,.55,365,3400),(54.22,.42,.24,-41,-.44,145,2360)]:
        rush(t,l,r,g,w,lo,hi)
    # Counter, hive contacts, tracking points, and the mechanical slash reveal.
    for base,g,pan,times in [(.72,-40,.1,[0,.11,.21,.29,.365,.45,.542,.65,.8,1.03]),(2.49,-41,-.26,[0,.13,.19,.32,.48]),(3.53,-44,.18,[0,.069,.19,.31,.47,.62]),(15.29,-38,-.2,[0,.12,.22,.42]),(17.48,-35,-.32,[0,.055,.156]),(19.42,-32,-.22,[0,.081,.217,.35,.528,.67]),(20.24,-33,.21,[0,.064,.152]),(27.5,-34,.31,[0,.101,.164]),(29.27,-37,.18,[0,.11]),(30.63,-39,-.2,[0,.088]),(34.83,-38,0,[0,.06,.13,.225,.295,.35]),(35.69,-39,.32,[0,.07,.14,.19,.29]),(37.62,-36,.22,[0,.137,.231]),(39.54,-36,-.32,[0,.047,.13]),(45.13,-36,.1,[0,.09,.22,.33,.5]),(46.39,-40,-.32,[0,.088,.184]),(49.17,-34,.21,[0,.061,.114]),(54.12,-34,-.28,[0,.068,.133,.262]),(54.49,-31,.11,[0,.046])]:
        for j,delay in enumerate(times): click(base+delay,g+u(-3,1),pan+u(-.3,.3),u(585,1920))
    for t,f,g,p in [(2.51,428,-33,.06),(2.69,671,-38,.24),(4.05,367,-33,-.24),(4.41,632,-39,.29),(9.03,520,-37,.22),(10.68,466,-31,-.19),(11.45,584,-35,-.24),(12.47,622,-35,.39),(14.79,476,-37,-.31),(15.69,587,-33,.3),(20.07,486,-36,.2),(23.61,467,-37,.31),(24.38,600,-39,-.4),(27.73,530,-38,-.37),(29.31,640,-37,.19),(30.69,610,-39,.19),(32.55,621,-32,-.16),(32.65,910,-37,.23),(33.63,410,-33,-.14),(33.733,658,-36,.18),(34.78,569,-40,-.22),(35.14,736,-40,.18),(35.83,536,-40,-.08),(37.26,519,-31,-.13),(37.4,761,-35,.19),(37.49,468,-36,.08),(39.32,581,-37,.19),(40.87,965,-32,.03),(40.96,665,-34,.19),(41.9,636,-36,.22),(43.04,795,-31,-.08),(43.15,623,-35,.19),(43.93,441,-40,-.18),(44.57,535,-35,.01),(45.17,641,-35,-.17),(46.28,471,-37,.24),(54.36,557,-39,.21)]:
        drop(t,f,g,p,.098 if f>600 else .139,t in (37.4,40.87,43.04))
    for at in (3.51,27.64,37.16,46.7,54.21):
        t=wave(.6);put(spot,at,sin(phase(56+78*exp(-t/.061)))*edge(t,.018,.1)*exp(-t/.15),-34 if at>30 else -39)


def space():
    # Procedural room response: discrete short wall returns into a dark diffuse tail.
    room=np.zeros_like(send)
    for c in [0,1]:
        t=wave(2.37)
        ir=wind(t,170,4800)*exp(-t*3.25)*edge(t,.074,.14)
        ir*=.62/np.linalg.norm(ir)
        for lag,g in [(.022,.34),(.039,-.17),(.062,.21),(.092,.14),(.157,.1)]:ir[int((lag+u(-.004,.004))*S)]+=g
        dry=.78*send[:,c]+.22*send[:,1-c]
        room[:,c]=dsp.oaconvolve(dry,ir.astype('f'))[:N]
        for lag,g in [(.373,.26),(.504,.14),(.749,.09)]:
            j=round((lag+u(-.008,.008))*S)
            room[j:,c]+=g*band(send[:-j,1-c],185,3170)
    return room


def mix():
    t=clock
    soft=shape(t,0,1,19,1,20,.92,30,1,31.93,1,32.42,.66,33,.43,33.84,.02,34,.0)
    snap_to_drop=shape(t,0,1,33,1,33.6,.48,34,.8,35,1,36.37,1,36.5,.16,36.91,.16,37,1,38.33,1,38.49,.07,38.91,.07,39,1)
    room=space()
    # Keep the low end mono and let the high chord voices open out at the reveal.
    strings[:, :] += (strings - strings.mean(axis=1)[:,None])*shape(t,32,0,33,.95)[:,None]
    main=(haze*soft[:,None]*db(-.4)+strings*db(.35)+low*db(-2.5)+kit*db(-.75)+room*.84)*snap_to_drop[:,None]
    main+=garden*db(0)+spot*db(-.4)
    main=band(main,27,16400,2)
    main*=shape(t,0,0,.018,1,53.8,1,54.7,.91,55.5,.8,56,.6,57,.27,57.59,.089,t[-1],0)[:,None]
    # One linear gain for the whole arrangement. Do not gate, compress or ride narration.
    probe=subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(S),'-ac','2','-i','-','-af','loudnorm=I=-23:print_format=json','-f','null','-'],input=main.astype('<f4').tobytes(),stderr=subprocess.PIPE,check=True).stderr.decode()
    meter=json.loads(probe[probe.rindex('{'):probe.rindex('}')+1]);gain=-23-float(meter['input_i'])
    print(meter,'trim',round(gain,2))
    y=main*db(gain)
    for a,b in [(0,4),(4,8),(8,16),(16,20),(20,28),(28,32),(32,34),(34,37),(37,39),(39,47),(47,54),(54,57)]:
        clip=y[S*a:S*b]; print(a,b,'RMS %.1f side %.1f peak %.1f'%(20*np.log10(rms(clip)),20*np.log10(rms((clip[:,0]-clip[:,1])/2)),20*np.log10(abs(clip).max())))
    assert y.shape==(N,2) and np.isfinite(y).all() and np.max(np.abs(y))<.8
    path=Path(__file__).with_name('bed.wav')
    sf.write(path.with_suffix('.part.wav'),y,S,subtype='PCM_24')
    path.with_suffix('.part.wav').replace(path)


if __name__=='__main__':
    prelude(); second_half(); percussion(); field(); fx(); shimmer(); mix()
