"""Pinwheel | 3001 frames at 60. No media input. See README.txt for cues.
All instruments, foley, reflections and articulations are generated at 48 kHz.
A voiceover is a separate editorial layer, not part of this file.
"""
from pathlib import Path
import json, subprocess
import numpy as np
from numpy import sin, pi, exp
from scipy import signal, ndimage
import soundfile as sf

S = 48000
N = 3001*800
T = np.arange(N)/S
TAU = 2*pi
B = 60/113
rng = np.random.default_rng(46351)
u = rng.uniform
bass, drums, colour, calls, space, send, taps = [np.zeros((N,2),'f') for _ in range(7)]

def beat(i): return 5.470+i*B
def db(v): return 10**(v/20)
def time(d): return np.arange(round(d*S))/S
def ph(f): return (TAU/S)*np.cumsum(f)
def env(t,*points): return np.interp(t,points[::2],points[1::2])
def edge(t,a,r): return np.minimum(1,t/a)*np.minimum(1,(t[-1]-t)/r)
def bp(x,l,h,o=2): return signal.sosfilt(signal.butter(o,[l,h],fs=S,btype='bandpass',output='sos'),x,axis=0)
def noise(t,l,h):
    x=bp(rng.standard_normal(len(t)),l,h,3)
    return x/np.std(x)
def drift(t,rate):
    n=max(3,round(t[-1]*rate)+1)
    return np.interp(t,np.linspace(0,t[-1],n),rng.standard_normal(n))

def play(bus,a,x,g,p=0,room=0,echo=0):
    start=round(a*S); i=max(0,-start); j=min(len(x),N-start)
    if j<=i: return
    pan=p if np.isscalar(p) else p[i:j]; v=x[i:j]*db(g)
    for ch,sg in enumerate((-1,1)):
        z=v*np.sqrt(1+sg*pan)
        bus[start+i:start+j,ch]+=z
        if room: send[start+i:start+j,ch]+=room*z
        if echo: taps[start+i:start+j,ch]+=echo*z

def kick(a,g=-3):
    t=time(.29)
    f=40+98*exp(-t/.057)+165*exp(-t/.005)+540*exp(-t/.0009)
    h=ph(f)
    x=np.tanh(1.72*(sin(h)+.13*sin(2*h-.75)*exp(-t/.074)))
    x*=env(t,0,0,.001,.72,.013,.92,.082,1,.151,.86,.226,.49,.27,0)
    play(drums,a,x,g)
    x=(sin(ph(312+2100*exp(-t/.004)))+.46*noise(t,1700,9500))*exp(-t/.006)
    play(drums,a+.007,x*edge(t,.0003,.01),g-5,0,.1)

def palm(a,g=-11,p=0):
    t=time(.238);body=sin(ph(208+117*exp(-t/.009)))*.84*exp(-t/.042)
    x=noise(t,940,4360); y=noise(t,3700,12800)
    r=np.zeros_like(t)
    for d,w in [(0,.78),(.005,.44),(.0091,.58),(.0135,1.05)]:
        r+=w*exp(-np.maximum(0,t-d)/.0045)*(t>=d)
    v=body+(.67*x+.38*y)*(r+.38*exp(-t/.045))
    play(drums,a,np.tanh(v*1.25)*edge(t,.0004,.021),g,p,.26)
    for q in [-.74,.73]:play(drums,a+u(.009,.016),noise(t,1300,10300)*exp(-t/.044)*edge(t,.002,.052),g-9,q,.28)

def stick(a,g,p=0,root=352):
    t=time(.14);h=ph(root*(1+.36*exp(-t/.005)))
    v=(sin(h)+.55*sin(h*1.64)+.52*sin(h*2.53)+.33*sin(h*3.18))*exp(-t/.014)
    v+=noise(t,1200,11100)*exp(-t/.005)*1.07
    play(drums,a,np.tanh(v)*edge(t,.00025,.019),g,p,.15,.055)

def drum(a,f,g,p=0,d=.16,up=0):
    t=time(d);h=ph(f*(1+.4*exp(-t/.009)+up*t/d))
    v=sin(h)+(.56*sin(h*1.56+.4)+.33*sin(h*2.07)+.22*sin(h*3.15+.83))*exp(-t/.047)
    v+=noise(t,680,2930)*exp(-t/.006)*.72
    play(drums,a,np.tanh(1.2*v)*edge(t,.0006,.018)*exp(-t/(d*.315)),g,p,.24,.05)

