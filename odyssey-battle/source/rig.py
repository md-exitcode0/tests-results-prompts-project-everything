"""Jointed figures in profile: warriors, kings, suitors, with posed animation."""
import numpy as np
from core import *  # noqa: F401,F403

BONES = ["torso", "head", "uarm_f", "farm_f", "hand_f", "uarm_b", "farm_b", "hand_b",
         "thigh_f", "shin_f", "foot_f", "thigh_b", "shin_b", "foot_b", "weapon", "shield"]
B = {n: i for i, n in enumerate(BONES)}

TH, SH, UA, FA = 0.46, 0.46, 0.31, 0.29


def fu(pts):
    """(forward, up) -> torso/head bone coordinates."""
    p = np.asarray(pts, float)
    return np.stack([p[:, 1], -p[:, 0]], 1)


def limb(L, prof):
    prof = np.asarray(prof, float)
    t = np.linspace(0, 1, 9)
    wf = np.interp(t, prof[:, 0], prof[:, 1])
    wb = np.interp(t, prof[:, 0], prof[:, 2])
    front = np.stack([t * L, wf], 1)
    back = np.stack([t * L, -wb], 1)[::-1]
    a = np.linspace(PI / 2, -PI / 2, 6)[1:-1]
    cap1 = np.stack([L + wf[-1] * np.cos(a) * 0.8, (wf[-1] + wb[-1]) / 2 * np.sin(a)], 1)
    a = np.linspace(-PI / 2, -3 * PI / 2, 6)[1:-1]
    cap0 = np.stack([wf[0] * np.cos(a) * 0.8, (wf[0] + wb[0]) / 2 * np.sin(a)], 1)
    return np.vstack([front, cap1, back, cap0])


class Template:
    def __init__(self):
        self.v, self.t, self.m, self.b, self.o = [], [], [], [], []
        self.n = 0
        self.parts = 0

    def add(self, bone, pts, mat, same=False):
        pts = np.asarray(pts, float)
        tr = tess(pts)
        self._push(bone, pts, tr, mat, same)

    def _push(self, bone, pts, tr, mat, same):
        if not same:
            self.parts += 1
        self.v.append(pts)
        self.t.append(tr + self.n)
        self.m.append(np.full(len(pts), mat, np.float32))
        self.b.append(np.full(len(pts), B[bone], np.int64))
        self.o.append(np.full(len(pts), self.parts, np.int64))
        self.n += len(pts)

    def line(self, bone, pts, w, mat=INCISE, smooth=True):
        p = spline(pts, 5) if smooth and len(pts) > 2 else np.asarray(pts, float)
        v, t = ribbon(p, w)
        self._push(bone, v, t, mat, False)

    def disc(self, bone, c, rx, ry, mat, n=16, ang=0.0):
        self._push(bone, ellipse_pts(c, rx, ry, ang, n), fan(n), mat, False)

    def done(self):
        self.verts = np.vstack(self.v)
        self.tris = np.vstack(self.t).astype(np.int32)
        self.mat = np.concatenate(self.m)
        self.bone = np.concatenate(self.b)
        self.part = np.concatenate(self.o)
        return self


# ---------------------------------------------------------------- body pieces
def _arm(T, s, skin, sleeve=None, band=True):
    T.add("uarm_" + s, limb(UA, [(0, .062, .060), (.4, .060, .048), (1, .038, .037)]), skin)
    if sleeve is not None:
        T.add("uarm_" + s, limb(UA * 0.5, [(0, .070, .068), (1, .058, .056)]), sleeve)
    T.line("uarm_" + s, [(.07, .012), (.16, .030), (.25, .006)], .007)
    T.add("farm_" + s, limb(FA, [(0, .040, .040), (.25, .050, .046), (1, .025, .025)]), skin)
    if band:
        T.add("farm_" + s, [(.19, .040), (.245, .034), (.245, -.034), (.19, -.040)], BRONZE)
    T.line("farm_" + s, [(.03, .008), (.10, .016), (.18, .004)], .006)
    T.disc("hand_" + s, (.045, 0), .050, .034, skin, 12)
    T.line("hand_" + s, [(.045, .014), (.085, .010)], .006)


