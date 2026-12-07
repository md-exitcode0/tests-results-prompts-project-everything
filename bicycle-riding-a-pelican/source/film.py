"""Choreography: for any moment, where everything is, what it is feeling and where the camera sits.

Every shot is a pure function of time, so motion blur can sample just before and after a frame.
"""
import math

import numpy as np

import timeline as TL
from bike import REAR, Bicycle
from common import Xf, about, curve, euler, lerp, norm, rot, smooth
from fx import Fx
from pelican import POSE, Pelican
from props import Props
from whale import Whale

TAU = 2 * math.pi
BIKE_SCALE = 1.17
RIDER_SCALE = 1.46  # the bike grows a little when it has to carry the bird
V = lambda *a: np.array(a, float)


def pulse(t, at, rise=0.1, fall=0.25):
    """0 -> 1 -> 0 bump centred at `at`."""
    return float(smooth(at - rise, at, t) * (1 - smooth(at, at + fall, t)))


def ring_at(t):
    r = 0.0
    for b in TL.BELLS:
        if b <= t < b + 0.75:
            r = max(r, float(smooth(b, b + 0.02, t) * (1 - smooth(b + 0.45, b + 0.75, t))))
    return r


def blink(t, times, width=0.075):
    return max([max(0.0, 1 - abs(t - b) / width) for b in times] + [0.0])


def orbit(centre, az, el, dist):
    a, e = math.radians(az), math.radians(el)
    return np.asarray(centre, float) + dist * V(math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))


def shake(t, amp, f=1.0):
    return amp * V(math.sin(t * 37.1 * f) + 0.5 * math.sin(t * 71.3 * f + 1),
                   math.sin(t * 43.7 * f + 2) + 0.5 * math.sin(t * 61.9 * f),
                   math.sin(t * 53.3 * f + 4) + 0.5 * math.sin(t * 83.1 * f + 2))


def handheld(t, amp=0.025):
    return amp * V(math.sin(t * 1.7) + 0.6 * math.sin(t * 2.9 + 1), math.sin(t * 2.3 + 2) + 0.5 * math.sin(t * 3.7),
                   math.sin(t * 2.1 + 4) + 0.5 * math.sin(t * 3.1 + 2))