def hat(a,g,p,d=.075):
    t=time(d);s=noise(t,6150,15100)+.41*noise(t,3520,6000)
    for f in (4785,6920,7974,8131,11267):s+=.17*sin(t*TAU*f+u(0,TAU))
    play(drums,a,s*edge(t,.00085,d*.19)*exp(-t/(.32*d))*(.88+.17*drift(t,920)),g,p,.14)

def slide(a,d,g,points,bite=0,body=.9):
    # Dry mono oscillator plus a resonant band that opens on plucked attacks.
    t=time(d);r=t/d; h=ph(env(r,*points)*(1+.027*exp(-t/.018)))
    s=sin(h)+.116*sin(3*h-.2)+.038*sin(5*h+.8)
    chord=.48*sin(2*h+.18)+.22*sin(3*h-.23)+.51*sin(5*h)+sin(7*h)+.7*sin(9*h)+.32*sin(11*h)+.1*sin(13*h)
    s+=bite*chord*(.095+.33*exp(-t/.155))
    x=(.63*s+.37*np.tanh(1.67*s))*edge(t,.008,min(.048,d*.15))
    play(bass,a,x*body,g)

def flex(a,d,f,g,bite=.12,tail=1):
    slide(a,d,g,[0,f, .79,f,1,tail*f],bite)

def chirrup(a,d,g,p,points,grain=.07,wet=.3,tail=.3):
    # Finger squeak and pitched, rubbery UI calls. Intentionally unequal slopes.
    t=time(d);r=t/d; f=env(r,*points)*(1+.011*drift(t,81)+.01*sin(t*64))
    h=ph(f);x=sin(h+.32*sin(h*2.01))+.39*sin(2*h+.6)+grain*noise(t,1360,6320)
    x*=edge(t,min(.026,d*.24),d*tail)*(.87+.13*sin(pi*r))
    play(calls,a,x,g,p,wet,.095)

def sing(a,d,g,p,points,shape='ah',wet=.25):
    # A mouth-like synth. Harmonics scan three moving formants, with independent
    # pitch flutter and a short aspirated onset. No speech, recordings or models.
    t=time(d);r=t/d;f=env(r,*points)*(1+.009*drift(t,93)+.015*sin(t*51))
    h=ph(f); op=env(r,0,.12,.29,1,.65,.86,1,.17)
    if shape=='ow': reson=[(390+222*op,115,1),(770+198*op,129,.61),(2280+210*op,230,.18)]
    elif shape=='ye': reson=[(490+424*op,151,1),(2230-447*op,166,.72),(2900-195*op,230,.47)]
    elif shape=='who': reson=[(370+181*op,123,.69),(744+249*op,162,1),(2400+75*op,225,.18)]
    else: reson=[(560+135*op,180,.53),(1185+33*op,135,1),(2500+110*op,210,.29)]
    v=np.zeros_like(t)
    for j in range(1,min(29,int(9200/f.min()))):
        pole=.065/j+sum(w*exp(-.5*((f*j-c)/b)**2) for c,b,w in reson)
        v+=sin(h*j+.38*j**.7)*pole*(2/j)**.4
    v/=np.std(v)+1e-6
    v=.72*np.tanh(.94*v)+.18*v+.12*noise(t,1020,5900)*(.3+exp(-t/.05))
    play(calls,a,v*edge(t,.014,d*.21)*(.85+.085*drift(t,62)),g,p,wet,.116)

def shout(a,g,p):
    sing(a,.23,g,p,[0,386,.22,441,.38,455,.72,428,1,302],'ye')
    sing(a+.009,.2,g-8,-p,[0,391,.26,457,.44,451,.85,434,1,358],'ye')

def chop(a,g,p):
    sing(a,.238,g,p,[0,489,.18,592,.46,596,.84,590,1,585],'ah')
    sing(a+.015,.193,g-7,-p,[0,306,.34,295,.85,297,1,280],'ah')

def brass(a,d,f,g):
    # Each section hit is played by three slightly out-of-tune reeds. A breathy
    # stereo attack opens into odd harmonics; lower player sits an octave down.
    for ratio,pan,lvl in [(1.009,.91,-3),(.993,-.91,-3),(.5,.05,-8)]:
        t=time(d);r=t/d;h=ph(f*ratio*(1-.107*exp(-t/.012)+.006*sin(t*34)+.004*drift(t,39)-.034*r**6))
        v=0
        for j in range(1,22):
            w=(1 if j%2 else .62)/j**.95
            v+=sin(h*j+u(0,.27))*w*(.6+.54*exp(-t*j/.48))
        v+=noise(t,2900,8700)*(.043+.071*exp(-t/.05))
        v=np.tanh(1.32*v)*edge(t,.009,.021)*env(r,0,.91,.21,1,.42,.74,.75,.87,1,.61)
        play(colour,a+u(-.003,.004),v,g+lvl,pan,.36,.094)

