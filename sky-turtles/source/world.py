"""The whole sky world: instancing every asset and posing it as a pure function of time (all motion loops over DUR)."""
import math
import os

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import scene
import vox

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.environ.get("SKY_ASSETS") or os.path.join(HERE, "out", "assets")
DUR = 45.0
TAU = 2 * math.pi


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def curve(keys, x):
    ks = sorted(keys)
    if x <= ks[0][0]:
        return ks[0][1]
    for (a, va), (b, vb) in zip(ks[:-1], ks[1:]):
        if x <= b:
            u = smooth(0, 1, (x - a) / (b - a))
            return va + (vb - va) * u
    return ks[-1][1]


def xf(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    s = (scale, scale, scale) if np.isscalar(scale) else tuple(scale)
    return Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal(Vector((*s, 1.0)))


# ------------------------------------------------------------------ time of day
HOURS = [(0.0, 5.5), (5.0, 7.6), (11.0, 11.5), (17.0, 15.6), (22.0, 17.3), (25.0, 18.0), (29.0, 18.9), (33.0, 20.5), (38.0, 24.4), (41.0, 28.8), (42.6, 29.9), (45.0, 30.45)]


def hour(t):
    ks = HOURS
    for (a, ha), (b, hb) in zip(ks[:-1], ks[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            u = u * u * (3 - 2 * u) * 0.35 + u * 0.65  # gentle ease within each stretch
            return ha + (hb - ha) * u
    return ks[-1][1]


def sky_state(t):
    h = hour(t)
    el = 62.0 * math.sin(math.pi * (h - 6.0) / 12.0)
    az = 30.0 - 15.0 * (h - 6.0)
    night = 1.0 - smooth(-14.0, 4.0, el)
    return dict(h=h, el=el, az=az, night=night)


def exposure(t):
    """global exposure by the sun's height: the noon sky is bright, so hold it back a touch"""
    el = sky_state(t)["el"]
    return -0.30 * min(max(el / 40.0, 0.0), 1.0) + 0.1 * min(max(-el / 15.0, 0.0), 1.0)


# ------------------------------------------------------------------ turtles
TURTLES = [
    dict(name="mother", asset="mother", pos=(0, 0, 0), yaw=0.0, S=1.3, A=190, B=165, amp=0.30, drift=(3, 2, 2), phase=0.0, T=22.5, calm=True),
    dict(name="light", asset="light", pos=(430, -315, -50), yaw=0.55, S=0.66, A=96, B=84, amp=0.34, drift=(10, 10, 8), phase=2.1, T=15.0),
    dict(name="b1", asset="b1", pos=(290, -570, -35), yaw=0.9, S=0.33, A=46, B=40, amp=0.45, drift=(8, 6, 6), phase=0.3, T=9.0),
    dict(name="crystal", asset="crystal", pos=(-110, -580, -110), yaw=-1.25, S=0.62, A=90, B=78, amp=0.36, drift=(10, 8, 8), phase=0.6, T=22.5),
    dict(name="b2", asset="b2", pos=(-330, -470, -80), yaw=-2.2, S=0.31, A=44, B=38, amp=0.45, drift=(8, 6, 6), phase=1.9, T=9.0),
    dict(name="garden", asset="garden", pos=(-570, -120, 35), yaw=3.3, S=0.7, A=104, B=90, amp=0.34, drift=(10, 10, 8), phase=1.3, T=15.0),
    dict(name="b3", asset="b3", pos=(-455, 190, -20), yaw=2.8, S=0.34, A=48, B=42, amp=0.45, drift=(8, 8, 6), phase=2.8, T=9.0),
]


def turtle_matrix(sp, t):
    w = TAU / DUR
    d = sp["drift"]
    ph = sp["phase"]
    pos = Vector(sp["pos"]) + Vector((d[0] * math.sin(w * t + ph), d[1] * math.sin(2 * w * t + ph * 1.7), d[2] * math.sin(3 * w * t + ph * 0.6)))
    k = 0.15 if sp.get("calm") else 1.0
    yaw = sp["yaw"] + 0.06 * k * math.sin(w * t * 2 + ph)
    pitch = 0.025 * k * math.sin(w * t * 3 + ph)
    roll = 0.035 * k * math.sin(w * t * 2 + ph * 2.0)
    return xf(pos, (roll, pitch, yaw))


# ------------------------------------------------------------------ flying things (pure functions of time)
FLOCKS = [(-120, 40, 150, 520, 0.0, 7, 1), (60, -80, 290, 700, 2.2, 5, -1), (0, 0, 12, 438, -2.62, 9, 1)]
SHIPS = [((250, 60, 70), 330, 0.0, 1.0), ((-420, -150, 150), 260, 2.2, -1.0)]


def bird_state(k, i, t):
    cx, cy, cz, R, ph, n, dirn = FLOCKS[k]
    w = TAU / DUR
    th = dirn * w * t + ph
    row = (i + 1) // 2
    side = 0 if i == 0 else (1 if i % 2 else -1)
    fwd, lat = -row * 26.0, side * row * 22.0
    rr = R + lat
    a = th + fwd / R * dirn
    pos = Vector((cx + rr * math.cos(a), cy + rr * math.sin(a), cz + 7 * math.sin(w * t * 6 + i)))
    return pos, a + dirn * math.pi / 2


def ship_state(k, t):
    c, R, ph, dirn = SHIPS[k]
    w = TAU / DUR
    a = dirn * w * t + ph
    return Vector((c[0] + R * math.cos(a), c[1] + R * math.sin(a), c[2] + 10 * math.sin(w * t * 4 + ph))), a + dirn * math.pi / 2


def dragon_path(u):
    a = TAU * u
    return Vector((900 * math.cos(a) + 220 * math.cos(3 * a + 1), 620 * math.sin(a) + 260 * math.sin(2 * a), 120 + 210 * math.sin(a * 2 + 0.7) + 90 * math.sin(a)))


N_DRAGON, DRAGON_GAP, DRAGON_OFF = 40, 0.0062, 0.965


class World:
    def __init__(self, st):
        self.st = st
        self.sc = st.sc
        self.meshes = {}
        self.dyn = []  # (object, function(t) -> matrix)
        self.static_count = 0
        self.lanterns = []

    def mesh(self, name, mat=None):
        key = (name, mat)
        if key not in self.meshes:
            me = scene.mesh_from_asset(name, vox.load(os.path.join(ASSETS, name + ".npz")), split=mat is None)
            if mat is None:
                me.materials.append(self.st.vox_plain)
                me.materials.append(self.st.vox)
            else:
                me.materials.append({"water": self.st.water, "falls": self.st.falls}[mat])
            self.meshes[key] = me
        return self.meshes[key]

    def obj(self, name, mat=None, m=None):
        ob = bpy.data.objects.new(name, self.mesh(name, mat))
        self.sc.collection.objects.link(ob)
        if m is not None:
            ob.matrix_world = m
        return ob

    # ------------------------------------------------------------ turtles
    def add_turtle(self, sp):
        n = sp["asset"]
        S, A, B = sp["S"], sp["A"], sp["B"]
        parts = dict(body=self.obj(n), water=self.obj(n + "_water", "water") if self._has(n + "_water") else None,
                     falls=self.obj(n + "_falls", "falls") if self._has(n + "_falls") else None,
                     head=self.obj(n + "_head"), fl=self.obj(n + "_fl"), fr=self.obj(n + "_fr"), rl=self.obj(n + "_rl"), rr=self.obj(n + "_rr"),
                     tail=self.obj(n + "_tail"))
        sp["parts"] = parts

    def _has(self, name):
        p = os.path.join(ASSETS, name + ".npz")
        if not os.path.exists(p):
            return False
        return vox.load(p)["P"].shape[0] > 0

    def pose_turtle(self, sp, t):
        M = turtle_matrix(sp, t)
        S, A, B = sp["S"], sp["A"], sp["B"]
        w = TAU * (DUR / sp["T"]) / DUR
        ph = sp["phase"]
        fl = sp["amp"] * math.sin(w * t + ph)
        sweep = 0.10 * math.sin(w * t + ph - 1.2)
        P = sp["parts"]
        P["body"].matrix_world = M
        for k in ("water", "falls"):
            if P[k] is not None:
                P[k].matrix_world = M
        head_pitch = 0.07 * math.sin(w * t * 0.5 + ph + 1.0)
        head_yaw = 0.14 * math.sin(w * t * 0.5 + ph * 0.5)
        P["head"].matrix_world = M @ xf((A - 10 * S, 0, -18 * S), (0, head_pitch, head_yaw))
        P["fl"].matrix_world = M @ xf((A * 0.5, B * 0.80, -28 * S), (-fl, -0.18, sweep))
        P["fr"].matrix_world = M @ xf((A * 0.5, -B * 0.80, -28 * S), (fl, -0.18, -sweep))
        P["rl"].matrix_world = M @ xf((-A * 0.55, B * 0.62, -32 * S), (-fl * 0.7, 0, 0.5 - sweep))
        P["rr"].matrix_world = M @ xf((-A * 0.55, -B * 0.62, -32 * S), (fl * 0.7, 0, -0.5 + sweep))
        P["tail"].matrix_world = M @ xf((-A + 8, 0, -26 * S), (0, 0.06 * math.sin(w * t * 1.5 + ph), 0.35 * math.sin(w * t * 0.75 + ph)))

    # ------------------------------------------------------------ sky
    def build_sky(self, seed=5):
        rng = np.random.default_rng(seed)
        import layout
        for nm, p, rot, sc, R in layout.cloud_layout(seed):
            self.obj(nm, None, xf(p, (0, 0, rot), sc))
        # a continuous cloud floor under the cloud sea, so gaps between the puffs are not a dark void
        import bmesh
        me = bpy.data.meshes.new("cloudfloor")
        bm = bmesh.new()
        R = 60000.0
        vs = [bm.verts.new(v) for v in ((-R, -R, -392), (R, -R, -392), (R, R, -392), (-R, R, -392))]
        bm.faces.new(vs)
        bm.to_mesh(me)
        bm.free()
        mat = bpy.data.materials.new("cloudfloor")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.74, 0.80, 0.96, 1.0)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        me.materials.append(mat)
        ob = bpy.data.objects.new("cloudfloor", me)
        self.sc.collection.objects.link(ob)
        # distant mountains and floating rocks
        self.obj("mountain", None, xf((-5200, 4300, -330), (0, 0, 0.6), 9.0))
        self.obj("mountain", None, xf((6200, -3100, -330), (0, 0, 2.1), 7.5))
        self.obj("mountain", None, xf((900, 7600, -330), (0, 0, 1.0), 8.5))
        for i, (p, s) in enumerate((((-90, 1080, 230), 2.0), ((1180, 140, 120), 1.6), ((-1250, -760, 40), 2.4), ((820, 960, -20), 1.4))):
            self.obj("float_%d" % (i % 3), None, xf(p, (0, 0, i * 1.1), s))
        # lanterns rising everywhere
        for i in range(260):
            ob = self.obj("lantern")
            self.lanterns.append((ob, rng.uniform(-900, 900), rng.uniform(-900, 900), rng.uniform(0, 1), rng.uniform(0, TAU), 1.0 + rng.random() * 0.7))
        # the long waterfall from the mother's river lip
        self.falls = []
        meta = np.load(os.path.join(ASSETS, "mother_meta.npy"))
        self.falls.append((TURTLES[0], Vector((float(meta[3]), float(meta[4]), -2.0)), self.obj("longfall", "falls")))
        # cranes
        self.flocks = [[(self.obj("crane_body"), self.obj("crane_wl"), self.obj("crane_wr")) for _ in range(f[5])] for f in FLOCKS]
        self.ships = [self.obj("airship") for _ in SHIPS]
        dp = {k: self.mesh("dragon_" + k) for k in ("head", "body", "tail")}
        self.dragon = []
        for i in range(N_DRAGON):
            nm = "head" if i == 0 else ("tail" if i > N_DRAGON - 9 else "body")
            ob = bpy.data.objects.new("dr%d" % i, dp[nm])
            self.sc.collection.objects.link(ob)
            self.dragon.append(ob)
        self.jellies = []
        for i in range(16):
            ob = self.obj("jelly_%d" % (i % 3))
            self.jellies.append((ob, rng.uniform(-1100, 1100), rng.uniform(-1100, 1100), rng.uniform(-180, 300), rng.uniform(0, TAU), rng.uniform(1.0, 2.2)))

    def build(self):
        for sp in TURTLES:
            self.add_turtle(sp)
        self.build_sky()

    # ------------------------------------------------------------ per frame
    def pose(self, t):
        w = TAU / DUR
        for sp in TURTLES:
            self.pose_turtle(sp, t)
        H = 800.0
        for ob, x, y, u, ph, sc in self.lanterns:
            z = -230 + ((u * H + t * (2 * H / DUR)) % H)
            ob.matrix_world = xf((x + 18 * math.sin(w * t * 3 + ph), y + 18 * math.cos(w * t * 2 + ph), z), (0.1 * math.sin(w * t * 4 + ph), 0, ph), sc * 0.9)
        for sp, lip, ob in self.falls:
            M = turtle_matrix(sp, t)
            ob.matrix_world = xf(M @ Vector((lip.x * 1.012, lip.y * 1.012, lip.z)), (0, 0, 0.0), 1.0)
        for k, birds in enumerate(self.flocks):
            for i, (b, wl, wr) in enumerate(birds):
                pos, yaw = bird_state(k, i, t)
                flap = 0.65 * math.sin(2.4 * TAU * t + i * 0.7)
                M = xf(pos, (0, 0, yaw))
                b.matrix_world = M
                wl.matrix_world = M @ xf((0, 2, 2), (flap, 0, 0))
                wr.matrix_world = M @ xf((0, -2, 2), (-flap, 0, 0))
        for k, ob in enumerate(self.ships):
            pos, yaw = ship_state(k, t)
            ob.matrix_world = xf(pos, (0.03 * math.sin(w * t * 3), 0.02 * math.sin(w * t * 5), yaw), 1.2)
        for i, ob in enumerate(self.dragon):
            p, d = dragon_frame(i, t)
            yaw = math.atan2(d.y, d.x)
            pitch = -math.asin(max(min(d.z, 1), -1))
            wob = 0.18 * math.sin(i * 0.5 - t * 3.0)
            sc = 3.6 if i == 0 else 2.9 * (1.0 - 0.55 * max(i - 8, 0) / (N_DRAGON - 8))
            ob.matrix_world = xf(p, (0, pitch, yaw + wob), sc)
        for ob, x, y, z, ph, sc in self.jellies:
            pulse = 1.0 + 0.1 * math.sin(w * t * 12 + ph)
            ob.matrix_world = xf((x + 30 * math.sin(w * t + ph), y + 30 * math.cos(w * t + ph), z + 22 * math.sin(w * t * 2 + ph)), (0, 0, ph), (sc / pulse, sc / pulse, sc * pulse))


def dragon_frame(i, t):
    u = (t / DUR) + DRAGON_OFF - i * DRAGON_GAP
    p = dragon_path(u)
    d = (dragon_path(u + 0.002) - p).normalized()
    return p, d