def _leg(T, s, skin, greave=True, trousers=None):
    leg = trousers if trousers is not None else skin
    T.add("thigh_" + s, limb(TH, [(0, .085, .090), (.35, .094, .072), (.75, .064, .056), (1, .050, .046)]), leg)
    T.line("thigh_" + s, [(.08, .035), (.22, .058), (.36, .030), (.42, -.008)], .008)
    T.add("shin_" + s, limb(SH, [(0, .050, .048), (.28, .048, .078), (.7, .030, .036), (1, .027, .029)]), leg)
    if trousers is not None:
        for u in (0.08, 0.2, 0.32):
            T.line("thigh_" + s, [(u, .08), (u + .04, 0), (u, -.065)], .009, GOLD)
            T.line("shin_" + s, [(u, .045), (u + .04, 0), (u, -.055)], .008, GOLD)
    elif greave:
        T.add("shin_" + s, [(-.02, .060), (.10, .064), (.30, .052), (.43, .034), (.43, -.006), (.28, -.004), (.08, -.012), (-.01, .006)], BRONZE)
        T.line("shin_" + s, [(.02, .045), (.12, .026), (.25, .038), (.40, .018)], .006)
        T.disc("shin_" + s, (.015, .035), .022, .018, INCISE, 8)
        T.disc("shin_" + s, (.015, .035), .012, .010, BRONZE, 8)
    else:
        T.line("shin_" + s, [(.06, -.045), (.17, -.050), (.27, -.016)], .007)
    T.add("foot_" + s, [(-.052, .022), (.035, .025), (.075, -.012), (.150, -.040), (.152, -.068), (-.058, -.070)], skin)
    T.line("foot_" + s, [(-.05, -.058), (.14, -.056)], .008, WOOD2, False)
    T.line("foot_" + s, [(.03, .02), (.07, -.056)], .007, WOOD2, False)


def _head(T, skin, hair=HAIR, beard=False, longhair=False):
    T.add("torso", fu([(-.048, .50), (.052, .50), (.046, .645), (-.040, .645)]), skin)
    if longhair:
        T.add("head", fu([(-.03, .235), (-.11, .19), (-.135, .08), (-.17, -.09), (-.12, -.12), (-.075, -.03), (-.055, .07), (-.01, .16)]), hair)
        for k in range(4):
            T.line("head", fu([(-.07 - k * .018, .17 - k * .01), (-.10 - k * .016, .07), (-.10 - k * .02, -.07)]), .006)
    T.add("head", fu([(-.045, -.005), (.045, -.005), (.082, .028), (.086, .062), (.117, .074), (.094, .112), (.100, .150),
                      (.080, .205), (.030, .237), (-.050, .222), (-.096, .172), (-.096, .100), (-.062, .035)]), skin)
    T.disc("head", fu([(.055, .136)])[0], .011, .024, WHITE, 10)
    T.disc("head", fu([(.062, .136)])[0], .008, .008, BLACK, 8)
    T.line("head", fu([(.025, .163), (.060, .172), (.095, .158)]), .008, HAIR)
    T.line("head", fu([(.060, .047), (.088, .048)]), .006, INCISE, False)
    if beard:
        T.add("head", fu([(.010, .055), (.060, .042), (.095, .052), (.108, .020), (.092, -.045), (.050, -.095), (.005, -.060), (-.012, .015)]), hair)
        for k in range(4):
            T.line("head", fu([(.015 + k * .022, .03), (.03 + k * .018, -.02), (.02 + k * .017, -.065)]), .005)


def _corinthian(T, crest=RED, big=1.0):
    T.add("head", fu([(-.140, .005), (-.108, .072), (-.113, .160), (-.077, .228), (-.010, .264), (.062, .250), (.113, .195),
                      (.132, .150), (.134, .070), (.109, .072), (.104, .113), (.056, .116), (.049, .150), (.026, .148),
                      (.030, .098), (.078, .068), (.090, -.004), (.056, -.018), (.000, .032), (-.042, .044), (-.075, .015)]), BRONZE)
    T.line("head", fu([(.118, .165), (.050, .178), (-.020, .160), (-.055, .095), (-.115, .045)]), .007)
    T.line("head", fu([(.020, .150), (.018, .085), (.062, .052), (.074, .004)]), .006)
    c = np.array([(.125, .262), (.112, .355), (.025, .410), (-.095, .395), (-.185, .325), (-.232, .215), (-.240, .060),
                  (-.188, .120), (-.168, .225), (-.105, .292), (-.010, .312), (.072, .285)])
    c = (c - (0, .25)) * big + (0, .25)
    T.add("head", fu([(.045, .245), (.060, .290), (-.055, .295), (-.040, .245)]), BRONZE)
    T.add("head", fu(c), crest)
    for k in range(11):
        u = k / 10
        a = np.array([.085 - .25 * u, .30 + .03 * np.sin(PI * u)])
        b = np.array([.10 - .34 * u, .375 + .03 * np.sin(PI * u)]) if u < .75 else np.array([-.215, .26 - (u - .75) * .8])
        T.line("head", fu(((np.array([a, b]) - (0, .25)) * big + (0, .25))), .005, INCISE, False)


