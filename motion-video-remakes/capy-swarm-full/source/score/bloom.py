"""Bloom: long version / 3519 frames.  Render: ../.venv/bin/python bloom.py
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
N = 7043040  # 146.73 s. The music clock is 120 BPM; graphics cues use pts().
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
    put(spot,at-lead,x*curve, g,pan*np.tanh(6*z),.14)


def click(a,g,p,root):
    t=wave(.117); ph=TAU*root*t
    x=(.62*sin(ph)+.37*sin(ph*1.74)+.25*sin(ph*2.96))*exp(-t/.0085)
    x+=.56*wind(t,1400,8700)*exp(-t/.0042)
    put(spot,a,x*edge(t,.00021,.02),g,p,.24)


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


def pts(frame):
    # Two short frames straddle the 30s edit.
    if frame == 720: return 30.0
    return (frame - int(frame>720))*1001/24000


def reed(a,n,level,length,pan,wet=.42):
    # A bowed partial which opens with bow pressure. Vibrato arrives *after* the note.
    t=wave(length+.16)
    q=shape(t,0,0,.18*length,.2,.75*length,1,length+.16,.55)
    vibrato=sin(TAU*u(4.5,5.3)*t+walk(t,3)*.29)
    freq=hz(n)*(1+q*.004*vibrato+walk(t,11)*.0009+.0014*pan)
    ph=phase(freq)+u(-2,2)
    envelope=shape(t,0,0,.18*length,.64,.72*length,1,length,.63,t[-1],0)
    air=wind(t,850,3900)*.016
    x=sin(ph)+(.2+.09*q)*sin(2*ph+.65)+.12*sin(3*ph-.72)+.065*q*sin(4*ph)+air
    put(haze,a,x*envelope*(.94+.045*walk(t,8)),level,pan,wet)


def muted(a,n,g,p,length):
    # The second player: damped, offset and heard at the sides.
    t=wave(length)
    ph=TAU*hz(n)*(t+.000064*sin(33*t)+.00007*(1-exp(-t/.014)))
    v=np.zeros_like(t)
    for j,amp in enumerate([.65,.79,.64,.38,.24,.07,.05],1):
        v+=amp*sin(ph*j+u(.2,2))*exp(-t*(4+j*1.59))
    put(strings,a,v*edge(t,.008,.058),g,p,.38)


def orbit():
    # From the outage title to the open field. Left hand tabs and drops out;
    # the upper line expands in register once the web is visible.
    voicings={
        'f':(34,[53,60,65,68,72]), 'b':(34,[46,53,61,65,68]),
        'a':(32,[44,56,60,63,72]), 's':(32,[44,56,61,65,73]),
        'g':(30,[54,58,61,65,70]), 'n':(30,[42,58,61,68,72]),
        'e':(29,[41,56,60,63,68])}
    progression='fa'+'gnfageba'+'gebsgnfa'+'gnfsgeba'+'gebsgnfa'+'gnfs'
    for a,c in enumerate(progression,34):
        root,chord=voicings[c]
        build=shape(a,34,-11,35,-6,36,-9,37,-3,38,-7,39,-1,41,0,49,-.5,54,-1,61,-.9,67,-1,71,-2)
        # Damp even beats in the first passes. More sustain on the live footage.
        if a%2==0:
            bass(a,root,.47,build-26)
            if a>39: bass(a+.246,root+12,.19,build-40)
            if a in (46,50,56,60,66,70): bass(a+.74,root,.235,build-31)
        else:
            bass(a,root,.74,build-26)
            bass(a+.754,root,.235,build-29)
        for j,n in enumerate(chord):
            key(a+u(.001,.006)+j*.004,n,[-39,-36,-34,-40,-40][j]+build,
                .52 if a%2 else .31,(j-2)*.15,.64,.17)
        if a%2:
            reply = [61,65,68] if a%4==3 else chord[1:4]
            for j,n in enumerate(reply):
                key(a+.496+.009*j,n,[-36,-37,-39][j]+build,.41,.3-j*.24,.81,.14)
            if a not in (43,55,63,71): key(a+.777,63 if a%4==3 else 65,build-39,.33,-.29,.8,.22)
        else:
            key(a+.246,63 if a%4==0 else 61,-37+build,.22,.21,.7,.1)
            if a>=48 and a not in (54,62,70):
                key(a+.51,68,-37+build,.44,-.32,.86)
                key(a+.762,65,-40+build,.27,.38,.71)
        for k,n in enumerate([chord[3],chord[2],chord[4]]):
            lag=[.015,.245,.514 if a%2 else .28][k]
            muted(a+lag+u(-.006,.006),n,-40-k+build,[-.84,.75,-.62][k],.455 if a%2 else .33)
    # In the gaps in the speech the middle voice responds to the top one.
    answers=[(47.75,[73,72,68,70,65]), (51.25,[68,72,75,77]), (54.5,[73,75,77,80,77,73]),
             (58.25,[80,77,75,73]),(61.5,[70,73,75,80,77]),(64.5,[75,77,80,85]),
             (66.75,[80,82,80,75,73]),(70,[68,72,73,80])]
    for at,notes in answers:
        for i,n in enumerate(notes):
            key(at+.5*i+u(-.009,.011),n,-41+u(-1,1),.93,u(-.54,.54),.7,.54)
    for a,n,d in [(52,68,5.6),(55,73,3.6),(58,68,4),(62,75,3.8),(65,77,2.7),(68,68,3.75)]:
        reed(a,n,-45,d,.7); reed(a+.02,n+.026,-46,d,-.74)


def lantern(a,n,level,p,d,bright=.45):
    # Soft rubber mallet, different contact points on each bar; one high bending partial.
    t=wave(d*2.4+.045)
    ph=TAU*hz(n+u(-.018,.018))*(t+.00034*(1-exp(-t/.022)))
    x=sin(ph)*exp(-t/(.59*d))
    x+=.36*sin(ph*2+.1)*exp(-t/(.31*d))
    x+=bright*(.48*sin(ph*3.012+1.2)+.29*sin(ph*4.104))*exp(-t/(.14*d))
    x+=bright*.061*wind(t,1700,7200)*exp(-t/.013)
    put(strings,a,x*edge(t,.005,.045),level,p,.48)


def sessions():
    # At 72 the kick and hats cut out; freestanding high chords. Move to a
    # half-time bass pedal under the Captain, with a dancing 16th-note ostinato.
    for a,n,d in [(71.89,73,2.31),(73.89,77,2.29),(75.94,73,2.12),(77.94,68,2.22)]:
        for side in [-.96,.96]: reed(a+u(-.04,.035),n+side*.055,-36.8,d,side,.54)
    for n in [85,94,96]:
        reed(76.67,n,-44,3.25,-.8); reed(77.2,n+.07,-44,2.75,.84)
    shapes={
        'b':(34,[46,53,58,61,65,68,73,77]),'g':(30,[42,49,54,58,61,65,68,73]),
        'd':(37,[49,56,61,63,65,68,73,77]),'a':(32,[44,51,56,60,63,68,73,75]),
        's':(34,[46,53,58,61,65,68,73,75])}
    # Independent phrase lengths: high notes disappear first under 'verifier'.
    for k,c in enumerate('dabg' * 4 + 'dags'):
        a=72+2*k
        b,ch=shapes[c]
        dyn=shape(a,72,-4,76,-3,80,.2,84,.55,90,1,98,0,106,-.4,110,-3)
        if a>=76:
            bass(a,b,1.965,-30+shape(a,76,-11,78,-4,84,-2,90,0,98,-1,110,0))
        cloud(a-.08,2.08,ch[1:6],[-47,-44,-45,-44,-45],.93)
        # Stereo string pair; the two takes have independent performance gestures.
        for side in [-.86,.86]:
            reed(a+u(-.045,.012),ch[-1]+side*.044,-42+dyn,1.95,side,.32)
        contour=[[2,5,4,6,3,5,7,6],[3,4,6,5,3,7,5,4],[2,4,3,6,4,5,7,5],
                 [1,5,4,6,2,6,5,3],[2,4,5,6,7,5,4,5]][k%5]
        for j,degree in enumerate(contour):
            onset=a+.25*j+u(-.006,.008)
            n=ch[degree]
            if a<80:
                if j in (1,4,5,7): continue
                key(onset,n,-39+dyn,.94,.38*(-1)**j,.58,.65)
                continue
            lantern(onset,n,dyn-36-(j%2)*2+u(-1,1),.24*(-1)**j,.32+.07*(j%3))
            if j not in (1,6) or 86<=a<102:
                x=ch[(degree+k+j)%4+3]
                key(onset+.126+u(-.002,.006),x,-42+dyn+u(-.7,.7),.22,(-1)**(j+k)*.59,.7,.37)
            if j in (0,3,6) and a<108: muted(onset+.015,n,-44+dyn,.75*(-1)**k,.31)
        if k in [1,3,6,8,12,16,19]:
            key(a+1.743,ch[5]+12,-43+dyn,1.28,-.26,.58,.78)


def meadow():
    # Return to the garden: open the harmony downwards, exchange the fast notes
    # for a low, rolling pedal and a short figure passed between three players.
    roots=[37,32,30,34,37,32,30,34,37,32,30,34,37,32,29]
    voicings={37:[49,56,61,65,68,73],32:[44,51,56,60,63,68],
              30:[42,49,54,58,61,65],34:[46,53,58,61,65,68],29:[41,48,53,56,60,65]}
    for k,r in enumerate(roots):
        a=112+k*2; ch=voicings[r]
        lift=shape(a,112,-1,118,-.5,124,1,131,1.6,136,.45,140,-3)
        cloud(a-.08,2.03,ch[1:],[-45,-43,-42,-46,-47],.98)
        for i in range(4):
            g=lift-27.8+u(-.65,.65)
            bass(a+i*.5+.014,r,.45,g)
            if i in (1,3): key(a+i*.5+.17,ch[0],g-10,.32,-.08,.47,.22)
        phrase=[[2,4,3,5,1,4,3,4],[1,3,4,2,5,3,4,1],[1,3,2,4,3,5,2,4],
                [2,4,3,4,5,1,4,2],[0,4,3,2,1,5,3,2]][k%5]
        for j,degree in enumerate(phrase):
            if j in (3,7) and k in [0,2,6,11,14]: continue
            n=ch[degree]; onset=a+j*.25+u(.002,.012)
            lantern(onset,n,-36.5+lift+u(-1.4,1.4),u(-.45,.45),.51 if j%2==0 else .26,.24)
            if k>2 and j in (0,2,5): key(onset+.018,n-12,-41+lift,.445,-.2,.36,.26)
            if k in (4,5,8,9,11,12) and j%2: key(onset+.124,ch[3],-45,.24,.45,.53,.4)
        if k in (0,3,5,8,11,12):
            reed(a+.3,ch[4],-46,1.58,-.65)
            reed(a+.2,ch[4]-.04,-46,1.65,.69)
    for side in (-.9,.9):
        for n,g in [(73,-44),(85,-46),(94,-46)]: reed(138.6,n+.035*side,g,3.31,side,.49)
    # Brand: release the sub before the slash and let the little falling answer
    # keep talking in the negative space. No kicks or hats past the cut.
    cloud(141.91,4.33,[56,61,65,68,73],[-51,-47,-49,-51,-54],.82)
    tail=[61,65,68,73,65,61,68,65,61,68,73,65,61,65,68,77,73,68,65]
    for j,n in enumerate(tail):
        lantern(142+j*.25+u(-.004,.006),n,-44.5+u(-1,1),.21*(-1)**j,.29,.235)
        if j%4==0: key(142+j*.25+.015,61,-48,.65,-.21,.3,.44)
    # A muted second line continues in sixteenths on the white wordmark.
    for j,n in enumerate([68,61,65,61,73,68,61,73,65,61,65,68,73,68,61,65,61,65,61]):
        lantern(142.126+j*.25+u(-.004,.004),n,-45+u(-.8,1),-.31*(-1)**j,.245,.21)


def percussion():
    # Pocket changes with the score: busy brushed sixteenths, empty bars,
    # a distant heartbeat, then low-passed four-on-the-floor under the garden.
    for i in range(16,142):
        if 32<=i<36 or 72<=i<80: continue
        lift=shape(i,16,-18,18,-7,19,0,23,-2,27,0,31,0,36,-10,38,-4,39,0,52,0,
                   60,-1,67,0,71,-1,80,-13,85,-12,92,-13,102,-14,112,-17,120,-10,127,-9,137,-9,141,-17)
        if 37<=i<72 or i>=90:
            for b in [0,.5]:
                if i==141 and b==.5: continue
                gain=shape(i,37,-28,39,-23.8,61,-23.9,71,-25,90,-26,97,-24,110,-23,112,-27,121,-25.5,126,-23,136,-22.9,141,-25)
                kick(i+b,gain+u(-.42,.36)-b*1.8)
        if 19<=i<72 or 122<=i<140: snap(i+.494+u(.001,.009),-33+lift+u(-1,1))
        for k in range(8):
            if (k in (3,7) and i%4 not in (1,3)) or (i>=80 and k%2 and i%3): continue
            d=[-47,-48,-39,-48,-45,-48,-38,-51][k]
            bead(i+.125*k+.009*(k%2)+u(-.003,.004),d+u(-1,1)+lift,
                 [.16,-.49,.43,-.12,-.24,.36,-.55,.29][k],u(.021,.037) if k in (2,6) else u(.008,.018))
        if i%4 in (1,3) and 18<i<=71:
            for j in [0,1]:
                t=wave(.105); ph=TAU*u(550,750)*t
                wood=(sin(ph)+.67*sin(1.58*ph)+.29*sin(3.1*ph))*exp(-t/.012)
                put(kit,i+.741+j*.129,(wood+.28*wind(t,1200,3300)*exp(-t/.007))*edge(t,.0005,.018),-40-6*j+lift,.5-j,.28)
    for when in [31.63,38.73,47.78,51.73,63.78,71.53,79.81,89.75,111.72,123.77,139.75]:
        for j in range(3):
            bead(when+j*.061,-47-.65*j-(5 if when>74 else 0),-.4+.33*j,.024)


def field():
    # No broadband field beneath the diagrams. Small changes of distance give
    # each return to the hive and each change of lens its own acoustic framing.
    for a,b,g in [(0,1,-54),(4.65,16.55,-54),(16,31.26,-55),(30.76,40.33,-56),
                  (52.65,64.3,-55),(64,71,-56),(70.4,83.8,-54),(90.72,93.84,-54),
                  (112.5,123.35,-54),(123.18,130,-56),(129.3,141.95,-54)]:
        t=wave(b-a)
        for p in [-.84,.84]:
            air=(wind(t,160,1450)+.35*wind(t,1700,6600))*(.7+.11*walk(t,1.7)+.046*walk(t,14))
            put(garden,a,air*edge(t,.21,.32),g,p)
    for a,end,g in [(4.45,9.21,-56),(9,11.55,-61),(16.07,23.66,-56),(23.45,31.1,-55),
                    (30.9,34.65,-60),(54.3,60.2,-57),(64,70.78,-56),(78.6,81.8,-56),
                    (112.63,117.34,-55),(119.7,123.34,-58),(138.34,141.9,-60)]:
        for j in range(12):
            d=u(.47,1)*(end-a)
            bee(a+u(0,end-a-d),d,g+u(-4,2),u(185,249),u(-.92,.92),u(-.85,.85),.08)
    for a,d,g,f,p,q in [(4.66,1.97,-45,216,-.82,.48),(6.52,1.49,-49,199,.83,-.36),
                        (9.22,1.6,-49,230,-.51,.34),(17.89,1.64,-46,216,-.5,.62),
                        (19.43,1.28,-48,245,.82,-.45),(23.46,2.04,-48,208,.5,-.78),
                        (26.11,1.04,-49,230,.38,-.32),(28.55,1.96,-46,211,.29,-.58),
                        (56.81,2.72,-47,217,-.75,.52),(65.42,2,-49,239,-.18,.82),
                        (68.45,2.32,-46,218,.65,-.51),(79.19,1.4,-49,236,.67,-.44),
                        (112.6,1.56,-48,219,-.29,.69),(115.36,1.07,-48,223,.49,-.38),
                        (120.48,1.71,-50,207,-.89,.51),(138.37,1.25,-49,241,.54,-.68)]:
        bee(a,d,g,f,p,q,1)
    for a,p,g,f in [(0.04,.67,-60,2540),(6.28,-.41,-55,2180),(10.55,.65,-46,2730),
                    (12.1,-.64,-48,2460),(17.36,-.49,-47,2810),(24.23,.53,-52,2620),
                    (25.18,-.51,-49,2930),(33.01,.55,-55,2660),(38.65,-.5,-53,2220),
                    (53.5,-.45,-52,2410),(54.1,.47,-54,2860),(61.72,.63,-50,2630),
                    (70.89,-.41,-47,2400),(73.76,.5,-54,2340),(77.41,.41,-55,2790),
                    (81.85,-.53,-52,3010),(91.87,-.59,-49,2660),(117.2,.3,-52,2550),
                    (123.26,-.42,-55,2320),(130.14,.62,-54,2850),(136.5,.39,-52,2210)]:
        chirp(a,p,g,f)
    # Breathy pulses from the smoker, body of the hive coming to rest.
    for at in [31.25,32.54,33.47,55.62,115.27,121.66,122.2]:
        t=wave(.63);e=edge(t,.042,.52)**1.4
        put(garden,at,(wind(t,240,1300)+.24*wind(t,2180,4750))*e,-49,u(-.49,.49),.11)
    for a in [5.9,16.5,17.03,17.59,55.41,65.57,79.47,115.65,120.32]:
        t=wave(.18)
        modes=sum(w*sin(TAU*t*f)*exp(-t/tau) for w,f,tau in [(1,184,.035),(.42,367,.027),(.25,820,.016)])
        put(garden,a,(modes+.38*wind(t,300,2600)*exp(-t/.007))*edge(t,.001,.026),-40,u(-.39,.39),.3)


def ripple(frame,root,level,pan,count):
    # Sequential wet connections fan out from the marked point, not all at once.
    for i in range(count):
        lag=[0,.052,.115,.183,.216,.307,.43,.54][i]*(.69+.15*(frame%5))
        intervals=([1,1.49,1.25,1.92,1.57],[1,.75,1.125,.91,1.25],[1,1.25,1.5,1.65,2])[frame%3]
        freq=root*intervals[i]
        trim=0 if frame in (569,1005,1521,2076,2111,2145,2489,2569,2621) else 2.5
        drop(pts(frame)+lag,freq,level-3.1*i-trim,pan*(-.87)**i,.098+.011*(frame%4)-.009*i,(frame+i)%2)


def signals():
    # Pan follows the travelling labels. Blunt low swells are reserved for
    # the moves through the hive and the large changes in graphic scale.
    for f,l,r,g,w,lo,hi in [(21,.49,.41,-49,.31,110,1630),(59,.3,.29,-50,-.4,210,1930),
        (83,.32,.35,-53,.4,340,3300),(125,.67,.36,-45,-.5,150,1380),(216,.29,.26,-50,.31,325,1820),
        (272,.3,.24,-53,-.46,180,2100),(364,.36,.22,-54,.49,340,2500),(390,.36,.25,-49,.43,240,2500),
        (441,.35,.42,-51,-.4,164,1190),(497,.19,.27,-49,.6,190,2100),(569,.28,.32,-47,-.55,300,2500),
        (625,.16,.22,-52,.5,246,1990),(667,.42,.49,-47,-.34,180,1640),(742,.56,.7,-47,.52,131,2030),
        (829,.41,.31,-50,-.56,222,2100),(855,.19,.19,-49,.31,339,2640),(891,.21,.24,-50,-.41,298,2800),
        (913,.24,.27,-49,.45,250,1760),(966,.29,.26,-45,-.56,215,1970),(1005,.38,.27,-48,.36,210,2400),
        (1034,.31,.22,-50,.38,180,1560),(1060,.32,.19,-49,-.46,210,2400),(1104,.28,.29,-50,.48,250,2100),
        (1133,.38,.37,-45,-.65,150,1570),(1164,.44,.53,-47,.43,360,2650),(1267,.38,.23,-48,.39,205,1900),
        (1440,.27,.3,-53,-.31,260,2400),(1496,.3,.28,-48,.5,370,2800),(1539,.31,.26,-50,-.51,255,2100),
        (1636,.29,.25,-50,-.51,251,2100),(1694,.37,.37,-50,.55,255,1820),(1829,.28,.26,-53,.45,195,1560),
        (1889,.4,.37,-48,.45,280,2430),(2007,.45,.35,-45,-.32,150,1810),(2058,.27,.17,-52,.42,370,2400),
        (2076,.18,.19,-51,.44,320,2670),(2098,.2,.18,-54,-.37,390,2880),(2132,.35,.29,-48,-.74,270,2350),
        (2178,.3,.26,-49,.56,260,1670),(2248,.34,.34,-44,.35,150,1760),(2323,.24,.22,-51,-.32,310,1740),
        (2372,.3,.22,-52,.41,290,1820),(2421,.45,.45,-47,.4,180,2100),(2480,.49,.44,-44,-.57,156,1910),
        (2535,.21,.26,-49,.52,240,2900),(2590,.26,.25,-49,.55,310,3210),(2621,.36,.25,-47,-.59,211,2100),
        (2667,.29,.28,-47,.36,300,2340),(2704,.47,.5,-44,.48,130,1700),(2808,.23,.25,-52,.32,360,2200),
        (2876,.22,.24,-52,-.47,260,2550),(3016,.26,.31,-52,.38,190,2100),(3114,.22,.26,-53,-.35,260,1930),
        (3322,.21,.16,-52,.54,316,2040),(3403,.48,.34,-45,-.46,144,2430)]:
        rush(pts(f),l,r,g,w,lo,hi)
    # Dry digit rolls, typewriter fields, bracket edges and the slash.
    for frame,level,pan,delays in [
        (17,-40,.1,[0,.11,.21,.29,.365,.45,.542,.65,.8,1.03]),(60,-41,-.26,[0,.13,.19,.32,.48]),
        (85,-44,.18,[0,.069,.19,.31,.47,.62]),(366,-38,-.2,[0,.12,.22,.42]),(418,-36,-.32,[0,.055,.156]),
        (465,-34,-.22,[0,.081,.217,.35,.528,.67]),(485,-34,.21,[0,.064,.152]),(569,-38,-.08,[0,.093,.158]),
        (870,-38,.3,[0,.075,.18]),(974,-37,.41,[0,.048,.112]),(1011,-41,.13,[0,.07]),(1044,-38,.17,[0,.08,.22]),
        (1057,-38,.42,[0,.073,.155]),(1091,-39,.31,[0,.06,.11]),(1103,-38,.36,[0,.075,.148]),
        (1164,-38,-.28,[0,.06,.106,.18,.227,.34,.47,.59]),(1499,-39,-.37,[0,.12,.21,.34]),
        (2031,-36,.3,[0,.052,.121]),(2046,-38,.21,[0,.12]),(2058,-37,.31,[0,.107]),
        (2078,-40,.3,[0,.068,.127,.22,.33,.397]),(2113,-40,.25,[0,.087,.166,.26]),
        (2148,-38,-.15,[0,.076,.196,.29,.34,.43,.49,.57,.78,.86]),(2247,-35,.2,[0,.101,.165]),
        (2289,-36,.1,[0,.11]),(2325,-39,-.21,[0,.088]),(2398,-38,-.3,[0,.06,.13,.225,.295,.35]),
        (2432,-39,-.25,[0,.07,.14,.19,.29]),(2498,-36,.22,[0,.137,.231]),(2535,-37,-.32,[0,.047,.13]),
        (2591,-38,.13,[0,.064,.151]),(2665,-37,.1,[0,.09,.22,.33,.5]),(2690,-41,-.32,[0,.088,.184]),
        (3403,-34,-.28,[0,.068,.133,.262]),(3420,-34,.11,[0,.046])]:
        for delay in delays: click(pts(frame)+delay,level+u(-3,1),pan+u(-.2,.2),u(585,1920))
    # Each row is (visual frame, cavity frequency, first velocity dB, lateral position, voices).
    for cue in [
        (60,428,-33,.06,2),(97,367,-33,-.24,1),(106,632,-39,.29,1),(216,520,-37,.22,1),
        (256,466,-31,-.19,2),(274,584,-35,-.24,1),(299,622,-35,.39,1),(355,476,-37,-.31,1),
        (376,587,-33,.3,1),(482,486,-36,.2,2),(514,491,-35,-.27,2),(527,579,-33,.36,2),
        (537,526,-36,-.15,1),(569,433,-32,0,4),(587,571,-40,.13,1),(601,628,-40,-.03,1),
        (625,541,-35,.2,3),(667,470,-37,-.26,2),(742,530,-37,.3,3),(828,563,-36,-.18,2),
        (850,547,-34,.29,2),(879,487,-33,-.26,2),(895,622,-38,.18,1),(923,447,-35,.28,2),
        (977,519,-31,.35,2),(989,732,-37,-.24,1),(1005,478,-32,.01,3),(1017,672,-35,.13,1),
        (1042,569,-35,.13,2),(1058,628,-37,.48,2),(1092,499,-35,.33,1),(1104,644,-35,.37,2),
        (1133,390,-35,.06,3),(1155,589,-39,-.23,2),(1166,456,-34,.19,5),(1178,753,-39,-.16,2),
        (1499,635,-35,-.18,2),(1521,552,-32,.19,3),(2014,466,-33,0,3),(2033,609,-34,.32,2),
        (2047,477,-35,.23,1),(2058,524,-34,.26,1),(2076,535,-30,.32,3),(2111,614,-31,.27,2),
        (2145,502,-31,-.3,3),(2254,496,-33,-.27,2),(2289,625,-35,.12,2),(2324,523,-34,-.25,3),
        (2372,590,-32,-.16,3),(2397,440,-33,-.24,2),(2421,529,-33,-.3,4),(2444,714,-39,-.2,2),
        (2489,519,-30,-.13,4),(2536,581,-35,-.29,2),(2569,878,-32,-.13,2),(2596,617,-32,.23,2),
        (2621,472,-32,.06,3),(2658,527,-38,.14,1),(2671,507,-33,.03,4),(2684,660,-35,.29,2),
        (3403,423,-36,0,1),(3427,530,-34,.13,2)]: ripple(*cue)
    for f in (84,569,966,1005,1133,1165,2007,2248,2489,2671,2703,3403):
        t=wave(.6)
        put(spot,pts(f),sin(phase(56+78*exp(-t/.061)))*edge(t,.018,.1)*exp(-t/.15),-36 if f>829 else -39)


def mix():
    room=space()
    main=np.zeros_like(haze)
    # Work in sections so the mixer never needs full-length double stereo copies of all lanes.
    for a in range(0,N,S*5):
        z=slice(a,a+S*5); t=clock[z]
        pad=shape(t,0,1,19,1,20,.92,30,1,31.93,1,32.42,.66,33,.43,33.84,0,34,0,35,1,
                  71,1,72,1.12,79.95,1.12,80.42,.97,90,1,106,.94,112,1,139,1,141.88,1,142,.78)
        cut=shape(t,0,1,33,1,33.6,.48,34,.8,35,1,36.37,1,36.5,.16,36.91,.16,37,1,
                  38.33,1,38.49,.07,38.91,.07,39,1,42.39,1,42.52,.17,42.89,.17,43,1,
                  52.33,1,52.49,.23,52.79,.23,53,1,71.88,1,72,.86,72.37,1,89.86,1,90,.87,
                  90.36,1,111.58,1,111.96,.82,112.4,1,141.73,1,141.9,.26,142.12,.9,142.6,.91)
        # Keep the bass mono. The counter-line opens out around the Captain.
        wide=shape(t,32,0,33,.79,70,.79,72,.15,80,.6,110,.72,113,.32,141,.35,142,.06)
        stereo=strings[z]+(strings[z]-strings[z].mean(axis=1)[:,None])*wide[:,None]
        # A small inhale on the downbeats: let the kick be distinct from the
        # bass, then allow more harmonic weight as the note sustains.
        pulse=shape(t%0.5,0,1,.042,.64,.106,.75,.206,.97,.226,1)
        gated=shape(t,36.9,0,37,1,71.95,1,72,0,89.9,0,90,1,141.5,1,141.92,0)
        breath=(gated*(pulse-1))[:,None]
        string_gain=shape(t,36,1,40,1.15,71,1.15,72,.97,79.9,.97,80,1.02,110,1.02,112,1.16,141.95,1.16,142,.98)
        main[z]=((haze[z]*pad[:,None]*db(-.5)+stereo*string_gain[:,None])*(1+.38*breath)+
                 low[z]*db(-2.2)*(1+breath)+kit[z]*db(-.55)+room[z]*.84)*cut[:,None]
        main[z]+=garden[z]*db(-2)+spot[z]*db(-.9)
        main[z]*=shape(t,0,0,.018,1,144.97,1,145.45,.89,146.12,.54,146.51,.2,clock[-1],0)[:,None]
    main=band(main,27,16400,2).astype('f')
    main[-480:]*=np.linspace(1,0,480)[:,None]
    probe=subprocess.run(['ffmpeg','-hide_banner','-nostats','-f','f32le','-ar',str(S),'-ac','2','-i','-','-af','loudnorm=I=-23:print_format=json','-f','null','-'],input=main.astype('<f4').tobytes(),stderr=subprocess.PIPE,check=True).stderr.decode()
    meter=json.loads(probe[probe.rindex('{'):probe.rindex('}')+1]);gain=-23-float(meter['input_i'])
    print(meter,'trim',round(gain,2))
    main*=db(gain)
    for a,b in [(0,4),(4,8),(8,16),(16,20),(20,28),(28,32),(32,34),(34,37),(37,39),(39,47),(47,54),
                (54,62),(62,72),(72,76),(76,80),(80,84),(84,90),(90,94),(94,104),(104,112),(112,124),
                (124,139),(139,142),(142,145),(145,147)]:
        clip=main[S*a:S*b]
        print(a,b,'RMS %.1f side %.1f peak %.1f'%(20*np.log10(rms(clip)),20*np.log10(rms((clip[:,0]-clip[:,1])/2)),20*np.log10(abs(clip).max())))
    assert main.shape==(N,2) and np.isfinite(main).all() and np.max(np.abs(main))<.8
    path=Path(__file__).with_name('bed.wav')
    sf.write(path.with_suffix('.part.wav'),main,S,subtype='PCM_24')
    path.with_suffix('.part.wav').replace(path)


if __name__=='__main__':
    prelude(); orbit(); sessions(); meadow(); percussion(); field(); signals(); mix()