def dance():
    # Photo aperture and scale cascade. Break every two beats to throw a reply.
    for i in range(18,30):
        a=beat(i); kick(a,-3.8)
        hat(a+.267,-19,.36*(-1)**i,.208)
        for j in (1,3):hat(a+.133*j+.007,-28,.4*(-1)**j,.06)
        if i%2:
            palm(a,-11);chop(a+.265,-14,.26)
        else:
            sing(a+.285,.155,-13,-.18,[0,168,.2,231,.39,245,.66,217,1,173],'ow')
            stick(a+.409,-19,.3)
    for i,g in [(18,-2.7),(20,-4.1),(22,-3.6),(24,-3.8),(26,-3.6),(28,-4.4)]:
        a=beat(i);f=49 if i<24 else (43.65 if i==24 else 38.89)
        flex(a,.526,f,g,1.09 if i==18 else .58)
        flex(a+.716,.122,f,g-1,.41)
        flex(a+.828,.186,f*2,g-5,.56,1.05)
        for j,offset in enumerate((.116,.396,.714,.873)):
            if i==18 and j<2 or i==24 and j==3 or i==28 and j==1: continue
            brass(a+offset,[.151,.167,.119,.167][j], [492,493,440,391,392,393][(i-18)//2],[-13,-12,-13,-12][j])
        if i==18:shout(a+.012,-10,-.14)
        if i in (22,26):chirrup(a+.113,.18,-16,.2,[0,692,.56,905,1,370])
        if i==24:chirrup(a+.057,.309,-15,.44,[0,1460,.19,1240,.61,512,1,230],.16)
        if i==28:drum(a+.35,178,-11,-.1,.19)

def sweep(a,lead,tail,g,lo,hi,pan=.5,grain=0):
    t=time(lead+tail); x=t-lead
    v=env(x,-lead,0,-lead*.56,.17,-lead*.15,.76,0,1,tail*.29,.48,tail,0)
    z=noise(t,lo,hi)*.67+v*noise(t,hi*.56,min(hi*3.1,17600))*.32
    z*=1+grain*sin(TAU*(t*13+t*t*37))
    play(space,a-lead,z*v,g,pan*np.tanh(x*4/lead),.31)

def swell(a,d,f,g,points=(0,.98,1,1),attack=.75,release=.14):
    t=time(d);r=t/d
    for pan in [-.92,.86]:
        h=ph(f*env(r,*points)*(1+.009*pan+.003*drift(t,11)+.006*sin(t*5+pan)))
        v=sin(h)+.27*sin(h*2)+.19*sin(h*3-.8)+.09*sin(h*5)
        play(space,a,v*edge(t,attack*d,release*d)**1.3,g-3,pan,.64,.19)

def wavefront():
    slide(0,2.97,-4,[0,76,.086,49,.62,49,1,48],.17)
    bass[:round(3*S)]*=env(T[:round(3*S)],0,.3,.2,1,.64,.92,1.65,.62,2.1,.43,2.58,.14,3,0)[:,None]
    sweep(.112,.13,.85,-24,83,520,.4)
    sweep(1.365,.74,.98,-25,177,760,-.6)
    swell(.64,1.76,389,-20,[0,.61,.25,.91,.48,1,.62,.998,1,.92],.39,.42)
    for f,g in [(99,-17),(196,-23),(295,-21),(396,-20),(586,-20),(789,-24),(1175,-23)]:
        swell(1.57+u(-.32,.38),2.8,f,g,[0,.88,.39,.983,.77,1,1,1],.81,.24)
    slide(.92,1.45,-20,[0,87,.43,92,.6,85,.82,90,1,68])
    slide(3.07,1.59,-13,[0,91,.13,104,.25,104,.57,78,.79,53,1,30],.33)
    sweep(4.35,2.47,.27,-18,108,4700,.63,.05)
    # Glints shorten as the letter fills the frame, spilling into a stutter.
    for k in range(14):
        a=3.317+.124*k-.00343*k*k
        drum(a,88+k*3,-29+k*.95,.28*(-1)**k,.088)
        stick(a,-39+k,.43*(-1)**k,740+31*k)
    for a,g in [(4.405,-4),(4.937,-6)]:kick(a,g)
    for k in range(7):
        a=4.456+k*.067+u(-.006,.006)
        flex(a,.063,39+k%3*8,-8,.72);stick(a,-13-k,(-1)**k*.55,180+k*48)
        if k in [1,2,4,5]:chirrup(a,.058,-18+k*.37,.59*(-1)**k,[0,763,.46,340,1,277])
    sing(4.85,.23,-11,-.13,[0,138,.35,359,.7,254,1,175],'ow',.45)
    sweep(5.427,.45,.047,-15,220,3100,-.69)
    swell(5.10,.372,394,-14,[0,.66,.59,.92,.88,1,1,1.12],.88,.09)

def hook(a,p=.3,g=-14):
    sing(a,.138,g,p,[0,255,.24,376,.48,416,.81,399,1,454],'who')
    chirrup(a+.005,.097,g-7,p,[0,630,.24,951,.68,1217,1,1063],.02,.18)

def bounce():
    for i in [0,1,2,4,5,6,7,8,10,11,12,14]:
        a=beat(i);kick(a,-4 if i==14 else -3)
        if i in (1,5,7,11):palm(a,-11,.04)
        if i in (0,4,6,10,12):stick(a+.403,-9,.04,339)
        if i in (1,4,5,6,7,10,11,14):
            stick(a+.27,-14 if i!=7 else -8,-.12,230)
            drum(a+.269,312,-12,-.27,.11,-.29)
        if i in (4,5,6,7,8,10):hat(a+.136,-25,.23,.058)
    for i in (0,10):
        a=beat(i);flex(a,.59,49,-2.1,1.07);flex(a+.662,.397,49,-4,.17)
        hook(a+.329);chop(a+.789,-13,.06)
    slide(6.539,.603,-3,[0,49,.2,46,.4,24,.8,19,1,18],.38)
    chirrup(6.665,.15,-16,.22,[0,674,.2,578,.8,593,1,526])
    chirrup(6.796,.267,-13,-.19,[0,1000,.21,888,.39,920,.55,686,.79,571,1,471],.19)
    sing(7.065,.184,-12,.17,[0,168,.37,196,.55,180,1,110],'ow')
    chirrup(7.216,.184,-14,-.17,[0,296,.65,320,.9,360,1,322])
    sweep(7.586,.153,.056,-22,1400,8500,-.77)
    slide(7.601,2.18,-5,[0,110,.077,97,.23,98,.25,49,.477,49,.576,54,.64,52,.708,61,.737,104,.81,98,.98,117,1,106],.21)
    swell(7.617,1.78,490,-16,[0,1.13,.046,1,.57,.999,.71,1.067,.86,1.12,1,.93],.04,.076)
    for a,f in [(7.88,338),(8.397,298),(8.936,251),(9.468,198),(10.644,340),(11.216,234),(11.713,194),(12.246,242)]:
        drum(a,f,-11,.08,.145,-.13)
    hook(7.935,-.3);chirrup(8.879,.34,-13,.18,[0,296,.49,392,.72,371,1,527])
    chirrup(9.143,.43,-14,.24,[0,600,.23,431,.38,546,.64,464,.89,378,1,358])
    slide(9.726,.576,-5,[0,99,.12,49,.6,49,1,35],.37)
    sweep(9.744,.177,.352,-19,247,3300,.7,.91)
    for k in range(6):stick(9.785+k*.053,-15-k*1.8,(-1)**k*.36,237+k*30)
    hook(10.312,.27,-23);chop(10.519,-15,-.17)
    slide(11.87,1.12,-9,[0,65,.17,116,.46,116,.49,58,.97,58,1,41],.25)
    chirrup(11.834,.46,-15,.21,[0,501,.21,463,.64,465,1,370],.023)
    hook(12.225,.35);sing(12.585,.23,-18,-.22,[0,261,.5,237,1,190],'ow')
    drum(12.902,159,-10,.15,.29,-.26);drum(13.166,175,-9,-.19,.23,.04)
    for i,f in enumerate([347,391,436,388]):swell(13.12+i*.05,.53,f,-21,attack=.18,release=.6)
    for j,f in enumerate([555,437,651,492,886,740,1141,909]):
        chirrup(13.282+.069*j,.125,-20+j*.57,(-1)**j*.39,[0,f*.66,.53,f,1,f*1.03],.058,.77)
    flex(13.704,.228,65,-9,.47);kick(13.967,-10)
    # Inhale through the Gemini glint.
    sweep(14.94,1.67,.11,-18,380,5720,.75)
    for f in [390,653,1310]:swell(13.53,1.63,f,-20,[0,.5,.4,.66,.74,1,1,1.19])
    drum(14.384,343,-12,-.11);palm(14.5,-12);kick(14.503,-6)
    sing(14.47,.36,-10,.03,[0,236,.22,309,.5,245,1,173],'who')
    slide(14.567,.439,-6,[0,97,.26,90,.32,55,1,55],.3)

def cascade():
    for i in (30,31,32,34,35,36,37,38,40):
        a=beat(i);kick(a,-3.1);hat(a+.267,-20,.31,.081)
        if i in (30,34,36,38):stick(a+.406,-10,.09,302)
        if i in (31,35,37):palm(a,-10)
        if i!=32:drum(a+.267,279,-14,-.22,.124,-.11)
    hook(21.716);chop(22.18,-14,.1);flex(21.646,.12,65,-8);flex(22.183,.112,65,-8)
    # Spring train through pill to beads. Hand drumming becomes a rolling ratchet.
    for j in range(12):
        a=22.743+j*B/8
        drum(a,288+18*j,-12+u(-1,1),.21*sin(j*.57),.084,.315)
        stick(a+.004,-17+j*.37,-.34*sin(j),508+39*j)
        chirrup(a,.059,-20,.34*sin(j*.6),[0,397,.33,536+17*j,1,312+27*j],.14,.11)
    chirrup(23.43,.13,-13,.03,[0,826,.56,1341,1,790]);stick(23.476,-9)
    flex(23.521,2.13,38.89,-3,.29);flex(25.653,1.01,58.27,-5.4,.48)
    flex(26.693,.412,49,-5,.2,.86)
    for j in range(3):
        a=23.876+j*B*2;hook(a,-.38+j*.34,-11-j)
        for k in [0,.25]:drum(a+.188+k,230 if not k else 343,-15,.2,.163,-.16)
    for j in [0,1,2,3,4]:
        swell(23.49+j*.145,3.91-j*.16,[196,392,782,1174,1556][j],-24-j*1.7,attack=.45,release=.26)
    sweep(26.285,1.5,.7,-26,253,4730,.88)
    chirrup(25.269,.553,-15,-.24,[0,389,.49,622,.67,481,1,474])
    sing(25.43,.664,-15,.19,[0,196,.3,254,.59,284,1,219],'ye',.63)
    for k,f in enumerate([155,170,213,242,276,172,200,293,338]):
        a=26.73+k*B/4; drum(a,f,-10+k%2,-.24+k*.07,.185)
        if k>2:stick(a,-13,.19,502)
    sweep(27.736,.63,.14,-20,450,5750,-.7)

def turn(a,g,pan):
    # A muted talking reed with a scoop into each eighth; two more formants
    # answer on the falling half of the gesture.
    sing(a,.25,g,pan,[0,144,.15,177,.44,195,.63,187,1,121],'ow',.36)
    chirrup(a+.044,.215,g-3,pan,[0,526,.46,591,1,453],.068)
    sing(a+.213,.211,g-2,-pan,[0,126,.28,171,.5,175,.89,168,1,145],'ow',.29)

def search():
    for i in range(42,55):
        a=beat(i); kick(a,-3.7 if i<46 or i>=50 else -6.9)
        if i in (43,45,51,53):palm(a,-11)
        if i<46 or i>=50:hat(a+.269,-18,-.41,.19)
        if i in (42,44,50,52):stick(a+.413,-12,.1)
    for i in [42,50]:
        a=beat(i);flex(a,.83,49,-2.7,1.04);flex(a+.83,.201,98,-7,.36)
        flex(a+2*B,.684,49,-3.5,.29)
        chop(a+.792,-13,.21)
    shout(27.78,-10,-.12);hook(28.142,.2,-13);hook(29.126,.22,-12)
    stick(28.495,-10,-.18,1161);sweep(28.639,.25,.37,-22,660,3800,-.85)
    for f in [392,782,1166]:swell(27.775,3.58,f,-22,attack=.098,release=.29)
    for j,f in enumerate([470,344,291,418]):chirrup(29.812+.278*j,.121,-20,.13*(-1)**j,[0,f*.56,.43,f,1,f*1.1])
    # From the query into the aurora: a wet bubbly trail and muted horns.
    for j in range(21):
        a=31.207+j*.023; f=u(291,996);chirrup(a,u(.046,.123),-22+u(-5,3),.48*sin(j*.65),[0,f*.54,.63,f,1,f*1.5],.056,.23)
    sweep(31.48,.265,.383,-19,430,3570,.79)
    swell(31.54,.545,352,-12,[0,.66,.49,1,1,1],.53,.36)
    chirrup(31.748,.271,-14,.29,[0,1590,.2,1080,.61,831,1,457])
    slide(31.749,.287,-7,[0,38,.48,45,1,75],.45)
    for i in range(4):
        a=beat(50+i);turn(a+.243,-11+i*.5,-.24*(-1)**i)
        brass(a+.011,.246,693,-19)
    for f,g in [(783,-22),(931,-23),(1174,-22)]:swell(32.03,3.88,f,g,attack=.15,release=.22)
    slide(34.255,2.124,-3.6,[0,82,.12,104,.26,79,.54,51,.78,39,1,33],.36)
    chirrup(34.49,.496,-10,-.16,[0,425,.24,346,.53,385,.73,335,1,240],.094)
    chop(35.003,-11,.07);turn(35.279,-13,.32)
    for j,f in enumerate([782,932,1180,1568]):
        a=35.482+.153*j;chirrup(a,.207,-14,-.28+j*.19,[0,f,.95,f,1,f*.97],.02,.61)
        drum(a,194+22*j,-13,-.25+.17*j,.127)
    for j in range(6):stick(35.81+j*.066,-17,.24*(-1)**j,835)
    sweep(36.23,.68,.11,-17,125,2600,-.55)
    kick(beat(58),-5);drum(36.272,152,-11,.23,.35)
    # Exchanged lines over a long low pressure drop, distant echos and scanner.
    slide(36.36,2.47,-8,[0,39,.1,29,.3,27,.92,27,1,35],.1)
    for j,f in enumerate([390,579,779,983]):swell(36.09,2.12,f,-26-j,[0,1,.31,1,.86,.98,1,.88],.05,.81)
    for a,g,f in [(36.43,-16,748),(36.8,-20,335),(37.06,-18,1130),(37.67,-22,667),(38.4,-21,960)]:stick(a,g,.2,f)
    kick(38.14,-10);flex(38.194,.437,49,-9,.2,.77)
    sweep(38.834,.37,.41,-31,530,5200,.81)
    for j in range(14):
        stick(38.733+.038*j+u(-.009,.009),-30+u(-4,2),-.32+.041*j,1277-j*52)
    chirrup(39.087,.215,-24,.15,[0,1205,.22,886,.44,1003,1,628])
    for a,f in [(37.19,104),(37.654,87),(39.293,104),(39.791,87),(40.041,104)]:flex(a,.579,f,-21,.07)
    kick(40.241,-10);flex(40.333,.461,43.65,-10,.23,.92)
    for j,f in enumerate([277,464,587,1174]):
        chirrup(40.72+j*.116,.216,-24,.26*(-1)**j,[0,f*.96,.41,f,1,f],.041,.48)
    sweep(42.064,.862,.097,-19,760,7350,-.58)
    swell(41.38,.78,1165,-22,[0,.51,.61,.78,1,1.2])

def lockup():
    for i in range(69,75):
        kick(beat(i),-3.3);hat(beat(i)+.265,-19,.35,.19)
        if i%2==0:palm(beat(i),-11)
    flex(42.121,.85,38.89,-3,.66);flex(42.997,.471,103.83,-8,.19)
    flex(43.474,.487,87.3,-7,.21);flex(44.026,.402,96,-8,.22)
    slide(44.435,1.54,-10,[0,78,.28,95,.52,114,.77,87,1,96],.65)
    shout(42.116,-10,.06);hook(42.477,.12,-12);hook(42.916,-.19,-12)
    chirrup(42.77,.5,-11,.13,[0,693,.29,776,.67,884,1,942],.037)
    chirrup(43.375,.281,-11,-.15,[0,1191,.17,1100,.33,1045,.58,938,.81,900,1,555],.054)
    shout(43.885,-13,-.33);stick(44.016,-11)
    chirrup(44.143,.28,-11,.06,[0,1910,.27,1660,.73,694,1,340],.07)
    turn(44.465,-11,.12);turn(44.961,-13,.32)
    for f in [348,466,698,932]:swell(44.149,2.24,f,-18,[0,1,.75,1,.96,.91,1,.61],.176,.12)
    for j in range(19):
        a=beat(74)+j*B/8
        if j<8 and j%2:continue
        drum(a,155+2.7*j,-10+u(-1,1),.36*sin(j*.53),.172,.08)
        stick(a+.003,-15+u(-1,1),-.27*sin(j*.59),530+j*7)
    chirrup(45.758,.51,-14,.24,[0,702,.32,558,.7,371,1,296],.035)
    sweep(46.303,1.21,.041,-17,162,4050,.6)
    cutoff=beat(77)
    for bus in [colour,drums,calls,bass,space,send,taps]:
        bus[round((cutoff-.019)*S):]*=env(T[round((cutoff-.019)*S):],cutoff-.019,1,cutoff,0)[:,None]
    kick(cutoff,-4);flex(cutoff,.666,49,-5,.95)
    t=time(2.14);h=ph(1573+6*exp(-t/.024))
    v=(sin(h)+.32*sin(.5*h)*exp(-t/.1)+.24*sin(2.67*h)*exp(-t/.06))*edge(t,.002,.22)*exp(-t/.184)
    play(calls,cutoff+.003,v,-9,.01,.59)

def reflections():
    wet=np.zeros_like(send)
    for c in (0,1):
        t=time(2.51);ir=noise(t,216,6090)*exp(-5.42*t)*edge(t,.035,.12)
        ir+=.41*noise(t,352,3560)*exp(-2.63*t)*edge(t,.231,.33)
        ir*=.74/np.linalg.norm(ir)
        for dt,g in [(.013,.25),(.021,-.21),(.047,.14),(.079,.1),(.109,-.09)]:ir[round((dt+u(-.003,.003))*S)]+=g
        wet[:,c]=signal.oaconvolve(.75*send[:,c]+.25*send[:,1-c],ir.astype('f'))[:N]
        for j in range(1,6):
            lag=round((j*B*.375+.018*c)*S)
            wet[lag:,c]+=.48**j*bp(taps[:-lag,(j+c)%2],330,4450/j**.42)
    return wet

def meter(x):
    log=subprocess.run(['ffmpeg','-nostats','-hide_banner','-f','f32le','-ar',str(S),'-ac','2','-i','-',
        '-af','loudnorm=I=-14:print_format=json','-f','null','-'],input=x.astype('<f4').tobytes(),stderr=subprocess.PIPE,check=True).stderr.decode()
    data=json.loads(log[log.rindex('{'):log.rindex('}')+1]);return [float(data[k]) for k in ('input_i','input_tp','input_lra')]

def master(x):
    x=bp(x,24,16900)
    x=1.15*np.tanh(.93*x)
    x*=db(-14-meter(x)[0]);pk=ndimage.maximum_filter1d(abs(x).max(axis=1),size=1881,origin=539)
    x*=ndimage.gaussian_filter1d(np.minimum(1,.81/(pk+1e-7)),68)[:,None]
    level,peak,_=meter(x)
    x*=db(min(-14-level,-1.6-peak));print('LUFS / dBTP / LU',meter(x));return x

def articulations():
    # A short dry rim above the clap, with a little slap from the other side.
    for i in (0,1,4,5,6,7,10,11,12,14,30,31,34,35,36,37,38,42,43,44,45,50,51,52,53,70,72):
        a=beat(i)+(.404 if i%2==0 else .268)
        if i in (70,72): a-=.14
        t=time(.11);f=u(175,237)
        h=ph(f+800*exp(-t/.002)); r=noise(t,1300,4800)
        v=(.68*sin(h)+.5*sin(h*1.7)+.38*sin(h*3.2)+.34*r)*exp(-t/.017)
        v+=.35*noise(t,3500,10100)*exp(-t/.008)
        x=np.tanh(2.7*v)*edge(t,.0006,.013)
        play(drums,a,x,-6.4,.1,.14)
        play(drums,a+.011,x*.37,-8,-.61,.07)
    # A spun, tight shaker for the dotted answers, not a constant top loop.
    for i in [*range(18,30),*range(50,54),*range(69,74)]:
        a=beat(i)
        for j,pan in enumerate((-.71,.72)):
            t=time(.315); r=t/.315
            grit=noise(t,2400,5400)+.22*noise(t,6700,12800)
            bite=env(r,0,0,.17,1,.56,.54,.85,.09,1,0)
            play(drums,a+.192+j*.014,grit*bite*(.81+.17*drift(t,570)),-25+u(-1,1),pan,.28)
    # Let the tiny beaded impacts tumble both left and right.
    for j in range(12):
        a=22.739+j*B/8
        drum(a+.019,120+5*j,-15,-.6*sin(j*.66),.084,-.26)
        stick(a+.024,-16,.89*sin(j*.77),u(480,900))
    slide(22.69,.222,-14,[0,67,.5,47,1,74],.26)
    flex(22.945,.33,100,-24,.2)
    flex(23.28,.24,124,-21,.18,.89)
    # Smear the reel stop in two steps, then fall fast for the wordmark.
    chirrup(9.867,.421,-18,.02,[0,211,.25,183,.31,238,.65,114,1,99],.11)
    chirrup(11.19,.308,-16,.21,[0,302,.35,165,.43,215,.6,126,1,90],.12)
    for a in [7.597,10.788,26.728,36.269]:
        drum(a+.039,157,-10,-.25,.18,-.61)
    # New counter-voice. Open the vowel wider and break it with breath.
    for i in (18,20,22,24,26,28):
        a=beat(i); f=[492,492,439,395,395,401][(i-18)//2]
        for off in (.136,.398,.686,.93):
            if i==18 and off<.24: continue
            sing(a+off,.189,-17,.41*(-1)**(i//2),[0,f*.35,.21,f*.51,.57,f*.502,.81,f*.475,1,f*.341],'ye',.39)
        shout(a+.34,-18,.55*(-1)**(i//2))
    for a in (5.786,6.239,7.93,10.521,11.55,15.808,19.004,21.72,24.952,27.812,33.116,42.15,43.368):
        sweep(a+.022,.05,.091,-21,1620,5640,-.35)
    for a in [14.5,15.03,16.085,17.16,18.21,19.27,20.34,27.79,32.015,33.085,34.12,42.11,43.168,44.24]:
        t=time(.23)
        w=bp(noise(t,450,6200),2100,5300)
        x=w*edge(t,.002,.06)*(.48*exp(-t/.069)+.75*exp(-t/.006))
        play(drums,a+.003,x,-14,.45,.4)
        play(drums,a+.008,x,-16,-.72,.3)
    # Light glass spit at the cusp of the capsule flip.
    for i in range(7):
        a=22.9+i*.092+u(-.008,.008)
        f=u(470,1170)
        chirrup(a,.064,-18+u(-2,2),u(-.48,.47),[0,f*.84,.18,f,.97,1.83*f,1,1.9*f],.012,.4)
    for i in [*range(18,30),*range(50,54),*range(69,74)]:
        t=time(.074); x=noise(t,5700,13100)*exp(-t/.016)*edge(t,.0008,.023)
        play(drums,beat(i)+.007,x,-11,.14,.15)

def mix():
    # Make room in the center for the two questions and the reply.
    duck=env(T,0,1,29.52,1,29.775,.51,31.108,.51,31.37,1,36.89,1,37.105,.79,38.7,.79,
             38.92,1,39.52,1,39.68,.68,41.65,.68,42.07,1)
    low=env(T,0,1,29.64,1,29.86,.82,30.98,.82,31.31,1,36.51,1,38.1,.93,39,1)
    wet=reflections()
    # Muffle the opening, and spread the reeds around a solid mono bass core.
    focus=env(T,0,.83,.73,.82,1.8,.67,3.84,.53,4.4,1,46.26,1,46.35,.85)
    stuff=(colour*1.22+space+calls+wet*.96)*focus[:,None]
    width=env(T,0,.94,4,1.32,5.9,.67,7.65,.38,9.62,.43,10.37,1,14,.88,15,1.17,
              21.26,1.04,21.39,1.78,23.43,1.69,23.73,.82,28,.53,31.5,.38,34,.56,
              35.7,.25,36.6,.69,41.92,.88,42.06,.85,44.69,.33,46.35,.11)
    stuff+=(stuff-stuff.mean(axis=1)[:,None])*width[:,None]
    drums_bright=drums+.24*bp(drums,2150,14400)
    music=stuff*duck[:,None]+(drums_bright+bass)*low[:,None]
    # Stagger the transient edge on the backbeat, and roll the low note out of the mark.
    music+=bp(music,2600,5600)*env(T,0,0,5.5,.14,8,.25,14,.21,15,.47,21,.53,28,.46,32,.38,36,.07,42,.41,46.32,0)[:,None]
    music*=env(T,0,1.05,2.5,1.04,4.4,1.12,7.39,1.09,7.63,.95,12.7,.96,13.04,1.24,
                14.84,1.19,15,1.01,21.3,1,21.4,1.27,23.42,1.32,23.54,1,27.6,1.03,28,1,
                35,1,36.38,1.14,41.69,1.21,42.07,1.05,46.35,1,46.72,.98,46.96,.57,47.22,1)[:,None]
    music*=env(T,0,0,.024,1,46.873,1,47.19,.42,48.31,.06,48.92,0)[:,None]
    y=master(music)
    assert y.shape==(N,2) and np.isfinite(y).all() and abs(y).max()<.95
    path=Path(__file__).with_name('score.wav');tmp=path.with_suffix('.part.wav')
    sf.write(tmp,y,S,subtype='PCM_24');tmp.replace(path)

if __name__=='__main__':
    wavefront();bounce();dance();cascade();search();lockup();articulations();mix()