def _phrygian(T):
    T.add("head", fu([(-.125, .045), (-.115, .170), (-.080, .250), (-.010, .305), (.070, .325), (.140, .285), (.150, .225),
                      (.110, .255), (.105, .190), (.112, .163), (.030, .172), (-.002, .112), (-.028, .040), (-.070, -.05), (-.110, -.04)]), CLOTH)
    T.line("head", fu([(.105, .185), (.02, .19), (-.02, .13), (-.05, .05)]), .008, GOLD)
    for k in range(5):
        T.disc("head", fu([(-.08 + .035 * k, .215 + .015 * np.sin(k))])[0], .008, .008, GOLD, 8)


def _torso(T, kind):
    body = fu([(-.095, 0), (.095, 0), (.100, .120), (.128, .280), (.165, .405), (.132, .495), (.052, .548), (-.062, .552),
               (-.132, .502), (-.142, .385), (-.102, .220), (-.086, .100)])
    if kind == "hoplite":
        T.add("torso", body, BRONZE)
        T.line("torso", fu([(.150, .400), (.100, .345), (.030, .345), (-.020, .390)]), .008)
        T.line("torso", fu([(.100, .150), (.040, .185), (-.010, .165), (-.070, .175)]), .007)
        T.line("torso", fu([(.060, .335), (.050, .230), (.045, .120)]), .006)
        T.line("torso", fu([(-.125, .485), (-.030, .450), (.045, .505)]), .010)
        for k in range(7):
            x = -.105 + k * .034
            T.add("torso", fu([(x, .02), (x + .032, .02), (x + .032 + (k - 3) * .010, -.175), (x + (k - 3) * .010, -.175)]), TUNIC if k % 2 else BRONZE)
            T.disc("torso", fu([(x + .016 + (k - 3) * .009, -.15)])[0], .008, .008, RED, 8)
    elif kind in ("trojan", "tunic"):
        main = CLOTH if kind == "trojan" else TUNIC
        T.add("torso", body, main)
        T.add("torso", fu([(-.095, .03), (.095, .03), (.135, -.215), (-.135, -.215)]), main)
        for u in (.40, .30, -.15):
            pts = [(-.11 + .025 * k, u + (.022 if k % 2 else -.012)) for k in range(10)]
            T.line("torso", fu(pts), .009, GOLD, False)
        for k in range(8):
            T.disc("torso", fu([(-.095 + k * .028, -.19)])[0], .008, .008, RED, 8)
        T.line("torso", fu([(.0, .53), (.04, .30), (.02, .06)]), .007)
    else:  # rags
        T.add("torso", fu([(-.12, -.20), (-.07, -.15), (-.02, -.24), (.04, -.16), (.11, -.23), (.105, .12), (.16, .40),
                           (.05, .56), (-.09, .56), (-.17, .42), (-.12, .12)]), WOOD2)
        for k in range(6):
            T.line("torso", fu([(-.1 + k * .04, .45 - .05 * (k % 3)), (-.07 + k * .035, .12), (-.1 + k * .042, -.12)]), .006)
    T.add("torso", fu([(-.098, .015), (.100, .015), (.102, .060), (-.094, .060)]), RED if kind != "rags" else ROPE)
    T.line("torso", fu([(-.095, .037), (.1, .037)]), .006, GOLD, False)