class Film:
    def __init__(self, ocean):
        self.ocean = ocean
        self.pelican = Pelican()
        self.bike = Bicycle()
        self.props = Props()
        self.whale_rig = Whale()
        self.fx = Fx()
        self.rigs = [self.pelican, self.bike, self.props, self.whale_rig, self.fx]
        self.build_effects()

    # ------------------------------------------------------------ shared moves
    def flight(self, t, height=3.2, freq=1.55, amp=0.52, x=0.0, y=0.0, phase0=0.0, **kw):
        ph = TAU * freq * t + phase0
        k = amp / 0.55
        p = dict(POSE)
        p.update(pos=V(x, y, height - 0.085 * math.sin(ph) * k + 0.03 * math.sin(t * 1.3)),
                 phase=ph, amp=amp, pitch=0.025 * math.cos(ph) * k + 0.02, roll=0.025 * math.sin(t * 1.1),
                 head=V(1.22, 0.0, 0.70 + 0.050 * math.sin(ph) * k), swing=0.16 * math.sin(ph - 1.2) * k,
                 flutter=t)
        p.update(kw)
        return p

    def mount(self, pel, t, wheelie=0.0, hop=0.0, lean=0.0, speed=11.0, **kw):
        """Seat the bicycle on the pelican's back."""
        T = self.pelican.xform(pel)
        k = pel["amp"] / 0.55
        jig = 0.018 * math.sin(pel["phase"] - 1.7) * k
        seat = Xf((-0.20, 0.0, 0.262 + jig + hop), s=BIKE_SCALE)
        tip = about(REAR * (1, 0, 1), rot((1, 0, 0), lean) @ rot((0, 1, 0), -(0.145 + wheelie + 0.028 * math.sin(pel["phase"] - 2.1) * k)))
        p = dict(xf=T @ seat @ tip, wheel=speed * t, crank=speed * 0.55 * t, time=t, ring=ring_at(t),
                 wind=V(-1.0, 0.05, 0.12), steer=0.07 * math.sin(t * 2.2))
        p.update(kw)
        return p

    def reins(self, pel, bike, sag=0.17):
        a = self.pelican.anchors(pel)
        b = self.bike.anchors(bike)
        return [(b["grips"][0], a["mouth"][0], sag), (b["grips"][1], a["mouth"][1], sag)]

    def carrot(self, pel, bike, t, tip=(2.62, -0.04, 1.34), swing=1.0, lift=0.0, length=0.54, fish=True):
        """Rod from the handlebars to just beyond the bill, with the fish swinging below."""
        T = self.pelican.xform(pel)
        base = self.bike.anchors(bike)["rod"]
        tp = T(V(*tip) + V(0, 0, lift + 0.035 * math.sin(pel["phase"] - 2.4)))
        bend = (base + tp) / 2 + V(0, 0, 0.62 + 0.25 * lift)
        ax = swing * (0.26 * math.sin(t * 5.3) + 0.09 * math.sin(t * 8.9 + 1))
        ay = swing * (0.22 * math.sin(t * 4.1 + 2.0))
        d = norm(V(math.sin(ax) - 0.06, math.sin(ay), -1.0))
        centre = tp + d * length
        nose = -d
        end = centre + nose * 0.19
        spec = (centre, nose, t * 17.0, 1.18) if fish else None
        return (base, bend, tp, end), spec, centre

    # ------------------------------------------------------------ shots
    def hero(self, t, u):
        pel = self.flight(t, lid=0.33, shut=blink(t, (1.75, 3.6), 0.09), tilt=0.20, jaw=0.04 + 0.03 * math.sin(t * 7),
                          dih=curve([(0, 0.17), (1.85, 0.14), (2.55, -0.13), (4.4, -0.11)], t),
                          amp=curve([(0, 0.50), (1.85, 0.47), (2.55, 0.13), (4.4, 0.17)], t), freq=1.5, phase0=-1.75)
        centre = V(0.56, 0, 3.2 + 0.58)
        az = curve([(0, -55), (2.2, -66), (4.4, -80)], u)
        el = curve([(0, 6.0), (2.2, 8.0), (4.4, 3.0)], u)
        dist = curve([(0, 8.5), (2.2, 9.1), (4.4, 8.2)], u)
        cam = orbit(centre, az, el, dist) + handheld(t)
        glance = float(smooth(2.25, 2.55, t))
        bike = self.mount(pel, t, wheelie=0.20 * pulse(t, 1.15, 0.2, 0.55) + 0.10 * glance, speed=13.0,
                          gaze=(0.78, -0.60, -0.10), lid=0.08, shut=blink(t, (0.62, 3.05), 0.09), lid_lo=0.10 + 0.34 * glance, tilt=0.0)
        a = self.bike.anchors(bike)
        if glance > 0:
            fwd = a["eye"] + bike["xf"].vec(V(1.6, -1.25, -0.2))
            bike["look"] = lerp(fwd, cam, glance)
        rod, fish, centre_fish = self.carrot(pel, bike, t, swing=0.8)
        pel["look"] = centre_fish
        props = dict(rod=rod, fish=fish, reins=self.reins(pel, bike))
        return dict(pel=pel, bike=bike, props=props, cam=(cam, centre, math.radians(-2.0)), lens=55,
                    focus=np.linalg.norm(cam - a["eye"]), fstop=1.0,
                    sea=dict(scroll=7.5 * t, speed=7.5, chop=1.0),
                    light=dict(sun_az=-18, sun_el=16, fill_dir=(0.9, -0.1, 0.4), fill=0.75, sun=4.5, rim=2.6,
                               rim_dir=(-0.6, 0.7, 0.35), exposure=0.0))

    def face(self, t, u):
        lunge = float(smooth(TL.LUNGE_MISS - 0.22, TL.LUNGE_MISS, t) * (1 - smooth(TL.LUNGE_MISS + 0.14, TL.LUNGE_MISS + 0.55, t)))
        jaw = curve([(4.4, 0.06), (5.5, 0.09), (5.95, 0.05), (6.18, 0.52), (6.30, 0.50), (6.38, 0.0), (7.3, 0.0)], t)
        dead = float(smooth(6.55, 6.80, t))
        pel = self.flight(t, lid=curve([(4.4, 0.30), (5.4, 0.22), (5.9, 0.06), (6.3, 0.0), (6.4, 0.95), (6.55, 0.92), (6.78, 0.50), (7.3, 0.52)], t),
                          tilt=lerp(0.18, -0.05, dead), jaw=jaw)
        pel["head"] = pel["head"] + V(0.46 * lunge, -0.02 * lunge, -0.03 * lunge)
        pel["head_dir"] = norm(lerp(V(1.0, 0.02, -0.10), V(0.80, -0.60, -0.06), dead))
        jerk = float(smooth(TL.LUNGE_MISS - 0.06, TL.LUNGE_MISS + 0.06, t) * (1 - smooth(6.55, 6.95, t)))
        bike = self.mount(pel, t, speed=13.0, lid=0.18, lid_lo=0.12 + 0.35 * smooth(6.4, 6.6, t), gaze=(0.9, -0.1, -0.35),
                          wheelie=0.26 * jerk)
        rod, fish, cf = self.carrot(pel, bike, t, swing=1.15, lift=0.62 * jerk)
        a = self.pelican.anchors(pel)
        bike["look"] = a["head"] + V(0.3, 0, 0)
        cam_p = V(*curve([(4.4, (4.65, -4.75, 3.98)), (6.0, (4.15, -4.45, 4.04)), (7.3, (4.00, -4.50, 4.12))], t)) + handheld(t, 0.018)
        tgt = V(*curve([(4.4, (1.55, 0, 4.10)), (6.1, (1.78, 0, 4.06)), (6.6, (1.46, 0, 4.08)), (7.3, (1.38, 0, 4.10))], t))
        pel["look"] = lerp(cf, cam_p, dead)
        props = dict(rod=rod, fish=fish, reins=self.reins(pel, bike))
        return dict(pel=pel, bike=bike, props=props, cam=(cam_p, tgt, math.radians(2.5)), lens=58,
                    focus=np.linalg.norm(cam_p - a["eye_r"]), fstop=0.75,
                    sea=dict(scroll=60 + 7.5 * t, speed=7.5, chop=1.0),
                    light=dict(sun_az=-8, sun_el=17, fill_dir=(0.2, -1.0, 0.25), fill=0.8, sun=4.3, rim=2.6,
                               rim_dir=(-0.5, 0.85, 0.3), exposure=-0.05))

    # ------------------------------------------------------------ skim: the bicycle water-skis
    @staticmethod
    def skim_scroll(t):
        return 150.0 + 12.0 * t

    def ski_contact(self, t):
        """Where the rear wheel meets the water, before wave height."""
        return (-2.05 + 0.28 * math.sin(2.1 * t), -1.05 + 0.44 * math.sin(2.7 * t + 0.4))

    def water(self, x, y, t, scroll, chop):
        s = [self.ocean.height(x, y, t + d, scroll + 12.0 * d, chop)[0] for d in (-0.09, -0.03, 0.03, 0.09)]
        return float(np.mean(s))

    def skim(self, t, u):
        deadpan = float(smooth(9.65, 9.85, t) * (1 - smooth(10.35, 10.55, t)))
        h = curve([(7.3, 3.05), (7.75, 2.95), (8.4, 2.60), (10.5, 2.60), (11.4, 2.80)], t)
        pel = self.flight(t, height=h, freq=1.75, amp=curve([(7.3, 0.14), (8.2, 0.20), (9.0, 0.34), (11.4, 0.50)], t),
                          dih=0.19, y=0.12 * math.sin(2.7 * t - 0.5), lid=lerp(0.34, 0.52, deadpan), tilt=lerp(0.32, -0.05, deadpan))
        off = float(smooth(7.72, 8.35, t))
        back = float(smooth(10.55, 11.22, t))
        w = off * (1 - back)  # 0 on the pelican's back, 1 on the water
        seated = self.mount(pel, t, speed=13.0, wheelie=0.30 * pulse(t, 7.65, 0.3, 0.2), wind=V(-1.0, 0.0, 0.1))
        S = seated["xf"]
        mid = V(0.0, 0.0, 0.45)
        cx, cy = self.ski_contact(t)
        wz = self.water(cx, cy, t, self.skim_scroll(t), 0.72)
        pitch = 0.50 + 0.11 * math.sin(5.3 * t) + 0.05 * math.sin(9.1 * t)
        R_ski = euler(0.14 * math.cos(2.7 * t + 0.4), pitch, -0.30 * math.cos(2.7 * t + 0.4))
        ski = Xf(V(cx, cy, wz - 0.035) - R_ski @ (V(REAR[0], 0, 0.0) * BIKE_SCALE), R_ski, BIKE_SCALE)
        arc = 1.05 * math.sin(math.pi * off) * (1 - back) + 1.75 * math.sin(math.pi * back)
        centre = lerp(S(mid), ski(mid), w) + V(0, -0.35 * math.sin(math.pi * back), arc)
        if w >= 0.999:
            R = R_ski
        else:
            # leave with a hop; come home with a full backflip
            base_pitch = lerp(0.15, pitch, w) + 0.45 * math.sin(math.pi * off) * (1 - back) + 2 * math.pi * float(smooth(0.03, 0.97, back))
            R = euler(0.14 * math.cos(2.7 * t + 0.4) * w, base_pitch, lerp(pel["roll"], -0.30 * math.cos(2.7 * t + 0.4), w))
        xf = Xf(centre - R @ (mid * BIKE_SCALE), R, BIKE_SCALE)
        if w < 0.001:
            xf = S
        joy = float(smooth(8.2, 8.55, t))
        bike = dict(seated)
        bike.update(xf=xf, wheel=26.0 * t, crank=9.0 * t, lid=0.06 + blink(t, (9.05,)) * 0.8, lid_lo=0.12 + 0.34 * joy,
                    gaze=(0.82, -0.55, 0.0), flap=1.45, wind=V(-1.0, 0.0, 0.14 + 0.2 * math.sin(math.pi * back)),
                    steer=0.16 * math.sin(2.7 * t + 1.6) * w)
        a = self.pelican.anchors(pel)
        planted = float(smooth(7.72, 8.0, t) * (1 - smooth(11.0, 11.25, t)))
        rod, fish, cf = self.carrot(pel, bike, t, swing=1.2)
        base = lerp(rod[0], a["T"](V(-0.12, -0.02, 0.36)), planted)
        bend = (base + rod[2]) / 2 + V(0, 0, 0.60)
        rod = (base, bend, rod[2], rod[3])
        ground = V(0.0, 0.0, 0.0)
        mx = float(smooth(7.6, 8.7, t) * (1 - smooth(10.5, 11.4, t)))
        tgt = V(lerp(0.65, -0.20, mx), -0.35 * mx, lerp(h + 0.55, 1.78, mx)) + ground
        az = curve([(7.3, -66), (8.5, -34), (10.0, -27), (10.6, -40), (11.4, -66)], t)
        el = curve([(7.3, 9), (8.5, 10), (10.0, 8.5), (11.4, 6)], t)
        dist = curve([(7.3, 9.6), (8.5, 9.7), (10.0, 9.1), (11.4, 10.4)], t)
        cam = orbit(tgt, az, el, dist) + handheld(t, 0.03) + shake(t, 0.012 * w)
        cam[2] = max(cam[2], 1.15)
        pel["look"] = lerp(cf, cam, deadpan)
        pel["head_dir"] = norm(lerp(V(1.0, 0.0, -0.10), V(0.82, -0.57, -0.05), deadpan))
        grips = self.bike.anchors(bike)["grips"]
        mouth = a["mouth"]
        reins = [(grips[0], mouth[0], lerp(0.17, 0.06, w)), (grips[1], mouth[1], lerp(0.17, 0.06, w))]
        return dict(pel=pel, bike=bike, props=dict(rod=rod, fish=fish, reins=reins), cam=(cam, tgt, math.radians(-4.0 * mx)),
                    lens=50, focus=np.linalg.norm(cam - lerp(a["head"], xf(mid), 0.6 * mx)), fstop=1.1,
                    sea=dict(scroll=self.skim_scroll(t), speed=12.0, chop=0.72, foam=self.fx.sea("skim", t)),
                    light=dict(sun_az=-8, sun_el=17, fill_dir=(0.85, -0.35, 0.4), fill=0.8, sun=4.5, rim=2.8,
                               rim_dir=(-0.6, 0.7, 0.35), exposure=0.0, glint=1.3, glint_az=168, glint_el=14))

    # ------------------------------------------------------------ whale
    WHALE_SCALE = 1.36

    def whale_pose(self, t):
        tau = t - TL.BREACH
        if tau < -0.45 or tau > 2.95:
            return None
        z = -6.15 + 12.4 * tau - 4.2 * tau * tau
        if tau < 0:
            z = -6.15 + 12.4 * tau * 0.55
        return dict(pos=V(-1.9 - 1.5 * tau, 7.6 - 0.5 * tau, z), scale=self.WHALE_SCALE,
                    yaw=curve([(-0.45, -1.05), (1.4, -1.15), (2.9, -1.35)], tau),
                    pitch=curve([(-0.45, 1.38), (0.5, 1.33), (1.35, 1.08), (2.0, 0.62), (2.5, 0.22), (2.95, -0.08)], tau),
                    roll=curve([(-0.45, -0.55), (0.6, -0.25), (1.35, 0.40), (2.1, 1.20), (2.95, 1.75)], tau),
                    flex=0.55 * math.sin(2.4 * tau - 0.8))

    def whale_shot(self, t, u):
        startle = float(smooth(12.0, 12.2, t) * (1 - smooth(14.7, 15.2, t)))
        h = curve([(11.4, 2.75), (12.1, 2.95), (13.0, 3.60), (14.2, 3.55), (15.8, 3.25)], t)
        y = curve([(11.4, 0.0), (12.1, -0.05), (13.1, -0.85), (14.4, -0.75), (15.8, -0.4)], t)
        pel = self.flight(t, height=h, y=y, freq=1.85, amp=0.52 + 0.10 * pulse(t, 12.6, 0.5, 1.2), dih=0.12,
                          roll=curve([(11.4, 0.0), (12.2, 0.04), (12.9, 0.34), (14.1, 0.16), (15.8, 0.0)], t),
                          lid=lerp(0.30, 0.0, startle), tilt=lerp(0.2, -0.35, startle), jaw=0.05 + 0.20 * startle)
        pel["head_dir"] = norm(lerp(V(1.0, 0.0, -0.10), V(0.55, 0.80, 0.16), startle))
        wp = self.whale_pose(t)
        whead = V(-3.0, 7.0, 4.5) if wp is None else self.whale_rig.xform(wp)(V(3.2, 0, 0))
        whead = V(whead[0], whead[1], max(whead[2], 1.5))
        pel["look"] = lerp(V(3.0, y, h + 0.8), whead, startle)
        happy = float(smooth(14.45, 14.7, t))
        bike = self.mount(pel, t, speed=13.0, lid=0.03, lid_lo=0.08 + 0.40 * happy, wheelie=0.28 * pulse(t, 12.35, 0.25, 0.7),
                          gaze=(0.7, -0.7, 0.0))
        eye = self.bike.anchors(bike)["eye"]
        if startle > 0:
            bike["look"] = lerp(eye + V(2.0, -1.5, 0), whead, startle)
        rod, fish, cf = self.carrot(pel, bike, t, swing=1.5)
        tgt = V(*curve([(11.4, (0.25, 0.2, 3.35)), (12.35, (-1.35, 1.9, 3.65)), (13.4, (-1.55, 2.1, 3.85)), (15.8, (-0.15, 0.6, 3.75))], t))
        az = curve([(11.4, -74), (12.4, -92), (13.6, -86), (15.8, -68)], t)
        el = curve([(11.4, 5), (12.4, -2.5), (13.8, -1.5), (15.8, 4)], t)
        dist = curve([(11.4, 10.4), (12.4, 13.6), (13.6, 14.8), (15.8, 11.4)], t)
        cam = orbit(tgt, az, el, dist) + handheld(t, 0.025) + shake(t, 0.09 * pulse(t, 14.12, 0.08, 0.7) + 0.03 * pulse(t, 11.95, 0.1, 0.5))
        props = dict(rod=rod, fish=fish, reins=self.reins(pel, bike))
        return dict(pel=pel, bike=bike, props=props, whale=wp, cam=(cam, tgt, math.radians(curve([(11.4, -3), (13.2, 4), (15.8, 0)], t))),
                    lens=40, focus=np.linalg.norm(cam - bike["xf"](V(0, 0, 0.5))), fstop=1.6,
                    sea=dict(scroll=400 + 6.5 * t, speed=6.5, chop=0.95, foam=self.fx.sea("whale", t)),
                    light=dict(sun_az=-42, sun_el=19, fill_dir=(0.2, -1.0, 0.35), fill=0.7, sun=4.7, rim=2.5,
                               rim_dir=(-0.7, 0.6, 0.35), exposure=0.0, glint=1.6, glint_az=128, glint_el=13))

    # ------------------------------------------------------------ the snack
    def gulp(self, t, u):
        caught = t >= TL.CHOMP
        lunge = curve([(15.8, 0), (16.3, -0.03), (16.55, -0.15), (16.76, 0.54), (16.95, 0.46), (17.35, 0.02), (18.9, 0)], t)
        swallow = float(smooth(17.05, 17.45, t) * (1 - smooth(18.45, 18.8, t)))
        pel = self.flight(t, amp=0.27, freq=1.5, dih=-0.05,
                          lid=curve([(15.8, 0.30), (16.05, 0.56), (16.5, 0.55), (16.63, 0.0), (16.80, 0.05), (18.9, 0.40)], t),
                          shut=float(smooth(16.84, 16.98, t)),
                          lid_lo=curve([(16.85, 0.0), (17.1, 0.55), (18.9, 0.55)], t),
                          tilt=curve([(15.8, 0.15), (16.05, 0.50), (16.55, 0.48), (16.95, -0.30), (18.9, -0.30)], t),
                          jaw=curve([(15.8, 0.03), (16.48, 0.05), (16.65, 0.74), (16.73, 0.60), (16.80, 0.0), (18.9, 0.0)], t),
                          bulge=curve([(16.74, 0.0), (16.83, 0.235), (17.5, 0.225), (17.86, 0.020), (17.95, 0.0)], t),
                          bulge_s=curve([(16.8, 0.64), (17.35, 0.55), (17.88, 0.0)], t),
                          gulp=curve([(17.66, 0.0), (17.85, 0.105), (18.35, 0.088), (18.62, 0.0)], t),
                          gulp_u=curve([(17.7, 0.90), (18.5, 0.06)], t),
                          swing=0.10 * math.sin(t * 9) * (1 - swallow))
        pel["head"] = pel["head"] + V(lunge, -0.015 * lunge, 0.17 * lunge + 0.20 * swallow)
        pel["head_dir"] = norm(lerp(V(1.0, 0.0, -0.08), V(0.93, -0.12, 0.34), swallow))
        jolt = pulse(t, TL.CHOMP + 0.06, 0.06, 0.5)
        shocked = float(smooth(16.84, 16.92, t))
        bike = self.mount(pel, t, speed=12.0, wheelie=0.22 * jolt,
                          lid=0.0, lid_lo=0.0, shut=1.0 - shocked,
                          gaze=(0.84, -0.54, -0.05 + 0.06 * math.sin(t * 6) * (1 - shocked)),
                          steer=0.12 * math.sin(t * 5.5) * (1 - shocked))
        a = self.pelican.anchors(pel)
        lift = 0.55 * float(smooth(TL.CHOMP, TL.CHOMP + 0.12, t)) * (1 - 0.7 * float(smooth(17.0, 17.5, t)))
        rod, fish, cf = self.carrot(pel, bike, t, swing=0.55, lift=lift)
        if caught:
            wob = math.exp(-(t - TL.CHOMP) * 3.0)
            end = rod[2] + V(-0.20 - 0.18 * math.sin(t * 19) * wob, 0.05, -0.20 - 0.10 * math.cos(t * 23) * wob)
            rod, fish = (rod[0], rod[1], rod[2], end), None
            look = lerp(rod[2], a["bill_mid"], float(smooth(17.15, 17.35, t)))
            look = lerp(look, a["T"](V(0.75, 0, 0.25)), float(smooth(17.85, 18.0, t)))
            look = lerp(look, a["eye_r"], float(smooth(18.45, 18.6, t)))
            bike["look"] = look
        glance = float(smooth(16.10, 16.22, t) * (1 - smooth(16.42, 16.52, t)))
        pel["look"] = lerp(cf, self.bike.anchors(bike)["eye"], glance)
        tgt = V(*curve([(15.8, (1.02, 0, 4.06)), (16.6, (1.34, 0, 4.04)), (17.3, (0.98, 0, 4.02)), (18.9, (0.94, 0, 4.00))], t))
        az = curve([(15.8, -82), (16.7, -75), (18.9, -62)], t)
        el = curve([(15.8, 2.0), (18.9, 4.5)], t)
        dist = curve([(15.8, 8.4), (16.5, 7.6), (16.8, 6.7), (17.4, 7.3), (18.9, 6.9)], t)
        cam = orbit(tgt, az, el, dist) + handheld(t, 0.015) + shake(t, 0.05 * pulse(t, TL.CHOMP + 0.02, 0.05, 0.3))
        props = dict(rod=rod, fish=fish, reins=self.reins(pel, bike))
        return dict(pel=pel, bike=bike, props=props, cam=(cam, tgt, math.radians(1.5)), lens=58,
                    focus=np.linalg.norm(cam - a["eye_r"]), fstop=0.85,
                    sea=dict(scroll=700 + 7.5 * t, speed=7.5, chop=1.0),
                    light=dict(sun_az=-30, sun_el=18, fill_dir=(0.15, -1.0, 0.3), fill=0.85, sun=4.3, rim=2.7,
                               rim_dir=(-0.6, 0.75, 0.3), exposure=-0.05, glint=1.0, glint_az=145, glint_el=13))

    # ------------------------------------------------------------ no fish, no flight
    @staticmethod
    def hang_scroll(t):
        a, b, v = TL.STOP, TL.STOP + 0.45, 7.5
        if t < a:
            return 900 + v * (t - a)
        k = min((t - a) / (b - a), 1.0)
        return 900 + v * (b - a) * (k - k ** 3 + 0.5 * k ** 4)

    def hang(self, t, u):
        still = float(smooth(TL.STOP, TL.STOP + 0.16, t))
        fall = max(t - TL.DROP, 0.0)
        bfall = max(t - TL.DROP - 0.20, 0.0)
        frozen_t = min(t, TL.STOP)
        h = 3.30 - 12.0 * fall * fall
        pel = dict(POSE)
        eye_open = float(smooth(20.05, 20.2, t))
        scared = float(smooth(TL.DROP - 0.08, TL.DROP + 0.02, t))
        pel.update(pos=V(0, 0, h), pitch=0.04 + 0.16 * smooth(TL.STOP, TL.STOP + 0.5, t), flutter=frozen_t,
                   phase=2 * math.pi * 1.5 * frozen_t, amp=0.46 * (1 - still), dih=lerp(0.1, 0.35, still),
                   fold=t > TL.STOP + 0.16,
                   head=V(1.14, -0.02, 0.80) + V(0, 0, 0.12 * scared), head_dir=norm((0.90, -0.42, 0.04)),
                   lid=lerp(lerp(0.30, 0.46, still), 0.0, scared), lid_lo=0.0, shut=still * (1 - scared),
                   shut_r=still * (1 - eye_open) * (1 - scared),
                   tilt=-0.15, jaw=0.34 * scared)
        if t > TL.STOP + 0.16:
            T = self.pelican.xform(pel)
            sway = 0.04 * math.sin(t * 2.2)
            pel["pedals"] = [T(V(-0.34 + sway, s * 0.20, -0.86)) for s in (1, -1)]
        bpel = dict(pel)
        bpel["pos"] = V(0, 0, 3.30 - 13.0 * bfall * bfall)
        sag = float(smooth(TL.STOP, TL.STOP + 0.5, t))
        up = float(smooth(TL.DROP + 0.18, TL.DROP + 0.35, t))
        wind = V(-1.0, 0.0, 0.12) * (1 - sag) + V(-0.12, -0.05, -1.0) * sag * (1 - up) + V(-0.05, 0.0, 1.0) * up
        realise = float(smooth(21.02, 21.1, t))
        bike = self.mount(bpel, frozen_t, speed=11.0, lid=lerp(0.02, 0.52, float(smooth(20.7, 20.85, t))) * (1 - realise),
                          lid_lo=0.0, wind=wind, flap=lerp(1.0, 0.08, sag) + 1.2 * up, steer=0.0)
        bike["time"] = t
        a = self.pelican.anchors(pel)
        cam_t = V(0.72, 0, 3.78 - 1.3 * smooth(21.3, 21.7, t))
        cam = orbit(V(0.72, 0, 3.78), -67, 3.5, curve([(18.9, 8.3), (21.25, 7.5), (21.7, 7.9)], t))
        wings = a["T"](V(-0.2, -0.5, 0.0))
        look = lerp(wings, a["eye_r"], float(smooth(19.55, 19.68, t)))
        look = lerp(look, cam, float(smooth(20.40, 20.68, t)))
        bike["look"] = look
        pel["look"] = cam
        base = self.bike.anchors(bike)["rod"]
        tip = base + V(2.30, 0.05, 0.42)
        end = tip + V(-0.03 + 0.03 * math.sin(t * 3.0) * (1 - still), 0.0, -0.40 + 0.7 * up)
        rod = (base, (base + tip) / 2 + V(0, 0, 0.55), tip, end)
        props = dict(rod=rod, fish=None, reins=self.reins(pel, bike, sag=0.22 + 0.1 * sag))
        return dict(pel=pel, bike=bike, props=props, cam=(cam, cam_t, 0.0), lens=55,
                    focus=np.linalg.norm(cam - V(0.7, -0.2, 3.9)), fstop=0.9,
                    sea=dict(scroll=self.hang_scroll(t), speed=7.5 * (1 - still), chop=1.0),
                    light=dict(sun_az=-26, sun_el=18, fill_dir=(0.3, -1.0, 0.3), fill=0.85, sun=4.4, rim=2.7,
                               rim_dir=(-0.6, 0.75, 0.3), exposure=-0.02, glint=0.9, glint_az=148, glint_el=13))

    # ------------------------------------------------------------ splash
    def splash(self, t, u):
        k = (t - 21.7) / (TL.SPLASH - 21.7)
        h = 4.1 * (1 - k * k) if t < TL.SPLASH else -2.2 * float(smooth(0, 0.25, t - TL.SPLASH))
        pel = dict(POSE)
        pel.update(pos=V(0, 0, h), pitch=-0.25, roll=0.25 * k, fold=False, amp=0.62, phase=t * 38.0, dih=0.35, lid=0.0,
                   jaw=0.5, head=V(1.12, -0.02, 0.92), head_dir=norm((0.9, -0.4, 0.2)), flutter=t)
        kb = (t - 21.7) / (TL.SPLASH + 0.17 - 21.7)
        hb = 5.3 * (1 - kb * kb) if kb < 1 else -2.5 * float(smooth(0, 0.2, kb - 1))
        R = euler(0.3 * kb, 0.5 + 2.4 * kb, 0.5 * kb)
        centre = V(-0.35, -0.25, hb)
        bike = dict(self.bike.DEFAULT, xf=Xf(centre - R @ V(0, 0, 0.55), R, BIKE_SCALE), wheel=t * 20, crank=t * 11, time=t,
                    wind=V(0.0, 0.0, 1.0), flap=1.5, lid=0.0, gaze=(0.6, -0.8, 0.0))
        tgt = V(0.0, 0.0, 1.55)
        cam = orbit(tgt, -70, 8.0, 11.2) + shake(t, 0.16 * pulse(t, TL.SPLASH + 0.03, 0.05, 0.55))
        return dict(pel=pel, bike=bike, props=dict(), cam=(cam, tgt, math.radians(1.0)), lens=46,
                    focus=np.linalg.norm(cam - V(0, 0, 1.0)), fstop=1.4,
                    sea=dict(scroll=921.0, speed=0.0, chop=0.6, foam=self.fx.sea("splash", t)),
                    light=dict(sun_az=-35, sun_el=18, fill_dir=(0.3, -1.0, 0.3), fill=0.8, sun=4.4, rim=2.5,
                               rim_dir=(-0.6, 0.7, 0.35), exposure=-0.05, glint=1.3, glint_az=125, glint_el=12))

    # ------------------------------------------------------------ and that is how it started
    @staticmethod
    def origin_scroll(t):
        return 1000.0 + 1.5 * t

    def origin(self, t, u):
        bob = self.water(0.0, 0.0, t, self.origin_scroll(t), 0.2)
        tilt = (self.water(0.55, 0.0, t, self.origin_scroll(t), 0.34) - self.water(-0.55, 0.0, t, self.origin_scroll(t), 0.34))
        R = euler(0.0, 0.35 * tilt + 0.012 * math.sin(t * 8.4), 0.035 * math.sin(t * 4.2))
        xf = Xf(V(0.0, 0.0, bob * 0.8 - 0.115), R, RIDER_SCALE)
        side_eye = float(smooth(24.55, 24.75, t))
        to_cam = float(smooth(25.25, 25.6, t))
        bike = dict(self.bike.DEFAULT, xf=xf, wheel=t * 4.4, crank=t * 4.6, time=t, ring=ring_at(t), wind=V(-1.0, 0.0, -0.35),
                    flap=0.55, steer=0.045 * math.sin(t * 4.6), lid=curve([(22.7, 0.33), (25.6, 0.33), (26.3, 0.39), (27, 0.39)], t)
                    + blink(t, (23.55,)) * 0.5, lid_lo=0.0, crane=(0.13, -0.03, 0.10))
        ba = self.bike.anchors(bike)
        saddle = ba["saddle"]
        pitch = 0.84 + 0.025 * math.sin(t * 9.2)
        PR = euler(0.0, pitch, 0.035 * math.sin(t * 4.6))
        pos = saddle + V(-0.06, 0.0, 0.050 + 0.014 * math.sin(t * 9.2)) - PR @ V(-0.45, 0.0, -0.335)
        smug = float(smooth(24.15, 24.4, t))
        wink = pulse(t, 26.25, 0.1, 0.22)
        pel = dict(POSE)
        pel.update(pos=pos, pitch=pitch, roll=0.035 * math.sin(t * 4.6), fold=True, flutter=t * 0.6, pedals=ba["pedals"],
                   head=V(1.12, -0.01, 0.76 + 0.015 * math.sin(t * 9.2 + 1)),
                   lid=0.38, lid_lo=0.30, tilt=-0.18, shut=1.0 - to_cam, shut_r=max(1.0 - max(smug, to_cam), wink))
        PT = self.pelican.xform(pel)
        eye = ba["eye"]
        tgt = V(0.38, 0.0, 1.62)
        az = curve([(22.7, -80), (24.6, -73), (27.0, -63)], t)
        el = curve([(22.7, 4.0), (27.0, 6.5)], t)
        dist = curve([(22.7, 8.0), (24.2, 9.0), (27.0, 9.7)], t)
        cam = orbit(tgt, az, el, dist) + handheld(t, 0.014)
        look_w = lerp(V(2.0, -0.35, 0.1), (cam - pos) / np.linalg.norm(cam - pos) * np.array([1.0, 0.75, 0.2]) + V(0.9, 0, 0), to_cam)
        pel["head_dir"] = norm(PR.T @ norm(look_w))
        rest = self.pelican.anchors(pel)
        base = PT(V(0.16, -0.48, 0.06))
        tip = eye + V(1.00, -0.16, 0.60)
        swing = 0.17 * math.sin(t * 3.9) + 0.06 * math.sin(t * 7.1)
        can = tip + V(math.sin(swing) * 0.46, 0.05 * math.sin(t * 2.7), -0.46)
        rod = (base, (base + tip) / 2 + V(0.05, -0.1, 0.80), tip, can + V(0, 0, 0.25))
        Rc = euler(math.pi + 0.22, -0.16 + swing * 0.6, 0.0)
        pel["look"] = lerp(lerp(V(8, -1, 2.4), eye, smug), cam, to_cam)
        bike["look"] = lerp(lerp(can, cam, 0.66), cam, to_cam)
        bike.update(peek=rest["eye_r"], peek_w=side_eye * (1 - to_cam))
        bike["shut"] = pulse(t, 25.98, 0.16, 0.30)  # one long, slow blink at the audience
        props = dict(rod=rod, can=(can, Rc, 1.75))
        return dict(pel=pel, bike=bike, props=props, cam=(cam, tgt, 0.0), lens=55,
                    focus=np.linalg.norm(cam - eye), fstop=0.9,
                    sea=dict(scroll=self.origin_scroll(t), speed=1.5, chop=0.34, foam=self.fx.sea("origin", t)),
                    light=dict(sun_az=118, sun_el=9, fill_dir=(0.45, -1.0, 0.42), fill=2.6, sun=2.8, rim=5.0,
                               rim_dir=(-0.35, 1.0, 0.28), exposure=-0.42, glint=1.0, glint_az=122, glint_el=9))

    # ------------------------------------------------------------ water thrown about
    def build_effects(self):
        fx, r = self.fx, self.fx.rng
        # skim: rooster tail behind the water-skiing wheel
        n = 3600
        birth = np.sort(r.uniform(TL.SKIM_TOUCH, TL.SKIM_LEAVE - 0.12, n))
        p0 = np.zeros((n, 3))
        for i, b in enumerate(birth):
            x, y = self.ski_contact(b)
            p0[i] = (x, y, self.water(x, y, b, self.skim_scroll(b), 0.72) + 0.02)
        p0 += r.normal(0, 0.045, (n, 3))
        side = r.normal(0, 1, n)
        v0 = np.stack([-r.uniform(3.5, 9.5, n), side * 1.15, np.abs(r.normal(2.9, 1.35, n)) * (1 - 0.18 * np.abs(side))], -1)
        fx.burst("skim", birth, p0, v0, 0.017 * np.exp(r.normal(0, 0.4, n)), r.uniform(0.45, 0.95, n), "drop", 9.5, 0.7)
        m = 210
        idx = r.choice(n, m, replace=False)
        fx.burst("skim", birth[idx], p0[idx], v0[idx] * (0.55, 0.45, 0.35), r.uniform(0.08, 0.17, m), r.uniform(0.5, 0.9, m),
                 "mist", 2.0, 1.0, 5.0, grow=2.0, alpha=0.65)
        fx.wakes["skim"] = [(TL.SKIM_TOUCH, TL.SKIM_LEAVE - 0.12, self.ski_contact, 12.0, 1.05)]
        for when, count in ((TL.SKIM_TOUCH, 650), (TL.SKIM_LEAVE - 0.15, 500)):
            x, y = self.ski_contact(when)
            fx.splash("skim", when, (x, y, 0.05), count, 0.35, 5.0, 3.2, 0.020, mist=30, mist_size=0.18, drift=5.0)
            fx.rings.setdefault("skim", []).append((when, x, y, 0.55, 12.0))

        # whale: the breach, the water pouring off, the landing
        a = self.whale_pose(TL.BREACH + 0.1)
        base = (float(a["pos"][0]) - 0.1, float(a["pos"][1]) - 0.9, 0.0)
        fx.splash("whale", TL.BREACH - 0.06, base, 1900, 1.7, 9.5, 4.2, 0.052, mist=120, mist_size=0.55, drift=2.5, spread_t=0.55)
        fx.rings["whale"] = [(TL.BREACH - 0.05, base[0], base[1], 2.1, 6.5)]
        n = 2600
        birth = TL.BREACH + 0.12 + 1.9 * r.uniform(0, 1, n) ** 1.25
        pick = r.integers(0, len(self.whale_rig.v), n)
        p0, v0 = np.zeros((n, 3)), np.zeros((n, 3))
        for i, (b, j) in enumerate(zip(birth, pick)):
            q = self.whale_rig.v[j][None, :]
            now = self.whale_rig.xform(self.whale_pose(b))(q)[0]
            nxt = self.whale_rig.xform(self.whale_pose(b + 0.02))(q)[0]
            p0[i] = now
            v0[i] = (nxt - now) / 0.02 * 0.50
        v0 += r.normal(0, 0.7, (n, 3))
        keep = p0[:, 2] > 0.1
        fx.burst("whale", birth[keep], p0[keep], v0[keep], 0.034 * np.exp(r.normal(0, 0.45, keep.sum())),
                 r.uniform(0.5, 1.2, keep.sum()), "drop", 9.0, 0.6, 1.5)
        idx = np.nonzero(keep)[0][:130]
        fx.burst("whale", birth[idx], p0[idx], v0[idx] * 0.4, r.uniform(0.14, 0.34, len(idx)), r.uniform(0.6, 1.1, len(idx)),
                 "mist", 3.0, 1.2, 2.0, grow=2.0, alpha=0.5)
        b = self.whale_pose(TL.WHALE_DOWN)
        axis = self.whale_rig.xform(b).R @ V(1, 0, 0)
        axis = V(axis[0], axis[1], 0) / max(np.hypot(axis[0], axis[1]), 1e-3) * 3.8
        c = (float(b["pos"][0]), float(b["pos"][1]), 0.05)
        fx.splash("whale", TL.WHALE_DOWN - 0.12, c, 4600, 2.1, 10.2, 6.2, 0.058, mist=170, mist_size=0.72, drift=2.5, spread_t=0.45, axis=axis)
        for k, s in ((-0.7, 1.7), (0.0, 2.6), (0.75, 1.8)):
            fx.rings["whale"].append((TL.WHALE_DOWN - 0.15, c[0] + axis[0] * k, c[1] + axis[1] * k, s, 6.5))

        # the two of them hit the sea
        fx.splash("splash", TL.SPLASH - 0.03, (0.15, 0.0, 0.0), 5200, 1.05, 12.6, 5.2, 0.027, mist=100, mist_size=0.34, spread_t=0.14)
        fx.splash("splash", TL.SPLASH + 0.14, (-0.45, -0.3, 0.0), 1800, 0.55, 9.4, 3.8, 0.027, mist=40, mist_size=0.26)
        fx.rings["splash"] = [(TL.SPLASH - 0.02, 0.15, 0.0, 1.35, 0.0), (TL.SPLASH + 0.15, -0.45, -0.3, 0.8, 0.0)]
        # leftovers from that landing, and the gentle spray of a bicycle crossing the sea
        fx.rings["origin"] = [(21.9, -0.3, 0.2, 1.9, 1.5)]
        for hub, when in ((0.60, 0.0), (-0.57, 0.0)):
            n = 420
            birth = np.sort(r.uniform(22.2, 27.0, n))
            p0 = np.stack([hub + r.normal(0, 0.07, n), r.normal(0, 0.045, n), np.zeros(n) + 0.03], -1)
            v0 = np.stack([-r.uniform(0.7, 2.0, n), r.normal(0, 0.45, n), np.abs(r.normal(0.85, 0.45, n))], -1)
            fx.burst("origin", birth, p0, v0, 0.0095 * np.exp(r.normal(0, 0.35, n)), r.uniform(0.2, 0.45, n), "drop", 8.0, 0.6)
        fx.wakes["origin"] = [(18.0, 40.0, lambda t: (-0.57, 0.0), 1.5, 0.50), (18.0, 40.0, lambda t: (0.60, 0.0), 1.5, 0.38)]

    # ------------------------------------------------------------ assembly
    def state(self, shot, t):
        start = dict((n, a) for n, a, _ in TL.SHOTS)[shot]
        fn = self.whale_shot if shot == "whale" else getattr(self, shot)
        return fn(t, t - start)

    def geometry(self, shot, t, st):
        out = {}
        out.update(self.pelican.pose(st["pel"]))
        out.update(self.bike.pose(st["bike"]))
        out.update(self.props.pose(**st["props"]))
        out.update(self.whale_rig.pose(st.get("whale")))
        out.update(self.fx.pose(shot, t))
        return out