def _emblem(T, e, r):
    if e == 0:  # sunburst
        pts = [(np.cos(a) * r * (.78 if k % 2 == 0 else .3), np.sin(a) * r * (.78 if k % 2 == 0 else .3))
               for k, a in enumerate(np.linspace(0, 2 * PI, 24, endpoint=False))]
        T.add("shield", pts, EMBLEM)
        T.disc("shield", (0, 0), r * .2, r * .2, SHIELD, 14)
    elif e == 1:  # triskelion
        for k in range(3):
            a = k * 2 * PI / 3
            p = np.array([(0, 0), (.42, .05), (.62, .34), (.38, .55)]) * r @ rot(a).T
            T.line("shield", p, r * .17, EMBLEM)
            T.disc("shield", p[-1], r * .09, r * .09, EMBLEM, 8)
        T.disc("shield", (0, 0), r * .18, r * .18, EMBLEM, 12)
    elif e == 2:  # serpent
        a = np.linspace(0, 3.6 * PI, 46)
        rr = r * (.10 + .62 * a / a[-1])
        p = np.stack([rr * np.cos(a), rr * np.sin(a)], 1)
        T.line("shield", p, r * .13, EMBLEM, False)
        T.add("shield", np.array([(0, .10), (.22, .02), (0, -.10), (.06, 0)]) * r + p[-1], EMBLEM)
    elif e == 3:  # gorgon
        T.disc("shield", (0, 0), r * .58, r * .55, EMBLEM, 20)
        for k in range(12):
            a = k * PI / 6
            p = np.array([(np.cos(a) * .52, np.sin(a) * .52), (np.cos(a + .18) * .72, np.sin(a + .18) * .72), (np.cos(a - .02) * .86, np.sin(a - .02) * .86)]) * r
            T.line("shield", p, r * .08, EMBLEM)
        for sx in (-.22, .22):
            T.disc("shield", (sx * r, .13 * r), r * .13, r * .10, WHITE, 12)
            T.disc("shield", (sx * r, .13 * r), r * .05, r * .05, BLACK, 8)
        T.add("shield", np.array([(-.3, -.14), (.3, -.14), (.18, -.32), (0, -.36), (-.18, -.32)]) * r, BLACK)
        T.add("shield", np.array([(-.07, -.2), (.07, -.2), (.04, -.50), (-.04, -.50)]) * r, RED)
        for sx in (-.2, -.07, .07, .2):
            T.add("shield", np.array([(sx - .04, -.14), (sx + .04, -.14), (sx, -.23)]) * r, WHITE)
    elif e == 4:  # octopus
        T.disc("shield", (0, .18 * r), r * .30, r * .36, EMBLEM, 18)
        for k in range(8):
            sx = (k - 3.5) / 3.5
            p = np.array([(sx * .2, -.08), (sx * .55, -.2), (sx * .72, -.48 + .2 * abs(sx)), (sx * .55, -.66 + .34 * abs(sx))]) * r
            T.line("shield", p, r * .085, EMBLEM)
        for sx in (-.13, .13):
            T.disc("shield", (sx * r, .13 * r), r * .07, r * .07, SHIELD, 8)
    else:  # bull's head
        T.add("shield", np.array([(-.32, .22), (.32, .22), (.17, -.38), (0, -.52), (-.17, -.38)]) * r, EMBLEM)
        for s in (-1, 1):
            T.line("shield", np.array([(s * .25, .22), (s * .66, .28), (s * .62, .66), (s * .46, .76)]) * r, r * .12, EMBLEM)
            T.disc("shield", (s * .14 * r, .02 * r), r * .06, r * .06, SHIELD, 8)


def _shield(T, kind, e):
    if kind == "hoplon":
        r = .40
        T.disc("shield", (0, 0), r, r, BRONZE, 40)
        T.disc("shield", (0, 0), r * .86, r * .86, INCISE, 40)
        T.disc("shield", (0, 0), r * .835, r * .835, SHIELD, 40)
        for k in range(22):
            a = k * 2 * PI / 22
            T.disc("shield", (np.cos(a) * r * .93, np.sin(a) * r * .93), .010, .010, INCISE, 6)
        _emblem(T, e, r * .80)
    elif kind == "pelta":
        r = .33
        a = np.linspace(PI * .72, PI * 2.28, 26)
        outer = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        a = np.linspace(PI * 2.18, PI * .82, 12)
        inner = np.stack([r * .56 * np.cos(a), r * .56 * np.sin(a) + r * .55], 1)
        pts = np.vstack([outer, [(r * .45, r * .70)], inner[2:-2], [(-r * .45, r * .70)]])
        T.add("shield", pts, GOLD)
        T.add("shield", pts * .84 + (0, -.012), RED if e % 2 else TUNIC)
        T.disc("shield", (0, -.11), .062, .062, GOLD, 14)
        T.disc("shield", (0, -.11), .030, .030, BLACK, 10)


def _weapon(T, kind):
    if kind == "spear":
        T.add("weapon", [(-.80, .014), (1.14, .012), (1.14, -.012), (-.80, -.014)], WOOD)
        T.add("weapon", [(1.12, .016), (1.20, .052), (1.46, 0), (1.20, -.052), (1.12, -.016)], BLADE)
        T.line("weapon", [(1.15, 0), (1.40, 0)], .006, INCISE, False)
        T.add("weapon", [(-.80, .020), (-.93, 0), (-.80, -.020)], BRONZE)
        for x in (1.07, 1.03, -.74):
            T.add("weapon", [(x, .019), (x + .022, .019), (x + .022, -.019), (x, -.019)], BRONZE)
    elif kind == "sword":
        T.add("weapon", [(-.11, .018), (.03, .016), (.03, -.016), (-.11, -.018)], WOOD2)
        T.disc("weapon", (-.12, 0), .027, .027, GOLD, 10)
        T.add("weapon", [(.025, .072), (.060, .050), (.060, -.050), (.025, -.072)], GOLD)
        T.add("weapon", [(.060, .026), (.25, .030), (.43, .052), (.66, 0), (.43, -.052), (.25, -.030), (.060, -.026)], BLADE)
        T.line("weapon", [(.08, 0), (.60, 0)], .006, INCISE, False)
    elif kind == "cup":
        T.add("weapon", [(.04, .10), (.13, .075), (.145, 0), (.13, -.075), (.04, -.10), (.075, 0)], GOLD)
        T.add("weapon", [(-.04, .045), (-.025, .045), (-.02, .008), (.075, .008), (.075, -.008), (-.02, -.008), (-.025, -.045), (-.04, -.045)], GOLD)


_cache = {}


def template(kind="greek", weapon="spear", shield="hoplon", emblem=0, crest=RED):
    key = (kind, weapon, shield, emblem, crest)
    if key in _cache:
        return _cache[key]
    T = Template()
    skin = SKINF if kind == "woman" else SKIN
    trousers = CLOTH if kind == "trojan" else None
    greek = kind in ("greek", "odysseus", "hero")
    sleeve = TUNIC if kind in ("greek",) else (CLOTH if kind == "trojan" else (WOOD2 if kind == "beggar" else None))
    _arm(T, "b", skin, sleeve, kind != "beggar")
    _leg(T, "b", skin, greek, trousers)
    _torso(T, "hoplite" if greek else ("trojan" if kind == "trojan" else ("rags" if kind == "beggar" else "tunic")))
    _leg(T, "f", skin, greek, trousers)
    _head(T, skin, WOOD2 if kind == "woman" else HAIR, beard=kind in ("odysseus", "hero", "suitor", "beggar"),
          longhair=kind in ("woman", "suitor", "odysseus", "hero", "greek"))
    if kind == "greek":
        _corinthian(T, crest)
    elif kind == "odysseus":
        _corinthian(T, RED, 1.22)
    elif kind == "trojan":
        _phrygian(T)
    elif kind in ("hero", "suitor", "woman"):
        T.line("head", fu([(.092, .185), (0, .215), (-.095, .165)]), .022, GOLD)
    elif kind == "beggar":
        T.add("head", fu([(-.15, -.10), (-.15, .13), (-.09, .25), (.02, .285), (.11, .23), (.14, .17), (.075, .19), (.0, .18), (-.03, .08), (-.03, -.06)]), WOOD2)
    _weapon(T, weapon)
    if shield:
        _shield(T, shield, emblem)
    _arm(T, "f", skin, sleeve if kind != "beggar" else WOOD2, kind != "beggar")
    _cache[key] = T.done()
    return T


# ---------------------------------------------------------------- poses
#        0     1     2    3    4    5    6    7    8    9    10   11   12   13    14   15   16
KEYS = ["lean", "head", "afs", "afe", "abs", "abe", "lfh", "lfk", "lbh", "lbk", "wpn", "shx", "shy", "lift", "rot", "ff", "fb"]
K = {k: i for i, k in enumerate(KEYS)}
BASE = dict(lean=.04, head=0, afs=.25, afe=.55, abs=.45, abe=1.1, lfh=.17, lfk=.06, lbh=-.17, lbk=.08, wpn=PI / 2, shx=.02, shy=0, lift=0, rot=0, ff=0, fb=0)


def P(**kw):
    d = dict(BASE)
    d.update(kw)
    return np.array([d[k] for k in KEYS], float)


STAND = P()
GUARD = P(lean=.14, head=.04, afs=3.85, afe=-1.95, abs=.85, abe=.95, lfh=.62, lfk=.62, lbh=-.50, lbk=.18, wpn=-.10, shx=.05)
THRUST = P(lean=.42, head=.20, afs=1.85, afe=-.22, abs=.45, abe=.9, lfh=1.02, lfk=1.05, lbh=-.80, lbk=.10, wpn=-.16, shx=-.04, fb=-.4)
SWUP = P(lean=-.14, head=-.1, afs=3.55, afe=.75, abs=1.0, abe=.9, lfh=.45, lfk=.3, lbh=-.40, lbk=.25, wpn=2.55)
SWDN = P(lean=.44, head=.18, afs=1.05, afe=.15, abs=.3, abe=.7, lfh=.95, lfk=.95, lbh=-.75, lbk=.12, wpn=-.55, shx=-.08)
BLOCK = P(lean=-.12, head=.2, afs=.6, afe=1.5, abs=1.55, abe=.95, lfh=.55, lfk=.7, lbh=-.35, lbk=.5, wpn=.9, shx=.08, shy=.04)
CHEER = P(lean=-.08, head=-.2, afs=2.95, afe=.15, abs=1.1, abe=1.0, lfh=.28, lfk=.1, lbh=-.28, lbk=.12, wpn=1.45)
WIND = P(lean=-.28, head=.05, afs=4.45, afe=-1.25, abs=1.5, abe=.35, lfh=.75, lfk=.4, lbh=-.45, lbk=.5, wpn=.28)
HURL = P(lean=.45, head=.15, afs=1.55, afe=-.05, abs=-.4, abe=.9, lfh=.9, lfk=.85, lbh=-.75, lbk=.35, wpn=-.15)
HIT = P(lean=-.45, head=-.35, afs=2.7, afe=.6, abs=2.0, abe=.7, lfh=.55, lfk=.65, lbh=-.15, lbk=.75, wpn=2.2, shx=-.1, shy=.12)
DEAD = P(lean=-.12, head=-.45, afs=2.9, afe=.35, abs=2.45, abe=.35, lfh=.55, lfk=.95, lbh=.05, lbk=.35, wpn=2.9, rot=1.50, shy=.2)
KNEEL = P(lean=.30, head=.35, afs=.9, afe=.5, abs=.8, abe=1.0, lfh=1.35, lfk=1.55, lbh=-.25, lbk=1.75, wpn=1.3)
SIT = P(lean=-.14, head=0, afs=.8, afe=1.25, abs=.45, abe=.9, lfh=1.45, lfk=1.45, lbh=1.30, lbk=1.40, wpn=PI / 2)
SIT_DRINK = P(lean=-.30, head=-.35, afs=1.35, afe=1.55, abs=.45, abe=.9, lfh=1.45, lfk=1.45, lbh=1.30, lbk=1.40, wpn=1.9)


def blend(a, b, u):
    return a + (b - a) * u


def seq(t, ks):
    """Pose keyframes with ease-in-out between them."""
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, pa), (b, pb) in zip(ks, ks[1:]):
        if t <= b:
            return blend(pa, pb, ease(a, b, t))
    return ks[-1][1]


def run(ph, base=None, amp=1.0):
    p = (GUARD if base is None else base).copy()
    s, c = np.sin(ph), np.cos(ph)
    p[K["lean"]] = .27 * amp
    p[K["lfh"]] = .18 + .78 * s * amp
    p[K["lbh"]] = .18 - .78 * s * amp
    p[K["lfk"]] = .22 + 1.15 * max(c, 0) * amp + .12
    p[K["lbk"]] = .22 + 1.15 * max(-c, 0) * amp + .12
    p[K["lift"]] = .07 * abs(c) * amp
    p[K["afs"]] += .12 * s
    p[K["abs"]] -= .10 * s
    return p


def march(ph):
    p = run(ph, STAND, 0.6)
    p[K["afs"]], p[K["afe"]], p[K["wpn"]] = .3, 1.2, 1.35
    p[K["abs"]], p[K["abe"]] = .75, .85
    p[K["lean"]] = .08
    return p


def climb(ph):
    s = np.sin(ph)
    return P(lean=.02, head=-.2, afs=2.95 + .25 * s, afe=-.1 - .5 * max(s, 0), abs=2.95 - .25 * s, abe=-.1 - .5 * max(-s, 0),
             lfh=.55 + .35 * s, lfk=1.25 + .4 * s, lbh=.30 - .35 * s, lbk=.95 - .4 * s, wpn=1.7, shx=-.2)


def ik(dx, dy, l1=UA, l2=FA + .05, bend=1):
    """Arm angles (from straight down, positive forward) reaching a target."""
    d = np.clip(np.hypot(dx, dy), abs(l1 - l2) + .01, l1 + l2 - .001)
    base = np.arctan2(dx, -dy)
    a = np.arccos(np.clip((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    e = PI - np.arccos(np.clip((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1))
    return base - a * bend, e * bend


# ---------------------------------------------------------------- posing and drawing
def _R(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]])


def _dir(a):
    return np.array([np.sin(a), -np.cos(a)])


def skeleton(pose, x, ground, face=1, scale=1.0):
    p = dict(zip(KEYS, pose))
    out = np.zeros((len(BONES), 6))
    low = max(TH * np.cos(p["lfh"]) + SH * np.cos(p["lfh"] - p["lfk"]),
              TH * np.cos(p["lbh"]) + SH * np.cos(p["lbh"] - p["lbk"]), 0.12)
    hip = np.array([0.0, low + .07 + p["lift"]])
    ta = PI / 2 - p["lean"]
    RT = _R(ta)
    joints = {}

    def put(name, origin, ang):
        joints[name] = (origin, ang)

    put("torso", hip, ta)
    put("head", hip + RT @ np.array([.635, .004]), ta - p["head"])
    for s, sk, ek, off in (("f", "afs", "afe", (.455, .035)), ("b", "abs", "abe", (.475, -.055))):
        sh = hip + RT @ np.array(off)
        el = sh + _dir(p[sk]) * UA
        ha = el + _dir(p[sk] + p[ek]) * FA
        put("uarm_" + s, sh, p[sk] - PI / 2)
        put("farm_" + s, el, p[sk] + p[ek] - PI / 2)
        put("hand_" + s, ha, p[sk] + p[ek] - PI / 2)
    for s, hk, kk, fk, dx in (("f", "lfh", "lfk", "ff", .02), ("b", "lbh", "lbk", "fb", -.025)):
        hj = hip + np.array([dx, 0])
        kn = hj + _dir(p[hk]) * TH
        an = kn + _dir(p[hk] - p[kk]) * SH
        put("thigh_" + s, hj, p[hk] - PI / 2)
        put("shin_" + s, kn, p[hk] - p[kk] - PI / 2)
        put("foot_" + s, an, p[fk] + max(0.0, -(p[hk] - p[kk]) - .5) * .5)
    put("weapon", joints["hand_f"][0] + _dir(p["afs"] + p["afe"]) * .05, p["wpn"])
    put("shield", joints["hand_b"][0] + np.array([p["shx"], p["shy"]]), -p["lean"] * .3)

    Rg = _R(p["rot"])
    pivot = np.array([-.1 * np.sin(p["rot"]), 0.0])
    lie = .16 * min(abs(p["rot"]) / 1.5, 1.0)
    M = np.diag([face * scale, scale])
    names = BONES
    for i, n in enumerate(names):
        o, a = joints[n]
        o = Rg @ (o - pivot) + pivot + (0, lie)
        A = M @ _R(a + p["rot"])
        t = M @ o + (x, ground)
        out[i] = (A[0, 0], A[0, 1], A[1, 0], A[1, 1], t[0], t[1])
    return out


def xf(sk, bone, pt):
    m = sk[B[bone]]
    return np.array([m[0] * pt[0] + m[1] * pt[1] + m[4], m[2] * pt[0] + m[3] * pt[1] + m[5]])


def draw(geo, tpl, sk, z=0.0, tint=None, order=0):
    m = sk[tpl.bone]
    v = np.empty_like(tpl.verts)
    v[:, 0] = m[:, 0] * tpl.verts[:, 0] + m[:, 1] * tpl.verts[:, 1] + m[:, 4]
    v[:, 1] = m[:, 2] * tpl.verts[:, 0] + m[:, 3] * tpl.verts[:, 1] + m[:, 5]
    base = geo.next_oid(tpl.parts + 1)
    d = np.zeros((len(v), 4), np.float32)
    d[:, 0] = tpl.mat if tint is None else np.where(tpl.mat == INCISE, tpl.mat, tint)
    d[:, 1] = 1.0
    d[:, 2] = ((base + tpl.part) % 251) / 251.0 + .002
    geo.raw(v, tpl.tris, d, z, order)


def cloak(geo, sk, t, flow, z=0.0, mat=RED, length=1.0, seed=0.0, order=0):
    sh = xf(sk, "torso", (.52, .10))
    fr = xf(sk, "torso", (.54, -.03))
    face = np.sign(xf(sk, "torso", (.3, -.2))[0] - xf(sk, "torso", (.3, 0))[0]) or 1.0
    s = np.hypot(sk[0, 0], sk[0, 2])
    w1 = np.sin(t * 7.0 + seed) * .07 * (0.3 + flow)
    w2 = np.sin(t * 7.0 + seed - 1.7) * .11 * (0.3 + flow)
    L = length * s

    def q(back, down):
        return sh + np.array([-face * back * L, -down * L])
    outer = [sh, q(.16 + flow * .25, .20 - flow * .08), q(.24 + flow * .55 + w1 * .5, .52 - flow * .22 + w1),
             q(.30 + flow * .90 + w2 * .5, .90 - flow * .50 + w2)]
    hem = [q(.18 + flow * .78 + w2 * .3, .96 - flow * .40 + w1), q(.08 + flow * .60, .86 - flow * .30 + w2 * .6)]
    inner = [q(-.01 + flow * .30 + w1 * .3, .55 - flow * .12), fr]
    pts = np.vstack([spline(outer, 6), spline(hem, 3), spline(inner, 5)])
    geo.add(pts, mat, z, order=order)
    for k in (0.35, 0.65):
        a = sh * (1 - k) + fr * k
        b = outer[3] * (1 - k) + hem[1] * k
        mid = (a + b) / 2 + np.array([-face * .06, .02 * np.sin(t * 7 + k * 5)])
        geo.stroke(spline([a, mid, b], 6), .012 * s, INCISE, z, order=order)
    geo.stroke(spline(outer, 6), .016 * s, GOLD, z, order=order)


def robe(geo, sk, z=0.0, mat=TUNIC, order=0):
    hf = xf(sk, "torso", (.02, -.11))
    hb = xf(sk, "torso", (.02, .11))
    kf, kb = xf(sk, "shin_f", (0, .07)), xf(sk, "shin_b", (0, -.07))
    af, ab = xf(sk, "shin_f", (.43, .08)), xf(sk, "shin_b", (.43, -.09))
    face = np.sign(xf(sk, "torso", (0, -.2))[0] - xf(sk, "torso", (0, 0))[0]) or 1.0
    if face * (kf[0] - kb[0]) < 0:
        kf, kb, af, ab = kb, kf, ab, af
    mid = (af + ab) / 2 + (0, -.01)
    pts = [hb, kb, ab, mid, af, kf, hf]
    geo.add(pts, mat, z, order=order)
    for k in (.2, .5, .8):
        a = hb * (1 - k) + hf * k
        b = ab * (1 - k) + af * k
        geo.stroke(spline([a, (a + b) / 2 + (.02 * face, 0), b], 5), .011, INCISE, z, order=order)
    geo.stroke([ab, mid, af], .045, GOLD, z, order=order)
    geo.stroke([ab, mid, af], .012, RED, z, order=order)
